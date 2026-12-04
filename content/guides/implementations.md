---
title: Implementations and Portability
summary: Major Scheme implementations, how R5RS, R6RS and R7RS relate, feature identifiers, SRFI availability, and what these docs test against.
group: Reference
order: 1
---

Scheme is a family of implementations that share a standard core. Programs that
stay inside R7RS-small and the SRFIs an implementation provides run unchanged,
but anything else, such as the FFI, threads, networking, the module search path
or the REPL, is implementation-specific.

## What these docs test against

Every example on this site is run under **Guile 3.0** and **chibi-scheme 0.12**
in R7RS mode. Each block runs in a fresh environment that contains only the
R7RS-small libraries and the libraries the page imports. Where either
implementation disagrees with the standard, the page documents the standard
behaviour and describes the deviation in a **Portability** callout. If an example
needs a library that one implementation lacks, it runs only on the other.

## Implementations

| implementation | description |
|---|---|
| Chez Scheme | R6RS implementation with an optimizing native-code compiler, also used as the back end of Racket CS. R7RS code needs a third-party compatibility layer. |
| Racket | A descendant of Scheme with its own language and libraries. R7RS is available as `#lang r7rs` through a third-party package. |
| Guile | The GNU extension language. It is embeddable, has a bytecode compiler and JIT, and supports R6RS and R7RS (`guile --r7rs`). |
| chibi-scheme | Small embeddable C implementation aimed at full R7RS-small conformance, with a large bundled set of SRFIs. |
| Gauche | R7RS implementation oriented to scripting, with an extensive standard library. |
| CHICKEN | Compiles Scheme to C and has a large package collection ("eggs"). R7RS support comes from the `r7rs` egg. |
| Gambit | Compiler to C (and other targets, including JavaScript) known for performance; supports R7RS. |
| Gerbil | A dialect built on Gambit with its own module and macro system. |
| Cyclone | Compiles R7RS to C, using the Cheney-on-the-MTA technique for tail calls and continuations. |
| Loko | R6RS and R7RS implementation that compiles to native code and can run without an operating system. |
| MIT/GNU Scheme | Long-standing implementation with a native-code compiler, closely associated with SICP; supports R7RS. |
| STklos | R7RS implementation with a CLOS-style object system. |
| Kawa | Runs on the JVM, compiling Scheme to Java bytecode, with Java interoperation. |
| LIPS | Scheme interpreter written in JavaScript for browsers and Node.js, following R7RS. |

These implementations differ in how closely they conform to R7RS, in which SRFIs
they provide, and in what they do in "it is an error" situations, so you should
check the documentation for the implementation and version you use.

## The standards

The reports are named R*n*RS, "Revised*n* Report on the Algorithmic Language
Scheme".

- **R5RS** (1998) defined a small language that lacked a module system,
  exception handling and records. Every library feature was left to
  implementations, which is why the SRFI process exists.
- **R6RS** (2007) defined a much larger language that added libraries, records,
  exceptions and conditions, Unicode, bytevectors, hash tables and `syntax-case`.
  Several major implementations adopted it (Chez Scheme, Guile, Loko, and Racket
  through `#lang r6rs`), but many others did not.
- **R7RS-small** (2013) returned to a small core closer to R5RS, while adding
  libraries ([[define-library]]), exceptions, records, parameters, bytevectors,
  `case-lambda` and string ports. It is the language these docs cover and the
  one most implementations now support.
- **R7RS-large** is an ongoing effort to define a larger standard library on top
  of R7RS-small, largely by adopting existing SRFIs. It is not finished and is
  not covered here except through the SRFIs themselves.

R6RS and R7RS libraries are not interchangeable. R6RS uses a `library` form with
different syntax and semantics from the `define-library` form of R7RS.
Implementations that support both standards (Guile, Loko) accept both forms.

R7RS-small is split into libraries so that small implementations can omit
parts. Only `(scheme base)` is required, and the others (`(scheme char)`,
`(scheme complex)`, `(scheme file)`, `(scheme lazy)` and so on) are optional,
though both test implementations provide all of them. The
[[libraries|Library Index]] lists what each contains.

## Feature identifiers

[[cond-expand]] tests *feature identifiers*, which [[features]] lists. R7RS
defines a set of standard identifiers, and an implementation reports the ones that
apply to it, plus its own name.

