---
title: Parameters
summary: Parameter objects for dynamically scoped settings, and parameterize.
group: Control
order: 3
lib: (scheme base)
spec: [R7RS §4.2.6](https://small.r7rs.org/attachment/r7rs.pdf)
---

A *parameter object* is a procedure of no arguments that returns a value from the
current dynamic environment. [[parameterize]] gives it a new value for the dynamic
extent of a body, which means that every call made from the body, however deeply
nested, sees the new value. The old value is restored when the body exits by any
means, including escapes and exceptions.

```scheme
(define radix (make-parameter 10))
(define (show n) (number->string n (radix)))
(show 12)                               ;=> "12"
(parameterize ((radix 2)) (show 12))    ;=> "1100"
(show 12)                               ;=> "12"
```

You can use parameters where you would otherwise change a global variable
temporarily with [[set!]]. The setting is scoped to an extent rather than to a region
of text, and it is undone even if the body raises an exception. The standard ports [[current-input-port]], [[current-output-port]]
and [[current-error-port]] are parameter objects.

## Parameters and threads

R7RS-small has no threads. In implementations that add them (for example through
[[srfi-18:]]), a new thread usually starts with the parameterizations in effect where
it was created, and a [[parameterize]] in one thread does not affect another. Whether
a value set by calling the parameter directly is shared between threads is
implementation-specific, so use `parameterize` for per-thread settings.

## Parameter objects

@proc make-parameter
(make-parameter obj) → parameter
(make-parameter obj converter) → parameter

Returns a newly allocated parameter object whose initial value is *obj*, or `(converter obj)`.

*converter* is a procedure of one argument. It is applied to the initial value once,
at creation, and to each value supplied by [[parameterize]]. Its job is to validate
or normalise values, and it is not applied when the parameter is called.

```scheme
(define p (make-parameter 10))
(p)                                     ;=> 10
(define q (make-parameter 10 (lambda (x) (* x 2))))
(q)                                     ;=> 20
(parameterize ((q 3)) (q))              ;=> 6
(q)                                     ;=> 20
```

If the converter rejects bad values, the error is raised where the value is bound:

```scheme
(define width
  (make-parameter 80
    (lambda (x)
      (if (and (exact-integer? x) (positive? x)) x (error "bad width" x)))))
(parameterize ((width 120)) (width))    ;=> 120
(parameterize ((width "wide")) (width)) ;=> error
```

Calling a parameter object with an argument is not portable. R7RS leaves it
unspecified, and Guile and chibi both treat it as setting the current value after
passing the argument through the converter.

```scheme
(define r (make-parameter 1 (lambda (x) (* x 10))))
(r 5)                                   ; unspecified
```

see: parameterize

@syntax parameterize
(parameterize ((param value) ...) body ...) → obj

Evaluates *body* with each parameter object *param* bound to its converted *value*.

All *param* and *value* expressions are evaluated in an unspecified order. Each
*value* is then passed through the converter of its *param*, and the results become
the parameters' values for the dynamic extent of *body*. The last body expression
is not in tail position. The previous values are restored when control leaves
*body*, whether by return, escape or exception, and reinstated if a continuation
re-enters it.

```scheme
(define p (make-parameter 1))
(parameterize ((p 2)) (p))              ;=> 2
(p)                                     ;=> 1
(parameterize () 'empty)                ;=> empty
```

The bindings are dynamic, so a procedure sees the value that is current when it is
called rather than the value in effect where it was defined.

```scheme
(define p (make-parameter 'global))
(define (get) (p))
(define later (parameterize ((p 'local)) get))
(parameterize ((p 'local)) (get))       ;=> local
(later)                                 ;=> global
```

The old value is restored after an exception:

```scheme
(define p (make-parameter 'global))
(guard (e (#t (p)))
  (parameterize ((p 'local))
    (raise 'oops)))                     ;=> global
```

Using `set!` on the variable makes the variable refer to a different object and
does not change the parameter's value:

```scheme
(define p (make-parameter 1))
(parameterize ((p 2)) (set! p 3))
p                                       ;=> 3
```

It is an error if a *param* expression does not evaluate to a parameter object.

see: make-parameter, dynamic-wind
