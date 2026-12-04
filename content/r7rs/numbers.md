---
title: Numbers
summary: The numeric tower, exactness, arithmetic, integer division, rounding, transcendental and complex functions, number parsing and printing.
group: Data types
order: 2
lib: (scheme base)
spec: [R7RS §6.2](https://small.r7rs.org/attachment/r7rs.pdf)
---

Scheme numbers form a tower of subsets, in which every integer is a rational,
every rational is a real and every real is a complex number. The type predicates
test mathematical membership rather than representation, so `2.0` is an integer and `1/2` is
a rational. Independently of its place in the tower, every number is either
*exact* or *inexact*.

| type | exact examples | inexact examples |
|---|---|---|
| integer | `42`, `-7`, `(expt 2 100)` | `42.0`, `1e300` |
| rational | `1/3`, `-5/2` | `0.5`, `-2.25` |
| real | (exact reals are rational) | `+inf.0`, `-inf.0`, `+nan.0` |
| complex | `1+2i` (Chibi only) | `1.0+2.0i`, `+i` in Guile |

In both Guile and Chibi, exact integers have unbounded precision and exact
rationals are kept in lowest terms. Inexact reals are IEEE 754 doubles.

```scheme
(expt 2 100)                ;=> 1267650600228229401496703205376
(/ 6 4)                     ;=> 3/2
(/ 6 3)                     ;=> 2
(+ 1/3 2/3)                 ;=> 1
(+ 0.1 0.2)                 ;=> 0.30000000000000004
```

## Exactness and contagion

Exact arithmetic on exact arguments gives exact results, except for the
transcendental functions and `sqrt` of non-squares. When any argument is
inexact the result is normally inexact. An implementation may return an exact
result when it does not depend on the inexact argument, so `(* 0 1.5)` is
`0` in Chibi and `0.0` in Guile. To convert between the two, use [[exact]] and
[[inexact]].

```scheme
(+ 1 2.0)                   ;=> 3.0
(+ 1/2 0.5)                 ;=> 1.0
(exact 0.5)                 ;=> 1/2
(exact 0.1)                 ;=> 3602879701896397/36028797018963968
(inexact 1/3)               ;=> 0.3333333333333333
```

```scheme no-test
(* 0 1.5)                   ; unspecified: 0 or 0.0
(sin 0)                     ; unspecified: 0 or 0.0
```

Comparisons between exact and inexact numbers compare the exact mathematical
values, which keeps `=` transitive.

```scheme
(= 9007199254740993 9007199254740992.0)  ;=> #f
(= 1/3 0.3333333333333333)               ;=> #f
(= 1/2 0.5)                              ;=> #t
```

## Literals and prefixes

A numeric literal with a decimal point or an exponent is inexact, and one
without either is exact. A prefix can override the radix or the exactness. A
literal may have up to one radix prefix and one exactness prefix, in either
order.

| prefix | meaning |
|---|---|
| `#e` | exact |
| `#i` | inexact |
| `#b` | binary |
| `#o` | octal |
| `#d` | decimal (the default) |
| `#x` | hexadecimal, digits `a`–`f` in either case |

```scheme
1e3                         ;=> 1000.0
#e1e3                       ;=> 1000
#e1.5                       ;=> 3/2
#i3/4                       ;=> 0.75
#x-ff                       ;=> -255
#b101                       ;=> 5
#o17                        ;=> 15
#e#x10                      ;=> 16
#x#i10                      ;=> 16.0
```

Decimal points and exponents are allowed only in radix 10. When `#e` is applied
to a decimal literal, the result is the exact decimal value rather than the
value of the nearest double:

```scheme skip=chibi
#e1.2                       ;=> 6/5
(exact 1.2)                 ;=> 5404319552844595/4503599627370496
```

> **Portability:** Chibi 0.12 reads `#e1.2` as `1199999999999999/1000000000000000`
> because it converts the literal through a double. If portability matters, write
> exact fractions such as `6/5` directly.

## Integer-valued inexact numbers

[[integer?]] returns `#t` for `2.0` and [[rational?]] returns `#t` for `0.5`, but
procedures that require an exact index (`vector-ref`, `list-ref`, `string-ref`,
`make-vector`) reject such values. You can test for an exact integer with
[[exact-integer?]] and convert with [[exact]].

```scheme
(integer? 2.0)              ;=> #t
(exact-integer? 2.0)        ;=> #f
(vector-ref (vector 'a 'b 'c) 2.0)        ;=> error
(vector-ref (vector 'a 'b 'c) (exact 2.0)) ;=> c
```

## Integer division

R7RS has two families of integer division operators. They agree when both
operands are positive and differ in the direction in which the quotient is
rounded. Both satisfy *n* = *d* × *q* + *r*.

- `floor/` rounds *q* toward negative infinity, and *r* has the sign of the
  divisor *d*.
- `truncate/` rounds *q* toward zero, and *r* has the sign of the dividend *n*.

| *n* | *d* | `floor/` *q* | *r* | `truncate/` *q* | *r* |
|---|---|---|---|---|---|
| 7 | 2 | 3 | 1 | 3 | 1 |
| -7 | 2 | -4 | 1 | -3 | -1 |
| 7 | -2 | -4 | -1 | -3 | 1 |
| -7 | -2 | 3 | -1 | 3 | -1 |

In terms of these families, the R5RS procedure [[quotient]] is
`truncate-quotient`, [[remainder]] is `truncate-remainder`, and [[modulo]] is
`floor-remainder`. To wrap an index into `[0, d)` with a positive *d*, use
`floor-remainder` or `modulo`.

## Signed zero, infinities and NaN

Inexact reals include `-0.0`, `+inf.0`, `-inf.0` and `+nan.0`, which are written
exactly like that. `-0.0` is `=` to `0.0` but not [[eqv?]] to it, and its sign
survives some operations. NaN is not `=` to anything, including itself, so use
[[nan?]] to test for it. Dividing an exact number by exact zero is an error, but
inexact division by zero follows IEEE 754.

```scheme
(- 0.0)                     ;=> -0.0
(= 0.0 -0.0)                ;=> #t
(eqv? 0.0 -0.0)             ;=> #f
(atan -0.0 -1.0)            ;=> -3.141592653589793
(/ 1 0.0)                   ;=> +inf.0
(/ -1 0.0)                  ;=> -inf.0
(= +nan.0 +nan.0)           ;=> #f
(/ 1 0)                     ;=> error
```

## Printing

[[number->string]], [[write]] and [[display]] print exact numbers in lowest terms
and inexact numbers with a decimal point or exponent, so the printed form reads
back as the same number. The two implementations format exponents differently,
with Guile printing `1.0e21` where Chibi prints `1e+21`, but both read either
form.

## Predicates

@proc number?
(number? obj) → boolean
(complex? obj) → boolean
alias: complex?

Returns `#t` if *obj* is a number.

`complex?` is the same predicate, because every Scheme number, including every
real, is a complex number.

```scheme
(number? 3)                 ;=> #t
(number? 1.5)               ;=> #t
(number? +nan.0)            ;=> #t
(complex? 3)                ;=> #t
(complex? 1+2i)             ;=> #t
(number? "3")               ;=> #f
```

see: real?, string->number

@proc real?
(real? obj) → boolean

Returns `#t` if *obj* is a real number.

`real?` is true for all exact rationals, inexact reals, the infinities and NaN.
A complex number is real only if its imaginary part is an exact zero, so an
inexact zero imaginary part makes it non-real.

```scheme
(real? 3)                   ;=> #t
(real? -2.5)                ;=> #t
(real? +inf.0)              ;=> #t
(real? +nan.0)              ;=> #t
(real? 1+2i)                ;=> #f
(real? 1.0+0.0i)            ;=> #f
```

@proc rational?
(rational? obj) → boolean

Returns `#t` if *obj* is a rational number.

Every finite inexact real is rational, because a double is a binary fraction,
but the infinities and NaN are not.

```scheme
(rational? 1/3)             ;=> #t
(rational? 0.5)             ;=> #t
(rational? 3)               ;=> #t
(rational? +inf.0)          ;=> #f
(rational? +nan.0)          ;=> #f
```

@proc integer?
(integer? obj) → boolean

Returns `#t` if *obj* is an integer, exact or inexact.

`integer?` tests the value rather than the representation, so `2.0` and `8/4`
are integers. The infinities and NaN are not integers. To require an exact
integer, as the indexing procedures do, use [[exact-integer?]].

```scheme
(integer? 3)                ;=> #t
(integer? 2.0)              ;=> #t
(integer? 8/4)              ;=> #t
(integer? 2.5)              ;=> #f
(integer? 1e300)            ;=> #t
(integer? "3")              ;=> #f
```

```scheme skip=chibi
(integer? +inf.0)           ;=> #f
```

> **Portability:** Chibi 0.12 returns `#t` for `(integer? +inf.0)`.

see: exact-integer?

@proc exact-integer?
(exact-integer? obj) → boolean

Returns `#t` if *obj* is an exact integer.

This is equivalent to `(and (integer? obj) (exact? obj))`, except that it
accepts any object. It is the right test for valid indices and counts.

```scheme
(exact-integer? 32)         ;=> #t
(exact-integer? 32.0)       ;=> #f
(exact-integer? 32/5)       ;=> #f
(exact-integer? 'a)         ;=> #f
```

see: integer?, exact

@proc exact?
(exact? z) → boolean
(inexact? z) → boolean
alias: inexact?

Returns `#t` if *z* is exact (`exact?`) or inexact (`inexact?`).

For any number, exactly one of the two is true. It is an error if *z* is not a
number. Guile raises an error in that case, and Chibi returns `#f`.

```scheme
(exact? 3/2)                ;=> #t
(exact? 3.0)                ;=> #f
(inexact? 3.0)              ;=> #t
(inexact? +nan.0)           ;=> #t
(exact? (expt 2 100))       ;=> #t
```

see: exact, inexact

@proc zero?
(zero? z) → boolean

Returns `#t` if *z* is `=` to zero.

`zero?` returns `#t` for both `0.0` and `-0.0`, and `#f` for NaN.

```scheme
(zero? 0)                   ;=> #t
(zero? 0.0)                 ;=> #t
(zero? -0.0)                ;=> #t
(zero? +nan.0)              ;=> #f
(zero? 1/1000)              ;=> #f
```

@proc positive?
(positive? x) → boolean
(negative? x) → boolean
alias: negative?

Returns `#t` if *x* is greater than zero (`positive?`) or less than zero (`negative?`).

Zero, including `-0.0`, is neither positive nor negative, and neither is NaN.
*x* must be a real number.

```scheme
(positive? 5)               ;=> #t
(positive? 0)               ;=> #f
(negative? -1/2)            ;=> #t
(negative? -0.0)            ;=> #f
(positive? +inf.0)          ;=> #t
(positive? +nan.0)          ;=> #f
```

@proc odd?
(odd? n) → boolean
(even? n) → boolean
alias: even?

Returns `#t` if the integer *n* is odd (`odd?`) or even (`even?`).

*n* may be an inexact integer. It is an error if *n* is not an integer, and both
Guile and Chibi raise an error in that case.

```scheme
(odd? 3)                    ;=> #t
(odd? -3)                   ;=> #t
(even? 0)                   ;=> #t
(even? -2)                  ;=> #t
(odd? 3.0)                  ;=> #t
(odd? 1.5)                  ;=> error
```

@proc finite?
(finite? z) → boolean
lib: (scheme inexact)

Returns `#t` if *z* is neither infinite nor NaN.

All exact numbers are finite, and a complex number is finite if both of its
parts are.

```scheme
(finite? 3)                 ;=> #t
(finite? 1e308)             ;=> #t
(finite? +inf.0)            ;=> #f
(finite? +nan.0)            ;=> #f
(finite? 3.0+2.0i)          ;=> #t
```

see: infinite?, nan?

@proc infinite?
(infinite? z) → boolean
lib: (scheme inexact)

Returns `#t` if *z* is `+inf.0` or `-inf.0`, or a complex number with an infinite part.

NaN is not infinite.

```scheme
(infinite? -inf.0)          ;=> #t
(infinite? (/ 1 0.0))       ;=> #t
(infinite? +nan.0)          ;=> #f
(infinite? 1e308)           ;=> #f
(infinite? 3)               ;=> #f
```

see: finite?, nan?

@proc nan?
(nan? z) → boolean
lib: (scheme inexact)

Returns `#t` if *z* is NaN, or a complex number with a NaN part.

`(not (= x x))` also detects NaN but hides the intent.

```scheme
(nan? +nan.0)               ;=> #t
(nan? (- +inf.0 +inf.0))    ;=> #t
(nan? 32)                   ;=> #f
(nan? +inf.0)               ;=> #f
(let ((x +nan.0)) (= x x))  ;=> #f
```

see: finite?, infinite?

## Comparison

@proc =
(= z1 z2 z3 ...) → boolean
(< x1 x2 x3 ...) → boolean
(> x1 x2 x3 ...) → boolean
(<= x1 x2 x3 ...) → boolean
(>= x1 x2 x3 ...) → boolean
alias: <, >, <=, >=

Returns `#t` if the arguments are equal, monotonically increasing, decreasing, non-decreasing or non-increasing.

Each predicate takes two or more arguments and compares adjacent pairs. The
comparison uses mathematical values regardless of exactness, so it is
transitive. Any comparison involving NaN returns `#f`. `=` accepts complex
numbers, but the ordering predicates require real numbers.

```scheme
(= 1 1.0 1)                 ;=> #t
(< 1 2 3)                   ;=> #t
(< 1 3 2)                   ;=> #f
(< 1 2 2)                   ;=> #f
(<= 1 2 2)                  ;=> #t
(>= 3 2 1)                  ;=> #t
(< 1 +inf.0)                ;=> #t
(= +nan.0 +nan.0)           ;=> #f
(< 1 'a)                    ;=> error
```

Comparing inexact results for equality is fragile:

```scheme
(= (+ 0.1 0.2) 0.3)         ;=> #f
(< (abs (- (+ 0.1 0.2) 0.3)) 1e-12)  ;=> #t
```

see: eqv?, max

@proc max
(max x1 x2 ...) → x
(min x1 x2 ...) → x
alias: min

Returns the largest (`max`) or smallest (`min`) argument.

Both procedures take one or more arguments. If any argument is inexact, the
result is inexact, even when the extreme value is exact.

```scheme
(max 3 4)                   ;=> 4
(max 3.9 4)                 ;=> 4.0
(max 1 2.0)                 ;=> 2.0
(min 1 2.0)                 ;=> 1.0
(min 1/2 1/3)               ;=> 1/3
(max 7)                     ;=> 7
```

```scheme no-test
(max 3 +nan.0)              ; unspecified: Guile +nan.0, Chibi 3.0
```

## Arithmetic

@proc +
(+ z ...) → z
(* z ...) → z
alias: *

Returns the sum (`+`) or product (`*`) of the arguments.

With no arguments, `+` returns `0` and `*` returns `1`. Exact arguments give an
exact result, and exact integers never overflow.

```scheme
(+ 3 4)                     ;=> 7
(+ 3)                       ;=> 3
(+)                         ;=> 0
(* 4)                       ;=> 4
(*)                         ;=> 1
(* 1/2 4)                   ;=> 2
(* 99999999999 99999999999) ;=> 9999999999800000000001
(+ 'a 1)                    ;=> error
```

see: -, /

@proc -
(- z) → z
(- z1 z2 ...) → z

Returns the negation of a single argument, or the first argument minus the rest.

With more than one argument, `-` associates to the left. It is an error to call
it with no arguments.

```scheme
(- 3 4)                     ;=> -1
(- 3 4 5)                   ;=> -6
(- 3)                       ;=> -3
(- 0.0)                     ;=> -0.0
(-)                         ;=> error
```

@proc /
(/ z) → z
(/ z1 z2 ...) → z

Returns the reciprocal of a single argument, or the first argument divided by the rest.

Exact operands give an exact rational result rather than a truncated integer.
It is an error to divide by exact zero, and both Guile and Chibi raise an error
if you do. Dividing an inexact number by `0.0` gives an infinity or NaN.

```scheme
(/ 3 4 5)                   ;=> 3/20
(/ 3)                       ;=> 1/3
(/ 6 3)                     ;=> 2
(/ 7 2)                     ;=> 7/2
(/ 7 2.0)                   ;=> 3.5
(/ 1 0.0)                   ;=> +inf.0
(/ 1 0)                     ;=> error
(/ 1.0 0)                   ;=> error
```

For integer division, use [[floor/]] or [[truncate/]].

@proc abs
(abs x) → x

Returns the absolute value of the real number *x*.

The result has the same exactness as *x*. For complex numbers, use
[[magnitude]].

```scheme
(abs -7)                    ;=> 7
(abs -1/2)                  ;=> 1/2
(abs -5.5)                  ;=> 5.5
(abs -inf.0)                ;=> +inf.0
```

@proc square
(square z) → z

Returns the square of *z*, `(* z z)`.

```scheme
(square 42)                 ;=> 1764
(square -1/2)               ;=> 1/4
(square 2.0)                ;=> 4.0
(square 1.1)                ;=> 1.2100000000000002
```

see: sqrt, expt

@proc gcd
(gcd n ...) → n
(lcm n ...) → n
alias: lcm

Returns the greatest common divisor (`gcd`) or least common multiple (`lcm`) of the integer arguments.

The result is always non-negative. With no arguments, `gcd` returns `0` and
`lcm` returns `1`. If any argument is an inexact integer, the result is inexact.
It is an error if an argument is not an integer.

```scheme
(gcd 32 -36)                ;=> 4
(gcd 0 5)                   ;=> 5
(gcd)                       ;=> 0
(lcm 32 -36)                ;=> 288
(lcm 32.0 -36)              ;=> 288.0
(lcm)                       ;=> 1
(gcd 1/2 3)                 ;=> error
```

@proc numerator
(numerator q) → integer
(denominator q) → integer
alias: denominator

Returns the numerator or denominator of *q* in lowest terms.

The denominator is always positive, and the denominator of `0` is `1`. Inexact
arguments are treated as the exact binary fraction they represent, and the
result is inexact.

```scheme
(numerator 6/4)             ;=> 3
(denominator 6/4)           ;=> 2
(numerator -6/4)            ;=> -3
(denominator 0)             ;=> 1
(denominator 5)             ;=> 1
(numerator 0.75)            ;=> 3.0
(denominator 0.75)          ;=> 4.0
(denominator 0.1)           ;=> 36028797018963968.0
```

see: rationalize, exact

## Integer division

@proc floor/
(floor/ n1 n2) → (values n n)
(floor-quotient n1 n2) → n
(floor-remainder n1 n2) → n
alias: floor-quotient, floor-remainder

Returns the quotient of *n1* and *n2* rounded toward negative infinity, and the matching remainder.

`floor/` returns both results as two values, while `floor-quotient` and
`floor-remainder` each return one of them. The remainder is zero or has the sign
of *n2*, and `n1 = n2 × q + r`. The arguments must be integers, and inexact
integers give inexact results. It is an error if *n2* is zero, and Guile and
Chibi raise an error when it is exact zero.

```scheme
(floor/ 5 2)                ;=> (values 2 1)
(floor/ -5 2)               ;=> (values -3 1)
(floor/ 5 -2)               ;=> (values -3 -1)
(floor/ -5 -2)              ;=> (values 2 -1)
(floor-quotient -7 2)       ;=> -4
(floor-remainder -7 2)      ;=> 1
(floor/ 7.0 2)              ;=> (values 3.0 1.0)
(floor/ 7 0)                ;=> error
```

When the divisor is positive, the result of `floor-remainder` is always in
`[0, n2)`:

```scheme
(floor-remainder -1 7)      ;=> 6
(floor-remainder 13 7)      ;=> 6
```

see: truncate/, modulo

@proc truncate/
(truncate/ n1 n2) → (values n n)
(truncate-quotient n1 n2) → n
(truncate-remainder n1 n2) → n
alias: truncate-quotient, truncate-remainder

Returns the quotient of *n1* and *n2* rounded toward zero, and the matching remainder.

This is the convention that `/` and `%` follow in C, Java and Rust. The
remainder is zero or has the sign of *n1*, and `n1 = n2 × q + r`. The arguments
must be integers, and inexact integers give inexact results. It is an error if
*n2* is zero.

```scheme
(truncate/ 5 2)             ;=> (values 2 1)
(truncate/ -5 2)            ;=> (values -2 -1)
(truncate/ 5 -2)            ;=> (values -2 1)
(truncate/ -5 -2)           ;=> (values 2 -1)
(truncate-quotient -7 2)    ;=> -3
(truncate-remainder -7 2)   ;=> -1
(truncate/ -5.0 2)          ;=> (values -2.0 -1.0)
(truncate/ 7 0)             ;=> error
```

see: floor/, quotient

@proc quotient
(quotient n1 n2) → n
(remainder n1 n2) → n
(modulo n1 n2) → n
alias: remainder, modulo

Returns the truncated quotient, the truncated remainder, or the floored remainder of two integers.

These are the R5RS names, which R7RS keeps. `quotient` is [[truncate-quotient]],
`remainder` is [[truncate-remainder]], and `modulo` is [[floor-remainder]], so
`remainder` has the sign of *n1* and `modulo` has the sign of *n2*.

```scheme
(quotient 17 5)             ;=> 3
(quotient -17 5)            ;=> -3
(remainder 13 4)            ;=> 1
(remainder -13 4)           ;=> -1
(modulo -13 4)              ;=> 3
(modulo 13 -4)              ;=> -3
(remainder -13 -4.0)        ;=> -1.0
(quotient 7.5 2)            ;=> error
```

see: floor/, truncate/

@proc exact-integer-sqrt
(exact-integer-sqrt k) → (values k k)

Returns the integer square root *s* of *k* and the remainder `k - s²`.

*s* is the largest exact integer with `s² ≤ k`. The computation is exact, so it
works on integers of any size without rounding error. It is an error if *k* is not an exact non-negative
integer.

```scheme
(exact-integer-sqrt 4)      ;=> (values 2 0)
(exact-integer-sqrt 5)      ;=> (values 2 1)
(exact-integer-sqrt 0)      ;=> (values 0 0)
(exact-integer-sqrt (+ (expt 10 40) 1))  ;=> (values 100000000000000000000 1)
```

see: sqrt

## Rounding

@proc floor
(floor x) → x
(ceiling x) → x
(truncate x) → x
alias: ceiling, truncate

Returns the nearest integer not greater than *x* (`floor`), not less than *x* (`ceiling`), or toward zero (`truncate`).

The result has the same exactness as the argument, so an inexact argument gives
an inexact integer such as `-5.0`. To use the result as an index, convert it
with [[exact]]. Infinities and NaN are returned unchanged.

```scheme
(floor -4.3)                ;=> -5.0
(ceiling -4.3)              ;=> -4.0
(truncate -4.3)             ;=> -4.0
(floor 3.5)                 ;=> 3.0
(ceiling 3.5)               ;=> 4.0
(floor -7/2)                ;=> -4
(truncate -7/2)             ;=> -3
(floor 7)                   ;=> 7
(exact (floor 2.5))         ;=> 2
```

see: round, floor/

@proc round
(round x) → x

Returns the integer nearest to *x*, rounding halfway cases to the even integer.

This is the round-half-to-even rule of IEEE 754, also called banker's rounding,
so `2.5` rounds to `2.0` and `3.5` rounds to `4.0`. For round-half-up, use
`(floor (+ x 1/2))`. The result has the same exactness as *x*.

```scheme
(round 3.7)                 ;=> 4.0
(round -4.3)                ;=> -4.0
(round 2.5)                 ;=> 2.0
(round 3.5)                 ;=> 4.0
(round -2.5)                ;=> -2.0
(round 7/2)                 ;=> 4
(round 5/2)                 ;=> 2
(round 7)                   ;=> 7
```

see: floor

@proc rationalize
(rationalize x y) → x

Returns the simplest rational number differing from *x* by no more than *y*.

A rational *p₁/q₁* is simpler than *p₂/q₂* if `|p₁| ≤ |p₂|` and `|q₁| ≤ |q₂|`.
The result is inexact if either argument is. `rationalize` is useful for
recovering a short fraction from a floating-point number.

```scheme
(rationalize 3/10 1/10)           ;=> 1/3
(rationalize (exact .3) 1/10)     ;=> 1/3
(rationalize .3 1/10)             ;=> #i1/3
(rationalize (exact 0.1) 1/1000)  ;=> 1/10
(rationalize 1/3 0)               ;=> 1/3
```

see: numerator, exact

## Exactness

@proc exact
(exact z) → z

Returns the exact number numerically equal, or closest, to *z*.

An exact argument is returned unchanged. An inexact real is converted to the
exact binary fraction it represents, which is rarely the decimal it was written
as. Infinities and NaN have no exact equivalent, and Guile and Chibi raise an error
for them.

```scheme
(exact 2.0)                 ;=> 2
(exact 2.5)                 ;=> 5/2
(exact 0.1)                 ;=> 3602879701896397/36028797018963968
(exact 1e18)                ;=> 1000000000000000000
(exact 1/3)                 ;=> 1/3
(exact +inf.0)              ;=> error
(exact +nan.0)              ;=> error
```

To get an integer index from a floating-point number, use `(exact (round x))`.

see: inexact, rationalize, exact-integer?

@proc inexact
(inexact z) → z

Returns the inexact number numerically closest to *z*.

An inexact argument is returned unchanged. Exact integers above 2⁵³ and most
rationals may lose precision.

```scheme
(inexact 1/4)               ;=> 0.25
(inexact 1/3)               ;=> 0.3333333333333333
(inexact 7)                 ;=> 7.0
(inexact 9007199254740993)  ;=> 9007199254740992.0
(exact (inexact 9007199254740993))  ;=> 9007199254740992
```

see: exact

@proc exact->inexact
(exact->inexact z) → z
lib: (scheme r5rs)
deprecated: Use [[inexact]].

Returns the inexact number numerically closest to *z*. This is the R5RS name for [[inexact]].

```scheme import=(scheme_r5rs)
(exact->inexact 1/4)        ;=> 0.25
(exact->inexact 3)          ;=> 3.0
```

@proc inexact->exact
(inexact->exact z) → z
lib: (scheme r5rs)
deprecated: Use [[exact]].

Returns the exact number numerically closest to *z*. This is the R5RS name for [[exact]].

```scheme import=(scheme_r5rs)
(inexact->exact 0.25)       ;=> 1/4
(inexact->exact 3.0)        ;=> 3
```

## Powers, roots and transcendental functions

@proc expt
(expt z1 z2) → z

Returns *z1* raised to the power *z2*.

An exact base with an exact integer exponent gives an exact result, which is a
rational when the exponent is negative. `(expt z 0)` is `1`. When *z* has a
positive real part, `(expt 0 z)` is `0` and `(expt 0.0 z)` is `0.0`, and for
other *z*, `(expt 0 z)` is an error. A negative base with a non-integer exponent gives the principal complex
value.

```scheme
(expt 2 10)                 ;=> 1024
(expt 2 100)                ;=> 1267650600228229401496703205376
(expt 2 -2)                 ;=> 1/4
(expt 1/2 3)                ;=> 1/8
(expt 2.0 3)                ;=> 8.0
(expt 2 0.5)                ;=> 1.4142135623730951
(expt 0 0)                  ;=> 1
(expt 0.0 0)                ;=> 1.0
```

> **Portability:** Chibi 0.12 returns `+nan.0` for a negative base with a
> fractional exponent, such as `(expt -8 1/3)`, instead of the complex result.

see: exp, square, exact-integer-sqrt

@proc sqrt
(sqrt z) → z
lib: (scheme inexact)

Returns the principal square root of *z*.

The result is exact when *z* is the square of an exact rational, including a
large integer, and inexact otherwise. A negative argument gives an imaginary result. For integer square
roots of non-squares, use [[exact-integer-sqrt]].

```scheme
(sqrt 16)                   ;=> 4
(sqrt 4/9)                  ;=> 2/3
(sqrt (expt 10 40))         ;=> 100000000000000000000
(sqrt 2)                    ;=> 1.4142135623730951
(sqrt 16.0)                 ;=> 4.0
(sqrt -4.0)                 ;=> +2.0i
```

see: exact-integer-sqrt, expt

@proc exp
(exp z) → z
(log z) → z
(log z1 z2) → z
lib: (scheme inexact)
alias: log

Returns *e* raised to *z* (`exp`), the natural logarithm of *z*, or the base-*z2* logarithm of *z1* (`log`).

`(log z1 z2)` is `(/ (log z1) (log z2))`. The logarithm of a negative real is
complex, and `(log 0.0)` is `-inf.0`. `(exp 0)` and `(log 1)` may return exact
results, but Guile and Chibi return `1.0` and `0.0`.

```scheme
(exp 1)                     ;=> 2.718281828459045
(exp 2.0)                   ;=> 7.38905609893065
(log 2.718281828459045)     ;=> 1.0
(log 100 10)                ;=> 2.0
(log 1024 2)                ;=> 10.0
(log 0.0)                   ;=> -inf.0
(log -1)                    ;=> 0.0+3.141592653589793i
```

> **Portability:** `(log 0)` with exact zero raises in Guile and returns `-inf.0` in Chibi.

@proc sin
(sin z) → z
(cos z) → z
(tan z) → z
lib: (scheme inexact)
alias: cos, tan

Returns the sine, cosine or tangent of *z*, in radians.

The results are inexact, except that an exact argument with an exact answer may
give an exact result. For example, `(sin 0)` is `0` in Guile and `0.0` in Chibi.
If the exactness of the result matters, pass inexact arguments.

```scheme
(sin 0.0)                   ;=> 0.0
(cos 0.0)                   ;=> 1.0
(tan 0.0)                   ;=> 0.0
(sin (/ 3.141592653589793 2))  ;=> 1.0
(cos 3.141592653589793)     ;=> -1.0
```

see: asin, atan

@proc asin
(asin z) → z
(acos z) → z
lib: (scheme inexact)
alias: acos

Returns the arcsine or arccosine of *z*, in radians.

For real *z* in `[-1, 1]`, `asin` returns a value in `[-π/2, π/2]` and `acos`
a value in `[0, π]`. Outside that range the result is complex.

```scheme
(asin 1.0)                  ;=> 1.5707963267948966
(asin 0.0)                  ;=> 0.0
(acos -1.0)                 ;=> 3.141592653589793
(acos 0.5)                  ;=> 1.0471975511965979
(acos 2.0)                  ;=> 0.0+1.3169578969248166i
```

see: sin, atan

@proc atan
(atan z) → z
(atan y x) → x
lib: (scheme inexact)

Returns the arctangent of *z*, or the angle of the point (*x*, *y*) in `(-π, π]`.

The two-argument form is the same as `atan2` in C. It uses the signs of both
arguments to pick the quadrant and distinguishes `-0.0` from `0.0` in *y*. Both
*y* and *x* must be real.

```scheme
(atan 1.0)                  ;=> 0.7853981633974483
(atan 1.0 1.0)              ;=> 0.7853981633974483
(atan 1.0 -1.0)             ;=> 2.356194490192345
(atan -1.0 -1.0)            ;=> -2.356194490192345
(atan 0.0 -1.0)             ;=> 3.141592653589793
(atan -0.0 -1.0)            ;=> -3.141592653589793
(atan 1.0 0.0)              ;=> 1.5707963267948966
```

see: angle

## Complex numbers

Non-real complex numbers are written `a+bi`, `a-bi` or `+bi`, or in polar form
`m@a`. The procedures below are in `(scheme complex)`, and they
also accept real numbers. Guile has only inexact non-real complex numbers and
reads `1+2i` as `1.0+2.0i`, while Chibi supports exact ones, so the examples use
inexact parts to get the same results in both.

@proc make-rectangular
(make-rectangular x1 x2) → z
lib: (scheme complex)

Returns the complex number with real part *x1* and imaginary part *x2*.

An exact zero imaginary part gives a real number.

```scheme
(make-rectangular 3.0 4.0)  ;=> 3.0+4.0i
(make-rectangular 1.5 0)    ;=> 1.5
(make-rectangular 0.0 1.0)  ;=> 0.0+1.0i
```

see: make-polar, real-part

@proc make-polar
(make-polar x1 x2) → z
lib: (scheme complex)

Returns the complex number with magnitude *x1* and angle *x2* radians.

```scheme
(make-polar 2.0 0.0)        ;=> 2.0+0.0i
(magnitude (make-polar 5.0 1.0))  ;=> 5.0
(angle (make-polar 1.0 0.5))      ;=> 0.5
```

see: make-rectangular, magnitude, angle

@proc real-part
(real-part z) → x
(imag-part z) → x
lib: (scheme complex)
alias: imag-part

Returns the real or imaginary part of *z*.

For a real number, `real-part` returns the number and `imag-part` returns exact `0`.

```scheme
(real-part 3.0+4.0i)        ;=> 3.0
(imag-part 3.0+4.0i)        ;=> 4.0
(imag-part 3.0-4.0i)        ;=> -4.0
(real-part 1.5)             ;=> 1.5
(imag-part 1.5)             ;=> 0
```

see: make-rectangular

@proc magnitude
(magnitude z) → x
lib: (scheme complex)

Returns the magnitude (absolute value) of *z*.

For a real number, `magnitude` is the same as [[abs]] and preserves exactness.

```scheme
(magnitude 3.0+4.0i)        ;=> 5.0
(magnitude -5)              ;=> 5
(magnitude -3/4)            ;=> 3/4
```

see: angle, abs

@proc angle
(angle z) → x
lib: (scheme complex)

Returns the angle of *z* in radians, in `(-π, π]`.

The angle of a negative real is π, and the angle of a positive real is zero.
Guile and Chibi return `0.0` for a positive real even when it is exact.

```scheme
(angle 1.0+1.0i)            ;=> 0.7853981633974483
(angle +1.0i)               ;=> 1.5707963267948966
(angle -1)                  ;=> 3.141592653589793
(angle -2.0)                ;=> 3.141592653589793
```

see: magnitude, atan

## Conversion

@proc number->string
(number->string z) → string
(number->string z radix) → string

Returns the external representation of *z* in *radix* (2, 8, 10 or 16; default 10).

The result reads back as an equal number with `(string->number s radix)`. No
radix prefix is added, and hexadecimal digits are lowercase. In radix 10, an
inexact number is printed with the fewest digits that read back as the same
double. How inexact numbers are formatted in other radices is
implementation-dependent.

```scheme
(number->string 42)         ;=> "42"
(number->string 255 16)     ;=> "ff"
(number->string -255 2)     ;=> "-11111111"
(number->string 1/3 2)      ;=> "1/11"
(number->string 0.1)        ;=> "0.1"
(number->string 100.0)      ;=> "100.0"
(number->string (+ 0.1 0.2))  ;=> "0.30000000000000004"
(number->string -0.0)       ;=> "-0.0"
(number->string +nan.0)     ;=> "+nan.0"
```

```scheme no-test
(number->string 1e21)       ; Guile "1.0e21", Chibi "1e+21"
```

> **Portability:** For numbers with large or small exponents, Chibi 0.12
> sometimes prints more digits than needed. For example, `6.02e23` prints as
> `6.0200000000000006e+23`, although the value still reads back unchanged.

see: string->number

@proc string->number
(string->number string) → z or #f
(string->number string radix) → z or #f

Returns the number denoted by *string*, or `#f` if it is not valid number syntax.

*radix* (2, 8, 10 or 16, default 10) applies unless *string* has its own radix
prefix. Exactness prefixes and the special values `+inf.0`, `-inf.0` and
`+nan.0` are accepted. The string must contain only the number, without
whitespace, digit separators or trailing characters. `string->number` returns
`#f` for invalid input and never raises an error.

```scheme
(string->number "100")      ;=> 100
(string->number "100" 16)   ;=> 256
(string->number "#x100" 10) ;=> 256
(string->number "1e2")      ;=> 100.0
(string->number "1e2" 16)   ;=> 482
(string->number "#e1.5")    ;=> 3/2
(string->number "-1/2")     ;=> -1/2
(string->number "+inf.0")   ;=> +inf.0
(string->number "1_000")    ;=> #f
(string->number "abc")      ;=> #f
(string->number "")         ;=> #f
```

```scheme skip=chibi
(string->number " 1")       ;=> #f
```

> **Portability:** Chibi 0.12 skips leading whitespace and returns `1` for `" 1"`.

see: number->string
