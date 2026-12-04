---
title: Bytevectors
summary: Fixed-length vectors of bytes, and UTF-8 conversion between strings and bytes.
group: Data types
order: 9
lib: (scheme base)
spec: [R7RS §6.9](https://small.r7rs.org/attachment/r7rs.pdf)
---

A *bytevector* is a fixed-length sequence of bytes, each of which is an exact
integer from 0 to 255. Bytevectors hold binary data, and binary ports read and
write them in the same way that textual ports use strings (see
[[io:read-bytevector]] and [[ports:open-input-bytevector]]). Bytevectors are
written `#u8(byte ...)` and are self-evaluating. Bytevector literals are
constants, so it is an error to mutate them.

```scheme
#u8(0 10 255)            ;=> #u8(0 10 255)
(bytevector-u8-ref #u8(1 2 3) 2)  ;=> 3
(bytevector? #(1 2 3))   ;=> #f
```

Every procedure that stores a byte requires an exact integer in `[0, 255]`, and
storing any other value is an error. Ranges are half-open, `[start, end)`. When
they are omitted, *start* defaults to 0 and *end* to the length of the bytevector.

[[equal?]] compares bytevectors byte by byte, while [[eqv?]] compares their identity.

> **Implementation:** Guile writes bytevectors as `#vu8(...)` (R6RS syntax) and
> chibi-scheme writes the bytes in hexadecimal, `#u8(#x01 #x02)`. Both read `#u8(...)`.

Only unsigned 8-bit access is in R7RS-small. For typed numeric vectors such as
`u16vector` and `f64vector`, see [[srfi-4:]].

## Constructors

@proc bytevector
(bytevector byte ...) → bytevector

Returns a newly allocated bytevector containing the arguments.

It is an error if an argument is not an exact integer in `[0, 255]`.

```scheme
(bytevector 1 3 5 1 3 5)  ;=> #u8(1 3 5 1 3 5)
(bytevector)              ;=> #u8()
(bytevector 256)          ;=> error
(bytevector -1)           ;=> error
```

see: make-bytevector

@proc make-bytevector
(make-bytevector k) → bytevector
(make-bytevector k byte) → bytevector

Returns a newly allocated bytevector of length *k*.

If *byte* is given, every element is set to it. Otherwise the contents are unspecified.

```scheme
(make-bytevector 2 12)    ;=> #u8(12 12)
(make-bytevector 0)       ;=> #u8()
(bytevector-length (make-bytevector 4))  ;=> 4
```

## Predicates and access

@proc bytevector?
(bytevector? obj) → boolean

Returns `#t` if *obj* is a bytevector.

Bytevectors are disjoint from vectors and strings.

```scheme
(bytevector? #u8(1 2))    ;=> #t
(bytevector? #u8())       ;=> #t
(bytevector? #(1 2))      ;=> #f
(bytevector? "ab")        ;=> #f
```

@proc bytevector-length
(bytevector-length bytevector) → k

Returns the number of bytes in *bytevector*.

```scheme
(bytevector-length #u8(1 2 3))  ;=> 3
(bytevector-length #u8())       ;=> 0
(bytevector-length (string->utf8 "λ"))  ;=> 2
```

@proc bytevector-u8-ref
(bytevector-u8-ref bytevector k) → byte

Returns byte *k* of *bytevector* as an exact integer, counting from zero.

It is an error if *k* is out of range.

```scheme
(bytevector-u8-ref #u8(1 1 2 3 5 8 13 21) 5)  ;=> 8
(bytevector-u8-ref #u8(255) 0)                ;=> 255
(bytevector-u8-ref #u8(1 2) 2)                ;=> error
```

@proc bytevector-u8-set!
(bytevector-u8-set! bytevector k byte) → unspecified

Stores *byte* in element *k* of *bytevector*.

It is an error if *k* is out of range, if *byte* is not an exact integer in
`[0, 255]`, or if *bytevector* is a literal constant.

```scheme
(let ((bv (bytevector 1 2 3 4)))
  (bytevector-u8-set! bv 1 3)
  bv)                     ;=> #u8(1 3 3 4)
(bytevector-u8-set! (bytevector 0) 0 256)  ;=> error
```

## Copying

@proc bytevector-copy
(bytevector-copy bytevector) → bytevector
(bytevector-copy bytevector start) → bytevector
(bytevector-copy bytevector start end) → bytevector

Returns a newly allocated copy of the bytes of *bytevector* between *start* and *end*.

```scheme
(define a #u8(1 2 3 4 5))
(bytevector-copy a 2 4)   ;=> #u8(3 4)
(bytevector-copy a 1)     ;=> #u8(2 3 4 5)
(bytevector-copy a 5)     ;=> #u8()
(eq? a (bytevector-copy a))  ;=> #f
```

see: bytevector-copy!

@proc bytevector-copy!
(bytevector-copy! to at from) → unspecified
(bytevector-copy! to at from start) → unspecified
(bytevector-copy! to at from start end) → unspecified

Copies the bytes of *from* between *start* and *end* into *to*, starting at index *at*.

The copy is correct when *to* and *from* are the same bytevector and the ranges
overlap. It is an error if *at* is out of range or if `(- end start)` bytes do not
fit in *to* from *at*. Unlike [[bytevector-copy]], this procedure takes the destination first.

```scheme
(define a (bytevector 1 2 3 4 5))
(define b (bytevector 10 20 30 40 50))
(bytevector-copy! b 1 a 0 2)
b                         ;=> #u8(10 1 2 40 50)
(bytevector-copy! a 1 a 0 3)
a                         ;=> #u8(1 1 2 3 5)
```

@proc bytevector-append
(bytevector-append bytevector ...) → bytevector

Returns a newly allocated bytevector of the bytes of all the arguments, in order.

```scheme
(bytevector-append #u8(0 1 2) #u8(3 4 5))  ;=> #u8(0 1 2 3 4 5)
(bytevector-append #u8(1) #u8())           ;=> #u8(1)
(bytevector-append)                        ;=> #u8()
```

## UTF-8 conversion

R7RS strings are sequences of characters rather than bytes, and a character
outside ASCII takes more than one byte in UTF-8. For this reason *start* and
*end* count characters in [[string->utf8]] but bytes in [[utf8->string]].

@proc utf8->string
(utf8->string bytevector) → string
(utf8->string bytevector start) → string
(utf8->string bytevector start end) → string

Returns a newly allocated string decoded from the UTF-8 bytes of *bytevector* between *start* and *end*.

It is an error if the range does not contain a valid UTF-8 sequence, including
a range that splits a multi-byte character.

```scheme
(utf8->string #u8(#x41))            ;=> "A"
(utf8->string #u8(#xCE #xBB))       ;=> "λ"
(utf8->string #u8(104 105 33) 1 2)  ;=> "i"
(utf8->string #u8())                ;=> ""
```

```scheme no-test
(utf8->string #u8(#xFF))            ; error; not guaranteed to be signalled
```

> **Implementation:** Guile raises an error on invalid UTF-8, but chibi-scheme
> substitutes U+FFFD. If the input is untrusted, validate it before decoding.

@proc string->utf8
(string->utf8 string) → bytevector
(string->utf8 string start) → bytevector
(string->utf8 string start end) → bytevector

Returns a newly allocated bytevector of the UTF-8 encoding of the characters of *string* between *start* and *end*.

```scheme
(string->utf8 "λ")        ;=> #u8(#xCE #xBB)
(string->utf8 "abc" 1)    ;=> #u8(98 99)
(string->utf8 "λx" 1)     ;=> #u8(120)  ; index 1 is a character, not a byte
(string->utf8 "")         ;=> #u8()
```

Because of this, the result can contain more bytes than the string has characters.
For example:

```scheme
(string-length "naïve")                     ;=> 5
(bytevector-length (string->utf8 "naïve"))  ;=> 6
```
