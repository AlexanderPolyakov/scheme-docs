---
title: "SRFI 60: Integers as Bits"
summary: Bitwise operations on exact integers as two's-complement bit strings, with SLIB and Common Lisp names.
group: Data
order: 11
lib: (srfi 60)
spec: [SRFI 60](https://srfi.schemers.org/srfi-60/srfi-60.html)
imports: (srfi 60)
links: srfi-151
---

SRFI 60 treats an exact integer as a two's-complement bit string of unbounded
width, so a nonnegative integer has finitely many 1 bits and a negative integer
has finitely many 0 bits. Bit index 0 is the least significant bit. Every
procedure is functional and returns a new integer, and it is an error to pass
anything other than exact integers.

```scheme
(bitwise-and #b1100 #b1010)   ;=> #b1000
(bitwise-not 0)               ;=> -1
(bit-set? 100 -1)             ;=> #t   ; -1 has every bit set
```

Most procedures have both a Common Lisp/SLIB name (`logand`, `ash`, `logbit?`)
and an SRFI 33 style name (`bitwise-and`, `arithmetic-shift`, `bit-set?`), and
the two names refer to the same procedure. Entries on this page are headed by the
`bitwise-` style name, which is also the name used by [[srfi-151:]].

SRFI 60 was finalized in 2005. Guile provides it and chibi does not.

## SRFI 60 and SRFI 151

[[srfi-151:]] is a superset of this library, so you should use it where it is
available. The names the two share (`bitwise-and`, `bit-count`, `bit-set?`, `copy-bit`,
`bit-field`, `arithmetic-shift`, `first-set-bit`, `integer-length`, `bitwise-if`)
take the same arguments in the same order and return the same results. The
remaining procedures differ as follows.

| SRFI 60 | SRFI 151 | difference |
|---|---|---|
| `any-bits-set?` | `any-bit-set?` | name only |
| `copy-bit-field` | `bit-field-replace` | name only |
| `rotate-bit-field` | `bit-field-rotate` | name only |
| `reverse-bit-field` | `bit-field-reverse` | name only |
| `integer->list` | `bits->list` | 60 is most significant bit first; 151 is bit 0 first |
| `list->integer` | `list->bits` | same reversal |
| `booleans->integer` | `bits` | same reversal |

Nothing warns you about the difference in bit order. `(integer->list 6)` is
`(#t #t #f)`, but `(bits->list 6)` is `(#f #t #t)`. Both libraries bind `bitwise-and` and the other
shared names, so importing both into one program is an error unless one
import uses `only`, `except` or `prefix`.

## Bitwise operations

@proc bitwise-and
(bitwise-and n ...) → n
(logand n ...) → n
alias: logand

Returns the bitwise AND of the arguments.

With no arguments it returns `-1`, the identity for AND, which has all bits set.

```scheme
(bitwise-and #b1100 #b1010)   ;=> #b1000
(logand 12 10 6)              ;=> 0
(bitwise-and -1 #b101)        ;=> #b101
(bitwise-and)                 ;=> -1
(bitwise-and 1.0 3)           ;=> error
```

see: bitwise-ior, bitwise-xor

@proc bitwise-ior
(bitwise-ior n ...) → n
(logior n ...) → n
alias: logior

Returns the bitwise inclusive OR of the arguments.

With no arguments it returns `0`.

```scheme
(bitwise-ior #b1100 #b1010)   ;=> #b1110
(logior 1 2 4)                ;=> 7
(bitwise-ior -2 1)            ;=> -1
(bitwise-ior)                 ;=> 0
```

@proc bitwise-xor
(bitwise-xor n ...) → n
(logxor n ...) → n
alias: logxor

Returns the bitwise exclusive OR of the arguments.

With no arguments it returns `0`. XOR with `-1` complements every bit.

```scheme
(bitwise-xor #b1100 #b1010)   ;=> #b110
(logxor 5 5)                  ;=> 0
(bitwise-xor 10 -1)           ;=> -11
(bitwise-xor)                 ;=> 0
```

@proc bitwise-not
(bitwise-not n) → n
(lognot n) → n
alias: lognot

Returns the one's complement of *n*, which is `(- -1 n)`.

If the argument is nonnegative the result is negative, and the other way round.

```scheme
(bitwise-not #b10000000)      ;=> #b-10000001
(bitwise-not 0)               ;=> -1
(bitwise-not -37)             ;=> 36
```

> **Portability:** Guile's `(srfi 60)` does not export `lognot`, because the
> binding is in Guile's default `(guile)` module. An R7RS program on Guile has to
> use `bitwise-not`.

@proc bitwise-if
(bitwise-if mask n0 n1) → n
(bitwise-merge mask n0 n1) → n
alias: bitwise-merge

Returns an integer whose bits come from *n0* where *mask* has a 1 bit and from *n1* where it has a 0 bit.

This is equivalent to `(bitwise-ior (bitwise-and mask n0) (bitwise-and (bitwise-not mask) n1))`.
SRFI 33's `bitwise-merge` used a different argument order, but this one follows
SLIB, R6RS and [[srfi-151:bitwise-if]].

```scheme
(bitwise-if #b1100 #b1010 #b0101)   ;=> #b1001
(bitwise-merge 3 1 8)               ;=> 9
(bitwise-if 0 -1 7)                 ;=> 7
(bitwise-if -1 7 0)                 ;=> 7
```

@proc any-bits-set?
(any-bits-set? j k) → boolean
(logtest j k) → boolean
alias: logtest

Returns `#t` if *j* and *k* have a 1 bit in a common position.

This is equivalent to `(not (zero? (bitwise-and j k)))`. The [[srfi-151:]] name is
`any-bit-set?` (singular "bit").

```scheme
(any-bits-set? #b0100 #b0111)   ;=> #t
(logtest #b0100 #b1011)         ;=> #f
(any-bits-set? -1 -1)           ;=> #t
(any-bits-set? 0 -1)            ;=> #f
```

## Integer properties

@proc bit-count
(bit-count n) → k
(logcount n) → k
alias: logcount

Returns the number of 1 bits in *n* if it is nonnegative, or the number of 0 bits if it is negative.

The result is never negative. R6RS `bitwise-bit-count` gives a different result
for negative arguments because it returns the complement of this count.

```scheme
(bit-count #b10101010)        ;=> 4
(logcount 0)                  ;=> 0
(bit-count -2)                ;=> 1    ; ...11110
(bit-count -13)               ;=> 2    ; ...10011
(bit-count -1)                ;=> 0
```

@proc integer-length
(integer-length n) → k

Returns the number of bits needed to represent *n*, excluding the sign bit.

For nonnegative *n* this is the width of its unsigned binary form. For any *n*,
`(+ 1 (integer-length n))` bits are enough to hold *n* in two's complement. Both `0` and `-1`
have length 0.

```scheme
(integer-length #b10101010)   ;=> 8
(integer-length 0)            ;=> 0
(integer-length 8)            ;=> 4
(integer-length -8)           ;=> 3
(integer-length -1)           ;=> 0
```

@proc first-set-bit
(first-set-bit n) → integer
(log2-binary-factors n) → integer
alias: log2-binary-factors

Returns the index of the least significant 1 bit of *n*, or `-1` if *n* is zero.

This is also the number of factors of two in *n*, which is why the result is the
same for *n* and `(- n)`.

```scheme
(first-set-bit 40)              ;=> 3
(log2-binary-factors -28)       ;=> 2
(first-set-bit 1)               ;=> 0
(first-set-bit 0)               ;=> -1
```

## Single bits

@proc bit-set?
(bit-set? index n) → boolean
(logbit? index n) → boolean
alias: logbit?

Returns `#t` if bit *index* of *n* is 1.

The index comes first, which is the opposite of R6RS `bitwise-bit-set?`. A
negative number has every bit above its [[integer-length]] set.

```scheme
(bit-set? 0 #b1101)       ;=> #t
(logbit? 1 #b1101)        ;=> #f
(bit-set? 3 #b1101)       ;=> #t
(bit-set? 4 #b1101)       ;=> #f
(bit-set? 1000 -1)        ;=> #t
```

@proc copy-bit
(copy-bit index n bool) → n

Returns *n* with bit *index* set to 1 if *bool* is `#t`, or to 0 if it is `#f`.

*bool* must be a boolean, and `0` and `1` are not accepted in its place. R6RS
`bitwise-copy-bit` has a different argument order.

```scheme
(copy-bit 0 0 #t)          ;=> #b1
(copy-bit 2 0 #t)          ;=> #b100
(copy-bit 2 #b1111 #f)     ;=> #b1011
(copy-bit 0 -1 #f)         ;=> -2
```

## Bit fields

A bit field is the run of bits from *start* (inclusive) to *end* (exclusive),
counted from bit 0. The *start* and *end* arguments are always required.

@proc bit-field
(bit-field n start end) → n

Returns bits *start* through *end* − 1 of *n*, shifted down so that bit *start* becomes bit 0.

The result is nonnegative even when *n* is negative.

```scheme
(bit-field #b1101101010 0 4)   ;=> #b1010
(bit-field #b1101101010 4 9)   ;=> #b10110
(bit-field -1 0 8)             ;=> 255
(bit-field 6 3 3)              ;=> 0
```

see: copy-bit-field

@proc copy-bit-field
(copy-bit-field to from start end) → n

Returns *to* with bits *start* through *end* − 1 replaced by the low bits of *from*.

Bit 0 of *from* becomes bit *start* of the result, and the bits of *from* above
`(- end start)` are ignored. This is [[srfi-151:bit-field-replace]] under another
name. SRFI 33 used `copy-bit-field` for a different operation (SRFI 151's
`bit-field-replace-same`).

```scheme
(copy-bit-field #b1101101010 0 0 4)            ;=> #b1101100000
(copy-bit-field #b1101101010 -1 0 4)           ;=> #b1101101111
(copy-bit-field #b110100100010000 -1 5 9)      ;=> #b110100111110000
```

@proc arithmetic-shift
(arithmetic-shift n count) → n
(ash n count) → n
alias: ash

Returns *n* shifted left by *count* bits, or right by `(- count)` bits if *count* is negative.

The result is equal to `(floor (* n (expt 2 count)))`. Right shifts round toward
negative infinity, so shifting a negative number right never produces 0.

```scheme
(arithmetic-shift #b1 3)        ;=> #b1000
(ash #b1010 -1)                 ;=> #b101
(arithmetic-shift -7 -1)        ;=> -4
(arithmetic-shift -1 -100)      ;=> -1
(ash 1 100)                     ;=> 1267650600228229401496703205376
```

@proc rotate-bit-field
(rotate-bit-field n count start end) → n

Returns *n* with the field from *start* to *end* rotated *count* bits toward the high end.

Bits outside the field are unchanged. A negative *count* rotates toward the low
end. SRFI 151 calls this procedure [[srfi-151:bit-field-rotate]] and takes the
same arguments, while R6RS `bitwise-rotate-bit-field` takes *count* last.

```scheme
(rotate-bit-field #b0100 3 0 4)               ;=> #b10
(rotate-bit-field #b0100 -1 0 4)              ;=> #b10
(rotate-bit-field #b110100100010000 -1 5 9)   ;=> #b110100010010000
(rotate-bit-field #b110100100010000 1 5 9)    ;=> #b110100000110000
```

@proc reverse-bit-field
(reverse-bit-field n start end) → n

Returns *n* with the order of the bits from *start* to *end* reversed.

SRFI 151 calls this procedure [[srfi-151:bit-field-reverse]].

```scheme
(reverse-bit-field #xa7 0 8)      ;=> #xe5
(reverse-bit-field #b110 1 3)     ;=> #b110
(reverse-bit-field #b110 0 3)     ;=> #b11
```

## Bits as booleans

These three procedures order bits from most significant to least significant.
Their [[srfi-151:]] counterparts use the opposite order and different names.

@proc integer->list
(integer->list k) → list
(integer->list k len) → list

Returns a list of booleans for the bits of *k*, most significant first, with `#t` for 1 and `#f` for 0.

*len* defaults to `(integer-length k)`. If *len* is larger, the list is padded
with leading `#f` elements, and if it is smaller, only the low *len* bits are
returned. *k* must be nonnegative.

```scheme
(integer->list 6)          ;=> (#t #t #f)
(integer->list 6 5)        ;=> (#f #f #t #t #f)
(integer->list 6 2)        ;=> (#t #f)
(integer->list 0)          ;=> ()
```

see: srfi-151:bits->list

@proc list->integer
(list->integer list) → k

Returns the nonnegative integer whose bits are the booleans in *list*, most significant first.

This is the inverse of [[integer->list]], and leading `#f` elements do not change
the result.

```scheme
(list->integer '(#t #t #f))         ;=> 6
(list->integer '(#f #f #t #t #f))   ;=> 6
(list->integer '())                 ;=> 0
(list->integer (integer->list 77))  ;=> 77
```

@proc booleans->integer
(booleans->integer bool ...) → k

Returns the nonnegative integer whose bits are the arguments, most significant first.

`(booleans->integer b ...)` is the same as `(list->integer (list b ...))`.

```scheme
(booleans->integer #t #f #t)     ;=> 5
(booleans->integer #f #f #t)     ;=> 1
(booleans->integer)              ;=> 0
```

see: srfi-151:bits
