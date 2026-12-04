---
title: Macros
summary: syntax-rules in depth: patterns, ellipsis depth, literals, hygiene, recursive and macro-defining macros, debugging, limits.
group: Language
order: 4
---

A macro is a rewrite rule that is applied to code before it is evaluated.
R7RS-small has one macro system, [[syntax-rules]], in which a macro is a list of
patterns and the templates that replace them. These macros are hygienic, and they
cannot run ordinary Scheme code while they expand. Macros are bound with
[[define-syntax]], [[let-syntax]] and [[letrec-syntax]], whose entries are on the
[[macro-ref:]] page. The sections below explain how to write macros that work
correctly.

```scheme
(define-syntax unless*
  (syntax-rules ()
    ((_ test body1 body2 ...)
     (if test #f (begin body1 body2 ...)))))

(unless* (> 1 2) 'ran)   ;=> ran
(unless* (< 1 2) 'ran)   ;=> #f
```

A macro is the right tool only when a procedure cannot do the job. That is the
case when the arguments must not be evaluated (or must be evaluated a different
number of times, or in a different order), when the form introduces bindings, or
when it must expand to a definition. Everything else should be a procedure.
Macros are not values, so they cannot be passed to [[map]] or [[apply]], and a
macro must be defined before the first form that uses it is expanded.

## Anatomy

```scheme no-test
(define-syntax name
  (syntax-rules (literal ...)
    (pattern template)
    ...))
```

Each use `(name arg ...)` is matched against the patterns in order, and the first
pattern that matches selects its template. The use is then replaced by that
template, with each pattern variable replaced by the part of the use it matched.
The expansion is
then expanded again, so templates may contain other macro uses, including uses
of the macro being defined. If no pattern matches, expansion fails with a
syntax error.

The first element of each pattern stands for the macro keyword and is ignored
when matching. It is usually written as `_`, so that renaming the macro needs
only one edit.

## Patterns

| pattern | matches |
|---|---|
| identifier (not a literal, not `_`, not `...`) | any form, and binds a pattern variable to it |
| `_` | any form, without binding anything |
| literal identifier | the same identifier, compared by binding (see below) |
| `(p1 p2)` | a proper list of exactly two elements, matched element by element |
| `(p1 p2 . rest)` | a list of at least two elements, where `rest` matches the remaining tail, which may be `()` or a non-list |
| `(p1 q ... r)` | one form matching `p1`, zero or more matching `q`, then one matching `r` |
| `#(p1 q ...)` | a vector, matched like a list |
| string, number, character, boolean | an equal datum |

```scheme
(define-syntax shape
  (syntax-rules ()
    ((_ ())            'empty)
    ((_ (a))           'one)
    ((_ (a b))         'two)
    ((_ (a . rest))    'many-or-improper)
    ((_ #(x ...))      'vector)
    ((_ "magic")       'string)
    ((_ other)         'atom)))

(shape ())        ;=> empty
(shape (1))       ;=> one
(shape (1 2 3))   ;=> many-or-improper
(shape (1 . 2))   ;=> many-or-improper
(shape #(1 2))    ;=> vector
(shape "magic")   ;=> string
(shape "other")   ;=> atom
```

The order of clauses matters, so specific patterns should come before general
ones. A pattern variable such as `other` matches anything, which means that the
clause `((_ other) 'atom)` would hide every clause placed after it.

A pattern variable may appear only once in a pattern. A pattern such as
`(_ x x)` is an error, and it does not test whether two arguments are the same.

### Ellipsis

`p ...` matches zero or more forms, each matching `p`. Each list or vector level of
a pattern may contain at most one ellipsis, but other subpatterns may follow it,
so `(_ a ... last)` binds `last` to the final argument.

```scheme
(define-syntax last-arg
  (syntax-rules ()
    ((_ a ... last) 'last)))

(last-arg 1 2 3)   ;=> 3
(last-arg 1)       ;=> 1
```

