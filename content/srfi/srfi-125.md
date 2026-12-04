---
title: SRFI 125: Intermediate Hash Tables
summary: Comparator-based hash tables with set operations, folds and immutable copies; successor to SRFI 69.
group: Data
order: 7
lib: (srfi 125)
spec: [SRFI 125](https://srfi.schemers.org/srfi-125/srfi-125.html)
imports: (srfi 125), (srfi 128)
links: srfi-128, srfi-69
---

SRFI 125 provides mutable hash tables whose keys are compared and hashed through a
[[srfi-128:]] comparator. Lookup, insertion and deletion take amortised O(1) time.
SRFI 125 is final and supersedes [[srfi-69:]]. It keeps every SRFI 69 name and adds
multi-key [[hash-table-set!]] and [[hash-table-delete!]], [[hash-table-intern!]],
[[hash-table-find]], [[hash-table-count]], [[hash-table-prune!]], set operations
and immutable copies, so you should prefer it over SRFI 69 where it is available.
Of the two test implementations only chibi provides it, while Guile has SRFI 69.
The two libraries export overlapping names, so they must not be imported together.

```scheme
(define h (make-hash-table (make-default-comparator)))
(hash-table-set! h "apple" 3 "pear" 5)
(hash-table-ref/default h "apple" 0)      ;=> 3
(hash-table-ref h "plum" (lambda () 'none))  ;=> none
(hash-table-size h)                       ;=> 2
```

## Comparators

A table takes its equality predicate and hash function from a comparator. The
comparator's type test also restricts the keys, so it is an error to add a key that
the comparator does not accept. The equality predicate and the hash function must
agree, which means that equal keys must have equal hashes, and
[[srfi-128:make-comparator]] documents the full contract. The following table
lists typical choices.

| Keys | Comparator |
|---|---|
| any value, by structure | `(make-default-comparator)` or `(make-equal-comparator)` |
| symbols, small integers, characters | `(make-eqv-comparator)` |
| object identity | `(make-eq-comparator)` |
| strings, case-insensitive | `(make-comparator string? string-ci=? string-ci<? string-ci-hash)` |

The SRFI 69 form, an equality predicate plus an optional hash function, is still
accepted by [[make-hash-table]] and [[alist->hash-table]] but is deprecated.
Implementations may substitute their own hash function when the equality predicate
is [[eq?]] or [[eqv?]], which is why [[hash-table-hash-function]] may return `#f`.

## Iteration order and mutation during iteration

Every procedure that visits all associations (keys, values, entries, folds, maps,
`find`, `count`, `prune!`) does so in an unspecified order. Examples on this page
sort or count results for that reason. It is an error for the procedure passed to
any of them to mutate the table being walked. You can collect the changes and apply
them afterwards, or use [[hash-table-map!]] and [[hash-table-prune!]].

It is an error to pass two tables with different comparators to the set
operations or to [[hash-table=?]]. It is also an error to mutate a key after
insertion in a way that changes its hash.

## Immutable tables

[[hash-table-copy]] without a true second argument returns an immutable table if
the implementation supports them, and so does [[hash-table]]. It is an error to
mutate an immutable table.

> **Portability:** chibi reports copies as immutable through
> [[hash-table-mutable?]] but does not reject mutation, and [[hash-table]] returns a
> mutable table. Portable code should not rely on either behaviour.

## Weak and thread-safe tables

The extra arguments of [[make-hash-table]] are implementation-dependent. The SRFI
recommends the symbols `weak-keys`, `weak-values`, `ephemeral-keys`,
`ephemeral-values` and `thread-safe`, and a non-negative integer for the initial
capacity. Implementations may ignore them, as chibi does, so code that depends on
weak or ephemeral collection is not portable.

## Differences from SRFI 69

| SRFI 69 | SRFI 125 |
|---|---|
| `hash-table-exists?` | [[hash-table-contains?]] |
| `(hash-table-walk table proc)` | `(hash-table-for-each proc table)` |
| `(hash-table-fold table kons knil)` | `(hash-table-fold kons knil table)` |
| `hash-table-merge!` | [[hash-table-union!]] |
| `(hash-table-copy table)`, mutable | `(hash-table-copy table #t)` for a mutable copy |
| `hash`, `string-hash`, `string-ci-hash`, `hash-by-identity` | comparator hash functions from [[srfi-128:]] |

The names in the left column remain available as deprecated synonyms, and
`hash-table-fold` accepts both argument orders. [[hash-table-ref]] and
[[hash-table-update!]] gain a *success* argument, and [[hash-table-set!]] and
[[hash-table-delete!]] accept several keys. `hash-table-hash-function` may return
`#f`, which SRFI 69 forbids.

> **Implementation:** `string-hash` and `string-ci-hash` are exported by both this
> library and [[srfi-128:]]. In chibi they are the same procedures, so importing
> both libraries is not a conflict. Elsewhere the SRFI 125 versions take an extra
> ignored argument and differ from SRFI 128's, so you have to import one of them
> with `except`.

## Constructors

@proc make-hash-table
(make-hash-table comparator arg ...) → hash-table
(make-hash-table equiv) → hash-table
(make-hash-table equiv hash arg ...) → hash-table

Returns a newly allocated, empty, mutable hash table using the equality predicate and hash function of *comparator*.

The meaning of *args* is implementation-dependent (see
[[srfi-125#weak-and-thread-safe-tables]]). The *equiv*/*hash* forms are deprecated
and exist for SRFI 69 compatibility. In those forms *hash* may be omitted only for
[[eq?]], [[eqv?]], [[equal?]], [[string=?]] and [[string-ci=?]], and for any other
predicate an error should be signalled.

```scheme
(define h (make-hash-table (make-equal-comparator)))
(hash-table-set! h '(1 2) 'pair)
(hash-table-ref h (list 1 2))            ;=> pair
(hash-table-empty? h)                    ;=> #f
```

```scheme
(define ci (make-hash-table
            (make-comparator string? string-ci=? string-ci<? string-ci-hash)))
(hash-table-set! ci "Key" 1)
(hash-table-ref/default ci "KEY" #f)     ;=> 1
```

> **Portability:** chibi pairs `string-ci=?` with a case-sensitive hash when the
> deprecated form is given no hash function, so differently cased keys are not
> found. It also does not signal an error for unknown predicates. Passing a
> comparator avoids both problems.

see: hash-table, alist->hash-table, hash-table-empty-copy

@proc hash-table
(hash-table comparator key value ...) → hash-table

Returns a newly allocated hash table using *comparator*, initialised with the given alternating keys and values.

The result is immutable if the implementation supports immutable tables, although
chibi's is mutable. It is an error to give the same key twice.

```scheme
(define h (hash-table (make-default-comparator) 'a 1 'b 2))
(hash-table-ref h 'b)                    ;=> 2
(hash-table-size h)                      ;=> 2
(hash-table-size (hash-table (make-default-comparator)))  ;=> 0
```

@proc hash-table-unfold
(hash-table-unfold stop? mapper successor seed comparator arg ...) → hash-table

Returns a newly allocated hash table filled by repeatedly applying *mapper* to a seed until *stop?* holds.

The loop starts with *seed*. If `(stop? seed)` is true, the table is returned.
Otherwise `(mapper seed)` returns two values, a key and a value, which are added to
the table, and the loop continues with `(successor seed)`. *comparator* and *args*
are the same as for [[make-hash-table]].

```scheme
(define squares
  (hash-table-unfold (lambda (i) (> i 5))
                     (lambda (i) (values i (* i i)))
                     (lambda (i) (+ i 1))
                     1
                     (make-default-comparator)))
(hash-table-ref squares 4)               ;=> 16
(hash-table-size squares)                ;=> 5
```

@proc alist->hash-table
(alist->hash-table alist comparator arg ...) → hash-table
(alist->hash-table alist equiv) → hash-table
(alist->hash-table alist equiv hash arg ...) → hash-table

Returns a newly allocated hash table containing the associations of *alist*.

The car of each element is a key and its cdr is the value. The *equiv*/*hash* forms
are deprecated, as they are for [[make-hash-table]].

```scheme
(define h (alist->hash-table '((a . 1) (b . 2)) (make-default-comparator)))
(hash-table-ref h 'a)                    ;=> 1
(hash-table-ref h 'b)                    ;=> 2
```

Earlier associations take precedence over later ones with the same key:

```scheme skip=chibi
(hash-table-ref (alist->hash-table '((a . 1) (a . 2)) (make-default-comparator)) 'a)  ;=> 1
```

> **Portability:** chibi keeps the last association instead (`2` above).

see: hash-table->alist

## Predicates

@proc hash-table?
(hash-table? obj) → boolean

Returns `#t` if *obj* is a hash table.

```scheme
(hash-table? (make-hash-table (make-default-comparator)))  ;=> #t
(hash-table? '((a . 1)))                 ;=> #f
```

@proc hash-table-contains?
(hash-table-contains? hash-table key) → boolean

Returns `#t` if *hash-table* has an association for *key*.

Unlike [[hash-table-ref/default]], this can tell a key stored with the value `#f`
apart from a missing key.

```scheme
(define h (hash-table (make-default-comparator) 'a #f))
(hash-table-contains? h 'a)              ;=> #t
(hash-table-contains? h 'b)              ;=> #f
```

@proc hash-table-exists?
(hash-table-exists? hash-table key) → boolean
deprecated: Use [[hash-table-contains?]]; this is the SRFI 69 name.

Returns `#t` if *hash-table* has an association for *key*.

It is identical to [[hash-table-contains?]].

```scheme
(hash-table-exists? (hash-table (make-default-comparator) 'a 1) 'a)  ;=> #t
```

@proc hash-table-empty?
(hash-table-empty? hash-table) → boolean

Returns `#t` if *hash-table* has no associations.

```scheme
(hash-table-empty? (make-hash-table (make-default-comparator)))  ;=> #t
(hash-table-empty? (hash-table (make-default-comparator) 'a 1))  ;=> #f
```

@proc hash-table=?
(hash-table=? value-comparator hash-table1 hash-table2) → boolean

Returns `#t` if both tables have the same keys and the values for each key are equal under *value-comparator*.

Keys are compared with the equality predicate that the two tables share, and values
with the equality predicate of *value-comparator*. It is an error if the tables
have different comparators.

```scheme
(define dc (make-default-comparator))
(define a (hash-table dc 'x 1 'y 2))
(hash-table=? dc a (hash-table dc 'y 2 'x 1))       ;=> #t
(hash-table=? dc a (hash-table dc 'x 1 'y 3))       ;=> #f
(hash-table=? dc a (hash-table dc 'x 1))            ;=> #f
(hash-table=? dc a (hash-table dc 'x 1.0 'y 2.0))   ;=> #t
```

The last line holds because the default comparator compares numbers with `=`.

@proc hash-table-mutable?
(hash-table-mutable? hash-table) → boolean

Returns `#t` if *hash-table* is mutable.

Tables from [[make-hash-table]], [[alist->hash-table]], [[hash-table-unfold]] and
[[hash-table-empty-copy]] are mutable. [[hash-table-copy]] without a true second
argument returns an immutable table if the implementation supports them.

```scheme
(define h (make-hash-table (make-default-comparator)))
(hash-table-mutable? h)                       ;=> #t
(hash-table-mutable? (hash-table-copy h #t))  ;=> #t
(hash-table-mutable? (hash-table-copy h))     ;=> #f
```

## Lookup

@proc hash-table-ref
(hash-table-ref hash-table key) → obj
(hash-table-ref hash-table key failure) → obj
(hash-table-ref hash-table key failure success) → obj

Returns the value for *key*, passed through *success* if given, or calls the thunk *failure* if *key* is absent.

When *key* is present, the result is `(success value)` if *success* is given and
the value itself otherwise. When *key* is absent, the result is `(failure)`, and if
*failure* is not given it is an error, which chibi signals. Because *success* and
*failure* handle the two cases, a single lookup is enough and you do not need a
sentinel value. SRFI 69 has no *success* argument.

```scheme
(define h (hash-table (make-default-comparator) 'a 1))
(hash-table-ref h 'a)                                      ;=> 1
(hash-table-ref h 'b (lambda () 'none))                    ;=> none
(hash-table-ref h 'a (lambda () 'none) (lambda (v) (* v 10)))  ;=> 10
(hash-table-ref h 'b (lambda () 'none) (lambda (v) (* v 10)))  ;=> none
(hash-table-ref h 'b)                                      ;=> error
```

see: hash-table-ref/default, hash-table-intern!

@proc hash-table-ref/default
(hash-table-ref/default hash-table key default) → obj

Returns the value for *key*, or *default* if there is none.

This is equivalent to `(hash-table-ref hash-table key (lambda () default))`. A
stored value equal to *default* cannot be told apart from a missing key, so use
[[hash-table-contains?]] when that matters.

```scheme
(define h (hash-table (make-default-comparator) 'a #f))
(hash-table-ref/default h 'a 'none)      ;=> #f
(hash-table-ref/default h 'b 'none)      ;=> none
```

## Updating

It is an error to call any procedure in this group on an immutable table, or to
add a key that fails the comparator's type test.

@proc hash-table-set!
(hash-table-set! hash-table key value ...) → unspecified

Associates each *key* with the *value* that follows it, left to right, replacing existing associations.

Arguments alternate between keys and values. If a key is repeated in one call, it
ends up with its last value. With no key/value arguments, nothing happens.

```scheme
(define h (make-hash-table (make-default-comparator)))
(hash-table-set! h 'a 1 'b 2 'a 3)
(hash-table-ref h 'a)                    ;=> 3
(hash-table-size h)                      ;=> 2
(hash-table-set! h)
(hash-table-size h)                      ;=> 2
```

see: hash-table-update!, hash-table-intern!

@proc hash-table-delete!
(hash-table-delete! hash-table key ...) → k

Removes the associations for each *key* and returns the number of keys that were present.

Keys that are not in the table are ignored.

```scheme
(define h (alist->hash-table '((a . 1) (b . 2)) (make-default-comparator)))
(hash-table-delete! h 'a 'zzz)
(hash-table-contains? h 'a)              ;=> #f
(hash-table-size h)                      ;=> 1
```

The following example shows the count that the SRFI specifies:

```scheme skip=chibi
(define h (alist->hash-table '((a . 1) (b . 2) (c . 3)) (make-default-comparator)))
(hash-table-delete! h 'a 'b 'zzz)        ;=> 2
```

> **Portability:** chibi returns an unspecified value instead of the count.
> If you need the count, compare [[hash-table-size]] before and after the call.

see: hash-table-clear!, hash-table-pop!, hash-table-prune!

@proc hash-table-intern!
(hash-table-intern! hash-table key failure) → obj

Returns the value for *key*, first storing the result of calling the thunk *failure* if *key* is absent.

*failure* is called at most once per key, which makes this procedure a natural
basis for memoisation.

```scheme
(define cache (make-hash-table (make-default-comparator)))
(define calls 0)
(define (slow-square n)
  (hash-table-intern! cache n (lambda () (set! calls (+ calls 1)) (* n n))))
(slow-square 4)                          ;=> 16
(slow-square 4)                          ;=> 16
calls                                    ;=> 1
```

@proc hash-table-update!
(hash-table-update! hash-table key updater) → unspecified
(hash-table-update! hash-table key updater failure) → unspecified
(hash-table-update! hash-table key updater failure success) → unspecified

Replaces the value for *key* with `(updater v)`, where *v* is obtained as by [[hash-table-ref]].

This is equivalent to
`(hash-table-set! t key (updater (hash-table-ref t key failure success)))`. It is
an error if *key* is absent and *failure* is not given.

```scheme
(define h (alist->hash-table '((n . 1)) (make-default-comparator)))
(hash-table-update! h 'n (lambda (v) (+ v 1)))
(hash-table-ref h 'n)                    ;=> 2
(hash-table-update! h 'm (lambda (v) (+ v 1)) (lambda () 0))
(hash-table-ref h 'm)                    ;=> 1
(hash-table-update! h 'n (lambda (v) (+ v 1)) (lambda () 0) (lambda (v) (* v 10)))
(hash-table-ref h 'n)                    ;=> 21
```

see: hash-table-update!/default

@proc hash-table-update!/default
(hash-table-update!/default hash-table key updater default) → unspecified

Replaces the value for *key* with `(updater v)`, where *v* is the current value or *default* if absent.

```scheme
(define counts (make-hash-table (make-default-comparator)))
(for-each (lambda (w) (hash-table-update!/default counts w (lambda (n) (+ n 1)) 0))
          '(a b a c a))
(hash-table-ref counts 'a)               ;=> 3
(hash-table-ref counts 'b)               ;=> 1
```

@proc hash-table-pop!
(hash-table-pop! hash-table) → key value

Removes an arbitrary association and returns its key and value as two values.

Which association is chosen is unspecified. It is an error if *hash-table* is
empty.

```scheme
(define h (alist->hash-table '((only . 1)) (make-default-comparator)))
(hash-table-pop! h)                      ;=> (values only 1)
(hash-table-empty? h)                    ;=> #t
```

@proc hash-table-clear!
(hash-table-clear! hash-table) → unspecified

Removes every association from *hash-table*.

```scheme
(define h (alist->hash-table '((a . 1) (b . 2)) (make-default-comparator)))
(hash-table-clear! h)
(hash-table-size h)                      ;=> 0
```

## Whole table

@proc hash-table-size
(hash-table-size hash-table) → k

Returns the number of associations in *hash-table*.

```scheme
(hash-table-size (hash-table (make-default-comparator) 'a 1 'b 2))  ;=> 2
(hash-table-size (make-hash-table (make-default-comparator)))      ;=> 0
```

@proc hash-table-keys
(hash-table-keys hash-table) → list

Returns a newly allocated list of the keys, in unspecified order.

```scheme import=(srfi_132)
(define h (hash-table (make-default-comparator) 3 'c 1 'a 2 'b))
(list-sort < (hash-table-keys h))        ;=> (1 2 3)
(hash-table-keys (make-hash-table (make-default-comparator)))  ;=> ()
```

see: hash-table-entries

@proc hash-table-values
(hash-table-values hash-table) → list

Returns a newly allocated list of the values, in unspecified order.

The order need not match [[hash-table-keys]], so if you need corresponding lists,
use [[hash-table-entries]].

```scheme
(define h (hash-table (make-default-comparator) 'a 1 'b 2))
(apply + (hash-table-values h))          ;=> 3
```

@proc hash-table-entries
(hash-table-entries hash-table) → keys values

Returns two newly allocated lists, the keys and the values, in corresponding order.

```scheme
(define h (hash-table (make-default-comparator) 'a 1))
(hash-table-entries h)                   ;=> (values (a) (1))
(call-with-values (lambda () (hash-table-entries h))
  (lambda (ks vs) (map cons ks vs)))     ;=> ((a . 1))
```

@proc hash-table-find
(hash-table-find proc hash-table failure) → obj

Returns the first true result of `(proc key value)` over the associations, or the result of calling the thunk *failure*.

The associations are visited in an unspecified order, so when several of them
satisfy *proc*, it is unspecified which result is returned. Unlike
[[hash-table-ref]], this procedure takes the procedure first, then the table, then
the thunk.

```scheme
(define h (hash-table (make-default-comparator) 1 'one 2 'two 3 'three))
(hash-table-find (lambda (k v) (and (even? k) v)) h (lambda () 'none))  ;=> two
(hash-table-find (lambda (k v) (> k 10)) h (lambda () 'none))           ;=> none
```

@proc hash-table-count
(hash-table-count pred hash-table) → k

Returns the number of associations for which `(pred key value)` is true.

```scheme
(define h (hash-table (make-default-comparator) 1 'a 2 'b 3 'c))
(hash-table-count (lambda (k v) (odd? k)) h)  ;=> 2
(hash-table-count (lambda (k v) #t) h)        ;=> 3
```

## Mapping and folding

@proc hash-table-map
(hash-table-map proc comparator hash-table) → hash-table

Returns a newly allocated hash table, using *comparator*, with the same keys and each value replaced by `(proc value)`.

*proc* receives only the value. If *comparator* considers several original keys
equal, one of their associations is chosen arbitrarily.

```scheme
(define h (hash-table (make-default-comparator) 'a 1 'b 2))
(define h10 (hash-table-map (lambda (v) (* v 10)) (make-default-comparator) h))
(hash-table-ref h10 'b)                  ;=> 20
(hash-table-ref h 'b)                    ;=> 2
```

see: hash-table-map!, hash-table-map->list

@proc hash-table-for-each
(hash-table-for-each proc hash-table) → unspecified

Calls `(proc key value)` for every association, in unspecified order.

The procedure comes first, as in [[for-each]], while SRFI 69's [[hash-table-walk]]
takes the table first.

```scheme
(define h (hash-table (make-default-comparator) 'a 1 'b 2 'c 3))
(define total 0)
(hash-table-for-each (lambda (k v) (set! total (+ total v))) h)
total                                    ;=> 6
```

@proc hash-table-walk
(hash-table-walk hash-table proc) → unspecified
deprecated: Use [[hash-table-for-each]], which takes the procedure first.

Calls `(proc key value)` for every association, in unspecified order.

This is the SRFI 69 name, and it takes its arguments in the SRFI 69 order.

```scheme
(define n 0)
(hash-table-walk (hash-table (make-default-comparator) 'a 1) (lambda (k v) (set! n v)))
n                                        ;=> 1
```

@proc hash-table-map!
(hash-table-map! proc hash-table) → unspecified

Replaces the value of every association with `(proc key value)`.

The keys are unchanged, and the table is modified in place.

```scheme
(define h (alist->hash-table '((1 . 10) (2 . 20)) (make-default-comparator)))
(hash-table-map! (lambda (k v) (+ k v)) h)
(hash-table-ref h 1)                     ;=> 11
(hash-table-ref h 2)                     ;=> 22
```

@proc hash-table-map->list
(hash-table-map->list proc hash-table) → list

Returns a newly allocated list of `(proc key value)` for every association, in unspecified order.

```scheme import=(srfi_132)
(define h (hash-table (make-default-comparator) 1 'a 2 'b))
(list-sort < (hash-table-map->list (lambda (k v) (* k 10)) h))  ;=> (10 20)
(hash-table-map->list cons (hash-table (make-default-comparator) 'k 'v))  ;=> ((k . v))
```

@proc hash-table-fold
(hash-table-fold kons knil hash-table) → obj
(hash-table-fold hash-table kons knil) → obj

Calls `(kons key value acc)` for every association, threading the accumulator from *knil*, and returns the result.

The order is unspecified, and for an empty table the result is *knil*. The
table-first form uses the SRFI 69 argument order and is deprecated.
Implementations tell the two forms apart by checking which argument is a hash table.

```scheme
(define h (hash-table (make-default-comparator) 'a 1 'b 2 'c 3))
(hash-table-fold (lambda (k v acc) (+ v acc)) 0 h)        ;=> 6
(hash-table-fold h (lambda (k v acc) (+ v acc)) 0)        ;=> 6
(hash-table-fold (lambda (k v acc) (cons k acc)) '()
                 (make-hash-table (make-default-comparator)))  ;=> ()
```

@proc hash-table-prune!
(hash-table-prune! proc hash-table) → unspecified

Removes every association for which `(proc key value)` is true.

This is the safe way to delete associations while iterating over a table.

```scheme
(define h (alist->hash-table '((1 . a) (2 . b) (3 . c) (4 . d)) (make-default-comparator)))
(hash-table-prune! (lambda (k v) (even? k)) h)
(hash-table-size h)                      ;=> 2
(hash-table-contains? h 2)               ;=> #f
```

## Copying and conversion

@proc hash-table-copy
(hash-table-copy hash-table) → hash-table
(hash-table-copy hash-table mutable?) → hash-table

Returns a newly allocated hash table with the same comparator and associations as *hash-table*.

The copy is shallow. If *mutable?* is true the copy is mutable, and otherwise it is
immutable if the implementation supports immutable tables. In SRFI 69 the
one-argument copy is mutable, so code ported from SRFI 69 that mutates its copies
must pass `#t`.

```scheme
(define a (hash-table (make-default-comparator) 'k 1))
(define b (hash-table-copy a #t))
(hash-table-set! b 'k 2)
(hash-table-ref a 'k)                    ;=> 1
(hash-table-ref b 'k)                    ;=> 2
(hash-table-mutable? (hash-table-copy a))  ;=> #f
```

@proc hash-table-empty-copy
(hash-table-empty-copy hash-table) → hash-table

Returns a newly allocated, mutable, empty hash table with the same comparator as *hash-table*.

```scheme
(define a (hash-table (make-default-comparator) 'k 1))
(define e (hash-table-empty-copy a))
(hash-table-empty? e)                    ;=> #t
(hash-table-mutable? e)                  ;=> #t
```

@proc hash-table->alist
(hash-table->alist hash-table) → alist

Returns a newly allocated association list of the associations, in unspecified order.

```scheme
(hash-table->alist (hash-table (make-default-comparator) 'a 1))  ;=> ((a . 1))
(hash-table->alist (make-hash-table (make-default-comparator)))  ;=> ()
```

## Hash tables as sets

Each procedure in this group modifies and returns *hash-table1* and leaves
*hash-table2* unchanged. Keys are compared with the equality predicate that the
two tables share.

@proc hash-table-union!
(hash-table-union! hash-table1 hash-table2) → hash-table

Adds to *hash-table1* the associations of *hash-table2* whose keys it lacks, and returns *hash-table1*.

For keys present in both, the value from *hash-table1* is kept.

```scheme
(define dc (make-default-comparator))
(define a (hash-table-copy (hash-table dc 'x 1 'y 2) #t))
(hash-table-union! a (hash-table dc 'y 20 'z 30))
(hash-table-ref a 'y)                    ;=> 2
(hash-table-ref a 'z)                    ;=> 30
(hash-table-size a)                      ;=> 3
```

@proc hash-table-merge!
(hash-table-merge! hash-table1 hash-table2) → hash-table
deprecated: Use [[hash-table-union!]]; this is the SRFI 69 name.

Adds to *hash-table1* the associations of *hash-table2* whose keys it lacks, and returns *hash-table1*.

It is identical to [[hash-table-union!]]. SRFI 69 implementations disagree on which
value is kept for a key present in both tables, but under SRFI 125 it is the value
in *hash-table1*.

```scheme
(define dc (make-default-comparator))
(define a (make-hash-table dc))
(hash-table-set! a 'x 1)
(hash-table-ref (hash-table-merge! a (hash-table dc 'x 2)) 'x)  ;=> 1
```

@proc hash-table-intersection!
(hash-table-intersection! hash-table1 hash-table2) → hash-table

Removes from *hash-table1* every association whose key is not in *hash-table2*, and returns *hash-table1*.

Values in *hash-table2* are ignored.

```scheme
(define dc (make-default-comparator))
(define a (alist->hash-table '((x . 1) (y . 2)) dc))
(hash-table->alist (hash-table-intersection! a (hash-table dc 'y 0)))  ;=> ((y . 2))
```

@proc hash-table-difference!
(hash-table-difference! hash-table1 hash-table2) → hash-table

Removes from *hash-table1* every association whose key is in *hash-table2*, and returns *hash-table1*.

```scheme
(define dc (make-default-comparator))
(define a (alist->hash-table '((x . 1) (y . 2)) dc))
(hash-table->alist (hash-table-difference! a (hash-table dc 'y 0)))  ;=> ((x . 1))
```

@proc hash-table-xor!
(hash-table-xor! hash-table1 hash-table2) → hash-table

Leaves in *hash-table1* the associations whose keys occur in exactly one of the two tables, and returns *hash-table1*.

Keys that occur only in *hash-table1* keep their values, and keys that occur only
in *hash-table2* are added with their values from that table. Keys that occur in
both tables are removed.

```scheme
(define dc (make-default-comparator))
(define a (alist->hash-table '((x . 1) (y . 2)) dc))
(hash-table-xor! a (hash-table dc 'y 20 'z 30))
(hash-table-contains? a 'y)              ;=> #f
(hash-table-ref a 'x)                    ;=> 1
(hash-table-ref a 'z)                    ;=> 30
```

## Deprecated hash functions and reflection

These procedures exist for SRFI 69 compatibility. New code should take hash
functions from [[srfi-128:]] comparators instead.

@proc hash
(hash obj) → k
(hash obj arg) → k
deprecated: Use [[srfi-128:default-hash]].

Returns a hash value for *obj* that is acceptable for [[equal?]].

It is the same as [[srfi-128:default-hash]], except that it accepts an optional
second argument, which it should ignore.

```scheme
(= (hash (list 1 "a")) (hash (list 1 "a")))  ;=> #t
```

@proc string-hash
(string-hash string) → k
(string-hash string arg) → k
deprecated: Use the `string-hash` of [[srfi-128:]] with a comparator.

Returns a hash value for *string* that is acceptable for [[string=?]].

It accepts an optional second argument, which it should ignore.

```scheme
(= (string-hash "abc") (string-hash (string #\a #\b #\c)))  ;=> #t
```

@proc string-ci-hash
(string-ci-hash string) → k
(string-ci-hash string arg) → k
deprecated: Use the `string-ci-hash` of [[srfi-128:]] with a comparator.

Returns a hash value for *string* that ignores case, acceptable for [[string-ci=?]].

```scheme
(= (string-ci-hash "Hello") (string-ci-hash "hELLO"))  ;=> #t
```

@proc hash-by-identity
(hash-by-identity obj) → k
(hash-by-identity obj arg) → k
deprecated: Use [[srfi-128:make-eq-comparator]].

Returns a hash value for *obj* that is acceptable for [[eq?]].

If the implementation replaces the hash function of `eq?` tables with its own, it
is an error to call this procedure at all.

```scheme
(define p (list 1))
(= (hash-by-identity p) (hash-by-identity p))  ;=> #t
```

@proc hash-table-equivalence-function
(hash-table-equivalence-function hash-table) → procedure
deprecated: Keep the comparator used to create the table instead.

Returns the equality predicate of *hash-table*.

```scheme
(define h (make-hash-table (make-default-comparator)))
((hash-table-equivalence-function h) "a" "a")  ;=> #t
```

@proc hash-table-hash-function
(hash-table-hash-function hash-table) → procedure or #f
deprecated: Keep the comparator used to create the table instead.

Returns the hash function of *hash-table*, or `#f` if the implementation replaced it with its own.

Returning `#f` is the one incompatibility with SRFI 69, which requires a procedure.

```scheme
(define h (make-hash-table (make-default-comparator)))
(let ((f (hash-table-hash-function h)))
  (or (not f) (exact-integer? (f 'x))))  ;=> #t
```
