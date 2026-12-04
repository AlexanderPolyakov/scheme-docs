---
title: SRFI 41: Streams
summary: Lazy, memoized, possibly infinite sequences: stream-cons, stream-lambda, stream-match, stream-of and list-like operations.
group: Data
order: 3
lib: (srfi 41)
spec: [SRFI 41](https://srfi.schemers.org/srfi-41/srfi-41.html)
imports: (srfi 41)
links: srfi-158, lazy, lists
---

A *stream* is a lazy list. It is represented as a promise that, when forced,
yields either the null stream or a *stream pair* whose car and cdr are
themselves promises. Elements are computed when they are first accessed and
then cached, so streams can be infinite and
each element is computed at most once.

```scheme
(define nats (stream-from 0))
(stream->list 5 (stream-map (lambda (x) (* x x)) nats))  ;=> (0 1 4 9 16)
(stream-ref (stream-filter odd? nats) 100)                 ;=> 201
```

## Even streams

The streams described in SICP are *odd*, which means that they are built as
`(cons x (delay rest))`. Their first element is always computed, and every
operation on them evaluates one element more than it was asked for. SRFI 41
streams are *even*. The whole stream, including its first pair, is a promise of
the form `(delay (cons x (delay rest)))`, so nothing runs until the stream is
accessed.

```scheme
(stream->list 4 (stream-map / (stream-from 4 -1)))  ;=> (1/4 1/3 1/2 1)
```

With odd streams this raises a division by zero, because the fifth element
`(/ 0)` is computed before it is requested.

Keeping streams even requires two rules, and the library enforces both with
syntax. [[stream-cons]] does not evaluate its arguments, and every procedure that
returns a stream is written with [[stream-lambda]] or [[define-stream]], which
wrap the body in a promise. A procedure defined with plain `lambda` that returns
a stream does its first step eagerly, so it can run forever on an infinite
input.

## Memoization and space

Forced elements are cached in the stream, so a stream bound to a variable (such
as `nats` above) retains every element computed so far. When you process a long
stream, avoid holding a reference to its head, or memory use grows with the
traversal. Because of the caching, side effects in element expressions run only
once.

## Libraries

The SRFI specifies two libraries. `(streams primitive)` contains the eight core
operations, and `(streams derived)` contains everything else. Guile and Chibi
ship both layers as a single library, `(srfi 41)`, and the groups below follow
the same split.

Compared with the generators of [[srfi-158:]], streams are persistent and can be
traversed more than once, but each element costs a promise. Streams are built on
the R7RS `delay` and `force` procedures ([[lazy]]).

The SRFI was finalized in 2008, and both Guile and Chibi provide it.

## Primitive streams

@const stream-null
stream-null

The null stream, which is a unique promise that yields the end-of-stream marker when forced.

```scheme
(stream-null? stream-null)               ;=> #t
(stream? stream-null)                    ;=> #t
(stream->list stream-null)               ;=> ()
```

@syntax stream-cons
(stream-cons obj stream) → stream

Returns a newly allocated stream whose first element is *obj* and whose rest is *stream*, without evaluating either.

Both arguments are wrapped in promises. *obj* is evaluated once, when the car is
first accessed, and *stream* is evaluated when the cdr is first forced. Passing
a non-stream as *stream* is not an error in itself, but an error is signalled
when the cdr is used.
Stream pairs are immutable.

```scheme
(define s (stream-cons 1 (stream-cons (/ 1 0) stream-null)))
(stream-car s)                           ;=> 1
(stream-pair? (stream-cdr s))            ;=> #t
(stream-car (stream-cdr s))              ;=> error
```

see: stream, stream-lambda

@proc stream?
(stream? obj) → boolean

Returns `#t` if *obj* is a stream, either null or a stream pair, without forcing it.

```scheme
(stream? (stream 1 2))                   ;=> #t
(stream? stream-null)                    ;=> #t
(stream? '(1 2))                         ;=> #f
```

@proc stream-null?
(stream-null? obj) → boolean

Returns `#t` if *obj* is the null stream, forcing *obj* if it is a stream.

`stream-null?` returns `#f` for any object that is not a stream, including `'()`.

```scheme
(stream-null? stream-null)               ;=> #t
(stream-null? (stream))                  ;=> #t
(stream-null? (stream 1))                ;=> #f
(stream-null? '())                       ;=> #f
```

@proc stream-pair?
(stream-pair? obj) → boolean

Returns `#t` if *obj* is a stream whose first pair exists, forcing *obj* if it is a stream.

For a stream, exactly one of [[stream-null?]] and `stream-pair?` is true, and for
other objects both are false. Forcing the pair does not evaluate its car.

```scheme
(stream-pair? (stream-cons (/ 1 0) stream-null))  ;=> #t
(stream-pair? stream-null)               ;=> #f
(stream-pair? '(1 . 2))                  ;=> #f
```

@proc stream-car
(stream-car stream) → obj

Returns the first element of *stream*, evaluating and caching it on first access.

An error is signalled if *stream* is not a stream pair.

```scheme
(stream-car (stream 'a 'b))              ;=> a
(stream-car stream-null)                 ;=> error
(stream-car '(a b))                      ;=> error
```

@proc stream-cdr
(stream-cdr stream) → stream

Returns the rest of *stream* without forcing it.

An error is signalled if *stream* is not a stream pair.

```scheme
(stream->list (stream-cdr (stream 1 2 3)))  ;=> (2 3)
(stream-null? (stream-cdr (stream 1)))   ;=> #t
(stream-cdr stream-null)                 ;=> error
```

@syntax stream-lambda
(stream-lambda formals body ...) → procedure

Returns a procedure, like `lambda`, whose body is delayed, so calling it returns a stream without running the body.

*formals* has the same shape as `lambda` formals (fixed, rest, or both), and the
body must return a stream. Every procedure that returns a stream should be
written with `stream-lambda` or [[define-stream]], so that a call does no work
until the result is accessed.

```scheme
(define iterate
  (stream-lambda (f x)
    (stream-cons x (iterate f (f x)))))
(stream->list 5 (iterate (lambda (x) (* 2 x)) 1))  ;=> (1 2 4 8 16)
(define add
  (stream-lambda (s1 s2)
    (stream-cons (+ (stream-car s1) (stream-car s2))
                 (add (stream-cdr s1) (stream-cdr s2)))))
(stream-ref (add (stream-from 0) (stream-from 0)) 3)  ;=> 6
```

The body does not run until the stream is forced:

```scheme
(define boom (stream-lambda () (error "forced")))
(stream? (boom))                         ;=> #t
(stream-null? (boom))                    ;=> error
```

## Defining streams

@syntax define-stream
(define-stream (name . formals) body ...)

Defines *name* as a [[stream-lambda]] procedure.

`define-stream` is allowed wherever `define` is, including in internal
definitions.

```scheme
(define-stream (evens-from n)
  (stream-cons n (evens-from (+ n 2))))
(stream->list 3 (evens-from 10))         ;=> (10 12 14)
(define-stream (my-map f s)
  (if (stream-null? s)
      stream-null
      (stream-cons (f (stream-car s)) (my-map f (stream-cdr s)))))
(stream->list (my-map - (stream 1 2)))  ;=> (-1 -2)
```

@syntax stream-let
(stream-let tag ((var expr) ...) body ...) → stream

Binds *tag* to a [[stream-lambda]] over the *var*s and calls it with the *expr*s, like a named `let` for streams.

*tag* is required, and the body must return a stream.

```scheme
(define (stream-member x s)
  (stream-let loop ((s s))
    (cond ((stream-null? s) s)
          ((equal? x (stream-car s)) s)
          (else (loop (stream-cdr s))))))
(stream->list (stream-member 3 (stream 1 2 3 4)))  ;=> (3 4)
(stream-null? (stream-member 9 (stream 1 2)))      ;=> #t
```

## Constructors

@syntax stream
(stream expr ...) → stream

Returns a newly allocated stream of the values of the *expr*s, each evaluated only when accessed.

Unlike `list`, `stream` is a macro, which is what allows it to delay its
arguments. `(stream)` returns the null stream.

```scheme
(stream->list (stream 1 (+ 1 1) 3))      ;=> (1 2 3)
(stream-null? (stream))                  ;=> #t
(define s (stream 1 (/ 1 0) -1))
(stream-ref s 2)                         ;=> -1
(stream-ref s 1)                         ;=> error
```

see: list->stream

@proc list->stream
(list->stream list) → stream

Returns a newly allocated stream of the elements of *list*.

The elements are already values, so nothing is delayed.

```scheme
(stream->list (list->stream '(a b c)))   ;=> (a b c)
(stream-null? (list->stream '()))        ;=> #t
```

@proc port->stream
(port->stream) → stream
(port->stream port) → stream

Returns a stream of the characters read from *port*, which defaults to the current input port.

Characters are read on demand, so the port must stay open until the stream has
been consumed. This means that wrapping the call in
`with-input-from-file` or `call-with-input-file` does not work, because the port
is closed before the first character is read.

```scheme
(stream->list (port->stream (open-input-string "abc")))  ;=> (#\a #\b #\c)
(stream->list 2 (port->stream (open-input-string "xyz")))  ;=> (#\x #\y)
```

> **Portability:** Chibi requires the *port* argument.

@proc stream-from
(stream-from first) → stream
(stream-from first step) → stream

Returns the infinite stream *first*, *first* + *step*, *first* + 2*step*, ...

*step* defaults to 1, and any numbers are accepted.

```scheme
(stream->list 4 (stream-from 0))         ;=> (0 1 2 3)
(stream->list 3 (stream-from 1 2))       ;=> (1 3 5)
(stream->list 3 (stream-from 1/2 -1/2))  ;=> (1/2 0 -1/2)
```

@proc stream-range
(stream-range first past) → stream
(stream-range first past step) → stream

Returns the finite stream from *first* toward *past* (exclusive) by *step*.

*step* defaults to 1 if *first* < *past*, otherwise -1. Elements are computed by
repeated addition, so with inexact arguments the length may differ from the
exact count.

```scheme
(stream->list (stream-range 0 5))        ;=> (0 1 2 3 4)
(stream->list (stream-range 0 10 3))     ;=> (0 3 6 9)
(stream->list (stream-range 5 0))        ;=> (5 4 3 2 1)
(stream->list (stream-range 3 3))        ;=> ()
```

@proc stream-constant
(stream-constant obj1 obj2 ...) → stream

Returns an infinite stream repeating *obj1*, *obj2*, ... in order.

```scheme
(stream->list 3 (stream-constant 'x))    ;=> (x x x)
(stream->list 5 (stream-constant #t #f)) ;=> (#t #f #t #f #t)
```

@proc stream-iterate
(stream-iterate proc base) → stream

Returns the infinite stream *base*, `(proc base)`, `(proc (proc base))`, ...

```scheme
(stream->list 5 (stream-iterate (lambda (x) (* x 2)) 1))  ;=> (1 2 4 8 16)
(stream->list 3 (stream-iterate cdr '(a b c)))  ;=> ((a b c) (b c) (c))
```

see: stream-unfold

@proc stream-unfold
(stream-unfold mapper pred gen base) → stream

Returns the stream of `(mapper seed)` for *seed* = *base*, `(gen base)`, ..., while `(pred seed)` is true.

```scheme
(stream->list
  (stream-unfold (lambda (x) (* x x))
                 (lambda (x) (< x 5))
                 (lambda (x) (+ x 1))
                 0))                     ;=> (0 1 4 9 16)
(stream->list (stream-unfold car pair? cdr '(a b)))  ;=> (a b)
```

@proc stream-unfolds
(stream-unfolds proc seed) → (values stream ...)

Returns *n* streams built from successive calls `(proc seed)`, each returning a new seed and *n* result descriptors.

*proc* returns *n* + 1 values, which are the next seed followed by one
descriptor for each output stream. A descriptor `(obj)` appends *obj* to that stream, `#f` appends nothing
this round, and `'()` ends that stream. The number of streams is fixed by the
number of values *proc* returns. One pass over the input feeds every output, as
in this partition procedure:

```scheme
(define (stream-partition pred s)
  (stream-unfolds
    (lambda (s)
      (if (stream-null? s)
          (values s '() '())
          (let ((a (stream-car s)) (d (stream-cdr s)))
            (if (pred a)
                (values d (list a) #f)
                (values d #f (list a))))))
    s))
(call-with-values
  (lambda () (stream-partition odd? (stream-range 1 7)))
  (lambda (odds evens)
    (list (stream->list odds) (stream->list evens))))  ;=> ((1 3 5) (2 4 6))
```

## Conversion and access

@proc stream->list
(stream->list stream) → list
(stream->list k stream) → list

Returns a newly allocated list of the first *k* elements of *stream*, or all of them.

If the stream is shorter than *k*, fewer than *k* elements are returned. Without
*k*, `stream->list` does not return on an infinite stream. *k* comes first, as
in [[stream-take]], although [[stream-ref]] takes its index last.

```scheme
(stream->list (stream 1 2 3))            ;=> (1 2 3)
(stream->list 2 (stream 1 2 3))          ;=> (1 2)
(stream->list 10 (stream 1 2))           ;=> (1 2)
(stream->list 0 (stream-from 0))         ;=> ()
```

@proc stream-ref
(stream-ref stream k) → obj

Returns element *k* of *stream*, counting from zero.

`stream-ref` forces the first *k* + 1 pairs but evaluates only element *k*. An error is
signalled if the stream has *k* or fewer elements.

```scheme
(stream-ref (stream-from 10) 3)          ;=> 13
(stream-ref (stream 'a (error "skip") 'c) 2)  ;=> c
(stream-ref (stream 1 2) 2)              ;=> error
```

@proc stream-length
(stream-length stream) → k

Returns the number of elements in *stream* without evaluating them.

`stream-length` does not return on an infinite stream.

```scheme
(stream-length (stream 1 2 3))           ;=> 3
(stream-length stream-null)              ;=> 0
(stream-length (stream (/ 1 0) (/ 2 0))) ;=> 2
```

## Slicing

@proc stream-take
(stream-take k stream) → stream

Returns a stream of the first *k* elements of *stream*, or all of them if it is shorter.

The result is lazy, so nothing is forced until it is accessed.

```scheme
(stream->list (stream-take 3 (stream-from 0)))  ;=> (0 1 2)
(stream->list (stream-take 5 (stream 1 2)))     ;=> (1 2)
(stream->list (stream-take 0 (stream 1 2)))     ;=> ()
```

@proc stream-drop
(stream-drop k stream) → stream

Returns the stream that follows the first *k* elements of *stream*, or the null stream if it is shorter.

The result shares structure (and cached values) with *stream*.

```scheme
(stream->list (stream-drop 2 (stream 1 2 3 4)))  ;=> (3 4)
(stream-null? (stream-drop 5 (stream 1 2)))      ;=> #t
(stream-car (stream-drop 100 (stream-from 0)))   ;=> 100
```

@proc stream-take-while
(stream-take-while pred stream) → stream

Returns the longest prefix of *stream* whose elements satisfy *pred*.

```scheme
(stream->list (stream-take-while (lambda (x) (< x 4)) (stream-from 0)))  ;=> (0 1 2 3)
(stream->list (stream-take-while odd? (stream 2 3)))  ;=> ()
```

@proc stream-drop-while
(stream-drop-while pred stream) → stream

Returns the suffix of *stream* starting at the first element that does not satisfy *pred*.

The result shares structure with *stream*. If every element of an infinite
stream satisfies *pred*, `stream-drop-while` does not return.

```scheme
(stream->list (stream-drop-while odd? (stream 1 3 4 5)))  ;=> (4 5)
(stream-null? (stream-drop-while odd? (stream 1 3)))  ;=> #t
```

## Combining

@proc stream-append
(stream-append stream ...) → stream

Returns a stream of the elements of each *stream* in turn.

If a *stream* is infinite, the streams after it never appear. Unlike list
[[append]], appending in a recursive stream procedure does not re-traverse the
earlier elements, so building a stream by appending at the end stays linear.

```scheme
(stream->list (stream-append (stream 1 2) (stream) (stream 3)))  ;=> (1 2 3)
(stream-null? (stream-append))           ;=> #t
(stream->list 3 (stream-append (stream-from 0) (stream 'never)))  ;=> (0 1 2)
```

@proc stream-concat
(stream-concat stream) → stream

Returns a stream of the elements of each stream in *stream*, a stream of streams.

`stream-concat` is the counterpart of [[stream-append]] for a stream of streams,
and the outer stream may be infinite.

```scheme
(stream->list
  (stream-concat (stream (stream 1 2) (stream) (stream 3))))  ;=> (1 2 3)
(stream->list 5
  (stream-concat (stream-map (lambda (n) (stream n n)) (stream-from 0))))  ;=> (0 0 1 1 2)
```

@proc stream-zip
(stream-zip stream1 stream2 ...) → stream

Returns a stream of lists of corresponding elements, as long as the shortest input.

Each element of the result is a list rather than a stream.

```scheme
(stream->list (stream-zip (stream-from 0) (stream 'a 'b 'c)))  ;=> ((0 a) (1 b) (2 c))
(stream->list (stream-zip (stream 1 2)))  ;=> ((1) (2))
```

## Mapping and folding

@proc stream-map
(stream-map proc stream1 stream2 ...) → stream

Returns a stream of `(proc e1 e2 ...)` applied to corresponding elements, as long as the shortest input.

The result is lazy, so *proc* is called only when an element of the result is
accessed, and only once for each element.

```scheme
(stream->list (stream-map + (stream 1 2 3) (stream-from 10)))  ;=> (11 13 15)
(stream->list 3 (stream-map (lambda (x) (* x x)) (stream-from 1)))  ;=> (1 4 9)
(stream-null? (stream-map car stream-null))  ;=> #t
```

@proc stream-filter
(stream-filter pred stream) → stream

Returns a stream of the elements of *stream* that satisfy *pred*.

Accessing the next element of the result searches forward through *stream*, so
on an infinite stream with no further matches, the access does not return.

```scheme
(stream->list 4 (stream-filter odd? (stream-from 0)))  ;=> (1 3 5 7)
(stream->list (stream-filter odd? (stream 2 4)))      ;=> ()
```

@proc stream-for-each
(stream-for-each proc stream1 stream2 ...) → unspecified

Calls *proc* on corresponding elements of the streams, in order, for its side effects, until any stream ends.

```scheme
(stream-for-each display (stream 1 2 3))  ;-| 123
```

```scheme skip=chibi
(stream-for-each (lambda (a b) (display (list a b)))
                 (stream 1 2 3) (stream 'x 'y))  ;-| (1 x)(2 y)
```

> **Portability:** Chibi accepts only one stream.

@proc stream-fold
(stream-fold proc base stream) → obj

Calls `(proc acc elem)` for each element from left to right, starting with *acc* = *base*, and returns the final *acc*.

*stream* must be finite, and the library has no right fold. The accumulator is
the first argument to *proc*, which is the reverse of the order that SRFI 1
[[srfi-1:fold]] uses.

```scheme
(stream-fold + 0 (stream-range 1 11))    ;=> 55
(stream-fold + 0 stream-null)            ;=> 0
```

```scheme skip=chibi
(stream-fold (lambda (acc x) (cons x acc)) '() (stream 1 2 3))  ;=> (3 2 1)
(stream-fold - 0 (stream 1 2 3))         ;=> -6
(stream-fold list '() (stream 'a 'b))    ;=> ((() a) b)
```

> **Portability:** Chibi calls `(proc elem acc)`, which is the SRFI 1 order. For
> portable code, use a commutative *proc* or test the order before depending on
> it.

see: stream-scan

@proc stream-scan
(stream-scan proc base stream) → stream

Returns the stream of successive [[stream-fold]] accumulators, which is *base* followed by the result after each element.

The result has one more element than *stream* and is lazy, so it works on
infinite streams.

```scheme
(stream->list 6 (stream-scan + 0 (stream-from 1)))  ;=> (0 1 3 6 10 15)
(stream->list 6 (stream-scan * 1 (stream-from 1)))  ;=> (1 1 2 6 24 120)
(stream->list (stream-scan + 0 stream-null))  ;=> (0)
```

@proc stream-reverse
(stream-reverse stream) → stream

Returns a stream of the elements of *stream* in reverse order, without evaluating them.

*stream* must be finite.

```scheme
(stream->list (stream-reverse (stream 1 2 3)))  ;=> (3 2 1)
(stream-null? (stream-reverse stream-null))     ;=> #t
```

```scheme skip=chibi
(define r (stream-reverse (stream 1 (/ 1 0) -1)))
(stream-ref r 0)                         ;=> -1
(stream-ref r 1)                         ;=> error
```

> **Portability:** Chibi converts through a list and evaluates every element
> when the reversed stream is first accessed.

## Pattern matching and comprehensions

@syntax stream-match
(stream-match stream-expr clause ...) → obj

Matches the stream *stream-expr* against the clause patterns in order and evaluates the first matching clause's expression.

Each clause is either `(pattern expr)` or `(pattern fender expr)`. A clause with
a fender matches only if *fender*, evaluated with the pattern variables bound, is
true. The patterns are:

| Pattern | Matches |
|---|---|
| `()` | the null stream |
| `(p1 p2 ...)` | a stream of exactly that many elements |
| `(p1 p2 ... . rest)` | a stream of at least that many elements; *rest* is bound to the remaining stream |
| `var` | any stream, bound to *var* |

Each element pattern is an identifier, bound to the element, or `_`, which
matches without binding. An error is signalled if no clause matches. Matching
forces only as many pairs as the pattern needs, so patterns work on infinite
streams.

```scheme
(define (len s)
  (stream-match s
    (() 0)
    ((_ . rest) (+ 1 (len rest)))))
(len (stream 'a 'b 'c))                  ;=> 3
(define (classify s)
  (stream-match s
    (() 'empty)
    ((x) 'one)
    ((x y . _) (equal? x y) 'starts-with-pair)
    (other 'many)))
(classify (stream))                      ;=> empty
(classify (stream 7))                    ;=> one
(classify (stream 1 1 2))                ;=> starts-with-pair
(classify (stream-from 0))               ;=> many
(stream-match (stream 1 2) ((x) x))      ;=> error
```

`else` is not a keyword in `stream-match`, so a final `(else expr)` clause is an
ordinary `var` pattern that binds `else`.

@syntax stream-of
(stream-of expr clause ...) → stream

Returns the stream of values of *expr* for each combination of bindings that the clauses produce.

This form is a stream comprehension. Its clauses are processed left to right:

| Clause | Meaning |
|---|---|
| `(var in stream-expr)` | loop *var* over the elements of *stream-expr* |
| `(var is expr)` | bind *var* to the value of *expr* |
| `test` | any other expression: skip this combination unless it is true |

Later generators vary fastest, so only the first one may be infinite. Each
variable is in scope in the clauses to its right and in *expr*. With no clauses,
the result is a stream of one element.

```scheme
(stream->list
  (stream-of (* x x) (x in (stream-range 0 10)) (even? x)))  ;=> (0 4 16 36 64)
(stream->list
  (stream-of (list a b)
    (a in (stream-range 1 3))
    (b in (stream 'x 'y))))              ;=> ((1 x) (1 y) (2 x) (2 y))
(stream->list
  (stream-of (list i j)
    (i in (stream-range 1 4))
    (j in (stream-range (+ i 1) 4))))    ;=> ((1 2) (1 3) (2 3))
(stream->list 3
  (stream-of y (x in (stream-from 1)) (y is (* x 10))))  ;=> (10 20 30)
(stream->list (stream-of 'only))         ;=> (only)
```