Every pattern variable has a *depth*, which is the number of ellipses that
follow it or an enclosing subpattern. In the template, a variable must be followed by at
least as many ellipses as its depth. An ellipsis in a template repeats the
subtemplate before it once per match, and every variable of nonzero depth inside
that subtemplate is iterated in lockstep.

```scheme
(define-syntax my-let
  (syntax-rules ()
    ((_ ((name val) ...) body1 body2 ...)       ; name, val: depth 1
     ((lambda (name ...) body1 body2 ...) val ...))))

(my-let ((x 1) (y 2)) (+ x y))   ;=> 3
(my-let () 'no-bindings)         ;=> no-bindings
```

A depth-2 variable needs two ellipses in the template. The inner ellipsis
iterates within a group, and the outer one iterates over the groups:

```scheme
(define-syntax flatten-groups
  (syntax-rules ()
    ((_ (x ...) ...) '(x ... ...))))

(define-syntax keep-groups
  (syntax-rules ()
    ((_ (x ...) ...) '((x ...) ...))))

(flatten-groups (1 2) () (3))   ;=> (1 2 3)
(keep-groups (1 2) () (3))      ;=> ((1 2) () (3))
```

Two consecutive ellipses in a template (`x ... ...`) splice the inner sequences
together. This feature comes from R6RS, and both Guile and chibi accept it.

A depth-0 variable may appear inside an ellipsis subtemplate, in which case it is
copied into every repetition:

```scheme
(define-syntax apply-each
  (syntax-rules ()
    ((_ f (x ...)) (list (f x) ...))))   ; f: depth 0, x: depth 1

(apply-each - (1 2 3))   ;=> (-1 -2 -3)
```

Variables iterated in the same subtemplate must have matched the same number
of forms. Iterating variables from different ellipsis patterns together, as in
`((a b) ...)` from `(_ (a ...) (b ...))`, is an error when the counts differ:

```scheme
(define-syntax zip-pairs
  (syntax-rules ()
    ((_ (a ...) (b ...)) '((a b) ...))))

(zip-pairs (1 2) (x y))   ;=> ((1 x) (2 y))
```

```scheme no-test
(zip-pairs (1 2) (x))     ; it is an error: Guile signals, chibi truncates to ((1 x))
```

### Escaping the ellipsis

To put a literal `...` in the expansion (needed when a macro expands into
another `syntax-rules`), write `(... ...)`. Alternatively, R7RS lets you name a
different ellipsis identifier as the first argument of `syntax-rules`, and then
`...` has no special meaning in that macro.

```scheme
(define-syntax emit-dots
  (syntax-rules ::: ()
    ((_ x :::) '(x ::: ...))))

(emit-dots a b)   ;=> (a b ...)
```

### Literals

Identifiers in the literals list match only themselves. They are compared by
binding rather than by name, so a literal in a use matches if it refers to the
same binding as the literal in the macro definition (or if both are unbound). This is how `else`
and `=>` work in [[cond]], and why a local variable named `else` breaks `cond`.

```scheme
(define-syntax arrow
  (syntax-rules (=>)
    ((_ x => f) (f x))
    ((_ x)      x)))

(arrow 1 => list)                 ;=> (1)
(arrow 1)                         ;=> 1
(let ((=> #f)) (arrow 1 => list)) ;=> error
```

In the last line `=>` is a local variable, so it does not match the literal and
the first clause fails. The second clause accepts only one argument, so the use
matches neither.

The macro keyword itself and `...` cannot be literals. Literals are commonly
auxiliary keywords already bound by the base library (`else`, `=>`) or
keywords exported for the purpose.

## Hygiene

`syntax-rules` macros are hygienic. The expander renames identifiers so that the
meaning of each identifier depends on where it was written rather than on where it
ends up after expansion, and this works in both directions.

### Bindings introduced by the macro do not capture the user's identifiers

```scheme
(define-syntax swap!
  (syntax-rules ()
    ((_ a b)
     (let ((tmp a))
       (set! a b)
       (set! b tmp)))))

(define tmp 1)
(define other 2)
(swap! tmp other)
(list tmp other)   ;=> (2 1)
```

