---
title: Strings
summary: Mutable Unicode strings, indexing, comparison, copying, mapping and case conversion.
group: Data types
order: 7
lib: (scheme base)
spec: [R7RS §6.7](https://small.r7rs.org/attachment/r7rs.pdf)
---

A string is a sequence of characters, indexed from zero. Each element is a full
Unicode scalar value (see [[chars:]]), so [[string-length]] counts characters
rather than bytes or UTF-16 code units. If you need the encoded bytes, use
[[bytevectors:string->utf8]].

```scheme
(string-length "λx")            ;=> 2
(string-length "\x1F600;")      ;=> 1
(string-ref "a\x1F600;" 1)      ;=> #\x1F600
```

String literals recognise the escapes `\a`, `\b`, `\t`, `\n`, `\r`, `\"`, `\\`,
`\|`, and hex escapes such as `\x3bb;`, terminated by a semicolon. A backslash at
the end of a line removes the line break and the leading whitespace of the next line.

## Mutability

Strings are mutable, but literal strings are constants, so it is an error to apply
[[string-set!]], [[string-fill!]] or [[string-copy!]] to a string literal or to the
result of [[symbol->string]]. Implementations differ in whether they signal this
error. To get a mutable string, build one with [[make-string]], [[string]],
[[string-copy]] or [[list->string]].

```scheme no-test
(define s "abc")
(string-set! s 0 #\x)          ; error: s is a literal
(define t (string-copy "abc"))
(string-set! t 0 #\x)          ; fine
```

## Indexing and ranges

Procedures that take optional *start* and *end* operate on the half-open range
`[start, end)`. *start* defaults to 0 and *end* to the length of the string. It is
an error unless `0 ≤ start ≤ end ≤ (string-length string)`, and both Guile and
chibi-scheme raise an exception in that case.

[[string-ref]] and [[string-set!]] are O(1) in implementations with fixed-width
storage (Guile, which uses one or four bytes per character). Implementations that
store strings as UTF-8 internally, such as chibi-scheme, may take O(n). If you
need the same complexity across implementations, scan a string front to back
with [[string-for-each]], [[string-map]] or [[string->list]] rather than with a
loop over `string-ref`.

## Case mapping

[[string-upcase]], [[string-downcase]] and [[string-foldcase]] use Unicode's full,
locale-independent mappings, which may change the length of the string. For that
reason, converting each character with [[char-upcase]] can give a different
result.

```scheme
(string-upcase "straße")        ;=> "STRASSE"
(string-length (string-upcase "ß"))  ;=> 2
(string-upcase "ﬁx")            ;=> "FIX"
(string-map char-upcase "ﬁx")   ;=> "ﬁX"
```

The `-ci` comparisons compare the results of [[string-foldcase]].

## Constructors

@proc make-string
(make-string k) → string
(make-string k char) → string

Returns a newly allocated string of length *k*.

Every element is *char*. If *char* is omitted, the contents are unspecified.

```scheme
(make-string 3 #\-)             ;=> "---"
(make-string 0 #\-)             ;=> ""
(string-length (make-string 4)) ;=> 4
```

@proc string
(string char ...) → string

Returns a newly allocated string of the given characters.

```scheme
(string #\a #\b #\c)            ;=> "abc"
(string)                        ;=> ""
(string #\λ)                    ;=> "λ"
```

see: list->string, make-string

@proc list->string
(list->string list) → string

Returns a newly allocated string of the characters in *list*.

It is an error if any element is not a character.

```scheme
(list->string '(#\a #\space #\b))  ;=> "a b"
(list->string '())                 ;=> ""
(list->string '(#\a 1))            ;=> error
```

see: string->list

@proc string->list
(string->list string) → list
(string->list string start) → list
(string->list string start end) → list

Returns a newly allocated list of the characters of *string* between *start* and *end*.

```scheme
(string->list "abc")            ;=> (#\a #\b #\c)
(string->list "hello" 1 3)      ;=> (#\e #\l)
(string->list "hello" 3)        ;=> (#\l #\o)
(string->list "")               ;=> ()
```

see: list->string, string->vector

## Predicates and access

@proc string?
(string? obj) → boolean

Returns `#t` if *obj* is a string.

```scheme
(string? "abc")                 ;=> #t
(string? "")                    ;=> #t
(string? #\a)                   ;=> #f
(string? 'abc)                  ;=> #f
```

@proc string-length
(string-length string) → k

Returns the number of characters in *string*.

This takes constant time in both Guile and chibi-scheme.

```scheme
(string-length "abc")           ;=> 3
(string-length "")              ;=> 0
(string-length "naïve")         ;=> 5
```

@proc string-ref
(string-ref string k) → char

Returns the character at index *k* of *string*.

It is an error if *k* is not a valid index. In implementations with UTF-8
storage, `string-ref` may take O(n) time, as [[#indexing-and-ranges]] explains.

```scheme
(string-ref "abc" 0)            ;=> #\a
(string-ref "abc" 2)            ;=> #\c
(string-ref "abc" 3)            ;=> error
(string-ref "" 0)               ;=> error
```

@proc string-set!
(string-set! string k char) → unspecified

Stores *char* at index *k* of *string*.

It is an error if *k* is not a valid index or *string* is immutable (a literal or
the result of [[symbol->string]]). In implementations with UTF-8 storage, replacing
a character with one of a different encoded width may take O(n).

```scheme
(define s (make-string 3 #\a))
(string-set! s 1 #\b)
s                               ;=> "aba"
(string-set! s 0 #\λ)
s                               ;=> "λba"
(string-set! s 3 #\c)           ;=> error
```

see: string-fill!, string-copy!

## Comparison

@proc string=?
(string=? string1 string2 string3 ...) → boolean
(string<? string1 string2 string3 ...) → boolean
(string>? string1 string2 string3 ...) → boolean
(string<=? string1 string2 string3 ...) → boolean
(string>=? string1 string2 string3 ...) → boolean
alias: string<?, string>?, string<=?, string>=?

Returns `#t` if the strings are equal, increasing, decreasing, non-decreasing or non-increasing in lexicographic order.

Strings are compared character by character with [[char<?]], that is, by code
point, and a proper prefix sorts before the longer string. The comparison does
not use locale-aware collation, so `"Zebra"` sorts before `"apple"`. With more
than two arguments, the predicate must hold between each adjacent pair.

```scheme
(string=? "abc" "abc")          ;=> #t
(string=? "abc" "abc" "abd")    ;=> #f
(string<? "abc" "abd")          ;=> #t
(string<? "ab" "abc")           ;=> #t
(string<? "Zebra" "apple")      ;=> #t
(string<=? "a" "a" "b")         ;=> #t
(string>? "b" "a" "a")          ;=> #f
```

[[equal?]] also compares strings by content, but only for equality and with two arguments.

see: string-ci=?, char<?

@proc string-ci=?
(string-ci=? string1 string2 string3 ...) → boolean
(string-ci<? string1 string2 string3 ...) → boolean
(string-ci>? string1 string2 string3 ...) → boolean
(string-ci<=? string1 string2 string3 ...) → boolean
(string-ci>=? string1 string2 string3 ...) → boolean
alias: string-ci<?, string-ci>?, string-ci<=?, string-ci>=?
lib: (scheme char)

Compares strings as [[string=?]] and its relatives do, after applying [[string-foldcase]] to each argument.

```scheme
(string-ci=? "Hello" "hELLO")   ;=> #t
(string-ci<? "apple" "Banana")  ;=> #t
(string<? "apple" "Banana")     ;=> #f
(string-ci=? "ΧΑΟΣ" "χαος")     ;=> #t
```

Because folding uses the full Unicode mapping, strings of different lengths can be
equal:

```scheme skip=guile
(string-ci=? "Straße" "STRASSE")  ;=> #t
```

> **Portability:** Guile 3.0 returns `#f` for `(string-ci=? "Straße" "STRASSE")`
> because its `-ci` comparisons fold character by character, even though its
> [[string-foldcase]] applies the full mapping. To get the standard result on
> Guile, compare `(string-foldcase a)` with `(string-foldcase b)` using [[string=?]].

see: char-ci=?

## Substrings and copying

@proc substring
(substring string start end) → string

Returns a newly allocated string of the characters of *string* in `[start, end)`.

`substring` is identical to [[string-copy]] with three arguments, and R7RS keeps
it for compatibility. The standard requires both *start* and *end*, although
Guile and chibi-scheme also accept `(substring string start)`.

```scheme
(substring "hello" 1 3)         ;=> "el"
(substring "hello" 0 5)         ;=> "hello"
(substring "hello" 2 2)         ;=> ""
(substring "hello" 3 2)         ;=> error
```

see: string-copy

@proc string-append
(string-append string ...) → string

Returns a newly allocated string of the characters of the arguments, in order.

With no arguments, the result is `""`. Every argument must be a string, so
characters need to be converted with [[string]] and numbers with
[[number->string]].

```scheme
(string-append "foo" "bar")     ;=> "foobar"
(string-append "a" "" "bc")     ;=> "abc"
(string-append)                 ;=> ""
(string-append "n=" (number->string 42))  ;=> "n=42"
(string-append "a" #\b)         ;=> error
```

Appending in a loop takes quadratic time. It is faster to collect the pieces in
a list and call `(apply string-append pieces)` once, or to write them to a string
port (see [[ports:]]).

@proc string-copy
(string-copy string) → string
(string-copy string start) → string
(string-copy string start end) → string

Returns a newly allocated copy of the part of *string* between *start* and *end*.

The result is always mutable, even if *string* is a literal. This is the usual way
to get a mutable string from a literal.

```scheme
(string-copy "hello")           ;=> "hello"
(string-copy "hello" 1)         ;=> "ello"
(string-copy "hello" 1 3)       ;=> "el"
(string-copy "hello" 5)         ;=> ""
(string-copy "hello" 2 1)       ;=> error
```

```scheme
(define a "abc")
(define b (string-copy a))
(string-set! b 0 #\x)
b                               ;=> "xbc"
a                               ;=> "abc"
(eq? a (string-copy a))         ;=> #f
```

see: substring, string-copy!

@proc string-copy!
(string-copy! to at from) → unspecified
(string-copy! to at from start) → unspecified
(string-copy! to at from start end) → unspecified

Copies the characters of *from* in `[start, end)` into *to*, starting at index *at*.

Overlapping source and destination ranges are handled correctly, as if the
source were first copied to a temporary string. It is an error if *at* is out of
range or if the copied characters do not fit in *to*, which means
`(- (string-length to) at)` must be at least `(- end start)`. Chibi-scheme does
not check the second condition.

```scheme
(define s (make-string 5 #\-))
(string-copy! s 1 "ab")
s                               ;=> "-ab--"
(string-copy! s 0 "wxyz" 2)
s                               ;=> "yzb--"
```

The following example copies within one string:

```scheme
(define s (string-copy "abcde"))
(string-copy! s 1 s 0 3)
s                               ;=> "aabce"
```

see: string-copy, string-fill!

@proc string-fill!
(string-fill! string char) → unspecified
(string-fill! string char start) → unspecified
(string-fill! string char start end) → unspecified

Stores *char* in every element of *string* between *start* and *end*.

It is an error if *string* is immutable.

```scheme
(define s (string-copy "abcde"))
(string-fill! s #\x 1 3)
s                               ;=> "axxde"
(string-fill! s #\z)
s                               ;=> "zzzzz"
```

see: make-string, string-set!

## Iteration

@proc string-map
(string-map proc string1 string2 ...) → string

Returns a newly allocated string of the results of applying *proc* element-wise to the strings.

*proc* takes as many arguments as there are strings and must return a character.
If the strings differ in length, the result is as long as the shortest. The order
in which *proc* is applied is unspecified.

```scheme
(string-map char-upcase "abc")  ;=> "ABC"
(string-map char-foldcase "AbC")  ;=> "abc"
(string-map (lambda (a b) (if (char<? a b) a b))
            "adc" "bbbbb")      ;=> "abb"
(string-map char-upcase "")     ;=> ""
(string-map (lambda (c) "x") "ab")  ;=> error
```

If the result does not have one character per input element, use
[[string-for-each]] with a string port, or [[map]] over [[string->list]].

see: string-for-each, map, vector-map

@proc string-for-each
(string-for-each proc string1 string2 ...) → unspecified

Applies *proc* element-wise to the strings, in order from the first index, for its side effects.

*proc* takes as many arguments as there are strings. If the strings differ in
length, iteration stops at the end of the shortest.

```scheme
(let ((acc '()))
  (string-for-each (lambda (c) (set! acc (cons (char->integer c) acc)))
                   "abc")
  acc)                          ;=> (99 98 97)
(let ((acc '()))
  (string-for-each (lambda (a b) (set! acc (cons (string a b) acc)))
                   "abc" "xy")
  acc)                          ;=> ("by" "ax")
```

see: string-map, for-each

## Case conversion

@proc string-upcase
(string-upcase string) → string
(string-downcase string) → string
alias: string-downcase
lib: (scheme char)

Returns a string with each character converted to uppercase (or lowercase) using the full Unicode mapping.

The mapping is locale-independent and may change the length of the string. The
result may or may not be newly allocated, so copy it before you mutate it.

```scheme
(string-upcase "hello, world")  ;=> "HELLO, WORLD"
(string-downcase "ÀB")          ;=> "àb"
(string-upcase "straße")        ;=> "STRASSE"
(string-upcase "ﬁ")             ;=> "FI"
(string-length (string-downcase "İ"))  ;=> 2
```

In the last example, `İ` (U+0130) lowercases to `i` followed by U+0307 COMBINING
DOT ABOVE, because the Turkish mapping to plain `i` is locale-specific.

see: char-upcase, string-foldcase

@proc string-foldcase
(string-foldcase string) → string
lib: (scheme char)

Returns a string with the full Unicode case folding applied to each character.

The result is meant to be used as a key for case-insensitive lookup and
comparison. Folding is different from lowercasing text for display, and for
example `ß` folds to `ss`.

```scheme
(string-foldcase "Hello")       ;=> "hello"
(string-foldcase "Straße")      ;=> "strasse"
(string=? (string-foldcase "STRASSE")
          (string-foldcase "straße"))  ;=> #t
```

see: string-ci=?, char-foldcase
