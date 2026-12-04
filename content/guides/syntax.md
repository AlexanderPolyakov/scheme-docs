---
title: Lexical Syntax
summary: Identifiers, comments, literal syntax for every data type, quote abbreviations, datum labels and reader directives.
group: Language
order: 1
spec: [R7RS §2, §7.1](https://small.r7rs.org/attachment/r7rs.pdf)
---

Scheme source is a sequence of *data* (S-expressions), read by the same reader
that [[read]] exposes. This means every program is also a data structure. For
example, `(+ 1 2)` is read as a list of three elements before it is evaluated.
[[evaluation:]] describes what evaluation does with the data once it is read.

## Tokens and delimiters

Whitespace (space, tab, newline and carriage return) separates tokens. The
delimiters are whitespace, `(`, `)`, `"`, `;` and `|`. A token continues until
the next delimiter, so `(a(b)c)` reads as three elements and `a"b"` reads as a
symbol followed by a string.

Square brackets `[ ]` and braces `{ }` are reserved for future use. Some
implementations, such as Guile, read `[...]` as a list, while others, such as
chibi, treat brackets as identifier characters. Portable code should use only
parentheses.

## Identifiers

An identifier is a sequence of letters, digits and the *extended identifier
characters* `! $ % & * / : < = > ? ^ _ ~ + - . @` that cannot be parsed as a
number. The first character may not be a digit, and non-ASCII letters are
allowed.

```scheme
(symbol? 'list->vector)  ;=> #t
(symbol? '<=?)           ;=> #t
(symbol? '*global*)      ;=> #t
(symbol? 'λ)             ;=> #t
```

The *peculiar identifiers* are the ones that start with `+`, `-` or `.`. They
include the bare `+`, `-` and `...`, and longer names such as `->string` or `-x`
that cannot be read as numbers.

```scheme
(map symbol? '(+ - ... ->x -x))  ;=> (#t #t #t #t #t)
(number? '-1)                    ;=> #t
```

### Identifiers in bars

Any sequence of characters enclosed in `|` is an identifier, including spaces,
parentheses and the empty string. Inside the bars, `\|` is a literal bar and the
string escapes `\x<hex>;`, `\t`, `\n` and so on are recognized.

```scheme
(symbol->string '|hello world|)   ;=> "hello world"
(symbol->string '||)              ;=> ""
(symbol->string '|a\x41;b|)       ;=> "aAb"
(eq? '|abc| 'abc)                 ;=> #t
(string->symbol "two words")      ;=> |two words|
```

[[write]] uses bar syntax when a symbol's name would not otherwise read back as
the same symbol. Guile writes such symbols as `#{two words}#` instead.

### Case sensitivity and `#!fold-case`

Identifiers are case-sensitive, so `Foo`, `foo` and `FOO` are three different
identifiers. This is a change from R5RS, which folded case.

The directive `#!fold-case` makes the reader fold identifiers and character names
to lower case (as by [[string-foldcase]]) for the rest of the file or port, or
until `#!no-fold-case`. The reader treats the directive like a comment, so it
does not produce a datum.

```scheme
(eq? 'Hello 'hello)                                     ;=> #f
(read (open-input-string "#!fold-case (Hello WORLD)"))  ;=> (hello world)
(read (open-input-string "#!fold-case #!no-fold-case Hello"))  ;=> Hello
```

[[include-ci]] includes a file as if it began with `#!fold-case`. chibi's `-f`
option folds case for the whole session.

## Comments

| syntax | extent |
|---|---|
| `; text` | to the end of the line |
| `#\| text \|#` | a block comment, which can be nested |
| `#; datum` | the next datum, however many lines it spans |

```scheme
(+ 1 ; inline comment
   2)                    ;=> 3
(list 1 #| ignored #| nested |# still ignored |# 2)  ;=> (1 2)
(list 1 #;(this whole (list is) skipped) 2)          ;=> (1 2)
(list 1 #; 2 3)                                      ;=> (1 3)
```

During development, `#;` is the usual way to disable a single form. By
convention, a single `;` is used for comments after code on the same line, `;;`
for comments indented to the level of the code, and `;;;` at the start of a line
for section headings.

## Booleans

`#t` and `#true` are the true value, and `#f` and `#false` are the false value.
[[write]] uses the short forms. Booleans are self-evaluating.

```scheme
#true                    ;=> #t
(eq? #false #f)          ;=> #t
(boolean? '#t)           ;=> #t
```

## Numbers

| syntax | value |
|---|---|
| `42`, `-7`, `+5` | exact integers |
| `1/3`, `-22/7`, `6/4` | exact rationals, normalized (`6/4` reads as `3/2`) |
| `3.14`, `.5`, `1.`, `-0.0` | inexact reals |
| `1e3`, `1.5e-3` | inexact, with exponent |
| `+inf.0`, `-inf.0`, `+nan.0`, `-nan.0` | infinities and NaN |
| `1+2i`, `+i`, `1.5-0.5i` | complex numbers (rectangular) |
| `1@3.14` | complex number in polar form (magnitude `@` angle) |

A literal with a decimal point or an exponent is inexact, and a literal without
either is exact. Prefixes change the radix and the exactness. A number may have
at most one radix prefix and one exactness prefix, in either order, and the
prefix letters are case-insensitive.

| prefix | meaning |
|---|---|
| `#b` | binary |
| `#o` | octal |
| `#d` | decimal (default) |
| `#x` | hexadecimal |
| `#e` | exact |
| `#i` | inexact |

```scheme
#xff                     ;=> 255
#XFF                     ;=> 255
#b-1010                  ;=> -10
#o17                     ;=> 15
#x1/2                    ;=> 1/2
#e1.5                    ;=> 3/2
#e1e3                    ;=> 1000
#i3/4                    ;=> 0.75
#x#e10                   ;=> 16
#e#x10                   ;=> 16
6/4                      ;=> 3/2
1.                       ;=> 1.0
.5                       ;=> 0.5
```

Decimal points and exponents are only valid in radix 10. A token with a digit
outside the radix, or any other malformed number, is not read as a number.
Depending on the token, it is read as a symbol or causes a read error.

```scheme
(string->number "#b102")   ;=> #f
(string->number "1/0")     ;=> #f
(string->number "1e2")     ;=> 100.0
(string->number "#e0.25")  ;=> 1/4
```

[[numbers:]] describes the full numeric syntax and the procedures that convert
between numbers and strings.

## Characters

A character is written `#\` followed by the character, a name, or `x` and a hex
scalar value.

```scheme
#\a                      ;=> #\a
#\A                      ;=> #\A
#\(                      ;=> #\(
#\λ                      ;=> #\λ
#\x41                    ;=> #\A
#\x3bb                   ;=> #\λ
#\x                      ;=> #\x
(char->integer #\space)  ;=> 32
```

`#\x` on its own is the letter x, but `#\x` followed by hex digits is a scalar
value. The character after `#\` must be followed by a delimiter, so `#\ab` is an
error and is not read as `#\a` followed by `b`.

| name | character | code point |
|---|---|---|
| `#\alarm` | bell | U+0007 |
| `#\backspace` | backspace | U+0008 |
| `#\delete` | delete | U+007F |
| `#\escape` | escape | U+001B |
| `#\newline` | line feed | U+000A |
| `#\null` | null | U+0000 |
| `#\return` | carriage return | U+000D |
| `#\space` | space | U+0020 |
| `#\tab` | tab | U+0009 |

```scheme
(map char->integer (list #\alarm #\null #\delete #\escape))  ;=> (7 0 127 27)
(char=? #\x20 #\space)   ;=> #t
```

Guile writes `#\null` as `#\nul` and `#\escape` as `#\esc`, and accepts both
spellings on input.

## Strings

Strings are enclosed in double quotes. Inside a string, a backslash introduces
one of the following escapes.

| escape | meaning |
|---|---|
| `\a` | alarm, U+0007 |
| `\b` | backspace, U+0008 |
| `\t` | tab |
| `\n` | line feed |
| `\r` | carriage return |
| `\"` | double quote |
| `\\` | backslash |
| `\|` | vertical bar |
| `\x<hex>;` | the character with that scalar value (the `;` is required) |
| `\` then a line end | a line continuation, which skips the backslash, the line ending and the leading whitespace of the next line |

```scheme
(string-length "a\tb")   ;=> 3
(string->list "\x41;\x3bb;")  ;=> (#\A #\λ)
(string-length "\\")     ;=> 1
"one \
   two"                  ;=> "one two"
"line1
line2"                   ;=> "line1\nline2"
```

A literal newline inside a string is part of the string. It is an error for a
backslash to be followed by any character not listed above. String literals are
constants and must not be mutated (see [[strings:]]).

## Lists and pairs

A list is written as its elements in parentheses. A pair whose cdr is not a list
is written with a dot surrounded by whitespace. The reader treats
`(a . (b c))` and `(a b c)` as the same datum.

```scheme
'(1 2 3)                 ;=> (1 2 3)
'(1 . 2)                 ;=> (1 . 2)
'(1 2 . 3)               ;=> (1 2 . 3)
'(a . (b . (c . ())))    ;=> (a b c)
'()                      ;=> ()
```

Exactly one datum must follow the dot, and at least one must precede it, so
`(a . b c)` and `( . a)` are read errors. The empty list must be quoted as `'()`
when it is evaluated, because an unquoted `()` is an error in R7RS.

## Vectors and bytevectors

A vector is written as its elements between `#(` and `)`, and a bytevector as
exact integers from 0 to 255 between `#u8(` and `)`. Both are self-evaluating in
R7RS, so the quote is optional. The elements of a vector literal are not
evaluated.

```scheme
#(1 2 3)                 ;=> #(1 2 3)
#(a (+ 1 2))             ;=> #(a (+ 1 2))
'#(1 2 3)                ;=> #(1 2 3)
#u8(0 127 255)           ;=> #u8(0 127 255)
(bytevector-u8-ref #u8(10 20) 1)  ;=> 20
#()                      ;=> #()
```

## Quote abbreviations

Four prefixes are abbreviations for two-element lists.

| abbreviation | reads as |
|---|---|
| `'datum` | `(quote datum)` |
| `` `datum `` | `(quasiquote datum)` |
| `,datum` | `(unquote datum)` |
| `,@datum` | `(unquote-splicing datum)` |

```scheme
''a                      ;=> (quote a)
(car ''a)                ;=> quote
'`(a ,b ,@c)             ;=> (quasiquote (a (unquote b) (unquote-splicing c)))
(equal? ''x '(quote x))  ;=> #t
```

The printed form of `(quote a)` may be either `'a` or `(quote a)`, and both read
back as the same datum. [[quote]] and [[quasiquote]] describe what these forms do
when evaluated.

## Datum labels

`#n=` labels the next datum, and `#n#` refers to it, where *n* is a decimal
integer. Labels allow shared and circular structure in literals and in data
read by [[read]]. A label's scope is the outermost datum in which it appears.

```scheme skip=guile
(define shared '(#0=(x y) #0#))
(eq? (car shared) (cadr shared))   ;=> #t
(define ring '#1=(a b . #1#))
(list-ref ring 5)                  ;=> b
(list? ring)                       ;=> #f
```

[[write]] uses datum labels when it prints circular structure, and
[[write-shared]] also uses them for structure that is shared but not circular.
[[write-simple]] never uses them, so it loops forever on cycles.

> **Portability:** Guile 3.0 does not read datum labels, so `#0=` is a read error
> there.

## Directives

`#!fold-case` and `#!no-fold-case` are the only directives R7RS defines. Apart
from their effect on case folding, the reader treats them as comments.

The standard does not cover shebang lines for executable scripts. chibi skips a
`#!` line at the start of a file. Guile reads everything from `#!` up to the next
`!#` as a block comment, so a Guile script needs the closing `!#`, which chibi
then rejects. A script meant for both implementations is therefore run as
`chibi-scheme file.scm` or `guile --r7rs file.scm` instead of being executed
directly.

```scheme no-test
#!/usr/bin/env -S guile --r7rs
!#
(import (scheme base) (scheme write))
(display "hello")
(newline)
```

## Expressions versus data

Not every datum is a valid expression. An unquoted list is evaluated as a
procedure call or a special form, and a symbol is evaluated as a variable
reference. The literal types (booleans, numbers, characters, strings, vectors and
bytevectors) evaluate to themselves, so only a list or symbol that is meant as
data needs to be quoted.

```scheme
"text"                   ;=> "text"
#\a                      ;=> #\a
(quote (1 2))            ;=> (1 2)
(1 2)                    ;=> error
undefined-variable       ;=> error
```