The `tmp` bound by the template is a different identifier from the user's
`tmp`, even though the names are the same. A textual macro (C preprocessor,
Common Lisp `defmacro` without `gensym`) would expand to
`(let ((tmp tmp)) (set! tmp other) (set! other tmp))` and do nothing.

### Free identifiers in the template refer to the definition site

```scheme
(define-syntax my-or2
  (syntax-rules ()
    ((_ a b) (let ((t a)) (if t t b)))))

(let ((if list) (t 5))
  (my-or2 #f t))   ;=> 5
```

The user's local `if` does not affect the `if` in the expansion, and the
user's `t` is not captured by the template's `t`. The same applies to procedure
names, so a template that calls `list` calls the `list` visible where the macro
was defined, even if the use site shadows `list`.

### Consequence: no intentional capture

Hygiene also stops a macro from introducing a binding that the user's code is
meant to see. For example, an anaphoric `if` that binds `it` does not work with
`syntax-rules`, because the `it` in the template is renamed:

```scheme
(define-syntax aif
  (syntax-rules ()
    ((_ test then else) (let ((it test)) (if it then else)))))

(aif (assq 'b '((a . 1) (b . 2))) (cdr it) 'none)   ;=> error
```

The `it` in `(cdr it)` is the user's identifier, which is unbound. The portable
fix is to let the user name the variable:

```scheme
(define-syntax if-let
  (syntax-rules ()
    ((_ (var test) then else) (let ((var test)) (if var then else)))))

(if-let (it (assq 'b '((a . 1) (b . 2)))) (cdr it) 'none)   ;=> 2
(if-let (it (assq 'z '((a . 1)))) (cdr it) 'none)          ;=> none
```

Loop macros that want to provide `break` or `continue` have the same problem, so
they should also take the name as an argument.

## Recursive macros

A template may contain a use of the macro itself. Each expansion step must
make the input smaller so that a terminating clause is eventually reached.

```scheme
(define-syntax my-or
  (syntax-rules ()
    ((_) #f)
    ((_ e) e)
    ((_ e1 e2 ...)
     (let ((t e1))
       (if t t (my-or e2 ...))))))

(my-or)                    ;=> #f
(my-or #f 3)               ;=> 3
(my-or #f #f)              ;=> #f
(let ((t 5)) (my-or #f t)) ;=> 5
```

The single-expression clause keeps the last expression in tail position, as
R7RS requires for [[or]]. The temporary `t` makes each expression evaluate once,
whereas `(if e1 e1 ...)` would evaluate `e1` twice.

[[let*]] can be written as nested [[let]] forms with one binding each:

```scheme
(define-syntax my-let*
  (syntax-rules ()
    ((_ () body1 body2 ...)
     (let () body1 body2 ...))
    ((_ ((name val) rest ...) body1 body2 ...)
     (let ((name val))
       (my-let* (rest ...) body1 body2 ...)))))

(my-let* ((x 1) (y (+ x 1))) (* x y))   ;=> 2
```

### Accumulators

`syntax-rules` cannot call procedures during expansion, so transformations
that need intermediate state carry it in extra arguments. By convention the
internal clauses are distinguished by a literal marker or a private keyword.
The following macro reverses its arguments at expansion time:

```scheme
(define-syntax reverse-call
  (syntax-rules ()
    ((_ "acc" f () (acc ...)) (f acc ...))
    ((_ "acc" f (x rest ...) (acc ...))
     (reverse-call "acc" f (rest ...) (x acc ...)))
    ((_ f arg ...) (reverse-call "acc" f (arg ...) ()))))

(reverse-call list 1 2 3)   ;=> (3 2 1)
(reverse-call - 1 10)       ;=> 9
```

The marker clauses come first, because otherwise the public pattern
`(_ f arg ...)` would also match `(reverse-call "acc" ...)` and the macro would
never terminate. The same layout can count arguments:

