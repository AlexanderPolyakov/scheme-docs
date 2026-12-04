#!/usr/bin/env python3
"""Run the examples in content/ under Guile (R7RS mode).

Every ```scheme block is a test unless its fence line says `no-test`.
Each block runs in a fresh `(environment ...)` containing all R7RS-small
libraries plus the page's `imports:` frontmatter (comma-separated library
names). A block whose fence says `cont` shares the environment of the
previous block. Result markers:

    (expr)  ;=> value      value compared with equal? (or by written form)
    (expr)  ;=> error      expr must raise
    (expr)  ;-| text       text printed to current-output-port

Usage: python3 tools/doctest.py [files or page ids ...] [-j N] [-v]
"""
import concurrent.futures as cf
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import docsrc  # noqa: E402

DEFAULT_IMPORTS = ["(scheme base)", "(scheme case-lambda)", "(scheme char)", "(scheme complex)",
                   "(scheme cxr)", "(scheme eval)", "(scheme file)", "(scheme inexact)",
                   "(scheme lazy)", "(scheme process-context)", "(scheme read)",
                   "(scheme time)", "(scheme write)"]
DRIVER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "doctest-driver.scm")
COMMON = "(import (scheme base) (scheme eval) (scheme read) (scheme write) (scheme process-context) (scheme file)"
PRELUDES = {
    # every example block gets a fresh, mutable environment with only the requested libraries
    "guile": COMMON + ")\n(define make-env environment)\n",
    "chibi": COMMON + " (only (meta) mutable-environment))\n(define make-env mutable-environment)\n",
}
COMMANDS = {
    "guile": ["guile", "--r7rs", "--no-auto-compile", "-q"],
    "chibi": ["chibi-scheme"],
}
IMPLS = ["guile", "chibi"]


def driver_for(impl):
    path = os.path.join(tempfile.gettempdir(), "scheme-docs-driver-%s-%d.scm" % (impl, os.getpid()))
    if not os.path.exists(path):
        with open(DRIVER, encoding="utf-8") as f:
            core = f.read()
        with open(path, "w", encoding="utf-8") as f:
            f.write(PRELUDES[impl] + core)
    return path


