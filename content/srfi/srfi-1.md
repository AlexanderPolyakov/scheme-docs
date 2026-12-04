---
title: "SRFI 1: List Library"
summary: Constructors, folds, searching, deletion, alists and set operations on lists.
group: Data
order: 1
lib: (srfi 1)
imports: (srfi 1)
spec: [SRFI 1](https://srfi.schemers.org/srfi-1/srfi-1.html)
links: srfi-1
---

SRFI 1 is the de facto standard list library for Scheme. It provides folds and
unfolds, filtering, searching, deletion, association lists and procedures that
treat lists as sets. The SRFI is final, and both Guile and chibi-scheme provide
it as `(srfi 1)`.

```scheme
(fold + 0 '(1 2 3))                 ;=> 6
(filter odd? (iota 10))             ;=> (1 3 5 7 9)
(delete-duplicates '(a b a c b))    ;=> (a b c)
(lset-union eq? '(a b) '(b c))      ;=> (c a b)
```

## Relation to R7RS

SRFI 1 is a superset of the R7RS list procedures. The following names are shared
with `(scheme base)` and work as documented on the [[lists:]] and [[control:]]
pages. They are `cons`, `list`, `pair?`, `null?`, `car`, `cdr`, `caar` … `cddddr`, `list-ref`,
`length`, `append`, `reverse`, `memq`, `memv`, `assq`, `assv`, `set-car!`, `set-cdr!`.

The names redefined with extended behaviour are [[map]], [[for-each]], [[member]],
[[assoc]], [[make-list]] and [[list-copy]]. R7RS adopted the SRFI 1 semantics for
`map`, `for-each`, `member` and `assoc`, so the two definitions agree on every
argument R7RS permits. Importing `(scheme base)` and `(srfi 1)` together works in
Guile and chibi-scheme.

## Argument conventions

- A *clist* argument may be a proper or a circular list. Procedures that take
  several *clist* arguments stop at the end of the shortest one, so at least one
  of them must be finite.
- An *flist* is a finite proper list, and a *list* is a proper list. A *pair*
  argument may be the start of a dotted list.
- Equality arguments named *=* are called as `(= x elem)`, with the searched-for
  key first and the list element second. They must be consistent with [[eq?]],
  which means that any two `eq?` objects compare equal.
- Fold procedures call *kons* as `(kons elem acc)`, with the element first and
  the accumulator last. This is the reverse of Haskell's `foldl` and OCaml's
  `fold_left`.

## Linear-update procedures

Names ending in `!` are *linear-update* variants. They are allowed to reuse the
cells of their list arguments to build the result, but they are not required to.
The caller must always use the return value, because afterwards the argument may
hold any value, including a fragment of the result. You should never pass them a
literal constant. Both Guile and chibi-scheme implement some of these
procedures as their pure counterparts.

```scheme
(define xs (list 3 1 2))
(define ys (reverse! xs))
ys                                  ;=> (2 1 3)
```

## Constructors

@proc xcons
(xcons obj1 obj2) → pair

Returns a newly allocated pair whose car is *obj2* and whose cdr is *obj1*.

`(xcons d a)` is the same as `(cons a d)`. It is useful as a *kons* for [[fold]],
which passes the accumulator last.

```scheme
(xcons '(b c) 'a)                   ;=> (a b c)
(xcons 1 2)                         ;=> (2 . 1)
(fold xcons '() '(a b c))           ;=> (((() . a) . b) . c)
```

@proc cons*
(cons* obj ... tail) → obj

Returns the arguments consed onto *tail*, the last argument.

This works like [[list]], except that the last argument becomes the tail of the
result instead of its last element. With one argument, `cons*` returns it
unchanged. Common Lisp calls this procedure `list*`.

```scheme
(cons* 1 2 3 '(4 5))                ;=> (1 2 3 4 5)
(cons* 1 2 3)                       ;=> (1 2 . 3)
(cons* 'a)                          ;=> a
```

@proc make-list
(make-list n) → list
(make-list n fill) → list

Returns a newly allocated list of *n* elements, each *fill*.

If *fill* is omitted, the elements are unspecified. This is identical to the R7RS
procedure.

```scheme
(make-list 3 'x)                    ;=> (x x x)
(make-list 0 'x)                    ;=> ()
(length (make-list 4))              ;=> 4
```

@proc list-tabulate
(list-tabulate n init-proc) → list

Returns a list of *n* elements where element *i* is `(init-proc i)`.

The order in which *init-proc* is called on the indices is unspecified.

```scheme
(list-tabulate 4 (lambda (i) (* i i)))  ;=> (0 1 4 9)
(list-tabulate 3 values)                ;=> (0 1 2)
(list-tabulate 0 values)                ;=> ()
```

see: iota, make-list, unfold

@proc list-copy
(list-copy flist) → list

Returns a newly allocated copy of the spine of *flist*.

Only the pairs are copied, and the elements are shared. The SRFI requires a proper
list, but the R7RS version and both implementations also accept a dotted list and
copy up to its final cdr.

```scheme
(define a (list 1 2 3))
(define b (list-copy a))
(eq? a b)                           ;=> #f
(equal? a b)                        ;=> #t
(list-copy '())                     ;=> ()
```

@proc circular-list
(circular-list obj1 obj2 ...) → list

Returns a circular list of the arguments.

The last pair's cdr points back to the first. A circular list is useful as a
repeating argument to [[map]], [[zip]] and the other *clist* procedures, because
they stop at the shortest list. Printing a circular list with [[display]] or [[write-simple]] does not terminate.

```scheme
(take (circular-list 'a 'b) 5)                 ;=> (a b a b a)
(map + '(1 2 3 4) (circular-list 0 100))       ;=> (1 102 3 104)
(circular-list? (circular-list 1))             ;=> #t
```

@proc iota
(iota count) → list
(iota count start) → list
(iota count start step) → list

Returns a list of *count* numbers, starting at *start* and increasing by *step*.

*start* defaults to 0 and *step* to 1. The result is exact only when *start* and
*step* are exact. *count* is the number of elements in the result, which is
different from an upper bound.

```scheme
(iota 5)                            ;=> (0 1 2 3 4)
(iota 5 1)                          ;=> (1 2 3 4 5)
(iota 5 0 -1)                       ;=> (0 -1 -2 -3 -4)
(iota 3 0.5)                        ;=> (0.5 1.5 2.5)
(iota 0)                            ;=> ()
```

see: list-tabulate

## Predicates

@proc proper-list?
(proper-list? obj) → boolean

Returns `#t` if *obj* is a finite list terminated by `'()`.

This is the same as R7RS [[list?]]. Every object satisfies exactly one of
`proper-list?`, [[circular-list?]] and [[dotted-list?]].

```scheme
(proper-list? '(a b))               ;=> #t
(proper-list? '())                  ;=> #t
(proper-list? '(a . b))             ;=> #f
```

```scheme skip=chibi
(proper-list? (circular-list 1))    ;=> #f
```

> **Portability:** chibi-scheme's `proper-list?` does not terminate on a circular
> list. If the input may be circular, test it with [[circular-list?]] first, or
> use [[list?]], which always terminates.

@proc circular-list?
(circular-list? obj) → boolean

Returns `#t` if *obj* is a circular list.

This predicate terminates on any input. A list that becomes circular after some
prefix also counts as circular.

```scheme
(circular-list? (circular-list 1 2))            ;=> #t
(circular-list? (cons 0 (circular-list 1 2)))   ;=> #t
(circular-list? '(1 2))                         ;=> #f
```

@proc dotted-list?
(dotted-list? obj) → boolean

Returns `#t` if *obj* is a finite list terminated by a value other than `'()`.

Every non-pair other than `'()` is a dotted list of length zero.

```scheme
(dotted-list? '(1 2 . 3))           ;=> #t
(dotted-list? 3)                    ;=> #t
(dotted-list? '(1 2))               ;=> #f
(dotted-list? '())                  ;=> #f
```

@proc not-pair?
(not-pair? obj) → boolean

Returns `#t` if *obj* is not a pair.

This is the same as `(lambda (x) (not (pair? x)))`. It is the end-of-list test to
use in code that accepts both proper and dotted lists.

```scheme
(not-pair? '())                     ;=> #t
(not-pair? 3)                       ;=> #t
(not-pair? '(a))                    ;=> #f
```

@proc null-list?
(null-list? list) → boolean

Returns `#t` if *list* is empty, `#f` if it is a pair.

This is the end-of-list test to use in procedures that accept proper or circular
lists. It is an error to pass anything other than a pair or `'()`.

```scheme
(null-list? '())                    ;=> #t
(null-list? '(a))                   ;=> #f
(null-list? (circular-list 1))      ;=> #f
```

@proc list=
(list= elt= list ...) → boolean

Returns `#t` if all *list*s have the same length and their elements are pairwise equal by *elt=*.

*elt=* is called as `(elt= a b)` where *a* comes from the list to the left of *b*.
With zero or one list, the result is `#t`. If two lists are [[eq?]], their
elements may not be compared at all.

```scheme
(list= eq? '(a b) '(a b) '(a b))    ;=> #t
(list= = '(1 2) '(1.0 2.0))         ;=> #t
(list= eq? '(a) '(a b))             ;=> #f
(list= eq?)                         ;=> #t
```

## Selectors

@proc first
(first pair) → obj
(tenth pair) → obj
alias: second, third, fourth, fifth, sixth, seventh, eighth, ninth, tenth

Returns the first (through tenth) element of a list.

`first` is [[car]], `second` is [[cadr]], `third` is [[caddr]], and so on. It is an
error if the list is too short.

```scheme
(first '(a b c))                    ;=> a
(third '(a b c))                    ;=> c
(tenth '(1 2 3 4 5 6 7 8 9 10))     ;=> 10
(fourth '(a b c))                   ;=> error
```

@proc car+cdr
(car+cdr pair) → (values obj obj)

Returns the car and cdr of *pair* as two values.

```scheme
(car+cdr '(a b c))                  ;=> (values a (b c))
(car+cdr '(1 . 2))                  ;=> (values 1 2)
```

@proc take
(take x i) → list
(take! x i) → list
alias: take!

Returns the first *i* elements of *x*.

`take` returns a newly allocated list, while `take!` may destructively truncate
*x*. *x* may be a dotted list, in which case the terminating value is dropped. It
is an error if *x* has fewer than *i* elements.

```scheme
(take '(a b c d e) 2)               ;=> (a b)
(take '(1 2 3 . d) 2)               ;=> (1 2)
(take '(1 2 3 . d) 3)               ;=> (1 2 3)
(take '(a b) 0)                     ;=> ()
(take! (list 1 2 3 4) 2)            ;=> (1 2)
```

see: drop, split-at, take-while

@proc drop
(drop x i) → obj

Returns all but the first *i* elements of *x*.

This is the same as R7RS [[list-tail]], so the result shares structure with *x*.
On a dotted list, dropping every element returns the terminating value.

```scheme
(drop '(a b c d e) 2)               ;=> (c d e)
(drop '(1 2 3 . d) 2)               ;=> (3 . d)
(drop '(1 2 3 . d) 3)               ;=> d
(drop '(a b) 3)                     ;=> error
```

@proc take-right
(take-right flist i) → obj

Returns the last *i* elements of *flist*.

The result shares structure with *flist*. On a dotted list, the terminating value
is kept, so `(take-right x 0)` returns it.

```scheme
(take-right '(a b c d e) 2)         ;=> (d e)
(take-right '(1 2 3 . d) 2)         ;=> (2 3 . d)
(take-right '(1 2 3 . d) 0)         ;=> d
```

@proc drop-right
(drop-right flist i) → list
(drop-right! flist i) → list
alias: drop-right!

Returns all but the last *i* elements of *flist*.

`drop-right` returns a newly allocated list, while `drop-right!` may truncate
*flist* in place. The terminating value of a dotted list is dropped.

```scheme
(drop-right '(a b c d e) 2)         ;=> (a b c)
(drop-right '(1 2 3 . d) 2)         ;=> (1)
(drop-right '(1 2 3 . d) 0)         ;=> (1 2 3)
(drop-right! (list 1 2 3) 1)        ;=> (1 2)
```

@proc split-at
(split-at x i) → (values list obj)
(split-at! x i) → (values list obj)
alias: split-at!

Returns `(take x i)` and `(drop x i)` as two values.

`split-at!` may destructively truncate *x* to produce the first value.

```scheme
(split-at '(a b c d e) 2)           ;=> (values (a b) (c d e))
(split-at '(a b) 0)                 ;=> (values () (a b))
(split-at '(a b . c) 2)             ;=> (values (a b) c)
(split-at! (list 1 2 3) 1)          ;=> (values (1) (2 3))
```

@proc last
(last pair) → obj

Returns the last element of the non-empty finite list *pair*.

`last` takes linear time. It is an error to pass `'()`.

```scheme
(last '(1 2 3))                     ;=> 3
(last '(a))                         ;=> a
(last '())                          ;=> error
```

see: last-pair

@proc last-pair
(last-pair pair) → pair

Returns the last pair of the non-empty finite list *pair*.

The result is a pair of *pair* itself rather than a copy, so you can mutate it to
extend the list.

```scheme
(last-pair '(a b c))                ;=> (c)
(last-pair '(a))                    ;=> (a)
(define xs (list 1 2))
(set-cdr! (last-pair xs) (list 3))
xs                                  ;=> (1 2 3)
```

## Miscellaneous

@proc length+
(length+ clist) → k or #f

Returns the length of *clist*, or `#f` if it is circular.

R7RS [[length]], by contrast, either does not terminate on a circular list or
signals an error for it.

```scheme
(length+ '(a b c))                  ;=> 3
(length+ '())                       ;=> 0
(length+ (circular-list 1 2))       ;=> #f
```

@proc concatenate
(concatenate list-of-lists) → obj
(concatenate! list-of-lists) → obj
alias: concatenate!

Returns `(apply append list-of-lists)`.

Unlike the `apply` form, `concatenate` is not subject to the argument-count limit
that some implementations impose on [[apply]]. The result shares structure with
the last list. `concatenate!` uses [[append!]] and may mutate every list but the
last.

```scheme
(concatenate '((a b) (c) () (d e)))         ;=> (a b c d e)
(concatenate '())                           ;=> ()
(concatenate! (list (list 1) (list 2 3)))   ;=> (1 2 3)
```

As with [[append]], the last element of *list-of-lists* may be any value:

```scheme skip=chibi
(concatenate '((a) b))                      ;=> (a . b)
```

> **Portability:** chibi-scheme drops a non-list final element and returns `(a)`.

@proc append!
(append! list ...) → list

Returns the concatenation of the *list*s, reusing their pairs.

This is the linear-update variant of R7RS [[append]], so the last pair of each
non-empty argument may be modified to point at the next. The caller must use the
result, because when the first argument is `'()` the result is not `eq?` to it.

```scheme
(append! (list 1 2) (list 3) (list 4 5))    ;=> (1 2 3 4 5)
(append! '() (list 1))                      ;=> (1)
(append!)                                   ;=> ()
```

@proc reverse!
(reverse! list) → list

Returns the elements of *list* in reverse order, reusing its pairs.

This is the linear-update variant of R7RS [[reverse]]. After the call, the
variable that held the argument typically refers to a one-element tail of the
result.

```scheme
(reverse! (list 1 2 3))             ;=> (3 2 1)
(reverse! '())                      ;=> ()
```

@proc append-reverse
(append-reverse rev-head tail) → obj
(append-reverse! rev-head tail) → obj
alias: append-reverse!

Returns `(append (reverse rev-head) tail)`.

This avoids building the intermediate list. It is the usual way to finish a loop
that accumulated a prefix in reverse and needs to attach an existing tail.
`append-reverse!` may reuse the pairs of *rev-head*.

```scheme
(append-reverse '(3 2 1) '(4 5))            ;=> (1 2 3 4 5)
(append-reverse '() '(4 5))                 ;=> (4 5)
(append-reverse '(b a) 'c)                  ;=> (a b . c)
(append-reverse! (list 2 1) (list 3))       ;=> (1 2 3)
```

@proc zip
(zip clist1 clist2 ...) → list

Returns a list of lists, the *i*th holding the *i*th element of each argument.

This is the same as `(map list clist1 clist2 ...)`, so it stops at the end of
the shortest list.

```scheme
(zip '(1 2 3) '(a b c))             ;=> ((1 a) (2 b) (3 c))
(zip '(1 2 3) '(a b))               ;=> ((1 a) (2 b))
(zip '(1 2))                        ;=> ((1) (2))
(zip '(1 2 3) (circular-list 'x))   ;=> ((1 x) (2 x) (3 x))
```

see: unzip1

@proc unzip1
(unzip1 list) → list
(unzip2 list) → (values list list)
(unzip5 list) → (values list list list list list)
alias: unzip2, unzip3, unzip4, unzip5

Returns the first *n* elements of each sublist of *list* as *n* lists.

These procedures are the inverse of [[zip]]. `unzip1` is `(map car list)`,
`unzip2` returns the cars and the cadrs as two values, and so on up to `unzip5`.
Each sublist must have at least *n* elements.

```scheme
(unzip1 '((1 a) (2 b)))             ;=> (1 2)
(unzip2 '((1 a) (2 b) (3 c)))       ;=> (values (1 2 3) (a b c))
(unzip2 '((1 . a) (2 . b)))         ;=> error
(unzip3 '())                        ;=> (values () () ())
```

@proc count
(count pred clist1 clist2 ...) → k

Returns the number of positions at which *pred* returns true.

With several lists, *pred* takes one argument from each and counting stops at the
shortest list.

```scheme
(count even? '(3 1 4 1 5 9 2 5 6))                  ;=> 3
(count < '(1 2 4 8) '(2 4 6 8 10 12 14 16))         ;=> 3
(count < '(3 1 4 1) (circular-list 1 10))           ;=> 2
(count even? '())                                   ;=> 0
```

## Fold, unfold and map

@proc fold
(fold kons knil clist1 clist2 ...) → obj

Combines the elements left to right by calling `(kons elem acc)`, starting with *knil* as the accumulator.

`(fold kons knil '(e1 e2 e3))` is `(kons e3 (kons e2 (kons e1 knil)))`, and `fold`
runs iteratively. With several lists, *kons* takes one element from each followed
by the accumulator, and iteration stops at the shortest list. The element comes
first, unlike `foldl` in Haskell and `reduce` in JavaScript, so
`(fold cons '() xs)` reverses *xs*.

```scheme
(fold + 0 '(1 2 3))                         ;=> 6
(fold cons '() '(a b c))                    ;=> (c b a)
(fold - 0 '(1 2 3))                         ;=> 2      ; (- 3 (- 2 (- 1 0)))
(fold cons* '() '(a b c) '(1 2 3 4 5))      ;=> (c 3 b 2 a 1)
(fold max 0 '())                            ;=> 0
```

```scheme
(fold (lambda (x n) (if (symbol? x) (+ n 1) n))
      0
      '(a 1 b "c"))                         ;=> 2
```

see: fold-right, reduce, pair-fold

@proc fold-right
(fold-right kons knil clist1 clist2 ...) → obj

Combines the elements right to left by calling `(kons elem acc)`, starting with *knil* as the accumulator.

`(fold-right kons knil '(e1 e2 e3))` is `(kons e1 (kons e2 (kons e3 knil)))`.
`fold-right` is not tail-recursive, so it uses stack (or heap) space proportional
to the length of the list. `(fold-right cons '() xs)` copies *xs*.

```scheme
(fold-right cons '() '(a b c))              ;=> (a b c)
(fold-right - 0 '(1 2 3))                   ;=> 2      ; (- 1 (- 2 (- 3 0)))
(fold-right (lambda (x acc) (if (even? x) (cons x acc) acc))
            '() '(1 2 3 4))                 ;=> (2 4)
```

With several lists, *kons* takes one element from each followed by the
accumulator, and iteration stops at the shortest list:

```scheme skip=guile
(fold-right cons* '() '(a b c) '(1 2 3 4))  ;=> (a 1 b 2 c 3)
```

> **Portability:** Guile 3.0 aligns lists of unequal length at their ends, so the
> example above returns `(a 2 b 3 c 4)`. Portable code should pass lists of equal
> length.

@proc pair-fold
(pair-fold kons knil clist1 clist2 ...) → obj

Folds over the lists as [[fold]] does, but passes successive sublists to *kons* instead of elements.

*kons* may mutate the cdr of the pair it receives, because `pair-fold` reads the
cdr before calling *kons*.

```scheme
(pair-fold cons '() '(a b c))               ;=> ((c) (b c) (a b c))
(pair-fold (lambda (p n) (+ n 1)) 0 '(a b)) ;=> 2
```

```scheme skip=chibi
(pair-fold (lambda (p acc) (set-cdr! p acc) p)
           '() (list 1 2 3))                ;=> (3 2 1)
```

> **Portability:** chibi-scheme reads the cdr after calling *kons*, so mutating
> it changes the traversal, and the example above returns `(1)` there.

@proc pair-fold-right
(pair-fold-right kons knil clist1 clist2 ...) → obj

Folds over the lists as [[fold-right]] does, but passes successive sublists to *kons* instead of elements.

```scheme
(pair-fold-right cons '() '(a b c))         ;=> ((a b c) (b c) (c))
(pair-fold-right (lambda (p acc) (cons (length p) acc))
                 '() '(x y z))              ;=> (3 2 1)
```

@proc reduce
(reduce f ridentity list) → obj

Folds *list* left to right using its first element as the initial accumulator.

`(reduce f ridentity list)` is `(fold f (car list) (cdr list))`, or *ridentity*
when *list* is empty. *f* is called as `(f elem acc)` and never with *ridentity*,
so *ridentity* only needs to be the value for the empty case. `reduce` is useful
when *f* has an identity that is awkward to supply, as with [[max]].

```scheme
(reduce + 0 '(1 2 3 4))             ;=> 10
(reduce max 0 '(3 9 2))             ;=> 9
(reduce max 'none '())              ;=> none
(reduce max 'none '(-5))            ;=> -5
(reduce - 0 '(1 2 3 4))             ;=> 2      ; (- 4 (- 3 (- 2 1)))
```

@proc reduce-right
(reduce-right f ridentity list) → obj

Folds *list* right to left using its last element as the initial accumulator.

`(reduce-right f ridentity '(e1 e2 e3))` is `(f e1 (f e2 e3))`, and with an empty
list the result is *ridentity*. `reduce-right` is not tail-recursive.

```scheme
(reduce-right append '() '((1 2) (3) (4 5)))    ;=> (1 2 3 4 5)
(reduce-right - 0 '(1 2 3 4))                   ;=> -2     ; (- 1 (- 2 (- 3 4)))
(reduce-right + 0 '())                          ;=> 0
```

@proc unfold
(unfold stop? mapper successor seed) → list
(unfold stop? mapper successor seed tail-gen) → obj

Builds a list from *seed*, adding the element `(mapper seed)` for as long as `(stop? seed)` is false.

The seed for each step is `(successor seed)`. When `(stop? seed)` returns true, the
tail of the list is `(tail-gen seed)`, or `'()` if *tail-gen* is omitted. `unfold`
is the fundamental recursive list constructor, and [[fold-right]] is its inverse.

```scheme
(unfold (lambda (x) (> x 5)) (lambda (x) (* x x)) (lambda (x) (+ x 1)) 1)
                                    ;=> (1 4 9 16 25)
(unfold null-list? car cdr '(1 2 3))                    ;=> (1 2 3)
(unfold null-list? car cdr '(1 2 3) (lambda (s) 'end))  ;=> (1 2 3 . end)
(unfold zero? values (lambda (n) (- n 1)) 0)            ;=> ()
```

see: unfold-right, list-tabulate, iota

@proc unfold-right
(unfold-right stop? mapper successor seed) → list
(unfold-right stop? mapper successor seed tail) → obj

Builds a list from *seed* right to left, consing each `(mapper seed)` onto the front.

The first element generated ends up last in the result, and `unfold-right` runs
iteratively. *tail* (default `'()`) is the initial list that elements are consed
onto. This procedure is the inverse of [[fold]].

```scheme
(unfold-right zero? (lambda (x) (* x x)) (lambda (x) (- x 1)) 5)
                                            ;=> (1 4 9 16 25)
(unfold-right null-list? car cdr '(1 2 3))  ;=> (3 2 1)
(unfold-right null-list? car cdr '(1 2 3) '(4 5))   ;=> (3 2 1 4 5)
```

@proc map
(map proc clist1 clist2 ...) → list

Returns a list of the results of applying *proc* elementwise to the *clist*s.

Mapping stops at the end of the shortest list. At least one list must be finite,
which means circular lists can supply repeating arguments. The dynamic order in
which *proc* is applied is unspecified, so if the order matters, use
[[map-in-order]] instead. The SRFI and R7RS definitions agree.

```scheme
(map cadr '((a b) (d e) (g h)))             ;=> (b e h)
(map + '(1 2 3) '(10 20))                   ;=> (11 22)
(map + '(3 1 4 1) (circular-list 1 0))      ;=> (4 1 5 1)
(map + '())                                 ;=> ()
```

see: map-in-order, map!, filter-map, append-map

@proc for-each
(for-each proc clist1 clist2 ...) → unspecified

Applies *proc* elementwise to the *clist*s, left to right, for effect.

Iteration stops at the end of the shortest list, and at least one list must be
finite. The SRFI and R7RS definitions agree.

```scheme
(for-each (lambda (x y) (display (+ x y))) '(1 2 3) '(10 20))   ;-| 1122
(for-each (lambda (x sep) (display x) (display sep))
          '(a b c) (circular-list ","))                       ;-| a,b,c,
```

@proc map-in-order
(map-in-order proc clist1 clist2 ...) → list

Maps *proc* over the lists as [[map]] does, but applies it to the elements left to right.

This is useful when *proc* has side effects whose order matters.

```scheme
(define n 0)
(map-in-order (lambda (x) (set! n (+ n 1)) (cons n x)) '(a b c))
                                            ;=> ((1 . a) (2 . b) (3 . c))
```

@proc map!
(map! proc list1 clist2 ...) → list

Maps *proc* over the lists as [[map]] does, but may store the results in the pairs of *list1*.

*list1* must be finite and no longer than the other lists. The caller must use the
returned list.

```scheme
(map! (lambda (x) (* x x)) (list 1 2 3))            ;=> (1 4 9)
(map! + (list 1 2 3) (circular-list 10))            ;=> (11 12 13)
```

@proc append-map
(append-map proc clist1 clist2 ...) → list
(append-map! proc clist1 clist2 ...) → list
alias: append-map!

Maps *proc* over the lists and appends the resulting lists.

The result is the same as `(apply append (map proc clist1 ...))`, but no
intermediate list is built. `append-map!` appends with [[append!]], so it may
mutate the lists that *proc* returns, although it leaves the arguments alone.
Other languages call this operation flat-map.

```scheme
(append-map (lambda (x) (list x (- x))) '(1 3 8))   ;=> (1 -1 3 -3 8 -8)
(append-map (lambda (x) (if (odd? x) (list x) '())) '(1 2 3))    ;=> (1 3)
(append-map list '(1 2) '(a b))                     ;=> (1 a 2 b)
(append-map! (lambda (x) (list x x)) '(1 2))        ;=> (1 1 2 2)
```

@proc pair-for-each
(pair-for-each proc clist1 clist2 ...) → unspecified

Iterates as [[for-each]] does, but applies *proc* to successive sublists instead of elements.

*proc* may [[set-cdr!]] the pair it receives, because the next pair is read
beforehand.

```scheme
(pair-for-each (lambda (p) (write p)) '(a b c))     ;-| (a b c)(b c)(c)
```

@proc filter-map
(filter-map proc clist1 clist2 ...) → list

Maps *proc* over the lists as [[map]] does, but keeps only the true results.

Results that are `#f` are dropped. The order of application is unspecified.

```scheme
(filter-map (lambda (x) (and (number? x) (* x x))) '(a 1 b 3 c 7))
                                            ;=> (1 9 49)
(filter-map (lambda (k) (assq k '((a . 1) (c . 3)))) '(a b c))
                                            ;=> ((a . 1) (c . 3))
(filter-map (lambda (x y) (and (< x y) y)) '(1 5 2) '(3 4 6))
                                            ;=> (3 6)
```

## Filtering and partitioning

@proc filter
(filter pred list) → list
(filter! pred list) → list
alias: filter!

Returns the elements of *list* that satisfy *pred*, in order.

*pred* is called exactly once per element, in unspecified order. `filter` may
share the longest tail of *list* whose elements all pass, and `filter!` may reuse
every pair of *list*.

```scheme
(filter even? '(0 7 8 8 43 -4))             ;=> (0 8 8 -4)
(filter even? '())                          ;=> ()
(filter symbol? '(1 "a" #\b))               ;=> ()
(filter! odd? (list 1 2 3 4 5))             ;=> (1 3 5)
```

see: remove, partition, filter-map

@proc partition
(partition pred list) → (values list list)
(partition! pred list) → (values list list)
alias: partition!

Returns the elements that satisfy *pred* and those that do not, as two values.

The order within each list is preserved, and *pred* is called once per element.

```scheme
(partition symbol? '(one 2 3 four five 6))  ;=> (values (one four five) (2 3 6))
(partition odd? '())                        ;=> (values () ())
(partition! odd? (list 1 2 3))              ;=> (values (1 3) (2))
```

```scheme
(call-with-values
  (lambda () (partition even? '(1 2 3 4)))
  (lambda (evens odds) (list (length evens) (length odds))))   ;=> (2 2)
```

@proc remove
(remove pred list) → list
(remove! pred list) → list
alias: remove!

Returns the elements of *list* that do not satisfy *pred*.

This is the same as `(filter (lambda (x) (not (pred x))) list)`. To remove
elements equal to a value, use [[delete]].

```scheme
(remove even? '(0 7 8 8 43 -4))             ;=> (7 43)
(remove even? '())                          ;=> ()
(remove! odd? (list 1 2 3))                 ;=> (2)
```

## Searching

@proc find
(find pred clist) → obj or #f

Returns the first element of *clist* that satisfies *pred*, or `#f`.

The result cannot distinguish a matching `#f` element from no match, so if the
list may contain `#f`, use [[find-tail]] or [[any]] instead.

```scheme
(find even? '(3 1 4 1 5 9))                 ;=> 4
(find even? '(1 3 5))                       ;=> #f
(find not '(1 #f 2))                        ;=> #f     ; found, but returns the element #f
(find even? (circular-list 1 2))            ;=> 2
```

@proc find-tail
(find-tail pred clist) → pair or #f

Returns the first sublist of *clist* whose car satisfies *pred*, or `#f`.

This generalises [[memq]] to an arbitrary predicate. The result shares structure
with *clist*.

```scheme
(find-tail even? '(3 1 37 -8 -5 0 0))       ;=> (-8 -5 0 0)
(find-tail even? '(3 1 37 -5))              ;=> #f
(find-tail not '(1 #f 2))                   ;=> (#f 2)
```

@proc any
(any pred clist1 clist2 ...) → obj

Returns the first true value of *pred* applied elementwise, or `#f`.

The result is the value that *pred* returned, which need not be `#t`. `any`
stops at the first true result, and the last call to *pred* is a tail call. For
an empty list the result is `#f`. With several lists, *pred* takes one element
from each and iteration stops at the shortest.

```scheme
(any integer? '(a 3 b 2.7))                 ;=> #t
(any integer? '(a 3.1 b 2.7))               ;=> #f
(any < '(3 1 4 1 5) '(2 7 1 8 2))           ;=> #t
(any (lambda (x) (and (> x 2) (* x 10))) '(1 2 3 4))    ;=> 30
(any odd? '())                              ;=> #f
```

see: every, find

@proc every
(every pred clist1 clist2 ...) → obj

Returns the last value of *pred* if it is true for every element, else `#f`.

`every` stops at the first `#f`, and the last call to *pred* is a tail call. For
an empty list the result is `#t`. With several lists, iteration stops at the
shortest.

```scheme
(every odd? '(1 3 5))                       ;=> #t
(every odd? '(1 2 3))                       ;=> #f
(every (lambda (x) (and (> x 0) x)) '(1 2 3))   ;=> 3
(every < '(1 2) '(2 3 0))                   ;=> #t
(every odd? '())                            ;=> #t
```

@proc list-index
(list-index pred clist1 clist2 ...) → k or #f

Returns the index of the first position where *pred* is true, or `#f`.

With several lists, *pred* takes one element from each and the search stops at
the shortest. Guile's core also defines a `list-index` with a different argument
order, and importing `(srfi 1)` replaces it.

```scheme
(list-index even? '(3 1 4 1 5 9))                   ;=> 2
(list-index < '(3 1 4 1 5 9 2 5 6) '(2 7 1 8 2))    ;=> 1
(list-index = '(3 1 4 1 5 9 2 5 6) '(2 7 1 8 2))    ;=> #f
(list-index even? '())                              ;=> #f
```

@proc take-while
(take-while pred clist) → list
(take-while! pred clist) → list
alias: take-while!

Returns the longest prefix of *clist* whose elements all satisfy *pred*.

`take-while` returns a newly allocated list, while `take-while!` may truncate
*clist*.

```scheme
(take-while even? '(2 18 3 10 22 9))        ;=> (2 18)
(take-while even? '(1 2))                   ;=> ()
(take-while even? '(2 4))                   ;=> (2 4)
(take-while! even? (list 2 4 5 6))          ;=> (2 4)
```

see: drop-while, span

@proc drop-while
(drop-while pred clist) → obj

Returns *clist* without the longest prefix whose elements satisfy *pred*.

The result shares structure with *clist*.

```scheme
(drop-while even? '(2 18 3 10 22 9))        ;=> (3 10 22 9)
(drop-while even? '(2 4))                   ;=> ()
(drop-while even? '(1 2))                   ;=> (1 2)
```

@proc span
(span pred clist) → (values list obj)
(span! pred clist) → (values list obj)
alias: span!

Splits *clist* at the first element that fails *pred*.

`span` returns `(take-while pred clist)` and `(drop-while pred clist)` as two
values, and computes them in one pass. `span!` may truncate *clist*.

```scheme
(span even? '(2 18 3 10 22 9))              ;=> (values (2 18) (3 10 22 9))
(span even? '(1 2))                         ;=> (values () (1 2))
(span! even? (list 2 3))                    ;=> (values (2) (3))
```

see: break, partition

@proc break
(break pred clist) → (values list obj)
(break! pred clist) → (values list obj)
alias: break!

Splits *clist* at the first element that satisfies *pred*.

This is the same as `(span (lambda (x) (not (pred x))) clist)`.

```scheme
(break even? '(3 1 4 1 5 9))                ;=> (values (3 1) (4 1 5 9))
(break even? '(1 3))                        ;=> (values (1 3) ())
(break! even? (list 1 2 3))                 ;=> (values (1) (2 3))
```

@proc member
(member x list) → list or #f
(member x list =) → list or #f

Returns the first sublist of *list* whose car equals *x*, or `#f`.

Elements are compared with [[equal?]] or with *=*, which is called as
`(= x elem)`. Because the argument order is fixed, you can pass a non-symmetric
*=* to find the first element related to *x*. The R7RS three-argument `member` is
the same procedure.

```scheme
(member (list 'a) '(b (a) c))               ;=> ((a) c)
(member 2.0 '(1 2 3) =)                     ;=> (2 3)
(member 5 '(1 7 2 9) <)                     ;=> (7 2 9)    ; first elem > 5
(member 'd '(a b c))                        ;=> #f
```

see: memq, find-tail

## Deletion

@proc delete
(delete x list) → list
(delete x list =) → list
(delete! x list) → list
(delete! x list =) → list
alias: delete!

Returns *list* without the elements equal to *x*.

Elements are compared with [[equal?]] or with *=*, which is called as
`(= x elem)`. Every matching element is removed, including any after the first.
The result may share a tail with *list*, and `delete!` may reuse the pairs of
*list*. R7RS does not have this procedure.

```scheme
(delete 'a '(a b a c))                      ;=> (b c)
(delete "x" '("x" "y"))                     ;=> ("y")
(delete 5 '(1 6 2 9) <)                     ;=> (1 2)      ; removes elems > 5
(delete 'z '())                             ;=> ()
(delete! 2 (list 1 2 3 2))                  ;=> (1 3)
```

see: remove, delete-duplicates

@proc delete-duplicates
(delete-duplicates list) → list
(delete-duplicates list =) → list
(delete-duplicates! list) → list
(delete-duplicates! list =) → list
alias: delete-duplicates!

Returns *list* with all but the first occurrence of each element removed.

Elements are compared with [[equal?]] or with *=*, which is called as
`(= earlier later)`. The order of the remaining elements is preserved. The
procedure takes O(n²) time, so for large lists it is better to use a hash table
such as [[srfi-69:]] or to sort the list first.

```scheme
(delete-duplicates '(a b a c a b c z))      ;=> (a b c z)
(delete-duplicates '(1 1.0 2) =)            ;=> (1 2)
(delete-duplicates '((a . 3) (b . 7) (a . 9) (c . 1))
                   (lambda (x y) (eq? (car x) (car y))))
                                            ;=> ((a . 3) (b . 7) (c . 1))
(delete-duplicates! (list 1 2 1))           ;=> (1 2)
```

## Association lists

@proc assoc
(assoc key alist) → pair or #f
(assoc key alist =) → pair or #f

Returns the first pair in *alist* whose car equals *key*, or `#f`.

Keys are compared with [[equal?]] or with *=*, which is called as
`(= key (car entry))`. The R7RS three-argument `assoc` is the same procedure.

```scheme
(assoc "b" '(("a" . 1) ("b" . 2)))          ;=> ("b" . 2)
(assoc 2.0 '((1 1) (2 4) (3 9)) =)          ;=> (2 4)
(assoc 5 '((2 . a) (7 . b)) <)              ;=> (7 . b)
(assoc 'x '())                              ;=> #f
```

see: assq, alist-cons

@proc alist-cons
(alist-cons key datum alist) → alist

Returns *alist* with the entry `(key . datum)` added at the front.

This is the same as `(cons (cons key datum) alist)`. The new entry shadows any
existing entry for *key*, and *alist* itself is not modified.

```scheme
(alist-cons 'a 1 '((b . 2)))                ;=> ((a . 1) (b . 2))
(alist-cons 'a 1 '())                       ;=> ((a . 1))
(cdr (assq 'a (alist-cons 'a 10 '((a . 1)))))   ;=> 10
```

@proc alist-copy
(alist-copy alist) → alist

Returns a copy of *alist* with fresh entry pairs.

Both the spine and each key/value pair are copied, so calling [[set-cdr!]] on an
entry of the copy does not affect the original. Keys and values are shared.

```scheme
(define a (list (cons 'x 1)))
(define b (alist-copy a))
(set-cdr! (car b) 99)
a                                           ;=> ((x . 1))
b                                           ;=> ((x . 99))
```

@proc alist-delete
(alist-delete key alist) → alist
(alist-delete key alist =) → alist
(alist-delete! key alist) → alist
(alist-delete! key alist =) → alist
alias: alist-delete!

Returns *alist* without the entries whose key equals *key*.

Every matching entry is removed, including any after the first. Keys are compared
with [[equal?]] or with *=*, which is called as `(= key (car entry))`.
`alist-delete!` may reuse the pairs of *alist*.

```scheme
(alist-delete 'a '((a . 1) (b . 2) (a . 3)))        ;=> ((b . 2))
(alist-delete 2 '((1 . a) (2 . b) (3 . c)) <)       ;=> ((1 . a) (2 . b))
(alist-delete 'z '((a . 1)))                        ;=> ((a . 1))
(alist-delete! 'a (list (cons 'a 1) (cons 'b 2)))   ;=> ((b . 2))
```

## Set operations on lists

These procedures treat lists as unordered sets, and each one takes the element
equality *=* as its first argument. They take O(n·m) time, so for large sets you
should use [[srfi-113:]] instead. Duplicates already present in an argument are
preserved, but the procedures never add new ones. The order of elements in a
result is unspecified, so results should be compared with [[lset=]].

@proc lset<=
(lset<= = list ...) → boolean

Returns `#t` if each *list* is a subset of the next.

With zero or one list, the result is `#t`.

```scheme
(lset<= eq? '(a) '(a b a) '(a b c c))       ;=> #t
(lset<= eq? '(a d) '(a b))                  ;=> #f
(lset<= eq? '() '(a))                       ;=> #t
(lset<= eq?)                                ;=> #t
```

@proc lset=
(lset= = list ...) → boolean

Returns `#t` if all *list*s contain the same elements.

The comparison ignores order and duplicates. With zero or one list, the result is
`#t`.

```scheme
(lset= eq? '(b e a) '(a e b) '(e e b a))    ;=> #t
(lset= eq? '(a) '(a b))                     ;=> #f
(lset= = '(1 2) '(2.0 1.0))                 ;=> #t
(lset= eq?)                                 ;=> #t
```

@proc lset-adjoin
(lset-adjoin = list elt ...) → list

Adds each *elt* to *list* unless it is already present.

New elements are consed onto the front, so the result shares *list* as a tail. If
the same element appears more than once among the *elt*s, it is added once.

```scheme
(lset-adjoin eq? '(a b c d c e) 'a 'e 'i 'o 'u)     ;=> (u o i a b c d c e)
(lset-adjoin eq? '() 'a 'a)                         ;=> (a)
(lset-adjoin eq? '(a))                              ;=> (a)
```

@proc lset-union
(lset-union = list ...) → list
(lset-union! = list ...) → list
alias: lset-union!

Returns the union of the *list*s.

Elements of later lists that are not already present are added, consed onto the
front of the first list. With no lists, the result is `'()`.

```scheme
(lset-union eq? '(a b c d e) '(a e i o u))  ;=> (u o i a b c d e)
(lset-union eq? '(a a c) '(x a x))          ;=> (x a a c)
(lset-union eq? '(a b))                     ;=> (a b)
(lset-union eq?)                            ;=> ()
(lset-union! eq? (list 'a) (list 'b))       ;=> (b a)
```

@proc lset-intersection
(lset-intersection = list1 list2 ...) → list
(lset-intersection! = list1 list2 ...) → list
alias: lset-intersection!

Returns the elements of *list1* that are in every other list.

Order and duplicates of *list1* are preserved.

```scheme
(lset-intersection eq? '(a b c d e) '(a e i o u))   ;=> (a e)
(lset-intersection eq? '(a x y a) '(x a x z))       ;=> (a x a)
(lset-intersection eq? '(a b))                      ;=> (a b)
(lset-intersection! eq? (list 'a 'b) '(b))          ;=> (b)
```

@proc lset-difference
(lset-difference = list1 list2 ...) → list
(lset-difference! = list1 list2 ...) → list
alias: lset-difference!

Returns the elements of *list1* that are in none of the other lists.

Order and duplicates of *list1* are preserved. *=* is called as `(= x y)` with *x*
from *list1*.

```scheme
(lset-difference eq? '(a b c d e) '(a e i o u))     ;=> (b c d)
(lset-difference eq? '(a b c))                      ;=> (a b c)
(lset-difference eq? '(a b a) '(b))                 ;=> (a a)
(lset-difference! eq? (list 1 2) '(2))              ;=> (1)
```

@proc lset-xor
(lset-xor = list ...) → list
(lset-xor! = list ...) → list
alias: lset-xor!

Returns the elements that appear in an odd number of the *list*s.

With two lists, the result is the symmetric difference. The order of elements
differs between implementations.

```scheme
(lset= eq? (lset-xor eq? '(a b c d e) '(a e i o u))
           '(b c d i o u))                  ;=> #t
(lset-xor eq? '(a b) '(a b))                ;=> ()
(lset-xor eq?)                              ;=> ()
(lset-xor! eq? (list 'a) (list 'a 'b))      ;=> (b)
```

@proc lset-diff+intersection
(lset-diff+intersection = list1 list2 ...) → (values list list)
(lset-diff+intersection! = list1 list2 ...) → (values list list)
alias: lset-diff+intersection!

Returns the difference and the intersection of *list1* with the other lists.

This is equivalent to `(values (lset-difference = list1 list2 ...) (lset-intersection = list1 (lset-union = list2 ...)))`.
The first value holds the elements of *list1* that are in none of the other lists,
and the second holds those that are in at least one. Both are computed in one
pass, and together they partition *list1*.

```scheme
(lset-diff+intersection eq? '(a b c d e) '(a e i o u))  ;=> (values (b c d) (a e))
(lset-diff+intersection eq? '(a b) '(c d))              ;=> (values (a b) ())
(lset-diff+intersection! eq? (list 1 2) '(2))           ;=> (values (1) (2))
```

> **Portability:** the SRFI defines the second value as the elements of *list1*
> found in *any* other list. With more than two lists, Guile 3.0 and chibi-scheme
> instead return the elements found in *every* other list, and with one list they
> disagree with the SRFI and with each other. Portable code should pass exactly
> two lists.