```scheme
(define-syntax count-args
  (syntax-rules ()
    ((_ "acc" n) n)
    ((_ "acc" n x rest ...) (count-args "acc" (+ n 1) rest ...))
    ((_ x ...) (count-args "acc" 0 x ...))))

(count-args a b c)   ;=> 3
(count-args)         ;=> 0
```

The count is built as the expression `(+ (+ (+ 0 1) 1) 1)` and computed at run
time, because `syntax-rules` has no arithmetic.

## Macro-defining macros

A template can expand into another `define-syntax`. The inner macro's ellipses
must be escaped, or the outer macro will try to expand them:

```scheme
(define-syntax define-alias-macro
  (syntax-rules ()
    ((_ new old)
     (define-syntax new
       (syntax-rules ()
         ((_ args (... ...)) (old args (... ...))))))))

(define-alias-macro either or)
(either #f 7)   ;=> 7
```

The main use of such macros is to generate a family of definitions from one
description:

```scheme
(define-syntax define-constants
  (syntax-rules ()
    ((_ (name value) ...)
     (begin (define name value) ...))))

(define-constants (north 0) (east 1) (south 2) (west 3))
(list north east south west)   ;=> (0 1 2 3)
```

A macro that expands into `(begin (define …) …)` produces definitions when used
at top level or at the start of a body, because `begin` splices.

## Common patterns

### Control forms

```scheme
(define-syntax while
  (syntax-rules ()
    ((_ test body ...)
     (let loop ()
       (when test
         body ...
         (loop))))))

(define i 0)
(define acc '())
(while (< i 3)
  (set! acc (cons i acc))
  (set! i (+ i 1)))
acc   ;=> (2 1 0)
```

`loop` is introduced by the template, so a user variable named `loop` in the
body is unaffected. The result of `while` is unspecified.

### Inserting a value into a place

`swap!` above and the following `inc!` take a variable rather than an
expression, because they expand into [[set!]]:

```scheme
(define-syntax inc!
  (syntax-rules ()
    ((_ var) (inc! var 1))
    ((_ var n) (set! var (+ var n)))))

(define counter 0)
(inc! counter)
(inc! counter 10)
counter   ;=> 11
```

`(inc! (vector-ref v 0))` expands to `(set! (vector-ref v 0) …)`, which is a
syntax error because R7RS has no generalised places like Common Lisp's `setf`.

### Small DSLs

Macros can give a data description its own syntax and expand it into plain
code. The following example expands a state machine description into nested
`case` forms:

```scheme
(define-syntax state-machine
  (syntax-rules (->)
    ((_ start (state (input -> next) ...) ...)
     (lambda (inputs)
       (let loop ((s 'start) (in inputs))
         (if (null? in)
             s
             (loop (case s
                     ((state) (case (car in)
                                ((input) 'next) ...
                                (else 'stuck)))
                     ...
                     (else 'stuck))
                   (cdr in))))))))

(define turnstile
  (state-machine locked
    (locked   (coin -> unlocked) (push -> locked))
    (unlocked (push -> locked)   (coin -> unlocked))))

(turnstile '(coin push))   ;=> locked
(turnstile '(coin))        ;=> unlocked
(turnstile '(kick coin))   ;=> stuck
```

An unknown input moves the machine to the `stuck` state, which has no
transitions, so it stays there.

Test and assertion forms are another common kind of DSL. A macro can capture the
source form as a datum with [[quote]] and report it when the test fails.

```scheme
(define-syntax check
  (syntax-rules (=>)
    ((_ expr => expected)
     (let ((v expr))
       (if (equal? v expected)
           'ok
           (list 'fail 'expr v))))))

(check (+ 1 2) => 3)   ;=> ok
(check (* 2 2) => 5)   ;=> (fail (* 2 2) 4)
```

## Debugging

### Expanding by hand

To see what a macro produces, you can quote its template. The macro then returns
its expansion as data instead of running it:

