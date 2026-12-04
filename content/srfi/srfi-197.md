---
title: SRFI 197: Pipeline Operators
summary: The chain and nest macros, which write nested calls as a left-to-right sequence of steps with a _ placeholder.
group: Control & syntax
order: 6
lib: (srfi 197)
spec: [SRFI 197](https://srfi.schemers.org/srfi-197/srfi-197.html)
imports: (srfi 197)
links: srfi-2, srfi-26
---

SRFI 197 provides six macros that rewrite a nested expression as a sequence of
*steps*. Each step is a form in which a placeholder `_` marks where the previous
step's value goes. For example:

```scheme
(chain '(1 2 3 4)
       (map (lambda (x) (* x x)) _)
       (apply + _)
       (- _ 1))                      ;=> 29
```

The placeholder can go in any argument position, so one operator covers both
Elixir's `|>` (first argument) and Clojure's `->`/`->>` (first/last argument).

The macros fall into two families, which expand differently:

| Form | Expands to | Order | Steps may be syntax |
|---|---|---|---|
| [[chain]], [[chain-and]], [[chain-when]], [[chain-lambda]] | `let*` / `let*-values` | left to right, guaranteed | no, each step is a procedure call |
| [[nest]], [[nest-reverse]] | literally nested forms | that of the nested expression | yes (`if`, `let`, `quote`, ...) |

The placeholder and the ellipsis are matched as symbols at expansion time. Every
macro accepts a custom placeholder symbol after the initial value (and `chain`
and `chain-lambda` a custom ellipsis), for use inside macros that themselves
insert `_` or `...`.

The SRFI was finalized in 2020, and R7RS has no equivalent. Guile provides it,
but chibi-scheme does not.

## Chaining

@syntax chain
(chain initial-value step ...) → obj ...
(chain initial-value placeholder step ...) → obj ...
(chain initial-value placeholder ellipsis step ...) → obj ...

Evaluates *initial-value*, then each *step* left to right, passing each result into the next step's placeholders.

Each step is `(datum ...)`, evaluated as a procedure call after its
placeholders are replaced by the *pipeline values* (the values returned by the
previous step). The values of the last step are the values of `chain`. If there
are no steps, `chain` returns *initial-value*.

- Steps can pass multiple values along. A step with *n* placeholders receives
  the *n* values of the previous step, in order, and it is an error if the
  counts differ.
- A step with no placeholders ignores its pipeline values.
- `_ ...` at the end of a step receives all remaining values (expanded with `apply`).

```scheme
(chain 5 (+ _ 1) (* _ 2))                 ;=> 12
(chain 3)                                 ;=> 3
(chain 10 (exact-integer-sqrt _) (list _ _))  ;=> (3 1)
(chain (values 1 2 3) (list 'a _ 'b _ ...))   ;=> (a 1 b 2 3)
(chain 1 (+ _ 1) (list 'fresh))           ;=> (fresh)
(chain 1 <> (list <> 2))                  ;=> (1 2)
```

Placeholders are replaced only at the top level of a step, so `(f (g _))` does
not receive the pipeline value. The SRFI defines every step as a procedure call,
so if you need a pipeline through `if`, `let` or `quote`, use [[nest]] instead.

see: nest-reverse, chain-lambda

@syntax chain-and
(chain-and initial-value step ...) → obj or #f
(chain-and initial-value placeholder step ...) → obj or #f

Evaluates steps as [[chain]] does, but stops and returns `#f` as soon as *initial-value* or any step yields `#f`.

`chain-and` is to `chain` what [[srfi-2:and-let*]] is to `let*`. A step without a
placeholder is still skipped if its pipeline value is `#f`. Each step must
return exactly one value, and there is no ellipsis.

```scheme
(chain-and 4 (memv _ '(1 4 5)) (cdr _))   ;=> (5)
(chain-and 9 (memv _ '(1 4 5)) (cdr _))   ;=> #f
(chain-and #f (list 'never))              ;=> #f
(chain-and 1 (list 'x))                   ;=> (x)
```

@syntax chain-when
(chain-when initial-value (guard step) ...) → obj
(chain-when initial-value placeholder (guard step) ...) → obj

Evaluates steps as [[chain]] does, but runs each step only if its *guard* is true and passes its input through otherwise.

Guards are evaluated in order, interleaved with the steps, and do not see the
pipeline value. The result is that of the last step that ran, or
*initial-value* if none ran. Each step must return exactly one value.

```scheme
(define (describe n)
  (chain-when '()
    ((odd? n)      (cons "odd" _))
    ((even? n)     (cons "even" _))
    ((positive? n) (cons "positive" _))))
(describe 3)                              ;=> ("positive" "odd")
(describe -4)                             ;=> ("even")
(chain-when 5 (#f (list 'skipped)))       ;=> 5
```

The SRFI makes *guard* optional, and a step without one always runs:

```scheme skip=guile
(chain-when 3 ((odd? 3) (* _ 10)) ((+ _ 1)))  ;=> 31
```

> **Portability:** Guile requires a guard on every step and reports a syntax
> error for `(step)` clauses without one. Write `(#t step)` instead.

@syntax chain-lambda
(chain-lambda step ...) → procedure
(chain-lambda placeholder step ...) → procedure
(chain-lambda placeholder ellipsis step ...) → procedure

Returns a procedure that runs its arguments through the steps as [[chain]] does.

The number of placeholders in the first step determines the procedure's arity.
If the first step ends in `_ ...`, the procedure is variadic.

```scheme
((chain-lambda (* _ 2) (+ _ 1)) 5)        ;=> 11
((chain-lambda (+ _ _) (- _)) 3 4)        ;=> -7
((chain-lambda (list _ ...) (length _)) 'a 'b 'c)  ;=> 3
(map (chain-lambda (* _ _) (+ _ 1)) '(1 2 3))  ;=> error
```

The last example fails because `(* _ _)` takes two arguments and `map` passes one.

## Nesting

@syntax nest
(nest step ... initial-value) → obj ...
(nest placeholder step ... initial-value) → obj ...

Substitutes *initial-value* for the placeholder in the last *step*, that result into the step before it, and so on outward.

The transformation is purely syntactic, so `(nest (a _) (b _) c)` is the same
as `(a (b c))`. Each step must contain exactly one placeholder as one of its
top-level elements, which means that `(let ((x _)) x)` does not qualify. Because the result is an ordinary nested
expression, steps may be special forms, binding forms or quoted data, and
evaluation order is whatever the nested expression specifies.

```scheme
(nest (list 1 _) (list 2 _) 3)           ;=> (1 (2 3))
(nest (let ((x 10)) _) (+ x 1))          ;=> 11
(nest '_ (1 2 _) (3 _ 5) (_) 4)          ;=> (1 2 (3 (4) 5))
```

With a custom placeholder, one `nest` can appear inside another:

```scheme
(nest (nest _2 '_2 (1 2 3 _2) _ 6)
      (_ 5 _2)
      4)                                 ;=> (1 2 3 (4 5 6))
```

see: nest-reverse

@syntax nest-reverse
(nest-reverse initial-value step ...) → obj ...
(nest-reverse initial-value placeholder step ...) → obj ...

Nests steps as [[nest]] does, but takes them innermost first, in the same order as [[chain]].

For example, `(nest-reverse c (b _) (a _))` is the same as `(a (b c))`. The
placeholder must appear at the top level of each step. A step such as `'(1 _)`
is really `(quote (1 _))`, so its placeholder does not count.

```scheme
(nest-reverse 3 (list 2 _) (list 1 _))   ;=> (1 (2 3))
(nest-reverse 3 (2 _) (1 _) '_)         ;=> (1 (2 3))
(nest-reverse 0 (+ x _) (let ((x 5)) _))  ;=> 5
```
