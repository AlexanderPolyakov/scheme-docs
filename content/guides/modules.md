---
title: Libraries and Programs
summary: The structure of define-library, import sets, file layout for Guile and chibi, cond-expand, include, programs and scripts.
group: Language
order: 7
---

R7RS defines two kinds of top-level units, libraries and programs. A *library*
is a named unit, defined with [[define-library]], that declares what it exports
and what it imports. A *program* is a file that starts with one or more
[[import]] declarations, and its remaining forms run from top to bottom. The
reference entries for these forms are on the [[library-ref:]] page.

## Library names

A library name is a list of identifiers and exact nonnegative integers, such as
`(scheme base)`, `(srfi 1)` or `(myapp db pool)`. The standard reserves the
prefixes `(scheme …)` and `(srfi …)`. To avoid collisions, you should give your
own libraries a distinctive first component, such as a project or organisation
name.

## define-library

```scheme no-test
(define-library (geometry vec)
  (export make-vec vec? vec-x vec-y
          vec+
          (rename vec-scale vec*))
  (import (scheme base)
          (only (scheme inexact) sqrt))
  (begin
    (define-record-type vec
      (make-vec x y)
      vec?
      (x vec-x)
      (y vec-y))

    (define (vec+ a b)
      (make-vec (+ (vec-x a) (vec-x b)) (+ (vec-y a) (vec-y b))))

    (define (vec-scale k v)
      (make-vec (* k (vec-x v)) (* k (vec-y v))))

    (define (norm v)                      ; not exported
      (sqrt (+ (square (vec-x v)) (square (vec-y v)))))))
```

The body of `define-library` is a sequence of *library declarations*, in any
order, each of which may appear more than once:

| declaration | meaning |
|---|---|
| `(export spec ...)` | names visible to importers. `(rename internal external)` exports a binding under another name. |
| `(import set ...)` | libraries this library uses. Nothing is imported implicitly, including `(scheme base)`. |
| `(begin form ...)` | definitions and expressions |
| `(include "file" ...)` | the contents of the files, as if in a `begin` |
| `(include-ci "file" ...)` | as `include`, reading the files case-folded |
| `(include-library-declarations "file" ...)` | declarations (exports, imports) read from a file |
| `(cond-expand clause ...)` | declarations chosen by feature tests |

Some of the rules differ from other module systems:

- Everything that is not exported is private. Scheme has no `private` keyword,
  and an importer has no way to reach a binding that is not exported.
- An exported macro may expand into references to unexported bindings of its
  library, and hygiene makes sure those references resolve correctly.
- It is an error for an importer to `set!` or redefine an imported variable.
  To let importers change library state, export a procedure that does it.
- It is an error to import the same identifier from two libraries with different
  bindings, and to define an identifier that is also imported. You can resolve
  such conflicts with `except`, `rename` or `prefix`.
- A library is loaded at most once per program, however many times it is
  imported. A library must not import itself, directly or indirectly.
- The body is evaluated in order, so a definition may refer to a later definition
  only inside a procedure body, as in any Scheme body.

## Import sets

An import set names a library and can filter or rename its exports. There are
four modifiers, and they can be nested inside each other.

| form | result |
|---|---|
| `(only set id ...)` | only the listed identifiers |
| `(except set id ...)` | all but the listed identifiers |
| `(prefix set p)` | every identifier with `p` prepended |
| `(rename set (old new) ...)` | the listed identifiers renamed, the rest unchanged |

```scheme no-test
(import (scheme base)
        (only (scheme write) write display)
        (prefix (srfi 1) s1:)                       ; s1:fold, s1:any, ...
        (rename (only (srfi 69) hash-table-ref/default)
                (hash-table-ref/default href))
        (except (scheme char) char-foldcase))
```

The same import sets are accepted by [[environment]], which shows their effect
directly:

```scheme
(define env
  (environment '(prefix (only (scheme base) car cdr list) b:)))

(eval '(b:car (b:list 1 2)) env)   ;=> 1
(eval '(car (b:list 1 2)) env)     ;=> error
(eval 'b:cons env)                 ;=> error

(eval '(first (list 1 2))
      (environment '(rename (scheme base) (car first))))   ;=> 1
```

`prefix` is the usual way to use a large library without importing its names
unqualified, as with `(prefix (srfi 1) s1:)` when only a few list procedures
are needed and their names clash with [[map]] or [[member]].

## Programs

A program is a file whose first forms are `import` declarations, followed by
definitions and expressions. Nothing is available before the first `import`, so
a program that omits `(import (scheme base))` cannot even use `define`.

```scheme no-test
(import (scheme base)
        (scheme write)
        (scheme process-context)
        (geometry vec))

(define (main args)
  (let ((v (vec+ (make-vec 1 2) (make-vec 3 4))))
    (write (list (vec-x v) (vec-y v)))
    (newline)))

(main (command-line))
(exit 0)
```

R7RS has no `main` convention, and the top-level forms of a program run in
order. [[command-line]] returns the program name followed by the arguments.
[[exit]] reports success when called with no argument or with `#t`, and failure
when called with `#f`. If you pass an exact integer, it is used as the exit status
where the operating system supports that.

The REPL is not a program. Its top level allows redefinitions and imports at any
point, and each implementation documents its own rules for it.

## File layout

Neither the name of a library nor its location on disk is fixed by R7RS. The
convention shared by the test implementations (and most others) maps the name
`(a b c)` to the file `a/b/c.sld` under a directory on the library search path.

