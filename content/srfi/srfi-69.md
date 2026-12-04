---
title: SRFI 69: Basic Hash Tables
summary: Mutable hash tables keyed by an equivalence predicate and a hash function; superseded by SRFI 125.
group: Data
order: 6
lib: (srfi 69)
spec: [SRFI 69](https://srfi.schemers.org/srfi-69/srfi-69.html)
imports: (srfi 69)
links: srfi-125, srfi-128
---

SRFI 69 provides mutable hash tables that map keys to values in amortised O(1)
time. R7RS-small has no hash tables, and lookup in an association list
([[assoc]]) takes O(n) time. SRFI 69 is final and available in Guile and chibi.

[[srfi-125:]] supersedes SRFI 69. It keeps every SRFI 69 name, some of them as
deprecated synonyms, and it takes [[srfi-128:]] comparators and adds set
operations, `find`, `count`, `prune!` and immutable copies. Where SRFI 125 is
available (as in chibi), it is the better choice, but code that must also run on
Guile needs SRFI 69. The two libraries export overlapping names, so they must not
be imported together.

```scheme
(define h (make-hash-table))
(hash-table-set! h "apple" 3)
(hash-table-set! h "pear" 5)
(hash-table-ref/default h "apple" 0)      ;=> 3
(hash-table-ref/default h "plum" 0)       ;=> 0
(hash-table-size h)                       ;=> 2
```

## Equivalence and hash functions

A table is created with an equivalence predicate, which defaults to [[equal?]],
and a hash function. The two must agree, which means that if `(same? a b)` is
true then `(= (hash a) (hash b))` must be true as well. If the hash function
distinguishes keys that the predicate considers equal, lookups miss those keys.
When the hash function is omitted, the table picks one for [[eq?]], [[eqv?]],
[[equal?]], [[string=?]] and [[string-ci=?]]. For any other predicate, you must
supply the hash function.

The predicate decides what counts as the same key. A string is not [[eqv?]] to a
copy of it with the same contents, so an `eqv?` table does not find a string key
by its contents.

```scheme
(define t (make-hash-table eqv?))
(define k (string #\a))
(hash-table-set! t k 1)
(hash-table-ref/default t k 'missing)            ;=> 1
(hash-table-ref/default t (string #\a) 'missing) ;=> missing
```

If a key is mutated after insertion in a way that changes its hash, the state of
the table is unspecified.

## Iteration order

[[hash-table-keys]], [[hash-table-values]], [[hash-table->alist]],
[[hash-table-walk]] and [[hash-table-fold]] visit associations in an unspecified
order that can change after any insertion. The lists of keys and values are not
guaranteed to correspond position by position, so if you need both, use
[[hash-table->alist]] or [[hash-table-fold]]. If the order matters, sort the
result.

## Weak tables and other options

[[make-hash-table]] and [[alist->hash-table]] accept extra implementation-specific
arguments after the hash function. SRFI 69 does not cover weak keys or values,
initial sizes or thread safety. Guile accepts `#:weak`, and chibi ignores extra
arguments, so code that relies on them is not portable.

> **Implementation:** chibi's `(srfi 69)` also exports `hash-table-cell`, an
> internal procedure that is not part of the SRFI.

## Differences from SRFI 125

| SRFI 69 | SRFI 125 |
|---|---|
| `(make-hash-table equiv hash)` | `(make-hash-table comparator)` (the SRFI 69 form is deprecated) |
| `(hash-table-ref t key failure)` | adds an optional *success* procedure |
| `hash-table-exists?` | `hash-table-contains?` (the old name is deprecated) |
| `(hash-table-set! t key value)` | accepts any number of key/value pairs |
| `(hash-table-delete! t key)` | accepts several keys and returns the number deleted |
| `(hash-table-walk t proc)` | `(hash-table-for-each proc t)` (`walk` is deprecated) |
| `(hash-table-fold t kons knil)` | `(hash-table-fold kons knil t)` (the table-first order is deprecated) |
| `hash-table-merge!` | `hash-table-union!` (the old name is deprecated) |
| `(hash-table-copy t)` returns a mutable table | returns an immutable table unless `(hash-table-copy t #t)` |
| `hash`, `string-hash`, `string-ci-hash`, `hash-by-identity` | deprecated in favour of [[srfi-128:]] hash functions |

The remaining names (`hash-table?`, `hash-table-ref/default`, `hash-table-update!`,
`hash-table-update!/default`, `hash-table-size`, `hash-table-keys`,
`hash-table-values`, `hash-table->alist`, `alist->hash-table`) are the same in
both libraries.

## Constructors

@proc make-hash-table
(make-hash-table) → hash-table
(make-hash-table equiv) → hash-table
(make-hash-table equiv hash arg ...) → hash-table

Returns a newly allocated, empty hash table that compares keys with *equiv* and hashes them with *hash*.

*equiv* defaults to [[equal?]]. *hash* defaults to a function acceptable for
*equiv* when *equiv* is [[eq?]], [[eqv?]], [[equal?]], [[string=?]] or
[[string-ci=?]], and for any other predicate it must be given. The meaning of
further *args* is implementation-specific.

```scheme
(define h (make-hash-table string-ci=? string-ci-hash))
(hash-table-set! h "Key" 1)
(hash-table-ref/default h "KEY" #f)      ;=> 1
(hash-table-size h)                      ;=> 1
```

A custom predicate needs a matching hash function, which must also accept the
optional *bound*. In the following example keys are compared by absolute value,
so the hash function ignores the sign.

```scheme
(define (abs= a b) (= (abs a) (abs b)))
(define t (make-hash-table abs= (lambda (n . bound) (apply hash (abs n) bound))))
(hash-table-set! t -3 'x)
(hash-table-ref/default t 3 #f)          ;=> x
```

The SRFI allows you to omit the hash function for [[string-ci=?]].

```scheme skip=chibi
(define h (make-hash-table string-ci=?))
(hash-table-set! h "Key" 1)
(hash-table-ref/default h "KEY" #f)      ;=> 1
```

> **Portability:** When no hash function is given, chibi pairs `string-ci=?` with
> the case-sensitive [[hash]], so lookups with a key in different case miss. For
> portable code, pass [[string-ci-hash]] explicitly.

see: alist->hash-table, hash-table-copy

@proc alist->hash-table
(alist->hash-table alist) → hash-table
(alist->hash-table alist equiv) → hash-table
(alist->hash-table alist equiv hash arg ...) → hash-table

Returns a newly allocated hash table containing the associations of *alist*.

The car of each element is a key and the cdr is its value (the cadr is not used).
*equiv*, *hash* and *args* are as for [[make-hash-table]].

```scheme
(define h (alist->hash-table '((a . 1) (b . 2)) eq?))
(hash-table-ref h 'b)                    ;=> 2
(hash-table-ref h 'a)                    ;=> 1
(hash-table-size (alist->hash-table '()))  ;=> 0
```

When a key occurs more than once, the table keeps the first association.

```scheme skip=chibi
(hash-table-ref (alist->hash-table '((a . 1) (a . 2))) 'a)  ;=> 1
```

> **Portability:** chibi keeps the last association instead (`2` above), so for
> portable code, remove duplicates from *alist* before converting it.

see: hash-table->alist

@proc hash-table?
(hash-table? obj) → boolean

Returns `#t` if *obj* is a hash table.

```scheme
(hash-table? (make-hash-table))          ;=> #t
(hash-table? '((a . 1)))                 ;=> #f
(hash-table? (vector))                   ;=> #f
```

## Lookup

@proc hash-table-ref
(hash-table-ref hash-table key) → obj
(hash-table-ref hash-table key failure) → obj

Returns the value associated with *key*, or the result of calling the thunk *failure* if there is none.

If *failure* is not given, a missing key signals an error. *failure* is called
with no arguments, and only when the key is absent, so it can compute an
expensive default, raise a specific condition, or escape. When the default is a
constant, [[hash-table-ref/default]] is simpler.

```scheme
(define h (alist->hash-table '((a . 1))))
(hash-table-ref h 'a)                          ;=> 1
(hash-table-ref h 'z (lambda () 'none))        ;=> none
(hash-table-ref h 'z)                          ;=> error
(hash-table-ref h 'a (lambda () (error "unused")))  ;=> 1
```

> **Portability:** SRFI 69 defines only the *failure* argument. [[srfi-125:hash-table-ref]]
> adds a fourth argument, *success*, which is applied to the value that was found.
> chibi applies it, but Guile ignores it and returns the value unchanged.

see: hash-table-ref/default, hash-table-exists?

@proc hash-table-ref/default
(hash-table-ref/default hash-table key default) → obj

Returns the value associated with *key*, or *default* if there is none.

This is equivalent to `(hash-table-ref hash-table key (lambda () default))`.
*default* is evaluated before the call, whether or not it is used. A stored value
equal to *default* cannot be distinguished from a missing key, so if the
difference matters, use [[hash-table-exists?]].

```scheme
(define h (alist->hash-table '((a . #f))))
(hash-table-ref/default h 'a 'none)      ;=> #f
(hash-table-ref/default h 'b 'none)      ;=> none
(hash-table-ref/default h 'a #f)         ;=> #f
(hash-table-exists? h 'a)                ;=> #t
```

@proc hash-table-exists?
(hash-table-exists? hash-table key) → boolean

Returns `#t` if *hash-table* has an association for *key*.

SRFI 125 renames this procedure to [[srfi-125:hash-table-contains?]] and keeps
this name as a deprecated synonym.

```scheme
(define h (alist->hash-table '((a . #f))))
(hash-table-exists? h 'a)                ;=> #t
(hash-table-exists? h 'b)                ;=> #f
```

## Updating

@proc hash-table-set!
(hash-table-set! hash-table key value) → unspecified

Associates *value* with *key*, replacing any existing association.

If the key is already present, it is unspecified which of the two equivalent key
objects the table keeps.

```scheme
(define h (make-hash-table))
(hash-table-set! h 'a 1)
(hash-table-set! h 'a 2)
(hash-table-ref h 'a)                    ;=> 2
(hash-table-size h)                      ;=> 1
```

see: hash-table-update!

@proc hash-table-delete!
(hash-table-delete! hash-table key) → unspecified

Removes the association for *key*, if any.

It is not an error to delete a key that is not present.

```scheme
(define h (alist->hash-table '((a . 1) (b . 2))))
(hash-table-delete! h 'a)
(hash-table-exists? h 'a)                ;=> #f
(hash-table-delete! h 'zzz)
(hash-table-size h)                      ;=> 1
```

@proc hash-table-update!
(hash-table-update! hash-table key proc) → unspecified
(hash-table-update! hash-table key proc failure) → unspecified

Replaces the value for *key* with the result of applying *proc* to it.

This is equivalent to `(hash-table-set! t key (proc (hash-table-ref t key failure)))`,
but it may look the key up only once. When *key* is absent, *proc* is applied to
the result of the thunk *failure*, and if *failure* is not given, an error is
signalled.

```scheme
(define h (alist->hash-table '((hits . 1))))
(hash-table-update! h 'hits (lambda (n) (+ n 1)))
(hash-table-ref h 'hits)                 ;=> 2
(hash-table-update! h 'misses (lambda (n) (+ n 1)) (lambda () 0))
(hash-table-ref h 'misses)               ;=> 1
(hash-table-update! h 'other (lambda (n) (+ n 1)))  ;=> error
```

It is an error for *proc* to modify *hash-table*.

see: hash-table-update!/default

@proc hash-table-update!/default
(hash-table-update!/default hash-table key proc default) → unspecified

Replaces the value for *key* with `(proc value)`, using *default* as the value when *key* is absent.

This is equivalent to `(hash-table-update! t key proc (lambda () default))`. It is
the usual way to count or group values, as the following examples show.

```scheme
(define counts (make-hash-table))
(for-each (lambda (w) (hash-table-update!/default counts w (lambda (n) (+ n 1)) 0))
          '(a b a c a))
(hash-table-ref counts 'a)               ;=> 3
(hash-table-ref counts 'c)               ;=> 1
```

```scheme
(define groups (make-hash-table))
(for-each (lambda (n) (hash-table-update!/default groups (even? n) (lambda (l) (cons n l)) '()))
          '(1 2 3 4 5))
(hash-table-ref groups #t)               ;=> (4 2)
(hash-table-ref groups #f)               ;=> (5 3 1)
```

## Whole table

@proc hash-table-size
(hash-table-size hash-table) → k

Returns the number of associations in *hash-table*.

This procedure runs in constant time.

```scheme
(hash-table-size (make-hash-table))                 ;=> 0
(hash-table-size (alist->hash-table '((a . 1) (b . 2))))  ;=> 2
```

@proc hash-table-keys
(hash-table-keys hash-table) → list

Returns a newly allocated list of the keys of *hash-table*, in unspecified order.

```scheme
(hash-table-keys (alist->hash-table '((a . 1))))    ;=> (a)
(hash-table-keys (make-hash-table))                 ;=> ()
(length (hash-table-keys (alist->hash-table '((a . 1) (b . 2)))))  ;=> 2
```

see: hash-table-values, hash-table->alist

@proc hash-table-values
(hash-table-values hash-table) → list

Returns a newly allocated list of the values of *hash-table*, in unspecified order.

The order need not match the order of [[hash-table-keys]], so to get keys and
values together, use [[hash-table->alist]].

```scheme
(hash-table-values (alist->hash-table '((a . 1))))  ;=> (1)
(apply + (hash-table-values (alist->hash-table '((a . 1) (b . 2)))))  ;=> 3
```

@proc hash-table->alist
(hash-table->alist hash-table) → alist

Returns a newly allocated association list of the associations in *hash-table*, in unspecified order.

`(alist->hash-table (hash-table->alist t) (hash-table-equivalence-function t)
(hash-table-hash-function t))` produces a table with the same associations as *t*.

```scheme
(hash-table->alist (alist->hash-table '((a . 1))))  ;=> ((a . 1))
(hash-table->alist (make-hash-table))               ;=> ()
(length (hash-table->alist (alist->hash-table '((a . 1) (b . 2)))))  ;=> 2
```

@proc hash-table-walk
(hash-table-walk hash-table proc) → unspecified

Calls `(proc key value)` for every association, in unspecified order.

The results of *proc* are discarded. It is an error for *proc* to add or remove
associations. SRFI 125 deprecates this procedure in favour of
[[srfi-125:hash-table-for-each]], which takes the procedure first.

```scheme
(define h (alist->hash-table '((a . 1) (b . 2) (c . 3))))
(define total 0)
(hash-table-walk h (lambda (k v) (set! total (+ total v))))
total                                    ;=> 6
```

see: hash-table-fold

@proc hash-table-fold
(hash-table-fold hash-table kons knil) → obj

Calls `(kons key value acc)` for every association, threading the accumulator from *knil*, and returns the final accumulator.

The order is unspecified, so *kons* should not depend on it, or the result should
be sorted. For an empty table, the result is *knil*. SRFI 125 takes the arguments as
`(hash-table-fold kons knil hash-table)` and keeps this order only as a deprecated
form.

```scheme
(define h (alist->hash-table '((a . 1) (b . 2) (c . 3))))
(hash-table-fold h (lambda (k v acc) (+ v acc)) 0)          ;=> 6
(hash-table-fold h (lambda (k v acc) (if (odd? v) (+ acc 1) acc)) 0)  ;=> 2
(hash-table-fold (make-hash-table) (lambda (k v acc) 'never) 'empty)  ;=> empty
```

@proc hash-table-copy
(hash-table-copy hash-table) → hash-table

Returns a newly allocated hash table with the same equivalence predicate, hash function and associations as *hash-table*.

The copy is shallow, so the keys and values are shared, but the two tables can be
modified independently. The SRFI 125 version returns an immutable table unless it
is given a second argument `#t`.

```scheme
(define a (alist->hash-table '((k . 1))))
(define b (hash-table-copy a))
(hash-table-set! b 'k 2)
(hash-table-ref a 'k)                    ;=> 1
(hash-table-ref b 'k)                    ;=> 2
```

@proc hash-table-merge!
(hash-table-merge! hash-table1 hash-table2) → hash-table

Adds the associations of *hash-table2* to *hash-table1* and returns *hash-table1*.

*hash-table2* is not modified. Both tables should use the same equivalence
predicate.

```scheme
(define a (alist->hash-table '((x . 1)) eq?))
(define b (alist->hash-table '((y . 2)) eq?))
(eq? (hash-table-merge! a b) a)          ;=> #t
(hash-table-size a)                      ;=> 2
(hash-table-ref a 'y)                    ;=> 2
```

> **Portability:** For keys present in both tables, Guile stores the value from
> *hash-table2*, while chibi keeps the value from *hash-table1*, which is what
> SRFI 125 specifies for [[srfi-125:hash-table-union!]]. Portable code should not
> rely on either behaviour.

## Reflection

@proc hash-table-equivalence-function
(hash-table-equivalence-function hash-table) → procedure

Returns the equivalence predicate used for the keys of *hash-table*.

```scheme
(define h (make-hash-table string=? string-hash))
(eq? (hash-table-equivalence-function h) string=?)       ;=> #t
((hash-table-equivalence-function (make-hash-table)) '(1) '(1))  ;=> #t
```

@proc hash-table-hash-function
(hash-table-hash-function hash-table) → procedure

Returns the hash function used for the keys of *hash-table*.

```scheme
(define h (make-hash-table string=? string-hash))
(eq? (hash-table-hash-function h) string-hash)           ;=> #t
(< ((hash-table-hash-function (make-hash-table)) "a" 100) 100)  ;=> #t
```

> **Portability:** The default hash function returned by Guile requires the
> *bound* argument, so calling it with one argument is an error.

## Hash functions

A hash function takes an object and an optional exact positive *bound* and returns
an exact integer in `[0, bound)`. Without *bound* the range is
implementation-defined and large. Hash values can differ between implementations
and between runs of a program, so they should not be stored.

@proc hash
(hash obj) → k
(hash obj bound) → k

Returns a hash value for *obj* that is acceptable for [[equal?]].

Objects that are `equal?` have the same hash value, so lists and strings with
equal structure produce the same value.

```scheme
(= (hash (list 1 "a")) (hash (list 1 "a")))  ;=> #t
(< (hash 'symbol 10) 10)                      ;=> #t
(exact-integer? (hash 3.5))                   ;=> #t
```

see: hash-by-identity

@proc string-hash
(string-hash string) → k
(string-hash string bound) → k

Returns a hash value for *string* that is acceptable for [[string=?]].

It is an error if *string* is not a string. [[srfi-128:string-hash]] has the same
name but takes no *bound*.

```scheme
(= (string-hash "abc") (string-hash (string #\a #\b #\c)))  ;=> #t
(< (string-hash "abc" 7) 7)              ;=> #t
(string-hash 'abc)                       ;=> error
```

@proc string-ci-hash
(string-ci-hash string) → k
(string-ci-hash string bound) → k

Returns a hash value for *string* that ignores case, acceptable for [[string-ci=?]].

```scheme
(= (string-ci-hash "Hello") (string-ci-hash "hELLO"))  ;=> #t
(< (string-ci-hash "Hello" 16) 16)       ;=> #t
```

@proc hash-by-identity
(hash-by-identity obj) → k
(hash-by-identity obj bound) → k

Returns a hash value for *obj* that is acceptable for [[eq?]].

It is usually faster than [[hash]] because it does not traverse *obj*, but two
distinct objects with equal contents may have different hash values. It should
be used only with `eq?` tables.

```scheme
(define p (list 1 2))
(= (hash-by-identity p) (hash-by-identity p))  ;=> #t
(< (hash-by-identity 'a 10) 10)                ;=> #t
```
