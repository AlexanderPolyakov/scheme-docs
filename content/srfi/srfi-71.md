---
title: SRFI 71: Extended let
summary: let, let* and letrec that bind multiple values directly, plus uncons, unlist, unvector and values->list.
group: Control & syntax
order: 5
lib: (srfi 71)
spec: [SRFI 71](https://srfi.schemers.org/srfi-71/srfi-71.html)
imports: (srfi 71)
links: srfi-8, definitions
---

SRFI 71 replaces `let`, `let*` and `letrec` with versions whose binding clauses
can receive several values. To bind more than one value, list the variables
before the expression in the clause:

```scheme
(let ((q r (floor/ 17 5)))
  (list q r))                            ;=> (3 2)
```

A binding clause can take any of the following forms:

| Clause | Receives |
|---|---|
| `(var ... expr)` | exactly as many values as variables (at least one variable) |
| `((values var ...) expr)` | exactly as many values as variables, including zero |
| `((values var ... . rest) expr)` | at least as many values; the extra ones as a fresh list in *rest* |

`(var expr)` is the one-variable case of the first form, so every R7RS `let`
is a valid SRFI 71 `let` with the same meaning. If the number of values does not
match the clause, an error is raised, as it would be with [[call-with-values]].
Named `let` is unchanged, and each of its bindings still takes exactly one value.

Compared with R7RS [[let-values]], a clause needs one pair of parentheses fewer,
and you can mix single-value and multiple-value clauses in the same form. The
`values` that appears in a clause is the ordinary `values` binding, used here as
a keyword.

## Importing

`(srfi 71)` exports its own `let`, `let*` and `letrec`, which conflict with those
of `(scheme base)`. A portable program excludes the base versions when it imports
the library:

```scheme no-test
(import (except (scheme base) let let* letrec)
        (srfi 71))
```

Guile also accepts an import of both libraries, because the SRFI 71 bindings are
marked as replacements and take precedence over the base ones. `letrec*`,
`let-values` and `define` are not affected.

The SRFI was finalized in 2005. Guile provides it, but Chibi does not.

## Binding forms

@syntax let
(let (clause ...) body ...) → obj ...
(let name ((var init) ...) body ...) → obj ...

Binds the variables of every *clause* in parallel, where a clause may receive multiple values, and evaluates *body*.

All expressions are evaluated in the enclosing environment, in an unspecified
order, before any variable is bound. Named `let` takes only single-value
`(var init)` bindings.

```scheme
(let ((q r (floor/ 7 2))
      (s "x"))
  (list q r s))                          ;=> (3 1 "x")
(let (((values a . more) (values 1 2 3)))
  (list a more))                         ;=> (1 (2 3))
(let (((values . all) (values)))
  all)                                   ;=> ()
(let (((values) (values)))
  'nothing-received)                     ;=> nothing-received
(let ((x 1))
  (let ((x y (values 2 x)))
    (list x y)))                         ;=> (2 1)
(let ((a b (values 1)))
  a)                                     ;=> error
```

A single-variable clause also requires exactly one value:

```scheme skip=guile
(let ((a (values 1 2)))
  a)                                     ;=> error
```

> **Portability:** Guile expands single-variable clauses to its core `let`, which
> keeps the first value and discards the rest, so `(let ((a (values 1 2))) a)`
> returns `1`.

see: let*, letrec, let-values, srfi-8:receive

@syntax let*
(let* (clause ...) body ...) → obj ...

Like [[let]], but binds the clauses left to right, each in the scope of the previous ones.

```scheme
(let* ((q r (floor/ 17 5))
       (total (+ q r)))
  total)                                 ;=> 5
(let* ((x 1)
       (x y (values (+ x 1) x)))
  (list x y))                            ;=> (2 1)
```

see: let*-values

@syntax letrec
(letrec (clause ...) body ...) → obj ...

Like [[let]], but the expressions are evaluated in the scope of all the variables being bound.

This form is used to define mutually recursive procedures. It is an error to
reference a variable before its clause has been evaluated.

```scheme
(letrec ((even? odd?
          (values (lambda (n) (if (= n 0) #t (odd? (- n 1))))
                  (lambda (n) (if (= n 0) #f (even? (- n 1)))))))
  (list (even? 10) (odd? 7)))            ;=> (#t #t)
```

## Decomposition

@proc uncons
(uncons pair) → (values obj obj)

Returns the car and the cdr of *pair* as two values.

```scheme
(let ((head tail (uncons '(1 2 3))))
  (list head tail))                      ;=> (1 (2 3))
(uncons '(a . b))                        ;=> (values a b)
(uncons '())                             ;=> error
```

see: uncons-2

@proc uncons-2
(uncons-2 list) → (values obj obj list)
(uncons-3 list) → (values obj obj obj list)
(uncons-4 list) → (values obj obj obj obj list)
alias: uncons-3, uncons-4

Returns the first two, three or four elements of *list* and the remaining tail as separate values.

The returned tail shares structure with *list* instead of being copied. That
makes these procedures the preferred way to split off a fixed number of elements,
because `((values a b . rest) (unlist x))` gives the same bindings but allocates
a fresh copy of the tail. It is an error if *list* is too short.

```scheme skip=guile
(let ((a b rest (uncons-2 '(1 2 3 4))))
  (list a b rest))                       ;=> (1 2 (3 4))
(uncons-3 '(1 2 3))                      ;=> (values 1 2 3 ())
(uncons-4 '(1 2 3 4 5))                  ;=> (values 1 2 3 4 (5))
(uncons-2 '(1))                          ;=> error
```

> **Portability:** Guile defines `uncons-2`, `uncons-3`, `uncons-4` and
> `uncons-cons` inside `(srfi 71)` but does not export them. On Guile you can
> define them locally, for example
> `(define (uncons-2 l) (values (car l) (cadr l) (cddr l)))`.

@proc uncons-cons
(uncons-cons alist) → (values obj obj alist)

Returns the key and value of the first association in *alist* and the rest of *alist* as three values.

This is equivalent to `(values (caar alist) (cdar alist) (cdr alist))`.

```scheme skip=guile
(let ((k v rest (uncons-cons '((a . 1) (b . 2)))))
  (list k v rest))                       ;=> (a 1 ((b . 2)))
(uncons-cons '())                        ;=> error
```

Guile does not export this procedure. See [[uncons-2]] for a workaround.

@proc unlist
(unlist list) → (values obj ...)

Returns the elements of *list* as multiple values.

This is equivalent to `(apply values list)`. A rest variable bound from `unlist`
receives a newly allocated list.

```scheme
(let ((a b c (unlist '(1 2 3))))
  (+ a b c))                             ;=> 6
(unlist '(1 2))                          ;=> (values 1 2)
(let ((a b (unlist '(1 2 3))))
  a)                                     ;=> error
```

@proc unvector
(unvector vector) → (values obj ...)

Returns the elements of *vector* as multiple values.

```scheme
(let ((x y (unvector #(3 4))))
  (+ (* x x) (* y y)))                   ;=> 25
(unvector #())                           ;=> (values)
```

## Capturing values

@syntax values->list
(values->list expr) → list

Evaluates *expr* and returns a newly allocated list of all the values it returns.

`values->list` is a macro rather than a procedure. It has to be, because an
ordinary call such as `(list expr)` would pass only one value to `list`.

```scheme
(values->list (floor/ 7 2))              ;=> (3 1)
(values->list (values))                  ;=> ()
(values->list 'one)                      ;=> (one)
```

@syntax values->vector
(values->vector expr) → vector

Evaluates *expr* and returns a newly allocated vector of all the values it returns.

```scheme
(values->vector (exact-integer-sqrt 17)) ;=> #(4 1)
(values->vector (values))                ;=> #()
```
