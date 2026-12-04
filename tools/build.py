#!/usr/bin/env python3
"""Build the static documentation site: content/ -> site/

Usage: python3 tools/build.py [--out site] [--strict]
"""
import html
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import docsrc  # noqa: E402
from mdlite import Renderer, esc, esc_attr  # noqa: E402

ROOT = docsrc.ROOT
SITE_TITLE = "Scheme Docs"
SITE_SUBTITLE = "R7RS · SRFI"

SECTION_TITLES = {"guides": "Guides", "r7rs": "R7RS", "srfi": "SRFI"}

# Group display order per section; unknown groups go last in file order.
GROUP_ORDER = {
    "guides": ["", "Getting started", "Language", "Reference"],
    "r7rs": ["", "Syntax", "Data types", "Control", "Input & output", "System", "Index"],
    "srfi": ["", "Data", "Strings & characters", "Control & syntax",
             "Concurrency & time", "Tooling", "Index"],
}

SPECIAL_FORMS = set("""
define define-values define-record-type define-syntax define-library lambda
case-lambda let let* letrec letrec* let-values let*-values named-lambda set!
if cond case else => when unless and or do begin quote quasiquote unquote
unquote-splicing delay delay-force make-promise force guard parameterize
let-syntax letrec-syntax syntax-rules syntax-error import export include
include-ci cond-expand rename only except prefix receive and-let* cut cute
assert test-begin test-end test-group test-assert test-equal test-eqv test-eq
test-error stream-lambda define-stream stream-let stream-match stream-of
let-optionals rec chain chain-and chain-when chain-lambda nest nest-reverse
""".split())

# ---------------------------------------------------------------------------
# slugs


def slug(name):
    """Stable, readable HTML anchor for a Scheme identifier."""
    s = name
    for a, b in [("->", "-to-"), ("<=?", "-le"), (">=?", "-ge"), ("<?", "-lt"),
                 (">?", "-gt"), ("=?", "-eq"), ("<=", "le"), (">=", "ge"),
                 ("!", "-bang"), ("?", "-p"), ("*", "-star"), ("<", "lt"),
                 (">", "gt"), ("=", "eq"), ("/", "-slash-"), ("+", "plus"),
                 ("%", "pct"), ("&", "amp"), ("$", "dollar"), (":", "-"),
                 ("^", "caret"), ("~", "tilde"), ("|", "bar"), (".", "dot")]:
        s = s.replace(a, b)
    s = re.sub(r"[^A-Za-z0-9_-]", "-", s)
    s = re.sub(r"-{2,}", "-", s).strip("-")
    if s == "":
        s = "op"
    if name == "-":
        s = "minus"
    return s


def plain(md):
    """Markdown inline text -> plain text (search index, A-Z index)."""
    t = re.sub(r"\[\[([^\]|]+)\|([^\]]+)\]\]", r"\2", md)
    t = re.sub(r"\[\[([^\]]+)\]\]", lambda m: m.group(1).split(":", 1)[-1] or m.group(1).rstrip(":"), t)
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)
    t = re.sub(r"(?<![\w*])\*\*?(?![\s*])([^*]+?)(?<![\s*])\*\*?(?!\*)", r"\1", t)
    return t.replace("`", "")


def heading_slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


# ---------------------------------------------------------------------------
# site model