```text
project/
  lib/
    geometry/
      vec.sld          ; (geometry vec)
      vec-impl.scm     ; included by vec.sld
  bin/
    main.scm           ; program
```

### chibi-scheme

chibi searches its install directory, the directories listed in the
colon-separated `CHIBI_MODULE_PATH` variable, and directories given on the
command line. `-I dir` adds a directory to the front of the search path and
`-A dir` adds one to the end. Library files end in `.sld`.

```sh
chibi-scheme -I lib bin/main.scm
```

### Guile

Guile searches the directories in `%load-path`, which you can extend with
`-L dir` or `GUILE_LOAD_PATH`. The `--r7rs` option adds `.sld` to the recognised
extensions, so the same file tree works with Guile. Guile compiles imported files
to bytecode and caches them, and you can pass `--no-auto-compile` to skip the
cache.

```sh
guile --r7rs -L lib bin/main.scm
```

An R7RS library loaded by Guile becomes a Guile module, so Guile-specific code
can use it with `use-modules`, and R7RS code can import Guile modules such as
`(ice-9 match)` by the same names.

Other implementations use different extensions and search flags, and some, such
as CHICKEN and Gambit, require libraries to be compiled first. See
[[implementations:]] for details.

## include

[[include]] reads source files into a library body or program at expansion
time. This lets you keep the declarations in the `.sld` file and the code in a
`.scm` file, which editors and the module wrappers of other implementations can
share:

```scheme no-test
;; lib/geometry/vec.sld
(define-library (geometry vec)
  (export make-vec vec? vec-x vec-y vec+)
  (import (scheme base))
  (include "vec-impl.scm"))
```

A relative path is resolved against the directory of the file containing the
`include`.

> **Portability:** Guile 3.0 resolves the path relative to the library's name
> within the load path (`geometry/vec-impl.scm`) and interprets that path from the
> current directory. As a result, the include works only when the program is run
> from the load-path root. If your code must run from any directory under Guile,
> keep the definitions in the `.sld` file.

`include-ci` folds case while reading, which is useful for old code written in
mixed case. `include-library-declarations` reads export and import declarations,
so one file can list the exports for several implementation-specific libraries.

## cond-expand

[[cond-expand]] selects code according to *feature requirements*. Each clause
is a requirement followed by forms, and the forms of the first clause whose
requirement is true are used.

| requirement | true when |
|---|---|
| `identifier` | the identifier is in `(features)` |
| `(library name)` | the library is available |
| `(and req ...)`, `(or req ...)`, `(not req)` | combinations |
| `else` | always (last clause only) |

```scheme
(cond-expand (r7rs 'r7rs) (else 'other))                   ;=> r7rs
(cond-expand ((or chibi guile) 'tested) (else 'untested))  ;=> tested
(cond-expand ((and r7rs (not full-unicode)) 'ascii)
             (else 'unicode))                              ;=> unicode
(and (memq 'r7rs (features)) #t)                           ;=> #t
```

Inside `define-library`, `cond-expand` selects *declarations*, which is the
portable way to pick between libraries that provide the same functionality:

```scheme no-test
(define-library (myapp table)
  (export make-table table-ref table-set!)
  (import (scheme base))
  (cond-expand
    ((library (srfi 125))
     (import (srfi 125))
     (begin
       (define (make-table) (make-hash-table equal?))
       (define (table-ref t k d) (hash-table-ref/default t k d))
       (define (table-set! t k v) (hash-table-set! t k v))))
    ((library (srfi 69))
     (import (srfi 69))
     (begin
       (define (make-table) (make-hash-table equal?))
       (define (table-ref t k d) (hash-table-ref/default t k d))
       (define (table-set! t k v) (hash-table-set! t k v))))
    (else
     (begin
       (define (make-table) (list '()))
       (define (table-ref t k d)
         (cond ((assoc k (car t)) => cdr) (else d)))
       (define (table-set! t k v)
         (set-car! t (cons (cons k v) (car t))))))))
```

Outside a library, `cond-expand` can appear wherever a definition or expression
can, and the chosen forms are spliced into the surrounding code. If no clause
matches and there is no `else`, the result is unspecified, so you should always
provide an `else` clause, possibly one that raises a [[syntax-error]].

> **Portability:** Guile 3.0 accepts `(library …)` requirements in library
> declarations and in programs, but not in code evaluated with [[eval]].

The feature identifiers each implementation defines are listed in
[[implementations#feature-identifiers]].

## Running programs

```sh
chibi-scheme main.scm arg1 arg2
guile --r7rs main.scm arg1 arg2
```

Guile should be run with `--r7rs`, which switches the reader to R7RS syntax and
makes `define-library` files with the `.sld` extension loadable. Without it, Guile
starts in its own dialect.

### Scripts

chibi ignores a first line that starts with `#!`:

```scheme no-test
#!/usr/bin/env chibi-scheme
(import (scheme base) (scheme write) (scheme process-context))
(write (cdr (command-line)))
(newline)
```

Guile reads `#!` … `!#` as a block comment, so Guile scripts close the header on
the second line. `env -S` passes the extra arguments on the first line to `guile`:

```scheme no-test
#!/usr/bin/env -S guile --r7rs -s
!#
(import (scheme base) (scheme write) (scheme process-context))
(write (cdr (command-line)))
(newline)
```

In both cases, `(car (command-line))` is the script path as it was invoked, and
the rest of the list holds the arguments. If a script needs libraries from a
project directory, you can pass `-I dir` (chibi) or `-L dir` (Guile) on the `#!`
line, or set `CHIBI_MODULE_PATH` or `GUILE_LOAD_PATH` in the environment.
