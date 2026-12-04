# Writing guide

These docs follow the conventions of hexdocs (Elixir), the Rust standard library
docs and the Odin overview. The reader is an experienced engineer who knows
closures, recursion and hash maps and wants Scheme's exact behaviour quickly.
Write a reference, not a tutorial.

`content/r7rs/lists.md` is the model reference page. Read it before writing.

## Voice

The target is the prose of the Rust standard library docs, the Elixir guides
and module docs on hexdocs, and the Odin overview. Read a page of each before
writing. That prose is plain and a little conversational. It uses complete
sentences of varied length joined with ordinary connectives (*and*, *but*,
*so*, *because*, *which*, *if*, *when*). It does not try to be quotable.

Earlier drafts of these docs read as machine-written even with no banned words
in them. The cause was sentence rhythm, not vocabulary. The patterns below are
the ones to remove.

### Patterns to avoid

| pattern | instead of | write |
|---|---|---|
| Negation stacks | There are no infix operators, no statements and no precedence rules. | Scheme has no infix operators. Every operation, including arithmetic, is written as a procedure call in prefix form. |
| Antithesis punchline ("X, not Y") | Captured variables are shared, not copied: set! on one is visible to every closure. | A closure refers to the variables it captures rather than to copies of them. If one closure changes a captured variable with `set!`, the others see the new value. |
| Colon reveal | Exactness is contagious in one direction only: any inexact operand makes the result inexact. | If any operand is inexact, the result is inexact. |
| Semicolon chains | `;` starts a line comment; `#| |#` is a block comment; `#;` comments out a datum. | A list, a table, or separate sentences. |
| Verbless fragments | Stable. O(n). | The sort is stable and runs in linear time. |
| Fragment openers | The whole of R7RS-small on one page. | This page covers all of R7RS-small in condensed form. |
| "Comes in N shapes", "has three parts:" | R7RS code comes in two shapes. | R7RS defines two kinds of top-level units: libraries and programs. |
| Paired-verb formulas | Comments start with `;` and run to the end of the line. | A semicolon begins a comment that continues to the end of the line. Or show it in code. |
| Tricolon adjectives | pattern-matching, hygienic, and with no access to the evaluator | Split into sentences that say what each property means. |
| Cute verbs and personification | macros that behave; the first one wins; the list is consumed | macros that work correctly; the first match is used; the argument list may be modified |
| Telegraphic imperatives | Use the return value. Pass exactly two lists. | The caller must use the returned list. / This procedure accepts exactly two lists. |
| Stacked parallel sentences | `?` ends a predicate. `!` ends a mutator. `->` marks a conversion. | A table or list, or one sentence: "By convention, predicate names end in `?`, ..." |

None of these is forbidden in isolation. A single "not" or a colon before a
list is fine. The problem is density: three in one paragraph reads as a
pattern, and readers notice.

### What to do

- Start each page or section with a sentence that has a subject and a verb and
  says what the thing is or does: "A *continuation* represents the rest of a
  computation." "SRFI 132 provides procedures for sorting lists and vectors."
- Entries begin with a verb in the third person: "Returns…", "Binds…", "Raises…".
  The rest of the entry is ordinary prose.
