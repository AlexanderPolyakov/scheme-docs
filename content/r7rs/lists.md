---
title: Pairs and Lists
summary: Pairs, proper and improper lists, list access, searching and association lists.
group: Data types
order: 4
lib: (scheme base)
spec: [R7RS §6.4](https://small.r7rs.org/attachment/r7rs.pdf)
---

A *pair* is a mutable record with two fields, the `car` and the `cdr`. A *list* is
either the empty list `'()` or a pair whose `cdr` is a list. Lists are singly linked,
so adding an element to the front is O(1), while `length`, `list-ref` and `append`
are O(n).

```scheme
(cons 1 (cons 2 (cons 3 '())))  ;=> (1 2 3)
(cons 1 2)                      ;=> (1 . 2)
(cons 1 (cons 2 3))             ;=> (1 2 . 3)
```

A chain of pairs that does not end in `'()` is an *improper list*, and it is
written with a dot. Procedures documented to take a *list* require a proper list,
so passing an improper or circular list is an error unless the entry says otherwise.

## Empty list and truth

The empty list `'()` is a distinct object and does not count as false. Only `#f`
is false in Scheme, so `(if '() 'yes 'no)` evaluates to `yes`. To test for the end
of a list, use [[null?]].

## Literal constants

Quoted lists are literal constants, and it is an error to mutate them. If you need
a list that you will modify later, build it with [[list]], [[cons]] or [[list-copy]].

```scheme no-test
(define xs '(1 2 3))
(set-car! xs 10)        ; error: xs is a literal constant
(define ys (list 1 2 3))
(set-car! ys 10)        ; fine
```

## Equality used by searching procedures

The `memq`/`memv`/`member` and `assq`/`assv`/`assoc` families differ only in the
equivalence predicate they use, which is [[eq?]], [[eqv?]] or [[equal?]]
respectively. The `q` variants are suited to symbols, the `v` variants to numbers
and characters, and the plain names to strings and nested structure. The
[[equivalence]] page explains the predicates in detail.

## Pairs

@proc cons
(cons obj1 obj2) → pair

Returns a newly allocated pair whose car is *obj1* and whose cdr is *obj2*.

The new pair is distinct (in the sense of [[eqv?]]) from every existing object.

```scheme
(cons 'a '())          ;=> (a)
(cons '(a) '(b c d))   ;=> ((a) b c d)
(cons "a" '(b c))      ;=> ("a" b c)
(cons 'a 3)            ;=> (a . 3)
(cons '(a b) 'c)       ;=> ((a b) . c)
```

@proc car
(car pair) → obj

Returns the contents of the car field of *pair*.

It is an error to take the `car` of the empty list.

```scheme
(car '(a b c))         ;=> a
(car '((a) b c d))     ;=> (a)
(car '(1 . 2))         ;=> 1
(car '())              ;=> error
```

see: cdr, list-ref

@proc cdr
(cdr pair) → obj

Returns the contents of the cdr field of *pair*.

For a proper list this is the list without its first element. It is an error to
take the `cdr` of the empty list.

```scheme
(cdr '((a) b c d))     ;=> (b c d)
(cdr '(1 . 2))         ;=> 2
(cdr '(a))             ;=> ()
(cdr '())              ;=> error
```

see: car, list-tail

@proc set-car!
(set-car! pair obj) → unspecified

Stores *obj* in the car field of *pair*.

It is an error if *pair* is a literal constant (a quoted list).

```scheme
(define p (list 1 2 3))
(set-car! p 'one)
p                      ;=> (one 2 3)
```

see: set-cdr!, list-set!

@proc set-cdr!
(set-cdr! pair obj) → unspecified

Stores *obj* in the cdr field of *pair*.

This can create improper or circular lists. It is an error if *pair* is a literal constant.

```scheme
(define p (list 1 2 3))
(set-cdr! p '(two))
p                      ;=> (1 two)
(set-cdr! (cdr p) 'end)
p                      ;=> (1 two . end)
```

@proc pair?
(pair? obj) → boolean

Returns `#t` if *obj* is a pair.

Neither the empty list nor a vector is a pair.

```scheme
(pair? '(a . b))       ;=> #t
(pair? '(a b c))       ;=> #t
(pair? '())            ;=> #f
(pair? '#(a b))        ;=> #f
```

see: null?, list?

@proc caar
(caar pair) → obj
(cadr pair) → obj
(cdar pair) → obj
(cddr pair) → obj
alias: cadr, cdar, cddr

Composes `car` and `cdr`, so that `(cadr x)` is `(car (cdr x))`.

To read a name, take the letters between `c` and `r` from right to left, where each
`a` stands for a `car` and each `d` for a `cdr`. These four procedures are in
`(scheme base)`, and the compositions of three and four accessors are in [[caaar]].

```scheme
(cadr '(1 2 3))        ;=> 2
(cddr '(1 2 3))        ;=> (3)
(caar '((a b) c))      ;=> a
(cdar '((a b) c))      ;=> (b)
(cadr '(1))            ;=> error
```

@proc caaar
(caaar pair) → obj
(cadddr pair) → obj
(cddddr pair) → obj
alias: caadr, cadar, caddr, cdaar, cdadr, cddar, cdddr, caaaar, caaadr, caadar, caaddr, cadaar, cadadr, caddar, cadddr, cdaaar, cdaadr, cdadar, cdaddr, cddaar, cddadr, cdddar, cddddr
lib: (scheme cxr)

Composes `car` and `cdr` three or four levels deep, in all twenty-four combinations.

`(caddr x)` is `(car (cdr (cdr x)))`, which is the third element of a list. The set
runs from `caaar` through `cddddr` and covers every combination of three and four
`a`/`d` letters. Deep compositions are hard to read, so for anything past the third
element prefer [[list-ref]] or named accessors.

```scheme
(caddr '(1 2 3 4))     ;=> 3
(cadddr '(1 2 3 4))    ;=> 4
(cdddr '(1 2 3 4))     ;=> (4)
(caadr '(1 (2 3)))     ;=> 2
```

## Lists

@proc null?
(null? obj) → boolean

Returns `#t` if *obj* is the empty list.

```scheme
(null? '())            ;=> #t
(null? '(a))           ;=> #f
(null? #f)             ;=> #f
(null? (cdr '(a)))     ;=> #t
```

@proc list?
(list? obj) → boolean

Returns `#t` if *obj* is a proper list.

`list?` walks the whole list, so it is O(n). It returns `#f` for a circular list
instead of looping forever. If you only need to check that a value is a non-empty
list cell, use [[pair?]].

```scheme
(list? '(a b c))       ;=> #t
(list? '())            ;=> #t
(list? '(a . b))       ;=> #f
(let ((x (list 'a)))
  (set-cdr! x x)
  (list? x))           ;=> #f
```

@proc make-list
(make-list k) → list
(make-list k fill) → list

Returns a newly allocated list of *k* elements.

If *fill* is given, each element is *fill*. Otherwise the contents are unspecified.

```scheme
(make-list 3 'x)       ;=> (x x x)
(make-list 0 'x)       ;=> ()
(length (make-list 2)) ;=> 2
```

@proc list
(list obj ...) → list

Returns a newly allocated list of its arguments.

```scheme
(list 'a (+ 3 4) 'c)   ;=> (a 7 c)
(list)                 ;=> ()
(list '(a) "b")        ;=> ((a) "b")
```

see: cons, make-list

@proc length
(length list) → k

Returns the number of elements in *list*.

`length` walks the whole list, so it is O(n). It is an error if *list* is improper
or circular.

```scheme
(length '(a b c))           ;=> 3
(length '(a (b) (c d e)))   ;=> 3
(length '())                ;=> 0
(length '(a . b))           ;=> error
```

@proc append
(append list ...) → list
(append list ... obj) → obj

Returns a list of the elements of the first *list* followed by the elements of the others.

All arguments except the last are copied. The result shares structure with the last
argument, which may be any object, and if it is not a list the result is improper.
With no arguments `append` returns `'()`, and with one argument it returns that
argument unchanged.

```scheme
(append '(x) '(y))          ;=> (x y)
(append '(a) '(b c d))      ;=> (a b c d)
(append '(a (b)) '((c)))    ;=> (a (b) (c))
(append '(a b) '(c . d))    ;=> (a b c . d)
(append '() 'a)             ;=> a
(append)                    ;=> ()
```

The following example shows that the last argument is not copied:

```scheme
(define tail (list 3 4))
(define xs (append (list 1 2) tail))
(eq? (cddr xs) tail)        ;=> #t
```

Calling `append` repeatedly in a loop takes quadratic time. It is usually better to
build the list with [[cons]] and [[reverse]] it once at the end.

@proc reverse
(reverse list) → list

Returns a newly allocated list of the elements of *list* in reverse order.

The argument is not modified. `reverse` is often used at the end of a loop that
accumulates its results with `cons`, as in the second example below.

```scheme
(reverse '(a b c))              ;=> (c b a)
(reverse '(a (b c) d (e (f))))  ;=> ((e (f)) d (b c) a)
(reverse '())                   ;=> ()
```

```scheme
(let loop ((i 0) (acc '()))
  (if (= i 4)
      (reverse acc)
      (loop (+ i 1) (cons (* i i) acc))))  ;=> (0 1 4 9)
```

@proc list-tail
(list-tail list k) → list

Returns the sublist of *list* obtained by omitting the first *k* elements.

Nothing is copied, so the result shares structure with *list*. It is an error if
*list* has fewer than *k* elements.

```scheme
(list-tail '(a b c d) 2)    ;=> (c d)
(list-tail '(a b c d) 0)    ;=> (a b c d)
(list-tail '(a b c d) 4)    ;=> ()
(list-tail '(a b) 3)        ;=> error
```

@proc list-ref
(list-ref list k) → obj

Returns the *k*th element of *list*, counting from zero.

This takes O(k) time. It is an error if *k* is not less than the length of *list*.
If you need random access, use a vector instead.

```scheme
(list-ref '(a b c d) 2)                   ;=> c
(list-ref '(a b c d) (exact (round 1.8))) ;=> c
(list-ref '(a b) 2)                       ;=> error
```

@proc list-set!
(list-set! list k obj) → unspecified

Stores *obj* in element *k* of *list*.

This takes O(k) time. It is an error if *k* is out of range or if *list* is a
literal constant.

```scheme
(let ((ls (list 'one 'two 'five!)))
  (list-set! ls 2 'three)
  ls)                         ;=> (one two three)
```

@proc list-copy
(list-copy obj) → obj

Returns a newly allocated copy of the pairs that make up the list *obj*.

Only the spine of the list is copied, so the copy shares its elements with the
original. An improper list is copied up to its final cdr, which is kept as is. If
*obj* is not a pair, it is returned unchanged.

```scheme
(define a '(1 8 2 8))
(define b (list-copy a))
(set-car! b 3)
b                             ;=> (3 8 2 8)
a                             ;=> (1 8 2 8)
(list-copy '(1 2 . 3))        ;=> (1 2 . 3)
(list-copy 'x)                ;=> x
```

## Searching

@proc memq
(memq obj list) → list or #f
(memv obj list) → list or #f
(member obj list) → list or #f
(member obj list compare) → list or #f
alias: memv, member

Returns the first sublist of *list* whose car is *obj*, or `#f` if there is none.

`memq` compares with [[eq?]], `memv` with [[eqv?]], and `member` with [[equal?]] or
with *compare* when given. *compare* is called as `(compare obj elem)`. Returning
the sublist rather than `#t` lets the result serve both as a truth value and as
the position of the match.

```scheme
(memq 'a '(a b c))              ;=> (a b c)
(memq 'b '(a b c))              ;=> (b c)
(memq 'a '(b c d))              ;=> #f
(memq (list 'a) '(b (a) c))     ;=> #f
(member (list 'a) '(b (a) c))   ;=> ((a) c)
(member "B" '("a" "b" "c") string-ci=?)  ;=> ("b" "c")
(memv 101 '(100 101 102))       ;=> (101 102)
```

Using `memq` on numbers is unreliable, because equal small integers may or may not
be `eq?`. For example:

```scheme
(memq 101 '(100 101 102))       ; unspecified: (101 102) or #f
```

@proc assq
(assq obj alist) → pair or #f
(assv obj alist) → pair or #f
(assoc obj alist) → pair or #f
(assoc obj alist compare) → pair or #f
alias: assv, assoc

Returns the first pair in the association list *alist* whose car is *obj*, or `#f` if there is none.

An association list is a list of pairs, each mapping a key (the car) to a value
(the cdr). `assq` compares keys with [[eq?]], `assv` with [[eqv?]], and `assoc` with
[[equal?]] or *compare*. Lookup is O(n), so for large tables you should use a hash
table such as [[srfi-69:]] instead.

```scheme
(define e '((a 1) (b 2) (c 3)))
(assq 'a e)                     ;=> (a 1)
(assq 'b e)                     ;=> (b 2)
(assq 'd e)                     ;=> #f
(assq (list 'a) '(((a)) ((b)) ((c))))   ;=> #f
(assoc (list 'a) '(((a)) ((b)) ((c))))  ;=> ((a))
(assoc 2.0 '((1 1) (2 4) (3 9)) =)     ;=> (2 4)
(assv 5 '((2 3) (5 7) (11 13)))         ;=> (5 7)
```

Earlier pairs shadow later ones, so you can add a binding by consing a new pair onto
the front of the list:

```scheme
(define env '((x . 1) (y . 2)))
(define env2 (cons '(x . 10) env))
(cdr (assq 'x env2))            ;=> 10
(cdr (assq 'x env))             ;=> 1
```
