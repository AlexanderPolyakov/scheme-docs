---
title: Errors and Exceptions
summary: "It is an error" versus signalled errors, raise and handlers, guard, error objects, cleanup, re-raising, custom conditions, warnings.
group: Language
order: 6
---

Scheme programs report errors by raising exceptions and recover from them by
handling exceptions. The exception system is built from a few forms:

- [[raise]] and [[raise-continuable]] send any object to the current handler.
- [[with-exception-handler]] installs a handler for the dynamic extent of a thunk.
- [[guard]] combines a handler, an escape and clause dispatch in one form, much
  like `try`/`catch` in other languages.
- [[error]] builds an *error object* and raises it.

The reference entries are on the [[exceptions:]] page.

```scheme
(guard (e ((string? e) (string-append "caught " e)))
  (raise "boom"))                              ;=> "caught boom"

(guard (e ((error-object? e) (error-object-message e)))
  (error "disk full" "/dev/sda1"))             ;=> "disk full"
```

Any object can be raised, including strings, symbols, lists and records, and
there is no base exception class that raised objects must belong to.

## "It is an error" versus "an error is signalled"

R7RS uses two phrasings with different guarantees:

- *It is an error* means the behaviour is undefined. The implementation may
  raise an exception, return a meaningless value, or crash. `(car '())`,
  `(vector-ref v 10)` on a short vector and adding a symbol to a number are
  all in this category.
- *An error is signalled* (or *raises*) means an exception is raised as if by
  [[raise]], and usually says which predicate the object satisfies.
  For example, [[error]] always raises an object satisfying
  [[error-object?]], failing to open a file raises an object satisfying
  [[file-error?]], and [[read]] raises one satisfying [[read-error?]] when its
  input is malformed.

In practice both Guile and chibi raise catchable exceptions for most "it is an
error" situations, and the raised objects satisfy `error-object?`, but their
messages and irritants differ:

```scheme
(guard (e ((error-object? e) 'caught))
  (car '()))                      ;=> caught
(guard (e ((error-object? e) 'caught))
  (vector-ref (vector 1 2) 5))    ;=> caught
(guard (e ((error-object? e) (error-object-message e)))
  (car '()))                      ; Guile: a format string; chibi: "car: not a pair"
```

Portable code should not depend on catching these. Either check the arguments
before the operation, or catch the exception with a clause that does not inspect
the object.

## Raising

[[error]] takes a message string and any number of *irritants*, the objects
involved:

```scheme
(define (safe-div a b)
  (if (zero? b)
      (error "safe-div: division by zero" a)
      (/ a b)))

(safe-div 6 3)   ;=> 2
(safe-div 1 0)   ;=> error

(guard (e (#t (list (error-object-message e) (error-object-irritants e))))
  (safe-div 1 0))   ;=> ("safe-div: division by zero" (1))
```

By convention, the message names the operation and the irritants carry the
data, and formatting is left to whoever reports the error. For that reason the
irritants should not be interpolated into the message.

[[raise]] raises any object. Raising a non-error object is the usual way to
signal a condition that callers are expected to handle by type:

```scheme
(guard (e ((symbol? e) (list 'symbol e))
          ((pair? e)   (list 'pair (car e))))
  (raise '(not-found "users/42")))   ;=> (pair not-found)
```

## Handling with guard

```scheme no-test
(guard (var clause1 clause2 ...)
  body ...)
```

The clauses have the syntax of [[cond]] clauses, including `else` and `=>`.
When the body raises, control unwinds to the `guard`, *var* is bound to the
raised object, and the clauses are tried in order.

```scheme
(define (lookup key alist)
  (guard (e ((assq 'missing e) => (lambda (p) (list 'default-for (cdr p))))
            ((string? e) e))
    (let ((p (assq key alist)))
      (if p (cdr p) (raise (list (cons 'missing key)))))))

(lookup 'a '((a . 1)))   ;=> 1
(lookup 'b '((a . 1)))   ;=> (default-for b)
```

If no clause matches, the object is re-raised with [[raise-continuable]] in the
dynamic environment of the original raise. An outer handler therefore sees the
same object, and its return value goes back to the original raise point when
that raise was continuable:

```scheme
(with-exception-handler
  (lambda (e) 10)
  (lambda ()
    (guard (e ((string? e) 'string))
      (+ 1 (raise-continuable 'not-a-string)))))   ;=> 11

(guard (outer (#t (list 'outer outer)))
  (guard (inner ((string? inner) 'string))
    (raise 'sym)))                                  ;=> (outer sym)
```

