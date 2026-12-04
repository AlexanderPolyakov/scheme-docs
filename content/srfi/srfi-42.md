---
title: SRFI 42: Eager Comprehensions
summary: Eager comprehensions such as list-ec, sum-ec and do-ec, which run loops of generators and filters and collect the results into lists, vectors, strings or folds.
group: Control & syntax
order: 4
lib: (srfi 42)
spec: [SRFI 42](https://srfi.schemers.org/srfi-42/srfi-42.html)
imports: (srfi 42)
links: srfi-41, srfi-1
---

A *comprehension* is a macro that runs a loop described by a sequence of
*qualifiers* and collects the values of a final expression:

```scheme
(list-ec (: i 1 4) (: j i) (list i j))      ;=> ((1 0) (2 0) (2 1) (3 0) (3 1) (3 2))
(sum-ec (: x '(1 2 3 4)) (if (odd? x)) (* x x))  ;=> 10
(string-ec (: c "hello") (char-upcase c))   ;=> "HELLO"
```

Comprehensions are eager, which means the loop runs to completion (or until the
comprehension stops it, as [[first-ec]] does) before the result is returned. If
you need a lazy equivalent, see [[srfi-41:stream-of]].

## Qualifiers and scope

The general form is `(name qualifier ... expr)`. A qualifier is a *generator*,
which binds variables to a sequence of values, or a *filter* or *command*
(`if`, `not`, `and`, `or`, `begin`, `nested`). Qualifiers nest from left to
right, like nested loops, so the rightmost generator varies fastest. The variables
of each generator are in scope in every qualifier to its right and in *expr*. If
there are no qualifiers, *expr* is evaluated once.

A generator evaluates its argument expressions once, before enumeration starts.
The effect of assigning to a generator variable is unspecified.

## Generators

Each generator has the form `(:name var arg ...)` or
`(:name var (index i) arg ...)`, where the optional [[index]] variable counts
from 0. The *typed* generators, such as [[:list]], [[:range]] and [[:port]], each
accept one type of sequence, while [[:]] dispatches on the run-time types of its
arguments. [[:parallel]], [[:while]] and [[:until]] combine and modify other
generators.

```scheme
(list-ec (: x (index i) "abc") (list x i))  ;=> ((#\a 0) (#\b 1) (#\c 2))
(list-ec (:parallel (: x '(a b c)) (:integers i)) (cons i x))  ;=> ((0 . a) (1 . b) (2 . c))
```

## Extension

You can extend SRFI 42 in three ways. A new comprehension is a macro that
expands to [[do-ec]] or [[fold-ec]]. A new typed generator is a macro, written in
continuation-passing style, that expands to another generator. To make [[:]]
accept a new argument type, you install a dispatcher. The
[Extension](#extension-1) group documents the procedures involved.

The SRFI is final (2003). It is available in Guile but not in Chibi.

## Comprehensions

@syntax do-ec
(do-ec qualifier ... command) → unspecified

Evaluates *command* once for each binding produced by the qualifiers, for its side effects.

This is the most basic comprehension, and every other comprehension can be
written in terms of `do-ec`.

```scheme
(do-ec (: i 3) (display i))                ;-| 012
(do-ec (: i 2) (: j 2) (display (list i j)))  ;-| (0 0)(0 1)(1 0)(1 1)
(do-ec (display "once"))                   ;-| once
```

@syntax list-ec
(list-ec qualifier ... expr) → list

Returns a newly allocated list of the values of *expr*, one per binding, in enumeration order.

```scheme
(list-ec (: i 5) (* i i))                  ;=> (0 1 4 9 16)
(list-ec (: i 10) (if (even? i)) i)        ;=> (0 2 4 6 8)
(list-ec 'only)                            ;=> (only)
(list-ec (: i 0) i)                        ;=> ()
```

@syntax append-ec
(append-ec qualifier ... expr) → list

Returns the concatenation of the lists produced by *expr*.

This is equivalent to `(apply append (list-ec qualifier ... expr))`.

```scheme
(append-ec (: i 3) (list i i))             ;=> (0 0 1 1 2 2)
(append-ec (: x '((a) () (b c))) x)        ;=> (a b c)
```

@syntax string-ec
(string-ec qualifier ... expr) → string

Returns a newly allocated string of the characters produced by *expr*.

```scheme
(string-ec (: c "abc") (char-upcase c))    ;=> "ABC"
(string-ec (: i 3) #\x)                    ;=> "xxx"
(string-ec (: i 0) #\x)                    ;=> ""
```

@syntax string-append-ec
(string-append-ec qualifier ... expr) → string

Returns the concatenation of the strings produced by *expr*.

```scheme
(string-append-ec (: s '("ab" "" "c")) s)  ;=> "abc"
(string-append-ec (: i 3) (number->string i))  ;=> "012"
```

@syntax vector-ec
(vector-ec qualifier ... expr) → vector

Returns a newly allocated vector of the values of *expr*.

```scheme
(vector-ec (: i 4) (* i 10))               ;=> #(0 10 20 30)
(vector-ec (: i 0) i)                      ;=> #()
```

see: vector-of-length-ec

@syntax vector-of-length-ec
(vector-of-length-ec k qualifier ... expr) → vector

Returns a vector of the values of *expr*, like [[vector-ec]], but with a length *k* known in advance.

Because the length is known, no intermediate list is built. An error is signalled
if the qualifiers produce more or fewer than *k* values.

```scheme
(vector-of-length-ec 3 (: i 3) (* i i))    ;=> #(0 1 4)
(vector-of-length-ec 2 (: i 3) i)          ;=> error
(vector-of-length-ec 4 (: i 3) i)          ;=> error
```

@syntax sum-ec
(sum-ec qualifier ... expr) → number

Returns the sum of the values of *expr*, or 0 if there are none.

```scheme
(sum-ec (: i 1 11) i)                      ;=> 55
(sum-ec (: x '(0.5 1)) x)                  ;=> 1.5
(sum-ec (: i 0) i)                         ;=> 0
```

@syntax product-ec
(product-ec qualifier ... expr) → number

Returns the product of the values of *expr*, or 1 if there are none.

```scheme
(product-ec (: i 1 6) i)                   ;=> 120
(product-ec (: i 0) i)                     ;=> 1
```

@syntax min-ec
(min-ec qualifier ... expr) → number
(max-ec qualifier ... expr) → number
alias: max-ec

Returns the minimum or maximum of the values of *expr*, which must be non-empty.

As with [[min]] and [[max]], the result is inexact if any value is inexact. If
you need a default value for empty input, use [[fold3-ec]].

```scheme
(min-ec (: x '(3 1 2)) x)                  ;=> 1
(max-ec (: x '(3 1 2)) (- x))              ;=> -1
(max-ec (: x '(1 2.0)) x)                  ;=> 2.0
(min-ec (: x '()) x)                       ;=> error
```

@syntax any?-ec
(any?-ec qualifier ... test) → boolean

Returns `#t` as soon as *test* is true for a binding, or `#f` if it never is.

Enumeration stops at the first binding for which *test* is true. The result is
`#t` even when *test* returns some other true value, and it is `#f` for an empty
sequence.

```scheme
(any?-ec (: x '(1 2 3)) (even? x))         ;=> #t
(any?-ec (: x '(1 2 3)) (and (even? x) x)) ;=> #t
(any?-ec (: x '()) #t)                     ;=> #f
(any?-ec (:integers i) (> i 100))          ;=> #t
```

see: first-ec

@syntax every?-ec
(every?-ec qualifier ... test) → boolean

Returns `#f` as soon as *test* is false for a binding, or `#t` if it never is.

The result for an empty sequence is `#t`.

```scheme
(every?-ec (: x '(1 3 5)) (odd? x))        ;=> #t
(every?-ec (: x '(1 2 3)) (odd? x))        ;=> #f
(every?-ec (: x '()) #f)                   ;=> #t
```

@syntax first-ec
(first-ec default qualifier ... expr) → obj

Returns *expr* for the first binding, stopping enumeration there, or *default* if there are no bindings.

Combined with an `if` filter, `first-ec` finds the first value that satisfies a
condition. Since it stops at the first binding, it also works with infinite
generators.

```scheme
(first-ec 'none (: x '(1 4 9)) (if (> x 2)) x)  ;=> 4
(first-ec 'none (: x '()) x)               ;=> none
(first-ec #f (:integers n) (if (> (* n n) 50)) n)  ;=> 8
```

@syntax last-ec
(last-ec default qualifier ... expr) → obj

Returns *expr* for the last binding, or *default* if there are no bindings.

Unlike [[first-ec]], this form always runs the whole enumeration.

```scheme
(last-ec 'none (: x '(1 2 3)) x)           ;=> 3
(last-ec 'none (: x '(1 2 3)) (if (> x 5)) x)  ;=> none
```

@syntax fold-ec
(fold-ec x0 qualifier ... expr f2) → obj

Folds `(f2 value acc)` over the values of *expr*, starting with *acc* = *x0*.

*x0* is evaluated outside the scope of the qualifiers. *f2* is inside that scope
and is evaluated once per value. As in SRFI 1 [[srfi-1:fold]], *f2* receives the
element first and the accumulator second.

```scheme
(fold-ec 0 (: x '(1 2 3)) x +)             ;=> 6
(fold-ec '() (: x '(1 2 3)) x cons)        ;=> (3 2 1)
(fold-ec 'init (: x '()) x cons)           ;=> init
```

@syntax fold3-ec
(fold3-ec x0 qualifier ... expr f1 f2) → obj

Folds like [[fold-ec]], but starts the accumulator as `(f1 first-value)` and evaluates *x0* only if there are no values.

Because *x0* is evaluated only for empty input, it can signal an error or return
a sentinel value. This form corresponds to `reduce` in SRFI 1.

```scheme
(fold3-ec 'empty (: x '(3 1 2)) x (lambda (x) x) min)  ;=> 1
(fold3-ec 'empty (: x '()) x (lambda (x) x) min)       ;=> empty
(fold3-ec 'empty (: x '(1 2 3)) x list cons)           ;=> (3 2 1)
(fold3-ec (error "no values") (: x '()) x - -)         ;=> error
```

## Qualifiers

@aux if
(if test)
(not test)
(and test ...)
(or test ...)
alias: not, and, or

Skips the bindings for which the test fails, so the qualifiers to the right run only for the remaining bindings.

`(not t)`, `(and t ...)` and `(or t ...)` are abbreviations for `(if (not t))`,
`(if (and t ...))` and `(if (or t ...))`. A filter skips bindings but does not stop
the enumeration. To stop it, use [[:while]] or [[:until]].

```scheme
(list-ec (: i 10) (if (odd? i)) i)                 ;=> (1 3 5 7 9)
(list-ec (: i 10) (not (odd? i)) i)                ;=> (0 2 4 6 8)
(list-ec (: i 10) (and (odd? i) (> i 4)) i)        ;=> (5 7 9)
(list-ec (: i 10) (or (= i 1) (= i 8)) i)          ;=> (1 8)
(list-ec (: i 3) (if (> i 0)) (: j i) (list i j))  ;=> ((1 0) (2 0) (2 1))
```

@aux begin
(begin command ... expr)

Evaluates its body once for each binding of the qualifiers to its left, for side effects.

```scheme
(list-ec (: i 3) (begin (display i)) (* i 10))  ;=> (0 10 20)
;-| 012
```

@aux nested
(nested qualifier ...)

Groups several qualifiers into one, with the same effect as writing them in place.

This is used when you write new comprehensions with `syntax-rules`, because it
reduces any number of qualifiers to exactly one. `(nested)` produces a single
empty binding.

```scheme
(list-ec (nested (: i 2) (: j 2)) (list i j))  ;=> ((0 0) (0 1) (1 0) (1 1))
(list-ec (nested) 'x)                          ;=> (x)
```

@aux index
(index var)

Binds *var* to the exact position, from 0, of the current value of the generator it appears in.

The `index` form is written after the generator's variable. Every generator
except [[:do]] accepts it.

```scheme
(list-ec (:list x (index i) '(a b)) (cons i x))    ;=> ((0 . a) (1 . b))
(list-ec (:range x (index i) 10 13) (cons i x))    ;=> ((0 . 10) (1 . 11) (2 . 12))
(list-ec (: x (index i) '(a b)) (: y (index j) "xy") (list i j))  ;=> ((0 0) (0 1) (1 0) (1 1))
```

## Generators

@syntax :
(: var arg1 arg ...)
(: var (index i) arg1 arg ...)

Runs *var* through a sequence chosen at run time by the number and types of the *arg*s.

The initial dispatcher checks the following cases in order and uses the first
one that matches:

| Arguments | Acts as |
|---|---|
| all lists | [[:list]] |
| all strings | [[:string]] |
| all vectors | [[:vector]] |
| 1 to 3 exact integers | [[:range]] |
| 1 to 3 reals | [[:real-range]] |
| 2 characters | [[:char-range]] |
| an input port, optionally a read procedure | [[:port]] |

Any other combination signals an error. The dispatch happens every time the
generator is entered, so the typed generators are faster in inner loops.

```scheme
(list-ec (: x '(1 2) '(3)) x)              ;=> (1 2 3)
(list-ec (: i 2 5) i)                      ;=> (2 3 4)
(list-ec (: x 0 1 0.5) x)                  ;=> (0.0 0.5)
(list-ec (: c #\a #\c) c)                  ;=> (#\a #\b #\c)
(list-ec (: x (open-input-string "1 2")) x)  ;=> (1 2)
(list-ec (: x 'sym) x)                     ;=> error
```

@syntax :list
(:list var list1 list ...) → generator
(:string var string1 string ...) → generator
(:vector var vector1 vector ...) → generator
alias: :string, :vector

Runs *var* through the elements of the lists, strings or vectors, one argument after another.

The result is the same as if the arguments were appended, but no new sequence is
allocated.

```scheme
(list-ec (:list x '(1 2) '() '(3)) x)      ;=> (1 2 3)
(list-ec (:string c (index i) "a" "b") (cons c i))  ;=> ((#\a . 0) (#\b . 1))
(list-ec (:vector x #(1 2) #(3)) x)        ;=> (1 2 3)
(list-ec (:list x 'not-a-list) x)          ;=> error
```

@syntax :range
(:range var stop) → generator
(:range var start stop) → generator
(:range var start stop step) → generator

Runs *var* through the exact integers from *start* (default 0) up to but excluding *stop*, by *step* (default 1).

The arguments must be exact integers, and *step* must be nonzero. With a negative
*step*, the range counts down and stops before reaching or crossing *stop*. An
empty range is allowed and produces no values.

```scheme
(list-ec (:range i 3) i)                   ;=> (0 1 2)
(list-ec (:range i 2 5) i)                 ;=> (2 3 4)
(list-ec (:range i 10 0 -3) i)             ;=> (10 7 4 1)
(list-ec (:range i 5 2) i)                 ;=> ()
(list-ec (:range i 0 1.5) i)               ;=> error
```

@syntax :real-range
(:real-range var stop) → generator
(:real-range var start stop) → generator
(:real-range var start stop step) → generator

Runs *var* through *start* + *i* × *step* for *i* = 0, 1, ... while *i* < (*stop* − *start*) / *step*.

*start* defaults to 0 and *step* to 1. Each value is computed from the index
rather than by repeated addition, which avoids accumulating rounding error. If any
argument is inexact, every value is inexact.

```scheme
(list-ec (:real-range x 0 1 0.25) x)       ;=> (0.0 0.25 0.5 0.75)
(list-ec (:real-range x 0 1 1/3) x)        ;=> (0 1/3 2/3)
(list-ec (:real-range x 3) x)              ;=> (0 1 2)
```

@syntax :char-range
(:char-range var min max) → generator

Runs *var* through the characters from *min* to *max* inclusive, in [[char<=?]] order.

If *max* precedes *min*, the generator produces no values.

```scheme
(list-ec (:char-range c #\a #\e) c)        ;=> (#\a #\b #\c #\d #\e)
(string-ec (:char-range c #\0 #\3) c)      ;=> "0123"
(list-ec (:char-range c #\e #\a) c)        ;=> ()
```

@syntax :port
(:port var port) → generator
(:port var port reader) → generator

Runs *var* through the values `(reader port)` returns until an eof object.

*reader* defaults to [[read]]. The generator does not close the port.

```scheme
(list-ec (:port x (open-input-string "1 (2) c")) x)  ;=> (1 (2) c)
(list-ec (:port c (open-input-string "ab") read-char) c)  ;=> (#\a #\b)
(list-ec (:port x (open-input-string "")) x)  ;=> ()
```

@syntax :integers
(:integers var) → generator

Runs *var* through 0, 1, 2, ... without end.

Because it never ends on its own, `:integers` is mostly used as a counter in
[[:parallel]], under [[:while]] or [[:until]], or with a comprehension that stops
early, such as [[first-ec]].

```scheme
(list-ec (:parallel (:integers i) (: x "ab")) (list i x))  ;=> ((0 #\a) (1 #\b))
(list-ec (:while (:integers i) (< (* i i) 20)) i)          ;=> (0 1 2 3 4)
```

@syntax :let
(:let var expr) → generator

Binds *var* to the value of *expr*, as a generator of exactly one value.

You can use `:let` to introduce an intermediate variable for the qualifiers that
follow it. With [[index]], the index is 0.

```scheme
(list-ec (: i 4) (:let sq (* i i)) (if (odd? sq)) sq)  ;=> (1 9)
(list-ec (:let x (index i) 'v) (list x i))  ;=> ((v 0))
```

@syntax :do
(:do (lb ...) ne1? (ls ...)) → generator
(:do (let (ob ...) oc ...) (lb ...) ne1? (let (ib ...) ic ...) ne2? (ls ...)) → generator

Defines a generator as a named-`let` loop, which is the basis for writing new generators.

The full form expands to this skeleton, where *payload* is the rest of the
comprehension:

```scheme no-test
(let (ob ...)
  oc ...
  (let loop (lb ...)
    (if ne1?
        (let (ib ...)
          ic ...
          payload
          (if ne2? (loop ls ...))))))
```

*lb* are the loop bindings, *ne1?* is tested before each iteration and *ne2?*
after it, and *ls* are the new values of the loop variables. The variables of
*lb* and *ib* are visible to the rest of the comprehension. `:do` does not accept
an [[index]] variable.

```scheme
(list-ec (:do ((i 0)) (< i 3) ((+ i 1))) i)  ;=> (0 1 2)
(list-ec (:do (let ((lim 3))) ((i 0)) (< i lim)
              (let ((j (* i 10)))) #t
              ((+ i 1)))
         j)                                ;=> (0 10 20)
(list-ec (:do ((x 1)) (< x 20) ((* x 2))) x)  ;=> (1 2 4 8 16)
```

## Combining generators

@syntax :parallel
(:parallel generator ...) → generator

Runs the generators in lock step and stops when the first of them ends.

The variables of all the generators share one scope, so their names must be
distinct.

```scheme
(list-ec (:parallel (: x '(a b c)) (: y "xy")) (list x y))  ;=> ((a #\x) (b #\y))
(list-ec (:parallel (:range i 3) (:range j 10 20)) (+ i j))  ;=> (10 12 14)
```

Nesting the generators instead produces all pairs:

```scheme
(list-ec (: x '(a b)) (: y "xy") (list x y))  ;=> ((a #\x) (a #\y) (b #\x) (b #\y))
```

@syntax :while
(:while generator test) → generator

Runs *generator* while *test*, evaluated in the scope of its variables, is true, and stops when it is first false.

Unlike an [[if]] filter, `:while` ends the generator, so you can use it to stop
an infinite one. The value for which *test* is false is not processed.

```scheme
(list-ec (:while (: i 10) (< i 3)) i)      ;=> (0 1 2)
(list-ec (: i 10) (if (< i 3)) i)          ;=> (0 1 2)
(list-ec (:while (: x '(2 4 5 6)) (even? x)) x)  ;=> (2 4)
```

@syntax :until
(:until generator test) → generator

Runs *generator* until *test* is true, including the binding for which it first becomes true.

```scheme
(list-ec (:until (: i 10) (>= i 3)) i)     ;=> (0 1 2 3)
(list-ec (:until (: x '(2 4 5 6)) (odd? x)) x)  ;=> (2 4 5)
(list-ec (:until (:integers x (index i)) (>= x 2)) (list x i))  ;=> ((0 0) (1 1) (2 2))
```

## Extension

@syntax :dispatched
(:dispatched var dispatch arg1 arg ...) → generator
(:dispatched var (index i) dispatch arg1 arg ...) → generator

Runs *var* through the generator procedure that `(dispatch (list arg1 arg ...))` returns.

An error is signalled if the dispatcher returns something other than a procedure.
The generator procedure *g* is called as `(g eof)` until it returns its argument
*eof*. [[:]] is the same as `:dispatched` with the global dispatcher.

```scheme
(define (symbol-dispatch args)
  (cond ((null? args) 'symbols)
        ((and (= (length args) 1) (symbol? (car args)))
         (:generator-proc (:string (symbol->string (car args)))))
        (else #f)))
(list-ec (:dispatched c symbol-dispatch 'hi) c)  ;=> (#\h #\i)
(list-ec (:dispatched c symbol-dispatch 42) c)   ;=> error
```

@syntax :generator-proc
(:generator-proc (generator arg ...)) → procedure

Returns a generator procedure that yields the values of the typed generator `(generator var arg ...)`.

The generator form is written without its variable. The returned procedure keeps
its own state, so each call `(g eof)` returns the next value, and once the values
are exhausted it returns *eof*.

```scheme
(define g (:generator-proc (:list '(1 2))))
(g 'done)                                  ;=> 1
(g 'done)                                  ;=> 2
(g 'done)                                  ;=> done
```

@proc :-dispatch-ref
(:-dispatch-ref) → procedure

Returns the dispatcher currently used by [[:]].

A dispatcher called with `'()` returns a description of itself.

```scheme
((:-dispatch-ref) '())                     ;=> SRFI42
(procedure? ((:-dispatch-ref) '((1 2))))   ;=> #t
((:-dispatch-ref) '(sym))                  ;=> #f
```

@proc :-dispatch-set!
(:-dispatch-set! dispatcher) → unspecified

Installs *dispatcher* as the global dispatcher of [[:]].

The change affects every later use of `:` in the program. You should usually
extend the existing dispatcher with [[dispatch-union]] rather than replace it.

```scheme
(define (symbol-dispatch args)
  (cond ((null? args) 'symbols)
        ((and (= (length args) 1) (symbol? (car args)))
         (:generator-proc (:string (symbol->string (car args)))))
        (else #f)))
(define saved (:-dispatch-ref))
(:-dispatch-set! (dispatch-union saved symbol-dispatch))
(list-ec (: c 'abc) c)                     ;=> (#\a #\b #\c)
((:-dispatch-ref) '())                     ;=> (SRFI42 symbols)
(:-dispatch-set! saved)
(list-ec (: c 'abc) c)                     ;=> error
```

@proc make-initial-:-dispatch
(make-initial-:-dispatch) → procedure

Returns a new copy of the dispatcher that [[:]] uses at startup.

```scheme
((make-initial-:-dispatch) '())            ;=> SRFI42
(list-ec (:dispatched x (make-initial-:-dispatch) 3) x)  ;=> (0 1 2)
```

@proc dispatch-union
(dispatch-union d1 d2) → procedure

Returns a dispatcher that recognizes the cases of both *d1* and *d2*.

Both dispatchers are always consulted, and an error is signalled if both accept
the same arguments. The description of the result combines both descriptions.

```scheme
(define (int-dispatch args)
  (cond ((null? args) 'ints)
        ((and (= (length args) 1) (integer? (car args)))
         (:generator-proc (:list (list (car args)))))
        (else #f)))
(define d (dispatch-union (make-initial-:-dispatch) int-dispatch))
(d '())                                    ;=> (SRFI42 ints)
(list-ec (:dispatched x d "ab") x)         ;=> (#\a #\b)
(list-ec (:dispatched x d 3) x)            ;=> error
```

You do not need any of these procedures to write a new comprehension or typed
generator, because both are ordinary `syntax-rules` macros:

```scheme
(define-syntax average-ec
  (syntax-rules ()
    ((_ etc ...)
     (let ((n 0))
       (/ (fold-ec 0 etc ... (lambda (x acc) (set! n (+ n 1)) (+ x acc)))
          n)))))
(average-ec (: x '(1 2 3 6)) x)            ;=> 3
(define-syntax :reversed
  (syntax-rules ()
    ((_ cc var arg) (:list cc var (reverse arg)))))
(list-ec (:reversed x '(1 2 3)) x)         ;=> (3 2 1)
```
