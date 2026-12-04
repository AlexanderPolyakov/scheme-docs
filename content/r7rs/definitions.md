---
title: Definitions and Binding
summary: Definitions, lambda, the let family, assignment, quotation, quasiquote and begin.
group: Syntax
order: 1
lib: (scheme base)
spec: [R7RS §4.1, §4.2.2, §5.3](https://small.r7rs.org/attachment/r7rs.pdf)
---

Scheme is lexically scoped. Every binding form creates a new region in which its
variables are bound to fresh *locations*. A closure captures the locations of the
variables it uses rather than their current values, so a later [[set!]] is visible
to every closure that shares the location.

```scheme
(define (make-counter)
  (let ((n 0))
    (lambda () (set! n (+ n 1)) n)))
(define c (make-counter))
(c)                    ;=> 1
(c)                    ;=> 2
((make-counter))       ;=> 1
```

## Bodies and internal definitions

The *body* of a [[lambda]], [[let]], [[let*]], [[letrec]], [[letrec*]],
[[let-values]], [[let*-values]], [[case-lambda]] clause or procedure
[[define]] is zero or more definitions followed by one or more expressions.
The last expression is in tail position and its values are the values of the body.

Internal definitions ([[define]], [[define-values]], [[define-record-type]],
[[define-syntax]], and [[begin]] forms containing only definitions) are local
to the body and have the same semantics as [[letrec*]]. All the defined names are
in scope throughout the body, and the initializers run from left to right.

```scheme
(define (f x)
  (define y (* x 2))
  (define (g) (+ x y))
  (g))
(f 5)                  ;=> 15
```

It is an error for a definition to follow an expression in a body, and an error
for a body to contain only definitions.

```scheme no-test
(lambda ()
  (display "start")
  (define x 1)         ; error: definition after an expression
  x)
```

> **Portability:** Guile and chibi-scheme both accept definitions after
> expressions in a body, but portable code should put all definitions first. If
> you need a new scope in the middle of a body, use a nested [[let]] or
> `(let () ...)`.

## Binding forms compared

| Form | Initializers see | Order of evaluation |
|---|---|---|
| [[let]] | outer scope only | unspecified |
| [[let*]] | outer scope and earlier bindings | left to right |
| [[letrec]] | all bindings (as locations only) | unspecified |
| [[letrec*]] | all bindings; earlier ones have values | left to right |

The `-values` forms follow the same rules as [[let]] and [[let*]], except that
they bind the multiple values of each initializer.

## Definitions

@syntax define
(define variable expression)
(define (variable formals ...) body)
(define (variable formals ... . rest) body)
(define (variable . rest) body)

Binds *variable* to the value of *expression*, or to a procedure.

`(define (f . formals) body)` is shorthand for `(define f (lambda formals body))`.
At top level, `define` creates the binding if the variable is unbound, and acts as
[[set!]] if it is already bound. Inside a body it creates a local binding (see
[[#bodies-and-internal-definitions|internal definitions]]). The value of a
`define` form is unspecified. A definition is not an expression, so it cannot
appear where an expression is required.

```scheme
(define x 28)
x                      ;=> 28
(define (add3 n) (+ n 3))
(add3 4)               ;=> 7
(define (rest-args a . more) more)
(rest-args 1 2 3)      ;=> (2 3)
(define (all . args) args)
(all)                  ;=> ()
```

Redefining an imported identifier in a program or library is an error, but
redefining one at the REPL is permitted.

see: define-values, lambda, set!

@syntax define-values
(define-values formals expression) → unspecified

Binds each identifier in *formals* to the corresponding value returned by *expression*.

*formals* has the same forms as in [[lambda]], so it may be a list such as `(a b)`,
an improper list such as `(a b . rest)`, or a single identifier that receives all
the values as a list. It is an error if the number of values does not match
*formals*. `define-values` may be used at top level and as an internal definition.

```scheme
(define-values (q r) (floor/ 17 5))
(list q r)             ;=> (3 2)
(define-values (head . tail) (values 1 2 3))
(list head tail)       ;=> (1 (2 3))
(define-values all (values 'a 'b))
all                    ;=> (a b)
```

```scheme
(define (f)
  (define-values (x y) (values 1 2))
  (+ x y))
(f)                    ;=> 3
```

see: let-values, values, call-with-values

## Procedures

@syntax lambda
(lambda (formal ...) body) → procedure
(lambda (formal ... . rest) body) → procedure
(lambda rest body) → procedure

Returns a procedure that, when called, binds its arguments to *formals* and evaluates *body*.

The procedure captures the environment in effect when the `lambda` is evaluated.
On each call the formals are bound to fresh locations. With `(formal ... . rest)`,
*rest* is bound to a newly allocated list of the arguments after the required ones.
If the formals are a single identifier, that identifier receives a list of all the
arguments. It is an error for an identifier to appear more than once in the
formals. Calling the procedure with too few or too many arguments is an error, and
both Guile and chibi-scheme raise an exception.

```scheme
((lambda (x) (+ x x)) 4)        ;=> 8
((lambda x x) 3 4 5)            ;=> (3 4 5)
((lambda (x y . z) z) 3 4 5 6)  ;=> (5 6)
((lambda (x y . z) z) 3 4)      ;=> ()
((lambda (x) x))                ;=> error
```

R7RS has no optional or keyword arguments, so you write those with a rest argument
or with [[case-lambda]].

see: case-lambda, define, apply

@syntax case-lambda
(case-lambda (formals body) ...) → procedure
lib: (scheme case-lambda)

Returns a procedure that dispatches on the number of arguments.

When the procedure is called, the clauses are tried in order and the first one
whose *formals* accept that number of arguments is used. *formals* has the same
forms as in [[lambda]]. It is an error if no clause matches.

```scheme
(define range
  (case-lambda
    ((end) (range 0 end))
    ((start end) (range start end 1))
    ((start end step)
     (if (>= start end) '() (cons start (range (+ start step) end step))))))
(range 3)              ;=> (0 1 2)
(range 2 5)            ;=> (2 3 4)
(range 0 10 4)         ;=> (0 4 8)
```

If a clause with a rest argument comes first, it matches every call it can accept
and the later clauses are never used:

```scheme
(define f
  (case-lambda
    ((x . more) 'variadic)
    ((x y) 'two)))
(f 1 2)                ;=> variadic
(f)                    ;=> error
```

see: lambda

## Local binding

@syntax let
(let ((variable init) ...) body)
(let name ((variable init) ...) body)

Binds each *variable* to the value of its *init* and evaluates *body*.

The *init*s are evaluated in the outer environment, in unspecified order, so no
*init* can see any *variable*. It is an error for a variable to appear twice.

```scheme
(let ((x 2) (y 3))
  (* x y))             ;=> 6
(let ((x 2) (y 3))
  (let ((x 7) (z (+ x y)))
    (* z x)))          ;=> 35
(let () 5)             ;=> 5
```

### Named let

`(let name ((variable init) ...) body)` binds *name*, inside *body* only, to a
procedure whose parameters are the *variable*s and whose body is *body*, and then
calls it with the *init*s. The *init*s are evaluated outside the scope of *name*.
A call to *name* in tail position does not grow the stack, which is why named let
is the usual way to write a loop in Scheme.

```scheme
(let loop ((i 0) (acc '()))
  (if (= i 5)
      (reverse acc)
      (loop (+ i 1) (cons (* i i) acc))))  ;=> (0 1 4 9 16)

(let loop ((i 0))
  (if (< i 1000000) (loop (+ i 1)) i))     ;=> 1000000
```

A non-tail call to *name* is ordinary recursion and grows the stack:

```scheme
(let sum ((xs '(1 2 3)))
  (if (null? xs) 0 (+ (car xs) (sum (cdr xs)))))  ;=> 6
```

see: let*, letrec, do

@syntax let*
(let* ((variable init) ...) body)

Binds variables sequentially, so each *init* sees the bindings to its left.

`let*` is equivalent to a series of nested [[let]] forms. Each binding is in a new
region, so the same variable may appear more than once, and later bindings shadow
earlier ones.

```scheme
(let ((x 2) (y 3))
  (let* ((x 7) (z (+ x y)))
    (* z x)))          ;=> 70
(let* ((x 1) (x (+ x 1))) x)  ;=> 2
(let* () 'empty)       ;=> empty
```

see: let, letrec*

@syntax letrec
(letrec ((variable init) ...) body)

Binds variables in a scope that includes their own initializers, for mutually recursive procedures.

All the variables are bound to fresh locations before any *init* is evaluated.
The *init*s are then evaluated in an unspecified order and their values assigned
to the variables.

```scheme
(letrec ((even? (lambda (n) (if (zero? n) #t (odd? (- n 1)))))
         (odd?  (lambda (n) (if (zero? n) #f (even? (- n 1))))))
  (even? 88))          ;=> #t
```

It is an error for an *init* to reference or assign the *value* of any of the
variables while it is being evaluated. Referring to them inside a `lambda` is
allowed, because the body of the `lambda` runs later, and in practice every *init*
is a `lambda`.

```scheme no-test
(letrec ((a 1)
         (b (+ a 1)))  ; error: a has no value yet
  b)
```

Guile raises an unbound-variable error for the example above, and chibi-scheme
returns 2. If an *init* needs the value of an earlier variable, use [[letrec*]].

see: letrec*, define

@syntax letrec*
(letrec* ((variable init) ...) body)

Binds variables like [[letrec]] but evaluates the *init*s left to right.

Each *init* may use the values of the variables to its left. It is still an error to
use the value of a variable whose *init* has not completed. Internal definitions
have `letrec*` semantics.

```scheme
(letrec* ((a 1)
          (b (+ a 1))
          (f (lambda () (list a b c)))
          (c (* b 10)))
  (f))                 ;=> (1 2 20)
```

see: letrec, let*

@syntax let-values
(let-values ((formals init) ...) body)

Binds the multiple values returned by each *init* to the identifiers in its *formals*.

*formals* has the same forms as in [[lambda]]. As in [[let]], the *init*s are
evaluated in the outer environment in an unspecified order. It is an error if an *init*
returns a number of values that *formals* does not accept.

```scheme
(let-values (((root rem) (exact-integer-sqrt 32)))
  (* root rem))        ;=> 35
(let-values (((a . rest) (values 1 2 3))
             (all (values)))
  (list a rest all))   ;=> (1 (2 3) ())
(let-values (((a b) (values 1))) a)  ;=> error
```

see: let*-values, define-values, srfi-8:receive

@syntax let*-values
(let*-values ((formals init) ...) body)

Binds multiple values sequentially, so each *init* sees the bindings to its left.

```scheme
(let ((a 'a) (b 'b) (x 'x) (y 'y))
  (let*-values (((a b) (values x y))
                ((x y) (values a b)))
    (list a b x y)))   ;=> (x y x y)
```

see: let-values, let*

## Assignment

@syntax set!
(set! variable expression) → unspecified

Stores the value of *expression* in the location bound to *variable*.

*variable* must already be bound, either locally or at top level, and it is an
error to assign an unbound variable or an imported binding. Every closure that
captured the binding sees the new value.

```scheme
(define x 2)
(set! x 4)
(+ x 1)                ;=> 5
(let ((v 1))
  (define (get) v)
  (set! v 10)
  (get))               ;=> 10
```

see: define

## Quotation

@syntax quote
(quote datum) → obj
'datum → obj

Returns *datum* without evaluating it.

`'datum` is reader shorthand for `(quote datum)`. The result is a literal constant,
and it is an error to mutate it. Numbers, strings, characters, booleans, vectors and
bytevectors evaluate to themselves, so they do not need to be quoted. The empty list
must be quoted, because evaluating `()` is an error.

```scheme
(quote a)              ;=> a
'(+ 1 2)               ;=> (+ 1 2)
''a                    ;=> (quote a)
'"abc"                 ;=> "abc"
#(a b)                 ;=> #(a b)
'()                    ;=> ()
```

see: quasiquote

@syntax quasiquote
(quasiquote template) → obj
`template → obj

Builds a list or vector structure from *template*, evaluating only the parts marked by `unquote` and `unquote-splicing`.

`` `x `` is shorthand for `(quasiquote x)`, `,x` for `(unquote x)` and `,@x` for
`(unquote-splicing x)`. A quasiquote without unquotes is the same as a quote.
`,expr` is replaced by the value of *expr*. `,@expr` must evaluate to a list, and
the elements of that list are spliced into the result. Vectors in the template are
processed in the same way.

```scheme
`(list ,(+ 1 2) 4)                         ;=> (list 3 4)
(let ((name 'a)) `(list ,name ',name))     ;=> (list a (quote a))
`(a ,(+ 1 2) ,@(map abs '(4 -5 6)) b)      ;=> (a 3 4 5 6 b)
`((foo ,(- 10 3)) ,@(cdr '(c)) . ,(car '(cons)))  ;=> ((foo 7) . cons)
`#(10 5 ,(+ 1 1) ,@(map - '(16 9)) 8)      ;=> #(10 5 2 -16 -9 8)
`(1 ,@'() 2)                               ;=> (1 2)
```

### Nesting levels

Quasiquotes can be nested. Each `quasiquote` raises the nesting level by one and
each `unquote` or `unquote-splicing` lowers it by one. Only an unquote that brings
the level to zero is evaluated, and the inner levels are kept as data. To insert a
value into an inner template, you can unquote twice, or use `,',expr`, which
evaluates *expr* at the outer level and quotes the result at the inner level.

```scheme
`(a `(b ,(c ,(+ 1 2))))                    ;=> (a `(b ,(c 3)))
(let ((name1 'x) (name2 'y))
  `(a `(b ,,name1 ,',name2 d) e))          ;=> (a `(b ,x ,'y d) e)
```

The written form of the result varies between implementations. Guile and
chibi-scheme print `(quasiquote ...)` rather than the backquote abbreviation.

### Allocation

Parts of the result that do not depend on unquoted expressions may be literal
constants shared with the template. For that reason you should only mutate pairs
in the result of `quasiquote` that were built from an unquoted value. If you need
freshly allocated structure, use [[list]] or [[list-copy]].

see: quote, unquote, unquote-splicing

@aux unquote
(unquote expression)
,expression

Marks *expression* inside a [[quasiquote]] template for evaluation.

It is an error to use `unquote` outside a `quasiquote` template. Under [[quote]],
`,x` is read as the two-element list `(unquote x)`.

```scheme
`(1 ,(+ 1 1) 3)        ;=> (1 2 3)
'(unquote x)           ;=> ,x
(car ',x)              ;=> unquote
```

see: quasiquote, unquote-splicing

@aux unquote-splicing
(unquote-splicing expression)
,@expression

Marks *expression* inside a [[quasiquote]] template for evaluation and splicing into the enclosing list or vector.

*expression* must evaluate to a list. It is an error for `,@` to appear anywhere
other than as an element of a list or vector template. The spliced list is copied
unless it is in the last position, where implementations may share it.

```scheme
`(1 ,@(list 2 3) 4)    ;=> (1 2 3 4)
`(1 ,@'())             ;=> (1)
`(1 ,@(list 2 3) . 4)  ;=> (1 2 3 . 4)
```

see: quasiquote, unquote, append

## Sequencing

@syntax begin
(begin expression1 expression2 ...) → obj
(begin definition ...)

Evaluates expressions left to right and returns the values of the last one.

The second form may appear at top level, in a body or in a library, and it splices
its definitions into the enclosing scope as if the `begin` were not there. This is
how a macro can expand into several definitions. When `begin` is used as an
expression, it must contain at least one expression. The last expression is in
tail position. Inside [[define-library]],
`begin` holds the library body (see [[library-ref:]]).

```scheme
(define x 0)
(begin (set! x 5) (+ x 1))  ;=> 6
(begin (define a 1) (define b 2))
(+ a b)                     ;=> 3
(let ()
  (begin (define c 3))
  (* c 2))                  ;=> 6
```

see: define, lambda