An `else` clause catches everything, including errors you did not anticipate,
so it is usually better to write clauses that test for the conditions the code
can actually handle.

## Handling with with-exception-handler

```scheme no-test
(with-exception-handler handler thunk)
```

[[with-exception-handler]] calls *thunk* with *handler* installed. Unlike
`guard`, it runs the handler *before* any unwinding. The handler is called in the
dynamic environment of the `raise`, except that the current handler is the one
that was installed when *handler* was installed. If the handler raises an
exception itself, that exception therefore goes to the outer handler instead of
coming back to the same handler.

What happens when the handler returns depends on how the object was raised:

- With [[raise-continuable]], the handler's return value becomes the value of
  the `raise-continuable` call, and execution continues.
- With [[raise]] (and therefore [[error]]), a secondary exception is raised in
  the same dynamic environment as the handler. This means that returning from
  a handler for `raise` is never a way to recover.

```scheme
(with-exception-handler
  (lambda (e) 42)
  (lambda () (+ (raise-continuable 'need-a-number) 1)))   ;=> 43

(with-exception-handler
  (lambda (e) 42)
  (lambda () (+ (raise 'oops) 1)))                        ;=> error
```

To recover from a `raise` with `with-exception-handler`, the handler must
escape, usually by calling a continuation captured outside:

```scheme
(call/cc
  (lambda (k)
    (with-exception-handler
      (lambda (e) (k (list 'recovered e)))
      (lambda () (+ 1 (raise 'oops))))))   ;=> (recovered oops)
```

This is what `guard` does, except that `guard` also dispatches on clauses. In
general you should use `guard` to catch an exception and recover from it.
`with-exception-handler` is the right choice when the handler needs to run *at
the raise point*, for example to log with the full dynamic context, to supply a
value to `raise-continuable`, or to translate one condition into another before
it propagates.

## Error objects

Objects created by [[error]] satisfy [[error-object?]], and
[[error-object-message]] and [[error-object-irritants]] extract their parts.
Objects raised with `raise` that were not made by `error` (symbols, records,
lists) do not satisfy `error-object?`:

```scheme
(guard (e (#t (error-object? e))) (error "x" 1))   ;=> #t
(guard (e (#t (error-object? e))) (raise 'x))      ;=> #f
(guard (e (#t (error-object? e))) (raise (list 1))) ;=> #f
```

R7RS allows implementations to make other conditions (file errors, read errors,
their own type errors) satisfy `error-object?` too, and both Guile and chibi do
so.

[[file-error?]] and [[read-error?]] classify the two kinds of errors R7RS
requires implementations to signal:

```scheme
(guard (e ((read-error? e) 'bad-syntax))
  (read (open-input-string "(1 2")))   ;=> bad-syntax
```

```scheme skip=guile
(guard (e ((file-error? e) 'no-such-file))
  (open-input-file "/nonexistent/file"))   ;=> no-such-file
```

> **Portability:** Guile 3.0 raises an error object that does not satisfy
> `file-error?` when [[open-input-file]] fails. If the code must run on Guile,
> it should also catch the exception with `error-object?`.

## Cleanup

Scheme has no `finally` clause, so cleanup code goes in [[dynamic-wind]]. Its
*after* thunk runs whenever control leaves the body, including when an exception
unwinds through it to a `guard`.

```scheme
(define (call-with-resource open close proc)
  (let ((r #f))
    (dynamic-wind
      (lambda () (set! r (open)))
      (lambda () (proc r))
      (lambda () (close r)))))

(define log '())
(define (note x) (set! log (cons x log)))

(guard (e (#t (note (list 'caught e))))
  (call-with-resource
    (lambda () (note 'open) 'handle)
    (lambda (h) (note 'close))
    (lambda (h) (note 'use) (raise 'failed))))

(reverse log)   ;=> (open use close (caught failed))
```

The order of these steps matters. `guard` unwinds before running its clauses,
so `close` runs before the clause body. A `with-exception-handler` handler runs
before unwinding, so it sees the resource while it is still open:

```scheme
(let ((log '()))
  (define (note x) (set! log (cons x log)))
  (call/cc
    (lambda (k)
      (with-exception-handler
        (lambda (e) (note (list 'handler e)) (k #f))
        (lambda ()
          (dynamic-wind
            (lambda () (note 'open))
            (lambda () (raise 'failed))
            (lambda () (note 'close)))))))
  (reverse log))   ;=> (open (handler failed) close)
```

