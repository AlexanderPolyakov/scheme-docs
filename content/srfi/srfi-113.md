---
title: "SRFI 113: Sets and Bags"
summary: Hash-based sets and bags (multisets) of arbitrary objects, parameterized by a comparator.
group: Data
order: 14
lib: (srfi 113)
spec: [SRFI 113](https://srfi.schemers.org/srfi-113/srfi-113.html)
imports: (srfi 113), (srfi 128), (srfi 132)
links: srfi-128
---

A *set* is an unordered collection in which no two elements are equal. A *bag*
(multiset) is the same, except that an element can occur more than once. Sets
and bags are disjoint types, distinct from each other and from every other Scheme
type. They have no literal syntax and no `write` representation.

Every set and bag carries a [[srfi-128:]] comparator, which is given when it is
created. The comparator's equality predicate decides which elements are the same,
and the implementation indexes elements by its hash function (or its ordering).
The default comparator compares numbers with `=`, so `1` and `1.0` count as the
same element.

```scheme
(define cmp (make-default-comparator))
(define s (set cmp 3 1 2 1))
(set-size s)                          ;=> 3
(set-contains? s 1.0)                 ;=> #t
(list-sort < (set->list s))           ;=> (1 2 3)
```

The iteration order is unspecified, so `set->list`, `set-fold`, `set-for-each`
and `set-find` may visit elements in any order. The examples on this page sort
their results with [[srfi-132:list-sort]] so that the output is deterministic.

The following rules apply to every procedure in the library.

- It is an error to combine sets or bags whose comparators are not `eq?`.
- It is an error to add an element that fails the comparator's type test, to
  mutate an object while it is in a set or bag, or to add or remove elements
  while iterating.
- Procedures without `!` are functional. They return a newly allocated set or
  bag and do not modify their arguments.
- Procedures ending in `!` are *linear update*, which means they are allowed, but
  not required, to destroy and reuse their first set or bag argument. Callers
  must use the return value and must not use the argument afterwards.

Each set procedure has a bag counterpart with `bag` in place of `set`, and the
entries below document both. For bags, adjoining an element that is already present
adds another occurrence.

[[srfi-1:]] provides `lset-` operations on plain lists, which take O(n) time per
lookup. Character sets have their own library, [[srfi-14:]].

SRFI 113 was finalized in 2014. Chibi provides it and Guile does not. The
specification refers to SRFI 114 comparators, but implementations, including
chibi, use SRFI 128 comparators instead.

## Constructors

@proc set
(set comparator element ...) → set
(bag comparator element ...) → bag
alias: bag

Returns a newly allocated set or bag that uses *comparator* and contains the *element* arguments.

In a set, duplicate elements are kept only once, and it is unspecified which of
several equal elements is kept. In a bag, each argument adds an occurrence.

```scheme
(define cmp (make-default-comparator))
(list-sort < (set->list (set cmp 3 1 2 1)))   ;=> (1 2 3)
(set-size (set cmp))                          ;=> 0
(bag-size (bag cmp 1 1 2))                    ;=> 3
(bag-element-count (bag cmp 1 1 2) 1)         ;=> 2
```

see: list->set, set-unfold

@proc set-unfold
(set-unfold comparator stop? mapper successor seed) → set
(bag-unfold comparator stop? mapper successor seed) → bag
alias: bag-unfold

Returns a newly allocated set or bag of `(mapper s)` for successive states *s*, stopping when `(stop? s)` is true.

The first state is *seed*, and each following state is `(successor s)`.

```scheme
(define cmp (make-default-comparator))
(define (squares-to n)
  (set-unfold cmp (lambda (i) (> i n)) (lambda (i) (* i i)) (lambda (i) (+ i 1)) 0))
(list-sort < (set->list (squares-to 4)))     ;=> (0 1 4 9 16)
(set-size (set-unfold cmp (lambda (i) (> i 4)) (lambda (i) (quotient i 2)) (lambda (i) (+ i 1)) 0))
                                             ;=> 3
```

```scheme skip=chibi
(define cmp (make-default-comparator))
(define halves
  (bag-unfold cmp (lambda (i) (> i 4)) (lambda (i) (quotient i 2)) (lambda (i) (+ i 1)) 0))
(bag-element-count halves 1)                 ;=> 2
(bag-size halves)                            ;=> 5
```

> **Portability:** chibi's `bag-unfold` stores each distinct value once, so
> `halves` above has size 3.

## Predicates

@proc set?
(set? obj) → boolean
(bag? obj) → boolean
alias: bag?

Returns `#t` if *obj* is a set (`set?`) or a bag (`bag?`).

A set is not a bag, and a list is neither.

```scheme
(define cmp (make-default-comparator))
(set? (set cmp))       ;=> #t
(set? (bag cmp))       ;=> #f
(bag? (bag cmp))       ;=> #t
(set? '(1 2))          ;=> #f
```

@proc set-contains?
(set-contains? set element) → boolean
(bag-contains? bag element) → boolean
alias: bag-contains?

Returns `#t` if *element* is a member of *set* or *bag*, compared with its comparator.

```scheme
(define cmp (make-default-comparator))
(set-contains? (set cmp 1 2) 2)          ;=> #t
(set-contains? (set cmp 1 2) 2.0)        ;=> #t   ; default comparator uses =
(set-contains? (set cmp 1 2) 3)          ;=> #f
(bag-contains? (bag cmp 'a 'a) 'a)       ;=> #t
```

@proc set-empty?
(set-empty? set) → boolean
(bag-empty? bag) → boolean
alias: bag-empty?

Returns `#t` if *set* or *bag* has no elements.

```scheme
(define cmp (make-default-comparator))
(set-empty? (set cmp))                   ;=> #t
(set-empty? (set cmp 1))                 ;=> #f
(bag-empty? (bag-delete (bag cmp 1) 1))  ;=> #t
```

@proc set-disjoint?
(set-disjoint? set1 set2) → boolean
(bag-disjoint? bag1 bag2) → boolean
alias: bag-disjoint?

Returns `#t` if the two sets or bags have no element in common.

```scheme
(define cmp (make-default-comparator))
(set-disjoint? (set cmp 1 2) (set cmp 3))     ;=> #t
(set-disjoint? (set cmp 1 2) (set cmp 2 3))   ;=> #f
(set-disjoint? (set cmp) (set cmp))           ;=> #t
```

## Accessors

@proc set-member
(set-member set element default) → obj
(bag-member bag element default) → obj
alias: bag-member

Returns the element stored in *set* or *bag* that is equal to *element*, or *default* if there is none.

The stored element can differ from *element* under `eqv?` while being equal
under the comparator, so this procedure is the way to retrieve the stored copy.

```scheme
(define cmp (make-default-comparator))
(set-member (set cmp 1 2) 2 'none)                       ;=> 2
(set-member (set cmp 1 2) 5 'none)                       ;=> none
(set-member (set cmp 1.0) 1 #f)                          ;=> 1.0
(set-member (set string-ci-comparator "Foo") "FOO" #f)   ;=> "Foo"
```

```scheme skip=chibi
(bag-member (bag string-ci-comparator "Foo") "FOO" #f)   ;=> "Foo"
```

> **Portability:** chibi's `bag-member` returns *element* itself rather than
> the stored element.

@proc set-element-comparator
(set-element-comparator set) → comparator
(bag-element-comparator bag) → comparator
alias: bag-element-comparator

Returns the comparator used by *set* or *bag*.

You can use it to create a compatible set, which matters because operations that
combine sets require their comparators to be the same object.

```scheme
(define cmp (make-default-comparator))
(eq? cmp (set-element-comparator (set cmp 1)))   ;=> #t
(eq? cmp (bag-element-comparator (bag cmp)))     ;=> #t
```

## Updating

@proc set-adjoin
(set-adjoin set element ...) → set
(set-adjoin! set element ...) → set
(bag-adjoin bag element ...) → bag
(bag-adjoin! bag element ...) → bag
alias: set-adjoin!, bag-adjoin, bag-adjoin!

Returns *set* with each *element* added, or *bag* with one more occurrence of each.

An element that is already in a set is not replaced, but [[set-replace]] can do
that. `set-adjoin` leaves *set* unchanged, while the `!` forms may reuse it.

```scheme
(define cmp (make-default-comparator))
(define s (set cmp 1 2))
(list-sort < (set->list (set-adjoin s 2 3)))   ;=> (1 2 3)
(list-sort < (set->list s))                    ;=> (1 2)
(bag-element-count (bag-adjoin (bag cmp 1) 1 2) 1)   ;=> 2
(list-sort < (set->list (set-adjoin! (set cmp 1) 5)))   ;=> (1 5)
```

```scheme skip=chibi
(define cmp (make-default-comparator))
(set-member (set-adjoin (set cmp 1) 1.0) 1 #f)   ;=> 1
```

> **Portability:** chibi's `set-adjoin` replaces an equal stored element, so the
> last example returns `1.0` there.

@proc set-replace
(set-replace set element) → set
(set-replace! set element) → set
(bag-replace bag element) → bag
(bag-replace! bag element) → bag
alias: set-replace!, bag-replace, bag-replace!

Returns *set* or *bag* with the stored element equal to *element* replaced by *element*.

If no stored element is equal to *element*, the result has the same elements as
the argument, and *element* is not added.

```scheme
(define ci string-ci-comparator)
(set->list (set-replace (set ci "foo") "FOO"))    ;=> ("FOO")
(set->list (set-replace (set ci "foo") "bar"))    ;=> ("foo")
(set->list (set-replace! (set ci "foo") "Foo"))   ;=> ("Foo")
```

@proc set-delete
(set-delete set element ...) → set
(set-delete! set element ...) → set
(bag-delete bag element ...) → bag
(bag-delete! bag element ...) → bag
alias: set-delete!, bag-delete, bag-delete!

Returns *set* or *bag* without the elements equal to the *element* arguments.

Arguments that are not members are ignored. In chibi and the sample
implementation, `bag-delete` removes one occurrence per argument.

```scheme
(define cmp (make-default-comparator))
(list-sort < (set->list (set-delete (set cmp 1 2 3) 2 9)))   ;=> (1 3)
(list-sort < (set->list (set-delete! (set cmp 1 2 3) 1)))    ;=> (2 3)
(set-empty? (set-delete (set cmp 1) 1.0))                    ;=> #t
```

see: set-delete-all, set-remove

@proc set-delete-all
(set-delete-all set list) → set
(set-delete-all! set list) → set
(bag-delete-all bag list) → bag
(bag-delete-all! bag list) → bag
alias: set-delete-all!, bag-delete-all, bag-delete-all!

Returns *set* or *bag* without the elements equal to those in *list*.

This is the same as [[set-delete]], except that the elements are passed as one
list.

```scheme
(define cmp (make-default-comparator))
(list-sort < (set->list (set-delete-all (set cmp 1 2 3) '(1 3))))   ;=> (2)
(list-sort < (set->list (set-delete-all! (set cmp 1 2 3) '())))     ;=> (1 2 3)
```

@proc set-search!
(set-search! set element failure success) → (values set obj)
(bag-search! bag element failure success) → (values bag obj)
alias: bag-search!

Looks up *element* once and lets a callback insert, update, remove or ignore it, returning the updated set and a value.

If *element* is absent, `(failure insert ignore)` is tail-called. If it is
present, `(success found update remove)` is tail-called with the stored element.
The callback must tail-call one of the procedures it receives.

- `(insert obj)` adds *element*.
- `(ignore obj)` leaves the set unchanged.
- `(update new obj)` replaces the stored element with *new*.
- `(remove obj)` removes the stored element.

In every case `set-search!` returns two values, the possibly updated set and
*obj*. The call is linear update on *set*.

```scheme
(define cmp (make-default-comparator))
(define (toggle s x)
  (set-search! s x
               (lambda (insert ignore) (insert 'added))
               (lambda (found update remove) (remove 'removed))))
(call-with-values (lambda () (toggle (set cmp 1 2) 3))
  (lambda (s obj) (list (list-sort < (set->list s)) obj)))   ;=> ((1 2 3) added)
(call-with-values (lambda () (toggle (set cmp 1 2) 2))
  (lambda (s obj) (list (list-sort < (set->list s)) obj)))   ;=> ((1) removed)
(call-with-values
  (lambda ()
    (set-search! (set cmp 1 2) 2
                 (lambda (insert ignore) (ignore #f))
                 (lambda (found update remove) (update 20 found))))
  (lambda (s obj) (list (list-sort < (set->list s)) obj)))   ;=> ((1 20) 2)
```

## The whole set

@proc set-size
(set-size set) → k
(bag-size bag) → k
alias: bag-size

Returns the number of elements in *set*, or of occurrences in *bag*.

```scheme
(define cmp (make-default-comparator))
(set-size (set cmp 1 2 2 3))     ;=> 3
(bag-size (bag cmp 1 2 2 3))     ;=> 4
(set-size (set cmp))             ;=> 0
```

see: bag-unique-size

@proc set-find
(set-find pred set failure) → obj
(bag-find pred bag failure) → obj
alias: bag-find

Returns an element of *set* or *bag* that satisfies *pred*, or the result of calling the thunk *failure* if none does.

If several elements match, it is unspecified which of them is returned.

```scheme
(define cmp (make-default-comparator))
(set-find even? (set cmp 1 3 4) (lambda () 'none))   ;=> 4
(set-find even? (set cmp 1 3) (lambda () 'none))     ;=> none
(bag-find odd? (bag cmp 2) (lambda () #f))           ;=> #f
```

@proc set-count
(set-count pred set) → k
(bag-count pred bag) → k
alias: bag-count

Returns the number of elements of *set*, or occurrences in *bag*, that satisfy *pred*.

```scheme
(define cmp (make-default-comparator))
(set-count odd? (set cmp 1 2 3))     ;=> 2
(bag-count odd? (bag cmp 1 1 2))     ;=> 2
```

@proc set-any?
(set-any? pred set) → boolean
(bag-any? pred bag) → boolean
alias: bag-any?

Returns `#t` if some element of *set* or *bag* satisfies *pred*.

Unlike SRFI 1 `any`, this procedure always returns a boolean rather than the
value returned by *pred*.

```scheme
(define cmp (make-default-comparator))
(set-any? even? (set cmp 1 2 3))                        ;=> #t
(set-any? (lambda (x) (and (even? x) x)) (set cmp 2))   ;=> #t
(set-any? even? (set cmp))                              ;=> #f
```

@proc set-every?
(set-every? pred set) → boolean
(bag-every? pred bag) → boolean
alias: bag-every?

Returns `#t` if every element of *set* or *bag* satisfies *pred*.

It returns `#t` for an empty set, and the result is always a boolean.

```scheme
(define cmp (make-default-comparator))
(set-every? odd? (set cmp 1 3))       ;=> #t
(bag-every? odd? (bag cmp 1 1 2))     ;=> #f
(set-every? odd? (set cmp))           ;=> #t
```

## Mapping and folding

@proc set-map
(set-map comparator proc set) → set
(bag-map comparator proc bag) → bag
alias: bag-map

Returns a newly allocated set or bag, using *comparator*, of the results of applying *proc* to each element.

The comparator comes first and may differ from that of the argument. If *proc*
maps several elements to equal results, a set keeps one of them and a bag keeps
them all. The order in which *proc* is applied is unspecified.

```scheme
(define cmp (make-default-comparator))
(list-sort < (set->list (set-map cmp (lambda (x) (quotient x 2)) (set cmp 1 2 3 4 5))))
                                                     ;=> (0 1 2)
(bag-element-count (bag-map cmp (lambda (x) (quotient x 2)) (bag cmp 1 2 3 4 5)) 1)
                                                     ;=> 2
(list-sort string<? (set->list (set-map string-ci-comparator symbol->string (set cmp 'b 'a))))
                                                     ;=> ("a" "b")
```

@proc set-for-each
(set-for-each proc set) → unspecified
(bag-for-each proc bag) → unspecified
alias: bag-for-each

Calls *proc* on each element of *set*, or on each occurrence in *bag*, in unspecified order.

```scheme
(define cmp (make-default-comparator))
(let ((n 0))
  (set-for-each (lambda (x) (set! n (+ n x))) (set cmp 1 2 3))
  n)                                                 ;=> 6
(let ((n 0))
  (bag-for-each (lambda (x) (set! n (+ n x))) (bag cmp 1 1 2))
  n)                                                 ;=> 4
```

see: bag-for-each-unique

@proc set-fold
(set-fold proc nil set) → obj
(bag-fold proc nil bag) → obj
alias: bag-fold

Folds *proc* over the elements of *set*, or each occurrence in *bag*, calling `(proc elem acc)` with *acc* starting at *nil*.

The order is unspecified, so *proc* should not depend on it. For an empty set the
result is *nil*.

```scheme
(define cmp (make-default-comparator))
(set-fold + 0 (set cmp 1 2 3))                     ;=> 6
(bag-fold + 0 (bag cmp 1 1 2))                     ;=> 4
(set-fold cons '() (set cmp))                      ;=> ()
(list-sort < (bag-fold cons '() (bag cmp 2 1 2)))  ;=> (1 2 2)
```

see: bag-fold-unique

@proc set-filter
(set-filter pred set) → set
(set-filter! pred set) → set
(bag-filter pred bag) → bag
(bag-filter! pred bag) → bag
alias: set-filter!, bag-filter, bag-filter!

Returns a set or bag, with the same comparator, of the elements that satisfy *pred*.

*pred* is the first argument here, whereas [[set-map]] takes a comparator first.

```scheme
(define cmp (make-default-comparator))
(list-sort < (set->list (set-filter odd? (set cmp 1 2 3 4))))    ;=> (1 3)
(list-sort < (set->list (set-filter! odd? (set cmp 1 2 3 4))))   ;=> (1 3)
(bag-size (bag-filter odd? (bag cmp 1 1 2)))                     ;=> 2
```

@proc set-remove
(set-remove pred set) → set
(set-remove! pred set) → set
(bag-remove pred bag) → bag
(bag-remove! pred bag) → bag
alias: set-remove!, bag-remove, bag-remove!

Returns a set or bag, with the same comparator, of the elements that do not satisfy *pred*.

[[set-delete]] removes specific elements instead of elements that match a predicate.

```scheme
(define cmp (make-default-comparator))
(list-sort < (set->list (set-remove odd? (set cmp 1 2 3 4))))    ;=> (2 4)
(list-sort < (set->list (set-remove! odd? (set cmp 1 2 3 4))))   ;=> (2 4)
```

@proc set-partition
(set-partition pred set) → (values set set)
(set-partition! pred set) → (values set set)
(bag-partition pred bag) → (values bag bag)
(bag-partition! pred bag) → (values bag bag)
alias: set-partition!, bag-partition, bag-partition!

Returns two values, a set or bag of the elements that satisfy *pred* and one of those that do not.

Both results use the argument's comparator.

```scheme
(define cmp (make-default-comparator))
(call-with-values
  (lambda () (set-partition odd? (set cmp 1 2 3 4)))
  (lambda (in out)
    (list (list-sort < (set->list in))
          (list-sort < (set->list out)))))          ;=> ((1 3) (2 4))
```

## Copying and conversion

@proc set-copy
(set-copy set) → set
(bag-copy bag) → bag
alias: bag-copy

Returns a newly allocated set or bag with the same elements and comparator.

```scheme
(define cmp (make-default-comparator))
(define s (set cmp 1 2))
(define c (set-copy s))
(eq? s c)                                 ;=> #f
(set=? s c)                               ;=> #t
(bag-element-count (bag-copy (bag cmp 1 1)) 1)   ;=> 2
```

@proc set->list
(set->list set) → list
(bag->list bag) → list
alias: bag->list

Returns a newly allocated list of the elements of *set*, or of every occurrence in *bag*, in unspecified order.

```scheme
(define cmp (make-default-comparator))
(list-sort < (set->list (set cmp 3 1 2)))   ;=> (1 2 3)
(set->list (set cmp))                       ;=> ()
```

```scheme skip=chibi
(define cmp (make-default-comparator))
(list-sort < (bag->list (bag cmp 2 1 2)))   ;=> (1 2 2)
```

> **Portability:** chibi's `bag->list` returns each element once and ignores
> multiplicity. `(bag-fold cons '() bag)` is a portable way to list every
> occurrence.

see: bag->alist

@proc list->set
(list->set comparator list) → set
(list->set! set list) → set
(list->bag comparator list) → bag
(list->bag! bag list) → bag
alias: list->set!, list->bag, list->bag!

Returns a set or bag of the elements of *list*, or with the `!` forms, adds them to an existing one.

`list->set` and `list->bag` create a new collection with *comparator*. The `!`
forms take a set or bag instead of a comparator and are linear update on it.

```scheme
(define cmp (make-default-comparator))
(list-sort < (set->list (list->set cmp '(3 1 3 2))))         ;=> (1 2 3)
(list-sort < (set->list (list->set! (set cmp 1) '(2 1))))    ;=> (1 2)
(bag-element-count (list->bag cmp '(2 1 2)) 2)               ;=> 2
(bag-element-count (list->bag! (bag cmp 1) '(1 2)) 1)        ;=> 2
```

## Subsets

These predicates define a partial order. If two sets are neither equal nor
nested, `set<?`, `set=?` and `set>?` all return false for them. For bags,
"subbag" means every element occurs at most as many times as in the other bag.

@proc set=?
(set=? set1 set2 ...) → boolean
(bag=? bag1 bag2 ...) → boolean
alias: bag=?

Returns `#t` if all arguments contain the same elements (for bags, with the same counts).

With one argument it returns `#t`.

```scheme
(define cmp (make-default-comparator))
(set=? (set cmp 1 2) (set cmp 2 1) (set cmp 1 2))   ;=> #t
(set=? (set cmp 1) (set cmp 1 2))                   ;=> #f
(set=? (set cmp))                                   ;=> #t
(bag=? (bag cmp 1 1) (bag cmp 1))                   ;=> #f
```

```scheme skip=chibi
(define cmp (make-default-comparator))
(bag=? (bag cmp 1 1 2) (bag cmp 1 2 2))             ;=> #f
```

> **Portability:** chibi's bag comparisons check only the total size and the
> set of distinct elements, not per-element counts, so it returns `#t` for
> `(bag=? (bag cmp 1 1 2) (bag cmp 1 2 2))`. The same applies to `bag<?`,
> `bag<=?`, `bag>?` and `bag>=?`.

@proc set<?
(set<? set1 set2 ...) → boolean
(set>? set1 set2 ...) → boolean
(set<=? set1 set2 ...) → boolean
(set>=? set1 set2 ...) → boolean
(bag<? bag1 bag2 ...) → boolean
(bag>? bag1 bag2 ...) → boolean
(bag<=? bag1 bag2 ...) → boolean
(bag>=? bag1 bag2 ...) → boolean
alias: set>?, set<=?, set>=?, bag<?, bag>?, bag<=?, bag>=?

Returns `#t` if each argument is a proper subset (`<?`), proper superset (`>?`), subset (`<=?`) or superset (`>=?`) of the next.

```scheme
(define cmp (make-default-comparator))
(set<? (set cmp 1) (set cmp 1 2))                   ;=> #t
(set<? (set cmp 1 2) (set cmp 1 2))                 ;=> #f
(set<=? (set cmp 1 2) (set cmp 1 2))                ;=> #t
(set<? (set cmp 1) (set cmp 1 2) (set cmp 1 2 3))   ;=> #t
(set>? (set cmp 1 2) (set cmp 1))                   ;=> #t
(set<? (set cmp 1) (set cmp 2))                     ;=> #f
(set>? (set cmp 1) (set cmp 2))                     ;=> #f
(bag<? (bag cmp 1) (bag cmp 1 1))                   ;=> #t
```

```scheme skip=chibi
(define cmp (make-default-comparator))
(bag<=? (bag cmp 1 1) (bag cmp 1 2))                ;=> #f
```

## Set theory operations

All four operations take sets (or bags) that have the same comparator. When equal
elements appear in more than one argument, the result keeps the element from the
first argument that contains it.

@proc set-union
(set-union set1 set2 ...) → set
(set-union! set1 set2 ...) → set
(bag-union bag1 bag2 ...) → bag
(bag-union! bag1 bag2 ...) → bag
alias: set-union!, bag-union, bag-union!

Returns the union of the arguments.

For bags, each element occurs as many times as its largest count in any
argument, and [[bag-sum]] adds the counts instead. The `!` forms may reuse
*set1*.

```scheme
(define cmp (make-default-comparator))
(list-sort < (set->list (set-union (set cmp 1 2) (set cmp 2 3) (set cmp 9))))
                                                         ;=> (1 2 3 9)
(set->list (set-union (set string-ci-comparator "a")
                      (set string-ci-comparator "A")))   ;=> ("a")
(bag-element-count (bag-union (bag cmp 1 1 2) (bag cmp 1 3)) 1)   ;=> 2
```

@proc set-intersection
(set-intersection set1 set2 ...) → set
(set-intersection! set1 set2 ...) → set
(bag-intersection bag1 bag2 ...) → bag
(bag-intersection! bag1 bag2 ...) → bag
alias: set-intersection!, bag-intersection, bag-intersection!

Returns the intersection of the arguments.

For bags, each element occurs as many times as its smallest count in any
argument.

```scheme
(define cmp (make-default-comparator))
(list-sort < (set->list (set-intersection (set cmp 1 2 3) (set cmp 2 3 4) (set cmp 3 2))))
                                                         ;=> (2 3)
(set-empty? (set-intersection (set cmp 1) (set cmp 2)))  ;=> #t
(bag-element-count (bag-intersection (bag cmp 1 1 2) (bag cmp 1 1 1 3)) 1)   ;=> 2
```

@proc set-difference
(set-difference set1 set2 ...) → set
(set-difference! set1 set2 ...) → set
(bag-difference bag1 bag2 ...) → bag
(bag-difference! bag1 bag2 ...) → bag
alias: set-difference!, bag-difference, bag-difference!

Returns the elements of the first argument that are in none of the others.

For bags, each element's count is its count in *bag1* minus its counts in the
others, but not less than zero.

```scheme
(define cmp (make-default-comparator))
(list-sort < (set->list (set-difference (set cmp 1 2 3 4) (set cmp 1) (set cmp 4))))
                                                         ;=> (2 3)
(define d (bag-difference (bag cmp 1 1 1 2) (bag cmp 1 2 2)))
(bag-element-count d 1)                                  ;=> 2
(bag-element-count d 2)                                  ;=> 0
```

@proc set-xor
(set-xor set1 set2) → set
(set-xor! set1 set2) → set
(bag-xor bag1 bag2) → bag
(bag-xor! bag1 bag2) → bag
alias: set-xor!, bag-xor, bag-xor!

Returns the symmetric difference, which consists of the elements in exactly one of the two arguments.

This procedure takes exactly two arguments. For bags, each element's count is the
absolute difference of its two counts.

```scheme
(define cmp (make-default-comparator))
(list-sort < (set->list (set-xor (set cmp 1 2 3) (set cmp 3 4))))   ;=> (1 2 4)
(define x (bag-xor (bag cmp 1 1 1 2) (bag cmp 1 2 2 3)))
(bag-element-count x 1)                                  ;=> 2
(bag-element-count x 2)                                  ;=> 1
(bag-element-count x 3)                                  ;=> 1
```

## Bag procedures

@proc bag-sum
(bag-sum bag1 bag2 ...) → bag
(bag-sum! bag1 bag2 ...) → bag
alias: bag-sum!

Returns a bag in which each element's count is the sum of its counts in the arguments.

[[bag-union]] differs because it takes the largest count.

```scheme
(define cmp (make-default-comparator))
(define b (bag-sum (bag cmp 1 1 2) (bag cmp 1 3)))
(bag-element-count b 1)       ;=> 3
(bag-element-count b 2)       ;=> 1
```

```scheme skip=chibi
(define cmp (make-default-comparator))
(define b (bag-sum (bag cmp 1 1 2) (bag cmp 1 3)))
(bag-element-count b 3)       ;=> 1
(bag-size b)                  ;=> 5
```

> **Portability:** chibi's `bag-sum` doubles the count of an element that first
> appears in a later argument, so in the example above `3` occurs twice and the
> size is 6.

@proc bag-product
(bag-product n bag) → bag
(bag-product! n bag) → bag
alias: bag-product!

Returns *bag* with every element's count multiplied by the exact integer *n*.

The count *n* is the first argument.

```scheme
(define cmp (make-default-comparator))
(define b (bag-product 3 (bag cmp 1 2 2)))
(bag-element-count b 2)                         ;=> 6
(bag-size b)                                    ;=> 9
(bag-empty? (bag-product 0 (bag cmp 1 2)))      ;=> #t
```

@proc bag-unique-size
(bag-unique-size bag) → k

Returns the number of distinct elements in *bag*.

```scheme
(define cmp (make-default-comparator))
(bag-unique-size (bag cmp 1 1 2))    ;=> 2
(bag-size (bag cmp 1 1 2))           ;=> 3
```

@proc bag-element-count
(bag-element-count bag element) → k

Returns the number of times *element* occurs in *bag*.

If *element* does not occur, the result is `0`.

```scheme
(define cmp (make-default-comparator))
(bag-element-count (bag cmp 1 1 2) 1)      ;=> 2
(bag-element-count (bag cmp 1 1 2) 1.0)    ;=> 2
(bag-element-count (bag cmp 1 1 2) 7)      ;=> 0
```

@proc bag-for-each-unique
(bag-for-each-unique proc bag) → unspecified

Calls `(proc element count)` once for each distinct element of *bag*, in unspecified order.

```scheme
(define cmp (make-default-comparator))
(let ((acc '()))
  (bag-for-each-unique (lambda (e n) (set! acc (cons (list e n) acc)))
                       (bag cmp 1 1 2))
  (list-sort (lambda (a b) (< (car a) (car b))) acc))   ;=> ((1 2) (2 1))
```

@proc bag-fold-unique
(bag-fold-unique proc nil bag) → obj

Folds over the distinct elements of *bag*, calling `(proc element count acc)` with *acc* starting at *nil*.

The order is unspecified. For an empty bag the result is *nil*.

```scheme
(define cmp (make-default-comparator))
(bag-fold-unique (lambda (e n acc) (+ acc (* e n))) 0 (bag cmp 1 1 2))   ;=> 4
(bag-fold-unique (lambda (e n acc) (+ acc 1)) 0 (bag cmp 5 5 5))         ;=> 1
(bag-fold-unique (lambda (e n acc) (+ acc n)) 0 (bag cmp))               ;=> 0
```

@proc bag-increment!
(bag-increment! bag element count) → bag
(bag-decrement! bag element count) → bag
alias: bag-decrement!

Returns *bag* with the count of *element* increased or decreased by the exact integer *count*.

Both procedures are linear update. A decrement never takes the count below zero.

```scheme skip=chibi
(define cmp (make-default-comparator))
(bag-element-count (bag-increment! (bag cmp 1) 1 3) 1)       ;=> 4
(bag-element-count (bag-decrement! (bag cmp 1 1 2) 1 5) 1)   ;=> 0
(bag-element-count (bag-decrement! (bag cmp 1 1 2) 1 1) 1)   ;=> 1
```

> **Portability:** chibi mutates *bag* but returns an unspecified value instead of
> the bag. Code that uses the return value fails on chibi, and code that relies on
> the mutation is not portable.

@proc bag->set
(bag->set bag) → set

Returns a newly allocated set of the distinct elements of *bag*, with the same comparator.

```scheme
(define cmp (make-default-comparator))
(list-sort < (set->list (bag->set (bag cmp 2 1 2))))   ;=> (1 2)
(set-size (bag->set (bag cmp)))                        ;=> 0
```

@proc set->bag
(set->bag set) → bag
(set->bag! bag set) → bag
alias: set->bag!

Returns a bag of the elements of *set*, or with `set->bag!`, adds them to *bag*.

The result uses the argument's comparator. `set->bag!` is linear update on *bag*.

```scheme
(define cmp (make-default-comparator))
(bag-size (set->bag (set cmp 1 2)))                            ;=> 2
(bag-element-count (set->bag! (bag cmp 1) (set cmp 1 2)) 1)    ;=> 2
```

@proc bag->alist
(bag->alist bag) → alist
(alist->bag comparator alist) → bag
alias: alist->bag

Converts between a bag and an association list of `(element . count)` pairs.

`bag->alist` returns a newly allocated alist with one pair per distinct element,
in unspecified order. `alist->bag` creates a bag with *comparator* in which each
key occurs as many times as its value.

```scheme
(define cmp (make-default-comparator))
(list-sort (lambda (a b) (< (car a) (car b)))
           (bag->alist (bag cmp 2 1 2)))              ;=> ((1 . 1) (2 . 2))
(define b (alist->bag cmp '((a . 2) (b . 1))))
(bag-element-count b 'a)                              ;=> 2
(bag-size b)                                          ;=> 3
```

## Comparators

@const set-comparator
alias: bag-comparator

Compares sets (`set-comparator`) or bags (`bag-comparator`), so that they can be elements of other sets, bags or hash tables.

Two sets are equal under `set-comparator` when [[set=?]] holds. These
comparators provide a hash function, but they are not required to provide an
ordering. It is an error to compare sets or bags with different element
comparators.

```scheme
(define cmp (make-default-comparator))
(=? set-comparator (set cmp 1 2) (set cmp 2 1))         ;=> #t
(=? bag-comparator (bag cmp 1 1) (bag cmp 1))           ;=> #f
(set-size (set set-comparator (set cmp 1 2) (set cmp 2 1) (set cmp)))   ;=> 2
```
