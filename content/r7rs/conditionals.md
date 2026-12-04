---
title: Conditionals and Iteration
summary: if, cond, case, and, or, when, unless and do; the else and => clause keywords.
group: Syntax
order: 2
lib: (scheme base)
spec: [R7RS §4.1.5, §4.2.1, §4.2.4](https://small.r7rs.org/attachment/r7rs.pdf)
---

All the conditionals on this page treat `#f` as the only false value. Every
other value counts as true, including `'()`, `0`, `""` and `#()`.

```scheme
(if '() 'true 'false)  ;=> true
(if 0 'true 'false)    ;=> true
(if #f 'true 'false)   ;=> false
```

The forms on this page return the value of the expression they select. That
expression is in tail position, so a procedure call in the last expression of a
`cond` clause, of `and`, of `or` or of the selected `if` branch does not grow the
stack. When no branch is selected, the result is unspecified and your code should
not use it. This happens with a one-armed `if` whose test is false, a `cond` or
`case` with no matching clause, and a `when` or `unless` whose body does not run.

Loops are usually written as tail calls, most often with a named [[let]], and
[[do]] is the built-in iteration form.

## Conditionals

@syntax if
(if test consequent alternate) → obj
(if test consequent) → obj

Evaluates *test*, then *consequent* if it is true or *alternate* if it is `#f`.

Only one of the two branches is evaluated. If *alternate* is omitted and *test*
is false, the result is unspecified.

```scheme
(if (> 3 2) 'yes 'no)          ;=> yes
(if (> 2 3) 'yes 'no)          ;=> no
(if (> 3 2) (- 3 2) (+ 3 2))   ;=> 1
(if (> 2 3) 'yes)              ; unspecified
```

see: cond, when, unless

@syntax cond
(cond clause1 clause2 ...) → obj

Evaluates the *test* of each clause in order and evaluates the body of the first one that is true.

A clause has one of these forms:

- `(test expression ...)`: if *test* is true, evaluates the expressions and returns
  the values of the last. If there are no expressions, returns the value of *test*.
- `(test => receiver)`: if *test* is true, calls *receiver*, a procedure of one
  argument, on the value of *test* and returns its result.
- `(else expression1 expression2 ...)`: selected whenever it is reached. It is allowed only as
  the last clause.

If no clause is selected and there is no `else`, the result is unspecified.

```scheme
(cond ((> 3 2) 'greater)
      ((< 3 2) 'less))                  ;=> greater
(cond ((> 3 3) 'greater)
      ((< 3 3) 'less)
      (else 'equal))                    ;=> equal
(cond ((assv 'b '((a 1) (b 2))) => cadr)
      (else #f))                        ;=> 2
(cond ((memv 3 '(1 2 3 4))))            ;=> (3 4)
```

`=>` passes the test value on without a temporary variable, which matters when
the test returns something more useful than `#t` (an alist entry, a sublist, a
regex match).

see: case, if, else, =>

@syntax case
(case key clause1 clause2 ...) → obj

Evaluates *key* and selects the first clause whose list of literal data contains a value [[eqv?]] to it.

A clause has one of these forms:

- `((datum ...) expression1 expression2 ...)`
- `((datum ...) => receiver)`
- `(else expression1 expression2 ...)`
- `(else => receiver)`

The data are not evaluated. The expressions of the selected clause are evaluated
and the values of the last one are returned, or, in a `=>` clause, *receiver* is
called on the value of *key*. The `else` clause must come last. If nothing
matches and there is no `else`, the result is unspecified.

```scheme
(case (* 2 3)
  ((2 3 5 7) 'prime)
  ((1 4 6 8 9) 'composite))             ;=> composite
(case (car '(c d))
  ((a e i o u) 'vowel)
  ((w y) 'semivowel)
  (else => (lambda (x) (list x 'consonant))))  ;=> (c consonant)
(case 2.0
  ((2) 'exact)
  ((2.0) 'inexact))                     ;=> inexact
```

Because the comparison is [[eqv?]], `case` works on symbols, numbers, characters,
booleans and `'()`, but not on strings or lists. A freshly built list never
matches:

```scheme
(case (list 'a)
  (((a)) 'matched)
  (else 'no-match))                     ;=> no-match
(case (string #\a)
  (("a") 'matched)
  (else 'no-match))                     ;=> no-match
```

To dispatch on strings, use [[cond]] with [[string=?]], or convert the key with
[[string->symbol]] first.

see: cond, eqv?

@aux else
(cond ... (else expression ...))
(case ... (else expression ...))

Marks the clause that is selected when no other clause applies.

`else` is used by [[cond]], [[case]], [[guard]] and [[cond-expand]], and it must be
the last clause. Like other keywords it is recognized by its binding, so if a
local variable named `else` is in scope, `cond` treats `(else ...)` as an
ordinary clause whose test is that variable.

```scheme
(cond (#f 1) (else 2))                  ;=> 2
(case 'z ((a) 1) (else 'other))         ;=> other
(let ((else #f))
  (cond (#f 1) (else 2)))               ; unspecified: no clause is selected
```

see: =>

@aux =>
(cond ... (test => receiver) ...)
(case ... ((datum ...) => receiver) ...)
(case ... (else => receiver))

Passes the clause's test value to the one-argument procedure *receiver*.

In [[cond]], the value passed is the result of *test*, and in [[case]] it is the
value of the key. [[guard]] clauses use the same `=>` form. Like `else`, `=>` is
recognized by its binding.

```scheme
(cond ((member 2 '(1 2 3)) => length))  ;=> 2
(case 5 ((1 2 3) 'small) (else => -))   ;=> -5
```

see: else

@syntax when
(when test expression1 expression2 ...) → unspecified

Evaluates the expressions in order if *test* is true.

The result is unspecified, so `when` is meant for side effects. It is easier to
read than a one-armed [[if]] wrapped around a [[begin]].

```scheme
(when (= 1 1.0)
  (display "1")
  (display "2"))       ;-| 12
(when #f
  (display "never"))   ;-|
```

see: unless, if

@syntax unless
(unless test expression1 expression2 ...) → unspecified

Evaluates the expressions in order if *test* is `#f`.

The result is unspecified.

```scheme
(unless (= 1 1.0)
  (display "1")
  (display "2"))       ;-|
(unless (null? '())
  (display "x"))       ;-|
(unless (pair? '())
  (display "empty"))   ;-| empty
```

see: when

## Boolean connectives

@syntax and
(and test ...) → obj

Evaluates the *test*s left to right and returns the value of the last, or `#f` as soon as one is false.

If every test is true, `and` returns the value of the last one, which need not
be `#t`. With no tests, `(and)` returns `#t`. The last *test* is in tail position.

```scheme
(and (= 2 2) (> 2 1))          ;=> #t
(and (= 2 2) (< 2 1))          ;=> #f
(and 1 2 'c '(f g))            ;=> (f g)
(and)                          ;=> #t
(and #f (car '()))             ;=> #f
```

see: or, not

@syntax or
(or test ...) → obj

Evaluates the *test*s left to right and returns the first true value, or `#f` if all are false.

Once a test returns a true value, the remaining tests are not evaluated. With no
tests, `(or)` returns `#f`. The last *test* is in tail position.

```scheme
(or (= 2 2) (> 2 1))           ;=> #t
(or #f #f #f)                  ;=> #f
(or (memq 'b '(a b c))
    (/ 3 0))                   ;=> (b c)
(or)                           ;=> #f
```

`or` is often used to supply a default value, as in
`(or (assq key alist) default)`.

see: and

## Iteration

@syntax do
(do ((variable init step) ...) (test expression ...) command ...) → obj

Runs *command*s repeatedly, rebinding each *variable* to its *step*, until *test* is true.

1. The *init*s are evaluated in unspecified order and bound to fresh locations.
2. *test* is evaluated. If true, the *expression*s are evaluated and the values of
   the last are returned. If there are no expressions, the result is unspecified.
3. Otherwise the *command*s are evaluated for effect, then every *step* is
   evaluated (all of them, before any variable changes), the variables are bound
   to fresh locations holding the results, and evaluation continues at step 2.

A *variable* without a *step* keeps its value from one iteration to the next. It
is an error for a variable to appear more than once.

```scheme
(do ((vec (make-vector 5))
     (i 0 (+ i 1)))
    ((= i 5) vec)
  (vector-set! vec i i))                ;=> #(0 1 2 3 4)
(let ((x '(1 3 5 7 9)))
  (do ((x x (cdr x))
       (sum 0 (+ sum (car x))))
      ((null? x) sum)))                 ;=> 25
```

All the steps see the values from the previous iteration, so parallel updates do
not need temporary variables:

```scheme
(do ((i 0 (+ i 1))
     (a 0 b)
     (b 1 (+ a b)))
    ((= i 10) a))                       ;=> 55
```

Each iteration has fresh bindings, so closures capture that iteration's value
(unlike a mutated loop counter in C or JavaScript's `var`):

```scheme
(let ((thunks '()))
  (do ((i 0 (+ i 1)))
      ((= i 3) (map (lambda (t) (t)) thunks))
    (set! thunks (cons (lambda () i) thunks))))  ;=> (2 1 0)
```

`do` is defined in terms of a named [[let]], so the loop is iterative, and the
last expression of the *test* clause is in tail position.

see: let, for-each, vector-for-each
