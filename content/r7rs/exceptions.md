---
title: Exceptions
summary: Raising and handling exceptions, guard, and error objects.
group: Control
order: 2
lib: (scheme base)
spec: [R7RS §6.11](https://small.r7rs.org/attachment/r7rs.pdf)
---

Any object can be raised, including symbols, strings, lists, records and the error
objects created by [[error]], and handlers receive the raised object unchanged. The system raises
error objects for its own errors, but their type beyond [[error-object?]],
[[file-error?]] and [[read-error?]] is implementation-specific.

```scheme
(guard (e ((symbol? e) (list 'caught e)))
  (raise 'disk-full))                     ;=> (caught disk-full)
(guard (e ((error-object? e) (error-object-message e)))
  (error "out of range" 42))              ;=> "out of range"
```

[[errors:]] covers the design questions, such as when to raise, what to raise and
how to clean up.

## The handler stack

Each dynamic extent has a current exception handler, and [[with-exception-handler]]
installs a new one for the extent of a thunk. A handler is called in the dynamic
environment of the [[raise]], except that the current handler is the one that was
installed when the handler itself was installed. So if a handler raises an
exception, that exception goes to the next outer handler instead of back to the
same handler.

```scheme
(with-exception-handler
  (lambda (e) (list 'outer e))
  (lambda ()
    (with-exception-handler
      (lambda (e) (raise-continuable (list 'inner e)))
      (lambda () (raise-continuable 1)))))   ;=> (outer (inner 1))
```

Parameter bindings and `dynamic-wind` state seen by the handler are those of the
`raise` call, since the stack has not been unwound. [[guard]] is different because
it unwinds first and then runs its clauses.

## Continuable and non-continuable

A handler called by [[raise]] must not return. If it does, a secondary exception
is raised in the dynamic environment of the handler. A handler called by
[[raise-continuable]] may return, and its result becomes the value of the
`raise-continuable` call. To get out of a `raise`, a handler has to escape with a
continuation, which is what [[guard]] does.

## Handlers

@proc with-exception-handler
(with-exception-handler handler thunk) → obj

Calls *thunk* with *handler* installed as the current exception handler and returns its result.

*handler* must accept one argument, the raised object. It is installed for the
dynamic extent of the call to *thunk*, and the call to *thunk* is not in tail position.
*handler* runs with the previous handler current, so it can decline an exception by
raising it again.

```scheme
(with-exception-handler
  (lambda (e) 0)
  (lambda () (+ 1 (raise-continuable 'oops))))   ;=> 1
```

Returning from a handler for [[raise]] is an error, which raises a secondary exception:

```scheme
(with-exception-handler
  (lambda (e) 0)
  (lambda () (+ 1 (raise 'oops))))               ;=> error
```

To abort the computation, the handler can escape with a continuation:

```scheme
(call/cc
  (lambda (k)
    (with-exception-handler
      (lambda (e) (k (list 'aborted e)))
      (lambda () (raise 'boom)))))               ;=> (aborted boom)
```

The handler sees the dynamic environment of the raise:

```scheme
(define p (make-parameter 'outer))
(with-exception-handler
  (lambda (e) (p))
  (lambda ()
    (parameterize ((p 'inner))
      (raise-continuable 'x))))                  ;=> inner
```

see: guard, raise, raise-continuable

## Raising

@proc raise
(raise obj) → does not return

Raises a non-continuable exception by invoking the current exception handler on *obj*.

The handler is called with the next outer handler installed. If it returns, a
secondary exception is raised in the dynamic environment of the handler. The type
of the secondary exception is implementation-specific. *obj* need not be an error
object.

```scheme
(guard (e (#t (list 'got e)))
  (raise 42))                                    ;=> (got 42)
(guard (e ((string? e) e))
  (raise "plain string"))                        ;=> "plain string"
(guard (e (#t (list 'outer e)))
  (with-exception-handler
    (lambda (e) (raise 'from-handler))
    (lambda () (raise 'first))))                 ;=> (outer from-handler)
```

If no handler is installed, the behaviour is implementation-defined. A program
typically prints a message and exits, and a REPL returns to the prompt.

see: raise-continuable, error

@proc raise-continuable
(raise-continuable obj) → obj

Raises a continuable exception by invoking the current exception handler on *obj* and returns its result.

The handler is called with the next outer handler installed, in the dynamic
environment of the call. It is meant for warnings and restartable conditions, where
the handler supplies a replacement value.

```scheme
(with-exception-handler
  (lambda (c) (if (eq? c 'need-default) 42 (raise c)))
  (lambda () (+ (raise-continuable 'need-default) 1)))   ;=> 43
(with-exception-handler
  (lambda (c) 5)
  (lambda ()
    (with-exception-handler
      (lambda (c) (* 2 (raise-continuable c)))
      (lambda () (raise-continuable 1)))))               ;=> 10
```

see: raise, with-exception-handler

@proc error
(error message obj ...) → does not return

Raises an error object with *message* and the irritants *obj* ....

This is equivalent to calling [[raise]] on a newly allocated error object. *message*
should be a string, and the irritants are arbitrary objects that describe the failure.

```scheme
(guard (e ((error-object? e)
           (cons (error-object-message e) (error-object-irritants e))))
  (error "index out of range:" 10 '#(a b)))   ;=> ("index out of range:" 10 #(a b))
(guard (e ((string? e) 'string) ((error-object? e) 'error-object))
  (error "x"))                                 ;=> error-object
```

> **Portability:** R7RS does not define the result of a non-string *message* such
> as `(error 'proc "msg")`, the R6RS convention. Guile and chibi both keep the
> symbol as the message.

see: error-object-message, raise

## Guard

@syntax guard
(guard (var clause1 clause2 ...) body ...) → obj

Evaluates *body*, handling any raised object with `cond`-like clauses bound to *var*.

Each *clause* has the same form as a [[cond]] clause, so it is `(test expr ...)`,
`(test => receiver)` or `(else expr ...)`. If *body* returns normally, its values are the values of the
`guard`.

### Handling

When an object is raised in *body*, control returns to the `guard` (unwinding
`dynamic-wind` and `parameterize`), *var* is bound to the raised object, and the
clauses are evaluated with the exception handler of the `guard` expression current.
The first clause whose *test* is true supplies the result. The clause bodies are in
tail position with respect to the `guard`.

```scheme
(guard (e ((symbol? e) (list 'sym e))
          ((string? e) (list 'str e)))
  (raise 'oops))                               ;=> (sym oops)
(guard (e ((assq 'a e) => cdr)
          ((assq 'b e)))
  (raise (list (cons 'a 42))))                 ;=> 42
(guard (e ((assq 'a e) => cdr)
          ((assq 'b e)))
  (raise (list (cons 'b 23))))                 ;=> (b . 23)
(guard (e (else 'other))
  (raise 1))                                   ;=> other
(guard (e (#t 'never))
  (+ 1 2))                                     ;=> 3
```

### Re-raising

If no clause matches and there is no `else`, the object is re-raised with
[[raise-continuable]] in the dynamic environment of the original raise, except
that the current handler is that of the `guard`. The outer handler therefore sees
the original object, and if the original was continuable it can still return a value
to it.

```scheme
(guard (e ((string? e) 'outer-string))
  (guard (e ((number? e) 'number))
    (raise "text")))                           ;=> outer-string
(with-exception-handler
  (lambda (e) 10)
  (lambda ()
    (guard (e ((string? e) 's))
      (+ 1 (raise-continuable 'sym)))))        ;=> 11
```

Re-raising re-enters the extent of the raise, so `dynamic-wind` before thunks run again:

```scheme skip=guile
(define log '())
(define (note x) (set! log (cons x log)))
(with-exception-handler
  (lambda (e) (note 'handler) 10)
  (lambda ()
    (guard (e ((string? e) 's))
      (dynamic-wind
        (lambda () (note 'in))
        (lambda () (+ 1 (raise-continuable 'sym)))
        (lambda () (note 'out))))))            ;=> 11
(reverse log)                                  ;=> (in out in handler out)
```

> **Portability:** Guile evaluates the clauses without unwinding first, so the log
> above is `(in handler out)`. Portable code should not depend on `dynamic-wind`
> thunks running between a raise and the guard clauses.

see: with-exception-handler, raise, dynamic-wind

## Error objects

@proc error-object?
(error-object? obj) → boolean

Returns `#t` if *obj* is an object created by [[error]] or one of an implementation-defined set of objects.

Errors signalled by the system (type errors, failed file opens) are error objects in
both Guile and chibi, but R7RS does not require it. Other raised objects, such as
symbols, are not error objects.

```scheme
(error-object? (guard (e (#t e)) (error "x")))     ;=> #t
(error-object? (guard (e (#t e)) (raise 'x)))      ;=> #f
(error-object? (guard (e (#t e)) (car '())))       ; unspecified
```

@proc error-object-message
(error-object-message error-object) → string

Returns the message encapsulated by *error-object*.

For system errors the message is implementation-specific and may contain format
directives, so programs should not try to parse it.

```scheme
(error-object-message
  (guard (e (#t e)) (error "bad key:" 'k)))         ;=> "bad key:"
```

see: error-object-irritants

@proc error-object-irritants
(error-object-irritants error-object) → list

Returns the list of irritants encapsulated by *error-object*.

```scheme
(error-object-irritants
  (guard (e (#t e)) (error "bad key:" 'k "x" 3)))   ;=> (k "x" 3)
```

```scheme skip=guile
(error-object-irritants
  (guard (e (#t e)) (error "no irritants")))        ;=> ()
```

> **Portability:** Guile 3.0 returns `#f` instead of `'()` when there are no
> irritants. Portable code can use `(or (error-object-irritants e) '())`.

@proc file-error?
(file-error? obj) → boolean

Returns `#t` if *obj* is an object raised by an input or output procedure that failed to open or delete a file.

This covers [[open-input-file]], [[open-output-file]], [[delete-file]] and the
procedures built on them. Any object may be passed, and objects that are not errors
give `#f`.

```scheme skip=guile
(guard (e ((file-error? e) 'no-file))
  (open-input-file "/nonexistent/dir/file"))   ;=> no-file
(file-error? 'x)                               ;=> #f
```

> **Portability:** Guile 3.0 raises an error object that does not satisfy
> `file-error?` for these failures, so portable code should also test
> [[error-object?]] as a fallback.

see: read-error?

@proc read-error?
(read-error? obj) → boolean

Returns `#t` if *obj* is an object raised by [[read]] or another procedure that parses external representations.

Read errors are raised for syntax errors such as unbalanced parentheses or unknown
`#` syntax, and also when the input ends in the middle of a datum.

```scheme
(guard (e ((read-error? e) 'bad-syntax))
  (read (open-input-string "(1 2")))           ;=> bad-syntax
(guard (e ((read-error? e) 'bad-syntax))
  (read (open-input-string ")")))              ;=> bad-syntax
(read-error? "x")                              ;=> #f
```

see: file-error?
