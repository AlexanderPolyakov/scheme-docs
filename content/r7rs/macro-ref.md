---
title: Macros
summary: define-syntax, let-syntax, letrec-syntax, syntax-rules pattern language and syntax-error.
group: Syntax
order: 3
lib: (scheme base)
spec: [R7RS §4.3, §5.4](https://small.r7rs.org/attachment/r7rs.pdf)
---

A macro is a keyword bound to a *transformer*, which rewrites each use of the
keyword into other code before evaluation. R7RS-small defines one transformer
language, [[syntax-rules]], in which a transformer is a list of rules that each
pair a pattern with a template. Expansion happens once, at compile time, and the
expansion is then compiled in place of the macro use.

```scheme
(define-syntax swap!
  (syntax-rules ()
    ((_ a b)
     (let ((tmp a))
       (set! a b)
       (set! b tmp)))))
(define x 1)
(define y 2)
(swap! x y)
(list x y)             ;=> (2 1)
```

## Hygiene

`syntax-rules` macros are hygienic. This has two consequences:

- A binding introduced by the template does not capture identifiers from the
  macro use. In the example above, the template's `tmp` is renamed, so
  `(swap! tmp other)` works.
- A free identifier in the template refers to the binding that was visible where
  the macro was *defined*, and the bindings at the place where it is used do not
  matter. Rebinding `let` or `set!` at the use site does not affect `swap!`.

```scheme cont
(let ((tmp 1) (other 2))
  (swap! tmp other)
  (list tmp other))    ;=> (2 1)
(let ((set! list) (let 'shadowed))
  (swap! x y)
  (list x y))          ;=> (1 2)
```

A `syntax-rules` macro can bind a name that is visible at the use site only if
the name is part of the macro use. So `(define-getter name field)` can define
`name`, but a macro that makes up a name of its own cannot make it visible to the
caller. Unhygienic transformers such as `syntax-case` and explicit renaming are
implementation extensions, which the [[macros]] guide covers.

## Where macros may appear

Macro definitions are allowed in the same places as other definitions, which
are the top level, a library body and the start of a body. A keyword must be
defined before the first use that the expander sees. Macro uses may expand into definitions,
expressions or further macro uses, including several definitions wrapped in
[[begin]].

## Binding keywords

@syntax define-syntax
(define-syntax keyword transformer-spec)

Binds *keyword* to the transformer *transformer-spec*, which is a [[syntax-rules]] form.

At top level or in a library the binding is global. Inside a body it is an
internal definition with the same scope as an internal [[define]]. It is an error for a
body to use a keyword before the internal `define-syntax` that binds it, or for a
definition to change the meaning of a form that was needed to recognize that
definition.

```scheme
(define-syntax while
  (syntax-rules ()
    ((_ test body ...)
     (let loop ()
       (when test body ... (loop))))))
(let ((i 0) (acc '()))
  (while (< i 3)
    (set! acc (cons i acc))
    (set! i (+ i 1)))
  acc)                 ;=> (2 1 0)
```

```scheme
(define (f x)
  (define-syntax double
    (syntax-rules () ((_ e) (* 2 e))))
  (double x))
(f 21)                 ;=> 42
```

see: let-syntax, letrec-syntax, syntax-rules

@syntax let-syntax
(let-syntax ((keyword transformer-spec) ...) body)

Binds each *keyword* to a transformer within *body* only.

The transformers are evaluated in the enclosing scope, so a transformer cannot
refer to the keywords being bound, including its own.

```scheme
(let-syntax ((given-that (syntax-rules ()
                           ((_ test stmt1 stmt2 ...)
                            (if test (begin stmt1 stmt2 ...))))))
  (let ((if #t))
    (given-that if (set! if 'now))
    if))               ;=> now
```

The template's free identifiers refer to the enclosing scope, so bindings inside
*body* do not affect them.

```scheme
(let ((x 'outer))
  (let-syntax ((m (syntax-rules () ((m) x))))
    (let ((x 'inner))
      (m))))           ;=> outer
```

see: letrec-syntax, define-syntax

@syntax letrec-syntax
(letrec-syntax ((keyword transformer-spec) ...) body)

Binds each *keyword* to a transformer within *body* and within all the transformers.

This makes `letrec-syntax` the form to use for recursive or mutually recursive
local macros.

```scheme
(letrec-syntax
    ((my-or (syntax-rules ()
              ((_) #f)
              ((_ e) e)
              ((_ e1 e2 ...)
               (let ((temp e1))
                 (if temp temp (my-or e2 ...)))))))
  (let ((x #f) (y 7) (temp 8) (let odd?) (if even?))
    (my-or x
           (let temp)
           (if y)
           y)))        ;=> 7
```

The example rebinds `let`, `if` and `temp` at the use site, but because of
hygiene the macro's own `let`, `if` and `temp` keep their original meaning.

see: let-syntax, define-syntax

## Transformers

@syntax syntax-rules
(syntax-rules (literal ...) (pattern template) ...)
(syntax-rules ellipsis (literal ...) (pattern template) ...)

Returns a transformer that rewrites a macro use with the template of the first rule whose pattern matches.

Rules are tried in order. If no pattern matches the use, it is an error, and both
Guile and chibi-scheme signal a syntax error at expansion time.

```scheme
(define-syntax my-or
  (syntax-rules ()
    ((_) #f)
    ((_ e) e)
    ((_ e r ...) (let ((t e)) (if t t (my-or r ...))))))
(my-or)                ;=> #f
(my-or #f 3)           ;=> 3
(let ((t 5)) (my-or #f t))  ;=> 5
```

### Patterns

The first element of a pattern is the keyword position. It is ignored, so you
can write either `_` or the keyword there. The rest of the pattern is matched as
follows:

- An identifier in the *literals* list matches only an identifier with the same
  binding (both unbound with the same name, or both referring to the same binding).
- `_` matches anything and binds nothing.
- Any other identifier is a *pattern variable*, which matches any form and is
  bound to it. A pattern variable may appear only once in a pattern.
- A list pattern `(p ...)` matches a list of the same length. An improper pattern
  `(p1 p2 . pr)` matches a list of at least two elements and binds *pr* to the
  rest, which may be `()`.
- A vector pattern `#(p ...)` matches a vector element by element.
- Any other datum (number, string, character, boolean) matches a datum that is
  [[equal?]] to it.

```scheme
(define-syntax pat
  (syntax-rules ()
    ((_ (a . b)) '(pair a b))
    ((_ #(a b)) '(vector a b))
    ((_ 0) 'zero)
    ((_ x) '(other x))))
(pat (1 2 3))          ;=> (pair 1 (2 3))
(pat #(1 2))           ;=> (vector 1 2)
(pat 0)                ;=> zero
(pat "s")              ;=> (other "s")
```

### Ellipsis

A subpattern followed by `...` matches zero or more elements. Pattern variables in
it are bound to sequences, and in the template they must be followed by as many
`...` as in the pattern. Each list or vector may contain one ellipsis. Other
subpatterns may follow it as a tail pattern, and the list may end with an
improper tail.

```scheme
(define-syntax parts
  (syntax-rules ()
    ((_ a ... y z) '((a ...) y z))))
(parts 1 2 3 4 5)      ;=> ((1 2 3) 4 5)
(parts 1 2)            ;=> (() 1 2)
(parts 1)              ;=> error

(define-syntax vec-last
  (syntax-rules ()
    ((_ #(a ... z)) 'z)))
(vec-last #(1 2 3))    ;=> 3

(define-syntax alist
  (syntax-rules ()
    ((_ (k v) ...) (list (cons 'k v) ...))))
(alist (a 1) (b (+ 1 1)))  ;=> ((a . 1) (b . 2))
```

Ellipses can be nested. A variable under two ellipses in the pattern must be
followed by two in the template.

```scheme
(define-syntax heads
  (syntax-rules ()
    ((_ (a b ...) ...) '((a ...) ((b ...) ...)))))
(heads (1 2 3) (4) (5 6))  ;=> ((1 4 5) ((2 3) () (6)))
```

### Templates

The template is copied with each pattern variable replaced by what it matched.
Inside a `(... template)` form, `...` is an ordinary identifier, so `(... ...)`
produces a literal ellipsis. A macro that defines another macro needs this to
write the inner macro's ellipses.

```scheme
(define-syntax be-like-begin
  (syntax-rules ()
    ((_ name)
     (define-syntax name
       (syntax-rules ()
         ((name expr (... ...))
          (begin expr (... ...))))))))
(be-like-begin sequence)
(sequence 1 2 3 4)     ;=> 4
```

### Custom ellipsis

With the second form, the identifier *ellipsis* replaces `...` for this transformer,
and `...` becomes an ordinary identifier. In nested macros this is usually
easier to read than escaping with `(... ...)`.

```scheme
(define-syntax my-list
  (syntax-rules ::: ()
    ((_ x :::) (list x :::))))
(my-list 1 2 3)        ;=> (1 2 3)

(define-syntax def-variadic
  (syntax-rules ()
    ((_ name)
     (define-syntax name
       (syntax-rules ::: ()
         ((_ e :::) (list 'e :::)))))))
(def-variadic quote-all)
(quote-all a b ...)    ;=> (a b ...)
```

### Literals

Literals are matched by binding, which is the same test [[cond]] uses for `else`
and `=>`. If the use site shadows a literal, the identifier no longer matches the
literal and is matched like any other form.

```scheme
(define-syntax arrow?
  (syntax-rules (=>)
    ((_ a => b) 'arrow)
    ((_ a b c) 'no-arrow)))
(arrow? 1 => 2)                ;=> arrow
(let ((=> 0)) (arrow? 1 => 2)) ;=> no-arrow
```

If `_` or the ellipsis appears in the literals list, it is matched as a literal.

> **Portability:** Guile rejects `...` in the literals list with a syntax error.
> chibi-scheme follows R7RS.

see: define-syntax, syntax-error, ..., _

@syntax syntax-error
(syntax-error message args ...)

Signals an error when the expander reaches this form.

*message* is a string literal, and *args* are arbitrary forms that are reported
without being evaluated. The error is raised at expansion time, so a rule that
expands to `syntax-error` rejects invalid uses of a macro before any code runs.
The error occurs only when the form is expanded, so a template that is never
selected has no effect.

```scheme
(define-syntax must-be-pair
  (syntax-rules ()
    ((_ (a . b)) 'ok)
    ((_ x) (syntax-error "expected a pair, got" x))))
(must-be-pair (1 2))   ;=> ok
(must-be-pair 5)       ;=> error
```

see: syntax-rules, error

## Pattern syntax

@aux ...
(pattern ...)
(template ...)

Matches zero or more occurrences of the preceding subpattern, and repeats the preceding subtemplate.

`...` is the default ellipsis of [[syntax-rules]]. The second form of
`syntax-rules` names a different identifier as the ellipsis, and then `...` is an
ordinary identifier. `(... ...)` in a template
produces a literal `...`. Outside `syntax-rules` it is an error to use `...` as
an expression.

```scheme
(define-syntax apply-to
  (syntax-rules ()
    ((_ f a ...) (f a ...))))
(apply-to list 1 2 3)  ;=> (1 2 3)
(apply-to list)        ;=> ()
```

see: syntax-rules

@aux _
(_ pattern ...)

Matches any form in a [[syntax-rules]] pattern without binding a pattern variable.

`_` may appear any number of times in a pattern. It cannot be used in a template.
By convention it is written in the keyword position. If `_` is listed in the
literals, it is matched as a literal instead.

```scheme
(define-syntax second
  (syntax-rules ()
    ((_ _ x . _) 'x)))
(second a b c d)       ;=> b
```

see: syntax-rules
