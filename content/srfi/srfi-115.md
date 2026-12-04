---
title: "SRFI 115: Scheme Regular Expressions"
summary: Regular expressions written as s-expressions (SREs); matching, searching, splitting and replacement.
group: Strings & characters
order: 5
lib: (srfi 115)
spec: [SRFI 115](https://srfi.schemers.org/srfi-115/srfi-115.html)
imports: (srfi 115), (srfi 14)
links: srfi-14, srfi-130
---

SRFI 115 describes regular expressions as ordinary Scheme data, called *SREs*
(Scheme Regular Expressions), instead of strings with escape syntax. An SRE is
built from strings, characters, symbols, numbers, lists and [[srfi-14:]]
char-sets, so you can combine patterns with `quasiquote`, and nothing needs to be
escaped. The SRFI was finalized in 2014. Chibi provides it, and its `(srfi 115)`
is the same engine as `(chibi regexp)`. Guile does not provide SRFI 115, but it
has POSIX regular expressions in `(ice-9 regex)`.

```scheme
(define date '(: ($ (= 4 digit)) "-" ($ (= 2 digit)) "-" ($ (= 2 digit))))
(regexp-match->list (regexp-search date "due 2024-06-30."))
  ;=> ("2024-06-30" "2024" "06" "30")
(regexp-replace-all '(+ space) "a   b \t c" " ")      ;=> "a b c"
(regexp-split '(: (* space) "," (* space)) "a , b,c")   ;=> ("a" "b" "c")
```

The library defines two types. A *regexp* is a compiled pattern made by
[[regexp]] or [[rx]], and a *regexp-match* holds the result of a successful match.
Every procedure that takes a pattern (*re*) accepts either an SRE or a regexp. An
SRE passed to these procedures is compiled again on each call, so if you use a
pattern in a loop, compile it once with [[regexp]].

Positions are character indexes. The optional *start* and *end* arguments
restrict matching to `[start, end)`, and the anchors `bos`, `eos`, `bol` and `bow`
treat those bounds as the edges of the string. When several matches are possible
at the same position, the SRFI recommends the leftmost-longest semantics of POSIX
over Perl's rule of taking the first alternative that matches:

```scheme
(regexp-match->list (regexp-search '(or "a" "ab") "ab"))   ;=> ("ab")
```

If you only need to split on a fixed string, [[srfi-130:string-split]] is
enough.

## SRE syntax: literals, sequence and alternation

| SRE | Matches |
|---|---|
| `"text"` | the literal string |
| `#\c` | the literal character |
| `(: sre ...)`, `(seq sre ...)` | each *sre* in sequence |
| `(or sre ...)` | any one of the *sre*s; `(or)` never matches |

A list whose elements are SREs is not itself an SRE. For example, `'("ab" "cd")`
is an error, and `'("abc")` is a character set, as described below. The SCSH
spelling `(\| sre ...)` of `or` is also accepted, but in R7RS the bar has to be
escaped.

```scheme
(regexp-matches? '(: "ab" (or "c" "d")) "abd")   ;=> #t
(regexp-matches? '(or) "")                       ;=> #f
(regexp-matches? "" "")                          ;=> #t
```

## SRE syntax: repetition

All repetition operators take a sequence of SREs, so `(* "a" "b")` means the
same as `(* (: "a" "b"))`.

| SRE | Long form | Matches |
|---|---|---|
| `(* sre ...)` | `zero-or-more` | 0 or more |
| `(+ sre ...)` | `one-or-more` | 1 or more |
| `(? sre ...)` | `optional` | 0 or 1 |
| `(= n sre ...)` | `exactly` | exactly *n* |
| `(>= n sre ...)` | `at-least` | *n* or more |
| `(** n m sre ...)` | `repeated` | *n* to *m* inclusive |

```scheme
(regexp-matches? '(* "ab") "abab")                     ;=> #t
(regexp-matches? '(* "ab") "aba")                      ;=> #f
(regexp-matches? '(: (= 3 (** 1 3 digit) ".") (** 1 3 digit)) "192.168.1.10")   ;=> #t
(regexp-matches? '(: (= 3 (** 1 3 digit) ".") (** 1 3 digit)) "192.0168.1.10")  ;=> #f
(regexp-matches? '(: "<" (>= 3 (~ #\>)) ">") "<tr>")    ;=> #f
```

## SRE syntax: submatches

| SRE | Long form | Meaning |
|---|---|---|
| `($ sre ...)` | `submatch` | numbered submatch |
| `(-> name sre ...)` | `submatch-named` | submatch also reachable by the symbol *name* |
| `(w/nocapture sre ...)` | | match *sre*s with their submatches disabled |
| `(backref n-or-name)` | | text equal to an earlier submatch (optional) |

Submatches are numbered from 1 in the order of their opening parentheses, and
named submatches get numbers too. Submatch 0 is the whole match. With
`w/nocapture`, you can reuse a pattern that contains `$` without shifting the
submatch numbers of the enclosing pattern.

```scheme
(define num '($ (+ digit)))
(cdr (regexp-match->list (regexp-search `(: ,num "-" ,num "-" ,num) "555-867-5309")))
  ;=> ("555" "867" "5309")
