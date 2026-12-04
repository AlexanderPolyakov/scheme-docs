---
title: SRFI 128: Comparators
summary: Comparator objects bundling a type test, equality, ordering and hash function; generic =? and <?.
group: Data
order: 9
lib: (srfi 128)
spec: [SRFI 128](https://srfi.schemers.org/srfi-128/srfi-128.html)
imports: (srfi 128)
links: srfi-125
---

A *comparator* is an object of a disjoint type that bundles four procedures for one
kind of value:

| Part | Called as | Returns |
|---|---|---|
| type test | `(test obj)` | `#t` if *obj* can be passed to the other three |
| equality | `(equal a b)` | `#t` if *a* and *b* are the same in this comparator's sense |
| ordering | `(less a b)` | `#t` if *a* strictly precedes *b* in a total order |
| hash | `(hash obj)` | an exact non-negative integer |

Data structures take one comparator instead of separate predicates.
[[srfi-125:]] hash tables use its equality predicate and hash function,
[[srfi-113:]] sets and bags use the type test as well, and ordered structures use
the equality and ordering predicates. The generic predicates [[=?]] and [[<?]]
compare any values that the comparator accepts. SRFI 128 is final, and of the two
test implementations only chibi provides it.

```scheme
(define ci (make-comparator string? string-ci=? string-ci<? string-ci-hash))
(=? ci "Apple" "APPLE")                  ;=> #t
(<? ci "apple" "Banana")                 ;=> #t
(comparator-test-type ci 'apple)         ;=> #f
```

## Contract

The procedures must be pure and consistent with one another. Equality must be
reflexive, symmetric and transitive. Ordering must be irreflexive, antisymmetric
and transitive, and false whenever equality is true. The hash function must return
the same value for objects that are equal under the comparator (the converse need
not hold), and must not depend on memory addresses if the collector moves objects.
None of this is checked, so if a comparator violates the contract, the structures
that use it silently produce wrong results.

The other three procedures are called only on objects that pass the type test, and
passing other objects to them is an error. [[=?]] and [[<?]] do not check the type
first.

## Limitations

Comparators built by this SRFI do not handle circular structure or NaNs, except
those from [[make-eq-comparator]], [[make-eqv-comparator]] and
[[make-equal-comparator]].

## SRFI 128 hash functions and SRFI 125

[[string-hash]] and [[string-ci-hash]] in this library take one argument, but
SRFI 69 and SRFI 125 define procedures with the same names that accept an optional
second argument. chibi exports the same procedures from all three libraries. In
other implementations you have to import one set with `except` or `prefix`. A hash
function written for SRFI 128 that should also work with SRFI 69 tables should
accept and ignore a second argument.

## Predicates

@proc comparator?
(comparator? obj) → boolean

Returns `#t` if *obj* is a comparator.

```scheme
(comparator? (make-default-comparator))  ;=> #t
(comparator? string<?)                   ;=> #f
```

@proc comparator-ordered?
(comparator-ordered? comparator) → boolean

Returns `#t` if *comparator* has an ordering predicate.

The result is `#f` only for comparators made by [[make-comparator]] with `#f` as
the ordering.

```scheme
(comparator-ordered? (make-default-comparator))                      ;=> #t
(comparator-ordered? (make-comparator symbol? eq? #f symbol-hash))   ;=> #f
```

@proc comparator-hashable?
(comparator-hashable? comparator) → boolean

Returns `#t` if *comparator* has a hash function.

The result is `#f` only for comparators made by [[make-comparator]] with `#f` as
the hash function, and a hash table cannot use such a comparator for its keys.

```scheme
(comparator-hashable? (make-default-comparator))                     ;=> #t
(comparator-hashable? (make-comparator real? = < #f))                ;=> #f
```

## Constructors

Constructors may return a cached comparator rather than a new one. Comparators are
immutable, so the only way to observe this is with [[eq?]].

@proc make-comparator
(make-comparator type-test equality ordering hash) → comparator

Returns a comparator bundling the four given procedures.

*ordering* or *hash* may be `#f`. In that case the comparator reports
[[comparator-ordered?]] or [[comparator-hashable?]] as `#f`, and calling the missing
procedure signals an error. No consistency checks are made.

```scheme
(define real-cmp (make-comparator real? = < (lambda (x) (exact (floor (abs x))))))
(<? real-cmp 1 2.5)                      ;=> #t
(=? real-cmp 2 2.0)                      ;=> #t
(comparator-hash real-cmp -3.7)          ;=> 3
```

```scheme
(define sym (make-comparator symbol? eq? #f symbol-hash))
(=? sym 'a 'a)                           ;=> #t
(<? sym 'a 'b)                           ;=> error
```

The following example defines a comparator for a record type, ordered by its `major` field and then by its `minor` field:

```scheme
(define-record-type version (make-version major minor) version?
  (major version-major) (minor version-minor))
(define version-cmp
  (make-comparator version?
                   (lambda (a b) (and (= (version-major a) (version-major b))
                                      (= (version-minor a) (version-minor b))))
                   (lambda (a b) (or (< (version-major a) (version-major b))
                                     (and (= (version-major a) (version-major b))
                                          (< (version-minor a) (version-minor b)))))
                   (lambda (v) (+ (* 1000 (version-major v)) (version-minor v)))))
(<? version-cmp (make-version 1 9) (make-version 1 10))  ;=> #t
(=? version-cmp (make-version 2 0) (make-version 2 0))   ;=> #t
```

see: make-pair-comparator, comparator-register-default!

@proc make-pair-comparator
(make-pair-comparator car-comparator cdr-comparator) → comparator

Returns a comparator for pairs that compares cars with *car-comparator*, then cdrs with *cdr-comparator*.

The type test requires a pair whose car and cdr pass the respective type tests.
The ordering is lexicographic, which means the cars are compared first and the
cdrs only when the cars are equal. The hash combines both hashes.

```scheme
(define real-cmp (make-comparator real? = < number-hash))
(define str-cmp (make-comparator string? string=? string<? string-hash))
(define pc (make-pair-comparator real-cmp str-cmp))
(<? pc '(1 . "z") '(2 . "a"))            ;=> #t
(<? pc '(1 . "a") '(1 . "b"))            ;=> #t
(comparator-test-type pc '(1 . x))       ;=> #f
```

@proc make-list-comparator
(make-list-comparator element-comparator type-test empty? head tail) → comparator

Returns a comparator for sequences, compared lexicographically by elements, traversed with *empty?*, *head* and *tail*.

The type test requires that *type-test* is true and that every element passes the
type test of *element-comparator*. The empty sequence precedes every non-empty one.
Otherwise the heads are compared and, if they are equal, the tails are compared
recursively. This works for any sequence type that has list-like accessors.

```scheme
(define lc (make-list-comparator (make-comparator real? = < number-hash)
                                 list? null? car cdr))
(<? lc '(1 2) '(1 2 0))                  ;=> #t
(<? lc '(2) '(1 5))                      ;=> #f
(<? lc '() '(0))                         ;=> #t
(comparator-test-type lc '(1 a))         ;=> #f
```

see: make-vector-comparator

@proc make-vector-comparator
(make-vector-comparator element-comparator type-test length ref) → comparator

Returns a comparator for indexed sequences that orders by length first, then element by element.

A shorter sequence always precedes a longer one whatever its elements are, so this
is not lexicographic order. Sequences of equal length are compared element by
element with *element-comparator*. Given suitable *length* and *ref* procedures,
this works for any indexed type.

```scheme
(define vc (make-vector-comparator (make-comparator real? = < number-hash)
                                   vector? vector-length vector-ref))
(<? vc #(9) #(1 2))                      ;=> #t
(<? vc #(1 2) #(1 3))                    ;=> #t
(=? vc #(1 2) #(1.0 2.0))                ;=> #t
```

For example, this builds a comparator for bytevectors:

```scheme
(define bc (make-vector-comparator (make-comparator exact-integer? = < number-hash)
                                   bytevector? bytevector-length bytevector-u8-ref))
(<? bc (bytevector 1 2) (bytevector 1 3))  ;=> #t
(=? bc (bytevector 1 2) (bytevector 1 2))  ;=> #t
```

@proc make-eq-comparator
(make-eq-comparator) → comparator
(make-eqv-comparator) → comparator
(make-equal-comparator) → comparator
alias: make-eqv-comparator, make-equal-comparator

Returns a comparator whose equality is [[eq?]], [[eqv?]] or [[equal?]] and whose type test accepts any object.

The hash function is [[default-hash]]. The ordering is implementation-defined and
may signal an error, so these comparators are meant for equality and hashing, as
with hash table keys, rather than for sorting. They accept circular structure and
NaNs, although for `make-equal-comparator` this holds only if [[equal?]] accepts
them.

```scheme
(=? (make-eq-comparator) 'a 'a)                      ;=> #t
(=? (make-eq-comparator) (string #\a) (string #\a))  ;=> #f
(=? (make-eqv-comparator) 2.0 2.0)                   ;=> #t
(=? (make-equal-comparator) (list 1 "a") (list 1 "a"))  ;=> #t
(comparator-test-type (make-eq-comparator) 'anything)   ;=> #t
```

## Hash functions

@proc string-hash
(string-hash string) → k
(string-ci-hash string) → k
(char-hash char) → k
(char-ci-hash char) → k
(symbol-hash symbol) → k
(number-hash number) → k
(boolean-hash boolean) → k
alias: string-ci-hash, char-hash, char-ci-hash, symbol-hash, number-hash, boolean-hash

Returns a hash value for an object of the named type, suitable as the hash function of a comparator.

The `-ci` variants ignore case, and each procedure returns an exact non-negative
integer. The values are not stable across implementations or runs (see
[[hash-salt]]), so they should not be persisted. [[number-hash]] is acceptable for
[[=]], so `1` and `1.0` have the same hash.

```scheme
(= (string-hash "abc") (string-hash (string #\a #\b #\c)))  ;=> #t
(= (string-ci-hash "AbC") (string-ci-hash "abc"))           ;=> #t
(= (char-ci-hash #\A) (char-ci-hash #\a))                   ;=> #t
(exact-integer? (symbol-hash 'a))                           ;=> #t
(exact-integer? (boolean-hash #f))                          ;=> #t
```

@syntax hash-bound
(hash-bound) → k

Expands to a positive exact integer that hash functions should keep their results below.

Hash functions are not required to honour it. The value is implementation-defined,
and chibi uses the largest fixnum. `hash-bound` is defined as syntax so that an
implementation can provide it as a constant, a variable or a parameter.

```scheme
(exact-integer? (hash-bound))            ;=> #t
(positive? (hash-bound))                 ;=> #t
```

@syntax hash-salt
(hash-salt) → k

Expands to a non-negative exact integer, less than `(hash-bound)`, for hash functions to mix into their results.

Salting defends hash tables against inputs crafted to collide. The value should
differ between runs of a program, which means that hash values are not
reproducible. chibi takes the salt from the `CHIBI_HASH_SALT` environment variable
when it is set and otherwise chooses it at random.

```scheme
(< (hash-salt) (hash-bound))             ;=> #t
(define (point-hash p)
  (modulo (+ (hash-salt) (* 31 (car p)) (cdr p)) (hash-bound)))
(exact-integer? (point-hash '(3 . 4)))   ;=> #t
```

## Default comparator

@proc make-default-comparator
(make-default-comparator) → comparator

Returns a comparator that accepts any value and orders values of different types consistently.

The type test accepts every object. Within each type, the comparator uses the
natural order:

- booleans: `#f` before `#t`
- characters: [[char=?]] and [[char<?]]
- strings: [[string=?]] and [[string<?]]
- real numbers: [[=]] and [[<]], so `1` equals `1.0`
- non-real numbers: by real part, then imaginary part
- symbols: an implementation-defined total order
- pairs: as [[make-pair-comparator]] with default comparators, so proper lists
  are ordered lexicographically, and `'()` precedes every pair
- vectors and bytevectors: as [[make-vector-comparator]], length first
- types registered with [[comparator-register-default!]]: by that comparator

Values of different types are ordered by type in a way that is
implementation-defined but consistent. The hash function is [[default-hash]]. The
default comparator is useful for ad-hoc keys and for sorting mixed data, but it is
slower than a type-specific comparator.

```scheme
(define dc (make-default-comparator))
(<? dc #f #t)                            ;=> #t
(<? dc 1/2 0.75)                         ;=> #t
(=? dc 1 1.0)                            ;=> #t
(<? dc "B" "a")                          ;=> #t
(<? dc '() '(1))                         ;=> #t
(<? dc #(9) #(1 2))                      ;=> #t
(=? dc '(1 "a" #(2)) (list 1 "a" (vector 2)))  ;=> #t
```

Lists are ordered element by element, as with [[make-pair-comparator]]:

```scheme skip=chibi
(define dc (make-default-comparator))
(<? dc '(1 2) '(1 3))                    ;=> #t
(<? dc '(1) '(0 9))                      ;=> #f
(<? dc (bytevector 1 2) (bytevector 1 3))  ;=> #t
```

> **Portability:** chibi's default comparator does not follow the SRFI for lists
> and bytevectors. It reports `(1 2)` and `(1 3)` as neither equal nor ordered,
> which breaks the total order, and it orders `(1)` before `(0 9)`. Where the order
> matters, build list comparators with [[make-list-comparator]].

see: default-hash, comparator-register-default!

@proc default-hash
(default-hash obj) → k

Returns a hash value for any object, consistent with the default comparator's equality.

For booleans, characters, strings, symbols and numbers it returns the same value as
the type-specific hash function. Lists, pairs and vectors are hashed by combining
the hashes of their elements.

```scheme
(= (default-hash (list 1 2)) (default-hash (list 1 2)))  ;=> #t
(= (default-hash "abc") (string-hash "abc"))             ;=> #t
(exact-integer? (default-hash (vector 'a "b" #\c)))      ;=> #t
```

@proc comparator-register-default!
(comparator-register-default! comparator) → unspecified

Extends default comparators to values that satisfy the type test of *comparator*.

After the call, default comparators delegate to *comparator* whenever both
arguments pass its type test. The registered comparator may only cover values that
no built-in type or previously registered comparator covers, so it is an error if
its type test accepts booleans, characters, the empty list, pairs, symbols,
bytevectors, numbers, strings or vectors. Because the default comparator is global
state, the SRFI recommends that comparators be registered only by programs and
never by libraries.

```scheme
(define-record-type point (make-point x y) point? (x point-x) (y point-y))
(comparator-register-default!
 (make-comparator point?
                  (lambda (a b) (and (= (point-x a) (point-x b)) (= (point-y a) (point-y b))))
                  (lambda (a b) (< (point-x a) (point-x b)))
                  (lambda (p) (point-x p))))
(define dc (make-default-comparator))
(<? dc (make-point 1 5) (make-point 2 0))  ;=> #t
(=? dc (make-point 1 5) (make-point 1 5))  ;=> #t
```

## Accessors and invokers

@proc comparator-type-test-predicate
(comparator-type-test-predicate comparator) → procedure
(comparator-equality-predicate comparator) → procedure
(comparator-ordering-predicate comparator) → procedure
(comparator-hash-function comparator) → procedure
alias: comparator-equality-predicate, comparator-ordering-predicate, comparator-hash-function

Returns one of the four procedures of *comparator*.

If you call one of these procedures in a loop, extract it once before the loop.
For a comparator made with `#f` as the ordering or hash, the corresponding accessor
returns a procedure that signals an error, or `#f` in chibi.

```scheme
(define c (make-comparator real? = < number-hash))
((comparator-type-test-predicate c) 'x)  ;=> #f
((comparator-equality-predicate c) 2 2.0)  ;=> #t
((comparator-ordering-predicate c) 2 3)  ;=> #t
(exact-integer? ((comparator-hash-function c) 2.5))  ;=> #t
```

@proc comparator-test-type
(comparator-test-type comparator obj) → boolean

Returns the result of applying the type test of *comparator* to *obj*.

```scheme
(define c (make-comparator string? string=? string<? string-hash))
(comparator-test-type c "a")             ;=> #t
(comparator-test-type c #\a)             ;=> #f
```

@proc comparator-check-type
(comparator-check-type comparator obj) → #t

Returns `#t` if *obj* passes the type test of *comparator*; otherwise signals an error.

This is intended for validating arguments at API boundaries.

```scheme
(define c (make-comparator string? string=? string<? string-hash))
(comparator-check-type c "a")            ;=> #t
(comparator-check-type c 'a)             ;=> error
```

@proc comparator-hash
(comparator-hash comparator obj) → k

Returns the result of applying the hash function of *comparator* to *obj*.

It signals an error if *comparator* has no hash function.

```scheme
(define c (make-comparator real? = < (lambda (x) (exact (floor (abs x))))))
(comparator-hash c -3.7)                 ;=> 3
(comparator-hash (make-comparator real? = < #f) 1)  ;=> error
```

## Comparison

@proc =?
(=? comparator obj1 obj2 obj3 ...) → boolean
(<? comparator obj1 obj2 obj3 ...) → boolean
(>? comparator obj1 obj2 obj3 ...) → boolean
(<=? comparator obj1 obj2 obj3 ...) → boolean
(>=? comparator obj1 obj2 obj3 ...) → boolean
alias: <?, >?, <=?, >=?

Returns `#t` if every adjacent pair of objects satisfies the relation under *comparator*.

These are the comparator-generic counterparts of [[=]] and [[<]], and they require
at least two objects. `<?` uses the ordering predicate, and `>?`, `<=?` and `>=?`
are derived from the ordering and equality predicates. The order in which pairs
are compared is unspecified, and type tests are not applied first.

```scheme
(define c (make-comparator real? = < number-hash))
(<? c 1 2 3)                             ;=> #t
(<? c 1 2 2)                             ;=> #f
(<=? c 1 2 2)                            ;=> #t
(>? c 3 2 1)                             ;=> #t
(=? c 1 1.0 1)                           ;=> #t
(<? c 1)                                 ;=> error
```

@syntax comparator-if<=>
(comparator-if<=> comparator expr1 expr2 less equal greater)
(comparator-if<=> expr1 expr2 less equal greater)

Evaluates one of *less*, *equal* or *greater* according to how the values of *expr1* and *expr2* compare.

Only the selected branch is evaluated. Without *comparator*, a default comparator
is used. Because one form branches three ways, a second comparison is not needed.

```scheme
(define c (make-comparator real? = < number-hash))
(comparator-if<=> c 1 2 'less 'same 'more)    ;=> less
(comparator-if<=> c 2 2.0 'less 'same 'more)  ;=> same
(comparator-if<=> "b" "a" 'less 'same 'more)  ;=> more
```

## SRFI 162 additions

chibi's `(srfi 128)` also exports the procedures and predefined comparators of
SRFI 162, a later supplement to SRFI 128. Portable code should import them from
`(srfi 162)`. chibi does not export SRFI 162's `pair-comparator`.

@proc comparator-max
(comparator-max comparator obj1 obj2 ...) → obj
(comparator-min comparator obj1 obj2 ...) → obj
alias: comparator-min
lib: (srfi 162)

Returns the greatest (or least) of the objects under *comparator*.

When several objects are equal under the comparator, which one is returned is
unspecified.

```scheme
(define c (make-comparator real? = < number-hash))
(comparator-max c 3 7 5)                 ;=> 7
(comparator-min c 3 7 5)                 ;=> 3
(comparator-max (make-default-comparator) "b" "a")  ;=> "b"
```

@proc comparator-max-in-list
(comparator-max-in-list comparator list) → obj
(comparator-min-in-list comparator list) → obj
alias: comparator-min-in-list
lib: (srfi 162)

Returns the greatest (or least) element of the non-empty *list* under *comparator*.

It is an error if *list* is empty.

```scheme
(define c (make-comparator string? string=? string<? string-hash))
(comparator-min-in-list c '("pear" "apple" "fig"))  ;=> "apple"
(comparator-max-in-list c '("pear" "apple" "fig"))  ;=> "pear"
```

@const default-comparator
lib: (srfi 162)

A predefined comparator equivalent to the result of [[make-default-comparator]].

```scheme
(<? default-comparator 1 2)              ;=> #t
(=? default-comparator "a" "a")          ;=> #t
```

@const boolean-comparator
alias: real-comparator, char-comparator, char-ci-comparator, string-comparator, string-ci-comparator, list-comparator, vector-comparator
lib: (srfi 162)

Predefined comparators for common types, each with an ordering and a hash function.

- `boolean-comparator` orders `#f` before `#t`.
- `real-comparator` uses [[=]] and [[<]].
- `char-comparator` and `string-comparator` use the `char` and `string` predicates,
  and their `-ci` variants ignore case.
- `list-comparator` and `vector-comparator` are built with [[make-list-comparator]]
  and [[make-vector-comparator]], and they compare elements with
  `default-comparator`.

```scheme
(<? boolean-comparator #f #t)            ;=> #t
(=? real-comparator 1 1.0)               ;=> #t
(=? char-ci-comparator #\a #\A)          ;=> #t
(=? string-ci-comparator "ABC" "abc")    ;=> #t
(<? list-comparator '(1) '(1 2))         ;=> #t
(<? vector-comparator #(9) #(1 2))       ;=> #t
```

@const eq-comparator
alias: eqv-comparator, equal-comparator
lib: (srfi 162)

Predefined comparators equivalent to [[make-eq-comparator]], [[make-eqv-comparator]] and [[make-equal-comparator]].

```scheme
(=? eqv-comparator 1.5 1.5)              ;=> #t
(=? equal-comparator (list 1) (list 1))  ;=> #t
(=? eq-comparator (list 1) (list 1))     ;=> #f
```