class Site:
    def __init__(self, pages):
        self.pages = pages
        self.by_id = {}
        for p in pages:
            if p.id in self.by_id:
                warn("duplicate page id %s" % p.id)
            self.by_id[p.id] = p
            p.url = p.id + ".html"
            p.anchor_of = {}
            seen = {}
            for e in p.entries:
                a = slug(e.name)
                if a in seen:
                    warn("%s: duplicate entry %s" % (p.id, e.name))
                    a = a + "-" + str(len(seen))
                seen[a] = e
                e.anchor = a
                e.url = p.url + "#" + a
                p.anchor_of[e.name] = a
                for al in e.aliases:
                    p.anchor_of.setdefault(al, a)
        # global entry index: name -> [entries], r7rs first
        self.entries_by_name = {}
        rank = {"r7rs": 0, "srfi": 1, "guides": 2}
        for p in sorted(pages, key=lambda p: (rank[p.section], p.order, p.id)):
            for e in p.entries:
                for nm in [e.name] + e.aliases:
                    self.entries_by_name.setdefault(nm, []).append(e)
        self.nav = self._nav()

    def _nav(self):
        nav = {}
        for sec in docsrc.SECTIONS:
            groups = {}
            for p in self.pages:
                if p.section == sec and p.meta.get("hidden") != "true":
                    groups.setdefault(p.meta.get("group", ""), []).append(p)
            order = GROUP_ORDER.get(sec, [])
            keys = sorted(groups, key=lambda g: (order.index(g) if g in order else 99, g))
            nav[sec] = [(g, sorted(groups[g], key=lambda p: (p.order, p.title))) for g in keys]
        return nav

    def linear(self):
        seq = []
        for sec in docsrc.SECTIONS:
            for _g, ps in self.nav[sec]:
                seq.extend(ps)
        return seq

    def lookup(self, name, page):
        if page is not None and name in page.anchor_of:
            return [e for e in page.entries if e.name == name or name in e.aliases][0]
        cands = self.entries_by_name.get(name)
        if not cands:
            return None
        if page is not None:
            imported = set(x.strip() for x in page.meta.get("links", "").split(",") if x.strip())
            for e in cands:
                if e.page.id in imported:
                    return e
        for e in cands:
            if e.page.section == "r7rs":
                return e
        if page is not None and page.section == "srfi":
            return None
        return cands[0] if page is None or page.section == "guides" else None


WARNINGS = []


def warn(msg):
    WARNINGS.append(msg)


# ---------------------------------------------------------------------------
# highlighting

TOKEN_RE = re.compile(r"""
  (?P<comment>;[^\n]*)
| (?P<bcomment>\#\|.*?\|\#)
| (?P<datumc>\#;)
| (?P<string>"(?:\\.|[^"\\])*")
| (?P<char>\#\\(?:x[0-9a-fA-F]+|[a-zA-Z]+|.))
| (?P<bool>\#t(?:rue)?\b|\#f(?:alse)?\b)
| (?P<open>\#u8\(|\#\(|[(\[])
| (?P<close>[)\]])
| (?P<quote>,@|[`',])
| (?P<bar>\|(?:\\.|[^|\\])*\|)
| (?P<atom>[^\s()\[\]";'`,|]+)
| (?P<ws>\s+)
""", re.X | re.S)

NUM_RE = re.compile(r"^(#[eixXbodh])*[+-]?(\d+(/\d+)?|\d*\.\d+(e[+-]?\d+)?|\d+\.?\d*(e[+-]?\d+)?|inf\.0|nan\.0)([+-](\d*\.?\d*|inf\.0|nan\.0)i)?$|^[+-]i$")