| identifier | meaning |
|---|---|
| `r7rs` | R7RS-small is supported |
| `exact-closed` | all algebraic operations except `/` produce exact results from exact arguments |
| `exact-complex` | exact complex numbers |
| `ieee-float` | inexact numbers are IEEE 754 binary floating point |
| `full-unicode` | all Unicode characters are supported in characters and strings |
| `ratios` | `/` with exact arguments produces exact rationals |
| `posix`, `windows` | operating system interface |
| `unix`, `darwin`, `gnu-linux`, `bsd`, `freebsd`, `solaris`, ... | operating system flavour |
| `i386`, `x86-64`, `ppc`, `sparc`, `jvm`, `clr`, `llvm`, ... | CPU or virtual machine |
| `ilp32`, `lp64`, `ilp64` | data model |
| `big-endian`, `little-endian` | byte order |
| `srfi-N` | SRFI *N* is supported |
| implementation name, name-version | for example `chibi`, `guile-3` |

The two test implementations report the following features on a 64-bit Linux system.

| | features |
|---|---|
| Guile 3.0 | `r7rs` `r6rs` `r5rs` `exact-closed` `ieee-float` `full-unicode` `ratios` `little-endian` `guile` `guile-2` `guile-2.2` `guile-3` `guile-3.0`, and `srfi-N` for a selection of SRFIs |
| chibi 0.12 | `r7rs` `ratios` `complex` `full-unicode` `little-endian` `linux` `x86_64` `chibi` `chibi-0.12.0` and build options such as `threads` and `modules` |

The lists are incomplete in practice. Guile reports no operating-system or CPU
identifiers, chibi uses `linux` and `x86_64` rather than the R7RS names
`gnu-linux` and `x86-64`, and neither reports every SRFI it provides as a
`srfi-N` feature. To test whether a library exists, use a `(library …)`
requirement instead of a feature, as in this [[define-library]] fragment:

```scheme no-test
(cond-expand
  ((library (srfi 125)) (import (srfi 125)))
  ((library (srfi 69))  (import (srfi 69)))
  (else (begin (syntax-error "no hash table library"))))
```

```scheme
(cond-expand ((or chibi guile) 'tested) (else 'untested))   ;=> tested
(cond-expand (full-unicode 'unicode) (else 'ascii))         ;=> unicode
```

## SRFI availability

SRFIs (Scheme Requests for Implementation) are community specifications for
libraries and syntax, described in [[srfi-overview:]]. Each implementation
provides its own selection, in some cases under its own library names. The R7RS
convention is to name them `(srfi N)`, and both test implementations follow it.

| SRFI | Guile 3.0 | chibi 0.12 |
|---|---|---|
| 1 List Library | yes | yes |
| 2 `and-let*` | yes | yes |
| 4 Homogeneous numeric vectors | yes | |
| 8 `receive` | yes | yes |
| 13 String Library | yes | |
| 14 Character sets | yes | yes |
| 18 Multithreading | yes | yes |
| 19 Time | yes | |
| 26 `cut` | yes | yes |
| 27 Random bits | yes | yes |
| 28 Format strings | yes | |
| 37 `args-fold` | yes | |
| 41 Streams | yes | yes |
| 42 Eager comprehensions | yes | |
| 43 Vector Library | yes | |
| 60 Integers as bits | yes | |
| 64 Testing | yes | yes |
| 69 Hash tables | yes | yes |
| 71 Extended `let` | yes | |
| 111 Boxes | yes | yes |
| 113 Sets and bags | | yes |
| 115 Regular expressions | | yes |
| 125 Hash tables | | yes |
| 128 Comparators | | yes |
| 130 Cursor-based strings | | yes |
| 132 Sorting | | yes |
| 133 Vector Library | | yes |
| 151 Bitwise operations | | yes |
| 158 Generators and accumulators | | yes |
| 171 Transducers | yes | |
| 197 Pipeline operators | yes | |

The table covers the SRFIs documented on this site. Both implementations provide
others, and other implementations provide different sets. Where a newer SRFI
supersedes an older one (69 → 125, 43 → 133, 60 → 151, 13 → 130), you should
prefer the newer one and use `cond-expand` to fall back to the older one.

## Writing portable code

- Import only R7RS-small libraries and SRFIs, and keep any
  implementation-specific libraries behind a `cond-expand` in one module.
- Do not rely on "it is an error" behaviour, including the type and message
  of the condition raised for a primitive misuse ([[errors:]]).
- Do not rely on unspecified results, such as the value of [[set!]], the order in
  which procedure arguments are evaluated, or [[eq?]] on numbers and characters.
- Keep each library in its own `.sld` file under a directory tree that mirrors
  its name ([[modules#file-layout]]).
- Run the test suite on at least two implementations. Differences show up
  quickly, and most of them are in error handling and in the optional libraries.
