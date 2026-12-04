---
title: Introduction
summary: What these docs cover, how to read a reference entry, and how to run Scheme programs.
group: Getting started
order: 1
---

This site documents Scheme as defined by the
[R7RS-small](https://small.r7rs.org/attachment/r7rs.pdf) report, along with the
most widely implemented SRFIs (Scheme Requests for Implementation). It is written
for engineers who already program in other languages and want to know exactly how
things behave, including argument order, edge cases, and the difference between
what is an error and what is merely unspecified.

## What is covered

- **Guides**, starting with [[tour:]] and [[coming-from:]], describe the
  language, including its syntax, evaluation rules, tail calls, macros,
  continuations, errors and libraries.
- **R7RS reference** pages document every procedure and syntactic form in the
  standard libraries. They are grouped by data type or task, as in [[lists:]],
  [[strings:]], [[control:]] and [[ports:]].
- **SRFI reference** pages document library extensions such as list utilities
  ([[srfi-1:]]), hash tables ([[srfi-69:]], [[srfi-125:]]), sorting
  ([[srfi-132:]]) and string libraries. [[srfi-overview:]] explains what SRFIs
  are and how to import them.

Implementation-specific extensions (Guile modules, chibi's `(chibi ...)`
libraries, Racket) are out of scope. [[implementations:]] covers where the major
implementations deviate from the report.

## Reading a reference entry

Each entry starts with one or more signature lines in the notation of the
report:

```text
(string-copy string) → string
(string-copy string start) → string
(string-copy string start end) → string
```

Each line shows one way to call the procedure. The argument names imply their
types:

| name | type |
|---|---|
| *obj* | any value |
| *list* | a proper list |
| *k* | an exact nonnegative integer |
| *z* | any number |
| *x* | a real number |
| *proc* | a procedure |
| *thunk* | a procedure of no arguments |

`arg ...` means zero or more arguments, and `arg1 arg2 ...` means one or more.
The type after `→` is what the procedure returns.

`→ unspecified` means the report does not define the return value. Implementations
return something (often a special "unspecified" or "void" object), but portable
code must not use it. For example, `(vector-set! v 0 'x)` and `(set! x 1)` both
have unspecified results.

For syntax, the signature shows the shape of the form rather than a call:

```text
(when test expr1 expr2 ...)
```

The badges next to the name give the kind of binding and the library it comes
from:

| badge | meaning |
|---|---|
| procedure | an ordinary procedure; arguments are evaluated before the call |
| syntax | a special form or macro; operands are not necessarily evaluated |
| parameter | a parameter object, called with no arguments to read its value; see [[parameterize]] |
| constant | a variable bound to a value |
| type | a record type or data type |
| auxiliary syntax | an identifier that only has meaning inside another form, such as `else` or `=>` |
| `(scheme base)` | the library that exports the name; a program must import it |

### Examples

Every example on this site is run as a test against Guile and chibi-scheme. An
example lists expressions together with their results, like this:

```scheme
(string-copy "hello" 1 3)   ;=> "el"
(car '())                   ;=> error
(display "hi")              ;-| hi
(floor/ 7 2)                ;=> (values 3 1)
(eq? 2.0 2.0)               ; unspecified
```

- `⇒ value` is the value the expression returns, in the form [[write]] prints it.
- `⇒ error` means an error is raised.
- `⊣ text` is what the expression prints to the current output port.
- `⇒ (values a b)` means the expression returns multiple values.
- A plain comment saying "unspecified" means the result varies between
  implementations and the example shows only that the call is legal.

Examples on a page share no state with each other unless they build on a
previous block. A definition without a result marker sets up the lines that
follow it.

### Errors: two different statements

The report distinguishes two situations, and so do these docs.

**"It is an error"** means the program is incorrect, and the behaviour is
undefined. An implementation may raise an exception, return a meaningless value,
or crash. Most implementations raise an exception for common cases such as
`(car '())`, but portable code cannot depend on it, and it cannot assume the
exception's type.

**"An error is signalled"** (or "raises") means the implementation is required to
raise an exception. The entry says which kind of object is raised, such as one
that satisfies [[error-object?]], [[file-error?]] or [[read-error?]]. You can rely
on this behaviour and catch the exception with [[guard]].

```scheme
(guard (e ((error-object? e) (error-object-message e)))
  (error "bad input" 42))                    ;=> "bad input"
(guard (e (#t 'caught))
  (vector-ref (vector 1 2) 5))               ;=> caught  ; raises here, not guaranteed
```

The docs also use these terms from the report:

- *Unspecified* means the result or effect is legal but not defined.
- *Newly allocated* means the result is a fresh object that is not `eqv?` to any
  existing one.
- A *literal constant* is a quoted datum or literal in source code. It must not be
  mutated.

## Running Scheme

The examples are tested with two R7RS implementations. Either is enough to follow
these docs.

- [chibi-scheme](https://synthcode.com/scheme/chibi/) is a small interpreter that
  tracks R7RS closely and ships many SRFIs.
- [Guile](https://www.gnu.org/software/guile/) is a compiler and VM with a large
  standard library. Passing `--r7rs` turns on R7RS reader syntax and library
  lookup.

### REPL

```text
$ chibi-scheme
> (map (lambda (x) (* x x)) '(1 2 3))
(1 4 9)

$ guile --r7rs
scheme@(guile-user)> (import (srfi 1))
scheme@(guile-user)> (iota 3)
$1 = (0 1 2)
```

The chibi REPL starts with the R7RS-small libraries imported. Guile's REPL starts
in Guile's own module with its built-in bindings, and you load R7RS or SRFI
libraries with `import`. In both REPLs, `(import (srfi 69))` makes a SRFI
available.

### Programs

A program is a file that begins with an `import` declaration. Nothing is bound
before the import, not even `define` or `+`.

```scheme no-test
;; hello.scm
(import (scheme base)
        (scheme write)
        (scheme process-context))

(define (greet name)
  (string-append "Hello, " name "."))

(let ((args (cdr (command-line))))
  (display (greet (if (null? args) "world" (car args))))
  (newline)
  (exit 0))
```

```text
$ chibi-scheme hello.scm Ada
Hello, Ada.
$ guile --r7rs hello.scm Ada
Hello, Ada.
```

[[command-line]] returns the script name followed by its arguments. Guile compiles
the script the first time it runs and prints a `;;; compiled` message to standard
error. If you want to skip compilation, add `--no-auto-compile`.

### Libraries on disk

A library named `(geometry shapes)` lives in `geometry/shapes.sld` under a
directory on the library search path. You can add a directory to the path with
`-I dir` in chibi or `-L dir` in Guile:

```text
$ chibi-scheme -I lib main.scm
$ guile --r7rs -L lib main.scm
```

See [[modules:]] for writing libraries and [[library-ref:]] for `define-library`.

## Specifications

- [R7RS-small](https://small.r7rs.org/attachment/r7rs.pdf) is the language
  report. Reference pages cite its sections in their headers.
- [R7RS-small errata](https://small.r7rs.org/wiki/R7RSSmallErrata/) lists
  corrections to the report.
- The [SRFI index](https://srfi.schemers.org/) has the full text of every SRFI,
  along with its status (final, withdrawn or draft).
- The [Guile R7RS support](https://www.gnu.org/software/guile/manual/html_node/R7RS-Support.html)
  page and the [chibi-scheme manual](https://synthcode.com/scheme/chibi/) describe
  implementation details and extensions.

Where an implementation differs from the report, the entry documents the
standard behaviour and marks the difference with a **Portability** callout.
