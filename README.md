# Scheme Docs

Reference documentation for Scheme (R7RS-small and SRFIs), styled after hexdocs.
The sources are Markdown files in `content/`. A dependency-free Python generator
turns them into a static site in `site/`. Every example runs as a test under
Guile 3.0 and chibi-scheme.

```
make            # build site/ (open site/index.html; no server needed)
make test       # run all examples on Guile and Chibi
make lint       # voice and structure checks
make coverage   # documented names vs. names the libraries export
make check      # all of the above
make serve      # http://localhost:8000
```

Requirements: Python 3.9+, `guile` 3.0, `chibi-scheme` 0.12 (for tests only).

## Layout

```
content/guides/   language guides (plain Markdown)
content/r7rs/     R7RS-small reference, one page per topic
content/srfi/     SRFI reference, one page per SRFI
assets/           CSS and JS (sidebar, search, theme)
tools/            build.py, doctest.py (+ doctest-driver.scm), lint.py, coverage.py
STYLE.md          writing guide and source format
```

`STYLE.md` describes the page format (`@proc` entries, signatures, `;=>`
doctest markers, `[[cross refs]]`) and the editorial rules.

## Site features

- Sidebar with Guides / R7RS / SRFI tabs. The current page expands to show its sections and entries.
- Summary table per reference page, and one anchor per identifier (`strings.html#string-copy-bang`).
- Client-side search over every identifier, page and section (`/` or `Ctrl-K` to focus).
- Generated R7RS library index and A–Z index.
- Code identifiers link to their entries. Results (`⇒`) and printed output (`⊣`) are styled. The Copy button strips them.
- Dark mode, mobile layout, prev/next links, Markdown source per page, `llms.txt`.
