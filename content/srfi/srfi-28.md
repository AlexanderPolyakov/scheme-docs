---
title: "SRFI 28: Basic Format Strings"
summary: A minimal format procedure with the ~a, ~s, ~% and ~~ directives.
group: Strings & characters
order: 3
lib: (srfi 28)
spec: [SRFI 28](https://srfi.schemers.org/srfi-28/srfi-28.html)
imports: (srfi 28)
---

SRFI 28 defines one procedure, `format`, which builds a string from a template
and arguments. It is the common subset of the many `format` procedures found
in Scheme systems, and it is deliberately small. It supports four directives,
and it cannot set field widths, format numbers or write to a port. The SRFI is
final (2002). Of the two implementations these docs are tested on, Guile
provides it and chibi does not.

```scheme
(format "~a + ~a = ~a" 1 2 (+ 1 2))   ;=> "1 + 2 = 3"
```

For number formatting, column alignment or writing directly to a port, use
[SRFI 48](https://srfi.schemers.org/srfi-48/srfi-48.html) (Intermediate Format
Strings), whose `format` accepts SRFI 28 templates, or an implementation's own
formatter. Guile's `(ice-9 format)` implements the Common Lisp `format`
directives and chibi provides the `(chibi show)` combinators, but neither is
portable.

## Formatting

@proc format
(format format-string obj ...) → string

Returns a new string made from *format-string* by replacing each directive with its expansion.

A directive is a tilde followed by one character:

| Directive | Expansion |
|---|---|
| `~a` | The next *obj* as written by [[display]]. |
| `~s` | The next *obj* as written by [[write]]. |
| `~%` | A newline. |
| `~~` | A single `~`. |

Each `~a` or `~s` directive takes the next *obj* argument in order. It is an
error if there are fewer *obj* arguments than `~a` and `~s` directives. The SRFI
does not say what happens with extra arguments, other directives (including
uppercase `~A` and `~S`) or a trailing lone `~`. Implementations differ here,
and Guile raises an error for extra arguments and unknown directives.

```scheme
(format "Hello, ~a" "World")                 ;=> "Hello, World"
(format "~a ~s" "x" "x")                     ;=> "x \"x\""
(format "~a ~s" #\x #\x)                     ;=> "x #\\x"
(format "~a" '(1 "a" #\b))                   ;=> "(1 a b)"
(format "Error: ~s~%" '(one "two" 3))        ;=> "Error: (one \"two\" 3)\n"
(format "100~~")                             ;=> "100~"
(format "")                                  ;=> ""
(format "~a and ~a" 1)                       ;=> error
```

The first argument is the template. SRFI 48, Common Lisp and Guile's native
`format` take a destination (`#f`, `#t` or a port) as their first argument, so
that call form is an error here:

```scheme
(format #f "~a" 1)                           ;=> error
```

To print the result, pass it to [[display]]:

```scheme
(display (format "~a items~%" 3))            ;-| 3 items
```
