---
title: Evaluation and Binding
summary: How expressions are evaluated, how definitions and the let family bind variables, scope, assignment and unspecified values.
group: Language
order: 2
spec: [R7RS §3, §4, §5](https://small.r7rs.org/attachment/r7rs.pdf)
---

The reader turns source text into data, as described in [[syntax:]], and
evaluation gives that data its meaning. Every form is either an *expression*, which produces values, or a
*definition*, which creates a binding. Definitions are allowed only in
certain places.

## Expressions

An expression is one of:

| form | example | evaluates to |
|---|---|---|
| literal | `42`, `"s"`, `#\a`, `#t`, `#(1 2)` | itself |
| quotation | `'x`, `'(1 2)` | the quoted datum |
| variable reference | `x` | the value stored in the variable's location |
| procedure call | `(f a b)` | the result of applying the value of `f` |
| special form | `(if t a b)`, `(lambda (x) x)` | defined by the form |
| macro use | `(when t a)` | whatever the macro's expansion evaluates to |

A list whose first element is a *syntactic keyword* (`if`, `define`, `let`, a
macro name) is a special form or macro use. Any other non-empty list is a
procedure call. The operator position is an ordinary expression:

```scheme
((if #t + -) 10 3)            ;=> 13
((lambda (x) (* x x)) 5)      ;=> 25
(((lambda (n) (lambda (x) (+ x n))) 1) 41)  ;=> 42
```

Keywords are not values, so `if`, `and` and `define` cannot be passed to a
procedure or stored in a variable. Where a procedure is needed, you can wrap the
form in a `lambda`:

```scheme
(apply and '(#t #f))          ;=> error
(apply (lambda args (and (memv #f args) #t)) '(#t #f))  ;=> #t
```

Keywords are bound lexically like any other identifier, so a local variable
named `if` shadows the special form within its scope:

```scheme
(let ((if list))
  (if 1 2 3))                 ;=> (1 2 3)
```

## Procedure calls

In `(operator operand ...)`, the operator and every operand are evaluated, then
the operator's value is applied to the operands' values. The order in which they
are evaluated is unspecified, and it is not even required to be the same on every
call. Guile evaluates the operands left to right, and chibi evaluates them right
to left.

```scheme
(define trace '())
(define (note x) (set! trace (cons x trace)) x)
(+ (note 1) (note 2))         ;=> 3
trace                         ; unspecified: (2 1) or (1 2)
```

Code that depends on the order of side effects in operands is wrong even if it
happens to work. When the order matters, sequence the effects with [[let*]] or
[[begin]]. The same applies to the
initializers of [[let]] and to the order in which [[map]] calls its procedure.

Arguments are passed by value, but every value that is not a number, character,
boolean or the empty list is a reference to a heap object. A procedure that
mutates a pair, vector or string it receives mutates the caller's object.

## Lexical scope

All bindings are lexically scoped, which means that an identifier refers to the
innermost enclosing binding in the program text. A binding construct ([[lambda]], [[let]]
and friends, internal [[define]]) introduces new *locations*. A variable is bound
to a location, and the location holds the value.

```scheme
(define x 'outer)
(define (show) x)
(let ((x 'inner))
  (list x (show)))            ;=> (inner outer)
```

`show` refers to the `x` that was in scope where `show` was written rather than
the one in scope where it is called. If you need dynamic binding, use parameters
([[parameterize]]).

## Top-level definitions

At the top level of a program or a REPL, `(define var expr)` binds *var* in the
global environment. A definition may refer to variables defined later in the file
as long as it does not use their values before they are defined. This works
because a procedure body is not evaluated until the procedure is called.

```scheme
(define (f) (g))              ; g is not yet defined
(define (g) 'from-g)
(f)                           ;=> from-g
```

At the outermost level, defining a variable that is already bound has the same
effect as [[set!]]. If the variable is unbound, `define` creates the binding
first. Redefining or assigning an imported identifier is an error.

At top level, the forms inside a [[begin]] are spliced into the enclosing
environment, so `(begin (define a 1) (define b 2))` defines both `a` and `b`.
This is how a macro can expand into several definitions.

## Internal definitions

Definitions at the start of a body (of a `lambda`, `let`, `let*`, `letrec`,
`define` and similar forms) are *internal definitions*. They are local to the
body and are equivalent to a [[letrec*]] around the rest of the body:

```scheme
(define (area-ratio r1 r2)
  (define (area r) (* 3 r r))
  (define a1 (area r1))
  (define a2 (area r2))
  (/ a1 a2))
(area-ratio 1 2)              ;=> 1/4
```

Several rules follow from this equivalence with `letrec*`:

- All internal definitions are in scope in the whole body, including earlier
  definitions. Mutually recursive local procedures need no special form.
- The initializers are evaluated in order. An initializer may use the value of
  an earlier definition but not of a later one, because it is an error to
  evaluate a reference to a variable whose initializer has not run.
- Definitions must come before the body's expressions. A `define` after an
  expression is an error, although both test implementations accept it (chibi
  prints a warning).
- A body must contain at least one expression after its definitions.

```scheme no-test
(define (bad)
  (define a b)                ; error: b is not yet initialized
  (define b 1)
  a)
;; Guile raises an unbound-variable error; chibi returns an undefined value.
```

```scheme
(define (parity n)
  (define (ev? n) (if (= n 0) #t (od? (- n 1))))
  (define (od? n) (if (= n 0) #f (ev? (- n 1))))
  (if (ev? n) 'even 'odd))
(parity 7)                    ;=> odd
```

[[define-values]] and [[define-record-type]] are also definitions and follow the
same rules. A `(begin ...)` containing only definitions may appear among them and
is spliced.

```scheme
(let ()
  (begin (define a 1) (define b 2))
  (define-values (q r) (floor/ 17 5))
  (list a b q r))             ;=> (1 2 3 2)
```

## The let family

All of these bind variables for a body. They differ in when each initializer runs
and which bindings it can see.

| form | initializers see | order | use |
|---|---|---|---|
| [[let]] | only the outer scope | unspecified | independent bindings |
| [[let*]] | earlier bindings of the same form | left to right | each depends on the previous |
| [[letrec]] | all bindings (as uninitialized) | unspecified | mutually recursive procedures |
| [[letrec*]] | all bindings; earlier ones initialized | left to right | internal definitions |
| named [[let]] | the outer scope | unspecified | loops |
| [[let-values]] | only the outer scope | unspecified | binding multiple values |
| [[let*-values]] | earlier bindings | left to right | sequential multiple values |

```scheme
(define x 1)
(let ((x 10) (y x)) y)        ;=> 1
(let* ((x 10) (y x)) y)       ;=> 10
(letrec ((f (lambda () g)) (g 2)) (f))   ;=> 2
(letrec* ((a 1) (b (+ a 1))) b)          ;=> 2
(let-values (((a b) (values 1 2)) ((c) (values 3)))
  (list a b c))               ;=> (1 2 3)
(let*-values (((a b) (values 1 2)) ((c) (values (+ a b))))
  c)                          ;=> 3
```

A `let` is equivalent to a `lambda` that is applied immediately, so
`(let ((a 1) (b 2)) body)` means `((lambda (a b) body) 1 2)`, and `let*` is
equivalent to nested `let`s. In `letrec`, it is an error for an initializer to
*use* the value of any of the variables being bound, although it may capture them
in a `lambda`. That makes `(letrec ((a 1) (b (+ a 1))) b)` an error, and
`letrec*` is the form that allows it.

All of these forms accept an empty binding list, so you can write
`(let () body)` to create a scope for internal definitions.

## Assignment

[[set!]] stores a new value in the location of an existing binding. It returns an
unspecified value. Assigning to an identifier that has no binding does
not create a global variable. It is an error, and both test implementations
raise an exception.

```scheme
(define n 0)
(set! n (+ n 1))
n                             ;=> 1
(set! no-such-variable 1)     ;=> error
```

Assigning to an imported variable is an error. A library that needs to export
mutable state can export procedures that read and set it, or a parameter.

### Closures capture locations

A closure captures variables, which are locations, rather than the values they
hold at capture time. Every closure that captures a variable therefore sees every
later assignment to it.

```scheme
(define (make-account balance)
  (define (deposit! n) (set! balance (+ balance n)) balance)
  (define (current) balance)
  (values deposit! current))
(define-values (deposit! current) (make-account 100))
(deposit! 50)                 ;=> 150
(current)                     ;=> 150
```

Whether a loop creates a fresh location per iteration depends on how it is
written. [[do]] and named `let` bind fresh variables on every iteration, so each
closure sees its own value. A loop that updates one variable with `set!` shares a
single location:

```scheme
(define (collect-do)
  (let ((procs '()))
    (do ((i 0 (+ i 1)))
        ((= i 3) (map (lambda (p) (p)) (reverse procs)))
      (set! procs (cons (lambda () i) procs)))))
(collect-do)                  ;=> (0 1 2)

(define (collect-set!)
  (let ((procs '()) (i 0))
    (let loop ()
      (when (< i 3)
        (set! procs (cons (lambda () i) procs))
        (set! i (+ i 1))
        (loop)))
    (map (lambda (p) (p)) (reverse procs))))
(collect-set!)                ;=> (3 3 3)
```

## Sequencing

[[begin]] evaluates expressions left to right and returns the values of the last.
Bodies of `lambda`, `let`, `cond` clauses, `when` and `unless` are implicit
`begin`s. Only the value of the last expression is returned,
and the earlier ones are evaluated for their effects.

```scheme
(begin 1 2 3)                 ;=> 3
(let ((v (vector 0)))
  (vector-set! v 0 'x)
  v)                          ;=> #(x)
```

## Unspecified values

Many forms return an *unspecified* value, including these:

- [[set!]], [[vector-set!]] and [[set-car!]]
- [[display]] and [[for-each]]
- [[if]] without an alternative, when the test is false
- [[when]] and [[unless]], when the body is not run
- [[cond]] and [[case]], when no clause matches

The report does not say what the value is,
only that the form returns. Implementations use a distinguished object, printed
as `#<unspecified>` (Guile) or `#<undef>` (chibi), or return nothing at all.

Portable code never inspects an unspecified value, and a procedure whose result
matters must not end with one of these forms.

```scheme
(if #f #f)                    ; unspecified
(cond ((assq 'x '()) => cdr)) ; unspecified: no clause matched
(when (> 1 2) 'never)         ; unspecified
```

"Unspecified" is different from "it is an error". An unspecified result is legal
and the program continues, but an error makes the program incorrect.

## Literal constants

A quoted datum or a self-evaluating literal (string, vector, bytevector) is a
constant. It is an error to mutate it. Constants may also be shared, which means
that two occurrences of the same literal may be the same object and that a
literal returned from a procedure is the same object on every call.

```scheme
(define (fresh) (list 1 2))
(define (constant) '(1 2))
(eq? (fresh) (fresh))         ;=> #f
(eq? (constant) (constant))   ;=> #t
```

If the caller will mutate the result, build it with [[list]], [[vector]],
[[string-copy]] or [[list-copy]] instead.

## Proper tail calls

A procedure call in tail position does not grow the stack. Proper tail calls are
part of the language semantics rather than an optional optimization, and they are
what make recursion usable as a loop. [[tail-calls:]] gives the rules and the
full list of tail positions.
