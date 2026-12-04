---
title: "SRFI 2: and-let*"
summary: Sequential binding that stops at the first false value.
group: Control & syntax
order: 1
lib: (srfi 2)
imports: (srfi 2)
spec: [SRFI 2](https://srfi.schemers.org/srfi-2/srfi-2.html)
---

SRFI 2 defines `and-let*`, which combines [[and]] with [[let*]]. The clauses are
evaluated in order, and each one may bind a variable that the following clauses
can see. As soon as a clause yields `#f`, the whole form returns `#f`. You can
use it in place of nested `let` and `if` forms that test each intermediate
result. The SRFI is final, and both Guile and chibi-scheme provide `(srfi 2)`.

```scheme
(define (lookup-port config)
  (and-let* ((server (assq 'server config))
             (port (assq 'port (cdr server))))
    (cdr port)))
(lookup-port '((server (port . 8080))))     ;=> 8080
(lookup-port '((client)))                   ;=> #f
```

## Forms

@syntax and-let*
(and-let* (clause ...) body ...)

Evaluates *clause*s left to right, binding as it goes, and returns `#f` at the first false one.

A *clause* can be written in any of the following forms.

| clause | effect |
|---|---|
| `(variable expression)` | Evaluates *expression* and binds the result to *variable* in the rest of the form. The clause fails if the value is `#f`. |
| `(expression)` | Evaluates *expression*. The clause fails if the value is `#f`. |
| `variable` | The clause fails if the value of the already-bound *variable* is `#f`. |

If every clause succeeds, the *body* is evaluated as in [[let]] and its last value
is returned, in tail position. With no *body*, the value of the last clause is
returned, or `#t` if there are no clauses either. Each binding opens a new scope,
as in [[let*]], so a later clause may rebind a variable.

```scheme
(and-let* ((x 5) ((> x 3))) (* x 2))        ;=> 10
(and-let* ((x 2) ((> x 3))) (* x 2))        ;=> #f
(and-let* ((x (memv 3 '(1 2 3 4)))))        ;=> (3 4)
(and-let* ())                               ;=> #t
(and-let* () 1 2)                           ;=> 2
```

A clause that is a bare variable tests a variable bound outside the form. Once a
clause fails, the clauses after it are not evaluated.

```scheme
(define flag #f)
(and-let* (flag (x (error "not reached"))) x)   ;=> #f
(and-let* ((x 1) (x (+ x 1)) (x (* x 10))) x)   ;=> 20
```

As with [[and]], `and-let*` stops evaluation only at `#f`, so `'()` and `0` count as true.

```scheme
(and-let* ((xs '()) (n 0)) (list xs n))     ;=> (() 0)
```

see: and, let*, when
