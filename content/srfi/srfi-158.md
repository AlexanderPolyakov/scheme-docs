---
title: "SRFI 158: Generators and Accumulators"
summary: Generators (thunks that yield values until an eof object) and accumulators (one-argument sinks).
group: Data
order: 13
lib: (srfi 158)
spec: [SRFI 158](https://srfi.schemers.org/srfi-158/srfi-158.html)
imports: (srfi 158)
---

A *generator* is a procedure of no arguments that returns the next value of a
sequence each time it is called. A finite generator returns an end-of-file
object once it is *exhausted*, and keeps returning one on every later call. An
infinite generator never does. [[read-char]], [[read-line]] and [[read]] are
generators over the current input port.

```scheme
(define g (generator 1 2))
(g)                  ;=> 1
(g)                  ;=> 2
(eof-object? (g))    ;=> #t
(eof-object? (g))    ;=> #t
```

An *accumulator* works in the opposite direction. It is a procedure of one
argument that collects each value passed to it and, when passed an end-of-file
object, returns the accumulated result.

```scheme
(define acc (list-accumulator))
(acc 1)
(acc 2)
(acc (eof-object))   ;=> (1 2)
```

Generators and accumulators are not distinct types. Any thunk can be used as a
generator and any one-argument procedure as an accumulator, so you can pass a
`lambda` wherever this page expects one. Because the end-of-file object marks exhaustion, a
generator cannot yield it as a value. Generators and accumulators are not
thread-safe.

Generators are stateful, so calling one is a side effect. Scheme does not
specify the order in which arguments are evaluated, so `(list (g) (g))` may
return the values in either order, and chibi in fact evaluates arguments right
to left. If the order matters, sequence the calls with `let*`.

Generators are cheaper than [[srfi-41:]] streams, which allocate a promise per
element, but they cannot be rewound or shared. Several procedures that read from
more than one generator stop when the first one is exhausted. The other
generators are then left in an undefined state, because it is unknown how many
values were taken from them.

SRFI 158 is final (2017). It supersedes SRFI 121 and adds `circular-generator`,
`gflatten`, `ggroup`, `gmerge`, `gmap`, `gstate-filter`, `generator-map->list`
and accumulators. It is available in chibi but not in Guile.
[[srfi-151:make-bitwise-generator]] returns a generator in the sense used here.

## Generator constructors

@proc generator
(generator obj ...) → generator

Returns a finite generator that yields each argument in turn.

With no arguments the generator is exhausted from the start.

```scheme
(generator->list (generator 1 2 3))    ;=> (1 2 3)
(generator->list (generator))          ;=> ()
```

see: list->generator, circular-generator

@proc circular-generator
(circular-generator obj1 obj2 ...) → generator

Returns an infinite generator that yields the arguments in turn, then starts again from the first.

At least one argument is required. Because the generator never ends, read from
it with a count or through [[gtake]].

```scheme
(generator->list (circular-generator 1 2 3) 7)       ;=> (1 2 3 1 2 3 1)
(generator->list (gtake (circular-generator 'x) 2))  ;=> (x x)
```

@proc make-iota-generator
(make-iota-generator count) → generator
(make-iota-generator count start) → generator
(make-iota-generator count start step) → generator

Returns a generator of *count* numbers starting at *start* (default 0) and increasing by *step* (default 1).

The values are exact if both *start* and *step* are exact, and inexact
otherwise. The exactness of *count* does not matter.

```scheme
(generator->list (make-iota-generator 3))          ;=> (0 1 2)
(generator->list (make-iota-generator 3 8))        ;=> (8 9 10)
(generator->list (make-iota-generator 3 8 2))      ;=> (8 10 12)
(generator->list (make-iota-generator 3 0 1/2))    ;=> (0 1/2 1)
(generator->list (make-iota-generator 0))          ;=> ()
```

```scheme skip=chibi
(generator->list (make-iota-generator 3 1 0.5))    ;=> (1.0 1.5 2.0)
```

> **Portability:** chibi yields *start* itself as the first value, so
> `(make-iota-generator 3 1 0.5)` begins with exact `1`.

see: make-range-generator

@proc make-range-generator
(make-range-generator start) → generator
(make-range-generator start end) → generator
(make-range-generator start end step) → generator

Returns a generator of numbers from *start*, increasing by *step* (default 1), while they are less than *end*.

Without *end* the generator is infinite. The values are exact if *start* and
*step* are exact, and the exactness of *end* does not matter. If *start* is not
less than *end*, the generator is empty.

```scheme
(generator->list (make-range-generator 3 8))        ;=> (3 4 5 6 7)
(generator->list (make-range-generator 3 8 2))      ;=> (3 5 7)
(generator->list (make-range-generator 3) 4)        ;=> (3 4 5 6)
(generator->list (make-range-generator 0 1 0.25))   ;=> (0.0 0.25 0.5 0.75)
(generator->list (make-range-generator 5 3))        ;=> ()
```

@proc make-coroutine-generator
(make-coroutine-generator proc) → generator

Returns a generator that runs `(proc yield)` as a coroutine, producing each value passed to `yield`.

Each call to the generator resumes *proc* until it calls `(yield obj)`, at which
point the generator returns *obj* and *proc* is suspended. When *proc* returns,
the generator is exhausted and the return value of *proc* is ignored. The
generator is implemented with continuations, so it is slower than the other
constructors.

```scheme
(define g
  (make-coroutine-generator
   (lambda (yield)
     (let loop ((i 0))
       (when (< i 3)
         (yield i)
         (loop (+ i 1)))))))
(generator->list g)    ;=> (0 1 2)
```

```scheme
(define (tree-walk tree)
  (make-coroutine-generator
   (lambda (yield)
     (let walk ((t tree))
       (cond ((pair? t) (walk (car t)) (walk (cdr t)))
             ((not (null? t)) (yield t)))))))
(generator->list (tree-walk '((a b) (c (d)) e)))   ;=> (a b c d e)
```

@proc list->generator
(list->generator list) → generator

Returns a generator that yields the elements of *list* in order.

```scheme
(generator->list (list->generator '(1 2 3)))   ;=> (1 2 3)
(generator->list (list->generator '()))        ;=> ()
```

@proc vector->generator
(vector->generator vector [start [end]]) → generator
(string->generator string [start [end]]) → generator
(bytevector->generator bytevector [start [end]]) → generator
alias: string->generator, bytevector->generator

Returns a generator that yields the elements of the sequence from *start* to *end*.

The range is `[start, end)`, and by default it covers the whole sequence. The
sequence is not copied, so if you mutate it while the generator is live, the
generator yields the new contents.

```scheme
(generator->list (vector->generator '#(a b c d e)))       ;=> (a b c d e)
(generator->list (vector->generator '#(a b c d e) 2))     ;=> (c d e)
(generator->list (vector->generator '#(a b c d e) 2 4))   ;=> (c d)
(generator->list (string->generator "abcde" 1 3))         ;=> (#\b #\c)
(generator->list (bytevector->generator (bytevector 1 2 3) 1))   ;=> (2 3)
```

see: reverse-vector->generator

@proc reverse-vector->generator
(reverse-vector->generator vector [start [end]]) → generator

Returns a generator that yields the elements of *vector* from *end* − 1 down to *start*.

The range is `[start, end)`, as for [[vector->generator]], and only the order is
reversed.

```scheme
(generator->list (reverse-vector->generator '#(a b c d e)))       ;=> (e d c b a)
(generator->list (reverse-vector->generator '#(a b c d e) 2))     ;=> (e d c)
(generator->list (reverse-vector->generator '#(a b c d e) 2 4))   ;=> (d c)
(generator->list (reverse-vector->generator '#(a b c d e) 0 2))   ;=> (b a)
```

@proc make-for-each-generator
(make-for-each-generator for-each obj) → generator

Returns a generator over the elements of *obj*, using a procedure called as `(for-each proc obj)`.

This turns any collection that has a `for-each`-style traversal into a generator,
and the traversal runs as a coroutine. Combined with [[generator-unfold]], it can
convert between any two collection types.

```scheme
(generator->list (make-for-each-generator vector-for-each '#(1 2 3)))  ;=> (1 2 3)
(generator->list (make-for-each-generator string-for-each "ab"))       ;=> (#\a #\b)
```

```scheme
(define (for-each-digit proc n)
  (when (> n 0)
    (proc (remainder n 10))
    (for-each-digit proc (quotient n 10))))
(generator->list (make-for-each-generator for-each-digit 1203))   ;=> (3 0 2 1)
```

@proc make-unfold-generator
(make-unfold-generator stop? mapper successor seed) → generator

Returns a generator that yields `(mapper s)` for successive states *s*, stopping when `(stop? s)` is true.

The first state is *seed*, and each following state is `(successor s)`. The generator is
infinite if *stop?* never returns true.

```scheme
(generator->list
 (make-unfold-generator (lambda (s) (> s 5))
                        (lambda (s) (* s 2))
                        (lambda (s) (+ s 1))
                        0))                      ;=> (0 2 4 6 8 10)
```

## Generator operations

These procedures take one or more generators and return a new generator. They do
not read anything from their inputs until the result is called, and the result
is finite if the inputs are.

@proc gcons*
(gcons* obj ... gen) → generator

Returns a generator that yields the *obj* arguments, then the values of *gen*.

```scheme
(generator->list (gcons* 'a 'b (make-range-generator 0 2)))   ;=> (a b 0 1)
(generator->list (gcons* (generator 1)))                       ;=> (1)
```

@proc gappend
(gappend gen ...) → generator

Returns a generator that yields the values of each *gen* in turn, moving to the next when one is exhausted.

```scheme
(generator->list (gappend (make-range-generator 0 3) (generator 'x)))   ;=> (0 1 2 x)
(generator->list (gappend))                                             ;=> ()
```

@proc gflatten
(gflatten gen) → generator

Returns a generator that yields the elements of each list produced by *gen*.

Only one level is flattened, and empty lists contribute nothing.

```scheme
(generator->list (gflatten (generator '(1 2) '(3))))     ;=> (1 2 3)
(generator->list (gflatten (generator '((a)) '(b))))     ;=> ((a) b)
```

```scheme skip=chibi
(generator->list (gflatten (generator '(1) '() '(2))))   ;=> (1 2)
```

> **Portability:** chibi's `gflatten` raises an error when *gen* yields an
> empty list.

@proc ggroup
(ggroup gen k) → generator
(ggroup gen k padding) → generator

Returns a generator that yields lists of *k* consecutive values of *gen*.

If *gen* runs out, the last list is shorter, unless *padding* is given, in which
case the list is filled to length *k* with *padding*.

```scheme
(generator->list (ggroup (make-range-generator 0 7) 3))      ;=> ((0 1 2) (3 4 5) (6))
(generator->list (ggroup (make-range-generator 0 7) 3 'x))   ;=> ((0 1 2) (3 4 5) (6 x x))
(generator->list (ggroup (make-range-generator 0 6) 3 'x))   ;=> ((0 1 2) (3 4 5))
```

@proc gmerge
(gmerge less? gen1 gen2 ...) → generator

Returns a generator that merges the values of the generators in the order given by *less?*.

If the inputs are sorted by *less?*, so is the output. When values are equal, the
one from the leftmost generator comes first. With a single generator, `gmerge`
returns that generator.

```scheme
(generator->list (gmerge < (generator 1 4 7) (generator 2 3 9)))   ;=> (1 2 3 4 7 9)
(generator->list (gmerge < (generator 1 2) (generator 1.0 3)))     ;=> (1 1.0 2 3)
```

@proc gmap
(gmap proc gen1 gen2 ...) → generator

Returns a generator that yields `(proc v1 v2 ...)` for successive values of the generators.

The result stops when any input is exhausted. Unlike [[generator-map->list]], it
reads nothing until it is called.

```scheme
(generator->list (gmap - (make-range-generator 0 3)))             ;=> (0 -1 -2)
(generator->list (gmap cons (generator 1 2 3) (generator 4 5)))   ;=> ((1 . 4) (2 . 5))
```

@proc gcombine
(gcombine proc seed gen1 gen2 ...) → generator

Returns a generator that maps with state, where `(proc v1 ... state)` returns the value to yield and the next state.

*proc* must return two values. The first state is *seed*, and the result stops
when any input is exhausted.

```scheme
(generator->list
 (gcombine (lambda (v sum) (values (+ v sum) (+ v sum)))
           0
           (generator 1 2 3 4)))                ;=> (1 3 6 10)
(generator->list
 (gcombine (lambda (x y i) (values (list i x y) (+ i 1)))
           0
           (generator 'a 'b 'c)
           (generator 1 2)))                    ;=> ((0 a 1) (1 b 2))
```

@proc gfilter
(gfilter pred gen) → generator
(gremove pred gen) → generator
alias: gremove

Returns a generator that yields the values of *gen* that satisfy *pred* (`gfilter`) or do not (`gremove`).

```scheme
(generator->list (gfilter odd? (make-range-generator 0 10)))   ;=> (1 3 5 7 9)
(generator->list (gremove odd? (make-range-generator 0 10)))   ;=> (0 2 4 6 8)
```

@proc gstate-filter
(gstate-filter proc seed gen) → generator

Returns a generator that filters *gen* with state, where `(proc v state)` returns whether to keep *v* and the next state.

*proc* must return two values, a boolean and the new state. The first state is
*seed*, and the final state is discarded.

```scheme
(generator->list
 (gstate-filter (lambda (x seen)
                  (if (memv x seen)
                      (values #f seen)
                      (values #t (cons x seen))))
                '()
                (generator 1 2 1 3 2 4)))       ;=> (1 2 3 4)
```

@proc gtake
(gtake gen k) → generator
(gtake gen k padding) → generator

Returns a generator that yields at most the first *k* values of *gen*.

Without *padding*, the result stops early if *gen* runs out. With *padding*, it
always yields exactly *k* values and pads the end if necessary. `gtake` is safe to
use on infinite generators.

```scheme
(generator->list (gtake (make-range-generator 0) 3))    ;=> (0 1 2)
(generator->list (gtake (generator 1 2) 4))             ;=> (1 2)
(generator->list (gtake (generator 1 2) 4 'pad))        ;=> (1 2 pad pad)
```

see: gdrop, gtake-while

@proc gdrop
(gdrop gen k) → generator

Returns a generator that skips the first *k* values of *gen*, then yields the rest.

It is not an error if *gen* has fewer than *k* values.

```scheme
(generator->list (gdrop (generator 1 2 3 4) 2))   ;=> (3 4)
(generator->list (gdrop (generator 1 2) 5))       ;=> ()
```

@proc gtake-while
(gtake-while pred gen) → generator

Returns a generator that yields values of *gen* while they satisfy *pred*.

The first failing value is consumed from *gen* and discarded.

```scheme
(generator->list (gtake-while odd? (generator 1 3 4 5)))   ;=> (1 3)
(generator->list (gtake-while odd? (generator 2 3)))       ;=> ()
```

@proc gdrop-while
(gdrop-while pred gen) → generator

Returns a generator that skips values of *gen* while they satisfy *pred*, then yields the rest.

*pred* is not called again after the first failing value.

```scheme
(generator->list (gdrop-while odd? (generator 1 3 4 5)))   ;=> (4 5)
(generator->list (gdrop-while odd? (generator 1 3)))       ;=> ()
```

@proc gdelete
(gdelete obj gen) → generator
(gdelete obj gen =) → generator

Returns a generator that yields the values of *gen* except those equal to *obj*.

*=* defaults to [[equal?]] and is called as `(= obj v)`, so a non-symmetric
predicate removes the values for which that call is true.

```scheme
(generator->list (gdelete 3 (generator 1 2 3 4 5 3 6 7)))   ;=> (1 2 4 5 6 7)
(generator->list (gdelete 2 (generator 1 2 3 4) <))         ;=> (1 2)
```

@proc gdelete-neighbor-dups
(gdelete-neighbor-dups gen) → generator
(gdelete-neighbor-dups gen =) → generator

Returns a generator that yields the values of *gen*, dropping each value equal to the one before it.

*=* defaults to [[equal?]]. Like Unix `uniq`, this removes only adjacent
duplicates.

```scheme
(generator->list
 (gdelete-neighbor-dups (list->generator '(a a b c a a a d c))))   ;=> (a b c a d c)
(generator->list
 (gdelete-neighbor-dups (generator 1 1.0 2) =))                    ;=> (1 2)
```

@proc gindex
(gindex value-gen index-gen) → generator

Returns a generator that yields the values of *value-gen* at the indices produced by *index-gen*.

The indices are exact nonnegative integers and must be strictly increasing. The
result stops when either generator is exhausted.

```scheme
(generator->list (gindex (list->generator '(a b c d e f))
                         (list->generator '(0 2 4))))   ;=> (a c e)
(generator->list (gindex (list->generator '(a b c))
                         (list->generator '(0 2 4))))   ;=> (a c)
```

@proc gselect
(gselect value-gen truth-gen) → generator

Returns a generator that yields each value of *value-gen* whose corresponding value from *truth-gen* is true.

The result stops when either generator is exhausted.

```scheme
(generator->list (gselect (list->generator '(a b c d e f))
                          (list->generator '(#t #f #f #t #t #f))))   ;=> (a d e)
```

## Consuming generators

These procedures read values from a generator. Unless a count is given, they read
until the generator is exhausted, so they never return if the generator is
infinite.

@proc generator->list
(generator->list gen) → list
(generator->list gen k) → list

Returns a newly allocated list of the values of *gen*, reading at most *k* if given.

```scheme
(generator->list (generator 1 2 3))                 ;=> (1 2 3)
(generator->list (make-range-generator 0) 3)        ;=> (0 1 2)
(generator->list (generator 1 2) 5)                 ;=> (1 2)
```

The generator keeps its position, so a second call continues where the first one
stopped:

```scheme
(define g (make-range-generator 0 5))
(generator->list g 2)          ;=> (0 1)
(generator->list g)            ;=> (2 3 4)
```

@proc generator->reverse-list
(generator->reverse-list gen) → list
(generator->reverse-list gen k) → list

Returns a newly allocated list of the values of *gen* in reverse order, reading at most *k* if given.

```scheme
(generator->reverse-list (generator 1 2 3))            ;=> (3 2 1)
(generator->reverse-list (make-range-generator 0) 3)   ;=> (2 1 0)
```

@proc generator->vector
(generator->vector gen) → vector
(generator->vector gen k) → vector

Returns a newly allocated vector of the values of *gen*, reading at most *k* if given.

```scheme
(generator->vector (generator 1 2 3))             ;=> #(1 2 3)
(generator->vector (make-range-generator 0) 2)    ;=> #(0 1)
```

@proc generator->vector!
(generator->vector! vector at gen) → k

Stores values of *gen* into *vector* from index *at* until it is full or *gen* is exhausted, and returns the number stored.

It is safe to use on infinite generators.

```scheme
(define v (make-vector 5 0))
(generator->vector! v 1 (generator 'a 'b))     ;=> 2
v                                              ;=> #(0 a b 0 0)
(generator->vector! v 3 (make-range-generator 10))   ;=> 2
v                                              ;=> #(0 a b 10 11)
```

@proc generator->string
(generator->string gen) → string
(generator->string gen k) → string

Returns a newly allocated string of the characters of *gen*, reading at most *k* if given.

It is an error if a value is not a character.

```scheme
(generator->string (generator #\a #\b))            ;=> "ab"
(generator->string (string->generator "hello") 3)  ;=> "hel"
```

@proc generator-fold
(generator-fold proc seed gen1 gen2 ...) → obj

Folds over the values of the generators like SRFI 1 `fold`, calling `(proc v1 v2 ... acc)` with *acc* starting at *seed*.

The result is the final accumulator. With several generators, the fold stops when
the first one is exhausted.

```scheme
(generator-fold cons 'z (generator 'a 'b 'c))              ;=> (c b a . z)
(generator-fold + 0 (generator 1 2 3) (generator 10 20))   ;=> 33
(generator-fold + 0 (generator))                           ;=> 0
```

@proc generator-for-each
(generator-for-each proc gen1 gen2 ...) → unspecified

Calls `(proc v1 v2 ...)` on successive values of the generators until one is exhausted.

The results of *proc* are discarded.

```scheme
(let ((acc '()))
  (generator-for-each (lambda (x y) (set! acc (cons (+ x y) acc)))
                      (generator 1 2 3)
                      (generator 10 20))
  acc)                                            ;=> (22 11)
```

@proc generator-map->list
(generator-map->list proc gen1 gen2 ...) → list

Returns a list of `(proc v1 v2 ...)` for successive values of the generators, stopping when one is exhausted.

This procedure reads all of its inputs immediately, while [[gmap]] is the lazy form.

```scheme
(generator-map->list (lambda (x) (* x x)) (generator 1 2 3))   ;=> (1 4 9)
(generator-map->list + (generator 1 2 3) (generator 10 20))    ;=> (11 22)
```

@proc generator-find
(generator-find pred gen) → obj

Returns the first value of *gen* that satisfies *pred*, or `#f` if *gen* is exhausted first.

Reading stops at the match, so the rest of *gen* is left unread.

```scheme
(generator-find even? (generator 1 3 4 5))     ;=> 4
(generator-find even? (generator 1 3))         ;=> #f
(let* ((g (generator 1 2 3 4))
       (x (generator-find even? g)))
  (list x (g)))                                ;=> (2 3)
```

@proc generator-count
(generator-count pred gen) → k

Returns the number of values of *gen* that satisfy *pred*.

```scheme
(generator-count odd? (make-range-generator 0 10))   ;=> 5
(generator-count odd? (generator))                   ;=> 0
```

@proc generator-any
(generator-any pred gen) → obj

Returns the first true value of `(pred v)` for the values of *gen*, or `#f` if there is none.

Reading stops at the first true result.

```scheme
(generator-any even? (generator 1 2 3))        ;=> #t
(generator-any even? (generator))              ;=> #f
```

```scheme skip=chibi
(generator-any (lambda (x) (and (even? x) (* x 10)))
               (generator 1 2 3))              ;=> 20
```

> **Portability:** chibi's `generator-any` and `generator-every` return `#t`
> instead of the value returned by *pred*.

@proc generator-every
(generator-every pred gen) → obj

Returns `#f` as soon as `(pred v)` is false, and otherwise the last value *pred* returned, or `#t` if *gen* was empty.

Reading stops at the first false result.

```scheme
(generator-every odd? (generator 1 3 5))       ;=> #t
(generator-every odd? (generator 1 2 3))       ;=> #f
(generator-every odd? (generator))             ;=> #t
```

```scheme skip=chibi
(generator-every (lambda (x) (and (odd? x) x))
                 (generator 1 3 5))            ;=> 5
```

@proc generator-unfold
(generator-unfold gen unfold arg ...) → obj

Passes the values of *gen* to *unfold*, a procedure with the signature of SRFI 1 `unfold`, and returns its result.

This is equivalent to `(unfold eof-object? (lambda (x) x) (lambda (x) (gen)) (gen) arg ...)`.
The `vector-unfold` procedures of SRFI 43 and SRFI 133 have a different signature,
so they do not work here.

```scheme import=(srfi_1)
(generator-unfold (make-for-each-generator string-for-each "abc") unfold)
                                               ;=> (#\a #\b #\c)
(generator-unfold (generator 1 2) unfold (lambda (x) '(end)))
                                               ;=> (1 2 end)
```

## Accumulators

Each procedure below returns a new accumulator. Calling the accumulator on a
value other than an end-of-file object adds the value and returns an unspecified
value. Calling it on an end-of-file object returns the result, and you can do
that more than once. It is an error to add a value after that.

@proc make-accumulator
(make-accumulator kons knil finalizer) → accumulator

Returns an accumulator whose state starts as *knil* and becomes `(kons v state)` for each value *v*.

On an end-of-file object, it tail-calls `(finalizer state)` and returns the
result, and *finalizer* runs again on each such call.

```scheme
(define a (make-accumulator cons '() reverse))
(a 1)
(a 2)
(a (eof-object))       ;=> (1 2)
(a (eof-object))       ;=> (1 2)
```

```scheme
(define mx (make-accumulator max -inf.0 (lambda (x) x)))
(mx 3)
(mx 7)
(mx 5)
(mx (eof-object))      ;=> 7.0
```

@proc count-accumulator
(count-accumulator) → accumulator

Returns an accumulator that counts the values passed to it.

```scheme
(define a (count-accumulator))
(a 'x)
(a 'y)
(a (eof-object))       ;=> 2
```

@proc list-accumulator
(list-accumulator) → accumulator
(reverse-list-accumulator) → accumulator
alias: reverse-list-accumulator

Returns an accumulator that collects values into a list, in order (`list-accumulator`) or reversed.

```scheme
(define a (list-accumulator))
(a 1)
(a 2)
(a (eof-object))       ;=> (1 2)
(define r (reverse-list-accumulator))
(r 1)
(r 2)
(r (eof-object))       ;=> (2 1)
((list-accumulator) (eof-object))   ;=> ()
```

@proc vector-accumulator
(vector-accumulator) → accumulator
(reverse-vector-accumulator) → accumulator
alias: reverse-vector-accumulator

Returns an accumulator that collects values into a vector, in order (`vector-accumulator`) or reversed.

```scheme
(define a (vector-accumulator))
(a 1)
(a 2)
(a (eof-object))       ;=> #(1 2)
(define r (reverse-vector-accumulator))
(r 1)
(r 2)
(r (eof-object))       ;=> #(2 1)
```

@proc vector-accumulator!
(vector-accumulator! vector at) → accumulator

Returns an accumulator that stores values into *vector* at consecutive indices from *at*, and returns *vector* on an end-of-file object.

The vector is mutated in place, and it is an error to add more values than fit.

```scheme
(define v (make-vector 4 0))
(define a (vector-accumulator! v 1))
(a 'x)
(a 'y)
(a (eof-object))           ;=> #(0 x y 0)
(eq? v (a (eof-object)))   ;=> #t
```

@proc string-accumulator
(string-accumulator) → accumulator

Returns an accumulator that collects characters into a string.

```scheme
(define a (string-accumulator))
(a #\a)
(a #\b)
(a (eof-object))       ;=> "ab"
```

@proc bytevector-accumulator
(bytevector-accumulator) → accumulator

Returns an accumulator that collects bytes (exact integers 0–255) into a bytevector.

```scheme
(define a (bytevector-accumulator))
(a 1)
(a 255)
(a (eof-object))       ;=> #u8(1 255)
```

@proc bytevector-accumulator!
(bytevector-accumulator! bytevector at) → accumulator

Returns an accumulator that stores bytes into *bytevector* from index *at* and returns *bytevector* on an eof object.

The bytevector is mutated in place, and it is an error to add more bytes than fit.

```scheme
(define bv (make-bytevector 3 0))
(define a (bytevector-accumulator! bv 1))
(a 7)
(a (eof-object))       ;=> #u8(0 7 0)
```

@proc sum-accumulator
(sum-accumulator) → accumulator
(product-accumulator) → accumulator
alias: product-accumulator

Returns an accumulator that adds (`sum-accumulator`) or multiplies its values together.

The empty sum is `0` and the empty product is `1`. Exactness follows the usual
arithmetic rules.

```scheme
(define s (sum-accumulator))
(s 1)
(s 2.5)
(s (eof-object))                     ;=> 3.5
(define p (product-accumulator))
(p 2)
(p 3)
(p (eof-object))                     ;=> 6
((sum-accumulator) (eof-object))     ;=> 0
((product-accumulator) (eof-object)) ;=> 1
```

Because an accumulator is a one-argument procedure, you can pass it to
`generator-for-each` to feed it the values of a generator:

```scheme
(define acc (sum-accumulator))
(generator-for-each acc (make-range-generator 1 5))
(acc (eof-object))                   ;=> 10
```
