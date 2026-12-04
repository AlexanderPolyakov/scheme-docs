---
title: "SRFI 27: Sources of Random Bits"
summary: Uniform random integers and reals, independent random sources, seeding and saved generator state.
group: Concurrency & time
order: 3
lib: (srfi 27)
spec: [SRFI 27](https://srfi.schemers.org/srfi-27/srfi-27.html)
imports: (srfi 27)
---

SRFI 27 provides uniformly distributed random integers and reals, and it is final.
R7RS has no random numbers, so SRFI 27 is the portable interface. Guile and Chibi
both provide `(srfi 27)`.

A *random source* is a pseudo-random generator with mutable state. Generators are
procedures derived from a source with [[random-source-make-integers]] and
[[random-source-make-reals]]. Every draw advances the source's state, and generators
derived from the same source share that state. [[random-integer]] and
[[random-real]] draw from [[default-random-source]].

The generators are not cryptographically secure, so keys and tokens should come
from the operating system's random device instead.

## Reproducibility

Every source made by [[make-random-source]] starts in the same state, and so does
the default source when the program starts. A program that never seeds its sources
therefore produces the same numbers on every run. To get different numbers on each
run, call [[random-source-randomize!]], and to get a chosen, repeatable stream, call
[[random-source-pseudo-randomize!]]. The sequences themselves are
implementation-specific, so the same seed gives different numbers in Guile and in
Chibi.

```scheme
(define (draws seed)
  (let ((s (make-random-source)))
    (random-source-pseudo-randomize! s seed 0)
    (let ((rand (random-source-make-integers s)))
      (list (rand 100) (rand 100) (rand 100)))))
(equal? (draws 7) (draws 7))           ;=> #t
(equal? (draws 7) (draws 8))           ;=> #f
```

## Drawing numbers

@proc random-integer
(random-integer n) → k

Returns a random exact integer in `[0, n)` from [[default-random-source]].

*n* must be a positive exact integer, and an error is signalled if *n* is zero or
negative. There is no upper limit on *n*. To get a number in the range `[lo, hi)`,
compute `(+ lo (random-integer (- hi lo)))`.

```scheme
(exact-integer? (random-integer 10))         ;=> #t
(< -1 (random-integer 10) 10)                ;=> #t
(random-integer 1)                           ;=> 0
(exact-integer? (random-integer (expt 10 40)))  ;=> #t
(random-integer 0)                           ;=> error
```

@proc random-real
(random-real) → x

Returns a random inexact real strictly between 0 and 1 from [[default-random-source]].

Neither 0 nor 1 is returned, so `(log (random-real))` is always finite.

> **Portability:** Chibi computes reals as a 31-bit integer divided by its maximum,
> so it can return `0.0` and `1.0`, and only 2³¹ distinct values occur.

```scheme
(let ((x (random-real)))
  (and (inexact? x) (< 0 x 1)))              ;=> #t
(< (log (random-real)) 0)                    ;=> #t
```

@const default-random-source

The random source behind [[random-integer]] and [[random-real]].

You can seed it with [[random-source-randomize!]] or [[random-source-pseudo-randomize!]].
Assigning another source to the variable does not affect `random-integer` and
`random-real`.

```scheme
(random-source? default-random-source)       ;=> #t
(random-source-pseudo-randomize! default-random-source 1 2)
(< -1 (random-integer 6) 6)                  ;=> #t
```

## Random sources

@proc make-random-source
(make-random-source) → random-source

Returns a new random source in the same fixed initial state as every other new source.

Two new sources produce the same stream until one of them is reseeded.

```scheme
(define (first-three s)
  (let ((rand (random-source-make-integers s)))
    (list (rand 1000) (rand 1000) (rand 1000))))
(equal? (first-three (make-random-source))
        (first-three (make-random-source)))  ;=> #t
```

@proc random-source?
(random-source? obj) → boolean

Returns `#t` if *obj* is a random source.

Random sources are disjoint from all other types.

```scheme
(random-source? (make-random-source))        ;=> #t
(random-source? (random-source-make-integers (make-random-source)))  ;=> #f
(random-source? 42)                          ;=> #f
```

@proc random-source-randomize!
(random-source-randomize! random-source) → unspecified

Sets *random-source* to a state derived from a source of entropy such as the clock.

Each run of the program gets a different state, but the quality of the entropy is
implementation-dependent. Chibi seeds from the current time in whole seconds, so
sources randomized within the same second produce the same stream.

```scheme
(define s (make-random-source))
(random-source-randomize! s)
(< -1 ((random-source-make-integers s) 10) 10)  ;=> #t
```

@proc random-source-pseudo-randomize!
(random-source-pseudo-randomize! random-source i j) → unspecified

Sets *random-source* to the initial state of the (*i*, *j*)th independent stream.

*i* and *j* are exact non-negative integers. The result is deterministic, so the
same *i* and *j* always give the same stream in a given implementation. Distinct
pairs give streams that can be treated as independent. A common scheme is to use *i*
for the run or experiment and *j* for the worker or component, so that parallel
parts of one experiment do not share a stream.

```scheme
(define (stream i j)
  (let ((s (make-random-source)))
    (random-source-pseudo-randomize! s i j)
    (let ((rand (random-source-make-integers s)))
      (list (rand 1000000) (rand 1000000)))))
(equal? (stream 3 4) (stream 3 4))           ;=> #t
(equal? (stream 3 4) (stream 3 5))           ;=> #f
```

```scheme skip=chibi
(define (stream i j)
  (let ((s (make-random-source)))
    (random-source-pseudo-randomize! s i j)
    (let ((rand (random-source-make-integers s)))
      (list (rand 1000000) (rand 1000000)))))
(equal? (stream 3 4) (stream 4 3))           ;=> #f
```

> **Portability:** Chibi seeds the generator with the exclusive or of *i* and *j*,
> so `(3, 4)` and `(4, 3)`, or `(0, 0)` and `(5, 5)`, give the same stream. To get
> independent streams in Chibi, vary only *i* or only *j*.

@proc random-source-state-ref
(random-source-state-ref random-source) → state
(random-source-state-set! random-source state) → unspecified
alias: random-source-state-set!

Gets or sets the complete state of *random-source*.

The structure of the state is implementation-dependent, but it has an external
representation, so it can be written with `write`, read back with `read`, and
restored in a later run. Restoring a state replays the same numbers.

```scheme skip=chibi
(define s (make-random-source))
(random-source-pseudo-randomize! s 1 1)
(define rand (random-source-make-integers s))
(define saved (random-source-state-ref s))
(define a (list (rand 1000) (rand 1000)))
(random-source-state-set! s saved)
(equal? a (list (rand 1000) (rand 1000)))    ;=> #t
```

> **Portability:** Chibi's `random-source-state-ref` does not capture draws made
> since the source was last seeded, so restoring the saved state does not replay the
> same numbers. To replay a stream in Chibi, reseed the source with
> [[random-source-pseudo-randomize!]] instead.

## Generators

@proc random-source-make-integers
(random-source-make-integers random-source) → proc

Returns a procedure that takes a positive exact integer *n* and returns a random integer in `[0, n)`.

Each call advances the state of *random-source*. Several generators made from one
source share its state, so they take successive numbers from one stream instead of
each replaying the same sequence.

```scheme
(define rand (random-source-make-integers (make-random-source)))
(exact-integer? (rand 6))                    ;=> #t
(< -1 (rand 6) 6)                            ;=> #t
(rand 0)                                     ;=> error
```

The following example shows two generators on one source drawing from a single
stream:

```scheme
(define s1 (make-random-source))
(define a (random-source-make-integers s1))
(define b (random-source-make-integers s1))
(define x1 (a 1000000))
(define x2 (b 1000000))
(define r (random-source-make-integers (make-random-source)))
(define y1 (r 1000000))
(define y2 (r 1000000))
(equal? (list x1 x2) (list y1 y2))           ;=> #t
```

@proc random-source-make-reals
(random-source-make-reals random-source) → proc
(random-source-make-reals random-source unit) → proc

Returns a thunk that returns random reals strictly between 0 and 1 from *random-source*.

*unit*, if given, must satisfy `0 < unit < 1`. It requests that results have the
numeric type of *unit* and a spacing no coarser than *unit*. Implementations may
return finer values, and both Guile and Chibi ignore *unit*.

```scheme
(define rand (random-source-make-reals (make-random-source)))
(let ((x (rand)))
  (and (real? x) (inexact? x) (< 0 x 1)))    ;=> #t
(define coarse (random-source-make-reals (make-random-source) 0.001))
(< 0 (coarse) 1)                             ;=> #t
```

The following example draws uniform reals in `[lo, hi)` and flips a fair coin:

```scheme
(define s (make-random-source))
(random-source-pseudo-randomize! s 0 1)
(define rand (random-source-make-reals s))
(define (uniform lo hi) (+ lo (* (- hi lo) (rand))))
(let ((x (uniform 5 10))) (and (< 5 x) (< x 10)))  ;=> #t
(boolean? (< (rand) 0.5))                    ;=> #t
```
