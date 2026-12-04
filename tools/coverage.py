#!/usr/bin/env python3
"""Compare documented identifiers with what the libraries actually export.

Exports are read at runtime from chibi-scheme (R7RS libraries and SRFIs) and
Guile (SRFIs). Names that an implementation exports beyond the standard are
listed in IGNORE.

Usage: python3 tools/coverage.py [-v]
"""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import docsrc  # noqa: E402

R7RS_LIBS = ["base", "case-lambda", "char", "complex", "cxr", "eval", "file", "inexact",
             "lazy", "load", "process-context", "read", "repl", "time", "write", "r5rs"]

# Implementation extensions that are not part of the standard/SRFI text.
IGNORE = {
    "(scheme char)": {"char-get-special-case"},
    "(scheme r5rs)": set(),
    # implementation extras, not defined by the SRFI text
    "(srfi 18)": {"mutex"},                                   # chibi
    "(srfi 41)": {"_"},                                       # re-exported pattern wildcard
    "(srfi 69)": {"hash-table-cell"},                         # chibi
    "(srfi 113)": {".", "the-bag-comparator", "the-set-comparator"},  # chibi internals
    "(srfi 64)": {"&bad-end-name", "bad-end-name-begin-name", "bad-end-name-end-name",
                  "bad-end-name?", "define-test", "test-log-to-file", "test-procedure?",
                  "test-result-alist!", "test-runner-fail-count!", "test-runner-group-stack!",
                  "test-runner-pass-count!", "test-runner-skip-count!", "test-runner-xfail-count!",
                  "test-runner-xpass-count!", "test-thunk"},  # Guile implementation internals
}

CHIBI_EXPORTS = r"""
(import (scheme base) (scheme write) (chibi modules) (meta))
(define (show name)
  (guard (e (#t (write (list name 'missing)) (newline)))
    (load-module name)
    (write (cons name (module-exports (find-module name)))) (newline)))
(for-each show '(%s))
"""

GUILE_EXPORTS = r"""
(for-each (lambda (spec)
  (let ((name (car spec)) (mod (cadr spec)))
    (catch #t
      (lambda ()
        (write (cons name (module-map (lambda (k v) k) (resolve-interface mod)))) (newline))
      (lambda args (write (list name 'missing)) (newline)))))
  '(%s))
"""


def run(cmd, src):
    path = "/tmp/scheme-docs-coverage-%d.scm" % os.getpid()
    with open(path, "w") as f:
        f.write(src)
    try:
        out = subprocess.run(cmd + [path], capture_output=True, text=True, timeout=120).stdout
    finally:
        os.unlink(path)
    res = {}
    for ln in out.splitlines():
        m = re.match(r"^\(\((.*?)\)\s*(.*)\)$", ln.strip())
        if not m:
            continue
        key = "(%s)" % m.group(1)
        body = m.group(2).strip()
        if body == "missing":
            continue
        res[key] = set(tok for tok in re.findall(r"[^\s()]+", body))
    return res


def main(verbose=False):
    pages = docsrc.load_all()
    documented_r7rs = set()
    for p in pages:
        if p.section == "r7rs":
            for e in p.entries:
                documented_r7rs.add(e.name)
                documented_r7rs.update(e.aliases)
    total_missing = 0

    libs = " ".join("(scheme %s)" % l for l in R7RS_LIBS)
    srfi_nums = sorted(int(p.id.split("-")[1]) for p in pages if re.match(r"srfi-\d+$", p.id))
    chibi = run(["chibi-scheme"], CHIBI_EXPORTS % (libs + " " + " ".join("(srfi %d)" % n for n in srfi_nums)))
    guile = run(["guile", "--no-auto-compile", "-q"],
                GUILE_EXPORTS % " ".join("((srfi %d) (srfi srfi-%d))" % (n, n) for n in srfi_nums))

    print("R7RS-small")
    for l in R7RS_LIBS:
        name = "(scheme %s)" % l
        exp = chibi.get(name, set()) - IGNORE.get(name, set())
        missing = sorted(exp - documented_r7rs)
        total_missing += len(missing)
        print("  %-26s %3d exported  %3d missing%s" % (name, len(exp), len(missing),
              (": " + " ".join(missing)) if missing else ""))

    print("SRFI")
    for n in srfi_nums:
        key = "(srfi %d)" % n
        page = [p for p in pages if p.id == "srfi-%d" % n][0]
        doc = set()
        for e in page.entries:
            doc.add(e.name)
            doc.update(e.aliases)
        sources = []
        exp = set()
        for impl, table in (("chibi", chibi), ("guile", guile)):
            if key in table:
                exp |= table[key]
                sources.append(impl)
        exp -= IGNORE.get(key, set())
        via_r7rs = (exp - doc) & documented_r7rs   # re-exported R7RS names, documented there
        missing = sorted(exp - doc - via_r7rs)
        extra = sorted(doc - exp) if exp else []
        total_missing += len(missing)
        print("  %-12s %-12s %3d exported  %3d documented  %3d via R7RS  %3d missing%s" % (
            key, "+".join(sources) or "-", len(exp), len(doc), len(via_r7rs), len(missing),
            (": " + " ".join(missing)) if missing else ""))
        if verbose and extra:
            print("      documented but not exported by %s: %s" % ("+".join(sources), " ".join(extra)))
    print("total missing: %d" % total_missing)
    return 1 if total_missing else 0


if __name__ == "__main__":
    sys.exit(main("-v" in sys.argv))
