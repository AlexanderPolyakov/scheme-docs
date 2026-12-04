---
title: "SRFI 14: Character-set Library"
summary: Character sets as values; set algebra, iteration, conversion, and the standard Unicode classes.
group: Strings & characters
order: 2
lib: (srfi 14)
spec: [SRFI 14](https://srfi.schemers.org/srfi-14/srfi-14.html)
imports: (srfi 14)
links: srfi-13, srfi-115, srfi-130
---

A *char-set* is a set of characters, a type disjoint from all others. SRFI 14
provides constructors, membership tests, set algebra and a fixed collection of
standard sets (`char-set:letter`, `char-set:whitespace`, …). The string
libraries [[srfi-13:]] and [[srfi-130:]] and the regular expressions of
[[srfi-115:]] accept char-sets wherever they accept a character class.

The SRFI is final (2000), and a 2019 post-finalization note asks
implementations to track current Unicode. Guile and Chibi both provide it. R7RS
has no char-set type, and its `char-alphabetic?`, `char-numeric?` and similar
procedures are predicates rather than sets. [[char-set-filter]] turns a
predicate into a set, and `(lambda (c) (char-set-contains? cs c))` turns a set
into a predicate.

```scheme
(define vowels (string->char-set "aeiou"))
(char-set-contains? vowels #\e)                         ;=> #t
(char-set->string (char-set-difference (string->char-set "hello world") vowels char-set:whitespace))
                                                        ;=> "dhlrw"
```

## Equality and order

Compare char-sets with [[char-set=]] and never with [[equal?]], because two equal
sets are `equal?` in Chibi but not in Guile. [[char-set->list]], [[char-set->string]],
[[char-set-fold]] and the cursor procedures visit members in an unspecified
order. Guile and Chibi both use ascending code-point order, and the examples on
this page show that order.

## Linear update

Every procedure whose name ends in `!` is a *linear-update* variant. It may
reuse the storage of its first char-set argument (the *base-cs* for
constructors) to build the result, but it is not required to. This means you
must use the return value instead of the argument, and you should call such a
procedure only when no other reference to the argument is live. The variants
without `!` always return a fresh char-set, even when the result equals an
argument.

```scheme
(define cs (char-set #\a #\b))
(char-set->list (char-set-adjoin! cs #\c))   ;=> (#\a #\b #\c)
;; cs itself may now be {a b} or {a b c}; do not use it again.
```

## Contents of the standard sets

The standard sets follow Unicode general categories, so their size depends on
the implementation's Unicode version. For example, `char-set:letter` has 131 756
members in Guile 3.0 and 138 387 in Chibi 0.12. The ASCII subset of each set is
fixed by the SRFI and is the same everywhere, so where code must behave the same
on every implementation, intersect with [[char-set:ascii]].

## Predicates and comparison

@proc char-set?
(char-set? obj) → boolean

Returns `#t` if *obj* is a char-set.

```scheme
(char-set? (char-set #\a))     ;=> #t
(char-set? char-set:empty)     ;=> #t
(char-set? "abc")              ;=> #f
(char-set? #\a)                ;=> #f
```

@proc char-set=
(char-set= cs ...) → boolean

Returns `#t` if all the char-sets contain the same characters.

With zero or one argument, `char-set=` returns `#t`, so `(apply char-set= sets)`
is safe on any list.

```scheme
(char-set= (char-set #\a #\b) (string->char-set "ba"))   ;=> #t
(char-set= (char-set #\a) (char-set #\a) (char-set #\b)) ;=> #f
(char-set= (char-set) char-set:empty)                    ;=> #t
(char-set=)                                              ;=> #t
```

see: char-set<=, char-set-hash

@proc char-set<=
(char-set<= cs ...) → boolean

Returns `#t` if each char-set is a subset of the next.

With zero or one argument, `char-set<=` returns `#t`.

```scheme
(char-set<= (char-set #\a) (char-set #\a #\b))                ;=> #t
(char-set<= (char-set #\a) (char-set #\a #\b) (char-set #\b)) ;=> #f
(char-set<= char-set:digit char-set:letter+digit)             ;=> #t
(char-set<=)                                                  ;=> #t
```

@proc char-set-hash
(char-set-hash cs) → integer
(char-set-hash cs bound) → integer

Returns a hash code for *cs* that is equal for sets that are [[char-set=]].

With a positive *bound* the result is in `[0, bound)`. Without *bound*, or with
*bound* 0, the range is implementation-defined. The actual values differ between
implementations, so only the invariant is portable.

```scheme
(= (char-set-hash (char-set #\a #\b) 100)
   (char-set-hash (string->char-set "ba") 100))   ;=> #t
(< (char-set-hash char-set:letter 16) 16)        ;=> #t
```

## Constructors

@proc char-set
(char-set char ...) → char-set

Returns a new char-set containing the given characters.

Duplicates are ignored, and with no arguments the result is an empty set.

```scheme
(char-set->list (char-set #\c #\a #\b #\a))  ;=> (#\a #\b #\c)
(char-set-size (char-set))                   ;=> 0
```

see: list->char-set, string->char-set

@proc list->char-set
(list->char-set char-list) → char-set
(list->char-set char-list base-cs) → char-set
(list->char-set! char-list base-cs) → char-set
alias: list->char-set!

Returns a char-set of the characters in *char-list*, added to *base-cs* if given.

`list->char-set` leaves *base-cs* unchanged; `list->char-set!` may reuse its
storage (see [[srfi-14#linear-update]]).

```scheme
(char-set->list (list->char-set '(#\b #\a #\b)))          ;=> (#\a #\b)
(char-set->list (list->char-set '(#\b #\a) (char-set #\z))) ;=> (#\a #\b #\z)
(char-set-size (list->char-set '()))                      ;=> 0
```

@proc string->char-set
(string->char-set string) → char-set
(string->char-set string base-cs) → char-set
(string->char-set! string base-cs) → char-set
alias: string->char-set!

Returns a char-set of the characters in *string*, added to *base-cs* if given.

This is the usual way to write a literal set. `string->char-set!` may reuse the storage of *base-cs*.

```scheme
(char-set->string (string->char-set "hello"))   ;=> "ehlo"
(char-set-size (string->char-set ""))           ;=> 0
```

```scheme skip=chibi
(char-set->string (string->char-set "ab" (char-set #\z)))   ;=> "abz"
```

> **Portability:** Chibi's `string->char-set` and `string->char-set!` accept only
> one argument, and passing *base-cs* raises an error. You can use
> `(char-set-union base-cs (string->char-set s))` instead.

@proc ucs-range->char-set
(ucs-range->char-set lower upper) → char-set
(ucs-range->char-set lower upper error?) → char-set
(ucs-range->char-set lower upper error? base-cs) → char-set
(ucs-range->char-set! lower upper error? base-cs) → char-set
alias: ucs-range->char-set!

Returns a char-set of the characters whose Unicode code points lie in `[lower, upper)`.

*lower* and *upper* are exact nonnegative integers with *lower* ≤ *upper*.
Code points with no corresponding Scheme character are skipped, unless
*error?* is true, in which case an error is signalled. The characters are added
to *base-cs* if given. `ucs-range->char-set!` may reuse the storage of *base-cs*.

```scheme
(char-set->string (ucs-range->char-set 97 100))                ;=> "abc"
(char-set->string (ucs-range->char-set 48 58))                 ;=> "0123456789"
(char-set->string (ucs-range->char-set 97 99 #f (char-set #\z))) ;=> "abz"
```

```scheme skip=guile
(char-set-size (ucs-range->char-set 65 65))                    ;=> 0
```

> **Portability:** Guile raises an error when *lower* = *upper* instead of
> returning an empty set.

Surrogate code points (`#xD800`–`#xDFFF`) are not characters in Guile, so a
range across them has 2048 fewer members there than in Chibi.

@proc char-set-filter
(char-set-filter pred cs) → char-set
(char-set-filter pred cs base-cs) → char-set
(char-set-filter! pred cs base-cs) → char-set
alias: char-set-filter!

Returns a char-set of the members of *cs* that satisfy *pred*, added to *base-cs* if given.

`char-set-filter` converts a character predicate into a set, with *cs* bounding
its domain. *pred* is called once per member before the procedure returns.
Filtering `char-set:full` calls *pred* over a million times, so filter a
smaller set where possible. `char-set-filter!` may reuse the storage of *base-cs*.

```scheme
(char-set->string (char-set-filter char-upper-case? (string->char-set "aBcD")))
                                                       ;=> "BD"
(char-set->string (char-set-filter char-numeric? char-set:ascii))
                                                       ;=> "0123456789"
(char-set->string (char-set-filter char-upper-case? (string->char-set "aB") (char-set #\z)))
                                                       ;=> "Bz"
```

@proc char-set-unfold
(char-set-unfold stop? mapper successor seed) → char-set
(char-set-unfold stop? mapper successor seed base-cs) → char-set
(char-set-unfold! stop? mapper successor seed base-cs) → char-set
alias: char-set-unfold!

Builds a char-set from the characters `(mapper seed)`, `(mapper (successor seed))`, … until `(stop? seed)` is true.

The characters are added to *base-cs*, which defaults to the empty set.
`char-set-unfold!` may reuse the storage of *base-cs*. This is the char-set
analogue of [[srfi-1:unfold]].

```scheme
(char-set->string (char-set-unfold null? car cdr '(#\x #\y #\x)))  ;=> "xy"
(char-set->string
  (char-set-unfold (lambda (i) (> i 3))
                   (lambda (i) (integer->char (+ 96 i)))
                   (lambda (i) (+ i 1))
                   1))                                            ;=> "abc"
(char-set->string (char-set-unfold null? car cdr '(#\x) (char-set #\a)))
                                                                  ;=> "ax"
```

@proc ->char-set
(->char-set x) → char-set

Coerces a string, character or char-set to a char-set.

A string becomes the set of its characters, and a character becomes a singleton
set. A char-set is returned as it is, without copying. The procedure is meant
for code that accepts any of the three as a character class argument.

```scheme
(char-set->string (->char-set "abba"))      ;=> "ab"
(char-set->string (->char-set #\x))         ;=> "x"
(let ((cs (char-set #\q)))
  (eq? cs (->char-set cs)))                 ;=> #t
```

@proc char-set-copy
(char-set-copy cs) → char-set

Returns a char-set with the same members as *cs* that linear-update procedures can modify without affecting *cs*.

An implementation whose `!` procedures never mutate may return *cs* itself.

```scheme
(define a (char-set #\a))
(define b (char-set-copy a))
(char-set->string (char-set-adjoin! b #\z))   ;=> "az"
(char-set->string a)                          ;=> "a"
```

## Querying

@proc char-set-contains?
(char-set-contains? cs char) → boolean

Returns `#t` if *char* is a member of *cs*.

The set comes first in the argument list. The usual way to turn a char-set into
a predicate is:

```scheme
(char-set-contains? char-set:letter #\λ)     ;=> #t
(char-set-contains? char-set:letter #\1)     ;=> #f
(char-set-contains? char-set:empty #\a)      ;=> #f
(define (vowel? c) (char-set-contains? (string->char-set "aeiou") c))
(vowel? #\o)                                 ;=> #t
```

@proc char-set-size
(char-set-size cs) → k

Returns the number of characters in *cs*.

```scheme
(char-set-size (char-set #\a #\b #\a))   ;=> 2
(char-set-size char-set:empty)           ;=> 0
(char-set-size char-set:ascii)           ;=> 128
```

@proc char-set-count
(char-set-count pred cs) → k

Returns the number of members of *cs* that satisfy *pred*.

```scheme
(char-set-count char-upper-case? (string->char-set "aBcD"))   ;=> 2
(char-set-count char-numeric? char-set:ascii)                 ;=> 10
(char-set-count char-numeric? char-set:empty)                 ;=> 0
```

@proc char-set-every
(char-set-every pred cs) → obj
(char-set-any pred cs) → obj
alias: char-set-any

Returns whether *pred* is true for every member (`char-set-every`) or for some member (`char-set-any`) of *cs*.

Members are visited in an unspecified order. `char-set-any` returns the first
true value *pred* produces, so a predicate that returns its argument finds a
witness. On an empty set `char-set-every` returns `#t` and `char-set-any` returns `#f`.

```scheme
(char-set-every char-lower-case? (string->char-set "abc"))  ;=> #t
(char-set-any char-upper-case? (string->char-set "abc"))    ;=> #f
(char-set-any (lambda (c) (and (char-upper-case? c) c))
              (string->char-set "abC"))                     ;=> #\C
(char-set-every char-lower-case? char-set:empty)            ;=> #t
```

```scheme skip=guile
(char-set-any char-lower-case? char-set:empty)              ;=> #f
```

> **Portability:** Guile's `char-set-any` returns `#t` for an empty set.

@proc char-set->list
(char-set->list cs) → list

Returns a newly allocated list of the members of *cs*.

The order is unspecified (see [[srfi-14#equality-and-order]]).

```scheme
(char-set->list (string->char-set "cab"))   ;=> (#\a #\b #\c)
(char-set->list char-set:empty)             ;=> ()
```

@proc char-set->string
(char-set->string cs) → string

Returns a newly allocated string of the members of *cs*.

The order is unspecified (see [[srfi-14#equality-and-order]]).

```scheme
(char-set->string (string->char-set "hello"))   ;=> "ehlo"
(char-set->string char-set:hex-digit)           ;=> "0123456789ABCDEFabcdef"
(char-set->string char-set:empty)               ;=> ""
```

## Iteration

@proc char-set-fold
(char-set-fold kons knil cs) → obj

Folds *kons* over the members of *cs*, calling `(kons char acc)` with *knil* as the initial *acc*.

Returns *knil* for an empty set. Members are visited in an unspecified order.

```scheme
(char-set-fold cons '() (string->char-set "abc"))          ;=> (#\c #\b #\a)
(char-set-fold (lambda (c n) (+ n 1)) 0 char-set:digit)
  ; same as (char-set-size char-set:digit)
(char-set-fold (lambda (c n) (max n (char->integer c))) 0 (string->char-set "az"))
                                                           ;=> 122
(char-set-fold cons 'none char-set:empty)                  ;=> none
```

@proc char-set-for-each
(char-set-for-each proc cs) → unspecified

Calls *proc* on each member of *cs* for its effect.

The order is unspecified.

```scheme
(define n 0)
(char-set-for-each (lambda (c) (set! n (+ n (char->integer c))))
                   (string->char-set "ab"))
n                       ;=> 195
```

@proc char-set-map
(char-set-map proc cs) → char-set

Returns the char-set of the results of applying the char→char procedure *proc* to each member of *cs*.

The result can be smaller than *cs* when *proc* maps two members to the same character.

```scheme
(char-set->string (char-set-map char-upcase (string->char-set "abc")))  ;=> "ABC"
(char-set-size (char-set-map char-downcase (string->char-set "aA")))    ;=> 1
```

@proc char-set-cursor
(char-set-cursor cs) → cursor
(char-set-ref cs cursor) → char
(char-set-cursor-next cs cursor) → cursor
(end-of-char-set? cursor) → boolean
alias: char-set-ref, char-set-cursor-next, end-of-char-set?

Returns a cursor at the first member of *cs* (`char-set-cursor`) for low-level iteration over the set.

`char-set-ref` returns the member at *cursor*, `char-set-cursor-next` returns a
cursor at the following member, and `end-of-char-set?` returns `#t` once the
cursor has passed the last member. It is an error to pass an end cursor to
`char-set-ref` or `char-set-cursor-next`, or to use a cursor with a set other
than the one that created it. Cursors may be any type, including integers.
In most code [[char-set-fold]] or [[char-set-for-each]] is a better choice.
Cursors exist for loop macros and for stopping early.

```scheme skip=guile
(define cs (char-set #\G #\a #\T #\e #\c #\h))
(let lp ((cur (char-set-cursor cs)) (ans '()))
  (if (end-of-char-set? cur)
      ans
      (lp (char-set-cursor-next cs cur)
          (cons (char-set-ref cs cur) ans))))  ;=> (#\h #\e #\c #\a #\T #\G)
```

Reading the member before advancing works everywhere:

```scheme
(define cs (string->char-set "abc"))
(let lp ((cur (char-set-cursor cs)) (ans '()))
  (if (end-of-char-set? cur)
      ans
      (let ((c (char-set-ref cs cur)))
        (lp (char-set-cursor-next cs cur) (cons c ans)))))  ;=> (#\c #\b #\a)
(end-of-char-set? (char-set-cursor char-set:empty))         ;=> #t
```

> **Portability:** Guile's `char-set-cursor-next` advances its argument in place
> and returns it. Code that calls `char-set-ref` on a cursor after passing that
> cursor to `char-set-cursor-next`, as the SRFI's own example does when the
> arguments of `lp` are evaluated left to right, reads the wrong member or
> raises an error.

## Set algebra

@proc char-set-adjoin
(char-set-adjoin cs char ...) → char-set
(char-set-adjoin! cs char ...) → char-set
alias: char-set-adjoin!

Returns *cs* with the given characters added.

`char-set-adjoin` always returns a fresh set, even with no characters.
`char-set-adjoin!` may modify *cs*.

```scheme
(char-set->string (char-set-adjoin (char-set #\a) #\b #\a))   ;=> "ab"
(char-set->string (char-set-adjoin (char-set #\a)))           ;=> "a"
```

see: char-set-delete

@proc char-set-delete
(char-set-delete cs char ...) → char-set
(char-set-delete! cs char ...) → char-set
alias: char-set-delete!

Returns *cs* with the given characters removed.

Characters not in *cs* are ignored. `char-set-delete!` may modify *cs*.

```scheme
(char-set->string (char-set-delete (string->char-set "abc") #\b))  ;=> "ac"
(char-set->string (char-set-delete (char-set #\a) #\z))            ;=> "a"
```

@proc char-set-complement
(char-set-complement cs) → char-set
(char-set-complement! cs) → char-set
alias: char-set-complement!

Returns the set of all characters not in *cs*.

The result is relative to `char-set:full` and can have over a million members.
To complement within a smaller universe, use [[char-set-difference]], as in
`(char-set-difference char-set:ascii cs)`.

```scheme
(char-set-contains? (char-set-complement (char-set #\a)) #\a)  ;=> #f
(char-set-contains? (char-set-complement (char-set #\a)) #\b)  ;=> #t
(char-set-size (char-set-difference char-set:ascii char-set:graphic))  ;=> 34
```

@proc char-set-union
(char-set-union cs ...) → char-set
(char-set-union! cs1 cs2 ...) → char-set
alias: char-set-union!

Returns the set of characters that are in any of the arguments.

With no arguments, it returns an empty set. `char-set-union!` may modify *cs1*.

```scheme
(char-set->string (char-set-union (char-set #\a) (string->char-set "cb")))  ;=> "abc"
(char-set->string (char-set-union (char-set #\a)))                          ;=> "a"
(char-set-size (char-set-union))                                            ;=> 0
```

@proc char-set-intersection
(char-set-intersection cs ...) → char-set
(char-set-intersection! cs1 cs2 ...) → char-set
alias: char-set-intersection!

Returns the set of characters that are in every argument.

The SRFI defines `(char-set-intersection)` as `char-set:full`.
`char-set-intersection!` may modify *cs1*.

```scheme
(char-set->string (char-set-intersection (string->char-set "abc") (string->char-set "bcd")))
                                                           ;=> "bc"
(char-set->string (char-set-intersection char-set:ascii char-set:symbol))
                                                           ;=> "$+<=>^`|~"
```

> **Portability:** With no arguments, Chibi raises an error and Guile returns an
> empty set, so portable code should pass at least one set.

@proc char-set-difference
(char-set-difference cs1 cs2 ...) → char-set
(char-set-difference! cs1 cs2 ...) → char-set
alias: char-set-difference!

Returns the characters of *cs1* that are in none of the other arguments.

With one argument, it returns a copy of *cs1*. `char-set-difference!` may modify *cs1*.

```scheme
(char-set->string (char-set-difference (string->char-set "abcd") (char-set #\b) (char-set #\d)))
                                                        ;=> "ac"
(char-set->string (char-set-difference (char-set #\a)))  ;=> "a"
(char-set->string (char-set-difference char-set:hex-digit char-set:digit))
                                                        ;=> "ABCDEFabcdef"
```

@proc char-set-xor
(char-set-xor cs ...) → char-set
(char-set-xor! cs1 cs2 ...) → char-set
alias: char-set-xor!

Returns the set of characters that are in an odd number of the arguments.

For two sets this is the symmetric difference. With no arguments, it returns an
empty set. `char-set-xor!` may modify *cs1*.

```scheme
(char-set->string (char-set-xor (string->char-set "ab") (string->char-set "bc")))  ;=> "ac"
(char-set->string (char-set-xor (string->char-set "ab") (string->char-set "bc")
                                (string->char-set "cd")))                          ;=> "ad"
(char-set-size (char-set-xor))                                                     ;=> 0
```

@proc char-set-diff+intersection
(char-set-diff+intersection cs1 cs2 ...) → (values char-set char-set)
(char-set-diff+intersection! cs1 cs2 ...) → (values char-set char-set)
alias: char-set-diff+intersection!

Partitions *cs1* into the characters in none of the other sets and those in at least one, returned as two values.

This is equivalent to:

```scheme no-test
(values (char-set-difference cs1 cs2 ...)
        (char-set-intersection cs1 (char-set-union cs2 ...)))
```

`char-set-diff+intersection!` may modify both *cs1* and *cs2*.

```scheme skip=guile
(call-with-values
  (lambda () (char-set-diff+intersection (string->char-set "abcd") (string->char-set "bx")))
  (lambda (d i) (list (char-set->string d) (char-set->string i))))   ;=> ("acd" "b")
```

> **Portability:** Guile's `char-set-diff+intersection` returns wrong results
> (for the example above, `"b"` and `"bx"`), although its `!` variant is correct
> for two arguments. With three or more arguments, Chibi returns the intersection of all
> the arguments as the second value instead of *cs1* ∩ (*cs2* ∪ …). Computing
> the two sets with [[char-set-difference]] and [[char-set-intersection]] is portable.

## Standard character sets

The sets below are constants, so if you need to pass one to a `!` procedure,
copy it first with [[char-set-copy]].

@const char-set:lower-case
char-set:lower-case → char-set

Lowercase letters.

The ASCII members are `a`–`z`. Beyond ASCII the contents follow the
implementation's Unicode tables. Chibi uses the Unicode `Lowercase` property and
includes `#\xAA` (ª), but Guile does not.

```scheme
(char-set-contains? char-set:lower-case #\a)    ;=> #t
(char-set-contains? char-set:lower-case #\ß)    ;=> #t
(char-set-contains? char-set:lower-case #\A)    ;=> #f
```

@const char-set:upper-case
char-set:upper-case → char-set

Uppercase letters.

The ASCII members are `A`–`Z`. Titlecase digraphs such as `#\x01C5` (ǅ) are in
[[char-set:title-case]] rather than in this set.

```scheme
(char-set-contains? char-set:upper-case #\Q)       ;=> #t
(char-set-contains? char-set:upper-case #\x01C5)   ;=> #f
```

@const char-set:title-case
char-set:title-case → char-set

Titlecase letters (Unicode category Lt).

This set has 31 characters, all of them ligatures and digraphs such as ǅ and ǈ.
It has no ASCII members.

```scheme
(char-set-contains? char-set:title-case #\x01C5)   ;=> #t
(char-set-size char-set:title-case)                ;=> 31
(char-set-size (char-set-intersection char-set:ascii char-set:title-case))  ;=> 0
```

@const char-set:letter
char-set:letter → char-set

Letters (Unicode categories Lu, Ll, Lt, Lm, Lo).

Includes letters without case, such as CJK ideographs. The ASCII members are `A`–`Z` and `a`–`z`.

```scheme
(char-set-contains? char-set:letter #\λ)        ;=> #t
(char-set-contains? char-set:letter #\x4E2D)    ;=> #t
(char-set-contains? char-set:letter #\_)        ;=> #f
(char-set-size (char-set-intersection char-set:ascii char-set:letter))  ;=> 52
```

@const char-set:digit
char-set:digit → char-set

Decimal digits (Unicode category Nd).

Includes digits from other scripts. For ASCII `0`–`9` only, intersect with
[[char-set:ascii]] or use `(ucs-range->char-set 48 58)`.

```scheme
(char-set-contains? char-set:digit #\7)        ;=> #t
(char-set-contains? char-set:digit #\x0663)    ;=> #t  ; ARABIC-INDIC DIGIT THREE
(char-set->string (char-set-intersection char-set:ascii char-set:digit))  ;=> "0123456789"
```

@const char-set:letter+digit
char-set:letter+digit → char-set

The union of [[char-set:letter]] and [[char-set:digit]].

Underscore is not a member.

```scheme
(char-set-contains? char-set:letter+digit #\a)   ;=> #t
(char-set-contains? char-set:letter+digit #\_)   ;=> #f
(char-set-size (char-set-intersection char-set:ascii char-set:letter+digit))  ;=> 62
```

@const char-set:graphic
char-set:graphic → char-set

Letters, digits, punctuation and symbols, which are the characters that put ink on paper.

Space is not graphic. Within ASCII this set is the 94 characters from `!` to `~`.

```scheme
(char-set-contains? char-set:graphic #\a)        ;=> #t
(char-set-contains? char-set:graphic #\space)    ;=> #f
(char-set-size (char-set-intersection char-set:ascii char-set:graphic))  ;=> 94
```

@const char-set:printing
char-set:printing → char-set

The union of [[char-set:graphic]] and [[char-set:whitespace]].

```scheme
(char-set-contains? char-set:printing #\space)   ;=> #t
(char-set-contains? char-set:printing #\x7F)     ;=> #f
(char-set-size (char-set-intersection char-set:ascii char-set:printing))  ;=> 100
```

@const char-set:whitespace
char-set:whitespace → char-set

Unicode space, line and paragraph separators (Zs, Zl, Zp) plus tab, line feed, vertical tab, form feed and carriage return.

It includes no-break space `#\xA0` but excludes zero-width space `#\x200B`,
which is a format character.

```scheme
(char-set->list (char-set-intersection char-set:ascii char-set:whitespace))
  ;=> (#\tab #\newline #\x0B #\x0C #\return #\space)
(char-set-contains? char-set:whitespace #\xA0)     ;=> #t
(char-set-contains? char-set:whitespace #\x200B)   ;=> #f
```

@const char-set:blank
char-set:blank → char-set

Horizontal whitespace, meaning the Unicode space separators (Zs) plus tab.

It excludes line feed, carriage return, vertical tab and form feed.

```scheme
(char-set->list (char-set-intersection char-set:ascii char-set:blank))  ;=> (#\tab #\space)
(char-set-contains? char-set:blank #\newline)   ;=> #f
(char-set-contains? char-set:blank #\xA0)       ;=> #t
```

@const char-set:iso-control
char-set:iso-control → char-set

The ISO control characters: U+0000–U+001F and U+007F–U+009F.

```scheme
(char-set-size char-set:iso-control)            ;=> 65
(char-set-contains? char-set:iso-control #\x7F) ;=> #t
(char-set-contains? char-set:iso-control #\tab) ;=> #t
```

@const char-set:punctuation
char-set:punctuation → char-set

Punctuation (Unicode categories Pc, Pd, Ps, Pe, Pi, Pf, Po).

The 23 ASCII members are ``!"#%&'()*,-./:;?@[\]_{}``. `$`, `+`, `<`, `=`, `>`,
`^`, `` ` ``, `|` and `~` count as symbols rather than punctuation.

```scheme
(char-set->string (char-set-intersection char-set:ascii char-set:punctuation))
  ;=> "!\"#%&'()*,-./:;?@[\\]_{}"
(char-set-contains? char-set:punctuation #\+)   ;=> #f
```

@const char-set:symbol
char-set:symbol → char-set

Symbols (Unicode categories Sm, Sc, Sk, So).

```scheme
(char-set->string (char-set-intersection char-set:ascii char-set:symbol))  ;=> "$+<=>^`|~"
(char-set-contains? char-set:symbol #\x20AC)    ;=> #t  ; EURO SIGN
```

@const char-set:hex-digit
char-set:hex-digit → char-set

The 22 hexadecimal digit characters `0`–`9`, `A`–`F`, `a`–`f`.

This set is ASCII only, so unlike [[char-set:digit]] it never includes digits
from other scripts.

```scheme
(char-set->string char-set:hex-digit)           ;=> "0123456789ABCDEFabcdef"
(char-set-contains? char-set:hex-digit #\g)     ;=> #f
```

@const char-set:ascii
char-set:ascii → char-set

The 128 ASCII characters, U+0000–U+007F.

Intersecting with this set gives results that are identical on every implementation.

```scheme
(char-set-size char-set:ascii)                  ;=> 128
(char-set-contains? char-set:ascii #\é)         ;=> #f
```

@const char-set:empty
char-set:empty → char-set

The empty set.

```scheme
(char-set-size char-set:empty)                  ;=> 0
(char-set= char-set:empty (char-set))           ;=> #t
```

@const char-set:full
char-set:full → char-set

The set of every character.

Its size depends on the implementation's character repertoire.

```scheme
(char-set-contains? char-set:full #\x1F600)     ;=> #t
(char-set= char-set:full (char-set-complement char-set:empty))  ;=> #t
```