def sstr(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def split_imports(spec):
    out, depth, cur = [], 0, []
    for ch in spec:
        if ch == "(":
            depth += 1
        if ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            out.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    if "".join(cur).strip():
        out.append("".join(cur).strip())
    return [x for x in out if x]


def blocks_for_file(path):
    with open(path, encoding="utf-8") as f:
        raw = f.read()
    meta, _ = docsrc.split_frontmatter(raw)
    imports = DEFAULT_IMPORTS + split_imports(meta.get("imports", ""))
    rel = os.path.relpath(path, docsrc.ROOT)
    blocks = []
    for lang, attrs, code, line in docsrc.code_blocks(raw):
        if lang not in ("scheme", "scm"):
            continue
        if "no-test" in attrs:
            continue
        skip = [a[len("skip="):] for a in attrs if a.startswith("skip=")]
        cases = docsrc.doctest_cases(code)
        extra = [a[len("import="):].replace("_", " ") for a in attrs if a.startswith("import=")]
        if "cont" in attrs and blocks:
            if sorted(skip) != sorted(blocks[-1][3]):
                raise SystemExit("%s:%d: a `cont` block shares the previous block's environment, "
                                 "so it cannot have a different skip= list" % (rel, line + 1))
            blocks[-1][2].extend(cases)
            continue
        blocks.append(["%s:%d" % (rel, line + 1), imports + extra, cases, skip])
    return blocks


def write_cases(blocks):
    out = []
    for bid, imps, cases, _skip in blocks:
        cs = " ".join("(%s %s %s %s)" % (sstr(f), k, sstr(e), sstr(o)) for f, k, e, o in cases)
        out.append("(block %s (%s) (%s))" % (sstr(bid), " ".join(sstr(i) for i in imps), cs))
    return "\n".join(out) + "\n"


def run_file(path, impl):
    all_blocks = blocks_for_file(path)
    blocks = [b for b in all_blocks if impl not in b[3]]
    not_run = set(b[0] for b in all_blocks if impl in b[3])
    if not blocks:
        return path, impl, 0, 0, 0, "", not_run
    fd, tmp = tempfile.mkstemp(suffix=".scm")
    with os.fdopen(fd, "w", encoding="utf-8") as tf:
        tf.write(write_cases(blocks))
    try:
        p = subprocess.run(COMMANDS[impl] + [driver_for(impl), tmp],
                           capture_output=True, text=True, timeout=300)
    except subprocess.TimeoutExpired:
        return path, impl, 0, 1, 0, "TIMEOUT\n", not_run
    finally:
        os.unlink(tmp)
    passed = failed = skipped = 0
    lines = p.stdout.strip().splitlines()
    if lines and lines[-1].startswith("passed:"):
        parts = lines[-1].split()
        passed, failed, skipped = int(parts[1]), int(parts[3]), int(parts[5])
        report = "\n".join(lines[:-1])
    else:
        failed = 1
        err = "\n".join(l for l in p.stderr.splitlines() if "WARNING" not in l and not l.startswith(";;;"))
        report = "DRIVER CRASH\n" + p.stdout[-3000:] + "\n" + err[-3000:]
    for ln in lines:
        if ln.startswith("SKIP "):
            not_run.add(ln.split()[1])
    return path, impl, passed, failed, skipped, report, not_run


def main(argv):
    verbose = "-v" in argv
    impls = IMPLS
    for a in argv:
        if a.startswith("--impl="):
            impls = a.split("=", 1)[1].split(",")
    argv = [a for a in argv if not a.startswith("--impl=")]
    jobs = 8
    if "-j" in argv:
        jobs = int(argv[argv.index("-j") + 1])
    targets = [a for a in argv if not a.startswith("-") and not a.isdigit()]
    files = []
    if targets:
        for t in targets:
            if os.path.exists(t):
                files.append(os.path.abspath(t))
            else:
                for sec in docsrc.SECTIONS:
                    cand = os.path.join(docsrc.CONTENT, sec, t + ".md")
                    if os.path.exists(cand):
                        files.append(cand)
    else:
        for sec in docsrc.SECTIONS:
            d = os.path.join(docsrc.CONTENT, sec)
            files += [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.endswith(".md")]
    totals = {im: [0, 0, 0] for im in impls}
    work = [(f, im) for f in files for im in impls]
    not_run_by = {}
    with cf.ThreadPoolExecutor(jobs) as ex:
        for path, impl, passed, failed, skipped, report, not_run in ex.map(lambda w: run_file(*w), work):
            for bid in not_run:
                not_run_by.setdefault(bid, set()).add(impl)
            t = totals[impl]
            t[0] += passed
            t[1] += failed
            t[2] += skipped
            rel = os.path.relpath(path, docsrc.ROOT)
            if failed or verbose:
                print("[%s] %-36s passed %4d  failed %d  skipped blocks %d" % (impl, rel, passed, failed, skipped))
            if not verbose:
                report = "\n".join(l for l in report.splitlines() if not l.startswith("SKIP "))
            if report.strip():
                print("\n".join("[%s] %s" % (impl, l) if l.startswith(("FAIL", "SKIP", "DRIVER")) else l
                                for l in report.splitlines()))
    nowhere = sorted(b for b, ims in not_run_by.items() if ims >= set(impls))
    if nowhere and verbose:
        print("Blocks run on no implementation (spec behaviour an implementation gets wrong):")
        for b in nowhere:
            print("  " + b)
    tf_ = 0
    for im in impls:
        print("TOTAL %-6s passed %d failed %d skipped blocks %d" % (im, *totals[im]))
        tf_ += totals[im][1]
    print("blocks run on no implementation: %d%s" % (len(nowhere), "" if verbose else " (-v lists them)"))
    return 1 if tf_ else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
