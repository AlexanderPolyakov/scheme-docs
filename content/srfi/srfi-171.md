---
title: SRFI 171: Transducers
summary: Composable map/filter/take-style transformations, independent of the collection, applied in one pass with no intermediate lists.
group: Data
order: 15
lib: (srfi 171)
spec: [SRFI 171](https://srfi.schemers.org/srfi-171/srfi-171.html)
imports: (srfi 171)
links: srfi-1, srfi-158, srfi-41
---

A *transducer* is a transformation such as map, filter or take, described
independently of where its input comes from and where its output goes. When you
compose transducers, the result runs in a single pass and builds no intermediate
collections. The same transducer works on lists, vectors, strings, bytevectors,
ports and generators.

```scheme
(define (compose . fs)
  (if (null? fs)
      (lambda (x) x)
      (lambda (x) ((car fs) ((apply compose (cdr fs)) x)))))
(define xform (compose (tfilter odd?) (tmap (lambda (x) (* x x)))))
(list-transduce xform rcons '(1 2 3 4 5))       ;=> (1 9 25)
(vector-transduce xform + #(1 2 3 4 5))         ;=> 35
```

## Reducers

A *reducer* is a procedure that can be called with zero, one or two arguments:

| Call | Returns |
|---|---|
| `(r)` | the identity (initial accumulator) |
| `(r acc)` | the final result, given the last accumulator (completion) |
| `(r acc x)` | the next accumulator |

`+` and `*` already work as reducers, and [[rcons]] is a reducer that builds a
list. A reducer can stop the transduction early by returning a *reduced* value
(see [[reduced]]).

## Transducers and composition

A transducer is a procedure that takes a reducer and returns a new reducer. For
example, `(tmap f)` returns the transducer that applies *f* to each value before
passing it on. Because each transducer wraps the reducer to its right, a
composition of transducers processes the data from left to right. In
`(compose (tfilter odd?) (tmap sqrt))`, the values are filtered first and then
mapped. This is the order of a Unix pipeline, which is the reverse of the usual
reading of `compose`.

The SRFI does not define `compose`. Guile provides one in its core module, but
that module is not part of an R7RS environment, so the examples on this page
define `compose` as shown above.

Stateful transducers such as [[ttake]], [[tdrop]] and [[tdelete-duplicates]]
create their state when they are applied to a reducer, so you can reuse one
transducer value across several transductions.

## Transducers, streams and generators

The `*-transduce` procedures are always eager, and they consume the whole input
unless a step stops the transduction. If you need a lazy pipeline, use
[[srfi-41:]] streams or [[srfi-158:]] generators.

The SRFI was finalized in 2019. Guile provides it, but Chibi does not.

> **Implementation:** Guile also provides `tbatch` and `tfold` in
> `(srfi srfi-171 gnu)`, which are not part of the SRFI.

## Running transductions

@proc list-transduce
(list-transduce xform reducer list) → obj
(list-transduce xform reducer identity list) → obj

Applies `(xform reducer)` to each element of *list* in order and returns the completed result.

The initial accumulator is *identity*, or `(reducer)` if *identity* is omitted.
After the last element, or as soon as a step returns a reduced value, the reducer
is called with the accumulator as its only argument to complete the result. If
the transduction stops early, the remaining elements are not visited.

```scheme
(list-transduce (tmap (lambda (x) (+ x 1))) + '(1 2 3))      ;=> 9
(list-transduce (tmap (lambda (x) (+ x 1))) + 100 '(1 2 3))  ;=> 109
(list-transduce (tfilter odd?) rcons '())                     ;=> ()
(list-transduce (ttake 2) rcons '(1 2 3 4))                   ;=> (1 2)
(list-transduce (tmap -) rcons #(1 2))                        ;=> error
```

see: vector-transduce

@proc vector-transduce
(vector-transduce xform reducer vector) → obj
(vector-transduce xform reducer identity vector) → obj

Applies `(xform reducer)` to each element of *vector*, like [[list-transduce]].

```scheme
(vector-transduce (tmap (lambda (x) (* x 10))) rcons #(1 2 3))  ;=> (10 20 30)
(vector-transduce (tfilter even?) rcount #(1 2 3 4))  ;=> 2
```

@proc string-transduce
(string-transduce xform reducer string) → obj
(string-transduce xform reducer identity string) → obj

Applies `(xform reducer)` to each character of *string*, like [[list-transduce]].

```scheme
(string-transduce (tfilter char-alphabetic?) rcount "a1b2c")  ;=> 3
(list->string
  (string-transduce (tmap char-upcase) rcons "abc"))  ;=> "ABC"
```

@proc bytevector-u8-transduce
(bytevector-u8-transduce xform reducer bytevector) → obj
(bytevector-u8-transduce xform reducer identity bytevector) → obj

Applies `(xform reducer)` to each byte of *bytevector*, as an exact integer, like [[list-transduce]].

```scheme
(bytevector-u8-transduce (tmap values) + #u8(1 2 3))  ;=> 6
(bytevector-u8-transduce (tfilter odd?) rcons #u8(1 2 3))  ;=> (1 3)
```

@proc port-transduce
(port-transduce xform reducer reader) → obj
(port-transduce xform reducer reader port) → obj
(port-transduce xform reducer identity reader port) → obj

Applies `(xform reducer)` to the values returned by `(reader port)` or `(reader)` until it returns an eof object.

*reader* can be any reading procedure, such as `read`, `read-char` or
`read-line`. The port is not closed afterwards. If *port* is omitted, *reader* is
called with no arguments.

```scheme
(port-transduce (tfilter odd?) rcons read (open-input-string "1 2 3 4"))  ;=> (1 3)
(port-transduce (tmap char-upcase) rcons read-char (open-input-string "ab"))  ;=> (#\A #\B)
(port-transduce (tmap values) + 10 read (open-input-string "1 2"))  ;=> 13
```

@proc generator-transduce
(generator-transduce xform reducer generator) → obj
(generator-transduce xform reducer identity generator) → obj

Applies `(xform reducer)` to the values returned by calling *generator* until it returns an eof object.

A generator is a thunk in the sense of [[srfi-158:]]. If the transduction stops
early, the rest of the generator is left unconsumed.

```scheme
(define (list->gen lst)
  (lambda ()
    (if (null? lst)
        (eof-object)
        (let ((x (car lst))) (set! lst (cdr lst)) x))))
(generator-transduce (tmap -) rcons (list->gen '(1 2 3)))  ;=> (-1 -2 -3)
(define g (list->gen '(1 2 3 4)))
(generator-transduce (ttake 2) rcons g)  ;=> (1 2)
(g)                                      ;=> 3
```

## Reducers

@proc rcons
(rcons) → list
(rcons list) → list
(rcons list obj) → list

Collects the values of a transduction into a list in input order.

The identity is `'()`. `rcons` accumulates the values in reverse with `cons` and
reverses the list once on completion, and the completion step may reuse the
accumulator's pairs.

```scheme
(list-transduce (tmap (lambda (x) (+ x 1))) rcons '(0 1 2 3))  ;=> (1 2 3 4)
(rcons)                                  ;=> ()
(rcons '(1) 2)                           ;=> (2 1)
```

@proc reverse-rcons
(reverse-rcons) → list
(reverse-rcons list) → list
(reverse-rcons list obj) → list

Collects the values of a transduction into a list in reverse input order.

When the order does not matter, this is cheaper than [[rcons]].

```scheme
(list-transduce (tmap (lambda (x) (+ x 1))) reverse-rcons '(0 1 2 3))  ;=> (4 3 2 1)
```

@proc rcount
(rcount) → k
(rcount k) → k
(rcount k obj) → k

Counts the values that are passed to it as a reducer.

```scheme
(list-transduce (tfilter odd?) rcount '(1 2 3 4))  ;=> 2
(list-transduce (tfilter odd?) rcount '())         ;=> 0
```

@proc rany
(rany pred) → reducer

Returns a reducer that stops at the first value satisfying *pred* and returns *pred*'s result, or `#f` if there is none.

The identity is `#f`. This is the reducer form of `any` from SRFI 1.

```scheme
(list-transduce (tmap (lambda (x) (+ x 1))) (rany odd?) '(1 3 4 5))  ;=> #t
(list-transduce (tmap (lambda (x) (+ x 1))) (rany odd?) '(1 3 5))    ;=> #f
(list-transduce (tmap values) (rany (lambda (x) (and (odd? x) (* x 10)))) '(2 3 4))  ;=> 30
(list-transduce (tmap values) (rany odd?) '())                       ;=> #f
```

@proc revery
(revery pred) → reducer

Returns a reducer that stops with `#f` at the first value failing *pred*, else returns *pred*'s result on the last value.

The identity is `#t`, so an empty input gives `#t`.

```scheme
(list-transduce (tmap (lambda (x) (+ x 1)))
                (revery (lambda (v) (and (odd? v) v)))
                '(2 4 6))                ;=> 7
(list-transduce (tmap values) (revery odd?) '(1 2 3))  ;=> #f
(list-transduce (tmap values) (revery odd?) '())       ;=> #t
```

## Mapping and filtering

@proc tmap
(tmap proc) → transducer

Returns a stateless transducer that passes on `(proc x)` for each value *x*.

```scheme
(list-transduce (tmap (lambda (x) (* x x))) rcons '(1 2 3))  ;=> (1 4 9)
(list-transduce (tmap car) rcons '((a . 1) (b . 2)))         ;=> (a b)
```

@proc tfilter
(tfilter pred) → transducer

Returns a stateless transducer that passes on only the values satisfying *pred*.

```scheme
(list-transduce (tfilter odd?) rcons '(1 2 3 4 5))  ;=> (1 3 5)
(list-transduce (tfilter string?) rcons '(1 a))     ;=> ()
```

@proc tremove
(tremove pred) → transducer

Returns a stateless transducer that drops the values satisfying *pred*.

```scheme
(list-transduce (tremove odd?) rcons '(1 2 3 4))  ;=> (2 4)
```

@proc tfilter-map
(tfilter-map proc) → transducer

Returns a stateless transducer that passes on `(proc x)` for each *x* where the result is not `#f`.

This is equivalent to `(compose (tmap proc) (tfilter values))`.

```scheme
(list-transduce (tfilter-map (lambda (x) (and (odd? x) (* x x)))) rcons '(1 2 3))  ;=> (1 9)
(list-transduce (tfilter-map (lambda (p) (assq p '((a . 1))))) rcons '(a b))  ;=> ((a . 1))
```

@proc treplace
(treplace mapping) → transducer

Returns a stateless transducer that replaces each value found in *mapping* by its mapped value.

*mapping* can be an association list, whose keys are compared with `equal?`, or
a hash table. It can also be a one-argument procedure that returns the
replacement, or its argument unchanged. Values that are not found are passed on
as they are. It is an error to modify *mapping* while the transducer is in use.

```scheme
(list-transduce (treplace '((a . 1) (b . 2))) rcons '(a b c))  ;=> (1 2 c)
(list-transduce (treplace (lambda (x) (if (eq? x 'a) 'A x))) rcons '(a b))  ;=> (A b)
(list-transduce (treplace '(("x" . 0))) rcons '("x" "y"))  ;=> (0 "y")
```

## Slicing

@proc ttake
(ttake k) → transducer

Returns a transducer that passes on the first *k* values and then stops the transduction.

This transducer is stateful. It stops immediately and never reads later input,
so `ttake` makes transductions over long ports and generators finite.

```scheme
(list-transduce (ttake 2) rcons '(1 2 3 4))  ;=> (1 2)
(list-transduce (ttake 10) rcons '(1 2))     ;=> (1 2)
(list-transduce (ttake 0) rcons '(1 2))      ;=> ()
```

@proc tdrop
(tdrop k) → transducer

Returns a transducer that discards the first *k* values and passes on the rest.

This transducer is stateful.

```scheme
(list-transduce (tdrop 2) rcons '(1 2 3 4))  ;=> (3 4)
(list-transduce (tdrop 9) rcons '(1 2))      ;=> ()
```

@proc ttake-while
(ttake-while pred) → transducer
(ttake-while pred retf) → transducer

Returns a transducer that passes on values while they satisfy *pred* and stops at the first that does not.

This transducer is stateful. When *pred* fails, `(retf acc x)` is called with
the accumulator and the failing value, and its result becomes the final
accumulator. The default *retf* returns *acc* and discards *x*.

```scheme
(list-transduce (ttake-while odd?) rcons '(1 3 4 5))  ;=> (1 3)
(list-transduce (ttake-while odd?
                  (lambda (acc x) (cons (list 'stopped-at x) acc)))
                rcons '(1 3 4 5))        ;=> (1 3 (stopped-at 4))
```

@proc tdrop-while
(tdrop-while pred) → transducer

Returns a transducer that discards values while they satisfy *pred* and passes on everything from the first that does not.

This transducer is stateful. After the first failure, *pred* is not called
again.

```scheme
(list-transduce (tdrop-while odd?) rcons '(1 3 4 5))  ;=> (4 5)
(list-transduce (tdrop-while odd?) rcons '(1 3))      ;=> ()
```

## Flattening

@const tconcatenate
tconcatenate

Passes on each element of every input value, which must be a list.

Only one level of nesting is removed. `tconcatenate` is itself a transducer rather
than a procedure that returns one, so you use it without parentheses.

```scheme
(list-transduce tconcatenate rcons '((1 2) (3 4 5) (6 (7 8) 9)))  ;=> (1 2 3 4 5 6 (7 8) 9)
(list-transduce tconcatenate rcons '(() (1)))  ;=> (1)
```

@proc tappend-map
(tappend-map proc) → transducer

Returns a transducer that passes on each element of the list `(proc x)` for each value *x*.

This is equivalent to `(compose (tmap proc) tconcatenate)`, and corresponds to
`append-map` or `flatMap` in other libraries.

```scheme
(list-transduce (tappend-map (lambda (x) (list x x))) rcons '(1 2))  ;=> (1 1 2 2)
(list-transduce (tappend-map (lambda (x) '())) rcons '(1 2))        ;=> ()
```

@const tflatten
tflatten

Flattens nested lists completely and passes on every leaf that is not a list.

A value that is not a list is passed on as it is, and empty lists produce no
values.

```scheme
(list-transduce tflatten rcons '((1 2) 3 (4 (5 6) 7 8) 9))  ;=> (1 2 3 4 5 6 7 8 9)
(list-transduce tflatten rcons '(1 () (2)))  ;=> (1 2)
```

## Deduplication

@proc tdelete-neighbor-duplicates
(tdelete-neighbor-duplicates) → transducer
(tdelete-neighbor-duplicates equal) → transducer

Returns a transducer that drops each value equal to the one immediately before it.

This transducer is stateful and works like Unix `uniq`. *equal* defaults to
[[equal?]].

```scheme
(list-transduce (tdelete-neighbor-duplicates) rcons '(1 1 2 1 1 3))  ;=> (1 2 1 3)
(list-transduce (tdelete-neighbor-duplicates eq?) rcons '(a a b))   ;=> (a b)
```

```scheme skip=guile
(list-transduce (tdelete-neighbor-duplicates char-ci=?) rcons '(#\a #\A #\b))  ;=> (#\a #\b)
```

> **Portability:** Guile calls *equal* on an internal sentinel value for the
> first element, so a predicate that accepts only some types, such as `char-ci=?`,
> `string=?` or `=`, signals an error. To avoid that, guard the predicate with a
> type check, as in `(lambda (a b) (and (char? a) (char-ci=? a b)))`.

@proc tdelete-duplicates
(tdelete-duplicates) → transducer
(tdelete-duplicates equal) → transducer

Returns a transducer that drops every value equal to one already passed on.

This transducer is stateful. It remembers every value it has seen, in a hash
table when *equal* allows one. *equal* defaults to [[equal?]], and implementations
must support at least `eq?`, `eqv?` and `equal?`. The first occurrence of each
value is kept.

```scheme
(list-transduce (tdelete-duplicates) rcons '(1 2 1 3 2))  ;=> (1 2 3)
(list-transduce (tdelete-duplicates string-ci=?) rcons '("a" "A" "b"))  ;=> ("a" "b")
```

## Grouping

@proc tsegment
(tsegment k) → transducer

Returns a transducer that groups values into lists of *k*, passing on each full list and, at the end, any shorter remainder.

This transducer is stateful.

```scheme
(list-transduce (tsegment 2) rcons '(1 2 3 4 5))  ;=> ((1 2) (3 4) (5))
(list-transduce (tsegment 3) rcons '())           ;=> ()
```

@proc tpartition
(tpartition pred) → transducer

Returns a transducer that groups consecutive values into lists, starting a new list whenever `(pred x)` changes.

This transducer is stateful. It splits the input into runs, which is different
from the two-way split done by `partition` in SRFI 1.

```scheme
(list-transduce (tpartition odd?) rcons '(1 3 2 4 5))  ;=> ((1 3) (2 4) (5))
(list-transduce (tpartition odd?) rcons '())           ;=> ()
```

## Other transducers

@proc tadd-between
(tadd-between obj) → transducer

Returns a transducer that inserts *obj* between consecutive values.

This transducer is stateful. A [[ttake]] that comes after it counts the inserted
values too, so the result can end with *obj*.

```scheme
(list-transduce (tadd-between 'x) rcons '(1 2 3))  ;=> (1 x 2 x 3)
(list-transduce (tadd-between 'x) rcons '())       ;=> ()
(list-transduce (lambda (r) ((tadd-between 0) ((ttake 4) r)))  ; compose
                rcons '(1 2 3))          ;=> (1 0 2 0)
```

@proc tenumerate
(tenumerate) → transducer
(tenumerate start) → transducer

Returns a transducer that passes on `(i . x)` for each value *x*, with *i* counting up from *start* (default 0).

This transducer is stateful.

```scheme
(list-transduce (tenumerate) rcons '(a b))     ;=> ((0 . a) (1 . b))
(list-transduce (tenumerate 1) rcons '(first second third))  ;=> ((1 . first) (2 . second) (3 . third))
```

@proc tlog
(tlog) → transducer
(tlog logger) → transducer

Returns a transducer that calls `(logger acc x)` for each value and passes the value on unchanged.

The logger's result is ignored. The default logger writes *x* and a newline to
the current output port.

```scheme
(list-transduce (tlog) rcons '(a b))     ;=> (a b)
;-| a
;-| b
(list-transduce (tlog (lambda (acc x) (display x))) + '(1 2 3))  ;=> 6
;-| 123
```

## Writing transducers

The procedures below are in the separate library `(srfi 171 meta)`.
You need them only if you write new transducers or collection drivers.

> **Portability:** Guile names this library `(srfi srfi-171 meta)`, and an R7RS
> `(import (srfi 171 meta))` does not find it. The examples below import it
> under Guile's name.

A transducer has the form `(lambda (reducer) (case-lambda ...))`. It returns a
reducer that accepts zero, one or two arguments and passes the zero-argument
(identity) and one-argument (completion) calls on to *reducer*:

```scheme import=(srfi_srfi-171_meta)
(define (compose . fs)
  (if (null? fs)
      (lambda (x) x)
      (lambda (x) ((car fs) ((apply compose (cdr fs)) x)))))
(define (tfirst-two)
  (lambda (reducer)
    (let ((n 0))
      (case-lambda
        (() (reducer))
        ((acc) (reducer acc))
        ((acc x)
         (set! n (+ n 1))
         (let ((acc (reducer acc x)))
           (if (= n 2) (ensure-reduced acc) acc)))))))
(list-transduce (tfirst-two) rcons '(a b c d))  ;=> (a b)
(list-transduce (compose (tmap symbol->string) (tfirst-two)) rcons '(a b c))  ;=> ("a" "b")
```

@proc reduced
(reduced obj) → reduced
lib: (srfi 171 meta)

Returns *obj* wrapped in a container that tells the driver to stop the transduction with *obj* as the result.

```scheme import=(srfi_srfi-171_meta)
(reduced? (reduced 1))                   ;=> #t
(unreduce (reduced 1))                   ;=> 1
(list-reduce (lambda (acc x) (if (> x 2) (reduced acc) (+ acc x))) 0 '(1 2 3 4))  ;=> 3
```

@proc reduced?
(reduced? obj) → boolean
lib: (srfi 171 meta)

Returns `#t` if *obj* is a reduced container.

```scheme import=(srfi_srfi-171_meta)
(reduced? (reduced #f))                  ;=> #t
(reduced? 5)                             ;=> #f
```

@proc unreduce
(unreduce reduced) → obj
lib: (srfi 171 meta)

Returns the value inside the reduced container *reduced*.

```scheme import=(srfi_srfi-171_meta)
(unreduce (reduced '(1 2)))              ;=> (1 2)
```

@proc ensure-reduced
(ensure-reduced obj) → reduced
lib: (srfi 171 meta)

Returns *obj* if it is already reduced, otherwise `(reduced obj)`.

This is useful for stopping after a call to the next reducer, because that
reducer may already have returned a reduced value.

```scheme import=(srfi_srfi-171_meta)
(unreduce (ensure-reduced 1))            ;=> 1
(unreduce (ensure-reduced (reduced 2)))  ;=> 2
```

@proc preserving-reduced
(preserving-reduced reducer) → reducer
lib: (srfi 171 meta)

Returns a reducer that behaves like *reducer* but wraps any reduced result in a second reduced container.

A transducer needs this when it runs an inner reduction with a `*-reduce`
procedure, as [[tconcatenate]] does. The inner driver unwraps one level, so
without the second level the outer transduction would not see that it should
stop.

```scheme import=(srfi_srfi-171_meta)
(define r (preserving-reduced (lambda (acc x) (reduced acc))))
(reduced? (unreduce (r 0 1)))            ;=> #t
(reduced? (list-reduce r 0 '(1 2)))      ;=> #t
```

@proc list-reduce
(list-reduce reducer identity list) → obj
lib: (srfi 171 meta)

Folds the two-argument arity of *reducer* over *list* from *identity*, stopping at the first reduced value and returning it unwrapped.

The reducer's one-argument completion is not called. `list-reduce` is the driver
that [[list-transduce]] uses.

```scheme import=(srfi_srfi-171_meta)
(list-reduce + 0 '(1 2 3))               ;=> 6
(list-reduce (lambda (acc x) (if (> x 2) (reduced acc) (+ acc x))) 0 '(1 2 3 4))  ;=> 3
(list-reduce + 0 '())                    ;=> 0
```

@proc vector-reduce
(vector-reduce reducer identity vector) → obj
(string-reduce reducer identity string) → obj
(bytevector-u8-reduce reducer identity bytevector) → obj
(port-reduce reducer identity reader port) → obj
(generator-reduce reducer identity generator) → obj
alias: string-reduce, bytevector-u8-reduce, port-reduce, generator-reduce
lib: (srfi 171 meta)

Folds *reducer* like [[list-reduce]], over a vector, string, bytevector, the values of `(reader port)` or a generator.

`port-reduce` and `generator-reduce` stop at the first eof object.

```scheme import=(srfi_srfi-171_meta)
(vector-reduce + 0 #(1 2))               ;=> 3
(string-reduce (lambda (acc c) (cons c acc)) '() "ab")  ;=> (#\b #\a)
(bytevector-u8-reduce + 0 #u8(1 2))      ;=> 3
(port-reduce + 0 read (open-input-string "1 2"))  ;=> 3
(generator-reduce (lambda (acc x) x) #f (lambda () (eof-object)))  ;=> #f
```