(cdr (regexp-match->list (regexp-search `(: ,num "-" (w/nocapture ,num) "-" ,num) "555-867-5309")))
  ;=> ("555" "5309")
```

## SRE syntax: character sets

A character-set SRE (*cset-sre*) matches exactly one character.

| SRE | Long form | Matches one character |
|---|---|---|
| `#\c` or `"c"` | | that character |
| `("abc")` | `(char-set "abc")` | any character in the string |
| `(/ "az" #\0 #\9)` | `(char-range ...)` | in any range; the strings and chars are flattened and read in pairs |
| *char-set* | | in an embedded [[srfi-14:]] char-set (use `quasiquote`) |
| `(or cset ...)` | | in any of the sets |
| `(and cset ...)` | `(& cset ...)` | in all of the sets |
| `(- base cset ...)` | `(difference ...)` | in *base* but none of the others |
| `(~ cset ...)` | `(complement ...)` | in none of the sets |

```scheme
(regexp-matches? '(* ("aeiou")) "oui")                       ;=> #t
(regexp-matches? '(* (/ "AZ09")) "R2D2")                     ;=> #t
(regexp-matches? '(* (/ "AZ09")) "C-3PO")                    ;=> #f
(regexp-matches? '(* (- (/ "az") ("aeiou"))) "xyzzy")        ;=> #t
(regexp-matches? `(+ ,char-set:hex-digit) "BEEF")            ;=> #t
(regexp-partition `(+ ,(string->char-set "aeiou")) "vowels") ;=> ("v" "o" "w" "e" "ls")
```

## SRE syntax: named character sets

Each of the following names is a cset-sre. In the default Unicode context the
classes are defined by Unicode properties, but inside `w/ascii` they are
restricted to ASCII.

| Name | Aliases | Characters |
|---|---|---|
| `any` | | any character, including newline |
| `nonl` | | any character except `#\newline` and `#\return` |
| `ascii` | | U+0000 to U+007F |
| `lower-case` | `lower` | lowercase letters |
| `upper-case` | `upper` | uppercase letters |
| `title-case` | `title` | titlecase letters |
| `alphabetic` | `alpha` | letters |
| `numeric` | `num` | decimal digits (Nd) |
| `alphanumeric` | `alphanum`, `alnum` | `alpha` or `num` |
| `punctuation` | `punct` | punctuation (P) |
| `symbol` | | symbols (S), such as `$`, `+`, `<` |
| `graphic` | `graph` | `alnum`, `punct` or `symbol` |
| `whitespace` | `white`, `space` | whitespace |
| `printing` | `print` | `graphic` or `whitespace` |
| `control` | `cntrl` | control characters |
| `hex-digit` | `xdigit` | `0`–`9`, `a`–`f`, `A`–`F` (always ASCII) |

`digit` is not in the SRFI's grammar, although the SRFI's own examples use it.
Chibi accepts it as an alias of `numeric`, and the examples on this page use it
too.

```scheme
(regexp-matches? 'any "\n")          ;=> #t
(regexp-matches? 'nonl "\n")         ;=> #f
(regexp-matches? '(+ alpha) "Ελληνική")       ;=> #t
(regexp-matches? 'punct "+")         ;=> #f
(regexp-matches? 'symbol "+")        ;=> #t
```

## SRE syntax: anchors and boundaries

All of these are zero-width, which means they match a position in the string
rather than a character.

| SRE | Matches at |
|---|---|
| `bos`, `eos` | start / end of the string (or of `[start, end)`) |
| `bol`, `eol` | start / end of a line |
| `bow`, `eow` | start / end of a word |
| `nwb` | any position that is not a word boundary |
| `(word sre ...)` | `(: bow sre ... eow)` |
| `(word+ cset ...)` | one word of characters from the intersection of the *cset*s and the word characters |
| `word` | `(word+ any)`: one whole word |
| `bog`, `eog` | start / end of a grapheme cluster |
| `grapheme` | one extended grapheme cluster (one or more characters) |

A word is a run of `alnum` characters and `_`. A line ends at a line feed, a
carriage return, or a CR-LF pair. Positions outside the searched range count as
line ends and as non-word characters.

```scheme
(regexp-search '(: bow "foo") "snafoo")                ;=> #f
(regexp-extract 'word "Hello, wide world_1!")          ;=> ("Hello" "wide" "world_1")
(regexp-extract '(: bol (+ alpha)) "ab\ncd\nef")       ;=> ("ab" "cd" "ef")
(regexp-match->list (regexp-search '(word+ digit) "abc 123 x45"))  ;=> ("123")
(regexp-extract 'grapheme "e\x301;a")                  ;=> ("e\x301;" "a")
```

> **Portability:** Chibi treats only line feed and CR-LF as line ends for `bol`
> and `eol`, so a lone carriage return does not end a line.

## SRE syntax: case and Unicode modes

| SRE | Effect on the enclosed *sre*s |
|---|---|
| `(w/nocase sre ...)` | case-insensitive |
| `(w/case sre ...)` | case-sensitive (the default); overrides an enclosing `w/nocase` |
| `(w/ascii sre ...)` | named sets and `w/nocase` cover ASCII only |
| `(w/unicode sre ...)` | named sets use Unicode definitions (the default) |

Inside a cset-sre, these forms take exactly one argument. `w/nocase` expands each
terminal set (characters, strings, and named and embedded sets) to all its case
variants before it applies `-`, `and` or `~`. As a result,
`(w/nocase (- alpha ("a")))` excludes both `a` and `A`.

```scheme
(regexp-match->list (regexp-search '(w/nocase "needle") "haynEEdlehay"))  ;=> ("nEEdle")
(regexp-search '(w/nocase "SMALL" (w/case "BIG")) "smallbigsmall")        ;=> #f
(regexp-matches? '(w/nocase (- alpha ("a"))) "A")                         ;=> #f
(regexp-matches? '(w/ascii (+ alpha)) "Ελληνική")                         ;=> #f
```

## SRE syntax: non-greedy and look-around

These forms are optional extensions. Implementations that provide them declare
the [[cond-expand]] features `regexp-non-greedy`, `regexp-look-around` and
`regexp-backrefs`, and implementations with Unicode-aware classes declare
`regexp-unicode`.

| SRE | Long form | Meaning |
|---|---|---|
| `(?? sre ...)` | `non-greedy-optional` | 0 or 1, preferring 0 |
| `(*? sre ...)` | `non-greedy-zero-or-more` | 0 or more, preferring fewer |
| `(**? n m sre ...)` | `non-greedy-repeated` | *n* to *m*, preferring fewer |
| `(look-ahead sre ...)` | | zero-width; the *sre*s match here |
| `(look-behind sre ...)` | | zero-width; the *sre*s match ending here (fixed length only) |
| `(neg-look-ahead sre ...)` | | zero-width; the *sre*s do not match here |
| `(neg-look-behind sre ...)` | | zero-width; the *sre*s do not match ending here |

```scheme
(regexp-match->list (regexp-search '(: "a" (**? 1 3 "b")) "abbb"))   ;=> ("ab")
(regexp-match->list (regexp-search '(: "a" (?? "b")) "ab"))          ;=> ("a")
(regexp-match-submatch-start (regexp-search '(: "a" (neg-look-ahead "b")) "abac") 0)  ;=> 2
(regexp-match-submatch-start (regexp-search '(: (look-behind "x") "a") "aya xa") 0)   ;=> 5
```

```scheme skip=chibi
(regexp-match->list (regexp-search '(: "<" (*? any) ">") "<a><b>"))  ;=> ("<a>")
```

> **Portability:** Chibi supports `??`, `**?` and look-around, but its `*?`
> still takes the longest overall match when the pattern continues after it, so
> the example above returns `("<a><b>")`. In that case, write `(* (~ #\>))`
> instead. Chibi does not support `backref`, and `regexp` raises an error if the
> pattern uses it.

## Compiling

@proc regexp
(regexp re) → regexp

Compiles the SRE *re* into a regexp, or returns *re* unchanged if it is already a regexp.

An error is signalled if *re* is not a valid SRE. Mutating *re* after
compiling it may corrupt the regexp. When the same pattern is matched many times,
compile it once and reuse the result.

```scheme
(define ip (regexp '(: (= 3 (** 1 3 digit) ".") (** 1 3 digit))))
(regexp-matches? ip "10.0.0.1")                  ;=> #t
(regexp? ip)                                     ;=> #t
(eq? ip (regexp ip))                             ;=> #t
(regexp '(frobnicate "a"))                       ;=> error
```

see: rx, valid-sre?

@syntax rx
(rx sre ...) → regexp

Compiles the SRE `(: sre ...)`, written without quoting.

This is equivalent to ``(regexp `(: sre ...))``. The arguments are implicitly
quasiquoted, so you can use `unquote` and `unquote-splicing` to insert SREs
computed at run time. An unquoted value must be an SRE, and a compiled regexp is
not accepted there. Constant patterns may be compiled at expansion time.

```scheme
(regexp-matches? (rx (= 3 digit) "-" (= 4 digit)) "555-1234")   ;=> #t
(regexp-extract (rx (+ digit)) "a1b22")                         ;=> ("1" "22")
(let ((d '(+ digit)))
  (regexp-matches? (rx ,d "." ,d) "1.25"))                      ;=> #t
(let ((parts (list "a" '(* "b"))))
  (regexp-matches? (rx ,@parts) "abbb"))                        ;=> #t
```

@proc regexp?
(regexp? obj) → boolean

Returns `#t` if *obj* is a compiled regexp.

An SRE is not a regexp until it has been compiled.

```scheme
(regexp? (regexp "abc"))     ;=> #t
(regexp? (rx "abc"))         ;=> #t
(regexp? '(: "abc"))         ;=> #f
(regexp? "abc")              ;=> #f
```

@proc valid-sre?
(valid-sre? obj) → boolean

Returns `#t` if *obj* is an SRE that [[regexp]] would accept.

This is useful for validating patterns read from configuration or user input
before you compile them.

```scheme
(valid-sre? '(* "a"))            ;=> #t
(valid-sre? "literal")           ;=> #t
(valid-sre? '(frobnicate "a"))   ;=> #f
(valid-sre? 42)                  ;=> #f
```

@proc regexp->sre
(regexp->sre re) → sre

Returns an SRE that matches the same strings as the regexp *re*.

The result need not be `equal?` to the SRE that was compiled. Mutating it may
corrupt *re*.

```scheme
(regexp->sre (rx (+ digit) "." (? "x")))   ;=> (: (+ digit) "." (? "x"))
(regexp->sre (regexp "abc"))               ;=> "abc"
```

@proc char-set->sre
(char-set->sre char-set) → sre

Returns a cset-sre that matches the members of the [[srfi-14:]] *char-set*, without embedding the char-set object.

The result is plain data, so it can be written out and read back, unlike an
embedded char-set.

```scheme
(char-set->sre (string->char-set "cab"))              ;=> ("abc")
(char-set->sre char-set:hex-digit)                    ;=> ("0123456789ABCDEFabcdef")
(regexp-matches? (char-set->sre (string->char-set "xyz")) "y")   ;=> #t
```

## Matching

@proc regexp-matches
(regexp-matches re string) → regexp-match or #f
(regexp-matches re string start) → regexp-match or #f
(regexp-matches re string start end) → regexp-match or #f

Returns a match object if *re* matches all of *string* between *start* and *end*, otherwise `#f`.

The match is anchored at both ends, like Python's `re.fullmatch`. To find a
match anywhere in the string, use [[regexp-search]].

```scheme
(define m (regexp-matches '(: ($ (+ alpha)) "-" ($ (+ digit))) "abc-123"))
(regexp-match->list m)                                         ;=> ("abc-123" "abc" "123")
(regexp-matches '(: (+ alpha) "-" (+ digit)) "abc-123x")       ;=> #f
(regexp-match->list (regexp-matches "abc" "xabc" 1))           ;=> ("abc")
```

see: regexp-matches?, regexp-search

@proc regexp-matches?
(regexp-matches? re string) → boolean
(regexp-matches? re string start) → boolean
(regexp-matches? re string start end) → boolean

Returns `#t` if *re* matches all of *string* between *start* and *end*.

This is like [[regexp-matches]], but it returns a boolean. That can be faster,
because no submatch positions need to be recorded.

```scheme
(regexp-matches? '(* digit) "123")       ;=> #t
(regexp-matches? '(* digit) "12a")       ;=> #f
(regexp-matches? '(* digit) "")          ;=> #t
(regexp-matches? '(+ digit) "12a" 0 2)   ;=> #t
```

@proc regexp-search
(regexp-search re string) → regexp-match or #f
(regexp-search re string start) → regexp-match or #f
(regexp-search re string start end) → regexp-match or #f

Returns a match object for the leftmost match of *re* in *string* between *start* and *end*, or `#f`.

`bos` and `bol` match at *start*, even when *start* is not 0. Positions in the match
object are indexes into the whole *string*.

```scheme
(regexp-match->list (regexp-search '(+ digit) "a1b22c333" 2 5))   ;=> ("22")
(regexp-search "needle" "haynEEdlehay")                           ;=> #f
(regexp-search '(: bos (+ digit)) "abc123")                       ;=> #f
(regexp-match->list (regexp-search '(: bos (+ digit)) "abc123" 3)) ;=> ("123")
(regexp-match-submatch-start (regexp-search '(+ digit) "abc123" 3) 0)  ;=> 3
```

## Match objects

@proc regexp-match?
(regexp-match? obj) → boolean

Returns `#t` if *obj* is a match object returned by [[regexp-matches]] or [[regexp-search]].

```scheme
(regexp-match? (regexp-matches "x" "x"))   ;=> #t
(regexp-match? (regexp-matches "x" "y"))   ;=> #f
(regexp-match? "x")                        ;=> #f
```

@proc regexp-match-count
(regexp-match-count regexp-match) → k

Returns the number of submatches in the pattern, matched or not, excluding the whole match.

```scheme
(regexp-match-count (regexp-matches "x" "x"))                   ;=> 0
(regexp-match-count (regexp-matches '($ "x") "x"))              ;=> 1
(regexp-match-count (regexp-matches '(or ($ "x") ($ "y")) "x")) ;=> 2
```

@proc regexp-match-submatch
(regexp-match-submatch regexp-match field) → string or #f

Returns the text of submatch *field*, an index or the name of an `->` submatch, or `#f` if it did not take part.

Field 0 is the whole match. It is an error if *field* is out of range or names
no submatch. In that case Chibi returns `#f` for a large index and raises an
error for an unknown name. If several submatches share a name, the first one that
matched is returned.
The result is unspecified if the searched string has been mutated.

```scheme
(define m (regexp-search '(: "*" ($ word) "*") "**foo**"))
(regexp-match-submatch m 0)                                      ;=> "*foo*"
(regexp-match-submatch m 1)                                      ;=> "foo"
(regexp-match-submatch (regexp-search '(or ($ "x") ($ "y")) "y") 1)   ;=> #f
(regexp-match-submatch
  (regexp-search '(: (-> year (= 4 digit)) "-" (-> month (= 2 digit))) "on 2024-06")
  'month)                                                        ;=> "06"
(regexp-match-submatch (regexp-search '(: ($ (* "a")) ($ (* "a"))) "aaa") 2)  ;=> ""
```

@proc regexp-match-submatch-start
(regexp-match-submatch-start regexp-match field) → k or #f
(regexp-match-submatch-end regexp-match field) → k or #f
alias: regexp-match-submatch-end

Returns the index where submatch *field* starts or ends in the searched string, or `#f` if it did not take part.

*field* is as for [[regexp-match-submatch]]. The end index is exclusive.

```scheme
(define m (regexp-search '(: "*" ($ word) "*") "**foo**"))
(regexp-match-submatch-start m 0)    ;=> 1
(regexp-match-submatch-end m 0)      ;=> 6
(regexp-match-submatch-start m 1)    ;=> 2
(regexp-match-submatch-end m 1)      ;=> 5
(regexp-match-submatch-start (regexp-search '(or ($ "x") ($ "y")) "y") 1)  ;=> #f
```

@proc regexp-match->list
(regexp-match->list regexp-match) → list

Returns a list of the whole match followed by each submatch, with `#f` for submatches that did not take part.

```scheme
(regexp-match->list
  (regexp-search '(: ($ word) (+ (or space punct)) ($ word)) "cats & dogs"))
  ;=> ("cats & dogs" "cats" "dogs")
(regexp-match->list (regexp-search "b" "abc"))   ;=> ("b")
```

```scheme skip=chibi
(regexp-match->list (regexp-search '(or ($ "x") ($ "y")) "y"))   ;=> ("y" #f "y")
```

> **Portability:** Chibi's list contains an extra `#f` for each submatch that
> did not take part, so the example above gives `("y" #f #f "y")`. When some
> submatches are optional, read them individually with [[regexp-match-submatch]].

## Iterating and splitting

@proc regexp-fold
(regexp-fold re kons knil string) → obj
(regexp-fold re kons knil string finish) → obj
(regexp-fold re kons knil string finish start) → obj
(regexp-fold re kons knil string finish start end) → obj

Folds over successive non-overlapping matches of *re* in *string*, calling `(kons i match string acc)` for each.

*i* is the index where the previous match ended (initially *start*), so
`(substring string i (regexp-match-submatch-start match 0))` is the unmatched
text before this match. *acc* starts as *knil*. After the last match, the result
is `(finish i #f string acc)`, and the default *finish* returns *acc*. The other
iteration procedures on this page are built on `regexp-fold`.

```scheme
(regexp-fold '(+ digit)
             (lambda (i m s acc) (cons (string->number (regexp-match-submatch m 0)) acc))
             '()
             "a1b22c333")                             ;=> (333 22 1)
(regexp-fold 'word
             (lambda (i m s acc) (+ acc 1))
             0
             "to be or not to be")                    ;=> 6
```

The following example uses *finish* to collect the text between matches:

```scheme
(regexp-fold '(+ digit)
             (lambda (i m s acc)
               (cons (substring s i (regexp-match-submatch-start m 0)) acc))
             '()
             "a1bb22c"
             (lambda (i m s acc) (reverse (cons (substring s i (string-length s)) acc))))
  ;=> ("a" "bb" "c")
```

@proc regexp-extract
(regexp-extract re string) → list
(regexp-extract re string start) → list
(regexp-extract re string start end) → list

Returns the list of non-empty substrings of *string* that match *re*, left to right.

Empty matches are dropped, so you can safely use a pattern that matches the
empty string.

```scheme
(regexp-extract '(+ numeric) "192.168.0.1")     ;=> ("192" "168" "0" "1")
(regexp-extract '(* digit) "a1b22")             ;=> ("1" "22")
(regexp-extract '(+ digit) "abc")               ;=> ()
(regexp-extract '(+ digit) "a1b22c333" 3)       ;=> ("22" "333")
```

@proc regexp-split
(regexp-split re string) → list
(regexp-split re string start) → list
(regexp-split re string start end) → list

Returns the substrings of *string* separated by non-empty matches of *re*.

Leading, trailing and adjacent separators produce empty strings, and an empty
*string* gives `("")`. Empty matches do not split the string.

```scheme
(regexp-split '(+ space) " fee fi  fo\tfum\n")       ;=> ("" "fee" "fi" "fo" "fum" "")
(regexp-split '(",;") "a,,b,")                       ;=> ("a" "" "b" "")
(regexp-split '(* digit) "abc123def456ghi789")       ;=> ("abc" "def" "ghi" "")
(regexp-split '(",") "")                             ;=> ("")
(regexp-split '(+ digit) "a1b22c333d" 2 8)           ;=> ("b" "c" "")
```

see: regexp-partition, srfi-130:string-split

@proc regexp-partition
(regexp-partition re string) → list
(regexp-partition re string start) → list
(regexp-partition re string start end) → list

Returns *string* cut into alternating unmatched and matched substrings, starting with an unmatched one.

Elements at even positions (0, 2, …) are unmatched text, which may be `""`, and
elements at odd positions are non-empty matches. No trailing `""` is added after
a final match, and an empty *string* gives `("")`. If you concatenate the result,
you get the input back. The result is the output of [[regexp-split]] interleaved
with that of [[regexp-extract]].

```scheme
(regexp-partition '(+ (or space punct)) "Hello, world!\n")  ;=> ("Hello" ", " "world" "!\n")
(regexp-partition '(+ (or space punct)) "¿Dónde Estás?")   ;=> ("" "¿" "Dónde" " " "Estás" "?")
(regexp-partition '(* digit) "abc123def456ghi789")         ;=> ("abc" "123" "def" "456" "ghi" "789")
(regexp-partition '(+ digit) "abc")                        ;=> ("abc")
(regexp-partition '(+ digit) "")                           ;=> ("")
```

## Replacing

@proc regexp-replace
(regexp-replace re string subst) → string
(regexp-replace re string subst start) → string
(regexp-replace re string subst start end) → string
(regexp-replace re string subst start end count) → string

Returns *string* with the *count*th match of *re* (from 0, default 0) replaced by *subst*.

*subst* is one of the following:

- A string, which is inserted literally.
- An integer *n* or a symbol *name*, which inserts submatch *n* or the named
  submatch (or `""` if that submatch did not take part).
- `'pre` or `'post`, which inserts the text before or after the match.
- A list of any of the above, whose insertions are concatenated.
- A procedure, which is called with the match object and returns the string to
  insert.

The SRFI defines only the first three. Lists and procedures are a
post-finalization extension that Chibi supports. *start* and *end* restrict both
the search and the result, so the result is the same as if *string* were
`(substring string start end)`. An *end* of `#f` means the length of the string.
If there are fewer than *count* + 1 matches, the selected substring is returned
unchanged.

```scheme
(regexp-replace '(+ space) "one two three" "_")            ;=> "one_two three"
(regexp-replace '(+ space) "one two three" "_" 0 #f 1)     ;=> "one two_three"
(regexp-replace '(+ space) "one two three" "_" 0 #f 2)     ;=> "one two three"
(regexp-replace '(+ space) "one two three" "_" 4)          ;=> "two_three"
(regexp-replace '(: ($ (+ alpha)) "@" ($ (+ alpha))) "mail bob@example now" '(2 "@" 1))
                                                           ;=> "mail example@bob now"
(regexp-replace '(+ digit) "ab12cd" '("[" pre "|" post "]"))  ;=> "ab[ab|cd]cd"
(regexp-replace '(+ digit) "a12b"
                (lambda (m) (number->string (* 2 (string->number (regexp-match-submatch m 0))))))
                                                           ;=> "a24b"
```

```scheme skip=chibi
(regexp-replace '(+ space) "one two three" "_" 4 6)        ;=> "tw"
```

> **Portability:** When *start* or *end* is given and nothing matches, Chibi
> returns the whole *string* instead of the selected substring.

see: regexp-replace-all

@proc regexp-replace-all
(regexp-replace-all re string subst) → string
(regexp-replace-all re string subst start) → string
(regexp-replace-all re string subst start end) → string

Returns *string* with every non-overlapping match of *re* replaced by *subst*.

*subst*, *start* and *end* are as for [[regexp-replace]].

```scheme
(regexp-replace-all '(+ space) "one two three" "_")       ;=> "one_two_three"
(regexp-replace-all '(-> n (+ digit)) "a1b22" '("<" n ">"))  ;=> "a<1>b<22>"
(regexp-replace-all '(+ digit) "no digits" "#")           ;=> "no digits"
(regexp-replace-all '(w/nocase "cat") "Cat cAT dog" "dog")  ;=> "dog dog dog"
```

```scheme skip=chibi
(regexp-replace-all '(+ space) "one two three four" "_" 4 13)   ;=> "two_three"
```

> **Portability:** With *end* before the end of the string, Chibi keeps the text
> after *end* in the result (`"two_three four"` above) instead of dropping it.
