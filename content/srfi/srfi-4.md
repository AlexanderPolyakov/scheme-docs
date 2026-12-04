---
title: SRFI 4: Homogeneous Numeric Vectors
summary: Fixed-width integer and floating-point vectors (u8vector … f64vector) with literal syntax.
group: Data
order: 2
lib: (srfi 4)
spec: [SRFI 4](https://srfi.schemers.org/srfi-4/srfi-4.html)
imports: (srfi 4)
---

SRFI 4 defines ten vector types, each of which stores all of its elements in a
single machine numeric representation. Because the numbers are stored unboxed,
these vectors use less memory than ordinary vectors. They also reject values
that are out of range, and they map directly onto binary I/O and foreign arrays.
The SRFI has been final since 1999. Guile provides it, but chibi does not provide
`(srfi 4)` and offers the same procedures through SRFI 160 instead.

| Tag | Element | Range |
|---|---|---|
| `u8` | exact integer | 0 to 2^8 − 1 |
| `s8` | exact integer | −2^7 to 2^7 − 1 |
| `u16` | exact integer | 0 to 2^16 − 1 |
| `s16` | exact integer | −2^15 to 2^15 − 1 |
| `u32` | exact integer | 0 to 2^32 − 1 |
| `s32` | exact integer | −2^31 to 2^31 − 1 |
| `u64` | exact integer | 0 to 2^64 − 1 |
| `s64` | exact integer | −2^63 to 2^63 − 1 |
| `f32` | inexact real | IEEE single precision |
| `f64` | inexact real | IEEE double precision |

## The family pattern

For each tag *T* there are the same eight procedures, which correspond to the
R7RS vector procedures. They are `make-Tvector`, `Tvector`, `Tvector?`,
`Tvector-length`, `Tvector-ref`, `Tvector-set!`, `Tvector->list` and
`list->Tvector`. Each entry below documents one operation for all ten tags under
its `u8` name. SRFI 4 has no equivalents of `vector-map`, `vector-copy` or
`vector-fill!`.

```scheme
(define v (make-s16vector 3 0))
(s16vector-set! v 0 -300)
(s16vector-ref v 0)          ;=> -300
(s16vector->list v)          ;=> (-300 0 0)
(s16vector? v)               ;=> #t
(u16vector? v)               ;=> #f
```

The ten types are disjoint from each other and from ordinary vectors. It is an
error to store a value of the wrong type or outside the range of the tag, and
Guile signals an error in that case. Values stored in an `f32vector` are rounded
to single precision, so reading one back may not return the value that was
stored.

## Literal syntax

Each type has the external representation `#T(...)`, as in `#u8(1 2 3)`,
`#s16(-1 2)` and `#f64(1.5 -2.0)`, which both the reader and the printer use.
Literals are constants and must be quoted like vector literals. They may appear
inside quasiquote, but they must not contain `unquote`.

```scheme
(s32vector->list '#s32(-1 2))      ;=> (-1 2)
(f64vector-ref '#f64(1.5 -2.0) 1)  ;=> -2.0
(u8vector->list #u8(1 #xff))       ;=> (1 255)
(list 'a '#u16(1 2))               ;=> (a #u16(1 2))
```

`#u8(...)` is also the R7RS bytevector syntax. Whether a `u8vector` is a
bytevector is implementation-dependent. In Guile every SRFI 4 vector is a
bytevector, so [[bytevectors:bytevector-length]] returns the number of bytes
instead of the number of elements.

`#f32(...)` and `#f64(...)` conflict with standard lexical syntax, where `#f32()`
reads as `#f`, `32` and `()`, so an implementation that supports SRFI 4 has to
depart from R7RS in this case.

## Constructors

@proc make-u8vector
(make-u8vector k) → u8vector
(make-u8vector k fill) → u8vector
alias: make-s8vector, make-u16vector, make-s16vector, make-u32vector, make-s32vector, make-u64vector, make-s64vector, make-f32vector, make-f64vector

Returns a newly allocated homogeneous vector of *k* elements, each set to *fill*.

If *fill* is omitted, the contents are unspecified, but every element is a valid
value for the type. It is an error if *fill* is not a valid element. For integer
tags *fill* must be an exact integer within range, and for `f32` and `f64` it
must be an inexact real. Guile also accepts an exact *fill* for float vectors and
converts it.

```scheme
(make-u8vector 3 255)          ;=> #u8(255 255 255)
(make-s8vector 2 -128)         ;=> #s8(-128 -128)
(make-f64vector 2 1.5)         ;=> #f64(1.5 1.5)
(make-u8vector 0)              ;=> #u8()
(u8vector-length (make-u8vector 4))  ;=> 4
(make-u8vector 3 256)          ;=> error
```

see: u8vector, list->u8vector

@proc u8vector
(u8vector n ...) → u8vector
alias: s8vector, u16vector, s16vector, u32vector, s32vector, u64vector, s64vector, f32vector, f64vector

Returns a newly allocated homogeneous vector whose elements are the arguments.

It is an error if an argument is not a valid element for the type.

```scheme
(u8vector 1 2 3)               ;=> #u8(1 2 3)
(s16vector -1 2)               ;=> #s16(-1 2)
(u64vector 18446744073709551615)  ;=> #u64(18446744073709551615)
(f32vector 0.1)                ;=> #f32(0.10000000149011612)
(u8vector)                     ;=> #u8()
(u8vector -1)                  ;=> error
```

## Predicates

@proc u8vector?
(u8vector? obj) → boolean
alias: s8vector?, u16vector?, s16vector?, u32vector?, s32vector?, u64vector?, s64vector?, f32vector?, f64vector?

Returns `#t` if *obj* is a homogeneous vector of the named type.

Each predicate recognizes exactly one tag, and an ordinary vector satisfies none
of them.

```scheme
(u8vector? (u8vector 1 2))     ;=> #t
(s8vector? (u8vector 1 2))     ;=> #f
(f64vector? '#f64(1.0))        ;=> #t
(f32vector? '#f64(1.0))        ;=> #f
(u8vector? (vector 1 2))       ;=> #f
(vector? (u8vector 1 2))       ;=> #f
```

## Accessors

@proc u8vector-length
(u8vector-length u8vector) → k
alias: s8vector-length, u16vector-length, s16vector-length, u32vector-length, s32vector-length, u64vector-length, s64vector-length, f32vector-length, f64vector-length

Returns the number of elements in a homogeneous vector.

The result is a count of elements, whatever the element width is.

```scheme
(u8vector-length #u8(1 2 3))         ;=> 3
(u16vector-length '#u16(1 2 3))      ;=> 3
(f64vector-length (make-f64vector 0)) ;=> 0
```

@proc u8vector-ref
(u8vector-ref u8vector k) → n
alias: s8vector-ref, u16vector-ref, s16vector-ref, u32vector-ref, s32vector-ref, u64vector-ref, s64vector-ref, f32vector-ref, f64vector-ref

Returns element *k* of a homogeneous vector, counting from zero.

For integer tags the result is an exact integer, and for `f32` and `f64` it is an
inexact real. It is an error if *k* is not a valid index.

```scheme
(u8vector-ref #u8(10 20) 1)            ;=> 20
(s8vector-ref '#s8(-5 5) 0)            ;=> -5
(f64vector-ref (f64vector 0.1) 0)      ;=> 0.1
(f32vector-ref (f32vector 0.1) 0)      ;=> 0.10000000149011612
(u8vector-ref #u8(10 20) 2)            ;=> error
```

@proc u8vector-set!
(u8vector-set! u8vector k n) → unspecified
alias: s8vector-set!, u16vector-set!, s16vector-set!, u32vector-set!, s32vector-set!, u64vector-set!, s64vector-set!, f32vector-set!, f64vector-set!

Stores *n* in element *k* of a homogeneous vector.

It is an error if *k* is out of range or *n* is not a valid element. Integer
values are never wrapped or truncated, so storing 300 in a `u8vector` is an error
and does not store 44. Float vectors round *n* to the element precision.

```scheme
(define v (make-u8vector 2 0))
(u8vector-set! v 0 200)
v                                  ;=> #u8(200 0)
(u8vector-set! v 1 300)            ;=> error
```

```scheme
(define f (make-f32vector 1 0.0))
(f32vector-set! f 0 0.5)
(f32vector-ref f 0)                ;=> 0.5
(f32vector-set! f 0 0.1)
(= (f32vector-ref f 0) 0.1)        ;=> #f
```

## Conversion

@proc u8vector->list
(u8vector->list u8vector) → list
alias: s8vector->list, u16vector->list, s16vector->list, u32vector->list, s32vector->list, u64vector->list, s64vector->list, f32vector->list, f64vector->list

Returns a newly allocated list of the elements of a homogeneous vector.

SRFI 4 does not define *start* and *end* arguments for this procedure.

```scheme
(u8vector->list #u8(1 2 3))        ;=> (1 2 3)
(s8vector->list '#s8(-1 2))        ;=> (-1 2)
(f64vector->list '#f64(1.5))       ;=> (1.5)
(u8vector->list #u8())             ;=> ()
```

@proc list->u8vector
(list->u8vector list) → u8vector
alias: list->s8vector, list->u16vector, list->s16vector, list->u32vector, list->s32vector, list->u64vector, list->s64vector, list->f32vector, list->f64vector

Returns a newly allocated homogeneous vector of the elements of *list*.

It is an error if an element is not a valid value for the type.

```scheme
(list->u8vector '(1 2 3))          ;=> #u8(1 2 3)
(list->s8vector '(-1 2 3))         ;=> #s8(-1 2 3)
(list->f64vector '(1.5 2.5))       ;=> #f64(1.5 2.5)
(list->u8vector '())               ;=> #u8()
(list->u8vector '(1 999))          ;=> error
```
