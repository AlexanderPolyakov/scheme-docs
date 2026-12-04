---
title: Vectors
summary: Fixed-length, heterogeneous, zero-indexed arrays with O(1) access.
group: Data types
order: 8
lib: (scheme base)
spec: [R7RS §6.8](https://small.r7rs.org/attachment/r7rs.pdf)
---

A *vector* is a fixed-length sequence of arbitrary objects, indexed by exact
nonnegative integers starting from 0. Access and update are O(1). A vector cannot
grow or shrink, so to "add" an element you have to allocate a new vector. Vectors
are written `#(obj ...)` and are self-evaluating, so the quote in `'#(1 2)` is
optional.

```scheme
#(1 "two" #\3)          ;=> #(1 "two" #\3)
(vector-ref #(a b c) 1) ;=> b
(vector? '(a b))        ;=> #f
```

Ranges follow the same convention as in the string procedures. *start* defaults
to 0 and *end* to the length of the vector, and the range is half-open,
`[start, end)`. It is an error if `0 ≤ start ≤ end ≤ length` does not hold or if
an index is not an exact integer.

## Literal constants

Vector literals are constants, and it is an error to mutate them. If you need a
vector that you will modify later, build it with [[vector]], [[make-vector]] or
[[vector-copy]].

```scheme no-test
(define v #(1 2 3))
(vector-set! v 0 'x)    ; error: v is a literal constant
(define w (vector 1 2 3))
(vector-set! w 0 'x)    ; fine
```

## Equality

[[equal?]] compares vectors element by element, while [[eqv?]] and [[eq?]] compare identity.
Whether two empty vectors are `eqv?` is unspecified.

```scheme
(equal? #(1 (2)) (vector 1 (list 2)))  ;=> #t
(eqv? (vector 1) (vector 1))           ;=> #f
```

For growable sequences, searching, sorting and folds, see [[srfi-133:]], which is
preferred, and [[srfi-43:]]. For vectors of raw bytes, use [[bytevectors:]].

## Constructors

@proc vector
(vector obj ...) → vector

Returns a newly allocated vector whose elements are the arguments.

```scheme
(vector 'a 'b 'c)       ;=> #(a b c)
(vector)                ;=> #()
(vector 1 (vector 2))   ;=> #(1 #(2))
```

see: make-vector, list->vector

@proc make-vector
(make-vector k) → vector
(make-vector k fill) → vector

Returns a newly allocated vector of *k* elements.

If *fill* is given, every element is *fill*. Otherwise the contents are unspecified.
The same *fill* object is stored in every slot without being copied, so a mutable
fill is shared by all of them, as the second example shows.

```scheme
(make-vector 3 0)       ;=> #(0 0 0)
(make-vector 0 'x)      ;=> #()
(vector-length (make-vector 2))  ;=> 2
(make-vector -1)        ;=> error
```

```scheme
(define grid (make-vector 2 (vector 0 0)))
(vector-set! (vector-ref grid 0) 0 'x)
grid                    ;=> #(#(x 0) #(x 0))
```

To build a vector of distinct rows, use a loop or [[vector-map]]:

```scheme
(vector-map (lambda (i) (make-vector 2 0)) (vector 0 1))  ;=> #(#(0 0) #(0 0))
```

## Predicates and access

@proc vector?
(vector? obj) → boolean

Returns `#t` if *obj* is a vector.

Vectors are disjoint from lists, strings and bytevectors.

```scheme
(vector? #(1 2))        ;=> #t
(vector? #())           ;=> #t
(vector? '(1 2))        ;=> #f
(vector? #u8(1 2))      ;=> #f
```

@proc vector-length
(vector-length vector) → k

Returns the number of elements in *vector*.

This operation is O(1).

```scheme
(vector-length #(a b c))  ;=> 3
(vector-length #())       ;=> 0
```

@proc vector-ref
(vector-ref vector k) → obj

Returns element *k* of *vector*, counting from zero.

It is an error if *k* is not an exact integer less than the length of *vector*.

```scheme
(vector-ref #(1 1 2 3 5 8 13 21) 5)  ;=> 8
(vector-ref #(a b) 2)                ;=> error
(vector-ref #(a b) 1.0)              ;=> error
```

@proc vector-set!
(vector-set! vector k obj) → unspecified

Stores *obj* in element *k* of *vector*.

It is an error if *k* is out of range or if *vector* is a literal constant.

```scheme
(let ((v (vector 0 '(2 2 2 2) "Anna")))
  (vector-set! v 1 '("Sue" "Sue"))
  v)                    ;=> #(0 ("Sue" "Sue") "Anna")
(vector-set! (vector 1) 1 'x)  ;=> error
```

see: vector-fill!, vector-copy!

## Copying

@proc vector-copy
(vector-copy vector) → vector
(vector-copy vector start) → vector
(vector-copy vector start end) → vector

Returns a newly allocated copy of the elements of *vector* between *start* and *end*.

The copy is shallow, so its elements are shared with the original. You can use
`vector-copy` to get a mutable vector from a literal.

```scheme
(define a #(1 8 2 8))
(define b (vector-copy a))
(vector-set! b 0 3)
b                       ;=> #(3 8 2 8)
a                       ;=> #(1 8 2 8)
(vector-copy a 1 3)     ;=> #(8 2)
(vector-copy a 4)       ;=> #()
(vector-copy a 3 1)     ;=> error
```

see: vector-copy!, vector-append

@proc vector-copy!
(vector-copy! to at from) → unspecified
(vector-copy! to at from start) → unspecified
(vector-copy! to at from start end) → unspecified

Copies the elements of *from* between *start* and *end* into *to*, starting at index *at*.

The copy is correct when *to* and *from* are the same vector and the ranges
overlap, in either direction. It is an error if *at* is out of range or if
`(- end start)` elements do not fit in *to* from *at*.

```scheme
(define v (vector 1 2 3 4 5))
(vector-copy! v 1 #(a b))
v                       ;=> #(1 a b 4 5)
(define w (vector 1 2 3 4 5))
(vector-copy! w 1 w 0 3)
w                       ;=> #(1 1 2 3 5)
(vector-copy! (vector 1 2) 1 #(a b c))  ;=> error
```

Like `memcpy`, and unlike [[vector-copy]], this procedure takes the destination first.

@proc vector-append
(vector-append vector ...) → vector

Returns a newly allocated vector of the elements of all the arguments, in order.

With no arguments `vector-append` returns an empty vector. Every argument is
copied, even when there is only one.

```scheme
(vector-append #(a b c) #(d e f))  ;=> #(a b c d e f)
(vector-append #(1) #() #(2 3))    ;=> #(1 2 3)
(vector-append)                    ;=> #()
```

@proc vector-fill!
(vector-fill! vector fill) → unspecified
(vector-fill! vector fill start) → unspecified
(vector-fill! vector fill start end) → unspecified

Stores *fill* in the elements of *vector* between *start* and *end*.

```scheme
(define v (vector 1 2 3 4))
(vector-fill! v 'x 1 3)
v                       ;=> #(1 x x 4)
(vector-fill! v 0)
v                       ;=> #(0 0 0 0)
```

## Conversion

@proc vector->list
(vector->list vector) → list
(vector->list vector start) → list
(vector->list vector start end) → list

Returns a newly allocated list of the elements of *vector* between *start* and *end*.

```scheme
(vector->list #(dah dah didah))      ;=> (dah dah didah)
(vector->list #(dah dah didah) 1)    ;=> (dah didah)
(vector->list #(dah dah didah) 1 2)  ;=> (dah)
(vector->list #(a b) 2)              ;=> ()
```

see: list->vector

@proc list->vector
(list->vector list) → vector

Returns a newly allocated vector of the elements of *list*.

It is an error if *list* is not a proper list.

```scheme
(list->vector '(dididit dah))  ;=> #(dididit dah)
(list->vector '())             ;=> #()
(list->vector '(1 . 2))        ;=> error
```

@proc vector->string
(vector->string vector) → string
(vector->string vector start) → string
(vector->string vector start end) → string

Returns a newly allocated string of the characters of *vector* between *start* and *end*.

It is an error if any element in the range is not a character.

```scheme
(vector->string #(#\1 #\2 #\3))      ;=> "123"
(vector->string #(#\a #\b #\c) 1)    ;=> "bc"
(vector->string #(1 2))              ;=> error
```

see: string->vector, list->string

@proc string->vector
(string->vector string) → vector
(string->vector string start) → vector
(string->vector string start end) → vector

Returns a newly allocated vector of the characters of *string* between *start* and *end*.

```scheme
(string->vector "ABC")       ;=> #(#\A #\B #\C)
(string->vector "abc" 1)     ;=> #(#\b #\c)
(string->vector "")          ;=> #()
```

## Iteration

@proc vector-map
(vector-map proc vector1 vector2 ...) → vector

Returns a newly allocated vector of the results of applying *proc* element-wise to the *vector*s.

*proc* takes as many arguments as there are vectors. If the vectors differ in
length, the result is as long as the shortest. The dynamic order in which *proc*
is applied to the elements is unspecified, so use [[vector-for-each]] for side effects.

```scheme
(vector-map cadr #((a b) (d e) (g h)))     ;=> #(b e h)
(vector-map + #(1 2) #(10 20))             ;=> #(11 22)
(vector-map (lambda (x) (* x x)) #())      ;=> #()
```

```scheme skip=chibi
(vector-map + #(1 2 3) #(10 20))           ;=> #(11 22)
```

> **Portability:** chibi-scheme 0.12 raises an error when the vectors differ in
> length instead of stopping at the shortest.

see: map, string-map, vector-for-each

@proc vector-for-each
(vector-for-each proc vector1 vector2 ...) → unspecified

Applies *proc* element-wise to the *vector*s, in order from index 0, for its side effects.

If the vectors differ in length, iteration stops at the end of the shortest.
The return value is unspecified.

```scheme
(let ((v (make-vector 5)))
  (vector-for-each (lambda (i) (vector-set! v i (* i i)))
                   #(0 1 2 3 4))
  v)                    ;=> #(0 1 4 9 16)
```

```scheme
(let ((acc '()))
  (vector-for-each (lambda (x y) (set! acc (cons (+ x y) acc)))
                   #(1 2 3) #(10 20))
  acc)                  ;=> (22 11)
```

see: for-each, string-for-each, vector-map
