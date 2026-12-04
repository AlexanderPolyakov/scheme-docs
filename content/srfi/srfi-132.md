---
title: SRFI 132: Sort Libraries
summary: Stable and unstable sorting, merging, sortedness tests, duplicate removal, median and selection for lists and vectors.
group: Data
order: 10
lib: (srfi 132)
spec: [SRFI 132](https://srfi.schemers.org/srfi-132/srfi-132.html)
imports: (srfi 132)
links: srfi-133
---

SRFI 132 sorts and merges lists and vectors, tests whether a sequence is sorted,
removes adjacent duplicates, and finds medians and order statistics. It is final
(2016) and replaces the withdrawn SRFI 32. R7RS-small has no sorting procedures.
Of the two test implementations, only chibi provides SRFI 132.

## Argument order

Every procedure takes the ordering (or equality) predicate **first** and the data
second, as R6RS `list-sort` does. SRFI 95 `sort` and `merge`, and the built-in
`sort` of Guile and many other implementations, take the sequence first, and it is
an error to pass the arguments in that order here.

```scheme
(list-sort < '(3 1 2))        ;=> (1 2 3)
(vector-sort < #(3 1 2))      ;=> #(1 2 3)
(list-sort '(3 1 2) <)        ;=> error
```

## Ordering predicates

*<* must be a strict ordering, which means it returns `#f` for equal elements. If
you pass `<=` in its place, the sort is no longer stable, and [[list-sorted?]] then
rejects sequences with equal neighbours. *=* is an equivalence predicate. Neither
predicate may mutate the sequence. To sort by a key, compare the keys inside the
predicate:

```scheme
(define (by-car< a b) (< (car a) (car b)))
(list-stable-sort by-car< '((2 . b) (1 . a) (2 . c) (1 . d)))
;=> ((1 . a) (1 . d) (2 . b) (2 . c))
```

## Stability and mutation

The `stable` procedures keep elements that compare equal in their original order,
while the others may reorder them. All merges are stable, and when elements are
equal the one from the first sequence comes first.

Procedures without `!` do not modify their arguments, but list results may share a
tail with an argument. `list-sort!` and the other list `!` procedures may reuse the
argument's pairs, so the original list must not be used afterwards and the caller
must use the returned list instead. Vector `!` procedures work in place and return
an unspecified value, except for [[vector-delete-neighbor-dups!]],
[[vector-select!]] and [[vector-find-median!]].

Every vector procedure accepts an optional *start* and *end* that select the
half-open range `[start, end)`. *start* defaults to 0 and *end* to the length of
the vector.

## Predicates

@proc list-sorted?
(list-sorted? < list) → boolean

Returns `#t` if *list* is in order under *<*.

The result is `#f` exactly when some adjacent pair `x y` has `(< y x)`, so equal
neighbours are allowed. The empty list and one-element lists are sorted.

```scheme
(list-sorted? < '(1 2 2 3))   ;=> #t
(list-sorted? < '(2 1))       ;=> #f
(list-sorted? > '(3 2 2 1))   ;=> #t
(list-sorted? < '())          ;=> #t
```

see: vector-sorted?

@proc vector-sorted?
(vector-sorted? < vector) → boolean
(vector-sorted? < vector start) → boolean
(vector-sorted? < vector start end) → boolean

Returns `#t` if the elements of *vector* between *start* and *end* are in order under *<*.

```scheme
(vector-sorted? < #(1 2 2 3))   ;=> #t
(vector-sorted? < #(3 1 2))     ;=> #f
(vector-sorted? < #())          ;=> #t
```

```scheme skip=chibi
(vector-sorted? < #(3 1 2 4) 1)    ;=> #t
(vector-sorted? < #(3 1 2 4) 0 2)  ;=> #f
```

> **Portability:** chibi's `vector-sorted?` does not accept *start* and *end*.
> To check a range, use `(vector-sorted? < (vector-copy v start end))`.

## Sorting

@proc list-sort
(list-sort < list) → list
(list-stable-sort < list) → list
alias: list-stable-sort

Returns a sorted list of the elements of *list*.

`list-stable-sort` keeps equal elements in their original order. *list* is not
modified, but the result may share a tail with it. Sorting takes O(n log n) time.
`list-stable-sort` corresponds to R6RS `list-sort`, which also takes the
predicate first, and to SRFI 95 `sort` on lists, which takes its arguments in
the other order.

```scheme
(list-sort < '(5 3 1 4 2))          ;=> (1 2 3 4 5)
(list-sort > '(5 3 1 4 2))          ;=> (5 4 3 2 1)
(list-sort string<? '("b" "c" "a")) ;=> ("a" "b" "c")
(list-sort < '())                   ;=> ()
```

```scheme
(define (abs< x y) (< (abs x) (abs y)))
(list-stable-sort abs< '(3 -1 -3 1 2))  ;=> (-1 1 2 3 -3)
```

see: list-sort!, vector-sort, list-merge

@proc list-sort!
(list-sort! < list) → list
(list-stable-sort! < list) → list
alias: list-stable-sort!

Returns a sorted list of the elements of *list*, possibly reusing its pairs.

`list-stable-sort!` is stable. The implementation may rearrange the pairs of *list*
but is not required to. The caller must use the returned list, because after the
call *list* may point into the middle of the result.

```scheme
(define xs (list 3 1 2))
(define ys (list-sort! < xs))
ys                                  ;=> (1 2 3)
(list-stable-sort! < (list 2 2 1))  ;=> (1 2 2)
```

@proc vector-sort
(vector-sort < vector) → vector
(vector-sort < vector start) → vector
(vector-sort < vector start end) → vector
(vector-stable-sort < vector) → vector
(vector-stable-sort < vector start) → vector
(vector-stable-sort < vector start end) → vector
alias: vector-stable-sort

Returns a newly allocated sorted vector of the elements of *vector* between *start* and *end*.

`vector-stable-sort` is stable. The result has length `end - start` rather than the
length of *vector*. *vector* is not modified, and sorting takes O(n log n) time.

```scheme
(vector-sort < #(5 3 1 4 2))        ;=> #(1 2 3 4 5)
(vector-sort < #(5 3 1 4 2) 1 4)    ;=> #(1 3 4)
(vector-sort < #(5 3 1 4 2) 2)      ;=> #(1 2 4)
(vector-sort < #())                 ;=> #()
(define (by-car< a b) (< (car a) (car b)))
(vector-stable-sort by-car< #((1 . a) (0 . b) (1 . c) (0 . d)))
;=> #((0 . b) (0 . d) (1 . a) (1 . c))
```

```scheme skip=chibi
(vector-sort string<? #("c" "a" "b"))  ;=> #("a" "b" "c")
(vector-sort (lambda (a b) (< a b)) #(2 1))  ;=> #(1 2)
```

> **Portability:** in chibi 0.12, `vector-sort` and `vector-stable-sort` return a
> vector of unspecified values when the range has two or three elements and the
> predicate is anything other than the built-in `<` or `>`. Longer ranges and
> [[vector-sort!]] are not affected, so `(let ((c (vector-copy v))) (vector-sort! < c) c)`
> works around the problem.

see: vector-sort!

@proc vector-sort!
(vector-sort! < vector) → unspecified
(vector-sort! < vector start) → unspecified
(vector-sort! < vector start end) → unspecified
(vector-stable-sort! < vector) → unspecified
(vector-stable-sort! < vector start) → unspecified
(vector-stable-sort! < vector start end) → unspecified
alias: vector-stable-sort!

Sorts in place the elements of *vector* between *start* and *end*.

`vector-stable-sort!` is stable. Elements outside the range are not touched. `vector-stable-sort!` may allocate
temporary storage proportional to the range.

```scheme
(define v (vector 5 3 1 4 2))
(vector-sort! < v 1 4)
v                                   ;=> #(5 1 3 4 2)
(vector-sort! < v)
v                                   ;=> #(1 2 3 4 5)
```

## Merging

@proc list-merge
(list-merge < list1 list2) → list

Returns a sorted list of the elements of the sorted lists *list1* and *list2*.

The merge is stable, so an element of *list1* precedes an equal element of *list2*.
The arguments are not modified, but the result may share a tail with either of
them. Merging takes O(n) time.

```scheme
(list-merge < '(1 3 5) '(2 4 6))    ;=> (1 2 3 4 5 6)
(list-merge < '() '(1 2))           ;=> (1 2)
(define (abs< x y) (< (abs x) (abs y)))
(list-merge abs< '(0 -2 4 8 -10) '(-1 3 -4 7))
;=> (0 -1 -2 3 4 -4 7 8 -10)
```

see: list-merge!, vector-merge

@proc list-merge!
(list-merge! < list1 list2) → list

Returns a sorted list of the elements of *list1* and *list2*, built by relinking their pairs.

Every pair in the result comes from an argument, so neither argument can be used
after the call. The merge is stable and runs iteratively in one linear pass, which
means it does not grow the stack on long lists.

```scheme
(list-merge! < (list 1 3 5) (list 2 4 6))  ;=> (1 2 3 4 5 6)
(list-merge! < (list 1 2) '())             ;=> (1 2)
```

@proc vector-merge
(vector-merge < vector1 vector2) → vector
(vector-merge < vector1 vector2 [start1 [end1 [start2 [end2]]]]) → vector

Returns a newly allocated sorted vector of the elements of the sorted ranges of *vector1* and *vector2*.

The result has length `(end1 - start1) + (end2 - start2)`. The merge is stable,
and the arguments are not modified.

```scheme
(vector-merge < #(1 3 5) #(2 4 6))          ;=> #(1 2 3 4 5 6)
(vector-merge < #(1 3 5) #(2 4 6) 1)        ;=> #(2 3 4 5 6)
(vector-merge < #(1 3 5) #(2 4 6) 0 2 1)    ;=> #(1 3 4 6)
(vector-merge < #(1 3 5) #(2 4 6) 0 3 1 2)  ;=> #(1 3 4 5)
(vector-merge < #() #())                    ;=> #()
```

@proc vector-merge!
(vector-merge! < to vector1 vector2) → unspecified
(vector-merge! < to vector1 vector2 [start [start1 [end1 [start2 [end2]]]]]) → unspecified

Merges the sorted ranges of *vector1* and *vector2* into *to*, beginning at index *start*.

This writes `(end1 - start1) + (end2 - start2)` elements. It is an error if *to* is
too short or if the destination range overlaps either source range. The merge is
stable.

```scheme
(define v (make-vector 7 'x))
(vector-merge! < v #(1 3 5) #(2 4 6) 1)
v                                           ;=> #(x 1 2 3 4 5 6)
```

```scheme
(define v (make-vector 5 'x))
(vector-merge! < v #(1 3 5) #(2 4 6) 0 1 3 0 2)
v                                           ;=> #(2 3 4 5 x)
```

## Deleting duplicate neighbours

These procedures remove runs of adjacent equal elements and keep the first element
of each run, in O(n) time. To remove all duplicates, sort the sequence first so
that equal elements are adjacent. *=* is called as `(= x y)`, where *x* precedes *y*.

@proc list-delete-neighbor-dups
(list-delete-neighbor-dups = list) → list

Returns *list* with every element that is equal to its predecessor removed.

*list* is not modified, but the result may share a tail with it. Only adjacent
duplicates are removed.

```scheme
(list-delete-neighbor-dups = '(1 1 2 7 7 7 0 -2 -2))  ;=> (1 2 7 0 -2)
(list-delete-neighbor-dups = '(1 2 1))                ;=> (1 2 1)
(list-delete-neighbor-dups = '())                     ;=> ()
(list-delete-neighbor-dups = (list-sort < '(3 1 3 2 1)))  ;=> (1 2 3)
```

*=* need not be an identity test. Each element is compared with the element that
precedes it in the input, so a run is kept together by any chain of equal neighbours:

```scheme
(define (same-tens? x y) (= (quotient x 10) (quotient y 10)))
(list-delete-neighbor-dups same-tens? '(11 15 23 21 31))  ;=> (11 23 31)
```

see: list-delete-neighbor-dups!, vector-delete-neighbor-dups

@proc list-delete-neighbor-dups!
(list-delete-neighbor-dups! = list) → list

Returns the same result as [[list-delete-neighbor-dups]], but builds it by relinking the pairs of *list*.

Every pair in the result comes from *list*, and the procedure runs iteratively in
one linear pass. The caller must use the returned list.

```scheme
(list-delete-neighbor-dups! = (list 1 1 2 7 7 7 0 -2 -2))  ;=> (1 2 7 0 -2)
(list-delete-neighbor-dups! = (list 'a))                   ;=> (a)
```

@proc vector-delete-neighbor-dups
(vector-delete-neighbor-dups = vector) → vector
(vector-delete-neighbor-dups = vector start) → vector
(vector-delete-neighbor-dups = vector start end) → vector

Returns a newly allocated vector of the elements of *vector* between *start* and *end*, with adjacent duplicates removed.

```scheme
(vector-delete-neighbor-dups = #(1 1 2 7 7 7 0 -2 -2))      ;=> #(1 2 7 0 -2)
(vector-delete-neighbor-dups = #(1 1 2 7 7 7 0 -2 -2) 3 7)  ;=> #(7 0)
(vector-delete-neighbor-dups = #())                         ;=> #()
```

@proc vector-delete-neighbor-dups!
(vector-delete-neighbor-dups! = vector) → k
(vector-delete-neighbor-dups! = vector start) → k
(vector-delete-neighbor-dups! = vector start end) → k

Packs the deduplicated elements of the range into `[start, newend)` and returns *newend*.

Elements outside `[start, newend)` are not altered, so the stale tail of the range
keeps its old contents.

```scheme
(define v (vector 0 0 0 1 1 2 2 3 3 4 4 5 5 6 6))
(vector-delete-neighbor-dups! = v 3)          ;=> 9
(vector-copy v 0 9)                           ;=> #(0 0 0 1 2 3 4 5 6)
```

```scheme
(define v (vector 'a 'a 'b 'b 'c))
(define end (vector-delete-neighbor-dups! eq? v))
(vector-copy v 0 end)                         ;=> #(a b c)
```

## Median and selection

@proc vector-find-median
(vector-find-median < vector knil) → obj
(vector-find-median < vector knil mean) → obj

Returns the median of the elements of *vector* under *<*, or *knil* if *vector* is empty.

For an odd number of elements the result is the middle element in sorted order. For
an even number it is `(mean a b)`, where *a* and *b* are the two middle elements in
the order they appear in *vector*. *mean* defaults to
`(lambda (a b) (/ (+ a b) 2))`, which gives an exact rational for exact input.
*vector* is not modified. This procedure takes no *start* or *end* arguments, and
it runs in O(n) time.

```scheme
(vector-find-median < #(5 3 1 4 2) 'none)       ;=> 3
(vector-find-median < #(5 3 1 4) 'none)         ;=> 7/2
(vector-find-median < #(1.0 2) 'none)           ;=> 1.5
(vector-find-median < #() 'none)                ;=> none
(vector-find-median string<? #("b" "d" "a" "c") #f (lambda (a b) a))  ;=> "b"
```

see: vector-find-median!, vector-select!

@proc vector-find-median!
(vector-find-median! < vector knil) → obj
(vector-find-median! < vector knil mean) → obj

Returns the median as [[vector-find-median]] does, and sorts *vector* in place as a side effect.

This takes O(n log n) time, and after the call *vector* is sorted under *<*.

```scheme
(define v (vector 5 3 1 4))
(vector-find-median! < v 'none)                 ;=> 7/2
v                                               ;=> #(1 3 4 5)
```

@proc vector-select!
(vector-select! < vector k) → obj
(vector-select! < vector k start) → obj
(vector-select! < vector k start end) → obj

Returns the element of rank *k* (0-based, smallest first) among the elements of *vector* between *start* and *end*.

*k* counts from *start*, so it is an error unless `0 <= k < end - start`. Elements
in the range may be reordered, but those outside it are not touched. The range is
not sorted, and the expected running time is O(n).

```scheme
(vector-select! < (vector 5 3 1 4 2) 0)         ;=> 1
(vector-select! < (vector 5 3 1 4 2) 4)         ;=> 5
(vector-select! > (vector 5 3 1 4 2) 1)         ;=> 4
(vector-select! < (vector 50 5 3 1 4 2 0) 1 1 6) ;=> 2
```

@proc vector-separate!
(vector-separate! < vector k) → unspecified
(vector-separate! < vector k start) → unspecified
(vector-separate! < vector k start end) → unspecified

Moves the *k* smallest elements of the range into its first *k* positions and the rest after them.

Within each part the order is unspecified. Elements outside `[start, end)` are not
touched. The procedure runs in O(n) time, so it is useful for top-*k* queries that
do not need a full sort.

```scheme
(define v (vector 9 5 3 1 4 2 0))
(vector-separate! < v 2 1 6)
(list-sort < (vector->list v 1 3))              ;=> (1 2)
(list-sort < (vector->list v 3 6))              ;=> (3 4 5)
(list (vector-ref v 0) (vector-ref v 6))        ;=> (9 0)
```