def highlight_scheme(code, linker=None):
    out = []
    pos = 0
    for m in TOKEN_RE.finditer(code):
        kind = m.lastgroup
        t = m.group(0)
        if kind == "comment":
            r = re.match(r";\s*=>\s?(.*)$", t)
            o = re.match(r";\s*-\|\s?(.*)$", t)
            if r:
                val = r.group(1)
                note = ""
                cut = docsrc.strip_trailing_comment(val)
                if cut != val.strip():
                    note = val[len(cut):].strip()
                    val = cut
                cls = "res res-error" if val.startswith("error") else "res"
                out.append('<span class="%s"><span class="arrow">⇒</span> %s</span>' % (cls, esc(val)))
                if note:
                    out.append(' <span class="c">%s</span>' % esc(note))
            elif o:
                out.append('<span class="out" title="printed output"><span class="arrow">⊣</span> %s</span>' % esc(o.group(1)))
            else:
                out.append('<span class="c">%s</span>' % esc(t))
        elif kind == "bcomment" or kind == "datumc":
            out.append('<span class="c">%s</span>' % esc(t))
        elif kind == "string":
            out.append('<span class="s">%s</span>' % esc(t))
        elif kind == "char":
            out.append('<span class="ch">%s</span>' % esc(t))
        elif kind == "bool":
            out.append('<span class="b">%s</span>' % esc(t))
        elif kind in ("open", "close"):
            out.append('<span class="p">%s</span>' % esc(t))
        elif kind == "quote":
            out.append('<span class="q">%s</span>' % esc(t))
        elif kind == "atom" or kind == "bar":
            if NUM_RE.match(t):
                out.append('<span class="n">%s</span>' % esc(t))
            elif t.startswith("#") and kind == "atom":
                out.append('<span class="b">%s</span>' % esc(t))
            else:
                prev = code[:m.start()].rstrip()
                after_open = prev.endswith("(") or prev.endswith("[")
                href = linker(t) if linker else None
                cls = "k" if t in SPECIAL_FORMS and after_open else ("f" if after_open else "i")
                if href:
                    out.append('<a class="%s" href="%s">%s</a>' % (cls, esc_attr(href), esc(t)))
                else:
                    out.append('<span class="%s">%s</span>' % (cls, esc(t)))
        else:
            out.append(esc(t))
        pos = m.end()
    if pos < len(code):
        out.append(esc(code[pos:]))
    return "".join(out)


# ---------------------------------------------------------------------------
# rendering


def rel_link(site, page, target_entry):
    if target_entry.page is page:
        return "#" + target_entry.anchor
    return target_entry.url


def make_renderer(site, page):
    def resolve(target, label):
        # [[page:name]] [[page:]] [[page]] [[page#anchor]] [[name]]
        if "#" in target and ":" not in target:
            pid, _, anchor = target.partition("#")
            p = site.by_id.get(pid) if pid else page
            if p is None:
                warn("%s: unresolved ref [[%s]]" % (page.id, target))
                return "<code>%s</code>" % esc(label or target)
            href = ("" if p is page else p.url) + "#" + anchor
            return '<a href="%s">%s</a>' % (esc_attr(href), esc(label or p.title))
        if ":" in target and target.split(":", 1)[0] in site.by_id:
            pid, name = target.split(":", 1)
            p = site.by_id[pid]
            if not name:
                return '<a href="%s">%s</a>' % (p.url, esc(label or p.title))
            if name in p.anchor_of:
                e = [x for x in p.entries if x.name == name or name in x.aliases][0]
                return '<a href="%s"><code>%s</code></a>' % (esc_attr(rel_link(site, page, e)), esc(label or name))
            warn("%s: unresolved ref [[%s]]" % (page.id, target))
            return "<code>%s</code>" % esc(label or name)
        e = site.lookup(target, page)
        if e is None and target in site.by_id:
            p = site.by_id[target]
            return '<a href="%s">%s</a>' % (p.url, esc(label or p.title))
        if e is None:
            cands = site.entries_by_name.get(target)
            if cands:
                e = cands[0]
        if e is None:
            warn("%s: unresolved ref [[%s]]" % (page.id, target))
            return "<code>%s</code>" % esc(label or target)
        return '<a href="%s"><code>%s</code></a>' % (esc_attr(rel_link(site, page, e)), esc(label or target))

    def linker(name):
        e = site.lookup(name, page)
        if e is None:
            return None
        return rel_link(site, page, e)

    def hl(code, lang, attrs):
        lang = lang or "text"
        if lang in ("scheme", "scm", "lisp"):
            body = highlight_scheme(code, linker)
        else:
            body = esc(code)
        cls = "code lang-" + lang
        label = ""
        return '<div class="codeblock"><pre class="%s"><code>%s</code></pre>%s<button class="copy" type="button" aria-label="Copy code">Copy</button></div>' % (cls, body, label)

    return Renderer(resolve_ref=resolve, highlight=hl, slugify=heading_slug)