- Address the reader as "you" where it reads naturally ("If you need a stable
  sort, use…"). Avoid "we" and "let's".
- Introduce examples plainly: "For example:", "The following example shows…",
  or a sentence that describes what the code demonstrates.
- Use lists and tables for things that are really lists (escape sequences,
  options, predicates). Do not compress a list into a semicolon chain.
- Explain consequences with "so", "which means", "because". Do not drop the
  connective and leave two bare sentences for the reader to link.
- State complexity, stability and mutation in full sentences: "This sort is
  stable." "The original list may be modified, so use the returned list."
- No filler, enthusiasm, hedging or meta-commentary ("Note that", "It is
  important to", "As you can see", "In this section we will"). No selling
  adjectives (powerful, elegant, seamless, handy). No exclamation marks or
  emoji. No closing summaries.
- Em dashes: rarely.
- Do not explain general programming concepts. Explain what is specific to
  Scheme, and compare with other languages where Scheme will surprise.
- `python3 tools/lint.py <page-id>` flags the commonest problems, including
  most of the patterns above. Passing lint is necessary, not sufficient: read
  the page aloud.

## Source format

One Markdown file per page in `content/<section>/<id>.md`. The file name is the
page id and the URL (`<id>.html`).

```
---
title: Pairs and Lists
summary: One line for the home page, search and llms.txt.
group: Data types              # sidebar group (see "Page plan")
order: 4                       # position inside the group
lib: (scheme base)             # default library for entries on this page
spec: [R7RS §6.4](https://small.r7rs.org/attachment/r7rs.pdf)
imports: (srfi 1), (srfi 26)   # extra libraries for doctests (SRFI pages)
links: srfi-1                  # pages whose entries win when resolving [[name]]
---
```

Reference pages (`r7rs/`, `srfi/`) consist of:

1. **Intro** (the "moduledoc"): what the page covers, the data model, and facts
   that apply to every entry (index conventions, mutation, error behaviour,
   complexity). At most ~300 words plus examples. `##` headings before the first
   entry are conceptual sections of the intro.
2. **Groups**: a `## Heading` followed by entries. Group by task (Constructors,
   Accessors, Searching…), in a sensible reading order, not alphabetically.
3. **Entries**:

```
@proc string-copy
(string-copy string) → string
(string-copy string start) → string
(string-copy string start end) → string
lib: (scheme base)              # only when different from the page default
alias: other-name, other-name2  # extra names documented by this same entry

Returns a newly allocated copy of the part of *string* between *start* and *end*.

Body: details, edge cases, errors. Then examples.

```scheme
(string-copy "hello" 1 3)   ;=> "el"
```

see: substring, string-copy!
```

- Kinds: `@proc` procedure, `@syntax` special form / macro, `@param` parameter
  object, `@const` constant/variable, `@type` record type or data type,
  `@aux` auxiliary syntax (`else`, `=>`, `...`, `_`, `unquote`).
- The name after `@kind` is the identifier exactly as written in code.
- Signature lines follow immediately, one per form, R7RS notation:
  `(name arg ...)`, `(name arg1 arg2 ...)`, optional args as separate lines
  or `[start [end]]`. End with `→ result-type`. Write `→ unspecified` when the
  result is unspecified. For syntax, write the shape:
  `(when test expr1 expr2 ...)`. Use type-implying argument names from R7RS:
  *obj*, *list*, *alist*, *pair*, *k* (exact nonnegative integer), *n*, *z*, *x*,
  *char*, *string*, *vector*, *bytevector*, *proc*, *thunk*, *port*.
- A blank line ends the header. Then the body.
- The last line of the body may be `see: a, b, c` (rendered as "See also").
- Group several closely related procedures in one entry with `alias:` (as
  `memq`/`memv`/`member` do in lists.md) only when they differ in one detail.
  Every name must still appear: aliases are indexed and searchable.

Guide pages (`guides/`) are plain Markdown with `##`/`###` headings and no entries.

### Markdown subset

Headings, paragraphs, `-`/`1.` lists, fenced code, `inline code`, **bold**,
*italic* (use *italic* for argument names in prose), `[text](url)`, pipe tables,
and callouts:

```
> **Note:** text            (also Warning, Tip, Portability, Implementation)
```

### Cross references

- `[[name]]` links to the entry for that identifier. Resolution order: this
  page, then the pages listed in `links:`, then R7RS pages.
- `[[page-id:name]]` links to an entry on a specific page: `[[srfi-1:fold]]`.
- `[[page-id:]]` links to a page by id. `[[page-id#heading-slug]]` to a heading.
- `[[target|label]]` overrides the link text.
- Identifiers in code blocks are linked automatically.
- `python3 tools/build.py` prints a warning for every reference it cannot
  resolve. References to pages that other writers have not finished yet are
  fine if the id is in the page plan below.

## Entry anatomy

Fixed order:

1. **Summary sentence.** One sentence, at most ~110 characters, verb first.
   It must stand alone in the summary table and search results. Do not repeat
   the name or begin with "This procedure". Predicates: "Returns `#t` if *obj*
   is …".
2. **Details.** Only what the signature does not already say: defaults, ranges
   (`start`/`end` are half-open, `[start, end)`), whether arguments are mutated
   or results freshly allocated, structure sharing, evaluation order, tail
   position, exactness of results, complexity when it is not obvious.
3. **Errors.** Scheme distinguishes two things; keep them distinct:
   - "It is an error" means the behaviour is undefined; implementations may or
     may not signal.
   - "An error is signalled" / "raises" means a condition is raised (and which
     predicate it satisfies: `error-object?`, `file-error?`, `read-error?`).
4. **Examples.** See below.
5. **Notes**: portability, alternatives ("For random access use a vector").
6. **see:** line.

Length: median ~80 words of prose per entry. Complex forms (`call/cc`,
`dynamic-wind`, `syntax-rules`, `guard`, `define-record-type`) may use 250+
words and `###` subheadings. Material longer than that belongs in a guide that
the entry links to.

Never ship a stub. Every entry has a summary, the facts that matter, and (for
procedures and syntax) examples.

## Examples

Examples are doctests. `python3 tools/doctest.py <page-id>` runs every
```` ```scheme ```` block under **both Guile 3.0 and chibi-scheme 0.12**, each
block in a fresh environment that contains only the R7RS-small libraries plus
the page's `imports:`. Nothing implementation-specific is available, so
examples stay portable. If an imported library does not exist in one of the
implementations (many SRFIs exist in only one), that implementation reports
the block as skipped; that is expected. Every example must pass on at least
one implementation, and on every implementation that provides the library.

```scheme
(string-copy "hello" 1 3)   ;=> "el"          value, compared with equal?
(car '())                   ;=> error          must raise
(display "hi")              ;-| hi             printed output
(values 1 2)                ;=> (values 1 2)   multiple values
```

- Align the `;=>` markers within a block when it reads better.
- Text after a second `;` on a result line is a comment: `;=> 2  ; exact`.
- Results that cannot be read back (`#<procedure>`) are written `;=> #<...>`
  and not compared. Prefer examples whose results can be checked.
- A form without a marker is run but not checked (use it for `define`).
- ```` ```scheme import=(srfi_1) ```` adds a library to one block's
  environment (underscores stand for spaces).
- A fence line ```` ```scheme cont ```` continues the previous block's
  environment. ```` ```scheme no-test ```` skips the block: use it only for
  code that cannot run here. A `cont` block must carry the same `skip=` list as the block it continues (programs with `import`, `define-library`, reading
  files, `exit`, infinite loops, unspecified results). Do not use it to hide
  failures.
- 2–5 examples per entry: the typical case first, then each edge case the
  text mentions (empty input, boundaries, defaults, improper input, exactness),
  then the gotcha. Errors are shown as `;=> error`.
- Show values, not `display` noise. Keep each result on one line.
- If one implementation deviates from R7RS or from the SRFI text, document
  the standard behaviour, mark that block ```` ```scheme skip=guile ```` (or
  `skip=chibi`), and add a `> **Portability:**` callout if the difference is
  something users will hit.
- Where the implementations legitimately differ (unspecified behaviour),
  pick an example whose result is specified.
- Unspecified results: do not write `;=>`. Say "unspecified" in a comment:
  `(eq? 2.0 2.0)   ; unspecified`.

## Workflow

```
python3 tools/doctest.py <page-id>   # all examples must pass
python3 tools/lint.py <page-id>      # zero problems
python3 tools/build.py               # check warnings that mention your page
```

Only edit your own pages. Do not edit `tools/`, `assets/` or other writers'
pages; report problems with them instead.

## Page plan

Page ids are fixed so that cross-references work before pages exist.

### Guides (`content/guides/`)

| id | title | group |
|---|---|---|
| introduction | Introduction | Getting started |
| tour | Scheme in One Page | Getting started |
| coming-from | Coming from Other Languages | Getting started |
| syntax | Lexical Syntax | Language |
| evaluation | Evaluation and Binding | Language |
| tail-calls | Procedures and Tail Calls | Language |
| macros | Macros | Language |
| continuations | Continuations | Language |
| errors | Errors and Exceptions | Language |
| modules | Libraries and Programs | Language |
| idioms | Idioms and Conventions | Language |
| implementations | Implementations and Portability | Reference |

### R7RS reference (`content/r7rs/`)

| id | title | group | identifiers |
|---|---|---|---|
| definitions | Definitions and Binding | Syntax | define, define-values, lambda, case-lambda, let (incl. named let), let\*, letrec, letrec\*, let-values, let\*-values, set!, quote, quasiquote, unquote, unquote-splicing, begin |
| conditionals | Conditionals and Iteration | Syntax | if, cond, case, else, =>, and, or, when, unless, do |
| macro-ref | Macros | Syntax | define-syntax, let-syntax, letrec-syntax, syntax-rules, syntax-error, `...`, `_` |
| library-ref | Libraries | Syntax | define-library (export, import, begin, include, include-ci, include-library-declarations, cond-expand inside libraries), import (only, except, prefix, rename), include, include-ci, cond-expand, features |
| equivalence | Equivalence and Booleans | Data types | eq?, eqv?, equal?, not, boolean?, boolean=? |
| numbers | Numbers | Data types | every numeric procedure in (scheme base), (scheme inexact), (scheme complex); number->string, string->number; exact->inexact and inexact->exact from (scheme r5rs) |
| lists | Pairs and Lists | Data types | done |
| symbols | Symbols | Data types | symbol?, symbol=?, symbol->string, string->symbol |
| chars | Characters | Data types | char procedures in (scheme base) and (scheme char) |
| strings | Strings | Data types | string procedures in (scheme base) and (scheme char), including string-map, string-for-each |
| vectors | Vectors | Data types | vector procedures incl. vector->string, string->vector, vector-map, vector-for-each |
| bytevectors | Bytevectors | Data types | bytevector procedures, utf8->string, string->utf8 |
| records | Records | Data types | define-record-type |
| control | Procedures and Control | Control | procedure?, apply, map, for-each, call-with-current-continuation (alias call/cc), values, call-with-values, dynamic-wind |
| exceptions | Exceptions | Control | with-exception-handler, raise, raise-continuable, error, error-object?, error-object-message, error-object-irritants, read-error?, file-error?, guard |
| parameters | Parameters | Control | make-parameter, parameterize |
| lazy | Lazy Evaluation | Control | delay, delay-force, force, make-promise, promise? |
| ports | Ports | Input & output | port predicates, current ports, file/string/bytevector ports, call-with-port, with-input-from-file, close procedures, file-exists?, delete-file |
| io | Reading and Writing | Input & output | read, read-char, peek-char, read-line, read-string, char-ready?, read-u8, peek-u8, u8-ready?, read-bytevector, read-bytevector!, eof-object, eof-object?, write, write-shared, write-simple, display, newline, write-char, write-string, write-u8, write-bytevector, flush-output-port |
| eval | Evaluation | System | eval, environment, scheme-report-environment, null-environment, interaction-environment, load |
| system | Process and Time | System | command-line, exit, emergency-exit, get-environment-variable, get-environment-variables, current-second, current-jiffy, jiffies-per-second |

`libraries` (Library Index) and `all` (Index A–Z) are generated.

### SRFI reference (`content/srfi/`)

Page id `srfi-N`, title `SRFI N: Name`, `lib: (srfi N)`, `imports: (srfi N)`,
`spec: [SRFI N](https://srfi.schemers.org/srfi-N/srfi-N.html)`.

| id | group |
|---|---|
| srfi-overview (About SRFIs) | (none) |
| srfi-1 List Library, srfi-4 Homogeneous Numeric Vectors, srfi-41 Streams, srfi-43 Vector Library, srfi-60 Integers as Bits, srfi-69 Basic Hash Tables, srfi-111 Boxes, srfi-113 Sets and Bags, srfi-125 Intermediate Hash Tables, srfi-128 Comparators, srfi-132 Sort Libraries, srfi-133 Vector Library (R7RS-compatible), srfi-151 Bitwise Operations, srfi-158 Generators and Accumulators, srfi-171 Transducers | Data |
| srfi-13 String Library, srfi-14 Character-set Library, srfi-28 Basic Format Strings, srfi-115 Regular Expressions, srfi-130 Cursor-based String Library | Strings & characters |
| srfi-2 and-let\*, srfi-8 receive, srfi-26 cut, srfi-42 Eager Comprehensions, srfi-71 Extended let, srfi-197 Pipeline Operators | Control & syntax |
| srfi-18 Multithreading, srfi-19 Time Data Types, srfi-27 Random Bits | Concurrency & time |
| srfi-37 args-fold, srfi-64 Testing | Tooling |

Availability in the two test implementations: Guile has 1, 2, 4, 8, 13, 14,
18, 19, 26, 27, 28, 37, 41, 42, 43, 60, 64, 69, 71, 111, 171, 197. Chibi has 1,
2, 8, 14, 18, 26, 27, 41, 64, 69, 111, 113, 115, 125, 128, 130, 132, 133, 151,
158. State availability in the intro only for these two; do not guess about
other implementations.

Older/newer SRFI pairs cover the same ground: 43 → 133, 60 → 151, 69 → 125,
13 → 130. Each page in a pair links to the other and says which to prefer
(the newer one, where available).

An SRFI page documents every procedure and form the SRFI defines. Its intro
says what the SRFI is for, what it overlaps with in R7RS (and which wins when
both are imported), and its status (final, superseded by…). Where an SRFI
procedure shares a name with an R7RS one (`map`, `member`, `string-copy`),
the entry states how it differs.
