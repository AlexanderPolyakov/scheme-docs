---
title: Equivalence and Booleans
summary: eq?, eqv? and equal?, truth values, not, boolean? and boolean=?.
group: Data types
order: 1
lib: (scheme base)
spec: [R7RS §6.1, §6.3](https://small.r7rs.org/attachment/r7rs.pdf)
---

Scheme has three general equivalence predicates, and each one is coarser than
the one before it. If `(eq? a b)` is true then so is `(eqv? a b)`, and if
`(eqv? a b)` is true then so is `(equal? a b)`.

| predicate | compares | typical cost |
|---|---|---|
| [[eq?]] | object identity | O(1), a pointer comparison |
| [[eqv?]] | identity, plus value for numbers and characters | O(1) except bignums |
| [[equal?]] | structure of pairs, vectors, strings and bytevectors, recursively | O(size) |

```scheme
(eq? 'a 'a)                    ;=> #t
(eqv? 1.5 1.5)                 ;=> #t
(eqv? "abc" "abc")             ;=> #f
(equal? "abc" "abc")           ;=> #t
(equal? 2 2.0)                 ;=> #f
```

None of them compares an exact number and an inexact number by numeric value.
When you know the type, use [[numbers:=]] for numbers, [[string=?]] for strings
and [[char=?]] for characters.

## Truth values

`#t` and `#f` are the booleans, also written `#true` and `#false`. Conditionals
([[if]], [[cond]], [[and]], [[or]], [[when]], [[unless]], [[do]]) treat `#f` as false
and every other value as true, including `0`, `""`, `'()` and `#()`. Scheme has
no separate nil value, and `'()` and `#f` are different objects.

```scheme
(if 0 'true 'false)            ;=> true
(if '() 'true 'false)          ;=> true
(if "" 'true 'false)           ;=> true
(eq? #false #f)                ;=> #t
```

Predicates return `#t` or `#f`. Many other procedures, such as [[memv]],
[[assoc]] and [[string->number]], return `#f` to mean "not found" and a useful
value otherwise.

## Unspecified cases

Some comparisons are deliberately left unspecified so that implementations are
free to choose their own representations. These include [[eq?]] on numbers and
characters, and [[eqv?]] on empty strings, vectors and bytevectors and on
procedures that would behave identically. Literal constants may share storage,
so `(eq? '(a) '(a))` is also unspecified. Code that depends on these results is
not portable, and the examples below mark them as unspecified.

## Equivalence

@proc eqv?
(eqv? obj1 obj2) → boolean

Returns `#t` if *obj1* and *obj2* are the same object, or are numbers or characters with the same value.

`eqv?` returns `#t` in the following cases:

- Both arguments are `#t`, or both are `#f`.
- Both are symbols and they are [[symbol=?]].
- Both are exact numbers and they are numerically [[numbers:=]].
- Both are inexact numbers, they are numerically `=`, and no finite sequence of
  arithmetic operations can tell them apart. This is why `0.0` and `-0.0` differ.
- Both are characters and they are [[char=?]].
- Both are the empty list.
- Both are pairs, vectors, bytevectors, strings or records that occupy the same
  locations in the store.
- Both are procedures created by the same evaluation of a [[lambda]] expression.

It returns `#f` when the arguments have different types, differ in exactness,
are different numbers or characters, or are distinct allocated objects. The
result is unspecified for empty strings, vectors and bytevectors, for two NaNs,
and for distinct procedures that would behave identically.

```scheme
(eqv? 'a 'a)                   ;=> #t
(eqv? 100000000000000000000 100000000000000000000)  ;=> #t
(eqv? 2/3 2/3)                 ;=> #t
(eqv? 2 2.0)                   ;=> #f
(eqv? 0.0 -0.0)                ;=> #f
(eqv? #\x #\x)                 ;=> #t
(eqv? '() '())                 ;=> #t
(eqv? (cons 1 2) (cons 1 2))   ;=> #f
(eqv? (string #\a) (string #\a)) ;=> #f
(eqv? #f '())                  ;=> #f
```

```scheme
(let ((p (lambda (x) x)))
  (eqv? p p))                  ;=> #t
(eqv? (lambda () 1) (lambda () 2))  ;=> #f
```

```scheme no-test
(eqv? "" "")                   ; unspecified
(eqv? (vector) (vector))       ; unspecified
(eqv? +nan.0 +nan.0)           ; unspecified
(eqv? (lambda (x) x) (lambda (y) y))  ; unspecified
```

`eqv?` is the comparison used by [[memv]], [[assv]] and [[case]].

see: eq?, equal?, =

@proc eq?
(eq? obj1 obj2) → boolean

Returns `#t` if *obj1* and *obj2* are the same object.

`eq?` gives the same result as [[eqv?]] on symbols, booleans, the empty list,
pairs, records, procedures and non-empty strings, vectors and bytevectors. On
numbers and characters the result is unspecified. Implementations typically
compare pointers, so small integers and characters are `eq?` while bignums and
floats are not. Use `eq?` for symbols and object identity, and use [[eqv?]]
whenever numbers or characters may appear.

```scheme
(eq? 'a 'a)                    ;=> #t
(eq? (string->symbol "abc") 'abc)  ;=> #t
(eq? '() '())                  ;=> #t
(eq? car car)                  ;=> #t
(eq? (list 'a) (list 'a))      ;=> #f
(let ((x '(a)))
  (eq? x x))                   ;=> #t
```

```scheme no-test
(eq? 2 2)                      ; unspecified (#t in Guile and Chibi)
(eq? (expt 2 70) (expt 2 70))  ; unspecified (#f in Guile and Chibi)
(eq? 1.5 1.5)                  ; unspecified
(eq? #\a #\a)                  ; unspecified
(eq? '(a) '(a))                ; unspecified: literals may be shared
(eq? "" "")                    ; unspecified
```

`eq?` is the comparison used by [[memq]] and [[assq]].

see: eqv?, equal?

@proc equal?
(equal? obj1 obj2) → boolean

Returns `#t` if *obj1* and *obj2* have the same structure and contents.

Pairs and vectors are compared element by element with `equal?`, strings with
[[string=?]] (case-sensitive), and bytevectors with byte equality. Every other
type, including numbers, characters, symbols, records and procedures, is
compared with [[eqv?]]. A list is never `equal?` to a vector, even one with the
same elements.

`equal?` must terminate on circular structures. Two cyclic lists are `equal?` if
their infinite unfoldings are `equal?`.

```scheme
(equal? 'a 'a)                 ;=> #t
(equal? '(a) '(a))             ;=> #t
(equal? '(a (b) c) '(a (b) c)) ;=> #t
(equal? "abc" "abc")           ;=> #t
(equal? "abc" "ABC")           ;=> #f
(equal? (make-vector 3 'a) (make-vector 3 'a))  ;=> #t
(equal? #u8(1 2) (bytevector 1 2))  ;=> #t
(equal? (list 1 2) (vector 1 2))    ;=> #f
(equal? 2 2.0)                 ;=> #f
(equal? 0.0 -0.0)              ;=> #f
```

```scheme skip=guile
(define x (list 1))
(set-cdr! x x)
(define y (list 1 1))
(set-cdr! (cdr y) y)
(equal? x y)                   ;=> #t
```

```scheme no-test
(equal? (lambda (x) x) (lambda (y) y))  ; unspecified
(equal? +nan.0 +nan.0)                  ; unspecified
```

> **Portability:** Guile 3.0's `equal?` does not detect cycles, so it loops
> forever on circular lists and vectors. Chibi follows R7RS.

see: eqv?, eq?, member, assoc

## Booleans

@proc not
(not obj) → boolean

Returns `#t` if *obj* is `#f`, and `#f` otherwise.

Every value other than `#f` counts as true, so `not` of `'()`, `0` or `""` is `#f`.

```scheme
(not #f)                       ;=> #t
(not #t)                       ;=> #f
(not 3)                        ;=> #f
(not '())                      ;=> #f
(not (list 3))                 ;=> #f
(not 'nil)                     ;=> #f
```

@proc boolean?
(boolean? obj) → boolean

Returns `#t` if *obj* is `#t` or `#f`.

```scheme
(boolean? #f)                  ;=> #t
(boolean? #true)               ;=> #t
(boolean? 0)                   ;=> #f
(boolean? '())                 ;=> #f
```

see: boolean=?

@proc boolean=?
(boolean=? boolean1 boolean2 boolean3 ...) → boolean

Returns `#t` if all arguments are booleans and are all `#t` or all `#f`.

`boolean=?` takes two or more arguments. It is an error if any argument is not
a boolean, and both Guile and Chibi raise an exception in that case.

```scheme
(boolean=? #t #t)              ;=> #t
(boolean=? #f #f #f)           ;=> #t
(boolean=? #t #f)              ;=> #f
(boolean=? #t #t #f)           ;=> #f
(boolean=? 1 1)                ;=> error
```

see: eq?, not