```scheme
(define-syntax my-let-debug
  (syntax-rules ()
    ((_ ((name val) ...) body ...)
     '((lambda (name ...) body ...) val ...))))

(my-let-debug ((x 1) (y 2)) (+ x y))   ;=> ((lambda (x y) (+ x y)) 1 2)
```

This shows one step of expansion with the original names. Hygienic renaming is
not visible, and recursive uses of the macro appear unexpanded.

### Implementation expanders

Both test implementations can show a full expansion:

```scheme no-test
;; Guile REPL
scheme@(guile-user)> ,expand (my-or #f 3)

;; chibi-scheme
> (import (chibi ast))
> (macroexpand '(my-or #f 3))
```

The output contains renamed identifiers and the expansions of core forms, so it
is longer than the hand expansion.

### Common failures

- *No clause matches.* Check the clause order and whether a local binding
  shadows a literal. It also helps to add a final catch-all clause that calls
  [[syntax-error]] with a message:

```scheme
(define-syntax pair-up
  (syntax-rules ()
    ((_ (a b) ...) '((a . b) ...))
    ((_ other ...) (syntax-error "pair-up: expected (a b) pairs" other ...))))

(pair-up (1 2) (3 4))   ;=> ((1 . 2) (3 . 4))
```

```scheme no-test
(pair-up (1 2 3))   ; syntax error: pair-up: expected (a b) pairs (1 2 3)
```

- *Ellipsis depth mismatch.* A variable used with fewer ellipses than its depth
  is a syntax error when the macro is defined (or first used).
- *Wrong evaluation count.* An argument used twice in the template is evaluated
  twice, so the template should bind it once with `let`.
- *Use before definition.* A use expanded before the `define-syntax` is seen
  is compiled as a call to a procedure of that name, and fails at run time
  with an unbound-variable error.

## Limits of syntax-rules

`syntax-rules` is a pattern language rather than a general programming
language, and a macro written with it cannot do any of the following:

- compute at expansion time (arithmetic, string operations, looking up a table),
- create identifiers from parts (`make-` + `point`),
- bind an identifier for the user (anaphora, implicit `break`),
- test whether two identifiers are the same symbol, or whether a form is an
  identifier, without elaborate tricks.

Implementations provide lower-level macro systems that can do these things.
None of them is part of R7RS-small, so code that uses them is not portable.

| system | available in |
|---|---|
| `syntax-case` (R6RS) | Guile, Chez Scheme, Racket, and other R6RS implementations |
| `er-macro-transformer`, `ir-macro-transformer` (explicit/implicit renaming) | CHICKEN; chibi has `er-macro-transformer` |
| `sc-macro-transformer`, `rsc-macro-transformer` (syntactic closures) | chibi, MIT/GNU Scheme |
| `define-macro` / `defmacro` (unhygienic) | Guile, Gambit, and others |

With `syntax-case` in Guile, a transformer is a procedure over syntax objects
and may compute new identifiers:

```scheme import=(guile)
(define-syntax define-getter
  (lambda (stx)
    (syntax-case stx ()
      ((_ field)
       (with-syntax ((name (datum->syntax #'field
                             (string->symbol
                               (string-append "get-"
                                 (symbol->string (syntax->datum #'field)))))))
         #'(define (name alist) (cdr (assq 'field alist))))))))

(define-getter color)
(get-color '((size . 3) (color . red)))   ;=> red
```

With chibi's `er-macro-transformer`, the transformer receives the form and a
`rename` procedure. Identifiers that are not renamed are inserted as written, so
capture is possible:

```scheme import=(chibi)
(define-syntax aif
  (er-macro-transformer
    (lambda (form rename compare)
      `(,(rename 'let) ((it ,(cadr form)))
         (,(rename 'if) it ,(caddr form) ,(cadddr form))))))

(aif (assq 'b '((a . 1) (b . 2))) (cdr it) 'none)   ;=> 2
```

Portable code has to stay with `syntax-rules` and use the approach described in
[[macros#consequence-no-intentional-capture|Hygiene]], where the user supplies
the name as an argument.
