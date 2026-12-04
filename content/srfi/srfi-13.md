---
title: "SRFI 13: String Library"
summary: Index-based string searching, trimming, padding, comparison, folding and joining, with substring arguments throughout.
group: Strings & characters
order: 1
lib: (srfi 13)
spec: [SRFI 13](https://srfi.schemers.org/srfi-13/srfi-13.html)
imports: (srfi 13), (srfi 14)
links: srfi-14, srfi-130, strings
---

SRFI 13 is the string library from the R5RS era. It provides procedures for
searching, trimming, padding, prefix tests, case mapping, folds, joining and
tokenizing. Strings are treated as sequences of code points. No operation is
locale-sensitive, and strings are compared code point by code point instead of
by collation. The SRFI has been final since 2000.

It has been replaced by [[srfi-130:]], which is cursor-based, and SRFI 152, which
is index-based and uses the R7RS names, so new code should use one of those.
Among the tested implementations, only Guile provides SRFI 13, and chibi
provides SRFI 130 instead.

```scheme
(string-join '("usr" "local" "bin") "/")  ;=> "usr/local/bin"
(string-index "key=value" #\=)            ;=> 3
(string-trim-both "  padded  ")           ;=> "padded"
(string-tokenize "split these  words")    ;=> ("split" "these" "words")
```

## Substring arguments

Almost every procedure takes optional trailing *start* and *end* arguments
that restrict it to the half-open range `[start, end)` of the string. They
default to `0` and the length of the string. You can supply *start* alone or
both arguments, but not *end* alone. Procedures that take two strings accept
*start1 end1 start2 end2*. Indices in results always count from the beginning
of the whole string, even when a range is given. It is an error unless
`0 <= start <= end <= (string-length s)`, and Guile raises an error in that case.

```scheme
(string-index "a.b.c" #\. 2)          ;=> 3
(string-contains "banana" "ana" 2)    ;=> 3
(string= "abcdef" "cd" 2 4)           ;=> #t
```

## Character criteria

An argument named *criterion* (*char/char-set/pred* in the SRFI) selects
characters, and it can be one of three things:

- A character, which matches characters that are [[char=?]] to it.
- A [[srfi-14:]] char-set, which matches the characters it contains.
- A procedure, which is applied to each character as a predicate.

Where a criterion is optional, as in trimming and tokenizing, the default is a
SRFI 14 set such as `char-set:whitespace`.

```scheme
(string-count "banana" #\a)                ;=> 3
(string-count "a1b22" char-set:digit)      ;=> 3
(string-count "a1b22" char-alphabetic?)    ;=> 2
```

## Shared storage

Procedures marked "may share" (`substring/shared`, `string-take`, `string-trim`,
`string-pad`, `string-filter`, the `/shared` variants, and others) are allowed to
return the argument itself or a string that shares storage with it. You should not
mutate such a result or rely on getting a fresh string. `string-copy`,
`string-append` and `string-concatenate` always allocate a new string.

## Conflicts with R7RS

SRFI 13 re-exports names that `(scheme base)` and `(scheme char)` also export.

| Names | Relation to R7RS |
|---|---|
| `string?` `make-string` `string` `string-length` `string-ref` `string-set!` `string-append` `list->string` | Same procedures. |
| `string->list` `string-copy` `string-copy!` `string-fill!` | The signature and behaviour are the same, because R7RS added the same *start*/*end* arguments. |
| `string-map` `string-for-each` | Incompatible. The R7RS versions take several strings, and the SRFI 13 versions take one string and *start*/*end*. |
| `string-upcase` `string-downcase` | SRFI 13 adds *start*/*end* and uses only 1-to-1 case mappings. |

SRFI 13 has no `string=?`, `string<?` or `substring`. Its comparisons are named
`string=`, `string<` and so on, and they take exactly two strings. `string-join`
is not in R7RS, but SRFI 130 and SRFI 152 define it with the same arguments.

R7RS makes it an error to import one identifier from two libraries with different
bindings. Guile accepts such an import with a warning and uses the binding from
the later import, so after `(import (scheme base) (srfi 13))`, `string-map` is the
SRFI 13 version. It is better to make the choice explicit, as in the following
example.

```scheme no-test
(import (except (scheme base) string-map string-for-each)
        (except (scheme char) string-upcase string-downcase)
        (srfi 13))
;; or keep R7RS's and rename SRFI 13's
(import (scheme base) (prefix (only (srfi 13) string-map) s13:))
```

The examples on this page import `(srfi 13)` last, so its bindings are the ones
in effect.

## Predicates

@proc string?
(string? obj) → boolean

Returns `#t` if *obj* is a string.

This is the same procedure as [[strings:string?]].

```scheme
(string? "")           ;=> #t
(string? #\a)          ;=> #f
(string? 'abc)         ;=> #f
```

@proc string-null?
(string-null? string) → boolean

Returns `#t` if *string* is the empty string.

```scheme
(string-null? "")      ;=> #t
(string-null? " ")     ;=> #f
```

@proc string-every
(string-every criterion string [start [end]]) → obj
(string-any criterion string [start [end]]) → obj
alias: string-any

Tests whether every (or any) character in the range satisfies *criterion*.

Characters are tested from left to right. When *criterion* is a predicate, the
result is a value returned by the predicate, so `string-any` returns the first
true value and `string-every` returns the value of the last application. On an
empty range, `string-every` returns `#t` and `string-any` returns `#f`. The last
application is a tail call. The names have no `?` because the result is not
necessarily a boolean.

```scheme
(string-every char-numeric? "123")                    ;=> #t
(string-every char-alphabetic? "ab1")                 ;=> #f
(string-every #\a "")                                 ;=> #t
(string-any char-set:digit "ab1")                     ;=> #t
(string-any #\a "")                                   ;=> #f
(string-any (lambda (c) (and (char-numeric? c) c)) "ab1")  ;=> #\1
(string-every char->integer "ab")                     ;=> 98
```

## Constructors

@proc make-string
(make-string k [char]) → string

Returns a newly allocated string of length *k*, filled with *char*.

This is the same procedure as [[strings:make-string]]. If *char* is omitted, the
contents are unspecified.

```scheme
(make-string 3 #\x)              ;=> "xxx"
(make-string 0 #\x)              ;=> ""
(string-length (make-string 2))  ;=> 2
```

@proc string
(string char ...) → string

Returns a newly allocated string of its arguments.

This is the same procedure as [[strings:string]].

```scheme
(string #\a #\b)       ;=> "ab"
(string)               ;=> ""
```

@proc string-tabulate
(string-tabulate proc k) → string

Returns a string of length *k* whose character at index *i* is `(proc i)`.

The order in which *proc* is applied to the indices is unspecified. Unlike
[[make-string]], this procedure takes the procedure as its first argument.

```scheme
(string-tabulate (lambda (i) (integer->char (+ i 65))) 3)  ;=> "ABC"
(string-tabulate (lambda (i) (if (even? i) #\x #\o)) 5)    ;=> "xoxox"
(string-tabulate (lambda (i) #\a) 0)                       ;=> ""
```

## List & string conversion

@proc string->list
(string->list string [start [end]]) → list

Returns a newly allocated list of the characters of *string* in the range.

This is the same procedure as [[strings:string->list]].

```scheme
(string->list "abc")       ;=> (#\a #\b #\c)
(string->list "hello" 2)   ;=> (#\l #\l #\o)
(string->list "abc" 1 2)   ;=> (#\b)
```

@proc list->string
(list->string list) → string

Returns a newly allocated string of the characters in *list*.

This is the same procedure as [[strings:list->string]]. It is an error if an element is not a character.

```scheme
(list->string '(#\a #\b))  ;=> "ab"
(list->string '())         ;=> ""
```

@proc reverse-list->string
(reverse-list->string list) → string

Returns a string of the characters in *list* in reverse order.

This is equivalent to `(list->string (reverse list))`, but it does not build the
intermediate list. It is useful at the end of a loop that accumulates characters
with [[cons]].

```scheme
(reverse-list->string '(#\a #\B #\c))  ;=> "cBa"
(reverse-list->string '())             ;=> ""
```

see: string-concatenate-reverse

@proc string-join
(string-join list [delimiter [grammar]]) → string

Concatenates the strings in *list*, placing *delimiter* according to *grammar*.

*delimiter* defaults to `" "`. *grammar* is one of the following symbols:

- `infix`, the default, places the delimiter between elements. With `infix`,
  `'()` and `'("")` both give `""`.
- `strict-infix` is like `infix`, but an error is signalled for an empty list.
- `suffix` places the delimiter after every element.
- `prefix` places the delimiter before every element.

```scheme
(string-join '("foo" "bar" "baz"))              ;=> "foo bar baz"
(string-join '("foo" "bar" "baz") ":")          ;=> "foo:bar:baz"
(string-join '("a" "b") "\n" 'suffix)           ;=> "a\nb\n"
(string-join '("usr" "bin") "/" 'prefix)        ;=> "/usr/bin"
(string-join '() ":")                           ;=> ""
(string-join '("") ":" 'suffix)                 ;=> ":"
(string-join '() ":" 'strict-infix)             ;=> error
```

see: string-tokenize, string-concatenate

## Selection

@proc string-length
(string-length string) → k

Returns the number of characters in *string*.

This is the same procedure as [[strings:string-length]].

```scheme
(string-length "abc")  ;=> 3
(string-length "")     ;=> 0
```

@proc string-ref
(string-ref string k) → char

Returns the character at index *k* of *string*.

This is the same procedure as [[strings:string-ref]]. It is an error if *k* is not a valid index.

```scheme
(string-ref "abc" 1)   ;=> #\b
(string-ref "abc" 3)   ;=> error
```

@proc string-copy
(string-copy string [start [end]]) → string

Returns a newly allocated copy of the range of *string*.

This is the same procedure as [[strings:string-copy]]. The result is never `eq?`
to *string*, so if you do not need a copy, use [[substring/shared]] instead.

```scheme
(string-copy "Beta substitution")       ;=> "Beta substitution"
(string-copy "Beta substitution" 1 10)  ;=> "eta subst"
(string-copy "Beta substitution" 5)     ;=> "substitution"
(let ((s "abc")) (eq? s (string-copy s)))  ;=> #f
```

@proc substring/shared
(substring/shared string start [end]) → string

Returns the characters of *string* in `[start, end)`, possibly sharing storage with *string*.

Unlike R7RS `substring`, this procedure makes *end* optional, but *start* is
still required. When the range covers the whole string, it is unspecified
whether the result is `eq?` to *string*.

```scheme
(substring/shared "hello" 1 3)   ;=> "el"
(substring/shared "hello" 1)     ;=> "ello"
(substring/shared "hello")       ;=> error
```

see: string-copy

@proc string-copy!
(string-copy! to at from [start [end]]) → unspecified

Copies the range of *from* into *to*, starting at index *at*.

This is the same procedure as [[strings:string-copy!]]. Overlapping copies within one string work
correctly. It is an error if the copied characters do not fit in *to*.

```scheme
(let ((s (make-string 5 #\x)))
  (string-copy! s 1 "abc")
  s)                                ;=> "xabcx"
(let ((s (string-copy "abcdef")))
  (string-copy! s 2 s 0 3)
  s)                                ;=> "ababcf"
(string-copy! (make-string 2) 0 "abc")  ;=> error
```

@proc string-take
(string-take string k) → string
(string-take-right string k) → string
alias: string-take-right

Returns the first (or last) *k* characters of *string*.

The result may share storage with *string*. It is an error if *k* exceeds the length.

```scheme
(string-take "Pete Szilagyi" 6)     ;=> "Pete S"
(string-take-right "Beta rules" 5)  ;=> "rules"
(string-take "abc" 0)               ;=> ""
(string-take "foo" 37)              ;=> error
```

see: string-drop, substring/shared

@proc string-drop
(string-drop string k) → string
(string-drop-right string k) → string
alias: string-drop-right

Returns *string* without its first (or last) *k* characters.

The result may share storage with *string*. It is an error if *k* exceeds the length.

```scheme
(string-drop "Pete Szilagyi" 6)     ;=> "zilagyi"
(string-drop-right "Beta rules" 5)  ;=> "Beta "
(string-drop "abc" 3)               ;=> ""
(string-drop-right "abc" 4)         ;=> error
```

see: string-take

@proc string-pad
(string-pad string k [char [start [end]]]) → string
(string-pad-right string k [char [start [end]]]) → string
alias: string-pad-right

Returns the range of *string* padded or truncated to exactly *k* characters.

`string-pad` pads on the left, and when the range is longer than *k*, it keeps
the rightmost *k* characters. `string-pad-right` pads and truncates on the
right. *char* defaults to `#\space`. The result may share storage with *string*.

```scheme
(string-pad "325" 5)               ;=> "  325"
(string-pad "325" 5 #\0)           ;=> "00325"
(string-pad "8871325" 5)           ;=> "71325"
(string-pad-right "ab" 4 #\.)      ;=> "ab.."
(string-pad-right "8871325" 5)     ;=> "88713"
(string-pad "abcdef" 5 #\- 1 4)    ;=> "--bcd"
```

@proc string-trim
(string-trim string [criterion [start [end]]]) → string
(string-trim-right string [criterion [start [end]]]) → string
(string-trim-both string [criterion [start [end]]]) → string
alias: string-trim-right, string-trim-both

Returns the range of *string* without leading, trailing, or both leading and trailing characters matching *criterion*.

*criterion* defaults to `char-set:whitespace`. The result covers only the range,
so characters outside `[start, end)` are dropped too. The result may share
storage with *string*.

```scheme
(string-trim "  x  ")                       ;=> "x  "
(string-trim-right "  x  ")                 ;=> "  x"
(string-trim-both "  The outlook wasn't brilliant,  \n\r")
                                            ;=> "The outlook wasn't brilliant,"
(string-trim "xxabcxx" #\x)                 ;=> "abcxx"
(string-trim-right "abc123" char-numeric?)  ;=> "abc"
(string-trim-both "  ")                     ;=> ""
(string-trim "  ab  " char-whitespace? 1 5) ;=> "ab "
```

## Modification

@proc string-set!
(string-set! string k char) → unspecified

Stores *char* at index *k* of *string*.

This is the same procedure as [[strings:string-set!]]. It is an error if *string* is a literal constant.

```scheme
(let ((s (make-string 3 #\*)))
  (string-set! s 0 #\?)
  s)                     ;=> "?**"
```

@proc string-fill!
(string-fill! string char [start [end]]) → unspecified

Stores *char* in every position of the range of *string*.

This is the same procedure as [[strings:string-fill!]].

```scheme
(let ((s (make-string 3 #\a)))
  (string-fill! s #\b 1)
  s)                     ;=> "abb"
```

## Comparison

@proc string-compare
(string-compare string1 string2 proc< proc= proc> [start1 [end1 [start2 [end2]]]]) → obj
(string-compare-ci string1 string2 proc< proc= proc> [start1 [end1 [start2 [end2]]]]) → obj
alias: string-compare-ci

Calls *proc<*, *proc=* or *proc>* on the mismatch index, according to how *string1* compares with *string2*.

The mismatch index is the first index in *string1* at which the strings differ,
and for *proc=* it is *end1*. It is always an index into *string1* that counts
from the start of the string, even when a range is given. The result is the
value returned by the procedure that was called. `string-compare-ci` folds case
with `(char-downcase (char-upcase c))`.

```scheme
(define (cmp a b)
  (string-compare a b
                  (lambda (i) (list '< i))
                  (lambda (i) (list '= i))
                  (lambda (i) (list '> i))))
(cmp "abc" "abd")                  ;=> (< 2)
(cmp "abd" "abc")                  ;=> (> 2)
(cmp "ab" "abc")                   ;=> (< 2)
(cmp "abc" "abc")                  ;=> (= 3)
(string-compare "The cat in the hat" "abcdefgh"
                values values values
                4 6 2 4)           ;=> 5
```

@proc string=
(string= string1 string2 [start1 [end1 [start2 [end2]]]]) → boolean
(string<> string1 string2 [start1 [end1 [start2 [end2]]]]) → boolean
(string< string1 string2 [start1 [end1 [start2 [end2]]]]) → boolean
(string> string1 string2 [start1 [end1 [start2 [end2]]]]) → boolean
(string<= string1 string2 [start1 [end1 [start2 [end2]]]]) → boolean
(string>= string1 string2 [start1 [end1 [start2 [end2]]]]) → boolean
alias: string<>, string<, string>, string<=, string>=

Compares two strings lexicographically by code point.

`string<>` means "not equal". A proper prefix is less than the longer string.
Unlike R7RS [[strings:string=?]], these procedures take exactly two strings. Any
extra arguments are range indices, so passing a third string is an error.

```scheme
(string= "abc" "abc")            ;=> #t
(string<> "abc" "abd")           ;=> #t
(string< "abc" "abcd")           ;=> #t
(string< "Z" "a")                ;=> #t
(string<= "abc" "abc")           ;=> #t
(string>= "abc" "abd")           ;=> #f
(string< "abc" "abd" 0 2 0 2)    ;=> #f
(string= "a" "a" "a")            ;=> error
```

see: string-ci=, string-compare

@proc string-ci=
(string-ci= string1 string2 [start1 [end1 [start2 [end2]]]]) → boolean
(string-ci<> string1 string2 [start1 [end1 [start2 [end2]]]]) → boolean
(string-ci< string1 string2 [start1 [end1 [start2 [end2]]]]) → boolean
(string-ci> string1 string2 [start1 [end1 [start2 [end2]]]]) → boolean
(string-ci<= string1 string2 [start1 [end1 [start2 [end2]]]]) → boolean
(string-ci>= string1 string2 [start1 [end1 [start2 [end2]]]]) → boolean
alias: string-ci<>, string-ci<, string-ci>, string-ci<=, string-ci>=

Compares two strings lexicographically, ignoring case.

Each character is folded with `(char-downcase (char-upcase c))`. This is a 1-to-1
mapping, so `"ß"` is not equal to `"SS"`.

```scheme
(string-ci= "ABC" "abc")         ;=> #t
(string-ci< "Z" "a")             ;=> #f
(string-ci<> "abc" "ABC")        ;=> #f
(string-ci<= "a" "A")            ;=> #t
(string-ci= "Straße" "STRASSE")  ;=> #f
```

@proc string-hash
(string-hash string [bound [start [end]]]) → k
(string-hash-ci string [bound [start [end]]]) → k
alias: string-hash-ci

Returns a hash code for the range of *string*, in `[0, bound)`.

Strings that are [[string=]] have the same hash code, and for `string-hash-ci`,
so do strings that are [[string-ci=]]. If *bound* is `0` or omitted, the range is
an implementation-defined default.

```scheme
(< (string-hash "abc" 10) 10)                               ;=> #t
(= (string-hash "abc" 100) (string-hash (string #\a #\b #\c) 100))  ;=> #t
(= (string-hash-ci "ABC" 100) (string-hash-ci "abc" 100))  ;=> #t
```

```scheme skip=guile
(exact-integer? (string-hash "abc" 0))  ;=> #t
```

> **Portability:** Guile signals an error when *bound* is `0`, so portable code
> should omit *bound* instead.

## Prefixes & suffixes

@proc string-prefix-length
(string-prefix-length string1 string2 [start1 [end1 [start2 [end2]]]]) → k
(string-suffix-length string1 string2 [start1 [end1 [start2 [end2]]]]) → k
(string-prefix-length-ci string1 string2 [start1 [end1 [start2 [end2]]]]) → k
(string-suffix-length-ci string1 string2 [start1 [end1 [start2 [end2]]]]) → k
alias: string-suffix-length, string-prefix-length-ci, string-suffix-length-ci

Returns the length of the longest common prefix (or suffix) of the two ranges.

The `-ci` variants fold case as [[string-ci=]] does.

```scheme
(string-prefix-length "abcde" "abxyz")     ;=> 2
(string-suffix-length "xyzab" "uvab")      ;=> 2
(string-prefix-length-ci "ABc" "abd")      ;=> 2
(string-prefix-length "abc" "xyz")         ;=> 0
(string-prefix-length "xxabcd" "abce" 2)   ;=> 3
```

@proc string-prefix?
(string-prefix? string1 string2 [start1 [end1 [start2 [end2]]]]) → boolean
(string-suffix? string1 string2 [start1 [end1 [start2 [end2]]]]) → boolean
(string-prefix-ci? string1 string2 [start1 [end1 [start2 [end2]]]]) → boolean
(string-suffix-ci? string1 string2 [start1 [end1 [start2 [end2]]]]) → boolean
alias: string-suffix?, string-prefix-ci?, string-suffix-ci?

Returns `#t` if *string1* is a prefix (or suffix) of *string2*.

The candidate prefix (or suffix) is the first argument. The `-ci` variants fold
case as [[string-ci=]] does.

```scheme
(string-prefix? "ab" "abc")            ;=> #t
(string-prefix? "abc" "ab")            ;=> #f
(string-suffix? ".scm" "main.scm")     ;=> #t
(string-prefix-ci? "AB" "abc")         ;=> #t
(string-prefix? "" "abc")              ;=> #t
(string-prefix? "ab" "xxabc" 0 2 2)    ;=> #t
```

## Searching

@proc string-index
(string-index string criterion [start [end]]) → k or #f
(string-index-right string criterion [start [end]]) → k or #f
alias: string-index-right

Returns the index of the first (or last) character in the range that matches *criterion*, or `#f`.

`string-index` scans upward from *start*, and `string-index-right` scans downward
from `end - 1`. The string comes before *criterion*, which is the reverse of the
argument order of [[string-any]] and [[string-filter]].

```scheme
(string-index "hello" #\l)              ;=> 2
(string-index-right "hello" #\l)        ;=> 3
(string-index "hello" #\z)              ;=> #f
(string-index "a b" char-set:whitespace) ;=> 1
(string-index "hello" #\l 3)            ;=> 3
(string-index-right "hello" #\l 0 3)    ;=> 2
```

@proc string-skip
(string-skip string criterion [start [end]]) → k or #f
(string-skip-right string criterion [start [end]]) → k or #f
alias: string-skip-right

Returns the index of the first (or last) character in the range that does not match *criterion*, or `#f`.

This is the complement of [[string-index]].

```scheme
(string-skip "   abc" #\space)                    ;=> 3
(string-skip-right "abc   " char-set:whitespace)  ;=> 2
(string-skip "aaa" #\a)                           ;=> #f
```

@proc string-count
(string-count string criterion [start [end]]) → k

Returns the number of characters in the range that match *criterion*.

```scheme
(string-count "banana" #\a)            ;=> 3
(string-count "a1b2" char-numeric? 2)  ;=> 1
(string-count "" #\a)                  ;=> 0
```

@proc string-contains
(string-contains string1 string2 [start1 [end1 [start2 [end2]]]]) → k or #f
(string-contains-ci string1 string2 [start1 [end1 [start2 [end2]]]]) → k or #f
alias: string-contains-ci

Returns the index in *string1* where *string2* first occurs, or `#f`.

The string to search in is the first argument. A match must lie entirely within
`[start1, end1)`, and the result counts from the beginning of *string1*. An empty
*string2* matches at *start1*. `string-contains-ci` folds case as [[string-ci=]]
does.

```scheme
(string-contains "banana" "ana")                      ;=> 1
(string-contains "banana" "ana" 2)                    ;=> 3
(string-contains "banana" "nan" 0 4)                  ;=> #f
(string-contains "eek -- what a geek." "ee" 12 18)    ;=> 15
(string-contains "abc" "")                            ;=> 0
(string-contains-ci "Hello" "LL")                     ;=> 2
```

## Alphabetic case

@proc string-upcase
(string-upcase string [start [end]]) → string
(string-downcase string [start [end]]) → string
alias: string-downcase

Returns a newly allocated string with the characters of the range converted to upper (or lower) case.

These procedures use the 1-to-1 Unicode case mappings, so the length never
changes, and characters without a single-character mapping, such as `ß`, are left
unchanged. When *start* and *end* are given, the result contains only the range.

```scheme
(string-upcase "hello")          ;=> "HELLO"
(string-downcase "HeLLo")        ;=> "hello"
(string-upcase "straße")         ;=> "STRAßE"
```

```scheme skip=guile
(string-upcase "hello" 1 3)      ;=> "EL"
```

> **Portability:** When given *start* and *end*, Guile returns the whole string
> with only the range converted, so `(string-upcase "hello" 1 3)` returns
> `"hELlo"`. For portable results, call [[substring/shared]] first.

see: string-upcase!, strings:string-upcase

@proc string-upcase!
(string-upcase! string [start [end]]) → unspecified
(string-downcase! string [start [end]]) → unspecified
alias: string-downcase!

Converts the characters of the range of *string* to upper (or lower) case in place.

```scheme
(let ((s (string-copy "hello")))
  (string-upcase! s 1 3)
  s)                             ;=> "hELlo"
(let ((s (string-copy "HELLO")))
  (string-downcase! s)
  s)                             ;=> "hello"
```

@proc string-titlecase
(string-titlecase string [start [end]]) → string
(string-titlecase! string [start [end]]) → unspecified
alias: string-titlecase!

Titlecases each character of the range not preceded by a cased character, and downcases the rest.

A word is a run of cased characters, so digits and apostrophes start new words,
and `"3com"` becomes `"3Com"`. The character before *start* is ignored when
deciding the case of the character at *start*. `string-titlecase` returns a new
string containing only the range, and `string-titlecase!` modifies *string* in
place.

```scheme
(string-titlecase "--capitalize tHIS sentence.")  ;=> "--Capitalize This Sentence."
(string-titlecase "3com makes routers.")          ;=> "3Com Makes Routers."
(string-titlecase "o'neil")                       ;=> "O'Neil"
(let ((s (string-copy "greasy fried chicken")))
  (string-titlecase! s 2)
  s)                                              ;=> "grEasy Fried Chicken"
```

```scheme skip=guile
(string-titlecase "greasy fried chicken" 2)       ;=> "Easy Fried Chicken"
```

> **Portability:** When given *start* and *end*, Guile's `string-titlecase`
> returns the whole string with only the range converted (`"grEasy Fried Chicken"`
> in the example above).

## Reverse & append

@proc string-reverse
(string-reverse string [start [end]]) → string
(string-reverse! string [start [end]]) → unspecified
alias: string-reverse!

Reverses the characters of the range of *string*.

The code points are reversed, so combining characters end up before their base
character. `string-reverse` returns a new string containing only the reversed
range, and `string-reverse!` reverses the range in place.

```scheme
(string-reverse "Able was I ere I saw elba.")  ;=> ".able was I ere I saw elbA"
(string-reverse "")                            ;=> ""
(let ((s (string-copy "hello")))
  (string-reverse! s 1 3)
  s)                                           ;=> "hlelo"
```

```scheme skip=guile
(string-reverse "hello" 1 3)                   ;=> "le"
```

> **Portability:** When given *start* and *end*, Guile's `string-reverse` returns
> the whole string with only the range reversed (`"hlelo"` in the example above).

@proc string-append
(string-append string ...) → string
(string-append/shared string ...) → string
alias: string-append/shared

Returns the concatenation of the arguments.

`string-append` is the same as [[strings:string-append]] and always allocates a
new string. `string-append/shared` may return one of its arguments, for example
when it is given one string or when all but one of the strings are empty.

```scheme
(string-append "foo" "bar")                     ;=> "foobar"
(string-append)                                 ;=> ""
(string-append/shared "a" "b")                  ;=> "ab"
(let ((s "abc")) (eq? s (string-append s)))     ;=> #f
```

@proc string-concatenate
(string-concatenate list) → string
(string-concatenate/shared list) → string
alias: string-concatenate/shared

Returns the concatenation of the strings in *list*.

For long lists, use this instead of `(apply string-append list)`, because a long
list can exceed an implementation's limit on the number of arguments.
`string-concatenate` always allocates a new string, but the `/shared` variant
may return an element of *list*.

```scheme
(string-concatenate '("a" "b" "c"))         ;=> "abc"
(string-concatenate '())                    ;=> ""
(string-concatenate/shared '("a" "b"))      ;=> "ab"
```

@proc string-concatenate-reverse
(string-concatenate-reverse list [final [end]]) → string
(string-concatenate-reverse/shared list [final [end]]) → string
alias: string-concatenate-reverse/shared

Returns the concatenation of the strings in *list* in reverse order, followed by *final*.

This is equivalent to `(string-concatenate (reverse (cons (substring/shared final 0 end) list)))`.
*final* defaults to `""` and *end* to the length of *final*. This procedure is
useful at the end of a loop that accumulates chunks with [[cons]], where *final*
is a partly filled buffer.

```scheme
(string-concatenate-reverse '("c" "b" "a"))       ;=> "abc"
(string-concatenate-reverse '("c" "b") "a")       ;=> "bca"
(string-concatenate-reverse '(" must be" "Hello, I") " going.XXXX" 7)
                                                  ;=> "Hello, I must be going."
```

see: reverse-list->string

## Fold, unfold & map

@proc string-map
(string-map proc string [start [end]]) → string
(string-map! proc string [start [end]]) → unspecified
alias: string-map!

Applies *proc* to each character of the range and collects the resulting characters.

`string-map` returns a new string containing only the range, and `string-map!`
stores the results back into *string*. The order of application is unspecified.
Unlike R7RS [[strings:string-map]], this procedure takes one string. A second
string would be taken as *start*, which is an error.

```scheme
(string-map char-upcase "abc")         ;=> "ABC"
(string-map char-upcase "abcdef" 2 4)  ;=> "CD"
(let ((s (string-copy "abcdef")))
  (string-map! char-upcase s 2 4)
  s)                                   ;=> "abCDef"
(string-map (lambda (a b) a) "ab" "cd")  ;=> error
```

@proc string-fold
(string-fold kons knil string [start [end]]) → obj
(string-fold-right kons knil string [start [end]]) → obj
alias: string-fold-right

Folds *kons* over the characters of the range, left to right (or right to left).

*kons* is called as `(kons char acc)` with *knil* as the initial accumulator.
`string-fold` computes `(kons s[end-1] … (kons s[start] knil))`, and
`string-fold-right` computes `(kons s[start] … (kons s[end-1] knil))`. Both
iterate in constant stack space.

```scheme
(string-fold cons '() "abc")                ;=> (#\c #\b #\a)
(string-fold-right cons '() "abc")          ;=> (#\a #\b #\c)
(string-fold (lambda (c n) (if (char-upper-case? c) (+ n 1) n))
             0 "Hello World")               ;=> 2
(string-fold cons '() "abcd" 1 3)           ;=> (#\c #\b)
(string-fold cons '() "")                   ;=> ()
```

@proc string-unfold
(string-unfold stop? mapper successor seed [base [make-final]]) → string

Builds a string from left to right, adding one character per seed until `(stop? seed)` is true.

Each seed contributes the character `(mapper seed)`, and the next seed is
`(successor seed)`. *base*, which defaults to `""`, is added to the front.
*make-final* is applied to the terminating seed and its result is added to the
end, and by default it returns `""`. The result shares no storage with *base* or
the final string.

```scheme
(string-unfold null? car cdr '(#\a #\b))        ;=> "ab"
(string-unfold (lambda (n) (> n 5))
               (lambda (n) (integer->char (+ 48 n)))
               (lambda (n) (+ n 1))
               1)                               ;=> "12345"
(string-unfold (lambda (i) (= i 3))
               (lambda (i) (integer->char (+ i 97)))
               (lambda (i) (+ i 1))
               0 "<" (lambda (i) ">"))          ;=> "<abc>"
```

see: string-unfold-right, string-tabulate

@proc string-unfold-right
(string-unfold-right stop? mapper successor seed [base [make-final]]) → string

Builds a string from right to left, placing each new character before the previous ones.

The arguments are as for [[string-unfold]], except that *base* (default `""`)
becomes the rightmost part and the result of *make-final* becomes the leftmost.

```scheme
(define (digits n)
  (string-unfold-right zero?
                       (lambda (n) (integer->char (+ 48 (remainder n 10))))
                       (lambda (n) (quotient n 10))
                       n))
(digits 1234)                                    ;=> "1234"
(digits 0)                                       ;=> ""
(string-unfold-right null? car cdr '(#\a #\b))   ;=> "ba"
```

@proc string-for-each
(string-for-each proc string [start [end]]) → unspecified

Applies *proc* to each character of the range, from left to right.

Unlike R7RS [[strings:string-for-each]], this procedure takes one string. A
second string would be taken as *start*, which is an error.

```scheme
(string-for-each (lambda (c) (write c)) "abc")  ;-| #\a#\b#\c
(string-for-each display "abc" 1)               ;-| bc
```

@proc string-for-each-index
(string-for-each-index proc string [start [end]]) → unspecified

Applies *proc* to each index of the range, in increasing order.

```scheme
(string-for-each-index (lambda (i) (write i)) "abc")      ;-| 012
(string-for-each-index (lambda (i) (write i)) "abcde" 1 3)  ;-| 12
```

## Replicate & rotate

@proc xsubstring
(xsubstring string from [to [start [end]]]) → string

Returns the characters at indices `[from, to)` of the range of *string* repeated infinitely in both directions.

Index `0` is the first character of the range, and negative indices count back
from it. *to* defaults to `from + (end - start)`, which gives a rotation. It is
an error if the range is empty, unless *from* equals *to*.

```scheme
(xsubstring "abcdef" 2)             ;=> "cdefab"
(xsubstring "abcdef" -2)            ;=> "efabcd"
(xsubstring "abc" 0 7)              ;=> "abcabca"
(xsubstring "abc" -1 2)             ;=> "cab"
(xsubstring "abc" 1 1 1 1)          ;=> ""
(xsubstring "abc" 1 2 1 1)          ;=> error
```

```scheme skip=guile
(xsubstring "abcdefg" 0 7 3 6)      ;=> "defdefd"
(xsubstring "abcdefg" 1 4 3 6)      ;=> "efd"
```

> **Portability:** Guile ignores *start* when it is not `0` and repeats a
> substring of the right length taken from index `0`, so the first example
> returns `"abcabca"`. For portable results, extract the range with
> [[substring/shared]] first.

@proc string-xcopy!
(string-xcopy! target at string from [to [start [end]]]) → unspecified

Writes `(xsubstring string from to start end)` into *target* starting at index *at*.

It is an error if *target* and *string* are the same string or share storage,
or if the result does not fit in *target*.

```scheme
(let ((s (make-string 7 #\-)))
  (string-xcopy! s 0 "abc" 0 7)
  s)                                  ;=> "abcabca"
(let ((s (make-string 6 #\-)))
  (string-xcopy! s 0 "abc" 1 7)
  s)                                  ;=> "bcabca"
```

```scheme skip=guile
(let ((s (make-string 5 #\-)))
  (string-xcopy! s 0 "abcdefg" 0 5 3 6)
  s)                                  ;=> "defde"
```

> **Portability:** Guile mishandles a nonzero *start* here as it does in
> [[xsubstring]], so the last example produces `"---ab"`.

## Miscellaneous

@proc string-replace
(string-replace string1 string2 start1 end1 [start2 [end2]]) → string

Returns *string1* with the range `[start1, end1)` replaced by the range of *string2*.

When `start1 = end1`, it inserts the range of *string2*. Unlike the "replace all"
functions of other languages, it replaces a single range given by index, so to
replace a substring you combine it with [[string-contains]].

```scheme
(string-replace "It's easy to code it up in Scheme." "lots of fun" 5 9)
                                         ;=> "It's lots of fun to code it up in Scheme."
(string-replace "abcdef" "123" 1 4)      ;=> "a123ef"
(string-replace "abc" "XYZ" 1 1 0 2)     ;=> "aXYbc"
(string-replace "abc" "" 0 3)            ;=> ""
```

@proc string-tokenize
(string-tokenize string [char-set [start [end]]]) → list

Returns the maximal non-empty runs of characters in *char-set*, as a list of new strings.

*char-set* defaults to `char-set:graphic`, so by default the string is split on
whitespace and control characters. The argument specifies the characters to
keep instead of the delimiters, so to split on a delimiter, pass the complement
of a set containing it. Empty fields are never returned.

```scheme
(string-tokenize "Help make programs run, run, RUN!")
                                          ;=> ("Help" "make" "programs" "run," "run," "RUN!")
(string-tokenize "a1b22c" char-set:digit) ;=> ("1" "22")
(string-tokenize "a,b,,c" (char-set-complement (char-set #\,)))
                                          ;=> ("a" "b" "c")
(string-tokenize "   ")                   ;=> ()
```

## Filtering

@proc string-filter
(string-filter criterion string [start [end]]) → string
(string-delete criterion string [start [end]]) → string
alias: string-delete

Returns the characters of the range that match (or do not match) *criterion*.

Unlike [[string-index]], these procedures take *criterion* first. When nothing
is removed, the result may share storage with *string*.

```scheme
(string-filter char-numeric? "a1b2")          ;=> "12"
(string-delete char-numeric? "a1b2")          ;=> "ab"
(string-delete #\a "banana")                  ;=> "bnn"
(string-delete char-set:whitespace " a b ")   ;=> "ab"
(string-filter char-alphabetic? "a1b2c3" 2)   ;=> "bc"
(string-filter "a1b2" char-numeric?)          ;=> error
```

## Low-level

The SRFI places these procedures in a separate library (`string-lib-internals`).
Neither Guile nor chibi provides them, so their examples are not run.

@proc string-parse-start+end
(string-parse-start+end proc string args) → (values rest start end)
(string-parse-final-start+end proc string args) → (values start end)
alias: string-parse-final-start+end

Parses optional *start* and *end* indices from the front of *args*, using the bounds of *string* when they are absent.

Signals an error that mentions *proc* if *string* is not a string or the
indices are not valid. `string-parse-start+end` also returns the remaining
arguments, and `string-parse-final-start+end` signals an error if any remain.

```scheme no-test
(string-parse-start+end 'f "hello" '())         ;=> (values () 0 5)
(string-parse-start+end 'f "hello" '(1 3 x))    ;=> (values (x) 1 3)
(string-parse-final-start+end 'f "hello" '(2))  ;=> (values 2 5)
(string-parse-final-start+end 'f "hello" '(1 3 x))  ;=> error
```

@syntax let-string-start+end
(let-string-start+end (start end) proc-expr string-expr args-expr body ...)
(let-string-start+end (start end rest) proc-expr string-expr args-expr body ...)

Binds *start* and *end* (and *rest*) by parsing *args-expr*, then evaluates *body*.

Without *rest* it expands to a call to [[string-parse-final-start+end]], and with
*rest* it expands to a call to [[string-parse-start+end]].

```scheme no-test
(define (my-count c s . maybe-range)
  (let-string-start+end (start end) my-count s maybe-range
    (string-count s c start end)))
(my-count #\a "banana" 2)     ;=> 2
```

@proc check-substring-spec
(check-substring-spec proc string start end) → unspecified
(substring-spec-ok? string start end) → boolean
alias: substring-spec-ok?

Checks that *string* is a string and `0 <= start <= end <= (string-length string)`.

`substring-spec-ok?` returns the result of the check, and `check-substring-spec`
signals an error that mentions *proc* when the check fails.

```scheme no-test
(substring-spec-ok? "abc" 1 3)            ;=> #t
(substring-spec-ok? "abc" 2 1)            ;=> #f
(check-substring-spec 'f "abc" 0 4)       ;=> error
```

@proc make-kmp-restart-vector
(make-kmp-restart-vector string [c= [start [end]]]) → vector

Returns the Knuth-Morris-Pratt restart vector for the pattern in the range of *string*.

Element *i* is the length of the next-shorter pattern prefix to resume from when
character *i* fails to match, or `-1` to discard the current input character.
*c=* defaults to [[char=?]], and you can pass [[char-ci=?]] for a
case-insensitive search. The vector has `end - start` elements, and its values do
not depend on *start*.

```scheme no-test
(make-kmp-restart-vector "abab")      ;=> #(-1 0 -1 1)
(make-kmp-restart-vector "abcabd")    ;=> #(-1 0 0 -1 1 2)
(make-kmp-restart-vector "")          ;=> #()
```

@proc kmp-step
(kmp-step pattern rv char i c= p-start) → k

Advances a KMP search by one input character, returning the new number of pattern characters matched.

*i* is the number of characters already matched, and the pattern is the
`(vector-length rv)` characters starting at *p-start* in *pattern*. The search
has succeeded when the result equals the pattern length. The arguments are not
checked and none of them is optional, so the procedure can be inlined into a
loop that reads from a port.

```scheme no-test
(define rv (make-kmp-restart-vector "abc"))
(kmp-step "abc" rv #\a 0 char=? 0)    ;=> 1
(kmp-step "abc" rv #\b 1 char=? 0)    ;=> 2
(kmp-step "abc" rv #\a 2 char=? 0)    ;=> 1
(kmp-step "abc" rv #\x 2 char=? 0)    ;=> 0
```

@proc string-kmp-partial-search
(string-kmp-partial-search pattern rv string i [c= [p-start [start [end]]]]) → integer

Runs [[kmp-step]] over the range of *string*, starting with *i* pattern characters matched.

On success it returns `(- j)`, where *j* is the index one past the end of the
match in *string*. Otherwise it returns the non-negative number of pattern
characters matched at the end of the range, which you pass as *i* when searching
the next chunk. The pattern must be non-empty.

```scheme no-test
(define rv (make-kmp-restart-vector "abc"))
(string-kmp-partial-search "abc" rv "xabcx" 0)  ;=> -4
(string-kmp-partial-search "abc" rv "xxab" 0)   ;=> 2
(string-kmp-partial-search "abc" rv "cxx" 2)    ;=> -1
```
