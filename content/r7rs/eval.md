---
title: Evaluation
summary: eval, environment specifiers, the R5RS environments, the REPL environment and load.
group: System
order: 1
lib: (scheme eval)
spec: [R7RS §6.12](https://small.r7rs.org/attachment/r7rs.pdf)
---

[[eval]] evaluates a datum as code in an *environment specifier*, which is a
first-class object that names a set of bindings. R7RS defines four ways to get
an environment specifier, and they live in three different libraries:

| Procedure | Library | Contents |
|---|---|---|
| [[environment]] | `(scheme eval)` | the bindings of the given import sets |
| [[scheme-report-environment]] | `(scheme r5rs)` | the R5RS procedures and syntax |
| [[null-environment]] | `(scheme r5rs)` | the R5RS syntax only |
| [[interaction-environment]] | `(scheme repl)` | the REPL's top level, mutable |

R7RS has no standard way to capture the lexical environment at a point in a
program, so `eval` never sees local variables.

```scheme
(eval '(* 7 3) (environment '(scheme base)))   ;=> 21
(let ((x 1))
  (eval 'x (environment '(scheme base))))      ;=> error
```

## Mutability

R7RS allows the environments returned by [[environment]] to be immutable, in
which case using `define` or `set!` on a variable in one is an error. Chibi
enforces this but Guile does not. Portable code should evaluate a `define` only
in [[interaction-environment]], or wrap definitions in a body so that they are
local:

```scheme
(eval '(let ()
         (define (sq x) (* x x))
         (sq 12))
      (environment '(scheme base)))            ;=> 144
```

```scheme no-test
(eval '(define x 1) (environment '(scheme base)))  ; error in chibi, allowed in Guile
```

## Evaluating

@proc eval
(eval expr-or-def environment-specifier) → obj

Evaluates *expr-or-def* in the environment named by *environment-specifier* and returns its values.

*expr-or-def* is a datum such as a list, symbol or self-evaluating object. A
string evaluates to itself, so if you have source text you need to parse it
with [[read]] first. The datum may be an expression or a definition. A
definition is evaluated in the specified environment, which is an error if the
environment is immutable, and its result is unspecified.

```scheme
(eval '(+ 1 2) (environment '(scheme base)))           ;=> 3
(eval (list '* 6 7) (environment '(scheme base)))      ;=> 42
(eval "(+ 1 2)" (environment '(scheme base)))          ;=> "(+ 1 2)"
(eval '(values 1 2) (environment '(scheme base)))      ;=> (values 1 2)
```

The following example reads source text and then evaluates it:

```scheme
(eval (read (open-input-string "(* 2 21)"))
      (environment '(scheme base)))                    ;=> 42
```

Because the datum is evaluated as code, any data inside it must be quoted:

```scheme
(eval '(car '(a b)) (environment '(scheme base)))      ;=> a
(eval '(car (a b)) (environment '(scheme base)))       ;=> error
```

see: environment, read

## Environment specifiers

@proc environment
(environment import-set ...) → environment

Returns an environment specifier containing the bindings of the given import sets.

Each *import-set* is a datum with the syntax of an [[library-ref:import]] set,
including `only`, `except`, `prefix` and `rename`. It is an error if a library
cannot be found. The returned environment may be immutable (see
[[eval#mutability]]). If there are no arguments, the environment is empty, so
even `lambda` and `if` are unbound.

```scheme
(eval '(string-upcase "a")
      (environment '(scheme base) '(scheme char)))       ;=> "A"
(eval 'car (environment '(only (scheme base) car)))      ;=> #<...>
(eval 'cdr (environment '(only (scheme base) car)))      ;=> error
(eval '(b:+ 1 2) (environment '(prefix (scheme base) b:)))  ;=> 3
(eval '(sq 3) (environment '(rename (scheme base) (* sq))))  ;=> 3
(environment '(no such library))                         ;=> error
```

see: eval, scheme-report-environment

@proc scheme-report-environment
(scheme-report-environment version) → environment
lib: (scheme r5rs)

Returns an environment specifier containing the R5RS bindings, for *version* `5`.

The environment holds the bindings defined in R5RS, including optional ones the
implementation supports. Implementations are only required to support
*version* `5`, and other values are an error. Whether definitions or
assignments are allowed in it is implementation-specific. This procedure is
meant for code ported from R5RS, and new code should use [[environment]].

```scheme import=(scheme_r5rs)
(eval '(* 7 3) (scheme-report-environment 5))   ;=> 21
(eval '(if (null? '()) 'empty 'full)
      (scheme-report-environment 5))            ;=> empty
```

> **Portability:** Guile also includes R7RS forms such as `when` and
> `define-values`, but chibi does not. Chibi accepts versions other than 5.

see: null-environment, environment

@proc null-environment
(null-environment version) → environment
lib: (scheme r5rs)

Returns an environment specifier containing only the R5RS syntactic keywords, for *version* `5`.

The environment binds no procedures, so `car` and `+` are unbound.
Implementations are only required to support *version* `5`.

```scheme import=(scheme_r5rs)
(eval '(if #t 1 2) (null-environment 5))        ;=> 1
(eval '(quote (a b)) (null-environment 5))      ;=> (a b)
```

> **Portability:** Chibi binds only the primitive syntax (`if`, `lambda`,
> `quote`, `define`, `set!` and `begin`) and leaves out derived forms such as
> `let` and `cond`.

see: scheme-report-environment

@proc interaction-environment
(interaction-environment) → environment
lib: (scheme repl)

Returns a mutable environment specifier for the implementation's REPL top level.

Its initial contents are implementation-defined but include at least the bindings
of `(scheme base)`. Definitions evaluated in it persist across calls to [[eval]],
as if typed at the REPL.

```scheme import=(scheme_repl)
(eval '(+ 1 2) (interaction-environment))       ;=> 3
(eval '(define doc-eval-counter 10)
      (interaction-environment))
(eval 'doc-eval-counter (interaction-environment))  ;=> 10
```

see: eval, environment

## Loading files

@proc load
(load filename) → unspecified
(load filename environment-specifier) → unspecified
lib: (scheme load)

Reads and evaluates the expressions and definitions in the file *filename*, in order.

The default environment is that of [[interaction-environment]]. Whether the results
of the evaluated forms are printed is unspecified. `load` does not change the
values of [[current-input-port]] and [[current-output-port]]. R7RS does not
specify how a relative *filename* is resolved.

`load` is meant for loading scripts of top-level forms into a REPL. Programs
and libraries should bring in code with [[library-ref:import]] or
[[library-ref:include]], which are resolved at expansion time.

```scheme no-test
(load "helpers.scm")
(load "config.scm" (environment '(scheme base)))
```

see: eval, interaction-environment
