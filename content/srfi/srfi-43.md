---
title: SRFI 43: Vector Library
summary: Vector constructors, folds, searching and mutation, with iteration procedures that pass the index first.
group: Data
order: 4
lib: (srfi 43)
spec: [SRFI 43](https://srfi.schemers.org/srfi-43/srfi-43.html)
imports: (srfi 43)
links: srfi-133
---

SRFI 43 extends the R5RS vector procedures with unfolds, folds, index-aware mapping,
searching, binary search, reversal and block copies. It was finalized in 2004 and
has since been superseded by [[srfi-133:]], which keeps almost every name but drops
the index argument so that `vector-map` and `vector-for-each` agree with R7RS. You
should prefer SRFI 133 where it is available. Of the two test implementations,
only Guile provides SRFI 43, and chibi provides SRFI 133 instead.

## The index argument

`vector-map`, `vector-map!`, `vector-for-each`, `vector-fold`, `vector-fold-right`
and `vector-count` call their procedure with the current index as the **first**
argument, before the elements. This is incompatible with R7RS `vector-map` and
`vector-for-each` and with every procedure of the same name in SRFI 133.

```scheme
(vector-map (lambda (i x) (* i x)) #(10 20 30))   ;=> #(0 20 60)
(vector-map (lambda (x) (* 2 x)) #(10 20 30))     ;=> error
```

The fold procedures take the index first, then the state, and then the elements,
as in `(kons i state x ...)`. The unfold procedures pass the index first in both SRFI 43
and SRFI 133. The searching procedures ([[vector-index]], [[vector-skip]],
[[vector-any]], [[vector-every]] and their right-to-left variants) receive only the
elements.

## Importing alongside (scheme base)

`vector-map`, `vector-for-each`, `vector-copy`, `vector->list` and `list->vector`
have the same names as R7RS procedures with different behaviour, and
`vector-fill!` and `vector-copy!` are also exported. Importing two different
bindings for one identifier is an error in an R7RS library, so you need to exclude
the R7RS versions:

```scheme no-test
(import (except (scheme base)
                vector-map vector-for-each vector-copy
                vector->list list->vector vector-fill! vector-copy!)
        (srfi 43))
```

Guile resolves the conflict in favour of the later import and prints a warning.

## Conventions

Procedures that take several vectors stop at the end of the shortest. The exceptions
are [[vector=]], which returns `#f` when lengths differ, and the right-to-left
searches ([[vector-index-right]], [[vector-skip-right]]), for which it is an error
if the lengths differ. Ranges given by *start* and *end* are half-open,
`[start, end)`, and *start* defaults to 0 and *end* to the length of the vector.
It is an error for an index to be out of range, and Guile signals an error in
that case.

## Constructors

@proc make-vector
(make-vector k) → vector
(make-vector k fill) → vector

Returns a newly allocated vector of *k* elements, each initialized to *fill*.

If *fill* is omitted, the contents are unspecified. This is the same as R7RS
[[vectors:make-vector]].

```scheme
(make-vector 3 'x)            ;=> #(x x x)
(make-vector 0 'x)            ;=> #()
(vector-length (make-vector 2)) ;=> 2
```

@proc vector
(vector obj ...) → vector

Returns a newly allocated vector whose elements are the arguments.

This is the same as R7RS [[vectors:vector]].

```scheme
(vector 'a (+ 1 2) "c")       ;=> #(a 3 "c")
(vector)                      ;=> #()
```

@proc vector-unfold
(vector-unfold f length seed ...) → vector

Returns a vector of *length* elements, calling `(f i seed ...)` for each index *i* from 0 upward.

*f* returns one more value than the number of seeds it receives. The first value
is the element for index *i*, and the rest are the seeds for the next call. With
no seeds, *f* receives only the index and returns only the element, so
`vector-unfold` then works as a tabulate procedure. It is an error for the number
of seeds to change between calls. Unlike SRFI 1 [[srfi-1:unfold]], which uses a
stop predicate, `vector-unfold` stops when it has produced *length* elements.

```scheme
(vector-unfold (lambda (i) (* i i)) 4)                       ;=> #(0 1 4 9)
(vector-unfold values 4)                                     ;=> #(0 1 2 3)
(vector-unfold (lambda (i x) (values x (- x 1))) 5 0)        ;=> #(0 -1 -2 -3 -4)
(vector-unfold (lambda (i a b) (values a b (+ a b))) 6 0 1)  ;=> #(0 1 1 2 3 5)
(vector-unfold values 0)                                     ;=> #()
```

see: vector-unfold-right

@proc vector-unfold-right
(vector-unfold-right f length seed ...) → vector

Builds a vector as [[vector-unfold]] does, but fills it from index `length - 1` down to 0.

The seeds are passed from right to left, so the first value produced is stored in
the last slot.

```scheme
(vector-unfold-right (lambda (i x) (values x (+ x 1))) 4 0)
;=> #(3 2 1 0)
(vector-unfold-right (lambda (i x) (values (cons i x) (+ x 1))) 3 0)
;=> #((0 . 2) (1 . 1) (2 . 0))
```

@proc vector-copy
(vector-copy vector) → vector
(vector-copy vector start) → vector
(vector-copy vector start end) → vector
(vector-copy vector start end fill) → vector

Returns a newly allocated copy of the elements of *vector* between *start* and *end*.

Unlike R7RS [[vectors:vector-copy]], *end* may exceed the length of *vector*. In
that case the extra slots are set to *fill*, which defaults to an unspecified
value. The copy is shallow.

```scheme
(vector-copy #(a b c d e))           ;=> #(a b c d e)
(vector-copy #(a b c d e) 3)         ;=> #(d e)
(vector-copy #(a b c d e) 1 3)       ;=> #(b c)
(vector-copy #(a b c) 1 5 'x)        ;=> #(b c x x)
```

see: vector-reverse-copy, vector-copy!

@proc vector-reverse-copy
(vector-reverse-copy vector) → vector
(vector-reverse-copy vector start) → vector
(vector-reverse-copy vector start end) → vector

Returns a newly allocated vector of the elements of *vector* between *start* and *end*, in reverse order.

```scheme
(vector-reverse-copy #(a b c d))       ;=> #(d c b a)
(vector-reverse-copy #(5 4 3 2 1 0) 1 5) ;=> #(1 2 3 4)
(vector-reverse-copy #())              ;=> #()
```

@proc vector-append
(vector-append vector ...) → vector

Returns a newly allocated vector of the elements of all arguments, in order.

This is the same as R7RS [[vectors:vector-append]].

```scheme
(vector-append #(a) #(b c))            ;=> #(a b c)
(vector-append #(a #(b)) #(#(c)))      ;=> #(a #(b) #(c))
(vector-append #(a) #() #(b))          ;=> #(a b)
(vector-append)                        ;=> #()
```

see: vector-concatenate

@proc vector-concatenate
(vector-concatenate list-of-vectors) → vector

Returns a newly allocated vector of the elements of every vector in *list-of-vectors*, in order.

This is equivalent to `(apply vector-append list-of-vectors)`, but it is not
subject to the argument-count limit of [[apply]].

```scheme
(vector-concatenate '(#(a b) #(c d)))  ;=> #(a b c d)
(vector-concatenate '(#() #(a) #()))   ;=> #(a)
(vector-concatenate '())               ;=> #()
```

## Predicates

@proc vector?
(vector? obj) → boolean

Returns `#t` if *obj* is a vector.

This is the same as R7RS [[vectors:vector?]].

```scheme
(vector? #(a b c))     ;=> #t
(vector? #())          ;=> #t
(vector? '(a b c))     ;=> #f
(vector? "abc")        ;=> #f
```

@proc vector-empty?
(vector-empty? vector) → boolean

Returns `#t` if *vector* has length 0.

```scheme
(vector-empty? #())        ;=> #t
(vector-empty? #(a))       ;=> #f
(vector-empty? #(#()))     ;=> #f
```

@proc vector=
(vector= elt=? vector ...) → boolean

Returns `#t` if all *vector*s have the same length and their elements are pairwise equal under *elt=?*.

*elt=?* is always called with two arguments, one element from each of two vectors at
the same index. The order of comparisons is unspecified. With zero or one vector the
result is `#t`. *elt=?* must be consistent with [[eq?]], which means that if two
elements are `eq?`, *elt=?* must return true for them. The implementation may
skip calling it in that case.

```scheme
(vector= eq? #(a b c) #(a b c))        ;=> #t
(vector= = #(1 2 3) #(1 2 3) #(1 2 3)) ;=> #t
(vector= = #(1 2 3 4) #(1 2 3))        ;=> #f
(vector= eq?)                          ;=> #t
(vector= eq? (vector (vector 'a)) (vector (vector 'a)))     ;=> #f
(vector= equal? (vector (vector 'a)) (vector (vector 'a)))  ;=> #t
```

## Selectors

@proc vector-ref
(vector-ref vector k) → obj

Returns element *k* of *vector*, counting from zero.

It is an error if *k* is not a valid index. This is the same as R7RS
[[vectors:vector-ref]].

```scheme
(vector-ref #(a b c) 1)    ;=> b
(vector-ref #(a b c) 3)    ;=> error
```

@proc vector-length
(vector-length vector) → k

Returns the number of elements in *vector*.

This is the same as R7RS [[vectors:vector-length]].

```scheme
(vector-length #(a b c))   ;=> 3
(vector-length #())        ;=> 0
```

## Iteration

@proc vector-fold
(vector-fold kons knil vector1 vector2 ...) → obj

Folds *kons* over the elements left to right, calling `(kons i state x ...)` with the index first.

The state starts as *knil*, and the value of each call becomes the new state. With
several vectors, the fold stops at the end of the shortest. The elements are
always visited strictly left to right.

The argument order differs from both SRFI 1 [[srfi-1:fold]] (`(kons x state)`) and
SRFI 133 [[srfi-133:vector-fold]] (`(kons state x)`).

```scheme
(vector-fold (lambda (i acc x) (+ acc x)) 0 #(1 2 3))           ;=> 6
(vector-fold (lambda (i acc x) (cons x acc)) '() #(a b c))      ;=> (c b a)
(vector-fold (lambda (i acc x) (cons (cons i x) acc)) '() #(a b))
;=> ((1 . b) (0 . a))
(vector-fold (lambda (i acc x y) (+ acc (* x y))) 0 #(1 2 3) #(4 5))
;=> 14
(vector-fold (lambda (i acc x) (+ acc x)) 0 #())               ;=> 0
```

see: vector-fold-right

@proc vector-fold-right
(vector-fold-right kons knil vector1 vector2 ...) → obj

Folds *kons* over the elements as [[vector-fold]] does, but from right to left.

As in `vector-fold`, `(kons i state x ...)` receives the index first. With several
vectors, only the indices below the shortest length are visited, starting from the
highest of them.

```scheme
(vector-fold-right (lambda (i acc x) (cons x acc)) '() #(a b c))
;=> (a b c)
(vector-fold-right (lambda (i acc x y) (cons (list i x y) acc)) '() #(1 2 3) #(4 5))
;=> ((0 1 4) (1 2 5))
```

@proc vector-map
(vector-map f vector1 vector2 ...) → vector

Returns a newly allocated vector of the results of `(f i x ...)` for each index *i*, passing the index first.

The result has the length of the shortest argument. The order in which *f* is
applied is unspecified.

R7RS [[vectors:vector-map]] and SRFI 133 [[srfi-133:vector-map]] call `(f x ...)`
without the index, so passing a one-argument *f* written for those procedures
causes an arity error here.

```scheme
(vector-map (lambda (i x) (* x x)) #(1 2 3 4))       ;=> #(1 4 9 16)
(vector-map (lambda (i x) (+ i x)) #(1 2 3 4))       ;=> #(1 3 5 7)
(vector-map (lambda (i x y) (+ x y)) #(1 2 3) #(10 20)) ;=> #(11 22)
(vector-map (lambda (x) x) #(1 2))                   ;=> error
```

see: vector-map!, vector-for-each

@proc vector-map!
(vector-map! f vector1 vector2 ...) → unspecified

Replaces each element of *vector1* with the result of `(f i x ...)`, passing the index first.

Only indices below the length of the shortest argument are updated, and the rest
of *vector1* is left unchanged. The order of application is unspecified, so *f*
must not read or write *vector1*.

```scheme
(define v (vector 1 2 3))
(vector-map! (lambda (i x) (* 10 x)) v)
v                                                    ;=> #(10 20 30)
(vector-map! (lambda (i x) i) v)
v                                                    ;=> #(0 1 2)
```

```scheme
(define v (vector 1 2 3))
(vector-map! (lambda (i x y) (+ x y)) v #(10 20))
v                                                    ;=> #(11 22 3)
```

@proc vector-for-each
(vector-for-each f vector1 vector2 ...) → unspecified

Calls `(f i x ...)` for each index *i* in increasing order, passing the index first.

Iteration stops at the end of the shortest vector. Unlike [[vector-map]],
`vector-for-each` guarantees the order of calls. R7RS
[[vectors:vector-for-each]] does not pass the index.

```scheme
(vector-for-each (lambda (i x) (display i) (display x)) #(a b c))  ;-| 0a1b2c
(vector-for-each (lambda (i x y) (display (+ x y))) #(1 2 3) #(10 20)) ;-| 1122
```

@proc vector-count
(vector-count pred vector1 vector2 ...) → k

Returns the number of indices for which `(pred i x ...)` is true, passing the index first.

Counting stops at the end of the shortest vector. SRFI 133
[[srfi-133:vector-count]] does not pass the index.

```scheme
(vector-count (lambda (i x) (even? x)) #(3 1 4 1 5 9 2 5 6))       ;=> 3
(vector-count (lambda (i x y) (< x y)) #(1 3 6 9) #(2 4 6 8 10 12)) ;=> 2
(vector-count (lambda (i x) (= i x)) #(0 5 2 7))                   ;=> 2
(vector-count even? #(1 2))                                        ;=> error
```

## Searching

@proc vector-index
(vector-index pred vector1 vector2 ...) → k or #f

Returns the first index at which `(pred x ...)` is true, or `#f` if there is none.

*pred* receives only the elements without the index. The search stops at the end
of the shortest vector.

```scheme
(vector-index even? #(3 1 4 1 5 9))                     ;=> 2
(vector-index < #(3 1 4 1 5 9 2 5 6) #(2 7 1 8 2))      ;=> 1
(vector-index = #(3 1 4 1 5 9 2 5 6) #(2 7 1 8 2))      ;=> #f
(vector-index even? #())                                ;=> #f
```

see: vector-skip, vector-any

@proc vector-index-right
(vector-index-right pred vector1 vector2 ...) → k or #f

Returns the last index at which `(pred x ...)` is true, or `#f` if there is none.

The search runs from right to left. It is an error if the vectors differ in length.

```scheme
(vector-index-right even? #(3 1 4 1 6 9))     ;=> 4
(vector-index-right even? #(1 3))             ;=> #f
```

@proc vector-skip
(vector-skip pred vector1 vector2 ...) → k or #f

Returns the first index at which `(pred x ...)` is false, or `#f` if there is none.

This is equivalent to [[vector-index]] with the negation of *pred*.

```scheme
(vector-skip number? #(1 2 a b 3 4 c d))      ;=> 2
(vector-skip number? #(1 2))                  ;=> #f
(vector-skip = #(1 2 3) #(1 2 4))             ;=> 2
```

@proc vector-skip-right
(vector-skip-right pred vector1 vector2 ...) → k or #f

Returns the last index at which `(pred x ...)` is false, or `#f` if there is none.

Searches right to left. It is an error if the vectors differ in length.

```scheme
(vector-skip-right number? #(1 2 a b 3 4 c d))  ;=> 7
(vector-skip-right number? #(1 a 2))            ;=> 1
```

@proc vector-binary-search
(vector-binary-search vector value cmp) → k or #f

Returns the index of an element of the sorted *vector* that matches *value* under *cmp*, or `#f`.

*cmp* is a three-way comparison that returns a negative integer, zero or a
positive integer as its first argument is less than, equal to or greater than its
second. Guile and the reference implementation call `(cmp element value)`, so the
element type and the search key may differ. *vector* must be sorted consistently
with *cmp*. The search takes O(log n) time.

```scheme
(vector-binary-search #(1 3 5 7) 5 -)         ;=> 2
(vector-binary-search #(1 3 5 7) 4 -)         ;=> #f
(vector-binary-search #() 4 -)                ;=> #f
```

The following example searches records by key:

```scheme
(define table #((1 . one) (3 . three) (5 . five)))
(define (cmp-key entry key) (- (car entry) key))
(vector-binary-search table 3 cmp-key)        ;=> 1
```

@proc vector-any
(vector-any pred vector1 vector2 ...) → obj

Returns the first true value of `(pred x ...)`, scanning left to right, or `#f`.

The result is the value that *pred* returned, which need not be `#t`. The scan
stops at the end of the shortest vector.

```scheme
(vector-any (lambda (x) (and (even? x) (* x x))) #(1 3 4 6))  ;=> 16
(vector-any odd? #(2 4))                                      ;=> #f
(vector-any odd? #())                                         ;=> #f
(vector-any > #(1 2 3) #(2 1))                                ;=> #t
```

@proc vector-every
(vector-every pred vector1 vector2 ...) → obj

Returns the value of the last call to `(pred x ...)` if every call returns true, otherwise `#f`.

The scan runs left to right and stops at the first false result. If the shortest
vector is empty, the result is `#t`.

```scheme
(vector-every (lambda (x) (and (odd? x) x)) #(1 3 5))  ;=> 5
(vector-every odd? #(1 2 3))                           ;=> #f
(vector-every odd? #())                                ;=> #t
(vector-every < #(1 2 3) #(2 3))                       ;=> #t
```

## Mutators

@proc vector-set!
(vector-set! vector k obj) → unspecified

Stores *obj* in element *k* of *vector*.

It is an error if *k* is out of range or *vector* is a literal constant. This is
the same as R7RS [[vectors:vector-set!]].

```scheme
(define v (vector 1 2 3))
(vector-set! v 0 'x)
v                          ;=> #(x 2 3)
```

@proc vector-swap!
(vector-swap! vector i j) → unspecified

Exchanges elements *i* and *j* of *vector*.

```scheme
(define v (vector 1 2 3 4 5))
(vector-swap! v 0 4)
v                          ;=> #(5 2 3 4 1)
(vector-swap! v 2 2)
v                          ;=> #(5 2 3 4 1)
```

@proc vector-fill!
(vector-fill! vector fill) → unspecified
(vector-fill! vector fill start) → unspecified
(vector-fill! vector fill start end) → unspecified

Stores *fill* in every element of *vector* between *start* and *end*.

This is the same as R7RS [[vectors:vector-fill!]].

```scheme
(define v (vector 1 2 3 4 5))
(vector-fill! v 'x 1 3)
v                          ;=> #(1 x x 4 5)
(vector-fill! v 0)
v                          ;=> #(0 0 0 0 0)
```

@proc vector-reverse!
(vector-reverse! vector) → unspecified
(vector-reverse! vector start) → unspecified
(vector-reverse! vector start end) → unspecified

Reverses in place the elements of *vector* between *start* and *end*.

The reversal is shallow, so nested vectors are not reversed.

```scheme
(define v (vector 1 2 3 4 5))
(vector-reverse! v)
v                          ;=> #(5 4 3 2 1)
(vector-reverse! v 1 4)
v                          ;=> #(5 2 3 4 1)
```

@proc vector-copy!
(vector-copy! to at from) → unspecified
(vector-copy! to at from start) → unspecified
(vector-copy! to at from start end) → unspecified

Copies the elements of *from* between *start* and *end* into *to*, beginning at index *at*.

It is an error if *to* has fewer than `at + (end - start)` elements. Overlapping
source and destination ranges in the same vector are handled correctly. This is
the same as R7RS [[vectors:vector-copy!]]. The SRFI 43 text names the arguments *target*,
*tstart*, *source*, *sstart* and *send*.

```scheme
(define v (vector 1 2 3 4 5))
(vector-copy! v 0 #(a b))
v                          ;=> #(a b 3 4 5)
(vector-copy! v 1 v 0 3)
v                          ;=> #(a a b 3 5)
(vector-copy! (vector 1 2) 1 #(a b c))  ;=> error
```

@proc vector-reverse-copy!
(vector-reverse-copy! to at from) → unspecified
(vector-reverse-copy! to at from start) → unspecified
(vector-reverse-copy! to at from start end) → unspecified

Copies elements as [[vector-copy!]] does, but writes them into *to* in reverse order.

It is an error if *to* and *from* are the same vector and the ranges overlap, except
when *at* equals *start*, in which case the range is reversed in place.

```scheme
(define v (vector 1 2 3 4 5))
(vector-reverse-copy! v 0 #(a b c) 1)
v                          ;=> #(c b 3 4 5)
(vector-reverse-copy! v 1 v 1 4)
v                          ;=> #(c 4 3 b 5)
```

## Conversion

@proc vector->list
(vector->list vector) → list
(vector->list vector start) → list
(vector->list vector start end) → list

Returns a newly allocated list of the elements of *vector* between *start* and *end*.

This is the same as R7RS [[vectors:vector->list]].

```scheme
(vector->list #(a b c d))        ;=> (a b c d)
(vector->list #(a b c d) 1 3)    ;=> (b c)
(vector->list #())               ;=> ()
```

@proc reverse-vector->list
(reverse-vector->list vector) → list
(reverse-vector->list vector start) → list
(reverse-vector->list vector start end) → list

Returns a newly allocated list of the elements of *vector* between *start* and *end*, last element first.

```scheme
(reverse-vector->list #(a b c d))      ;=> (d c b a)
(reverse-vector->list #(a b c d) 1)    ;=> (d c b)
(reverse-vector->list #(a b c d) 1 3)  ;=> (c b)
```

@proc list->vector
(list->vector list) → vector

Returns a newly allocated vector of the elements of *list*.

The SRFI defines only the one-argument form, but Guile also accepts *start* and
*end*.

```scheme
(list->vector '(a b c))          ;=> #(a b c)
(list->vector '())               ;=> #()
```

@proc reverse-list->vector
(reverse-list->vector list) → vector

Returns a newly allocated vector of the elements of *list* in reverse order.

```scheme
(reverse-list->vector '(a b c))  ;=> #(c b a)
(reverse-list->vector '())       ;=> #()
```
