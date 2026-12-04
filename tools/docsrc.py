"""Parsing of documentation sources (shared by build.py, doctest.py, lint.py).

A source file is:

    ---
    key: value            (frontmatter)
    ---
    markdown intro...

    ## Group title          (optional, groups entries in the summary)

    @proc name              (entry header; kinds: proc syntax param const type aux)
    (name arg ...) -> result      signature lines, one or more
    lib: (scheme base)            optional metadata lines (key: value)

    markdown body ...
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "content")
SECTIONS = ["guides", "r7rs", "srfi"]

KINDS = {
    "proc": "procedure",
    "syntax": "syntax",
    "param": "parameter",
    "const": "constant",
    "type": "type",
    "aux": "auxiliary syntax",
}

ENTRY_RE = re.compile(r"^@(proc|syntax|param|const|type|aux)\s+(\S+)\s*$")
META_RE = re.compile(r"^(lib|alias|deprecated|since|see|note)\s*:\s*(.*)$")


class Page:
    def __init__(self, path, section):
        self.path = path
        self.section = section
        self.id = os.path.splitext(os.path.basename(path))[0]
        self.meta = {}
        self.intro = ""          # markdown before first entry/group
        self.groups = []         # list of Group
        self.entries = []        # flat list of Entry
        self.trailer_groups = [] # groups that only contain prose (no entries)

    @property
    def title(self):
        return self.meta.get("title", self.id)

    @property
    def order(self):
        try:
            return float(self.meta.get("order", "1000"))
        except ValueError:
            return 1000.0


class Group:
    def __init__(self, title, intro=""):
        self.title = title
        self.intro = intro
        self.entries = []


class Entry:
    def __init__(self, kind, name, page, line):
        self.kind = kind
        self.name = name
        self.page = page
        self.line = line
        self.signatures = []
        self.meta = {}
        self.body = ""

    @property
    def aliases(self):
        return [x.strip() for x in self.meta.get("alias", "").split(",") if x.strip()]

    @property
    def lib(self):
        return self.meta.get("lib") or self.page.meta.get("lib", "")

    @property
    def summary(self):
        """First sentence/paragraph of the body, used in summary tables."""
        para = []
        for ln in self.body.strip().splitlines():
            if not ln.strip():
                break
            if ln.startswith("```") or ln.startswith("|") or ln.startswith(">"):
                break
            para.append(ln.strip())
        text = " ".join(para)
        m = re.match(r"(.+?[.!?])(\s|$)", text)
        return m.group(1) if m else text


def split_frontmatter(text):
    meta = {}
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            for ln in text[4:end].splitlines():
                if ":" in ln:
                    k, v = ln.split(":", 1)
                    v = v.strip()
                    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                        v = v[1:-1]
                    meta[k.strip()] = v
            text = text[end + 4:].lstrip("\n")
    return meta, text


def parse_page(path, section):
    page = Page(path, section)
    with open(path, encoding="utf-8") as f:
        raw = f.read()
    page.meta, text = split_frontmatter(raw)
    lines = text.splitlines()

    intro, cur_group, cur_entry = [], None, None
    buf = intro
    in_code = False
    i = 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            in_code = not in_code
            buf.append(ln)
            i += 1
            continue
        if not in_code and ln.startswith("## ") and page.section != "guides":
            if cur_entry is not None:
                cur_entry.body = "\n".join(buf)
            elif cur_group is not None:
                cur_group.intro = "\n".join(buf)
            cur_entry = None
            cur_group = Group(ln[3:].strip())
            page.groups.append(cur_group)
            buf = []
            i += 1
            continue
        m = ENTRY_RE.match(ln) if not in_code else None
        if m:
            if cur_entry is not None:
                cur_entry.body = "\n".join(buf)
            elif cur_group is not None:
                cur_group.intro = "\n".join(buf)
            if cur_group is None:
                cur_group = Group("")
                page.groups.append(cur_group)
            cur_entry = Entry(m.group(1), m.group(2), page, i + 1)
            cur_group.entries.append(cur_entry)
            page.entries.append(cur_entry)
            i += 1
            # signature + metadata lines until blank line
            while i < len(lines) and lines[i].strip():
                s = lines[i].rstrip()
                mm = META_RE.match(s)
                if mm:
                    cur_entry.meta[mm.group(1)] = mm.group(2).strip()
                else:
                    cur_entry.signatures.append(s)
                i += 1
            buf = []
            continue
        buf.append(ln)
        i += 1
    if cur_entry is not None:
        cur_entry.body = "\n".join(buf)
    elif cur_group is not None:
        cur_group.intro = "\n".join(buf)
    # Leading groups without entries are conceptual sections of the intro.
    while page.groups and not page.groups[0].entries and len(page.groups) > 1:
        g = page.groups.pop(0)
        intro.append("\n## %s\n\n%s" % (g.title, g.intro))
    page.intro = "\n".join(intro)
    # trailing "see: a, b" line in an entry body becomes metadata
    for e in page.entries:
        lines_ = e.body.rstrip().splitlines()
        while lines_ and not lines_[-1].strip():
            lines_.pop()
        if lines_ and re.match(r"^see\s*:", lines_[-1]):
            e.meta["see"] = lines_[-1].split(":", 1)[1].strip()
            lines_.pop()
            e.body = "\n".join(lines_)
    return page


def load_all():
    pages = []
    for sec in SECTIONS:
        d = os.path.join(CONTENT, sec)
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if fn.endswith(".md"):
                pages.append(parse_page(os.path.join(d, fn), sec))
    return pages


# ---------------------------------------------------------------------------
# Scheme source scanning (datum boundaries, comments) for doctests/highlighting

def scan_datums(src):
    """Split Scheme source into top-level items.

    Returns a list of ("datum", text, start, end) and ("comment", text, start, end)
    items in order. Whitespace is dropped. Line comments become separate
    "comment" items so result markers (;=> and ;-|) can be attached.
    """
    items = []
    i, n = 0, len(src)

    def skip_string(j):
        j += 1
        while j < n:
            c = src[j]
            if c == "\\":
                j += 2
                continue
            if c == '"':
                return j + 1
            j += 1
        return n

    def skip_bar(j):
        j += 1
        while j < n and src[j] != "|":
            if src[j] == "\\":
                j += 1
            j += 1
        return j + 1

    def skip_block_comment(j):
        depth = 0
        while j < n:
            if src.startswith("#|", j):
                depth += 1
                j += 2
            elif src.startswith("|#", j):
                depth -= 1
                j += 2
                if depth == 0:
                    return j
            else:
                j += 1
        return n

    def skip_ws_and_comments_inner(j):
        while j < n:
            c = src[j]
            if c.isspace():
                j += 1
            elif c == ";":
                while j < n and src[j] != "\n":
                    j += 1
            elif src.startswith("#|", j):
                j = skip_block_comment(j)
            elif src.startswith("#;", j):
                j = skip_datum(skip_ws_and_comments_inner(j + 2))
            else:
                return j
        return j

    def skip_datum(j):
        j = skip_ws_and_comments_inner(j)
        if j >= n:
            return n
        c = src[j]
        if c in "'`":
            return skip_datum(j + 1)
        if c == ",":
            return skip_datum(j + 2 if src.startswith(",@", j) else j + 1)
        if c == '"':
            return skip_string(j)
        if c == "|":
            return skip_bar(j)
        if c in "([":
            close = ")" if c == "(" else "]"
            j += 1
            while True:
                j = skip_ws_and_comments_inner(j)
                if j >= n:
                    return n
                if src[j] in ")]":
                    return j + 1
                j = skip_datum(j)
        if c == "#":
            if src.startswith("#\\", j):
                j += 3
                while j < n and not (src[j].isspace() or src[j] in "()[]\";'`,"):
                    j += 1
                return j
            if src.startswith("#(", j):
                return skip_datum(j + 1)
            m = re.match(r"#[a-zA-Z]+\d*\(", src[j:])
            if m:
                return skip_datum(j + len(m.group(0)) - 1)
            m = re.match(r"#\d+=", src[j:])
            if m:
                return skip_datum(j + len(m.group(0)))
        # atom
        while j < n and not (src[j].isspace() or src[j] in "()[]\";"):
            if src[j] == "|":
                j = skip_bar(j)
                continue
            j += 1
        return j

    while i < n:
        c = src[i]
        if c.isspace():
            i += 1
        elif c == ";":
            j = i
            while j < n and src[j] != "\n":
                j += 1
            items.append(("comment", src[i:j], i, j))
            i = j
        elif src.startswith("#|", i):
            i = skip_block_comment(i)
        elif src.startswith("#;", i):
            i = skip_datum(skip_ws_and_comments_inner(i + 2))
        else:
            j = skip_datum(i)
            if j <= i:
                j = i + 1
            items.append(("datum", src[i:j], i, j))
            i = j
    return items


RESULT_RE = re.compile(r"^;\s*=>\s?(.*)$")
OUTPUT_RE = re.compile(r"^;\s*-\|\s?(.*)$")


def doctest_cases(src):
    """Turn a code block into a list of [form, kind, expected, output] cases.

    Forms without result markers are grouped with the next form that has one
    so that definitions run in order.
    """
    items = scan_datums(src)
    cases = []
    pending_forms = []
    last = None   # the case of the most recent datum
    for kind, text, _s, _e in items:
        if kind == "datum":
            last = [text, "none", "", None]
            cases.append(last)
        else:
            m = RESULT_RE.match(text)
            o = OUTPUT_RE.match(text)
            if last is None:
                continue
            if m:
                exp = m.group(1).strip()
                # strip trailing explanatory comment "  ; ..." from expected values
                exp_clean = strip_trailing_comment(exp)
                if exp_clean.split(" ")[0] in ("error", "error:") or exp_clean == "error" or exp_clean.startswith("error "):
                    last[1] = "error"
                else:
                    last[2] = exp_clean
                    last[1] = "value+output" if last[1] == "output" else "value"
            elif o:
                line = o.group(1)
                last[3] = (last[3] + "\n" + line) if last[3] is not None else line
                if last[1] == "none":
                    last[1] = "output"
                elif last[1] == "value":
                    last[1] = "value+output"
    for c in cases:
        if c[3] is None:
            c[3] = ""
    return cases


def strip_trailing_comment(s):
    """Remove a trailing '; comment' that is not inside a string."""
    in_str = False
    i = 0
    while i < len(s):
        c = s[i]
        if c == "\\" and in_str:
            i += 2
            continue
        if c == '"':
            in_str = not in_str
        elif c == ";" and not in_str and not s.startswith("#\\;", i - 2):
            return s[:i].rstrip()
        i += 1
    return s.strip()


CODE_FENCE_RE = re.compile(r"^```(\w*)\s*(.*)$")


def code_blocks(markdown):
    """Yield (lang, attrs, code, line_offset) for fenced blocks in markdown."""
    lines = markdown.splitlines()
    i = 0
    while i < len(lines):
        m = CODE_FENCE_RE.match(lines[i])
        if m and lines[i].strip() != "```":
            lang, attrs = m.group(1), m.group(2).split()
            start = i
            i += 1
            body = []
            while i < len(lines) and not lines[i].startswith("```"):
                body.append(lines[i])
                i += 1
            yield lang, attrs, "\n".join(body), start
        i += 1