The *before* and *after* thunks run whenever a continuation re-enters or
escapes from the body, and exceptions are only one case of that (see
[[continuations#dynamic-wind|dynamic-wind in Continuations]]). For ports,
[[call-with-port]] closes the port when *proc* returns normally but leaves it
open when *proc* raises an exception. If the port must be closed on error, wrap
the call in `dynamic-wind` or `guard`.

## Re-raising

Inside a `guard` clause, `(raise e)` re-raises the same object to the next
handler out. This is useful when a clause needs to inspect an object before
deciding that it cannot handle it:

```scheme
(define (parse-port-number s)
  (guard (e ((and (error-object? e)
                  (equal? (error-object-message e) "bad port"))
             (raise e))                       ; not ours to handle here
            ((error-object? e) 'invalid))
    (let ((n (string->number s)))
      (cond ((not n) (error "not a number" s))
            ((not (< 0 n 65536)) (error "bad port" n))
            (else n)))))

(parse-port-number "8080")   ;=> 8080
(parse-port-number "http")   ;=> invalid
(parse-port-number "70000")  ;=> error
```

If you want to add context, raise a new object that carries the original:

```scheme
(define (load-config name)
  (guard (e (#t (raise (list 'config-error name e))))
    (raise 'parse-failure)))

(guard (e ((and (pair? e) (eq? (car e) 'config-error)) (cdr e)))
  (load-config "app.conf"))   ;=> ("app.conf" parse-failure)
```

## Defining your own conditions

R7RS-small has no condition hierarchy, and it does not provide a standard way
to create new error object types. Instead, you can define a record type for each
kind of condition a module raises and export its predicate and accessors:

```scheme
(define-record-type not-found
  (make-not-found resource)
  not-found?
  (resource not-found-resource))

(define-record-type http-error
  (make-http-error status body)
  http-error?
  (status http-error-status)
  (body   http-error-body))

(define (fetch path)
  (cond ((string=? path "/missing") (raise (make-not-found path)))
        ((string=? path "/broken")  (raise (make-http-error 500 "oops")))
        (else "content")))

(define (try path)
  (guard (e ((not-found? e)  (list 404 (not-found-resource e)))
            ((http-error? e) (list (http-error-status e))))
    (fetch path)))

(try "/index")    ;=> "content"
(try "/missing")  ;=> (404 "/missing")
(try "/broken")   ;=> (500)
```

A record raised this way does not satisfy [[error-object?]], so a generic
top-level handler that prints `error-object-message` will not describe it.
When that matters, you can raise an error object instead and put a tag in the
irritants:

```scheme
(define (fetch* path)
  (error "not found" 'not-found path))

(guard (e ((and (error-object? e)
                (pair? (error-object-irritants e))
                (eq? (car (error-object-irritants e)) 'not-found))
           (cadr (error-object-irritants e))))
  (fetch* "/missing"))   ;=> "/missing"
```

Records give you precise predicates, while tagged error objects work with code
that only knows about `error-object?`. Libraries usually choose records.

## Warnings with raise-continuable

[[raise-continuable]] lets a handler decide how to proceed and return a value
to the raise point. That makes it the natural mechanism for warnings and
restartable conditions, where library code reports a problem and asks what to
do, and the caller's handler supplies the answer.

```scheme
(define (parse-numbers strings)
  (map (lambda (s)
         (or (string->number s)
             (raise-continuable (list 'bad-number s))))
       strings))

(with-exception-handler
  (lambda (e) 0)                         ; substitute 0 for bad input
  (lambda () (parse-numbers '("1" "x" "3"))))   ;=> (1 0 3)

(guard (e (#t (list 'rejected (cadr e))))  ; or treat bad input as fatal
  (parse-numbers '("1" "x" "3")))              ;=> (rejected "x")
```

The handler can also log the warning and return:

```scheme cont
(let ((warnings '()))
  (let ((result
         (with-exception-handler
           (lambda (e) (set! warnings (cons e warnings)) 0)
           (lambda () (parse-numbers '("1" "x" "y"))))))
    (list result (reverse warnings))))
;=> ((1 0 0) ((bad-number "x") (bad-number "y")))
```

With no handler installed, `raise-continuable` reaches the implementation's
default handler, which treats it as an uncaught exception. Library code that
uses it for warnings must document what the handler is expected to return.
