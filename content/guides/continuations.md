---
title: Continuations
summary: call/cc for early exit and re-entry, generators, interaction with dynamic-wind, cost, and delimited continuations.
group: Language
order: 5
---

At any point in a computation, the *continuation* is what remains to be done
with the value being computed. In `(+ 1 (f x))`, the continuation of `(f x)`
takes a value, adds 1 to it, and continues with whatever surrounds the `+`.
Scheme makes continuations first-class. The procedure
[[call-with-current-continuation]] (also bound as `call/cc`) packages the current continuation as a procedure and
passes it to its argument.

```scheme
(+ 1 (call/cc (lambda (k) 10)))         ;=> 11
(+ 1 (call/cc (lambda (k) (k 10) 99)))  ;=> 11
```

Calling *k* abandons the current continuation, whatever it is, and resumes the
captured one with the given value, which is why `99` is never reached in the
second example. If the procedure returns normally instead, its value is
delivered to the same continuation.

A continuation accepts as many values as its context expects. The continuation
of a `call/cc` in a [[call-with-values]] producer accepts several:

```scheme
(call-with-values
  (lambda () (call/cc (lambda (k) (k 1 2))))
  list)                                   ;=> (1 2)
```

The [[control:]] page documents the procedures themselves. Most programs use
continuations either to escape, by jumping outward to a continuation that is
still active, or to re-enter, by jumping back into a computation that has
already returned once. Escapes are common and easy to reason about, while
re-entry is rare outside library code.

## Escaping

### Early exit from a traversal

Higher-order iterators such as [[for-each]], [[vector-for-each]] and
[[string-for-each]] have no `break`, but you can capture the continuation
outside the loop and call it to leave early:

```scheme
(define (find-first pred lst)
  (call/cc
    (lambda (return)
      (for-each (lambda (x) (when (pred x) (return x))) lst)
      #f)))

(find-first even? '(1 3 4 5 6))   ;=> 4
(find-first even? '(1 3 5))       ;=> #f
```

This works at any depth of nesting, and also through procedures you do not
control:

```scheme
(define (matrix-index pred rows)
  (call/cc
    (lambda (return)
      (let row-loop ((rows rows) (i 0))
        (when (pair? rows)
          (let col-loop ((cols (car rows)) (j 0))
            (when (pair? cols)
              (when (pred (car cols)) (return (list i j)))
              (col-loop (cdr cols) (+ j 1))))
          (row-loop (cdr rows) (+ i 1))))
      #f)))

(matrix-index negative? '((1 2) (3 -4) (-5 6)))   ;=> (1 1)
(matrix-index negative? '((1 2)))                 ;=> #f
```

When you write the loop yourself as a named [[let]], you can return the value
from the loop instead. `call/cc` is meant for loops whose iteration is driven by
someone else's procedure.

### Escaping from a callback

A continuation escapes through any number of procedure calls, including
library code:

```scheme
(define (first-vowel-index s)
  (call/cc
    (lambda (return)
      (let ((i 0))
        (string-for-each
          (lambda (c)
            (when (memv c '(#\a #\e #\i #\o #\u)) (return i))
            (set! i (+ i 1)))
          s))
      #f)))

(first-vowel-index "rhythm and blues")   ;=> 7
(first-vowel-index "rhythm")             ;=> #f
```

### Escapes versus exceptions

[[raise]] with [[guard]] also exits non-locally, and it is the better choice
when the exit signals an error or crosses module boundaries. An escape
continuation fits better when the early exit is the normal result, as in a
search. [[errors:]] covers exceptions in detail.

## Re-entry

A continuation can be called after the `call/cc` that captured it has
returned, and control then resumes at that point again with the new value:

```scheme
(let ((k #f) (n 0) (seen '()))
  (let ((v (call/cc (lambda (c) (set! k c) 0))))
    (set! seen (cons v seen))
    (set! n (+ n 1))
    (if (< n 3)
        (k (* n 10))
        (reverse seen))))   ;=> (0 10 20)
```

Re-entry restores the control state, meaning what remains to be done, but it
does not restore the values of variables. `n` and `seen` keep their mutations
across the jumps, which is what lets the loop terminate.

> **Warning:** Re-entering a continuation captured at the top level of a REPL
> or a program re-runs the rest of that top-level form and then whatever the
> REPL or loader does next, which differs between implementations. To avoid
> this, keep the capture and the re-entry inside one procedure.

### Generators

Re-entry makes coroutines possible. A generator turns a procedure that *pushes*
values to a callback into one from which values are *pulled* one at a time. The
generator keeps two continuations, one for resuming the producer and one for
returning the current value to the consumer.

```scheme
(define (make-generator walk)
  ;; walk: (lambda (yield) ...) that calls yield on each element
  (define return #f)
  (define resume #f)
  (define (yield v)
    (call/cc (lambda (k) (set! resume k) (return v))))
  (lambda ()
    (call/cc
      (lambda (r)
        (set! return r)
        (if resume
            (resume #f)
            (begin
              (walk yield)
              (set! resume (lambda (ignored) (return (eof-object))))
              (return (eof-object))))))))

(define g (make-generator (lambda (yield) (for-each yield '(a b c)))))
(g)                ;=> a
(g)                ;=> b
(g)                ;=> c
(eof-object? (g))  ;=> #t
(eof-object? (g))  ;=> #t
```

