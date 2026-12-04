---
title: "SRFI 130: Cursor-based String Library"
summary: String searching, slicing, padding, trimming, folding and splitting with cursors or indexes.
group: Strings & characters
order: 4
lib: (srfi 130)
spec: [SRFI 130](https://srfi.schemers.org/srfi-130/srfi-130.html)
imports: (srfi 130)
links: srfi-13, srfi-14, srfi-115
---

SRFI 130 is a string library derived from [[srfi-13:]]. It leaves out SRFI 13's
comparison, case-mapping and mutation procedures, as well as everything that
R7RS already provides, and it lets every position argument be either an index
or a *cursor*. Where it is available, it is a better choice than SRFI 13 for new
code. The SRFI is final (2016). Chibi provides it, and Guile provides SRFI 13
but not SRFI 130.

## Cursors and indexes

An *index* is an exact integer from 0 to the string length. A *cursor* is an
opaque position in a particular string. In a UTF-8 string such as Chibi's,
indexing is O(n) while stepping a cursor is O(1), so loops written with cursors
stay linear.

A string of length *n* has *n* + 1 valid cursors, one for each character plus
the *post-end cursor*. Implementations may make cursors the same as indexes or
disjoint from them. In Chibi they are disjoint, so `(string-cursor? 0)` is `#f`.
It is an error to use a cursor with a string other than the one it came from,
or after that string has been mutated.

Every procedure accepts either cursors or indexes for *start* and *end*, which
must both be of the same kind, and treats them as the half-open range
`[start, end)`. Where a signature shows *start* and *end*, *start* may also be
given alone. Procedures that return a position always return a cursor, even
when they were given indexes, and [[string-cursor->index]] converts such a
cursor to an index.

```scheme
(define s "naïve café")
(define c (string-index s char-whitespace?))
(string-cursor? c)                     ;=> #t
(string-cursor->index s c)             ;=> 5
(substring/cursors s (string-cursor-start s) c)   ;=> "naïve"
```

## Search results

Character searches never return `#f`. When nothing matches, [[string-index]]
and [[string-skip]] return *end*, and [[string-index-right]] and
[[string-skip-right]] return *start*. A match from the right returns the cursor
*after* the matching character, so the result is a valid exclusive *end* for
[[substring/cursors]]. [[string-contains]] is different and returns `#f` on
failure. These
conventions differ from SRFI 13, whose searches return an index or `#f`.

## Predicates

A *pred* argument is a procedure that takes one character. It may be called any
number of times and in any order, so it must not have side effects. Chibi also
accepts a character in place of *pred*, but the SRFI does not require this.

Procedures whose results could equal an argument (`string-take`,
`string-trim`, `string-pad`, `string-filter`, `substring/cursors`, …) may return
the argument itself or share storage with it, so copy the result with
[[string-copy]] before mutating it.

## Cursors

@proc string-cursor?
(string-cursor? obj) → boolean

Returns `#t` if *obj* is a string cursor.

Where cursors are disjoint from indexes, `string-cursor?` returns `#f` for an
index, and where they are the same, it returns `#t` for any index. It returns
`#f` for anything else.

```scheme
(string-cursor? (string-cursor-start "abc"))   ;=> #t
(string-cursor? "abc")                         ;=> #f
(string-cursor? 0)                             ;=> #f  ; Chibi; #t where cursors are indexes
```

@proc string-cursor-start
(string-cursor-start string) → cursor
(string-cursor-end string) → cursor
alias: string-cursor-end

Returns the cursor at the first character (`string-cursor-start`) or the post-end cursor (`string-cursor-end`) of *string*.

For the empty string both are the same position.

```scheme
(define s "héllo")
(string-cursor->index s (string-cursor-start s))   ;=> 0
(string-cursor->index s (string-cursor-end s))     ;=> 5
(string-cursor=? (string-cursor-start "") (string-cursor-end ""))  ;=> #t
```

@proc string-cursor-next
(string-cursor-next string cursor) → cursor
(string-cursor-prev string cursor) → cursor
alias: string-cursor-prev

Returns the position one character after (`next`) or before (`prev`) *cursor* in *string*.

Given an index, these procedures return the index plus or minus one. It is an
error to call `string-cursor-next` on the post-end cursor or
`string-cursor-prev` on the start cursor, but Chibi does not check for this.

```scheme
(define s "héllo")
(define c (string-cursor-next s (string-cursor-start s)))
(string-ref/cursor s c)                                       ;=> #\é
(string-ref/cursor s (string-cursor-prev s (string-cursor-end s)))  ;=> #\o
(string-cursor-next s 3)                                      ;=> 4
```

@proc string-cursor-forward
(string-cursor-forward string cursor k) → cursor
(string-cursor-back string cursor k) → cursor
alias: string-cursor-back

Returns the position *k* characters after (`forward`) or before (`back`) *cursor* in *string*.

It is an error if the result would lie outside the string. Given an index,
these procedures return the index plus or minus *k*.

```scheme
(define s "héllo wörld")
(string-cursor->index s (string-cursor-forward s (string-cursor-start s) 4))  ;=> 4
(string-cursor->index s (string-cursor-back s (string-cursor-end s) 5))       ;=> 6
```

```scheme skip=chibi
(string-cursor-forward "héllo" 1 3)   ;=> 4
```

> **Portability:** Chibi's `string-cursor-forward` and `string-cursor-back`
> accept only cursors and raise an error when given an index.

@proc string-cursor=?
(string-cursor=? cursor1 cursor2) → boolean
(string-cursor<? cursor1 cursor2) → boolean
(string-cursor>? cursor1 cursor2) → boolean
(string-cursor<=? cursor1 cursor2) → boolean
(string-cursor>=? cursor1 cursor2) → boolean
alias: string-cursor<?, string-cursor>?, string-cursor<=?, string-cursor>=?

Compares two cursors, or two indexes, into the same string.

Each procedure takes exactly two arguments. It is an error to mix a cursor and
an index, or to compare cursors into different strings.

```scheme
(define s "abc")
(string-cursor<? (string-cursor-start s) (string-cursor-end s))   ;=> #t
(string-cursor=? (string-cursor-start s) (string-index->cursor s 0))  ;=> #t
(string-cursor>=? 1 2)                                            ;=> #f
(string-cursor<=? 1 1)                                            ;=> #t
```

@proc string-cursor-diff
(string-cursor-diff string start end) → k

Returns the number of characters between *start* and *end* in *string*.

The result is non-negative when *start* ≤ *end*. `string-cursor-diff` accepts
two cursors or two indexes.

```scheme
(define s "héllo wörld")
(string-cursor-diff s (string-cursor-start s) (string-cursor-end s))  ;=> 11
(string-cursor-diff s 2 7)                                            ;=> 5
```

@proc string-cursor->index
(string-cursor->index string cursor) → k
(string-index->cursor string k) → cursor
alias: string-index->cursor

Converts a cursor into *string* to the equivalent index, or an index to the equivalent cursor.

An argument that is already of the target kind is returned unchanged. Both
conversions may be O(n) in implementations with variable-width strings.

```scheme
(define s "héllo")
(string-cursor->index s (string-cursor-end s))            ;=> 5
(string-cursor->index s (string-index->cursor s 3))       ;=> 3
(string-cursor->index s 2)                                ;=> 2
(string-ref/cursor s (string-index->cursor s 1))          ;=> #\é
```

## Predicates

@proc string-null?
(string-null? string) → boolean

Returns `#t` if *string* is the empty string.

```scheme
(string-null? "")     ;=> #t
(string-null? " ")    ;=> #f
```

@proc string-every
(string-every pred string) → obj
(string-every pred string start end) → obj
(string-any pred string) → obj
(string-any pred string start end) → obj
alias: string-any

Returns whether *pred* holds for every character (`string-every`) or some character (`string-any`) of *string*.

The result is the true value that *pred* returned rather than `#t`.
`string-any` returns the first true value, and `string-every` returns the value
for the last character. On an empty range `string-every` returns `#t` and
`string-any` returns `#f`. *pred* is applied from left to right, and
`string-any` stops at the first true value.

```scheme
(string-every char-alphabetic? "abc")                   ;=> #t
(string-every char-numeric? "12ab" 0 2)                 ;=> #t
(string-any char-numeric? "a1b")                        ;=> #t
(string-any (lambda (c) (and (char-numeric? c) (digit-value c))) "a7b")  ;=> 7
(string-every char-alphabetic? "")                      ;=> #t
(string-any char-alphabetic? "")                        ;=> #f
```

## Constructors

@proc string-tabulate
(string-tabulate proc len) → string

Returns a string of length *len* whose character at index *i* is `(proc i)`.

The order of calls to *proc* is unspecified. The argument order is the reverse
of [[srfi-1:list-tabulate]].

```scheme
(string-tabulate (lambda (i) (integer->char (+ 65 i))) 4)   ;=> "ABCD"
(string-tabulate (lambda (i) (if (even? i) #\- #\+)) 5)     ;=> "-+-+-"
(string-tabulate (lambda (i) #\a) 0)                        ;=> ""
```

@proc string-unfold
(string-unfold stop? mapper successor seed) → string
(string-unfold stop? mapper successor seed base) → string
(string-unfold stop? mapper successor seed base make-final) → string

Builds a string left to right from `(mapper seed)`, `(mapper (successor seed))`, … until `(stop? seed)` is true.

*base* (default `""`) is placed before the generated characters, and
`(make-final seed)` (default `""`) is placed after them, where *seed* is the
seed that stopped the loop. The result shares no storage with either.

```scheme
(string-unfold null? car cdr '(#\a #\b #\c))                    ;=> "abc"
(string-unfold null? car cdr '(#\a #\b) "<" (lambda (x) ">"))   ;=> "<ab>"
(string-unfold (lambda (n) (= n 0))
               (lambda (n) (integer->char (+ 48 (remainder n 10))))
               (lambda (n) (quotient n 10))
               123)                                             ;=> "321"
(string-unfold null? car cdr '())                               ;=> ""
```

see: string-unfold-right, string-tabulate

@proc string-unfold-right
(string-unfold-right stop? mapper successor seed) → string
(string-unfold-right stop? mapper successor seed base) → string
(string-unfold-right stop? mapper successor seed base make-final) → string

Builds a string right to left from `(mapper seed)`, `(mapper (successor seed))`, … until `(stop? seed)` is true.

The first generated character ends up last. *base* (default `""`) is placed at
the right end, and `(make-final seed)` is placed at the left end.

```scheme
(string-unfold-right null? car cdr '(#\a #\b #\c))                  ;=> "cba"
(string-unfold-right null? car cdr '(#\a #\b) "<" (lambda (x) ">")) ;=> ">ba<"
(string-unfold-right (lambda (n) (= n 0))
                     (lambda (n) (integer->char (+ 48 (remainder n 10))))
                     (lambda (n) (quotient n 10))
                     123)                                           ;=> "123"
```

## Conversion

@proc string->list/cursors
(string->list/cursors string) → list
(string->list/cursors string start) → list
(string->list/cursors string start end) → list
(string->vector/cursors string) → vector
(string->vector/cursors string start) → vector
(string->vector/cursors string start end) → vector
alias: string->vector/cursors

Returns a newly allocated list or vector of the characters of *string* between *start* and *end*.

These are the same as R7RS [[string->list]] and [[string->vector]] except that
*start* and *end* may be cursors.

```scheme
(define s "abcde")
(string->list/cursors s)                                   ;=> (#\a #\b #\c #\d #\e)
(string->list/cursors s (string-index->cursor s 2))        ;=> (#\c #\d #\e)
(string->vector/cursors s (string-index->cursor s 1) (string-index->cursor s 3))
                                                           ;=> #(#\b #\c)
```

```scheme skip=chibi
(string->list/cursors "abcde" 1 3)    ;=> (#\b #\c)
(string->vector/cursors "abc" 1)      ;=> #(#\b #\c)
```

> **Portability:** Chibi's versions accept only cursors. Given index arguments,
> `string->list/cursors` raises an error, while `string->vector/cursors` ignores
> them and converts the whole string.

@proc reverse-list->string
(reverse-list->string char-list) → string

Returns a string of the characters of *char-list* in reverse order.

This is equivalent to `(list->string (reverse char-list))`, but it does not
build the intermediate list. It is useful at the end of the common loop that
accumulates characters with `cons`.

```scheme
(reverse-list->string '(#\a #\B #\c))   ;=> "cBa"
(reverse-list->string '())              ;=> ""
```

see: string-concatenate-reverse

@proc string-join
(string-join string-list) → string
(string-join string-list delimiter) → string
(string-join string-list delimiter grammar) → string

Concatenates the strings in *string-list*, placing *delimiter* according to *grammar*.

*grammar* is one of the following symbols:

| grammar | delimiter placed | `'()` gives |
|---|---|---|
| `infix` (default) | between elements | `""` |
| `strict-infix` | between elements | an error is signalled |
| `prefix` | before every element | `""` |
| `suffix` | after every element | `""` |

With `infix`, `'()` and `'("")` both give `""`, but the other grammars
distinguish them.

```scheme
(string-join '("foo" "bar" "baz") ":")             ;=> "foo:bar:baz"
(string-join '("foo" "bar" "baz") ":" 'suffix)     ;=> "foo:bar:baz:"
(string-join '("foo" "bar" "baz") ":" 'prefix)     ;=> ":foo:bar:baz"
(string-join '() ":")                              ;=> ""
(string-join '("") ":" 'suffix)                    ;=> ":"
(string-join '() ":" 'strict-infix)                ;=> error
```

The SRFI's default *delimiter* is a single space:

```scheme skip=chibi
(string-join '("foo" "bar" "baz"))                 ;=> "foo bar baz"
```

> **Portability:** Chibi's default *delimiter* is `""`, which gives
> `"foobarbaz"`, so portable code should always pass the delimiter.

see: string-split, string-concatenate

## Selection

@proc string-ref/cursor
(string-ref/cursor string cursor) → char

Returns the character of *string* at *cursor*.

This is the same as R7RS [[string-ref]] except that the position may be a
cursor. It is an error to pass the post-end cursor.

```scheme
(define s "héllo")
(string-ref/cursor s (string-cursor-start s))      ;=> #\h
(string-ref/cursor s 1)                            ;=> #\é
(string-ref/cursor s (string-cursor-end s))        ;=> error
```

@proc substring/cursors
(substring/cursors string start end) → string
(string-copy/cursors string) → string
(string-copy/cursors string start) → string
(string-copy/cursors string start end) → string
alias: string-copy/cursors

Returns the characters of *string* between *start* and *end*.

`string-copy/cursors` always returns a newly allocated string.
`substring/cursors` requires both bounds and may return *string* itself or share
storage with it. Apart from that, they work like R7RS [[substring]] and
[[string-copy]] with added cursor support.

```scheme
(define s "hello")
(substring/cursors s 1 3)                                        ;=> "el"
(substring/cursors s (string-cursor-start s) (string-index->cursor s 2))  ;=> "he"
(string-copy/cursors s 2)                                        ;=> "llo"
(string-copy/cursors s)                                          ;=> "hello"
```

@proc string-take
(string-take string k) → string
(string-drop string k) → string
(string-take-right string k) → string
(string-drop-right string k) → string
alias: string-drop, string-take-right, string-drop-right

Returns the first *k* characters, all but the first *k*, the last *k*, or all but the last *k*.

The four results correspond, in order, to `string-take`, `string-drop`,
`string-take-right` and `string-drop-right`.

*k* is a count of characters rather than a cursor. It is an error if *k* exceeds the length of
*string*. The result may share storage with *string*.

```scheme
(string-take "Pete Szilagyi" 6)        ;=> "Pete S"
(string-drop "Pete Szilagyi" 6)        ;=> "zilagyi"
(string-take-right "Beta rules" 5)     ;=> "rules"
(string-drop-right "Beta rules" 5)     ;=> "Beta "
(string-drop "foo" 3)                  ;=> ""
(string-take "foo" 37)                 ;=> error
```

Combined with [[string-index]] and [[string-skip]], these procedures can express
take-while and drop-while:

```scheme
(define s "  indented")
(substring/cursors s (string-skip s char-whitespace?) (string-cursor-end s))  ;=> "indented"
```

@proc string-pad
(string-pad string len) → string
(string-pad string len char) → string
(string-pad string len char start end) → string
(string-pad-right string len) → string
(string-pad-right string len char) → string
(string-pad-right string len char start end) → string
alias: string-pad-right

Pads *string* on the left (`string-pad`) or right (`string-pad-right`), or truncates it, to *len* characters.

*char* defaults to `#\space`. When the string is longer than *len*,
`string-pad` keeps the rightmost *len* characters and `string-pad-right` keeps
the leftmost ones. This means that `string-pad` right-aligns numbers and
truncates from the front.
*start* and *end* select the substring to pad.

```scheme
(string-pad "325" 5)               ;=> "  325"
(string-pad "7" 3 #\0)             ;=> "007"
(string-pad "8871325" 5)           ;=> "71325"
(string-pad-right "ab" 4 #\.)      ;=> "ab.."
(string-pad-right "8871325" 5)     ;=> "88713"
(string-pad "abcdef" 5 #\0 1 4)    ;=> "00bcd"
```

@proc string-trim
(string-trim string) → string
(string-trim string pred) → string
(string-trim string pred start end) → string
(string-trim-right string) → string
(string-trim-right string pred) → string
(string-trim-right string pred start end) → string
(string-trim-both string) → string
(string-trim-both string pred) → string
(string-trim-both string pred start end) → string
alias: string-trim-right, string-trim-both

Removes characters satisfying *pred* from the left, the right, or both ends of *string*.

*pred* defaults to `char-whitespace?`. Unlike `trim` in most languages,
`string-trim` trims only the left end, and `string-trim-both` is the two-sided
trim. The
result may share storage with *string*.

```scheme
(string-trim "  a b  ")                                  ;=> "a b  "
(string-trim-right "  a b  ")                            ;=> "  a b"
(string-trim-both "  The outlook wasn't brilliant,  \n\r")  ;=> "The outlook wasn't brilliant,"
(string-trim-both "xxaxx" (lambda (c) (char=? c #\x)))   ;=> "a"
(string-trim-both "   ")                                 ;=> ""
```

## Prefixes and suffixes

@proc string-prefix-length
(string-prefix-length string1 string2) → k
(string-prefix-length string1 string2 start1 end1 start2 end2) → k
(string-suffix-length string1 string2) → k
(string-suffix-length string1 string2 start1 end1 start2 end2) → k
alias: string-suffix-length

Returns the length of the longest common prefix or suffix of *string1* and *string2*.

The optional bounds restrict the comparison to substrings, and any prefix of the
four may be given. Characters are compared one by one with [[char=?]].

```scheme
(string-prefix-length "prefix" "preface")    ;=> 4
(string-suffix-length "running" "jumping")   ;=> 3
(string-prefix-length "" "abc")              ;=> 0
(string-suffix-length "abcX" "zbc" 0 3)      ;=> 2
```

@proc string-prefix?
(string-prefix? string1 string2) → boolean
(string-prefix? string1 string2 start1 end1 start2 end2) → boolean
(string-suffix? string1 string2) → boolean
(string-suffix? string1 string2 start1 end1 start2 end2) → boolean
alias: string-suffix?

Returns `#t` if *string1* is a prefix (`string-prefix?`) or suffix (`string-suffix?`) of *string2*.

The candidate prefix comes first. The empty string is a prefix and a suffix of
every string.

```scheme
(string-prefix? "pre" "prefix")              ;=> #t
(string-prefix? "prefix" "pre")              ;=> #f
(string-suffix? "fix" "prefix")              ;=> #t
(string-prefix? "" "anything")               ;=> #t
(string-prefix? "pre" "xprefix" 0 3 1 7)     ;=> #t
```

## Searching

@proc string-index
(string-index string pred) → cursor
(string-index string pred start end) → cursor
(string-index-right string pred) → cursor
(string-index-right string pred start end) → cursor
alias: string-index-right

Returns a cursor at the leftmost character satisfying *pred*, or after the rightmost one for `string-index-right`.

On failure `string-index` returns *end* and `string-index-right` returns
*start*, so neither returns `#f` (see [[srfi-130#search-results]]). The result
is a cursor even when *start* and *end* are indexes. In SRFI 13, by contrast,
`string-index` returns an index or `#f`.

```scheme
(define s "a b c")
(string-cursor->index s (string-index s char-whitespace?))        ;=> 1
(string-cursor->index s (string-index s char-whitespace? 2))      ;=> 3
(string-cursor->index s (string-index-right s char-whitespace?))  ;=> 4
(string-cursor->index "abc" (string-index "abc" char-whitespace?))       ;=> 3
(string-cursor->index "abc" (string-index-right "abc" char-whitespace?)) ;=> 0
```

To test for failure, compare the result with the end cursor:

```scheme
(define (has-space? s)
  (string-cursor<? (string-index s char-whitespace?) (string-cursor-end s)))
(has-space? "a b")   ;=> #t
(has-space? "ab")    ;=> #f
```

@proc string-skip
(string-skip string pred) → cursor
(string-skip string pred start end) → cursor
(string-skip-right string pred) → cursor
(string-skip-right string pred start end) → cursor
alias: string-skip-right

Returns a cursor at the leftmost character not satisfying *pred*, or after the rightmost one for `string-skip-right`.

`string-skip` is the complement of [[string-index]] and has the same failure
values, which are *end* for `string-skip` and *start* for `string-skip-right`.

```scheme
(string-cursor->index "  abc" (string-skip "  abc" char-whitespace?))        ;=> 2
(string-cursor->index "abc  " (string-skip-right "abc  " char-whitespace?))  ;=> 3
(string-cursor->index "   " (string-skip "   " char-whitespace?))            ;=> 3
```

@proc string-contains
(string-contains string1 string2) → cursor or #f
(string-contains string1 string2 start1 end1 start2 end2) → cursor or #f
(string-contains-right string1 string2) → cursor or #f
(string-contains-right string1 string2 start1 end1 start2 end2) → cursor or #f
alias: string-contains-right

Returns a cursor at the start of the first or last occurrence of *string2* in *string1*, or `#f`.

`string-contains` finds the leftmost occurrence and `string-contains-right`
the rightmost. Unlike the character searches, these procedures return `#f` when
there is no match. The whole match must lie within `[start1, end1)`. An empty
*string2* matches at *start1*, or at *end1* when searching from the right.

```scheme
(define s "abcabc")
(string-cursor->index s (string-contains s "bc"))           ;=> 1
(string-cursor->index s (string-contains-right s "bc"))     ;=> 4
(string-contains s "x")                                     ;=> #f
(string-contains "abcd" "cd" 0 3)                           ;=> #f
(define t "eek -- what a geek.")
(string-cursor->index t (string-contains t "ee" 12 18))     ;=> 15
```

## The whole string

@proc string-reverse
(string-reverse string) → string
(string-reverse string start end) → string

Returns a newly allocated string of the characters of *string* between *start* and *end*, reversed.

`string-reverse` reverses code points, so a combining mark moves before its base character.

```scheme
(string-reverse "Able was I ere I saw elba.")     ;=> ".able was I ere I saw elbA"
(string-reverse "Who stole the spoons?" 14 20)    ;=> "snoops"
(string-reverse "")                               ;=> ""
```

@proc string-concatenate
(string-concatenate string-list) → string

Returns a newly allocated string of the strings in *string-list* concatenated.

Use it instead of `(apply string-append string-list)`, because that can exceed
an implementation's argument limit for long lists.

```scheme
(string-concatenate '("a" "b" "c"))    ;=> "abc"
(string-concatenate '())               ;=> ""
```

@proc string-concatenate-reverse
(string-concatenate-reverse string-list) → string
(string-concatenate-reverse string-list final-string) → string
(string-concatenate-reverse string-list final-string end) → string

Concatenates *string-list* in reverse order, followed by the part of *final-string* before *end*.

This is equivalent to `(string-concatenate (reverse (cons (substring/cursors
final-string (string-cursor-start final-string) end) string-list)))`. It is
suited to loops that accumulate chunks in a list, with *final-string* as a partly filled
buffer.

```scheme
(string-concatenate-reverse '("b" "a"))                 ;=> "ab"
(string-concatenate-reverse '("b" "a") "c")             ;=> "abc"
(string-concatenate-reverse '(" must be" "Hello, I") " going.XXXX" 7)
                                                        ;=> "Hello, I must be going."
```

@proc string-fold
(string-fold kons knil string) → obj
(string-fold kons knil string start end) → obj
(string-fold-right kons knil string) → obj
(string-fold-right kons knil string start end) → obj
alias: string-fold-right

Folds *kons* over the characters of *string*, calling `(kons char acc)` with *knil* as the initial *acc*.

`string-fold` goes from left to right and `string-fold-right` from right to left.

```scheme
(string-fold cons '() "abc")                 ;=> (#\c #\b #\a)
(string-fold-right cons '() "abc")           ;=> (#\a #\b #\c)
(string-fold (lambda (c n) (if (char-lower-case? c) (+ n 1) n)) 0 "aBcD")  ;=> 2
(string-fold cons '() "abcde" 1 3)           ;=> (#\c #\b)
(string-fold cons 'empty "")                 ;=> empty
```

@proc string-for-each-cursor
(string-for-each-cursor proc string) → unspecified
(string-for-each-cursor proc string start end) → unspecified

Calls *proc* on each cursor of *string* from *start* up to, but excluding, *end*.

*proc* receives cursors rather than characters, so use [[string-ref/cursor]] to
read the character. The post-end cursor is never passed.

```scheme
(let ((s "abcde") (v '()))
  (string-for-each-cursor
    (lambda (cur) (set! v (cons (char->integer (string-ref/cursor s cur)) v)))
    s)
  v)                                         ;=> (101 100 99 98 97)
(let ((s "abcde") (v '()))
  (string-for-each-cursor (lambda (cur) (set! v (cons (string-ref/cursor s cur) v))) s 1 3)
  v)                                         ;=> (#\c #\b)
```

@proc string-replicate
(string-replicate string from to) → string
(string-replicate string from to start end) → string

Returns characters `[from, to)` of the infinite repetition of *string* (or its part between *start* and *end*).

The repetition extends in both directions. *from* and *to* are integers,
possibly negative, in the index space of the repeated substring, and they cannot
be cursors. It is an error if *from* > *to*, or if the substring is empty and
*from* ≠ *to*. SRFI 13 calls this `xsubstring`.

```scheme
(string-replicate "abcdef" 2 8)        ;=> "cdefab"  ; rotate left
(string-replicate "abcdef" -2 4)       ;=> "efabcd"  ; rotate right
(string-replicate "abc" 0 7)           ;=> "abcabca"
(string-replicate "abcdefg" 0 7 3 6)   ;=> "defdefd"
(string-replicate "abc" 0 0)           ;=> ""
```

@proc string-count
(string-count string pred) → k
(string-count string pred start end) → k

Returns the number of characters of *string* between *start* and *end* that satisfy *pred*.

The string comes first, as in [[string-index]], while [[string-filter]] and
[[srfi-14:char-set-count]] take the predicate first.

```scheme
(string-count "aBcD" char-upper-case?)       ;=> 2
(string-count "aBcD" char-upper-case? 0 2)   ;=> 1
(string-count "" char-upper-case?)           ;=> 0
```

@proc string-replace
(string-replace string1 string2 start1 end1) → string
(string-replace string1 string2 start1 end1 start2 end2) → string

Returns a new string with the part of *string1* between *start1* and *end1* replaced by *string2* (or its part between *start2* and *end2*).

When *start1* = *end1*, *string2* is inserted. Neither argument is modified.

```scheme
(string-replace "It's easy to code it up in Scheme." "lots of fun" 5 9)
  ;=> "It's lots of fun to code it up in Scheme."
(string-replace "The TCL programmer endured daily ridicule."
                "another miserable perl drone" 4 7 8 22)
  ;=> "The miserable perl programmer endured daily ridicule."
(string-replace "abc" "XY" 1 1)              ;=> "aXYbc"
```

@proc string-split
(string-split string delimiter) → list
(string-split string delimiter grammar) → list
(string-split string delimiter grammar limit) → list
(string-split string delimiter grammar limit start end) → list

Splits *string* at each occurrence of the string *delimiter* and returns the list of pieces.

*delimiter* may be several characters long, as in `"\r\n"`. An empty
*delimiter* splits the string into one-character strings. *grammar* has the
same meanings as in [[string-join]]:

- `infix` (the default) returns `'()` for an empty string.
- `strict-infix` signals an error for an empty string.
- `prefix` drops a leading empty piece.
- `suffix` drops a trailing empty piece.

*limit* is a nonnegative integer, or `#f` for no limit, and it caps the number
of splits. The rest of the string becomes the last element. To split on a pattern, use
[[srfi-115:regexp-split]].

```scheme
(string-split "a,b,,c" ",")                    ;=> ("a" "b" "" "c")
(string-split "a,b," ",")                      ;=> ("a" "b" "")
(string-split "a,b," "," 'suffix)              ;=> ("a" "b")
(string-split ",a,b" "," 'prefix)              ;=> ("a" "b")
(string-split "a,b,c,d" "," 'infix 2)          ;=> ("a" "b" "c,d")
(string-split "a\r\nb" "\r\n")                 ;=> ("a" "b")
(string-split "abc" "")                        ;=> ("a" "b" "c")
(string-split "" ",")                          ;=> ()
```

@proc string-filter
(string-filter pred string) → string
(string-filter pred string start end) → string
(string-remove pred string) → string
(string-remove pred string start end) → string
alias: string-remove

Returns the characters of *string* between *start* and *end* that satisfy (`string-filter`) or do not satisfy (`string-remove`) *pred*.

The predicate comes first here, unlike in [[string-count]] and [[string-index]].
SRFI 13 calls `string-remove` `string-delete`. If nothing is removed, the result
may be *string* itself.

```scheme
(string-filter char-alphabetic? "a1b2c3")     ;=> "abc"
(string-remove char-alphabetic? "a1b2c3")     ;=> "123"
(string-filter char-alphabetic? "a1b2c3" 2)   ;=> "bc"
(string-filter char-alphabetic? "")           ;=> ""
```
