"""A small Markdown renderer covering the subset used by the docs.

Supported: ATX headings, paragraphs, fenced code, ordered/unordered lists
(nested by indentation), pipe tables, blockquotes (with Note/Warning
callouts), horizontal rules, raw HTML blocks, inline code, **bold**,
*italic*, [links](url), [[cross refs]], and hard line breaks.

Cross refs and code highlighting are delegated to callbacks so this module
has no knowledge of the docs model.
"""
import html
import re


def esc(s):
    return html.escape(s, quote=False)


def esc_attr(s):
    return html.escape(s, quote=True)


class Renderer:
    def __init__(self, resolve_ref=None, highlight=None, slugify=None):
        # resolve_ref(target, text) -> html string
        self.resolve_ref = resolve_ref or (lambda t, x: "<code>%s</code>" % esc(x or t))
        # highlight(code, lang, attrs) -> html string (complete <pre> block)
        self.highlight = highlight or (lambda c, l, a: "<pre><code>%s</code></pre>" % esc(c))
        self.slugify = slugify or (lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-"))
        self.headings = []  # (level, id, text) collected during render

    # ------------------------------------------------------------------ inline
    def inline(self, text):
        out = []
        i, n = 0, len(text)
        buf = []

        def flush():
            if buf:
                out.append(self._emph("".join(buf)))
                buf.clear()

        while i < n:
            c = text[i]
            if c == "\\" and i + 1 < n and text[i + 1] in "\\`*_[]()#|<>!":
                buf.append(esc(text[i + 1]))
                i += 2
                continue
            if c == "`":
                m = re.match(r"(`+)(.+?)\1(?!`)", text[i:], re.S)
                if m:
                    flush()
                    code = m.group(2)
                    if code.startswith(" ") and code.endswith(" ") and code.strip():
                        code = code[1:-1]
                    out.append("<code>%s</code>" % esc(code))
                    i += len(m.group(0))
                    continue
            if text.startswith("[[", i):
                j = text.find("]]", i + 2)
                if j != -1:
                    flush()
                    inner = text[i + 2:j]
                    target, _, label = inner.partition("|")
                    out.append(self.resolve_ref(target.strip(), label.strip() or None))
                    i = j + 2
                    continue
            if c == "[":
                m = re.match(r"\[([^\]]+)\]\(([^)\s]+)\)", text[i:])
                if m:
                    flush()
                    label = self.inline(m.group(1))
                    href = m.group(2)
                    ext = href.startswith("http")
                    out.append('<a href="%s"%s>%s</a>' % (
                        esc_attr(href), ' class="ext" rel="noopener"' if ext else "", label))
                    i += len(m.group(0))
                    continue
            if c == "<":
                m = re.match(r"</?[a-zA-Z][^<>]*>", text[i:])
                if m:
                    flush()
                    out.append(m.group(0))
                    i += len(m.group(0))
                    continue
            if c == "&":
                m = re.match(r"&(#?\w+);", text[i:])
                if m:
                    flush()
                    out.append(m.group(0))
                    i += len(m.group(0))
                    continue
            buf.append(esc(c))
            i += 1
        flush()
        return "".join(out)

    def _emph(self, s):
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s, flags=re.S)
        s = re.sub(r"(?<![\w*])\*(?![\s*])(.+?)(?<![\s*])\*(?!\*)", r"<em>\1</em>", s, flags=re.S)
        s = re.sub(r"(?<![\w])_(?!\s)([^_]+?)(?<!\s)_(?![\w])", r"<em>\1</em>", s)
        s = s.replace(" -- ", " &ndash; ")
        return s

    # ------------------------------------------------------------------ blocks
    def render(self, md, heading_shift=0, collect_headings=True):
        lines = md.replace("\t", "    ").splitlines()
        return self._blocks(lines, heading_shift, collect_headings)

    def _blocks(self, lines, shift, collect):
        out = []
        i, n = 0, len(lines)
        while i < n:
            ln = lines[i]
            s = ln.strip()
            if not s:
                i += 1
                continue
            # fenced code
            m = re.match(r"^(\s*)```(\w*)\s*(.*)$", ln)
            if m:
                indent = len(m.group(1))
                lang, attrs = m.group(2), m.group(3).split()
                i += 1
                body = []
                while i < n and not lines[i].strip().startswith("```"):
                    body.append(lines[i][indent:] if lines[i][:indent].strip() == "" else lines[i])
                    i += 1
                i += 1
                out.append(self.highlight("\n".join(body), lang, attrs))
                continue
            # heading
            m = re.match(r"^(#{1,6})\s+(.*?)\s*#*$", ln)
            if m:
                level = min(6, len(m.group(1)) + shift)
                text = m.group(2)
                hid = None
                mm = re.match(r"^(.*?)\s*\{#([\w-]+)\}$", text)
                if mm:
                    text, hid = mm.group(1), mm.group(2)
                hid = hid or self.slugify(re.sub(r"<[^>]+>|`", "", text))
                if collect:
                    self.headings.append((level, hid, text))
                out.append('<h%d id="%s" class="section-heading"><a href="#%s" class="hover-link" aria-hidden="true">#</a>%s</h%d>'
                           % (level, hid, hid, self.inline(text), level))
                i += 1
                continue
            # hr
            if re.match(r"^(-{3,}|\*{3,})$", s):
                out.append("<hr>")
                i += 1
                continue
            # raw html block
            if re.match(r"^<(div|table|details|section|aside|figure|p|ul|ol|dl|svg)\b", s):
                block = []
                while i < n and lines[i].strip():
                    block.append(lines[i])
                    i += 1
                out.append("\n".join(block))
                continue
            # table
            if s.startswith("|") and i + 1 < n and re.match(r"^\s*\|?\s*:?-{2,}", lines[i + 1]):
                rows = []
                while i < n and lines[i].strip().startswith("|"):
                    rows.append(lines[i].strip())
                    i += 1
                out.append(self._table(rows))
                continue
            # blockquote / callout
            if s.startswith(">"):
                block = []
                while i < n and lines[i].strip().startswith(">"):
                    block.append(re.sub(r"^\s*>\s?", "", lines[i]))
                    i += 1
                cls = "blockquote"
                first = block[0] if block else ""
                cm = re.match(r"^\*\*(Note|Warning|Tip|Deprecated|Portability|Implementation)s?\*?\*?:?\*?\*?\s*", first)
                label = None
                if cm:
                    label = cm.group(1)
                    cls = "callout callout-" + label.lower()
                    block[0] = first[len(cm.group(0)):]
                inner = self._blocks(block, shift, False)
                if label:
                    inner = '<p class="callout-title">%s</p>%s' % (label, inner)
                out.append('<blockquote class="%s">%s</blockquote>' % (cls, inner))
                continue
            # lists
            m = re.match(r"^(\s*)([-*+]|\d+[.)])\s+", ln)
            if m:
                i, html_list = self._list(lines, i, shift)
                out.append(html_list)
                continue
            # paragraph
            para = []
            while i < n and lines[i].strip() and not self._starts_block(lines[i]):
                para.append(lines[i].strip())
                i += 1
            if not para:
                para.append(lines[i].strip())
                i += 1
            text = "\n".join(para)
            text = re.sub(r"\\\n", "<br>\n", text)
            out.append("<p>%s</p>" % self.inline(text).replace("  \n", "<br>\n"))
        return "\n".join(out)

    def _starts_block(self, ln):
        s = ln.strip()
        return bool(re.match(r"^(```|#{1,6}\s|>|[-*+]\s|\d+[.)]\s|\|)", s)) or re.match(r"^(-{3,}|\*{3,})$", s)

    def _list(self, lines, i, shift):
        n = len(lines)
        m = re.match(r"^(\s*)([-*+]|\d+[.)])\s+", lines[i])
        base_indent = len(m.group(1))
        ordered = m.group(2)[0].isdigit()
        start = int(re.match(r"\d+", m.group(2)).group(0)) if ordered else 1
        items = []
        while i < n:
            ln = lines[i]
            m = re.match(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$", ln)
            if m and len(m.group(1)) == base_indent and (m.group(2)[0].isdigit()) == ordered:
                content_indent = len(ln) - len(m.group(3))
                item = [m.group(3)]
                i += 1
                while i < n:
                    nl = lines[i]
                    if not nl.strip():
                        # blank: continue item only if next non-blank is indented
                        j = i + 1
                        while j < n and not lines[j].strip():
                            j += 1
                        if j < n and (len(lines[j]) - len(lines[j].lstrip())) > base_indent:
                            item.append("")
                            i += 1
                            continue
                        break
                    ind = len(nl) - len(nl.lstrip())
                    if ind <= base_indent and re.match(r"^\s*([-*+]|\d+[.)])\s+", nl):
                        break
                    if ind <= base_indent and self._starts_block(nl):
                        break
                    item.append(nl[content_indent:] if ind >= content_indent else nl.strip())
                    i += 1
                items.append(item)
            else:
                break
        parts = []
        for item in items:
            # tight item: first paragraph inline, rest as blocks
            first = []
            k = 0
            while k < len(item) and item[k].strip() and not self._starts_block(item[k]):
                first.append(item[k].strip())
                k += 1
            if not first and item:
                first = [item[0].strip()]
                k = 1
            rest = item[k:]
            inner = self.inline("\n".join(first))
            if any(x.strip() for x in rest):
                inner += self._blocks(rest, shift, False)
            parts.append("<li>%s</li>" % inner)
        tag = "ol" if ordered else "ul"
        st = ' start="%d"' % start if ordered and start != 1 else ""
        return i, "<%s%s>%s</%s>" % (tag, st, "".join(parts), tag)

    def _table(self, rows):
        def cells(r):
            r = r.strip()
            if r.startswith("|"):
                r = r[1:]
            if r.endswith("|") and not r.endswith("\\|"):
                r = r[:-1]
            # split on unescaped pipes not inside backticks
            parts, cur, in_code = [], [], False
            k = 0
            while k < len(r):
                ch = r[k]
                if ch == "\\" and k + 1 < len(r) and r[k + 1] == "|":
                    cur.append("|")
                    k += 2
                    continue
                if ch == "`":
                    in_code = not in_code
                if ch == "|" and not in_code:
                    parts.append("".join(cur))
                    cur = []
                else:
                    cur.append(ch)
                k += 1
            parts.append("".join(cur))
            return [p.strip() for p in parts]

        head = cells(rows[0])
        aligns = []
        for c in cells(rows[1]):
            if c.startswith(":") and c.endswith(":"):
                aligns.append("center")
            elif c.endswith(":"):
                aligns.append("right")
            else:
                aligns.append(None)
        def td(tag, c, k):
            a = aligns[k] if k < len(aligns) else None
            st = ' style="text-align:%s"' % a if a else ""
            return "<%s%s>%s</%s>" % (tag, st, self.inline(c), tag)
        h = "".join(td("th", c, k) for k, c in enumerate(head))
        body = []
        for r in rows[2:]:
            body.append("<tr>%s</tr>" % "".join(td("td", c, k) for k, c in enumerate(cells(r))))
        return '<div class="table-wrap"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (h, "".join(body))
