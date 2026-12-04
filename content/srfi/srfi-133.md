---
title: SRFI 133: Vector Library (R7RS-compatible)
summary: Vector constructors, folds, searching, partitioning and mutation, compatible with R7RS vector-map.
group: Data
order: 5
lib: (srfi 133)
spec: [SRFI 133](https://srfi.schemers.org/srfi-133/srfi-133.html)
imports: (srfi 133)
links: srfi-43
---

SRFI 133 is the R7RS-compatible revision of [[srfi-43:]]. It provides unfolds,
folds, searching, binary search, partitioning, reversal and block copies for
ordinary vectors. It was finalized in 2016 and supersedes SRFI 43, so new code
should use it. Every R7RS vector procedure it re-exports has the R7RS definition,
which means you can import it next to `(scheme base)` without conflicts. Of the two test implementations, only chibi
provides SRFI 133; Guile provides SRFI 43.

## Difference from SRFI 43

SRFI 43 passes the current index as the first argument to the procedure given to
`vector-map`, `vector-map!`, `vector-for-each`, `vector-fold`, `vector-fold-right`
and `vector-count`. In SRFI 133 these procedures receive only the elements, with
the state first for folds, which matches R7RS.

```scheme
(vector-map (lambda (x) (* 2 x)) #(1 2 3))                ;=> #(2 4 6)
(vector-fold (lambda (acc x) (cons x acc)) '() #(a b c))  ;=> (c b a)
```

In SRFI 43 the same calls are written `(lambda (i x) ...)` and
`(lambda (i acc x) ...)`. Code moved from SRFI 43 that keeps the index parameter
fails with an arity error or silently treats the index as data. The unfold
procedures still pass the index in both SRFIs.

In addition, [[vector-copy]] has no *fill* argument, and SRFI 133 adds
[[vector-append-subvectors]], [[vector-cumulate]], [[vector-partition]],
[[vector-unfold!]], [[vector-unfold-right!]], [[vector->string]] and
[[string->vector]].

## Conventions

Procedures that take several vectors stop at the end of the shortest. The exceptions
are [[vector=]], which returns `#f` when lengths differ, the right-to-left searches
([[vector-index-right]], [[vector-skip-right]]), for which it is an error if the
lengths differ, and [[vector-map!]], for which it is an error if the first vector is
longer than any other. Ranges given by *start* and *end* are half-open,
`[start, end)`, with *start* defaulting to 0 and *end* to the length of the vector.
It is an error for an index to be out of range.

> **Portability:** chibi's `vector-map`, `vector-fold`, `vector-fold-right` and
> `vector-count` signal an error when the first vector is longer than a later one.
> To avoid this, put the shortest vector first or trim the others with
> [[vector-copy]].

## Constructors

@proc make-vector
(make-vector k) → vector
(make-vector k fill) → vector

Returns a newly allocated vector of *k* elements, each initialized to *fill*.

Without *fill* the contents are unspecified. This is the same as R7RS
[[vectors:make-vector]].

```scheme
(make-vector 3 'x)              ;=> #(x x x)
(make-vector 0 'x)              ;=> #()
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
is the element for index *i*, and the rest are the seeds for the next call. With no
seeds *f* receives only the index and returns only the element, so `vector-unfold`
then works as a tabulate procedure. Unlike the
mapping procedures, *f* receives the index here, as in SRFI 43. It is an error for
the number of seeds to change between calls. The unfold ends after *length*
elements, whereas SRFI 1 [[srfi-1:unfold]] uses a stop predicate.

```scheme
(vector-unfold (lambda (i) (* i i)) 4)                       ;=> #(0 1 4 9)
(vector-unfold values 4)                                     ;=> #(0 1 2 3)
(vector-unfold (lambda (i x) (values x (- x 1))) 5 0)        ;=> #(0 -1 -2 -3 -4)
(vector-unfold (lambda (i a b) (values a b (+ a b))) 6 0 1)  ;=> #(0 1 1 2 3 5)
(vector-unfold values 0)                                     ;=> #()
```

see: vector-unfold-right, vector-unfold!

@proc vector-unfold-right
(vector-unfold-right f length seed ...) → vector

Returns a vector built as by [[vector-unfold]], but filled from index `length - 1` down to 0.

The seeds are passed from right to left, so the first value produced goes in the last slot.

```scheme
(vector-unfold-right (lambda (i x) (values x (+ x 1))) 4 0)
;=> #(3 2 1 0)
(vector-unfold-right (lambda (i x) (values (cons i x) (+ x 1))) 5 0)
;=> #((0 . 4) (1 . 3) (2 . 2) (3 . 1) (4 . 0))
```

@proc vector-copy
(vector-copy vector) → vector
(vector-copy vector start) → vector
(vector-copy vector start end) → vector

Returns a newly allocated copy of the elements of *vector* between *start* and *end*.

This is the same as R7RS [[vectors:vector-copy]], and the copy is shallow. SRFI 43's optional
*fill* argument, which allowed *end* past the length of *vector*, is not supported.

```scheme
(vector-copy #(a b c d e))           ;=> #(a b c d e)
(vector-copy #(a b c d e) 3)         ;=> #(d e)
(vector-copy #(a b c d e) 1 3)       ;=> #(b c)
(vector-copy #(a b c) 1 5)           ;=> error
```

see: vector-reverse-copy, vector-copy!

@proc vector-reverse-copy
(vector-reverse-copy vector) → vector
(vector-reverse-copy vector start) → vector
(vector-reverse-copy vector start end) → vector

Returns a newly allocated vector of the elements of *vector* between *start* and *end*, in reverse order.

```scheme
(vector-reverse-copy #(a b c d))         ;=> #(d c b a)
(vector-reverse-copy #(5 4 3 2 1 0) 1 5) ;=> #(1 2 3 4)
(vector-reverse-copy #())                ;=> #()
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

see: vector-concatenate, vector-append-subvectors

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

@proc vector-append-subvectors
(vector-append-subvectors vector start end ...) → vector

Returns a newly allocated vector of the elements of each *vector* between its *start* and *end*, in order.

The arguments are given in triples of vector, start and end. This generalizes
[[vector-append]] and avoids copying each slice first.

```scheme
(vector-append-subvectors #(a b c d e) 0 2 #(f g h i j) 2 4)  ;=> #(a b h i)
(vector-append-subvectors #(a b c) 1 1 #(d e) 0 2)            ;=> #(d e)
(vector-append-subvectors)                                    ;=> #()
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
result is `#t`. Unlike SRFI 43, *elt=?* need not be consistent with [[eq?]], so `=`
gives IEEE semantics for NaN.

```scheme
(vector= eq? #(a b c) #(a b c))        ;=> #t
(vector= = #(1 2 3) #(1 2 3) #(1 2 3)) ;=> #t
(vector= = #(1 2 3 4) #(1 2 3))        ;=> #f
(vector= eq?)                          ;=> #t
(vector= = #(+nan.0) #(+nan.0))        ;=> #f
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

Folds *kons* over the elements left to right, calling `(kons state x ...)`.

The state starts as *knil* and is replaced by the value of each call. The state
comes first, which is the opposite of SRFI 1 [[srfi-1:fold]] (`(kons x state)`),
and SRFI 43 [[srfi-43:vector-fold]] also passes the index, as `(kons i state x)`. With several
vectors the fold stops at the end of the shortest.

```scheme
(vector-fold + 0 #(1 2 3))                                ;=> 6
(vector-fold (lambda (acc x) (cons x acc)) '() #(a b c))  ;=> (c b a)
(vector-fold (lambda (len s) (max len (string-length s))) 0 #("a" "abc" "ab"))
;=> 3
(vector-fold (lambda (acc x y) (+ acc (* x y))) 0 #(1 2) #(4 5 6))  ;=> 14
(vector-fold + 0 #())                                     ;=> 0
```

```scheme skip=chibi
(vector-fold (lambda (acc x y) (+ acc (* x y))) 0 #(1 2 3) #(4 5))  ;=> 14
```

see: vector-fold-right, vector-cumulate

@proc vector-fold-right
(vector-fold-right kons knil vector1 vector2 ...) → obj

Folds *kons* over the elements like [[vector-fold]], but from right to left.

With several vectors only the indices below the shortest length are visited,
starting from the highest of them.

```scheme
(vector-fold-right (lambda (acc x) (cons x acc)) '() #(a b c))
;=> (a b c)
(vector-fold-right (lambda (acc x y) (cons (+ x y) acc)) '() #(1 2) #(4 5 6))
;=> (5 7)
```

@proc vector-map
(vector-map f vector1 vector2 ...) → vector

Returns a newly allocated vector of the results of `(f x ...)` applied to the elements at each index.

This is the same as R7RS [[vectors:vector-map]]. The result has the length of the shortest
argument. The order in which *f* is applied is unspecified. SRFI 43
[[srfi-43:vector-map]] passes the index as an extra first argument.

```scheme
(vector-map (lambda (x) (* x x)) #(1 2 3 4))     ;=> #(1 4 9 16)
(vector-map + #(1 2) #(10 20 30))                ;=> #(11 22)
(vector-map (lambda (i x) (+ i x)) #(1 2 3))     ;=> error
```

```scheme skip=chibi
(vector-map + #(1 2 3) #(10 20))                 ;=> #(11 22)
```

see: vector-map!, vector-for-each

@proc vector-map!
(vector-map! f vector1 vector2 ...) → unspecified

Replaces each element of *vector1* with the result of `(f x ...)` applied to the elements at that index.

It is an error if *vector1* is longer than any other argument. The order of
application is unspecified, so *f* must not read or write *vector1*.

```scheme
(define v (vector 1 2 3))
(vector-map! (lambda (x) (* 10 x)) v)
v                                 ;=> #(10 20 30)
(vector-map! + v #(1 2 3 4))
v                                 ;=> #(11 22 33)
```

@proc vector-for-each
(vector-for-each f vector1 vector2 ...) → unspecified

Calls `(f x ...)` on the elements at each index, in increasing index order.

This is the same as R7RS [[vectors:vector-for-each]], and it stops at the end of
the shortest vector. Unlike [[vector-map]], it guarantees the order of calls. SRFI 43
[[srfi-43:vector-for-each]] passes the index as an extra first argument.

```scheme
(vector-for-each display #(a b c))                               ;-| abc
(vector-for-each (lambda (x y) (display (+ x y))) #(1 2 3) #(10 20)) ;-| 1122
```

@proc vector-count
(vector-count pred vector1 vector2 ...) → k

Returns the number of indices at which `(pred x ...)` is true.

Counting stops at the end of the shortest vector. SRFI 43
[[srfi-43:vector-count]] passes the index as an extra first argument.

```scheme
(vector-count even? #(3 1 4 1 5 9 2 5 6))           ;=> 3
(vector-count < #(1 3 6 9) #(2 4 6 8 10 12))        ;=> 2
(vector-count even? #())                            ;=> 0
```

```scheme skip=chibi
(vector-count < #(1 3 6 9 1) #(2 4 6 8))            ;=> 2
```

@proc vector-cumulate
(vector-cumulate f knil vector) → vector

Returns a newly allocated vector of the running results of `(f acc x)`, starting from *knil*.

Element *i* of the result is `(f r x)`, where *r* is element *i - 1* of the result
(or *knil* for *i* = 0) and *x* is element *i* of *vector*, so the result is a
prefix scan. A 2016 erratum changed the argument order from
`(vector-cumulate f vector knil)`.

```scheme
(vector-cumulate + 0 #(3 1 4 1 5 9 2 5 6))  ;=> #(3 4 8 9 14 23 25 30 36)
(vector-cumulate max 0 #(1 3 2 5 4))        ;=> #(1 3 3 5 5)
(vector-cumulate + 0 #())                   ;=> #()
```

## Searching

@proc vector-index
(vector-index pred vector1 vector2 ...) → k or #f

Returns the first index at which `(pred x ...)` is true, or `#f` if there is none.

The search stops at the end of the shortest vector.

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

The search goes from right to left, and it is an error if the vectors differ in length.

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

The search goes from right to left, and it is an error if the vectors differ in length.

```scheme
(vector-skip-right number? #(1 2 a b 3 4 c d))  ;=> 7
(vector-skip-right number? #(1 a 2))            ;=> 1
```

@proc vector-binary-search
(vector-binary-search vector value cmp) → k or #f

Returns the index of an element of the sorted *vector* that matches *value* under *cmp*, or `#f`.

*cmp* is a three-way comparison that returns a negative integer, zero or a
positive integer when its first argument is less than, equal to or greater than
its second. The sample implementation calls `(cmp element value)`. If several
elements match, any of their indices may be returned. *vector* must be sorted
consistently with *cmp*, and the search takes O(log n) time.

```scheme
(vector-binary-search #(1 3 5 7) 5 -)         ;=> 2
(vector-binary-search #(1 3 5 7) 4 -)         ;=> #f
(vector-binary-search #() 4 -)                ;=> #f
```

The following example searches records by key, with the element as the first argument:

```scheme skip=chibi
(define table #((1 . one) (3 . three) (5 . five)))
(define (cmp-key entry key) (- (car entry) key))
(vector-binary-search table 3 cmp-key)        ;=> 1
```

> **Portability:** chibi calls `(cmp value element)`, which is the reverse of the
> sample implementation. A comparison such as `-` on two values of the same type
> works either way, but a comparison between an element and a key of a different
> type does not. The sample implementation also accepts optional *start* and *end*
> arguments, which chibi does not.

@proc vector-any
(vector-any pred vector1 vector2 ...) → obj

Returns the first true value of `(pred x ...)`, scanning left to right, or `#f`.

The result is the value that *pred* produced rather than `#t`. The scan stops at
the end of the shortest vector.

```scheme
(vector-any (lambda (x) (and (even? x) (* x x))) #(1 3 4 6))  ;=> 16
(vector-any odd? #(2 4))                                      ;=> #f
(vector-any odd? #())                                         ;=> #f
(vector-any > #(1 2 3) #(2 1))                                ;=> #t
```

@proc vector-every
(vector-every pred vector1 vector2 ...) → obj

Returns the value of the last call to `(pred x ...)` if every call returns true, otherwise `#f`.

The scan goes from left to right and stops at the first false result. If the
shortest vector is empty, the result is `#t`.

```scheme
(vector-every (lambda (x) (and (odd? x) x)) #(1 3 5))  ;=> 5
(vector-every odd? #(1 2 3))                           ;=> #f
(vector-every odd? #())                                ;=> #t
(vector-every < #(1 2 3) #(2 3))                       ;=> #t
```

@proc vector-partition
(vector-partition pred vector) → (values vector k)

Returns a newly allocated vector with the elements satisfying *pred* first and the rest after, and the count of the former.

Both groups keep their original relative order, so the partition is stable. The
second value is the index at which the non-matching elements begin, which is the
length of *vector* when every element matches.

```scheme
(vector-partition even? #(1 2 3 4 5))   ;=> (values #(2 4 1 3 5) 2)
(vector-partition even? #(2 4))         ;=> (values #(2 4) 2)
(vector-partition even? #(1 3))         ;=> (values #(1 3) 0)
(vector-partition even? #())            ;=> (values #() 0)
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

It is an error if *to* has fewer than `at + (end - start)` elements. When the
source and destination ranges overlap, the result is as if the source were first
copied to a temporary vector. This is the same as R7RS [[vectors:vector-copy!]].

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

Copies elements like [[vector-copy!]], but writes them into *to* in reverse order.

```scheme
(define v (vector 1 2 3 4 5))
(vector-reverse-copy! v 0 #(a b c) 1)
v                          ;=> #(c b 3 4 5)
(vector-reverse-copy! v 2 #(x y z))
v                          ;=> #(c b z y x)
```

@proc vector-unfold!
(vector-unfold! f vector start end seed ...) → unspecified

Unfolds like [[vector-unfold]], but stores the generated elements into *vector* between *start* and *end*.

*f* is called as `(f i seed ...)` with *i* running from *start* up to `end - 1`,
and the index is the position in *vector*. Elements outside the range are not touched.

```scheme
(define v (vector 1 2 3 4 5))
(vector-unfold! (lambda (i) (* i 10)) v 1 3)
v                          ;=> #(1 10 20 4 5)
(vector-unfold! (lambda (i x) (values x (+ x 1))) v 0 5 100)
v                          ;=> #(100 101 102 103 104)
```

@proc vector-unfold-right!
(vector-unfold-right! f vector start end seed ...) → unspecified

Unfolds like [[vector-unfold!]], but fills the range from `end - 1` down to *start*.

```scheme
(define v (vector 1 2 3 4 5))
(vector-unfold-right! (lambda (i x) (values x (+ x 1))) v 1 4 0)
v                          ;=> #(1 2 1 0 5)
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

This is the same as R7RS [[vectors:list->vector]].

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

@proc vector->string
(vector->string vector) → string
(vector->string vector start) → string
(vector->string vector start end) → string

Returns a newly allocated string of the characters in *vector* between *start* and *end*.

It is an error if any element in the range is not a character. This is the same
as R7RS [[vectors:vector->string]].

```scheme
(vector->string #(#\a #\b #\c))     ;=> "abc"
(vector->string #(#\a #\b #\c) 1)   ;=> "bc"
(vector->string #())                ;=> ""
```

@proc string->vector
(string->vector string) → vector
(string->vector string start) → vector
(string->vector string start end) → vector

Returns a newly allocated vector of the characters of *string* between *start* and *end*.

This is the same as R7RS [[vectors:string->vector]].

```scheme
(string->vector "abc")       ;=> #(#\a #\b #\c)
(string->vector "abc" 1 2)   ;=> #(#\b)
(string->vector "")          ;=> #()
```
