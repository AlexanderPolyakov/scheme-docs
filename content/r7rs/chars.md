---
title: Characters
summary: Unicode characters, character literals, comparison, classification and case conversion.
group: Data types
order: 6
lib: (scheme base)
spec: [R7RS §6.6](https://small.r7rs.org/attachment/r7rs.pdf)
---

A character represents a Unicode scalar value, which is any code point in the
ranges `0`–`#xD7FF` and `#xE000`–`#x10FFFF`. Surrogates are not characters.
Characters are a separate type from strings and integers, and you convert between
them with [[string]], [[char->integer]] and [[integer->char]]. To compare two
characters, use [[eqv?]] or [[char=?]] rather than [[eq?]].

## Literals

`#\a` is the character `a`. `#\x41` is the character with hex code point `41`. A
name after `#\` denotes a control or whitespace character. These names are
standard:

| Literal | Code point |
|---|---|
| `#\alarm` | 7 |
| `#\backspace` | 8 |
| `#\delete` | 127 |
| `#\escape` | 27 |
| `#\newline` | 10 |
| `#\null` | 0 |
| `#\return` | 13 |
| `#\space` | 32 |
| `#\tab` | 9 |

```scheme
#\x41                       ;=> #\A
#\x3bb                      ;=> #\λ
(char->integer #\escape)    ;=> 27
(char->integer #\x)         ;=> 120
```

`#\x` on its own is the letter `x`, because a hex literal needs at least one
digit after the `x`. Character names are case-sensitive, so `#\SPACE` is a syntax
error unless `#!fold-case` is in effect. `#!fold-case` folds the case of names, but
it never changes a single-character literal such as `#\A`.

> **Portability:** Guile writes `#\null` and `#\escape` as `#\nul` and `#\esc`,
> but it reads the standard names.

## Case

The `(scheme char)` procedures use Unicode's simple case mappings, which map each
character to exactly one character and do not depend on the locale. For example,
the Turkish dotless `ı` uppercases to `I` in every locale. Conversions that change
the length, such as `ß` to `SS`, are only available for strings, as described in
[[strings#case-mapping]].

*Case folding* ([[char-foldcase]]) maps a character to a canonical form for
case-insensitive comparison. It differs from lowercasing for a few characters. For
example, final sigma `ς` is already lowercase, but it folds to `σ`. The `-ci`
comparison procedures compare folded characters.

## Basics

@proc char?
(char? obj) → boolean

Returns `#t` if *obj* is a character.

```scheme
(char? #\a)                 ;=> #t
(char? #\x0)                ;=> #t
(char? "a")                 ;=> #f
(char? 97)                  ;=> #f
```

@proc char->integer
(char->integer char) → k

Returns the Unicode code point of *char* as an exact integer.

```scheme
(char->integer #\A)         ;=> 65
(char->integer #\newline)   ;=> 10
(char->integer #\λ)         ;=> 955
(char->integer #\x1F600)    ;=> 128512
```

see: integer->char

@proc integer->char
(integer->char k) → char

Returns the character whose Unicode code point is *k*.

It is an error if *k* is not a Unicode scalar value, which means a surrogate in
`#xD800`–`#xDFFF` or a value above `#x10FFFF`. Guile raises an exception in that
case, and chibi-scheme returns an invalid object.

```scheme
(integer->char 65)          ;=> #\A
(integer->char 955)         ;=> #\λ
(integer->char 0)           ;=> #\null
(integer->char (+ (char->integer #\a) 2))  ;=> #\c
```

see: char->integer, digit-value

## Comparison

@proc char=?
(char=? char1 char2 char3 ...) → boolean
(char<? char1 char2 char3 ...) → boolean
(char>? char1 char2 char3 ...) → boolean
(char<=? char1 char2 char3 ...) → boolean
(char>=? char1 char2 char3 ...) → boolean
alias: char<?, char>?, char<=?, char>=?

Returns `#t` if the code points of the arguments are equal, increasing, decreasing, non-decreasing or non-increasing.

Characters are ordered by code point, so every uppercase ASCII letter sorts
before every lowercase one, and the order has no relation to the collation rules
of any language. With more than two arguments, the predicate must hold between
each adjacent pair (transitively).

```scheme
(char<? #\a #\b)            ;=> #t
(char<? #\a #\b #\c)        ;=> #t
(char<? #\a #\c #\b)        ;=> #f
(char<=? #\a #\a #\b)       ;=> #t
(char<? #\Z #\a)            ;=> #t
(char=? #\a #\A)            ;=> #f
(char>? #\λ #\z)            ;=> #t
```

see: char-ci=?, string=?

@proc char-ci=?
(char-ci=? char1 char2 char3 ...) → boolean
(char-ci<? char1 char2 char3 ...) → boolean
(char-ci>? char1 char2 char3 ...) → boolean
(char-ci<=? char1 char2 char3 ...) → boolean
(char-ci>=? char1 char2 char3 ...) → boolean
alias: char-ci<?, char-ci>?, char-ci<=?, char-ci>=?
lib: (scheme char)

Compares characters like [[char=?]] and friends after applying [[char-foldcase]] to each argument.

```scheme
(char-ci=? #\a #\A)         ;=> #t
(char-ci<? #\a #\B)         ;=> #t
(char<? #\a #\B)            ;=> #f
(char-ci>=? #\b #\B #\a)    ;=> #t
```

Both Greek lowercase sigmas fold to `σ`, so all three sigmas are equal:

```scheme skip=chibi
(char-ci=? #\σ #\ς #\Σ)     ;=> #t
```

> **Portability:** chibi-scheme 0.12 returns `#f` for `(char-ci=? #\σ #\ς)` but
> `#t` with the arguments swapped. Its [[string-ci=?]] handles the same pair
> correctly.

see: string-ci=?

## Classification

@proc char-alphabetic?
(char-alphabetic? char) → boolean
lib: (scheme char)

Returns `#t` if *char* has the Unicode `Alphabetic` property.

This includes letters in every script, such as the Greek `λ`, as well as
ASCII letters.

```scheme
(char-alphabetic? #\a)      ;=> #t
(char-alphabetic? #\λ)      ;=> #t
(char-alphabetic? #\1)      ;=> #f
(char-alphabetic? #\_)      ;=> #f
```

@proc char-numeric?
(char-numeric? char) → boolean
lib: (scheme char)

Returns `#t` if *char* has the Unicode `Numeric_Type=Decimal` property (it is a decimal digit).

Decimal digits from other scripts also count, but fractions and other numeric
symbols do not. To get the value of a digit, use [[digit-value]].

```scheme
(char-numeric? #\3)         ;=> #t
(char-numeric? #\x0664)     ;=> #t  ; ARABIC-INDIC DIGIT FOUR
(char-numeric? #\½)         ;=> #f
(char-numeric? #\a)         ;=> #f
```

@proc char-whitespace?
(char-whitespace? char) → boolean
lib: (scheme char)

Returns `#t` if *char* has the Unicode `White_Space` property.

Whitespace characters include space, tab, newline, carriage return and form feed,
as well as Unicode spaces such as no-break space (`#\xA0`) and em space (`#\x2003`).

```scheme
(char-whitespace? #\space)  ;=> #t
(char-whitespace? #\tab)    ;=> #t
(char-whitespace? #\xA0)    ;=> #t
(char-whitespace? #\a)      ;=> #f
```

@proc char-upper-case?
(char-upper-case? char) → boolean
(char-lower-case? char) → boolean
alias: char-lower-case?
lib: (scheme char)

Returns `#t` if *char* has the Unicode `Uppercase` (or `Lowercase`) property.

Characters without case, such as digits, punctuation and CJK ideographs, satisfy
neither predicate. Titlecase letters such as `ǅ` also satisfy neither.

```scheme
(char-upper-case? #\A)      ;=> #t
(char-upper-case? #\a)      ;=> #f
(char-lower-case? #\ß)      ;=> #t
(char-upper-case? #\Σ)      ;=> #t
(char-lower-case? #\1)      ;=> #f
(char-upper-case? #\ǅ)      ;=> #f
```

@proc digit-value
(digit-value char) → k or #f
lib: (scheme char)

Returns the numeric value (0 to 9) of *char* if it is a decimal digit, or `#f` otherwise.

This procedure accepts any character for which [[char-numeric?]] is true, in any
script.

```scheme
(digit-value #\3)           ;=> 3
(digit-value #\x0664)       ;=> 4
(digit-value #\x0AE6)       ;=> 0
(digit-value #\a)           ;=> #f
(digit-value #\½)           ;=> #f
```

If you need to parse hexadecimal digits, or only want to accept ASCII digits, use
[[string->number]] with a radix.

## Case conversion

@proc char-upcase
(char-upcase char) → char
(char-downcase char) → char
alias: char-downcase
lib: (scheme char)

Returns the simple uppercase (or lowercase) mapping of *char*, or *char* itself if it has none.

The mapping is one-to-one and does not depend on the locale. A character whose
full mapping is several characters is returned unchanged, so use
[[string-upcase]] if you need the full mapping.

```scheme
(char-upcase #\a)           ;=> #\A
(char-upcase #\λ)           ;=> #\Λ
(char-upcase #\1)           ;=> #\1
(char-downcase #\Σ)         ;=> #\σ
(char-downcase #\İ)         ;=> #\i
(char-upcase #\ı)           ;=> #\I
```

For example, `ß` has no single-character uppercase form, so it is returned
unchanged:

```scheme skip=chibi
(char-upcase #\ß)           ;=> #\ß
```

> **Portability:** chibi-scheme returns `#\ẞ` (U+1E9E LATIN CAPITAL LETTER SHARP
> S) for `(char-upcase #\ß)`, although Unicode's simple uppercase mapping of `ß` is
> `ß` itself.

see: string-upcase, char-foldcase

@proc char-foldcase
(char-foldcase char) → char
lib: (scheme char)

Returns the simple case folding of *char*.

For most characters this is the same as [[char-downcase]]. The two differ where
several lowercase forms fold to one, as with final sigma `ς`, which folds to `σ`.
The `-ci` comparison procedures use this folding.

```scheme
(char-foldcase #\A)         ;=> #\a
(char-foldcase #\Σ)         ;=> #\σ
(char-foldcase #\ς)         ;=> #\σ
(char-downcase #\ς)         ;=> #\ς
(char-foldcase #\ß)         ;=> #\ß
```

see: string-foldcase, char-ci=?
