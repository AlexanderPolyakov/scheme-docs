---
title: SRFI 111: Boxes
summary: Single-cell mutable containers: box, unbox, set-box!.
group: Data
order: 8
lib: (srfi 111)
spec: [SRFI 111](https://srfi.schemers.org/srfi-111/srfi-111.html)
imports: (srfi 111)
---

A *box* is a mutable container that holds one value. Because a box has its own
identity, it can be shared. If two data structures hold the same box, each sees
updates made through the other, and a procedure that receives a box can change
what the caller sees (call by reference). A box works like a record with one
field. Boxes are a disjoint type, distinct from pairs, vectors and records defined
by the program.

```scheme
(define counter (box 0))
(define (bump! b) (set-box! b (+ (unbox b) 1)))
(bump! counter)
(bump! counter)
(unbox counter)          ;=> 2
```

The library is small and its specification is final. R7RS has no box type, so
programs that need one usually substitute a one-element vector, a pair, or a
closure over a variable. Both Guile and chibi provide SRFI 111.

## Literal syntax

SRFI 111 does not define a read syntax for boxes. `#&datum`, accepted by Racket,
Chez, Gambit and Chicken, is not portable and is a read error in both Guile and
chibi. Create boxes at run time with [[box]].

## Equivalence

Boxes compare like records. Two boxes are [[eq?]] and [[eqv?]] only if they come from
the same call to [[box]]. Whether [[equal?]] compares the contents of boxes depends
on the implementation. Guile and chibi do compare contents, but portable code should
unbox the values and compare them explicitly.

```scheme
(define a (box 1))
(define b (box 1))
(eq? a a)                          ;=> #t
(eqv? a b)                         ;=> #f
(equal? (unbox a) (unbox b))       ;=> #t
(equal? a b)                       ; unspecified
```

## Boxes

@proc box
(box obj) → box

Returns a newly allocated box containing *obj*.

Any object may be boxed, including another box.

```scheme
(unbox (box 'a))                   ;=> a
(unbox (unbox (box (box 42))))     ;=> 42
(box? (box #f))                    ;=> #t
(eq? (box 1) (box 1))              ;=> #f
```

see: unbox, set-box!

@proc box?
(box? obj) → boolean

Returns `#t` if *obj* is a box.

Boxes are disjoint from every other type, including one-element vectors and pairs.

```scheme
(box? (box 1))                     ;=> #t
(box? (vector 1))                  ;=> #f
(box? '(1))                        ;=> #f
(box? 1)                           ;=> #f
```

@proc unbox
(unbox box) → obj

Returns the current contents of *box*.

It is an error if *box* is not a box. Both Guile and chibi signal an error in that case.

```scheme
(define b (box "x"))
(unbox b)                          ;=> "x"
(set-box! b "y")
(unbox b)                          ;=> "y"
(unbox (vector 1))                 ;=> error
```

see: set-box!

@proc set-box!
(set-box! box obj) → unspecified

Replaces the contents of *box* with *obj*.

Every holder of the same box sees the new value. The previous contents are not
copied, and `set-box!` does not return them.

```scheme
(define shared (box '()))
(define holders (list shared shared))
(set-box! (car holders) '(updated))
(unbox (cadr holders))             ;=> (updated)
```

The following example uses a box as an out-parameter:

```scheme
(define (split-sign n sign-out)
  (set-box! sign-out (if (negative? n) '- '+))
  (abs n))
(define s (box #f))
(split-sign -5 s)                  ;=> 5
(unbox s)                          ;=> -
```

see: unbox, box
