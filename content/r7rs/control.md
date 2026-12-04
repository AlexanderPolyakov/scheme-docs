---
title: Procedures and Control
summary: procedure?, apply, map, for-each, first-class continuations, multiple values and dynamic-wind.
group: Control
order: 1
lib: (scheme base)
spec: [R7RS §6.10](https://small.r7rs.org/attachment/r7rs.pdf)
---

Procedures are first-class values. Applying one with a computed argument list,
mapping it over lists, capturing the current continuation as a procedure, and
returning several values at once are all ordinary procedure calls in Scheme
rather than special syntax.

```scheme
(apply + 1 2 '(3 4))                          ;=> 10
(map * '(1 2 3) '(4 5 6))                     ;=> (4 10 18)
(call/cc (lambda (k) (+ 1 (k 42))))           ;=> 42
(call-with-values (lambda () (values 1 2)) +) ;=> 3
```

## Continuations

The *continuation* of an expression is the rest of the computation that is
waiting for its value. [[call-with-current-continuation]] captures the current
continuation as a procedure, and calling that procedure abandons the current
continuation and delivers its arguments to the captured one. Continuations have
unlimited extent, which means you can call one after the `call/cc` that created
it has returned. Doing so re-enters that computation.

[[dynamic-wind]] attaches entry and exit actions to a dynamic extent. The actions
run on every transfer of control into or out of the extent, including transfers
made by calling a continuation.

The [[continuations:]] guide covers escapes, generators, coroutines and how
continuations interact with exceptions and parameters.

## Multiple values

A continuation can accept more than one value. [[values]] delivers zero or more
values to its continuation, and [[call-with-values]] creates a continuation that
accepts them. Most continuations accept exactly one value, and the effect of passing
zero or several values to one of those is unspecified. In most code,
[[definitions:let-values]], [[definitions:define-values]] or [[srfi-8:receive]]
are easier to read than a direct call to `call-with-values`.

## Procedures

@proc procedure?
(procedure? obj) → boolean

Returns `#t` if *obj* is a procedure.

Continuations and parameter objects are procedures, but records, symbols and
quoted `lambda` expressions are not.

```scheme
(procedure? car)                    ;=> #t
(procedure? (lambda (x) (* x x)))   ;=> #t
(procedure? 'car)                   ;=> #f
(procedure? '(lambda (x) (* x x)))  ;=> #f
(call/cc procedure?)                ;=> #t
(procedure? (make-parameter 1))     ;=> #t
```

@proc apply
(apply proc arg1 ... args) → obj

Calls *proc* with the elements of `(append (list arg1 ...) args)` as its arguments.

Only the last argument is spread into separate arguments, and any arguments
before it are passed as they are.
It is an error if *args* is not a proper list. The call to *proc* is in tail
position.

```scheme
(apply + (list 3 4))         ;=> 7
(apply + 1 2 '(3 4))         ;=> 10
(apply list 1 '((2 3)))      ;=> (1 (2 3))
(apply + '())                ;=> 0
(apply max '())              ;=> error
(apply + 1 2)                ;=> error
```

`apply` is often combined with variadic procedures, as in this definition of
`compose`:

```scheme
(define compose
  (lambda (f g)
    (lambda args
      (f (apply g args)))))
((compose sqrt *) 12 75)     ;=> 30
```

see: call-with-values

## Mapping

@proc map
(map proc list1 list2 ...) → list

Returns a newly allocated list of the results of applying *proc* element-wise to the *list*s.

*proc* takes as many arguments as there are lists. If the lists differ in length,
`map` stops at the end of the shortest. The lists may be circular, but it is an
error if all of them are.

The dynamic order in which *proc* is applied to the elements is unspecified, so
if side effects must happen in order, use [[for-each]] instead. If a continuation captured during a `map`
is re-entered, results returned earlier are not mutated.

```scheme
(map cadr '((a b) (d e) (g h)))          ;=> (b e h)
(map (lambda (n) (expt n n)) '(1 2 3 4)) ;=> (1 4 27 256)
(map + '(1 2 3) '(10 20 30))             ;=> (11 22 33)
(map + '(1 2 3) '(10 20))                ;=> (11 22)
(map car '())                            ;=> ()
```

```scheme
(let ((count 0))
  (map (lambda (ignored)
         (set! count (+ count 1))
         count)
       '(a b)))                          ; unspecified: (1 2) or (2 1)
```

> **Note:** In R5RS, lists of unequal length are an error. [[srfi-1:map]] also
> stops at the shortest list.

see: vector-map, string-map, for-each

@proc for-each
(for-each proc list1 list2 ...) → unspecified

Applies *proc* element-wise to the *list*s, from first element to last, for its side effects.

`for-each` stops at the end of the shortest list. The lists may be circular, but
it is an error if all of them are. The return value is unspecified.

```scheme
(let ((v (make-vector 5)))
  (for-each (lambda (i) (vector-set! v i (* i i)))
            '(0 1 2 3 4))
  v)                          ;=> #(0 1 4 9 16)
```

```scheme
(let ((acc '()))
  (for-each (lambda (x y) (set! acc (cons (list x y) acc)))
            '(1 2 3) '(a b))
  (reverse acc))              ;=> ((1 a) (2 b))
```

see: vector-for-each, string-for-each, map

## Continuations

@proc call-with-current-continuation
(call-with-current-continuation proc) → obj
(call/cc proc) → obj
alias: call/cc

Calls *proc* with the current continuation, packaged as a procedure.

*proc* takes one argument, the *escape procedure*. If *proc* returns normally,
its values are the values of the `call/cc` call. If the escape procedure is
called with arguments *obj* ..., control continues as if the original `call/cc`
had returned *obj* ..., abandoning whatever continuation was in effect at the time
of the call. The escape procedure can be called any number of times, before or
after *proc* returns.

Transfers into or out of a [[dynamic-wind]] extent run its *before* and *after*
thunks. The escape procedure accepts as many values as the continuation of the
original `call/cc` expects. That is usually one value, but a continuation created
by [[call-with-values]] or `let-values` accepts any number.

### Escaping

The most common use of `call/cc` is a non-local exit from a loop or a deep
recursion:

```scheme
(call/cc
  (lambda (return)
    (for-each (lambda (x)
                (if (negative? x) (return x)))
              '(54 0 37 -3 245 19))
    #t))                       ;=> -3
```

```scheme
(define (list-length obj)
  (call/cc
    (lambda (return)
      (let loop ((obj obj))
        (cond ((null? obj) 0)
              ((pair? obj) (+ (loop (cdr obj)) 1))
              (else (return #f)))))))
(list-length '(1 2 3 4))       ;=> 4
(list-length '(a b . c))       ;=> #f
```

For error handling, use [[exceptions:guard]] instead, because it also restores
the exception handler stack.

### Re-entry

Calling a continuation after its `call/cc` has returned runs the rest of that
computation again. Variables keep their current values, because only the
control state is restored.

```scheme
(let ((k #f) (n 0))
  (call/cc (lambda (c) (set! k c)))
  (set! n (+ n 1))
  (if (< n 3) (k 'again))
  n)                           ;=> 3
```

### Generators

You can turn a traversal into a generator with two continuations, one for the
consumer and one for the suspended producer. Each call to the generator records
where to return to and then resumes the producer where it stopped:

```scheme
(define (make-generator lst)
  (define return #f)
  (define resume
    (lambda (ignored)
      (for-each (lambda (x)
                  (call/cc (lambda (here)
                             (set! resume here)
                             (return x))))
                lst)
      (return 'done)))
  (lambda ()
    (call/cc (lambda (caller)
               (set! return caller)
               (resume #f)))))

(define next (make-generator '(a b)))
(next)                         ;=> a
(next)                         ;=> b
(next)                         ;=> done
(next)                         ;=> done
```

In real programs, the generators in [[srfi-158:]] are a better choice.

### Cost

Depending on the implementation, capturing a continuation may copy the stack, so
in inner loops it is better to exit with a named `let` or an exception.

see: dynamic-wind, values, exceptions:guard

@proc dynamic-wind
(dynamic-wind before thunk after) → obj

Calls *thunk* and returns its values, calling *before* on every entry to and *after* on every exit from its dynamic extent.

*before*, *thunk* and *after* are procedures of no arguments. *before* is called
when control enters the extent of *thunk*, either by the normal call or by
invoking a continuation captured inside it. *after* is called when control leaves
the extent, either by normal return or by invoking a continuation captured
outside it. The values of *before* and *after* are ignored.

*before* and *after* run in the dynamic environment of the `dynamic-wind` call
rather than that of *thunk*. When nested extents are exited or entered, the *after* thunks
run innermost first and the *before* thunks outermost first. The effect of
entering or leaving the extent of a *before* or *after* call with a continuation
is unspecified.

```scheme
(let ((path '())
      (c #f))
  (let ((add (lambda (s) (set! path (cons s path)))))
    (dynamic-wind
      (lambda () (add 'connect))
      (lambda ()
        (add (call/cc (lambda (c0) (set! c c0) 'talk1))))
      (lambda () (add 'disconnect)))
    (if (< (length path) 4)
        (c 'talk2)
        (reverse path))))
;=> (connect talk1 disconnect connect talk2 disconnect)
```

When a continuation escapes from the extent, *after* runs before control reaches
the target:

```scheme
(let ((log '()))
  (call/cc
    (lambda (k)
      (dynamic-wind
        (lambda () (set! log (cons 'in log)))
        (lambda () (k 'escaped) (set! log (cons 'unreached log)))
        (lambda () (set! log (cons 'out log))))))
  (reverse log))               ;=> (in out)
```

A [[exceptions:guard]] clause runs after the extent has been exited:

```scheme
(let ((log '()))
  (guard (e (#t (reverse (cons 'handled log))))
    (dynamic-wind
      (lambda () (set! log (cons 'before log)))
      (lambda () (raise 'boom))
      (lambda () (set! log (cons 'after log))))))  ;=> (before after handled)
```

`dynamic-wind` differs from `try`/`finally` in other languages, because *after*
also runs when a continuation leaves the extent temporarily, and *before* runs
again on re-entry. A handler
installed with [[exceptions:with-exception-handler]] runs inside the extent of
the [[exceptions:raise]], so *after* has not run yet when it is called.
[[system:exit]] runs all outstanding *after* thunks, but [[system:emergency-exit]]
does not.

see: call-with-current-continuation, parameters:parameterize

## Multiple values

@proc values
(values obj ...) → obj ...

Delivers all of its arguments to its continuation.

`(values x)` is equivalent to `x`, and `(values)` delivers zero values. Passing
anything other than exactly one value to a continuation that was not created by
[[call-with-values]], `let-values`, `let*-values`, `define-values` or
[[srfi-8:receive]] is unspecified. Such continuations include argument
positions, `if` tests and the bodies of `let`.

```scheme
(call-with-values (lambda () (values 1 2)) list)  ;=> (1 2)
(call-with-values (lambda () (values)) list)      ;=> ()
(values 'a)                                       ;=> a
(let-values (((q r) (floor/ 7 2))) (list q r))    ;=> (3 1)
```

```scheme no-test
(+ 1 (values 2 3))    ; unspecified: Guile returns 3, chibi-scheme raises
```

Multiple values are not a data structure, so they cannot be stored in a variable
or a list until they have been received.

see: call-with-values, definitions:define-values

@proc call-with-values
(call-with-values producer consumer) → obj

Calls *producer* with no arguments, then calls *consumer* with the values it returned as arguments.

The continuation of the call to *consumer* is the continuation of the
`call-with-values` call, so *consumer* is called in tail position. *consumer*
must accept the number of values that *producer* delivers.

```scheme
(call-with-values (lambda () (values 4 5))
                  (lambda (a b) b))           ;=> 5
(call-with-values * -)                        ;=> -1
(call-with-values (lambda () 7) list)         ;=> (7)
(call-with-values (lambda () (values)) list)  ;=> ()
(call-with-values (lambda () (values 1 2))
                  (lambda (a) a))             ;=> error
```

`(call-with-values * -)` calls `(*)`, which returns 1, then `(- 1)`.

see: values, apply, definitions:let-values