SIG_SPLIT = re.compile(r"\s+(?:→|->|=>)\s+")


def render_signature(sig):
    parts = SIG_SPLIT.split(sig, maxsplit=1)
    form = parts[0]
    ret = parts[1] if len(parts) > 1 else None
    m = re.match(r"^\((\S+)(.*)\)$", form, re.S)
    if m:
        name, rest = m.group(1), m.group(2)
        rest_html = esc(rest)
        rest_html = re.sub(r"(\[|\])", r'<span class="opt">\1</span>', rest_html)
        rest_html = rest_html.replace("...", '<span class="ell">…</span>').replace("…", '<span class="ell">…</span>') \
            if "..." in rest else rest_html
        html_ = '<span class="sig-p">(</span><span class="sig-name">%s</span><span class="sig-args">%s</span><span class="sig-p">)</span>' % (esc(name), rest_html)
    else:
        html_ = '<span class="sig-name">%s</span>' % esc(form)
    if ret:
        html_ += ' <span class="sig-ret">→ %s</span>' % esc(ret)
    return html_


def sidebar(site, current):
    tabs = []
    panels = []
    cur_sec = current.section if current is not None else "guides"
    for sec in docsrc.SECTIONS:
        active = " active" if sec == cur_sec else ""
        tabs.append('<button type="button" class="tab%s" data-tab="%s">%s</button>' % (active, sec, SECTION_TITLES[sec]))
        items = []
        for g, ps in site.nav[sec]:
            if g:
                items.append('<li class="nav-group">%s</li>' % esc(g))
            for p in ps:
                is_cur = p is current
                cls = ' class="current"' if is_cur else ""
                sub = ""
                if is_cur:
                    sub = sidebar_sub(site, p)
                label = p.meta.get("nav_title", p.title)
                items.append('<li%s><a href="%s">%s</a>%s</li>' % (cls, p.url, esc(label), sub))
        panels.append('<ul class="nav-panel%s" data-panel="%s">%s</ul>' % (active, sec, "".join(items)))
    return """
<div class="sidebar-header">
  <a class="brand" href="index.html"><span class="lambda">λ</span> %s</a>
  <span class="brand-sub">%s</span>
</div>
<div class="search"><input id="search-input" type="search" placeholder="Search docs  ( / )" autocomplete="off" spellcheck="false" aria-label="Search"></div>
<div id="search-results" class="search-results" hidden></div>
<nav class="sidebar-nav" id="sidebar-nav">
<div class="tabs" role="tablist">%s</div>
%s
</nav>""" % (SITE_TITLE, SITE_SUBTITLE, "".join(tabs), "".join(panels))


def sidebar_sub(site, p):
    lis = []
    if p.section == "guides" or not p.entries:
        for level, hid, text in getattr(p, "toc", []):
            if level == 2:
                lis.append('<li><a href="#%s">%s</a></li>' % (hid, re.sub(r"<[^>]+>", "", Renderer().inline(text))))
    else:
        if getattr(p, "toc", None):
            for level, hid, text in p.toc:
                if level == 2:
                    lis.append('<li><a href="#%s">%s</a></li>' % (hid, re.sub(r"<[^>]+>", "", Renderer().inline(text))))
        lis.append('<li><a href="#summary">Summary</a></li>')
        for g in p.groups:
            if not g.entries:
                continue
            if g.title:
                lis.append('<li class="sub-group">%s</li>' % esc(g.title))
            for e in g.entries:
                lis.append('<li class="entry"><a href="#%s">%s</a></li>' % (e.anchor, esc(e.name)))
    if not lis:
        return ""
    return '<ul class="nav-sub">%s</ul>' % "".join(lis)