Each call to `g` records its own continuation in `return` before resuming the
producer, so a value is always delivered to the most recent caller. After
`walk` finishes, `resume` is replaced so that every later call returns the
end-of-file object, the convention used by [[srfi-158:]] generators.

Any traversal can be turned into a generator this way. The following example
walks two trees with generators and compares them element by element:

```scheme cont
(define (tree-walker tree)
  (make-generator
    (lambda (yield)
      (let walk ((t tree))
        (cond ((null? t))
              ((pair? t) (walk (car t)) (walk (cdr t)))
              (else (yield t)))))))

(define (same-fringe? a b)
  (let ((ga (tree-walker a)) (gb (tree-walker b)))
    (let loop ()
      (let ((x (ga)) (y (gb)))
        (cond ((and (eof-object? x) (eof-object? y)) #t)
              ((equal? x y) (loop))
              (else #f))))))

(same-fringe? '(1 (2 3) 4) '((1 2) (3 (4))))   ;=> #t
(same-fringe? '(1 2 3) '(1 2))                 ;=> #f
```

`same-fringe?` stops at the first mismatch, and it never flattens either tree.
For production code, [[srfi-158:]] provides generators without hand-written
`call/cc`, and [[srfi-41:]] provides lazy streams.

## dynamic-wind

[[dynamic-wind]] takes three thunks, called *before*, *thunk* and *after*. It
runs *before* every time control enters the dynamic extent of *thunk*, and it
runs *after* every time control leaves it, whether by normal return, by an escape
continuation, or by an exception unwinding through [[guard]].

```scheme
(let ((trace '()))
  (define (note x) (set! trace (cons x trace)))
  (call/cc
    (lambda (escape)
      (dynamic-wind
        (lambda () (note 'before))
        (lambda () (note 'during) (escape 'out) (note 'not-reached))
        (lambda () (note 'after)))))
  (reverse trace))   ;=> (before during after)
```

Re-entering the extent with a continuation runs *before* again:

```scheme
(let ((trace '()) (k #f) (n 0))
  (define (note x) (set! trace (cons x trace)))
  (dynamic-wind
    (lambda () (note 'before))
    (lambda () (call/cc (lambda (c) (set! k c))) (note 'during))
    (lambda () (note 'after)))
  (set! n (+ n 1))
  (if (< n 3) (k #f))
  (reverse trace))
;=> (before during after before during after before during after)
```

This means that *before* and *after* do not work as "acquire once" and "release
once". If *after* closes a file, re-entering *thunk* finds the file closed, so
either *before* must reopen it or the code must forbid re-entry. One way to
forbid it is to set a flag in *after* and raise an error in *before* when the
flag is set.

When a continuation jump crosses several nested `dynamic-wind` extents, the
*after* thunks of the extents being left run innermost first, then the *before*
thunks of the extents being entered run outermost first.

[[parameterize]] bindings and the exception-handler stack of
[[with-exception-handler]] follow the same rules. Both are restored when a
continuation is invoked, so escaping out of a `parameterize` restores the
old parameter value.

```scheme
(let* ((p (make-parameter 'outer))
       (v (call/cc (lambda (c) (parameterize ((p 'inner)) (c (p)))))))
  (list v (p)))   ;=> (inner outer)
```

## Cost

R7RS requires full, re-entrant continuations with unlimited extent. How much
they cost depends on the implementation's stack strategy:

- Implementations that heap-allocate or segment their stacks (Chez Scheme,
  for example) capture a continuation in roughly constant time.
- Implementations that copy the C or VM stack (Guile among them) pay in
  proportion to the stack depth at the point of capture, both when capturing
  and when reinstating.

Escapes used only within their own dynamic extent do not need a full
continuation. Several implementations offer cheaper one-shot escape forms, such
as Guile's `call/ec` and `let/ec` in `(ice-9 control)` and Racket's `let/ec`.
These are not portable. Where portability matters, a `call/cc` used only for
escape is correct everywhere, and [[raise]] with [[guard]] is another option.

Some boundaries cannot be crossed by re-entry. In Guile, a continuation
captured inside a callback from C code cannot be resumed after the C frame has
returned (a *continuation barrier*), and a continuation cannot be invoked from
a thread other than the one that captured it.

## Delimited continuations

`call/cc` captures the whole rest of the program. A *delimited* continuation
captures only the part up to an enclosing delimiter (a *prompt* or `reset`),
and calling it returns a value like an ordinary procedure. Delimited
continuations compose better and are cheaper to capture, and generators,
coroutines and effect handlers are easier to write with them.

They are not part of R7RS-small. Guile provides `call-with-prompt` and
`abort-to-prompt`, as well as `shift` and `reset` in `(ice-9 control)`. Racket
provides them in `racket/control`.

```scheme import=(ice-9_control)
(+ 1 (reset (* 2 (shift k (k (k 10))))))   ;=> 41
```

`k` is the delimited continuation `(lambda (v) (* 2 v))`. Calling it twice
gives `40`, and `reset` returns that value to the `+`.
