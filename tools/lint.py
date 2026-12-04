#!/usr/bin/env python3
"""Style checks for content/: voice, entry structure, summary length.

Usage: python3 tools/lint.py [page ids or files ...]
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import docsrc  # noqa: E402

# Phrases that do not belong in reference documentation.
BANNED = [
    r"\blet's\b|\blet us\b", r"\bwe('ll| will| can| have|'ve)?\b", r"\bdelve", r"\bcrucial", r"\bseamless",
    r"\brobust\b", r"\bpowerful\b", r"\bleverag", r"\bit'?s (worth|important to) not", r"\bimportant to note",
    r"\bnote that\b", r"\bin summary\b", r"\bin conclusion\b", r"\bessentially\b", r"\bsimply\b",
    r"\bjust\b", r"\bbasically\b", r"\bkey takeaway", r"\bempower", r"\bgame[- ]chang",
    r"\belegant", r"\bbeautiful", r"\bmagic", r"\bhandy\b", r"\bnifty\b", r"\bawesome\b",
    r"\bthis (section|page|guide) (will|covers|explains|describes)", r"\bin this (section|page|guide)\b",
    r"\bas (we|you) can see\b", r"\bof course\b", r"\bobviously\b", r"\bclearly\b", r"\bdive\b",
    r"\bseamlessly\b", r"\bstraightforward\b", r"\bnuanced?\b", r"\blandscape\b", r"\brealm\b",
    r"\btapestry\b", r"\bplethora\b", r"\bmyriad\b", r"\butilize", r"\bfacilitat", r"\bshowcas",
    r"\bhere'?s\b", r"\bhappy hacking\b", r"!\s*$",
]
BANNED_RE = [re.compile(p, re.I) for p in BANNED]
EMDASH_LIMIT_PER_PAGE = 12


def prose_lines(text):
    in_code = False
    for n, ln in enumerate(text.splitlines(), 1):
        if ln.startswith("```"):
            in_code = not in_code
            continue
        if in_code or ln.startswith("@") or ln.startswith("    "):
            continue
        # drop inline code
        yield n, re.sub(r"`[^`]*`", "``", ln)


# Sentence-rhythm patterns that read as machine-written (see STYLE.md, Voice).
RHYTHM = [
    ("negation stack", re.compile(r"\b[Nn]o [\w`*-]+(?: [\w`*-]+){0,3}, (?:and )?no \w")),
    ("'X, not Y' antithesis", re.compile(r"\w[\w`*)]*, not (?:a |an |the )?[\w`*-]+(?: [\w`*-]+){0,2}[.:;]")),
    ("colon reveal", re.compile(r"(?<![Ee]xample)(?<![Ee]xamples)(?<!following)\b[a-z][\w`*)]*: (?=[a-z*`(\[])(?![^.]*(?:\n|$))")),
    ("verbless fragment", re.compile(r"(?:^|(?<=[.:] ))(?:Stable|Unstable|Destructive|Linear|Constant time|O\([^)]*\)|In place|Iterative|Inclusive|Exclusive)\.")),
    ("formula phrase", re.compile(r"\b(?:[Tt]he whole of|comes in (?:two|three|four) (?:shapes|flavou?rs|forms)|has (?:two|three|four) parts:|that behave\b|run(?:s)? to the end of|wins\b|for free\b|on purpose\b|by design\b|[Tt]he catch\b|[Tt]he trick\b|[Tt]he upshot\b)")),
]


def paragraphs(text):
    """Yield (line, text) for prose paragraphs, code and inline code removed."""
    buf, start = [], 0
    for n, ln in prose_lines(text):
        s = ln.strip()
        if not s or s.startswith(("|", "#", "@", "---")) or re.match(r"^(see|lib|alias|deprecated):", s):
            if buf:
                yield start, " ".join(buf)
            buf = []
            continue
        if not buf:
            start = n
        buf.append(re.sub(r"^\s*(?:>\s*)?(?:[-*+]|\d+[.)])?\s*", "", ln))
    if buf:
        yield start, " ".join(buf)


def lint_rhythm(raw, rel):
    probs = []
    body = docsrc.split_frontmatter(raw)[1] if hasattr(docsrc, "split_frontmatter") else raw
    offset = raw[: len(raw) - len(body)].count("\n")
    for n, para in paragraphs(body):
        for label, rx in RHYTHM:
            for m in rx.finditer(para):
                probs.append("%s:%d: %s: '%s'" % (rel, n + offset, label, para[max(0, m.start() - 25):m.end() + 15].strip()))
        if para.count("; ") >= 2:
            probs.append("%s:%d: semicolon chain (%d semicolons in one paragraph)" % (rel, n + offset, para.count("; ")))
    return probs


def lint_file(path, section):
    probs = []
    with open(path, encoding="utf-8") as f:
        raw = f.read()
    rel = os.path.relpath(path, docsrc.ROOT)
    meta, _ = docsrc.split_frontmatter(raw)
    for k in ("title", "summary"):
        if k not in meta:
            probs.append("%s: missing frontmatter '%s'" % (rel, k))
    dashes = 0
    for n, ln in prose_lines(raw):
        if ln.startswith("---") or re.match(r"^\w+:", ln):
            continue
        for rx in BANNED_RE:
            m = rx.search(ln)
            if m:
                probs.append("%s:%d: avoid '%s'" % (rel, n, m.group(0).strip()))
        dashes += ln.count("—")
    if dashes > EMDASH_LIMIT_PER_PAGE:
        probs.append("%s: %d em dashes in prose; rewrite most of them" % (rel, dashes))
    probs += lint_rhythm(raw, rel)
    page = docsrc.parse_page(path, section)
    for e in page.entries:
        where = "%s:%d %s" % (rel, e.line, e.name)
        if e.kind in ("proc", "syntax") and not e.signatures:
            probs.append(where + ": missing signature")
        s = e.summary
        if not s:
            probs.append(where + ": missing summary sentence")
        elif len(s) > 140:
            probs.append(where + ": summary is %d chars (max 140)" % len(s))
        if re.match(r"^(this|the) (procedure|function|syntax|form)\b", s, re.I):
            probs.append(where + ": summary should start with a verb, not '%s'" % " ".join(s.split()[:2]))
        if e.kind in ("proc", "syntax") and "```" not in e.body and not e.meta.get("deprecated"):
            probs.append(where + ": no example")
    return probs


def main(argv):
    files = []
    for sec in docsrc.SECTIONS:
        d = os.path.join(docsrc.CONTENT, sec)
        for f in sorted(os.listdir(d)):
            if f.endswith(".md"):
                pid = f[:-3]
                full = os.path.join(d, f)
                if not argv or pid in argv or full in [os.path.abspath(a) for a in argv]:
                    files.append((full, sec))
    probs = []
    for f, sec in files:
        probs += lint_file(f, sec)
    for p in probs:
        print(p)
    print("%d problems in %d files" % (len(probs), len(files)))
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