def render_entry(site, page, e, r):
    sigs = e.signatures or ["(%s)" % e.name if e.kind in ("proc", "syntax") else e.name]
    sig_html = "".join('<div class="sig">%s</div>' % render_signature(s) for s in sigs)
    badges = ['<span class="badge kind kind-%s">%s</span>' % (e.kind, docsrc.KINDS[e.kind])]
    if e.lib:
        badges.append('<span class="badge lib">%s</span>' % esc(e.lib))
    extra = ""
    if e.meta.get("deprecated"):
        extra += '<blockquote class="callout callout-deprecated"><p class="callout-title">Deprecated</p>%s</blockquote>' % r.render(e.meta["deprecated"], collect_headings=False)
    body = r.render(e.body, heading_shift=1, collect_headings=False)
    see = ""
    if e.meta.get("see"):
        refs = [x.strip() for x in e.meta["see"].split(",") if x.strip()]
        see = '<p class="see-also"><span>See also</span> %s</p>' % ", ".join(r.inline("[[%s]]" % x) for x in refs)
    return """
<section class="detail" id="%s">
  <div class="detail-header">
    <a href="#%s" class="detail-link" title="Link to this %s" aria-label="Link to %s">#</a>
    <div class="sigs">%s</div>
    <div class="badges">%s</div>
  </div>
  <div class="docstring">%s%s%s</div>
</section>""" % (e.anchor, e.anchor, docsrc.KINDS[e.kind], esc_attr(e.name), sig_html, "".join(badges), extra, body, see)


def render_summary(site, page, r):
    out = ['<section id="summary" class="summary"><h2 class="section-heading"><a href="#summary" class="hover-link" aria-hidden="true">#</a>Summary</h2>']
    for g in page.groups:
        if not g.entries:
            continue
        if g.title:
            out.append('<h3 class="summary-group"><a href="#%s">%s</a></h3>' % (heading_slug(g.title), esc(g.title)))
        out.append('<div class="summary-table">')
        for e in g.entries:
            sig = e.signatures[0] if e.signatures else e.name
            short = SIG_SPLIT.split(sig, maxsplit=1)[0]
            dep = ' <span class="badge dep">deprecated</span>' if e.meta.get("deprecated") else ""
            kind = "" if e.kind == "proc" else ' <span class="badge kind kind-%s">%s</span>' % (e.kind, docsrc.KINDS[e.kind])
            out.append('<div class="summary-row"><div class="summary-signature"><a href="#%s">%s</a>%s%s</div><div class="summary-synopsis">%s</div></div>'
                       % (e.anchor, esc(short), kind, dep, r.inline(e.summary)))
        out.append("</div>")
    out.append("</section>")
    return "\n".join(out)


def render_page_body(site, page):
    r = make_renderer(site, page)
    parts = []
    intro_html = r.render(page.intro)
    page.toc = list(r.headings)
    if page.section == "guides" or not page.entries:
        parts.append(intro_html)
        return "\n".join(parts), r
    parts.append('<div class="moduledoc">%s</div>' % intro_html)
    parts.append(render_summary(site, page, r))
    for g in page.groups:
        gid = heading_slug(g.title) if g.title else ""
        if g.title:
            parts.append('<h2 class="section-heading group-heading" id="%s"><a href="#%s" class="hover-link" aria-hidden="true">#</a>%s</h2>' % (gid, gid, esc(g.title)))
        if g.intro.strip():
            parts.append('<div class="group-intro">%s</div>' % r.render(g.intro, heading_shift=1, collect_headings=False))
        for e in g.entries:
            parts.append(render_entry(site, page, e, r))
    return "\n".join(parts), r


