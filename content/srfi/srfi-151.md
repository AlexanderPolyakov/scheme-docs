---
title: "SRFI 151: Bitwise Operations"
summary: Bitwise logic, shifts, single bits, bit fields and bit/boolean conversion on exact integers.
group: Data
order: 12
lib: (srfi 151)
spec: [SRFI 151](https://srfi.schemers.org/srfi-151/srfi-151.html)
imports: (srfi 151)
links: srfi-60
---

SRFI 151 treats exact integers as two's-complement bit strings of unbounded
width, in which a nonnegative integer has finitely many 1 bits and a negative
integer has finitely many 0 bits. Bit index 0 is the least significant bit.
Every procedure returns a new integer, and it is an error to pass anything other
than an exact integer where an integer is expected.

```scheme
(bitwise-and #b1100 #b1010)   ;=> #b1000
(bitwise-not 0)               ;=> -1
(bit-set? 100 -1)             ;=> #t   ; -1 has every bit set
```

All the procedures follow the same argument conventions. The integer being
operated on comes first, followed by any source integer and then the field bounds
*start* (inclusive) and *end* (exclusive). The single-bit procedures are the
exception, because they take the bit index first, as in `(bit-set? index i)` and
`(copy-bit index i bool)`. Conversions between integers and booleans put bit 0
first.

R7RS has no bitwise operations, so nothing here conflicts with `(scheme base)`.

SRFI 151 was finalized in 2017. Chibi provides it, but Guile does not and
provides [[srfi-60:]] instead.

## Relation to SRFI 60

This SRFI is a superset of [[srfi-60:]] and supersedes it, so you should use it
where it is available. The names that the two have in common (`bitwise-and`,
`bitwise-ior`, `bitwise-xor`, `bitwise-not`, `bitwise-if`, `arithmetic-shift`,
`bit-count`, `integer-length`, `bit-set?`, `copy-bit`, `first-set-bit`,
`bit-field`) take the same arguments and return the same results in both. When
you port code from SRFI 60, the other names map as follows.

| SRFI 60 | SRFI 151 |
|---|---|
| `logand`, `logior`, `logxor`, `lognot` | `bitwise-and`, `bitwise-ior`, `bitwise-xor`, `bitwise-not` |
| `ash`, `logcount`, `logbit?`, `log2-binary-factors` | `arithmetic-shift`, `bit-count`, `bit-set?`, `first-set-bit` |
| `any-bits-set?`, `logtest` | `any-bit-set?` |
| `bitwise-merge` | `bitwise-if` |
| `copy-bit-field` | `bit-field-replace` |
| `rotate-bit-field`, `reverse-bit-field` | `bit-field-rotate`, `bit-field-reverse` |
| `integer->list`, `list->integer`, `booleans->integer` | `bits->list`, `list->bits`, `bits` (**reversed bit order**) |

SRFI 60's conversions put the most significant bit first, while this library
puts bit 0 first. The names are different so that the change cannot go
unnoticed.

## Basic operations

@proc bitwise-not
(bitwise-not i) → integer

Returns the bitwise complement of *i*, which is `(- -1 i)`.

```scheme
(bitwise-not 10)       ;=> -11
(bitwise-not -37)      ;=> 36
(bitwise-not 0)        ;=> -1
```

@proc bitwise-and
(bitwise-and i ...) → integer

Returns the bitwise AND of the arguments.

With no arguments, `bitwise-and` returns `-1`, which has all bits set and is
the identity for AND.

```scheme
(bitwise-and 11 26)            ;=> 10
(bitwise-and #b1100 #b1010)    ;=> #b1000
(bitwise-and 12 10 6)          ;=> 0
(bitwise-and -1 #b101)         ;=> #b101
(bitwise-and)                  ;=> -1
```

see: bitwise-ior, bitwise-xor, bitwise-if

@proc bitwise-ior
(bitwise-ior i ...) → integer

Returns the bitwise inclusive OR of the arguments.

With no arguments, `bitwise-ior` returns `0`.

```scheme
(bitwise-ior 3 10)        ;=> 11
(bitwise-ior 1 2 4)       ;=> 7
(bitwise-ior -2 1)        ;=> -1
(bitwise-ior)             ;=> 0
```

@proc bitwise-xor
(bitwise-xor i ...) → integer

Returns the bitwise exclusive OR of the arguments.

With no arguments, `bitwise-xor` returns `0`. XOR with `-1` complements every
bit.

```scheme
(bitwise-xor 3 10)        ;=> 9
(bitwise-xor 5 5)         ;=> 0
(bitwise-xor 10 -1)       ;=> -11
(bitwise-xor)             ;=> 0
```

@proc bitwise-eqv
(bitwise-eqv i ...) → integer

Returns the bitwise equivalence (complement of XOR) of the arguments, folded pairwise.

The operation is associative, and its identity is `-1`. With three or more
arguments, the result is `(bitwise-eqv a (bitwise-eqv b c))`, which is different
from a mask of the positions where all arguments agree.

```scheme
(bitwise-eqv 37 12)       ;=> -42
(bitwise-eqv 5 5)         ;=> -1
(bitwise-eqv 5 -6)        ;=> 0
```

```scheme skip=chibi
(bitwise-eqv)             ;=> -1
(bitwise-eqv 5)           ;=> 5
(bitwise-eqv 1 2 3)       ;=> 0
```

> **Portability:** chibi computes `bitwise-eqv` as the complement of
> `bitwise-xor` over all arguments. That is correct only for exactly two
> arguments, so chibi returns `0` for `(bitwise-eqv)`, `-6` for `(bitwise-eqv 5)`
> and `-1` for `(bitwise-eqv 1 2 3)`.

@proc bitwise-nand
(bitwise-nand i j) → integer
(bitwise-nor i j) → integer
(bitwise-andc1 i j) → integer
(bitwise-andc2 i j) → integer
(bitwise-orc1 i j) → integer
(bitwise-orc2 i j) → integer
alias: bitwise-nor, bitwise-andc1, bitwise-andc2, bitwise-orc1, bitwise-orc2

Returns the bitwise result of a non-associative two-argument boolean function of *i* and *j*.

Each of these procedures takes exactly two arguments.

| procedure | equivalent |
|---|---|
| `bitwise-nand` | `(bitwise-not (bitwise-and i j))` |
| `bitwise-nor` | `(bitwise-not (bitwise-ior i j))` |
| `bitwise-andc1` | `(bitwise-and (bitwise-not i) j)` |
| `bitwise-andc2` | `(bitwise-and i (bitwise-not j))` |
| `bitwise-orc1` | `(bitwise-ior (bitwise-not i) j)` |
| `bitwise-orc2` | `(bitwise-ior i (bitwise-not j))` |

```scheme
(bitwise-nand 11 26)      ;=> -11
(bitwise-nor 11 26)       ;=> -28
(bitwise-andc1 11 26)     ;=> 16
(bitwise-andc2 11 26)     ;=> 1
(bitwise-orc1 11 26)      ;=> -2
(bitwise-orc2 11 26)      ;=> -17
```

## Integer operations

@proc arithmetic-shift
(arithmetic-shift i count) → integer

Returns *i* shifted left by *count* bits, or right by `(- count)` bits if *count* is negative.

The result is equal to `(floor (* i (expt 2 count)))`. Right shifts round toward
negative infinity, so a negative number never shifts to 0. SRFI 151 has no
logical shift, because a logical shift is undefined on integers of unbounded
width. To emulate one, mask the result with [[bit-field]].

```scheme
(arithmetic-shift 8 2)          ;=> 32
(arithmetic-shift 8 -1)         ;=> 4
(arithmetic-shift 4 0)          ;=> 4
(arithmetic-shift -7 -1)        ;=> -4
(arithmetic-shift -100000000000000000000000000000000 -100)   ;=> -79
```

@proc bit-count
(bit-count i) → k

Returns the number of 1 bits in *i* if it is nonnegative, or the number of 0 bits if it is negative.

The result is never negative. R6RS `bitwise-bit-count` returns the complement
of this count for negative arguments.

```scheme
(bit-count 0)       ;=> 0
(bit-count 13)      ;=> 3    ; ...0001101
(bit-count -13)     ;=> 2    ; ...1110011
(bit-count -1)      ;=> 0
(bit-count (expt 2 100))   ;=> 1
```

```scheme skip=chibi
(bit-count (- (expt 2 100)))   ;=> 100
```

> **Portability:** chibi miscounts negative bignums, so
> `(bit-count (- (expt 2 100)))` returns `1`. It counts fixnum arguments correctly.

@proc integer-length
(integer-length i) → k

Returns the number of bits needed to represent *i*, excluding the sign bit.

For nonnegative *i*, this is the width of its unsigned binary form. For any *i*,
`(+ 1 (integer-length i))` bits are enough to hold *i* in two's complement. Both `0` and `-1`
have length 0.

```scheme
(integer-length 0)      ;=> 0
(integer-length 1)      ;=> 1
(integer-length 255)    ;=> 8
(integer-length 8)      ;=> 4
(integer-length -8)     ;=> 3
(integer-length -1)     ;=> 0
```

@proc bitwise-if
(bitwise-if mask i j) → integer

Returns an integer whose bits come from *i* where *mask* has a 1 bit and from *j* where it has a 0 bit.

The argument order follows SRFI 60 and R6RS. SRFI 33 and SRFI 142 used a different
order for the same operation.

```scheme
(bitwise-if 3 1 8)                               ;=> 9
(bitwise-if 3 8 1)                               ;=> 0
(bitwise-if #b00111100 #b11110000 #b00001111)    ;=> #b00110011
(bitwise-if -1 7 0)                              ;=> 7
```

## Single-bit operations

@proc bit-set?
(bit-set? index i) → boolean

Returns `#t` if bit *index* of *i* is 1.

Unlike R6RS `bitwise-bit-set?`, this procedure takes the index first. A negative
number has every bit above its [[integer-length]] set.

```scheme
(bit-set? 0 1)            ;=> #t
(bit-set? 1 1)            ;=> #f
(bit-set? 3 10)           ;=> #t
(bit-set? 1000000 -1)     ;=> #t
```

@proc copy-bit
(copy-bit index i bool) → integer

Returns *i* with bit *index* set to 1 if *bool* is `#t`, or to 0 if it is `#f`.

R6RS `bitwise-copy-bit` has a different interface.

```scheme
(copy-bit 0 0 #t)         ;=> #b1
(copy-bit 2 0 #t)         ;=> #b100
(copy-bit 2 #b1111 #f)    ;=> #b1011
(copy-bit 0 -1 #f)        ;=> -2
```

@proc bit-swap
(bit-swap index1 index2 i) → integer

Returns *i* with bits *index1* and *index2* exchanged.

```scheme
(bit-swap 0 2 4)          ;=> #b1
(bit-swap 0 1 #b01)       ;=> #b10
(bit-swap 3 3 9)          ;=> 9
```

@proc any-bit-set?
(any-bit-set? test-bits i) → boolean
(every-bit-set? test-bits i) → boolean
alias: every-bit-set?

Returns `#t` if any (`any-bit-set?`) or all (`every-bit-set?`) of the 1 bits of *test-bits* are set in *i*.

`any-bit-set?` is equivalent to `(not (zero? (bitwise-and test-bits i)))`, and
`every-bit-set?` is equivalent to `(= test-bits (bitwise-and test-bits i))`, which
means that it returns `#t` when *test-bits* is 0. In [[srfi-60:]], `any-bit-set?`
is called `any-bits-set?`.

```scheme
(any-bit-set? 3 6)        ;=> #t
(any-bit-set? 3 12)       ;=> #f
(every-bit-set? 4 6)      ;=> #t
(every-bit-set? 7 6)      ;=> #f
(every-bit-set? 0 6)      ;=> #t
```

@proc first-set-bit
(first-set-bit i) → integer

Returns the index of the least significant 1 bit of *i*, or `-1` if *i* is zero.

This is also the number of factors of two in *i*, so *i* and `(- i)` give the
same result.

```scheme
(first-set-bit 1)                ;=> 0
(first-set-bit 40)               ;=> 3
(first-set-bit -28)              ;=> 2
(first-set-bit (expt -2 99))     ;=> 99
(first-set-bit 0)                ;=> -1
```

## Bit fields

A bit field consists of the bits of an integer from *start* (inclusive) to *end*
(exclusive), which is `end − start` bits in all. *start* and *end* are required,
and *end* may exceed the length of the integer.

@proc bit-field
(bit-field i start end) → integer

Returns the field of *i*, shifted down so that bit *start* becomes bit 0.

The result is nonnegative even when *i* is negative.

```scheme
(bit-field #b1101101010 0 4)    ;=> #b1010
(bit-field #b1101101010 4 9)    ;=> #b10110
(bit-field 6 2 999)             ;=> 1
(bit-field -1 0 8)              ;=> 255
(bit-field 6 3 3)               ;=> 0
```

@proc bit-field-any?
(bit-field-any? i start end) → boolean
(bit-field-every? i start end) → boolean
alias: bit-field-every?

Returns `#t` if any (`bit-field-any?`) or every (`bit-field-every?`) bit in the field of *i* is 1.

For an empty field, where *start* equals *end*, `bit-field-any?` returns `#f`
and `bit-field-every?` returns `#t`.

```scheme
(bit-field-any? #b1001001 1 6)      ;=> #t
(bit-field-any? #b1000001 1 6)      ;=> #f
(bit-field-every? #b1011110 1 5)    ;=> #t
(bit-field-every? #b1011010 1 5)    ;=> #f
```

@proc bit-field-clear
(bit-field-clear i start end) → integer
(bit-field-set i start end) → integer
alias: bit-field-set

Returns *i* with every bit of the field set to 0 (`bit-field-clear`) or 1 (`bit-field-set`).

```scheme
(bit-field-clear #b101010 1 4)   ;=> #b100000
(bit-field-set #b101010 1 4)     ;=> #b101110
(bit-field-clear -1 0 4)         ;=> -16
```

@proc bit-field-replace
(bit-field-replace dest source start end) → integer

Returns *dest* with its field replaced by the low `end − start` bits of *source*.

Bit 0 of *source* becomes bit *start* of the result. This is SRFI 60's
[[srfi-60:copy-bit-field]].

```scheme
(bit-field-replace #b101010 #b010 1 4)   ;=> #b100100
(bit-field-replace #b110 1 0 1)          ;=> #b111
(bit-field-replace #b110 1 1 2)          ;=> #b110
```

see: bit-field-replace-same

@proc bit-field-replace-same
(bit-field-replace-same dest source start end) → integer

Returns *dest* with its field replaced by the same field of *source*.

Unlike `bit-field-replace`, this procedure does not shift the bits, so bit *k*
of *source* becomes bit *k* of the result. It is equivalent to
`(bitwise-if (bit-field-set 0 start end) source dest)`, and it is the operation
that SRFI 33 called `copy-bit-field`.

```scheme
(bit-field-replace-same #b1111 #b0000 1 3)       ;=> #b1001
(bit-field-replace-same #b0000 #b1111 1 3)       ;=> #b0110
```

@proc bit-field-rotate
(bit-field-rotate i count start end) → integer

Returns *i* with its field rotated *count* bits toward the high end.

Bits outside the field are unchanged, and a negative *count* rotates toward the
low end. R6RS `bitwise-rotate-bit-field` takes *count* as its last argument.

```scheme
(bit-field-rotate #b110 1 2 4)    ;=> #b1010
(bit-field-rotate #b0111 -1 1 4)  ;=> #b1011
(bit-field-rotate #b110 0 0 10)   ;=> #b110
(bit-field-rotate #b110 1 1 2)    ;=> #b110
```

@proc bit-field-reverse
(bit-field-reverse i start end) → integer

Returns *i* with the order of the bits in its field reversed.

```scheme
(bit-field-reverse 6 1 3)       ;=> 6
(bit-field-reverse 6 1 4)       ;=> 12
(bit-field-reverse 1 0 32)      ;=> #x80000000
(bit-field-reverse #xa7 0 8)    ;=> #xe5
```

## Bits conversion

These procedures put bit 0 first, but the [[srfi-60:]] procedures
`integer->list`, `list->integer` and `booleans->integer` put the most
significant bit first.

@proc bits->list
(bits->list i) → list
(bits->list i len) → list
(bits->vector i) → vector
(bits->vector i len) → vector
alias: bits->vector

Returns a list or vector of booleans for the bits of *i*, starting at bit 0, with `#t` for 1 and `#f` for 0.

*len* defaults to `(integer-length i)`. A larger *len* pads the result with
`#f`, and a smaller one keeps only the low *len* bits. *i* must be nonnegative.

```scheme
(bits->list #b1110101)       ;=> (#t #f #t #f #t #t #t)
(bits->list 3 5)             ;=> (#t #t #f #f #f)
(bits->list 6 2)             ;=> (#f #t)
(bits->list 0)               ;=> ()
(bits->vector 6 4)           ;=> #(#f #t #t #f)
```

@proc list->bits
(list->bits list) → k
(vector->bits vector) → k
alias: vector->bits

Returns the nonnegative integer whose bits are the booleans in *list* or *vector*, first element as bit 0.

The result is never negative. Trailing `#f` elements do not change it, so
[[bits->list]] and `list->bits` are inverses for nonnegative integers. It is an
error if an element is not a boolean.

```scheme
(list->bits '(#t #f #t #f #t #t #t))   ;=> #b1110101
(list->bits '(#f #t #t))               ;=> 6
(list->bits '(#f #t #t #f))            ;=> 6
(list->bits '())                       ;=> 0
(vector->bits '#(#f #f #t #t))         ;=> 12
```

@proc bits
(bits bool ...) → k

Returns the nonnegative integer whose bits are the arguments, first argument as bit 0.

`(bits b ...)` is `(list->bits (list b ...))`. Reading left to right, the
arguments are in the reverse of the order a binary literal is written in.

```scheme
(bits #t #f #t #f #t #t #t)    ;=> #b1110101
(bits #f #t #t)                ;=> 6
(bits)                         ;=> 0
```

## Fold, unfold and generate

@proc bitwise-fold
(bitwise-fold proc seed i) → obj

Calls `(proc bit acc)` for each bit of *i* from bit 0 up to `(integer-length i)`, threading *acc* from *seed*.

*bit* is `#t` or `#f`. `bitwise-fold` returns the final accumulator, or *seed* if
*i* has length 0. Because `cons` adds to the front of the list, folding with
`cons` gives a list with the most significant bit first.

```scheme
(bitwise-fold cons '() #b1010111)    ;=> (#t #f #t #f #t #t #t)
(bitwise-fold cons '() 6)            ;=> (#t #t #f)
(bitwise-fold (lambda (b n) (if b (+ n 1) n)) 0 #b1011)   ;=> 3
(bitwise-fold cons '() 0)            ;=> ()
```

```scheme skip=chibi
(bitwise-fold cons '() -2)           ;=> (#f)
```

> **Portability:** chibi's `bitwise-fold` and `bitwise-for-each` shift until
> the integer is 0, so they loop forever on negative arguments.

@proc bitwise-for-each
(bitwise-for-each proc i) → unspecified

Calls `(proc bit)` for each bit of *i* from bit 0 up to `(integer-length i)`.

*bit* is `#t` or `#f`, and the results of *proc* are discarded.

```scheme
(let ((count 0))
  (bitwise-for-each (lambda (b) (if b (set! count (+ count 1))))
                    #b1010111)
  count)                               ;=> 5
```

@proc bitwise-unfold
(bitwise-unfold stop? mapper successor seed) → k

Builds a nonnegative integer bit by bit from bit 0, as SRFI 1 `unfold` builds a list.

The state starts as *seed*. While `(stop? state)` is false, `(mapper state)`
gives the next bit, where any true value counts as 1, and `(successor state)`
gives the next state.

```scheme
(bitwise-unfold (lambda (i) (= i 10))
                even?
                (lambda (i) (+ i 1))
                0)                     ;=> #b101010101
(bitwise-unfold (lambda (i) #t) even? (lambda (i) (+ i 1)) 0)   ;=> 0
```

@proc make-bitwise-generator
(make-bitwise-generator i) → generator

Returns a generator that yields the bits of *i* as booleans, bit 0 first, forever.

The generator never returns an end-of-file object. After the high bits, it keeps
yielding `#f` for a nonnegative *i* and `#t` for a negative one, so you need to
limit it with [[srfi-158:gtake]] or a count. [[srfi-158:]] describes generators
in general.

```scheme
(let* ((g (make-bitwise-generator #b110))
       (b0 (g)) (b1 (g)) (b2 (g)) (b3 (g)))
  (list b0 b1 b2 b3))                  ;=> (#f #t #t #f)
(let* ((g (make-bitwise-generator -2))
       (b0 (g)) (b1 (g)) (b2 (g)))
  (list b0 b1 b2))                     ;=> (#f #t #t)
```
