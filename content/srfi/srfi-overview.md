---
title: About SRFIs
nav_title: About SRFIs
summary: What SRFIs are, how to import them, and which ones each tested implementation provides.
order: 0
---

A SRFI (Scheme Request for Implementation) is a numbered library or language
extension specification published at [srfi.schemers.org](https://srfi.schemers.org/).
R7RS-small deliberately leaves out many facilities, such as list and string
utilities, hash tables, sorting, threads, regular expressions and testing, and
SRFIs fill those gaps. Each SRFI has a final text and usually a portable
reference implementation, and each Scheme implementation chooses which SRFIs to
ship.

## Importing

In R7RS implementations, an SRFI is a library named `(srfi N)`.

```scheme no-test
(import (scheme base)
        (srfi 1)                      ; list library
        (only (srfi 13) string-join)  ; one name from the string library
        (prefix (srfi 69) ht:))       ; ht:make-hash-table, ...
```

R6RS implementations spell the name `(srfi :1)`, and Guile also accepts its
native module name `(srfi srfi-1)`. If more than one library would do, you can
use [[cond-expand]] to choose between them.

```scheme no-test
(cond-expand
  ((library (srfi 125)) (import (srfi 125)))
  ((library (srfi 69))  (import (srfi 69)))
  (else (error "no hash table library")))
```

## Name clashes with R7RS

Several SRFIs export names that `(scheme base)` also exports, usually with
extended behaviour. For example:

- SRFI 1 exports `map`, `for-each`, `member` and `assoc`.
- SRFI 13 exports `string-copy`, `string-map`, `string-for-each` and
  `string-fill!`.
- SRFI 43 and SRFI 133 export `vector-map` and `vector-copy`.

R7RS makes it an error to import one identifier with two different bindings.
Many implementations avoid the conflict by re-exporting a single binding from
both libraries, and others use the binding from the later import, so a clash can
go unnoticed on one implementation and fail on another. To avoid this, exclude
the names from one of the libraries explicitly.

```scheme no-test
(import (except (scheme base) map for-each member assoc)
        (srfi 1))
```

## Which SRFI to choose

Several areas are covered by both an older and a newer SRFI. Where the newer one
is available, it is the better choice.

| Area | Older | Newer |
|---|---|---|
| Vectors | [[srfi-43:]] (index passed to callbacks) | [[srfi-133:]] |
| Hash tables | [[srfi-69:]] | [[srfi-125:]] with [[srfi-128:]] comparators |
| Bit operations | [[srfi-60:]] | [[srfi-151:]] |
| Strings | [[srfi-13:]] (indexes) | [[srfi-130:]] (cursors) |
| Lazy sequences | [[srfi-41:]] streams | [[srfi-158:]] generators |

Several SRFIs became part of R7RS-small, so in R7RS code you do not need to
import them. These are SRFI 6 (string ports), 9 (records), 11 (`let-values`),
16 (`case-lambda`), 23 (`error`), 34 (exceptions), 39 (parameters), 45 (lazy
promises) and 87 (`=>` in `case`).

## Availability in the tested implementations

Every example on this site runs under Guile 3.0 and chibi-scheme 0.12. A block
that imports an SRFI runs on whichever of the two provides it.

| SRFI | Title | Guile | Chibi |
|---|---|:-:|:-:|
| [[srfi-1:]] | List Library | ✓ | ✓ |
| [[srfi-2:]] | `and-let*` | ✓ | ✓ |
| [[srfi-4:]] | Homogeneous Numeric Vectors | ✓ | |
| [[srfi-8:]] | `receive` | ✓ | ✓ |
| [[srfi-13:]] | String Library | ✓ | |
| [[srfi-14:]] | Character-set Library | ✓ | ✓ |
| [[srfi-18:]] | Multithreading | ✓ | ✓ |
| [[srfi-19:]] | Time Data Types | ✓ | |
| [[srfi-26:]] | `cut` and `cute` | ✓ | ✓ |
| [[srfi-27:]] | Sources of Random Bits | ✓ | ✓ |
| [[srfi-28:]] | Basic Format Strings | ✓ | |
| [[srfi-37:]] | `args-fold` | ✓ | |
| [[srfi-41:]] | Streams | ✓ | ✓ |
| [[srfi-42:]] | Eager Comprehensions | ✓ | |
| [[srfi-43:]] | Vector Library | ✓ | |
| [[srfi-60:]] | Integers as Bits | ✓ | |
| [[srfi-64:]] | Testing | ✓ | ✓ |
| [[srfi-69:]] | Basic Hash Tables | ✓ | ✓ |
| [[srfi-71:]] | Extended `let` | ✓ | |
| [[srfi-111:]] | Boxes | ✓ | ✓ |
| [[srfi-113:]] | Sets and Bags | | ✓ |
| [[srfi-115:]] | Regular Expressions | | ✓ |
| [[srfi-125:]] | Intermediate Hash Tables | | ✓ |
| [[srfi-128:]] | Comparators | | ✓ |
| [[srfi-130:]] | Cursor-based String Library | | ✓ |
| [[srfi-132:]] | Sort Libraries | | ✓ |
| [[srfi-133:]] | Vector Library | | ✓ |
| [[srfi-151:]] | Bitwise Operations | | ✓ |
| [[srfi-158:]] | Generators and Accumulators | | ✓ |
| [[srfi-171:]] | Transducers | ✓ | |
| [[srfi-197:]] | Pipeline Operators | ✓ | |

Other implementations ship different sets of SRFIs. To find out which ones an
implementation provides, check its manual or test with
`(cond-expand ((library (srfi N)) ...))`.