PAGE_TMPL = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — {site}</title>
<meta name="description" content="{desc}">
<link rel="stylesheet" href="assets/style.css">
<script>(function(){{try{{var t=localStorage.getItem('theme');if(t==='dark'||(!t&&matchMedia('(prefers-color-scheme: dark)').matches))document.documentElement.classList.add('dark')}}catch(e){{}}}})()</script>
</head>
<body data-page="{pid}">
<div class="layout">
<aside class="sidebar" id="sidebar">{sidebar}</aside>
<main class="content" id="content">
<div class="topbar">
  <button type="button" class="icon-btn menu-btn" id="menu-btn" aria-label="Toggle sidebar">☰</button>
  <div class="crumbs">{crumbs}</div>
  <div class="top-actions">
    <a class="icon-btn" href="{src}" title="View Markdown source">Source</a>
    <button type="button" class="icon-btn" id="theme-btn" aria-label="Toggle theme" title="Toggle dark mode">◐</button>
  </div>
</div>
<article class="content-inner">
<h1>{h1}{h1_badge}</h1>
{lede}
{body}
<nav class="pager">{prev}{next}</nav>
</article>
<footer class="footer">{footer}</footer>
</main>
</div>
<script src="assets/search-index.js"></script>
<script src="assets/app.js"></script>
</body>
</html>
"""


def render_page(site, page, prev_p, next_p):
    body, r = render_page_body(site, page)
    crumbs = '<span>%s</span>' % SECTION_TITLES[page.section]
    if page.meta.get("group"):
        crumbs += ' <span class="sep">/</span> <span>%s</span>' % esc(page.meta["group"])
    h1_badge = ""
    if page.meta.get("lib"):
        h1_badge = ' <span class="h1-lib">%s</span>' % esc(page.meta["lib"])
    lede = ""
    if page.meta.get("spec"):
        specs = []
        for s in page.meta["spec"].split(","):
            s = s.strip()
            m = re.match(r"\[(.+?)\]\((.+?)\)", s)
            if m:
                specs.append('<a class="ext" href="%s" rel="noopener">%s</a>' % (esc_attr(m.group(2)), esc(m.group(1))))
        if specs:
            lede = '<p class="specline">Specification: %s</p>' % " · ".join(specs)
    prev = '<a class="prev" href="%s"><span>Previous</span>%s</a>' % (prev_p.url, esc(prev_p.title)) if prev_p else "<span></span>"
    nxt = '<a class="next" href="%s"><span>Next</span>%s</a>' % (next_p.url, esc(next_p.title)) if next_p else "<span></span>"
    desc = page.meta.get("summary", "")
    sidebar_html = sidebar(site, page)
    return PAGE_TMPL.format(
        title=esc(page.title), site=SITE_TITLE, desc=esc_attr(desc), pid=esc_attr(page.id),
        sidebar=sidebar_html, crumbs=crumbs, src="md/%s.md" % page.id,
        h1=esc(page.title), h1_badge=h1_badge, lede=lede, body=body,
        prev=prev, next=nxt, footer=FOOTER)


FOOTER = 'Every example is checked against Guile 3.0 and chibi-scheme. · <a href="llms.txt">llms.txt</a> · <a href="all.html">Index A–Z</a>'

# ---------------------------------------------------------------------------
# generated pages


def generated_pages(site):
    """Pages computed from the entry model: library index and A–Z index."""
    gens = []

    # R7RS library index
    libs = {}
    for p in site.pages:
        if p.section != "r7rs":
            continue
        for e in p.entries:
            for lib in re.findall(r"\([^()]*\)", e.lib):
                libs.setdefault(lib, []).append(e)
    lines = ["Every identifier exported by the R7RS-small standard libraries, grouped by library. "
             "Each name links to its reference entry.", ""]
    lib_order = ["(scheme base)", "(scheme case-lambda)", "(scheme char)", "(scheme complex)",
                 "(scheme cxr)", "(scheme eval)", "(scheme file)", "(scheme inexact)",
                 "(scheme lazy)", "(scheme load)", "(scheme process-context)", "(scheme read)",
                 "(scheme repl)", "(scheme time)", "(scheme write)", "(scheme r5rs)"]
    for lib in sorted(libs, key=lambda l: (lib_order.index(l) if l in lib_order else 99, l)):
        es = sorted(set((n, e.page.id, e.anchor) for e in libs[lib] for n in [e.name] + e.aliases))
        lines.append("## `%s`" % lib)
        lines.append("")
        lines.append("%d identifiers." % len(es))
        lines.append("")
        lines.append('<div class="name-grid">' + "".join(
            '<a href="%s#%s"><code>%s</code></a>' % (pid + ".html", anc, esc(n)) for n, pid, anc in es) + "</div>")
        lines.append("")
    gens.append(("r7rs", "libraries", {"title": "Library Index", "group": "Index", "order": "1",
                                        "summary": "Identifiers of every R7RS-small library."}, "\n".join(lines)))

    # A-Z of everything
    allents = sorted(((n, e) for p in site.pages for e in p.entries for n in [e.name] + e.aliases),
                     key=lambda x: (x[0].lower().lstrip("*%&$"), x[1].page.section != "r7rs", x[1].page.id))
    lines = ["Every documented identifier, A–Z. Entries from more than one library are listed once per library.", ""]
    letter = None
    rows = []
    for name, e in allents:
        c = name.lstrip("*%&$")[:1].upper()
        c = c if c.isalpha() else "#"
        if c != letter:
            if rows:
                lines.append('<div class="az-list">' + "".join(rows) + "</div>\n")
                rows = []
            letter = c
            lines.append("## %s {#letter-%s}" % (c, "sym" if c == "#" else c.lower()))
            lines.append("")
        rows.append('<div class="az-row"><a href="%s"><code>%s</code></a><span class="az-where">%s</span><span class="az-sum">%s</span></div>'
                    % (e.url, esc(name), esc(e.page.title), esc(plain(e.summary))))
    if rows:
        lines.append('<div class="az-list">' + "".join(rows) + "</div>\n")
    gens.append(("r7rs", "all", {"title": "Index A–Z", "group": "Index", "order": "2", "hidden": "false",
                                  "summary": "Every documented identifier, alphabetically."}, "\n".join(lines)))
    return gens


def add_generated(pages):
    tmp_site = Site(pages)
    out = list(pages)
    for sec, pid, meta, body in generated_pages(tmp_site):
        p = docsrc.Page(os.path.join(ROOT, "content", sec, pid + ".md"), sec)
        p.meta = meta
        p.intro = body
        p.generated = True
        out.append(p)
    return out


def index_html(site):
    cards = []
    blurbs = {
        "guides": "Language guide: the one-page tour, syntax, evaluation, macros, continuations, errors, libraries.",
        "r7rs": "Reference for every procedure and syntax form in the R7RS-small standard libraries.",
        "srfi": "Reference for widely implemented SRFIs: lists, strings, hash tables, streams, threads, testing and more.",
    }
    for sec in docsrc.SECTIONS:
        links = []
        for g, ps in site.nav[sec]:
            for p in ps[:40]:
                links.append('<li><a href="%s">%s</a><span>%s</span></li>' % (p.url, esc(p.meta.get("nav_title", p.title)), esc(p.meta.get("summary", ""))))
        cards.append('<section class="home-section"><h2>%s</h2><p class="home-blurb">%s</p><ul class="home-list">%s</ul></section>'
                     % (SECTION_TITLES[sec], blurbs[sec], "".join(links)))
    page = docsrc.Page(os.path.join(ROOT, "index.md"), "guides")
    page.meta = {"title": SITE_TITLE}
    page.url = "index.html"
    page.toc = []
    body = """
