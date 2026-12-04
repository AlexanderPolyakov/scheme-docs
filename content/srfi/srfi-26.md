---
title: "SRFI 26: cut and cute"
summary: Partial application by specialising parameters with slot markers.
group: Control & syntax
order: 3
lib: (srfi 26)
imports: (srfi 26)
spec: [SRFI 26](https://srfi.schemers.org/srfi-26/srfi-26.html)
---

SRFI 26 defines `cut` and `cute`, which build a procedure from a call expression
in which some positions are left open. For example, `(cut cons <> '())` is
equivalent to `(lambda (x) (cons x '()))`. Each `<>` becomes a parameter, in
left-to-right order, and a final `<...>` collects any remaining arguments. The
forms do not curry, so the resulting procedure takes all of its arguments at
once. The SRFI is final, and both Guile and chibi-scheme provide `(srfi 26)`.

```scheme
(map (cut * 2 <>) '(1 2 3))                 ;=> (2 4 6)
(map (cut list 'x <> 'y <>) '(1 2) '(3 4))  ;=> ((x 1 y 3) (x 2 y 4))
(map (cut assq <> '((a . 1) (c . 3))) '(a b c))   ;=> ((a . 1) #f (c . 3))
```

## Forms

@syntax cut
(cut slot-or-expr slot-or-expr ...)

Returns a procedure that calls the expression with its arguments substituted for the `<>` slots.

Each `<>` becomes one required parameter, filled left to right. If the last
position is `<...>`, the procedure accepts any number of further arguments and
appends them to the call. The operator position may itself be a slot. The
non-slot expressions, including the operator, are evaluated each time the
resulting procedure is called rather than once when it is created. If there are
no slots, `cut` produces a thunk.

```scheme
((cut cons <> '()) 1)                       ;=> (1)
((cut - <> 1) 10)                           ;=> 9
((cut - 1 <>) 10)                           ;=> -9
((cut list 1 <...>) 2 3 4)                  ;=> (1 2 3 4)
((cut <> 3 4) +)                            ;=> 7
((cut list))                                ;=> ()
((cut cons <> '()) 1 2)                     ;=> error
```

The following example shows that non-slot expressions are evaluated again on
every call:

```scheme
(define n 0)
(define next (cut + 1 (begin (set! n (+ n 1)) n)))
(next)                                      ;=> 2
(next)                                      ;=> 3
```

see: cute, lambda

@syntax cute
(cute slot-or-expr slot-or-expr ...)

Returns a procedure as [[cut]] does, but evaluates the non-slot expressions once, when the procedure is created.

The values are captured in the closure, as with
`(let ((a expr) ...) (lambda (x ...) ...))`. This is useful when an argument is
expensive to compute, or when the procedure should see the values as they were
at creation time. The
evaluation order of the non-slot expressions is unspecified.

```scheme
(define n 0)
(define next (cute + 1 (begin (set! n (+ n 1)) n)))
(next)                                      ;=> 2
(next)                                      ;=> 2
n                                           ;=> 1
```

```scheme
(define x 10)
(define f (cute + x <>))
(define g (cut + x <>))
(set! x 100)
(list (f 1) (g 1))                          ;=> (11 101)
```

see: cut
