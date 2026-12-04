---
title: Libraries
summary: define-library, import sets, include, cond-expand feature requirements and the standard feature identifiers.
group: Syntax
order: 4
lib: (scheme base)
spec: [R7RS §4.2.1, §5.1, §5.2, §5.6, Appendix B](https://small.r7rs.org/attachment/r7rs.pdf)
---

A *library* is a named unit of code with an explicit export list. A *program* is
a sequence of [[import]] declarations followed by definitions and expressions.
Nothing is in scope in a program or library until it has been imported. That
includes [[define]] and [[lambda]], which come from `(scheme base)`.

```scheme no-test
;; file: hello.scm (a program)
(import (scheme base)
        (scheme write))
(display "hello")
(newline)
```

A *library name* is a list of identifiers and exact nonnegative integers, such as
`(scheme base)`, `(srfi 1)` or `(myapp util strings)`. Names beginning with
`scheme` are reserved for the standard, and names beginning with `srfi` are
reserved for SRFI implementations. How a name maps to a file is
implementation-defined. Guile (with `--r7rs`) and chibi-scheme look for
`myapp/util/strings.sld` under their load path, which you extend with `-L` and
`-I` respectively. See the [[modules:]] guide for project layout.

## Imported bindings

Imported bindings are immutable, so it is an error to [[set!]] an imported
variable or to redefine it with [[define]] in a program or library.

It is also an error to import the same identifier from two libraries with
different bindings. Importing the same binding through two libraries is allowed,
which happens when one library re-exports the other's binding. To resolve a real
conflict, use an import set such as [[except]] or [[prefix]].

## Loading

A library is loaded, and its body run in textual order, before any program or
library that uses its bindings is evaluated. An implementation may load a library
more than once if it is imported by several programs or libraries, so a library
body should not depend on running exactly once.

`define-library` and `import` are not bindings exported by any library. They are
recognized by the program and library syntax itself. [[include]], [[include-ci]],
[[cond-expand]] and [[features]] are exported by `(scheme base)`.

## Programs and libraries

@syntax import
(import import-set ...)
lib: program syntax

Makes the bindings of each *import-set* available in the enclosing program or library.

An *import-set* is either a library name or one of the forms [[only]],
[[except]], [[prefix]] and [[rename]]. Each of these forms takes another import
set and filters or renames its identifiers, so they can be nested. In a program,
all `import` declarations come before any other form. Inside [[define-library]],
`import` is a library declaration. At a REPL, it may appear at any time.

```scheme no-test
(import (scheme base)
        (only (scheme write) display write)
        (prefix (srfi 1) s1:)
        (rename (scheme char) (char-upcase upcase)))

(display (s1:fold + 0 '(1 2 3)))   ; prints 6
(write (upcase #\a))               ; prints #\A
```

Nested import sets are applied from the inside out:

```scheme no-test
(import (prefix (only (srfi 1) fold reduce) list:))
;; binds list:fold and list:reduce only

(import (rename (except (scheme base) car cdr)
                (list-ref nth)))
;; everything from (scheme base) except car and cdr; list-ref is available as nth
```

see: define-library, only, except, prefix, rename

@syntax define-library
(define-library library-name declaration ...)
lib: program syntax

Defines a library named *library-name* from a sequence of library declarations.

Each *declaration* is one of the following:

| Declaration | Meaning |
|---|---|
| `(export export-spec ...)` | Makes the listed bindings visible to importers. |
| `(import import-set ...)` | Brings bindings into the library body; see [[import]]. |
| `(begin body ...)` | The library body, made of definitions and expressions. |
| `(include filename ...)` | Reads the files as a `begin` body; see [[include]]. |
| `(include-ci filename ...)` | Like `include`, but with case folding. |
| `(include-library-declarations filename ...)` | Reads further declarations from files. |
| `(cond-expand clause ...)` | Selects declarations by feature; see [[cond-expand]]. |

Declarations may appear in any order and any number of times, and all bodies
share one scope. Only identifiers listed by `export` are visible to importers. All
other definitions, including those produced by macro expansion, are private.
Because macros are hygienic, a macro exported from a library can expand to
references to the library's private bindings, and those references work
correctly.

```scheme no-test
;; file: geometry/vec.sld
(define-library (geometry vec)
  (export make-vec vec-x vec-y vec+
          (rename vec-scale scale))
  (import (scheme base))
  (begin
    (define-record-type vec
      (make-vec x y)
      vec?
      (x vec-x)
      (y vec-y))
    (define (vec+ a b)
      (make-vec (+ (vec-x a) (vec-x b))
                (+ (vec-y a) (vec-y b))))
    (define (vec-scale v k)
      (make-vec (* k (vec-x v)) (* k (vec-y v))))))
```

```scheme no-test
(import (scheme base) (geometry vec))
(vec-x (scale (vec+ (make-vec 1 2) (make-vec 3 4)) 10))  ; 40
(vec? (make-vec 0 0))   ; error: vec? is not exported
```

The library body can also be kept in a separate file:

```scheme no-test
(define-library (geometry vec)
  (export make-vec vec-x vec-y vec+ scale)
  (import (scheme base))
  (include "vec-impl.scm"))
```

### Export specs

An *export-spec* is either an identifier defined in or imported into the library,
or `(rename internal external)`, which exports *internal* under the name
*external*. It is an error to export an identifier that is not bound in the
library, or to export two different bindings under one name. A library may
re-export bindings it imports.

see: import, include-library-declarations, cond-expand

@syntax include-library-declarations
(include-library-declarations filename1 filename2 ...)
lib: library declaration

Reads library declarations from files and splices them into the enclosing [[define-library]].

This form is valid only as a declaration of `define-library`. Each file contains
declarations such as `export`, `import` and `begin`, rather than definitions. It
is useful for sharing one export or import list between several libraries. File
names are resolved as for [[include]].

```scheme no-test
;; file: common-imports.scm
(import (scheme base) (scheme write) (srfi 1))

;; file: myapp/report.sld
(define-library (myapp report)
  (include-library-declarations "../common-imports.scm")
  (export print-report)
  (begin
    (define (print-report xs)
      (for-each (lambda (x) (write x) (newline)) (delete-duplicates xs)))))
```

see: define-library, include

## Import sets

@aux only
(only import-set identifier ...)
lib: import set

Imports only the listed *identifier*s from *import-set*.

It is an error if an *identifier* is not exported by *import-set*.

```scheme no-test
(import (only (scheme base) define lambda if +))
(import (only (srfi 1) fold iota))
```

see: except, import

@aux except
(except import-set identifier ...)
lib: import set

Imports everything from *import-set* except the listed *identifier*s.

You can use it to avoid a conflict, or to replace a standard binding with your
own definition. It is an error if an *identifier* is not exported by *import-set*.

```scheme no-test
(import (except (scheme base) map for-each)
        (only (srfi 1) map for-each))
```

see: only, import

@aux prefix
(prefix import-set prefix-identifier)
lib: import set

Imports every identifier of *import-set* with *prefix-identifier* prepended to its name.

The prefix is an identifier rather than a string. If you want a separator such
as `:`, `/` or `-`, include it in the prefix.

```scheme no-test
(import (scheme base) (prefix (srfi 69) ht:))
(define t (ht:make-hash-table))
(ht:hash-table-set! t 'a 1)
```

see: rename, import

@aux rename
(rename import-set (identifier1 identifier2) ...)
(rename internal external)
lib: import set

Imports *import-set* with each *identifier1* renamed to *identifier2*.

Other identifiers pass through unchanged. It is an error if an *identifier1* is
not exported by *import-set*. In an [[define-library]] `export` list, the second
form exports the binding *internal* under the name *external*.

```scheme no-test
(import (rename (scheme base)
                (list-ref nth)
                (string-append ++)))
(nth '(a b c) 1)        ; b
(++ "a" "b")            ; "ab"
list-ref                ; error: unbound, renamed to nth
```

see: prefix, define-library, import

## Inclusion

@syntax include
(include filename1 filename2 ...)
(include-ci filename1 filename2 ...)
alias: include-ci

Reads the forms in the named files and replaces itself with `(begin form ...)`.

Each *filename* is a string literal. Inclusion happens at expansion time, so the
included code is in the lexical scope of the `include` form. The search path is
implementation-defined. Guile and chibi-scheme resolve a relative name against the
directory of the library file when the `include` is inside a library, and against
the current directory when it is in a program. `include-ci` reads the files as if
each began with `#!fold-case`, so identifiers and character names are folded to
lower case. Both forms work at top level, in a body and as a [[define-library]]
declaration.

```scheme no-test
;; file: consts.scm
(define pi 3.14159)
(define tau (* 2 pi))

;; file: main.scm
(import (scheme base) (scheme write))
(include "consts.scm")
(display tau)        ; prints 6.28318
```

```scheme no-test
(define (area r)
  (include "area-formula.scm"))   ; file contains: (* pi r r)
```

> **Portability:** Guile 3.0 does not fold case in `include-ci` and reads the
> file as `include` would. To get the same result on both implementations, write
> included files in lower case, or put `#!fold-case` at the top of the file, which
> both implementations honour.

see: include-library-declarations, load

## Feature tests

@syntax cond-expand
(cond-expand (feature-requirement body ...) ... (else body ...))

Expands to the body of the first clause whose *feature requirement* is satisfied.

The test happens at expansion time. The other clauses are discarded without being
expanded, so they may contain code that does not compile on this implementation.
Inside [[define-library]], the bodies are library declarations. Elsewhere they are
definitions or expressions, and they are spliced into the surrounding code as with
[[begin]].

A *feature-requirement* is one of the following:

| Requirement | Satisfied when |
|---|---|
| *identifier* | the identifier is in the list returned by [[features]] |
| `(library name)` | the library *name* can be imported |
| `(and req ...)` | every *req* is satisfied; `(and)` always is |
| `(or req ...)` | some *req* is satisfied; `(or)` never is |
| `(not req)` | *req* is not satisfied |

`else` may only be the last clause. If no clause matches and there is no `else`,
the result is unspecified, and Guile signals a syntax error in that case.

```scheme
(cond-expand (r7rs 'r7rs) (else 'other))              ;=> r7rs
(cond-expand
  ((and r7rs (not no-such-feature)) 'ok)
  (else 'fallback))                                    ;=> ok
(cond-expand
  ((or no-such-feature full-unicode) 'unicode)
  (else 'ascii))                                       ;=> unicode
(cond-expand
  (no-such-feature (this would not even compile))
  (else 'skipped))                                     ;=> skipped
```

```scheme skip=guile
(cond-expand
  ((library (scheme base)) 'have-base)
  (else 'no-base))                                     ;=> have-base
(cond-expand
  ((library (no such library)) 'found)
  (else 'missing))                                     ;=> missing
```

> **Portability:** In Guile 3.0, a `(library name)` requirement in a
> `cond-expand` outside `define-library` raises an error when *name* does not
> exist, instead of evaluating to false. Inside `define-library` it works as
> specified, so library tests are best placed in library declarations.

The following example shows a typical portability shim inside a library:

```scheme no-test
(define-library (myapp compat)
  (export hash-table-ref/default)
  (cond-expand
    ((library (srfi 125)) (import (srfi 125)))
    ((library (srfi 69))  (import (srfi 69)))
    (else (import (scheme base))
          (include "fallback-hash.scm"))))
```

see: features, else

@proc features
(features) → list

Returns the list of feature identifiers that [[cond-expand]] treats as satisfied.

The order of the list is unspecified. R7RS Appendix B defines the following
standard identifiers:

| Identifier | Meaning |
|---|---|
| `r7rs` | All R7RS features are supported. |
| `exact-closed` | Exact `+`, `-`, `*` and `/` (except division by zero) return exact results. |
| `exact-complex` | Exact complex numbers are supported. |
| `ieee-float` | Inexact numbers are IEEE 754 binary floating point. |
| `full-unicode` | All Unicode characters can be represented as characters. |
| `ratios` | `/` with exact arguments returns an exact result when the divisor is nonzero. |
| `posix`, `windows` | Operating system interface. |
| `unix`, `darwin`, `gnu-linux`, `bsd`, `freebsd`, `solaris`, ... | Operating system flavour. |
| `i386`, `x86-64`, `ppc`, `sparc`, `jvm`, `clr`, `llvm`, ... | CPU or virtual machine architecture. |
| `ilp32`, `lp64`, `ilp64`, ... | C memory model. |
| `big-endian`, `little-endian` | Byte order. |
| *name*, *name-version* | The implementation name and version, such as `chibi` or `guile-3.0`. |

```scheme
(and (memq 'r7rs (features)) #t)          ;=> #t
(list? (features))                        ;=> #t
(and (memq 'no-such-feature (features)) #t) ;=> #f
```

> **Portability:** Implementations report different subsets. Guile 3.0 reports
> `r7rs`, `exact-closed`, `ieee-float`, `full-unicode`, `ratios`, the byte order
> and `guile`, `guile-3`, `guile-3.0`, plus `srfi-N` identifiers, but no
> operating system or CPU features. chibi-scheme 0.12 reports `r7rs`, `ratios`,
> `full-unicode`, the byte order and `chibi`, and spells the platform features
> `linux` and `x86_64` rather than `gnu-linux` and `x86-64`. Where possible,
> test with `(library ...)`, which does not depend on how features are named.

see: cond-expand
