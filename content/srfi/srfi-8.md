---
title: "SRFI 8: receive"
summary: Binding the multiple values returned by an expression.
group: Control & syntax
order: 2
lib: (srfi 8)
imports: (srfi 8)
spec: [SRFI 8](https://srfi.schemers.org/srfi-8/srfi-8.html)
---

SRFI 8 defines `receive`, a binding form for multiple values. It predates R7RS
[[let-values]] and [[define-values]], which cover the same ground. You will
still see `receive` in older code and in the reference implementations of other
SRFIs, because it binds one set of values with less nesting. The SRFI is final,
and both Guile and chibi-scheme provide `(srfi 8)`.

```scheme
(receive (q r) (floor/ 17 5)
  (list q r))                               ;=> (3 2)
```

## Forms

@syntax receive
(receive formals expression body ...)

Evaluates *expression* and binds its values to *formals* for the *body*.

*formals* has the same shape as a [[lambda]] parameter list. A list such as
`(a b)` binds exactly two values, `(a b . rest)` binds two or more and puts the
extras in a list, and a bare identifier binds all of the values as a list. The form is equivalent to
`(call-with-values (lambda () expression) (lambda formals body ...))`. The
*body* is evaluated in tail position. It is an error if the number of values
does not match *formals*.

```scheme
(receive (a b) (values 1 2) (+ a b))                ;=> 3
(receive (a . rest) (values 1 2 3) (list a rest))   ;=> (1 (2 3))
(receive all (values 1 2 3) all)                    ;=> (1 2 3)
(receive all (values) all)                          ;=> ()
(receive (x) 42 x)                                  ;=> 42
```

An arity mismatch raises an error in both implementations:

```scheme
(receive (a b) (values 1 2 3) a)                   ;=> error
```

The R7RS equivalent of the first example is:

```scheme
(let-values (((q r) (floor/ 17 5)))
  (list q r))                               ;=> (3 2)
```

see: let-values, call-with-values, define-values
