---
title: Lazy Evaluation
summary: Delayed evaluation with promises, using delay, delay-force, force and make-promise.
group: Control
order: 4
lib: (scheme lazy)
spec: [R7RS §4.2.5](https://small.r7rs.org/attachment/r7rs.pdf)
---

A *promise* holds an expression whose evaluation is put off until its value is
needed. You create a promise with [[delay]] and get its value with [[force]]. The
first `force` evaluates the expression and caches the value, so later calls return
the same value without evaluating the expression again.

```scheme
(define n 0)
(define p (delay (begin (set! n (+ n 1)) n)))
n                                     ;=> 0
(force p)                             ;=> 1
(force p)                             ;=> 1
n                                     ;=> 1
```

A promise is a separate object from its value, and passing a promise to an
arithmetic procedure such as `+` is an error. Some implementations
force promises automatically in such places ("implicit forcing"), but portable
code should call `force` explicitly.

## Iterative lazy algorithms

A lazy procedure whose body forces another promise as its last step, written as
`(delay (force expr))`, builds a chain of promises that each wait for the next.
Forcing such a chain consumes space proportional to its length. [[delay-force]]
replaces that combination. With `delay-force`, the outer promise takes over the
inner one instead of waiting on it, so a long chain is forced in constant space,
much as a tail call runs in constant stack space.

```scheme
(define (count-down n)
  (delay-force
    (if (= n 0)
        (delay 'done)
        (count-down (- n 1)))))
(force (count-down 1000000))          ;=> done
```

For full lazy streams see [[srfi-41:]].

## Creating promises

@syntax delay
(delay expr) → promise

Returns a promise that evaluates *expr* when first forced and caches the result.

*expr* is not evaluated by `delay`. It is evaluated in the lexical environment of
the `delay` and the dynamic environment of the first [[force]]. The effect of an
*expr* that returns multiple values is unspecified.

```scheme
(force (delay (+ 1 2)))               ;=> 3
(promise? (delay (car '())))          ;=> #t
(force (delay (car '())))             ;=> error
```

see: delay-force, make-promise

@syntax delay-force
(delay-force expr) → promise

Returns a promise that, when forced, evaluates *expr* to a promise and forces it in constant space.

This form is equivalent to `(delay (force expr))`, except that forcing a chain of
`delay-force` promises does not grow the stack or heap with the chain's length. It
is an error if *expr* does not evaluate to a promise. You should use it in place of
`delay` wherever the body's result is another promise to be forced, which is
common in recursive stream operations.

```scheme
(force (delay-force (delay 'x)))      ;=> x
(define (from n) (delay (cons n (from (+ n 1)))))
(define (drop s k)
  (delay-force
    (if (zero? k) s (drop (cdr (force s)) (- k 1)))))
(car (force (drop (from 0) 100000)))  ;=> 100000
```

SRFI 45 introduced the same form under the name `lazy`.

see: delay, force

@proc make-promise
(make-promise obj) → promise

Returns a promise that, when forced, returns *obj*.

Since *obj* has already been evaluated when `make-promise` is called, the new
promise is already forced. If *obj* is already a promise, it is returned unchanged.

```scheme
(force (make-promise 5))              ;=> 5
(promise? (make-promise 5))           ;=> #t
(force (make-promise '(1 2)))         ;=> (1 2)
```

```scheme skip=guile
(define p (delay 1))
(eq? p (make-promise p))              ;=> #t
(force (make-promise (delay 1)))      ;=> 1
```

> **Portability:** Guile 3.0 wraps a promise argument in a new promise, so forcing
> the result returns the inner promise. If your code may receive a promise, check
> with [[promise?]] before wrapping it.

see: delay

## Using promises

@proc force
(force promise) → obj

Returns the value of *promise*, evaluating its expression if it has not been forced yet.

Because the value is cached, the expression is evaluated to completion at most
once and every later call returns the same object.

```scheme
(force (delay (list 1 2)))            ;=> (1 2)
(let ((p (delay (list 1 2))))
  (eq? (force p) (force p)))          ;=> #t
```

### Reentrancy

A promise may force itself while it is being forced. If the inner force completes
first, its value is cached and the result of the outer evaluation is discarded, so
the promise keeps the first value that was computed.

```scheme
(define count 0)
(define x 5)
(define p
  (delay (begin (set! count (+ count 1))
                (if (> count x)
                    count
                    (force p)))))
(force p)                             ;=> 6
(set! x 10)
(force p)                             ;=> 6
```

### Errors

If evaluating the expression raises an exception, nothing is cached and a later
`force` evaluates it again. Forcing an object that is not a promise is an error in
R7RS, although some implementations return the object unchanged.

```scheme
(define tries 0)
(define p (delay (begin (set! tries (+ tries 1))
                        (if (< tries 2) (raise 'retry) tries))))
(guard (e (#t e)) (force p))          ;=> retry
(force p)                             ;=> 2
```

see: delay, delay-force, promise?

@proc promise?
(promise? obj) → boolean

Returns `#t` if *obj* is a promise.

R7RS does not require promises to be disjoint from other types.

```scheme
(promise? (delay 1))                  ;=> #t
(promise? (make-promise 1))           ;=> #t
(promise? 1)                          ;=> #f
(promise? (lambda () 1))              ;=> #f
```