<p class="home-lede">Reference documentation for Scheme: the R7RS-small language and its standard libraries, plus widely used SRFIs.
It is written for engineers who already know another language and want every procedure, special form and edge case in one place.</p>
<div class="home-quick">
  <a class="btn primary" href="tour.html">Scheme in one page →</a>
  <a class="btn" href="libraries.html">R7RS library index</a>
  <a class="btn" href="all.html">Index A–Z</a>
</div>
<div class="home-grid">%s</div>
""" % "".join(cards)
    return PAGE_TMPL.format(
        title="Home", site=SITE_TITLE, desc="Scheme reference documentation: R7RS-small and SRFIs.", pid="index",
        sidebar=sidebar(site, None), crumbs="<span>Home</span>", src="llms.txt",
        h1=SITE_TITLE, h1_badge="", lede="", body=body, prev="<span></span>", next="<span></span>", footer=FOOTER)


def search_index(site):
    idx = []
    for p in site.pages:
        idx.append({"n": p.title, "k": "page", "p": SECTION_TITLES[p.section], "u": p.url, "s": plain(p.meta.get("summary", ""))})
        for level, hid, text in getattr(p, "toc", []):
            if level == 2 and not getattr(p, "generated", False):
                idx.append({"n": re.sub(r"`", "", text), "k": "section", "p": p.title, "u": p.url + "#" + hid, "s": ""})
        for e in p.entries:
            for nm in [e.name] + e.aliases:
                idx.append({"n": nm, "k": docsrc.KINDS[e.kind], "p": p.title, "u": e.url, "s": plain(e.summary), "l": e.lib})
    return "window.SEARCH_INDEX=" + json.dumps(idx, ensure_ascii=False, separators=(",", ":")) + ";\n"


def llms_txt(site):
    lines = ["# %s" % SITE_TITLE, "", "> Reference documentation for Scheme (R7RS-small and SRFIs).", ""]
    for sec in docsrc.SECTIONS:
        lines.append("## %s" % SECTION_TITLES[sec])
        lines.append("")
        for g, ps in site.nav[sec]:
            for p in ps:
                lines.append("- [%s](md/%s.md): %s" % (p.title, p.id, p.meta.get("summary", "")))
        lines.append("")
    return "\n".join(lines)


def build(out_dir, strict=False):
    pages = docsrc.load_all()
    pages = add_generated(pages)
    site = Site(pages)
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(os.path.join(out_dir, "assets"))
    os.makedirs(os.path.join(out_dir, "md"))
    for fn in os.listdir(os.path.join(ROOT, "assets")):
        shutil.copy(os.path.join(ROOT, "assets", fn), os.path.join(out_dir, "assets", fn))

    # first pass to compute TOCs (needed for sidebar sub-navigation)
    for p in site.pages:
        render_page_body(site, p)
    seq = site.linear()
    for p in site.pages:
        k = seq.index(p) if p in seq else -1
        prev_p = seq[k - 1] if k > 0 else None
        next_p = seq[k + 1] if 0 <= k < len(seq) - 1 else None
        with open(os.path.join(out_dir, p.url), "w", encoding="utf-8") as f:
            f.write(render_page(site, p, prev_p, next_p))
        src = p.path
        if os.path.exists(src):
            shutil.copy(src, os.path.join(out_dir, "md", p.id + ".md"))
        else:
            with open(os.path.join(out_dir, "md", p.id + ".md"), "w", encoding="utf-8") as f:
                f.write("# %s\n\n%s\n" % (p.title, re.sub(r"<[^>]+>", " ", p.intro)))
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(index_html(site))
    with open(os.path.join(out_dir, "assets", "search-index.js"), "w", encoding="utf-8") as f:
        f.write(search_index(site))
    with open(os.path.join(out_dir, "llms.txt"), "w", encoding="utf-8") as f:
        f.write(llms_txt(site))
    n_entries = sum(len(p.entries) for p in site.pages)
    print("built %d pages, %d entries -> %s" % (len(site.pages), n_entries, out_dir))
    if WARNINGS:
        seen = set()
        for w in WARNINGS:
            if w not in seen:
                print("warning:", w)
                seen.add(w)
        if strict:
            sys.exit(1)


if __name__ == "__main__":
    out = os.path.join(ROOT, "site")
    args = sys.argv[1:]
    if "--out" in args:
        out = args[args.index("--out") + 1]
    build(out, strict="--strict" in args)
