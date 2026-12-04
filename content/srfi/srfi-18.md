---
title: "SRFI 18: Multithreading"
summary: Threads, mutexes, condition variables, absolute timeouts and thread-related exceptions.
group: Concurrency & time
order: 1
lib: (srfi 18)
spec: [SRFI 18](https://srfi.schemers.org/srfi-18/srfi-18.html)
imports: (srfi 18)
---

SRFI 18 defines preemptive threads with shared memory, modelled on POSIX
threads. It provides threads, mutexes, condition variables, a time type for
absolute timeouts, and exception objects for the failures that only concurrency
produces. The SRFI is final. R7RS-small has no threads, so nothing in this SRFI
overlaps with it except `raise` and `with-exception-handler`, which SRFI 18 also
exports.

Guile and Chibi both provide `(srfi 18)`. Guile maps SRFI 18 threads onto OS
threads. Chibi runs green threads inside one OS thread and the VM switches
between them. Chibi must be built with thread support, which is the default.

```scheme
(define t (make-thread (lambda () (* 6 7))))
(thread-start! t)
(thread-join! t)                       ;=> 42
```

## Threads and their states

A thread is *new* after [[make-thread]] and *runnable* after [[thread-start!]].
It is *blocked* while it waits on a mutex, condition variable, join or sleep, and
it is *terminated* when its thunk returns, when it raises an uncaught exception,
or when another thread calls [[thread-terminate!]]. The result of the thunk, or
the exception that ended it, is kept for [[thread-join!]]. The program's initial
thread is called the *primordial thread*, and when it exits the program ends,
whatever the other threads are doing.

Every thread, mutex and condition variable has a *name*, which can be any object
and is meant for debugging, and a *specific* field, which can hold any object
for the application's own use.

## Timeouts

Blocking procedures take an optional *timeout*, which can be one of the
following:

- `#f`, which means wait forever.
- A time object, which is an absolute point in time.
- A real number of seconds relative to now.

When the timeout expires, the procedure returns a *timeout-val* if one was
given, returns `#f`, or raises a join-timeout exception. Each entry states which
of these it does.

## Failure reporting

Runtime failures specific to threads are reported by raising objects that satisfy
[[join-timeout-exception?]], [[abandoned-mutex-exception?]],
[[terminated-thread-exception?]] or [[uncaught-exception?]]. An exception that
escapes a thread's thunk does not reach any other thread directly. Instead it
terminates that thread and is re-raised, wrapped, in any thread that joins it.

> **Portability:** Chibi's `(srfi 18)` implements the three exception predicates
> other than [[join-timeout-exception?]] as procedures that always return `#f`.
> [[thread-join!]] re-raises the original exception instead of wrapping it, and
> abandoned mutexes are not detected. Examples showing those cases are skipped for Chibi.

## Threads

@proc current-thread
(current-thread) → thread

Returns the thread that is executing the call.

In the primordial thread this returns the primordial thread, which was never passed
to [[make-thread]].

```scheme
(thread? (current-thread))             ;=> #t
(define t (make-thread (lambda () (current-thread))))
(thread-start! t)
(eq? (thread-join! t) t)               ;=> #t
```

@proc thread?
(thread? obj) → boolean

Returns `#t` if *obj* is a thread.

```scheme
(thread? (current-thread))             ;=> #t
(thread? (make-thread (lambda () 1)))  ;=> #t
(thread? (make-mutex))                 ;=> #f
```

@proc make-thread
(make-thread thunk) → thread
(make-thread thunk name) → thread

Returns a new thread that will call *thunk* when started.

The thread is in the new state and does not run until [[thread-start!]]. It inherits
the creating thread's dynamic environment (parameter bindings and exception handler)
as it is at the time of the call. *name* defaults to an unspecified value.

```scheme
(define t (make-thread (lambda () 'done) 'worker))
(thread-name t)                        ;=> worker
(thread-join! (thread-start! t))       ;=> done
```

Parameter bindings in effect when the thread is created are visible to it:

```scheme skip=chibi
(define p (make-parameter 1))
(define t (parameterize ((p 2)) (make-thread (lambda () (p)))))
(thread-join! (thread-start! t))       ;=> 2
```

> **Portability:** Chibi threads start with the parameter bindings of the
> primordial thread rather than those of the creator, so the example above
> returns `1` there. Portable code should pass values to the thread through its
> closure instead.

@proc thread-name
(thread-name thread) → obj

Returns the name of *thread*.

```scheme
(thread-name (make-thread (lambda () #f) 'io))       ;=> io
(thread-name (make-thread (lambda () #f) "reader"))  ;=> "reader"
```

@proc thread-specific
(thread-specific thread) → obj

Returns the contents of the specific field of *thread*.

The initial value is unspecified.

```scheme
(define t (make-thread (lambda () (thread-specific (current-thread)))))
(thread-specific-set! t '(request 17))
(thread-join! (thread-start! t))       ;=> (request 17)
```

see: thread-specific-set!

@proc thread-specific-set!
(thread-specific-set! thread obj) → unspecified

Stores *obj* in the specific field of *thread*.

```scheme
(define t (make-thread (lambda () #f)))
(thread-specific-set! t 'tag)
(thread-specific t)                    ;=> tag
```

@proc thread-start!
(thread-start! thread) → thread

Makes *thread* runnable and returns it.

It is an error if *thread* is not new, because a thread can be started only once. Returning the
thread allows `(thread-start! (make-thread thunk))` as one expression. Whether the
new thread runs before `thread-start!` returns is unspecified.

```scheme
(define t (thread-start! (make-thread (lambda () (+ 1 2)))))
(thread? t)                            ;=> #t
(thread-join! t)                       ;=> 3
```

@proc thread-yield!
(thread-yield!) → unspecified

Lets other runnable threads run before the current one continues.

The scheduler decides which thread runs next. Under Chibi's green threads this is
the usual way for a busy loop to let other threads run, and under Guile it calls
the OS scheduler.

```scheme
(define t (thread-start! (make-thread (lambda () 'ran))))
(thread-yield!)
(thread-join! t)                       ;=> ran
```

@proc thread-sleep!
(thread-sleep! timeout) → unspecified

Blocks the current thread until *timeout* is reached.

*timeout* is either a time object, which is absolute, or a real number of
seconds, which is relative. If the time is in the past or the number is not
positive, `thread-sleep!` returns at once. It is an error for *timeout* to be `#f`.

```scheme
(thread-sleep! 0.01)
(thread-sleep! 0)
(thread-sleep! (current-time))
```

@proc thread-terminate!
(thread-terminate! thread) → unspecified

Terminates *thread* abnormally.

The thread's thunk does not return and `dynamic-wind` *after* thunks are not run.
Any mutexes it holds become abandoned, and joining it later raises a
terminated-thread exception. If *thread* is the current thread,
`thread-terminate!` does not return. A cooperative stop flag is usually a better
choice, because termination can leave shared data half-updated.

```scheme skip=chibi
(define m (make-mutex))
(mutex-lock! m)
(define t (thread-start! (make-thread (lambda () (mutex-lock! m)))))
(thread-terminate! t)
(guard (e ((terminated-thread-exception? e) 'terminated))
  (thread-join! t))                    ;=> terminated
```

@proc thread-join!
(thread-join! thread) → obj
(thread-join! thread timeout) → obj
(thread-join! thread timeout timeout-val) → obj

Waits for *thread* to terminate and returns the result of its thunk.

If *timeout* expires first, `thread-join!` returns *timeout-val* when it is
given and otherwise raises a join-timeout exception. If the thread ended with an
uncaught exception, it raises an uncaught-exception object whose
[[uncaught-exception-reason]] is the original object. If the thread was
terminated with [[thread-terminate!]], it raises a terminated-thread exception. A thread may be joined any number of times.

```scheme
(define t (thread-start! (make-thread (lambda () (list 1 2)))))
(thread-join! t)                       ;=> (1 2)
(thread-join! t)                       ;=> (1 2)
```

The following example shows a timeout with and without *timeout-val*:

```scheme
(define m (make-mutex))
(mutex-lock! m)
(define t (thread-start! (make-thread (lambda () (mutex-lock! m) 'got-it))))
(thread-join! t 0.01 'still-running)   ;=> still-running
(guard (e ((join-timeout-exception? e) 'timeout))
  (thread-join! t 0.01))               ;=> timeout
(mutex-unlock! m)
(thread-join! t)                       ;=> got-it
```

An exception raised inside the thread reaches the joining thread in wrapped form:

```scheme skip=chibi
(define t (thread-start! (make-thread (lambda () (raise 'disk-full)))))
(guard (e ((uncaught-exception? e) (uncaught-exception-reason e)))
  (thread-join! t))                    ;=> disk-full
```

## Mutexes

A mutex is either unlocked or locked, and a locked mutex may be owned by a thread
or by no thread. Mutexes are not recursive, so locking a mutex that the current
thread already owns blocks forever. A mutex owned by a thread that terminates
becomes *abandoned*, and the next [[mutex-lock!]] acquires it and raises an
abandoned-mutex exception.

@proc make-mutex
(make-mutex) → mutex
(make-mutex name) → mutex

Returns a new unlocked mutex.

```scheme
(define m (make-mutex 'table-lock))
(mutex? m)                             ;=> #t
(mutex-name m)                         ;=> table-lock
(mutex-state m)                        ;=> not-abandoned
```

@proc mutex?
(mutex? obj) → boolean

Returns `#t` if *obj* is a mutex.

```scheme
(mutex? (make-mutex))                  ;=> #t
(mutex? (make-condition-variable))     ;=> #f
```

@proc mutex-name
(mutex-name mutex) → obj

Returns the name of *mutex*.

```scheme
(mutex-name (make-mutex 'm1))          ;=> m1
```

@proc mutex-specific
(mutex-specific mutex) → obj
(mutex-specific-set! mutex obj) → unspecified
alias: mutex-specific-set!

Gets or sets the specific field of *mutex*.

The initial value is unspecified. The field is often used to hold the data the mutex protects.

```scheme
(define m (make-mutex))
(mutex-specific-set! m (list 0))
(mutex-specific m)                     ;=> (0)
```

@proc mutex-state
(mutex-state mutex) → thread or symbol

Returns the state of *mutex*.

| Result | Meaning |
|---|---|
| a thread *T* | locked and owned by *T* |
| `not-owned` | locked, owned by no thread |
| `abandoned` | unlocked, and its owner terminated while holding it |
| `not-abandoned` | unlocked |

```scheme
(define m (make-mutex))
(mutex-state m)                        ;=> not-abandoned
(mutex-lock! m)
(eq? (mutex-state m) (current-thread)) ;=> #t
(mutex-unlock! m)
(mutex-lock! m #f #f)
(mutex-state m)                        ;=> not-owned
```

```scheme skip=guile
(define m (make-mutex))
(mutex-lock! m #f #f)
(mutex-unlock! m)
(mutex-state m)                        ;=> not-abandoned
```

> **Portability:** Guile's `mutex-unlock!` does nothing when the mutex is locked
> but not owned (locked with *thread* `#f`), so such a mutex can never be released.
> Guile also leaves the mutex locked and `not-owned` after a wait on a condition
> variable times out.

```scheme skip=chibi
(define m (make-mutex))
(thread-join! (thread-start! (make-thread (lambda () (mutex-lock! m)))))
(mutex-state m)                        ;=> abandoned
```

@proc mutex-lock!
(mutex-lock! mutex) → boolean
(mutex-lock! mutex timeout) → boolean
(mutex-lock! mutex timeout thread) → boolean

Locks *mutex*, blocking until it is available or *timeout* expires.

Returns `#t` once the mutex is locked and `#f` on timeout. The new owner is
*thread*, which defaults to the current thread. With *thread* `#f`, the mutex is
locked but not owned, which makes it usable as a binary semaphore that any
thread may unlock. If the mutex was abandoned, `mutex-lock!` acquires it and
raises an abandoned-mutex exception, and the caller then owns the mutex.

```scheme
(define m (make-mutex))
(mutex-lock! m)                        ;=> #t
(define t (thread-start! (make-thread (lambda () (mutex-lock! m 0.01)))))
(thread-join! t)                       ;=> #f
(mutex-unlock! m)
```

```scheme skip=chibi
(define m (make-mutex))
(thread-join! (thread-start! (make-thread (lambda () (mutex-lock! m)))))
(guard (e ((abandoned-mutex-exception? e) 'abandoned))
  (mutex-lock! m))                     ;=> abandoned
```

@proc mutex-unlock!
(mutex-unlock! mutex) → boolean
(mutex-unlock! mutex condvar) → boolean
(mutex-unlock! mutex condvar timeout) → boolean

Unlocks *mutex* and, if *condvar* is given, blocks the current thread on *condvar*.

With *condvar*, the unlock and the wait happen atomically, and the result is `#f`
if *timeout* expired and `#t` otherwise. The mutex is not re-locked when the wait
ends, so the waiter must call [[mutex-lock!]] again and re-check its condition.
This is necessary because wakeups can be spurious and another thread may run
first.

```scheme
(define m (make-mutex))
(define cv (make-condition-variable))
(mutex-lock! m)
(mutex-unlock! m cv 0.01)              ;=> #f
```

After the timeout the mutex is unlocked:

```scheme skip=guile
(define m (make-mutex))
(define cv (make-condition-variable))
(mutex-lock! m)
(mutex-unlock! m cv 0.01)
(mutex-state m)                        ;=> not-abandoned
```

The standard wait loop looks like this:

```scheme
(define m (make-mutex))
(define cv (make-condition-variable))
(define queue '())
(define consumer
  (make-thread
   (lambda ()
     (let loop ()
       (mutex-lock! m)
       (if (null? queue)
           (begin (mutex-unlock! m cv) (loop))
           (let ((item (car queue)))
             (set! queue (cdr queue))
             (mutex-unlock! m)
             item))))))
(thread-start! consumer)
(mutex-lock! m)
(set! queue (list 'job-1))
(condition-variable-signal! cv)
(mutex-unlock! m)
(thread-join! consumer)                ;=> job-1
```

## Condition variables

A condition variable is a set of blocked threads. Threads join it through
[[mutex-unlock!]] with a *condvar* argument and leave it when signalled or when their
timeout expires. To avoid lost wakeups, signal while holding the associated
mutex.

@proc make-condition-variable
(make-condition-variable) → condition-variable
(make-condition-variable name) → condition-variable

Returns a new condition variable with no waiting threads.

```scheme
(define cv (make-condition-variable 'not-empty))
(condition-variable? cv)               ;=> #t
(condition-variable-name cv)           ;=> not-empty
```

@proc condition-variable?
(condition-variable? obj) → boolean

Returns `#t` if *obj* is a condition variable.

```scheme
(condition-variable? (make-condition-variable))  ;=> #t
(condition-variable? (make-mutex))               ;=> #f
```

@proc condition-variable-name
(condition-variable-name condition-variable) → obj

Returns the name of *condition-variable*.

```scheme
(condition-variable-name (make-condition-variable 'ready))  ;=> ready
```

@proc condition-variable-specific
(condition-variable-specific condition-variable) → obj
(condition-variable-specific-set! condition-variable obj) → unspecified
alias: condition-variable-specific-set!

Gets or sets the specific field of *condition-variable*.

The initial value is unspecified.

```scheme
(define cv (make-condition-variable))
(condition-variable-specific-set! cv 'payload)
(condition-variable-specific cv)       ;=> payload
```

@proc condition-variable-signal!
(condition-variable-signal! condition-variable) → unspecified

Unblocks one thread waiting on *condition-variable*, if there is one.

Which thread is chosen is unspecified. Signalling with no waiters does nothing,
because the signal is not remembered. [[mutex-unlock!]] shows the wait loop.

```scheme
(condition-variable-signal! (make-condition-variable))
```

see: condition-variable-broadcast!

@proc condition-variable-broadcast!
(condition-variable-broadcast! condition-variable) → unspecified

Unblocks every thread waiting on *condition-variable*.

```scheme
(define m (make-mutex))
(define cv (make-condition-variable))
(define open? #f)
(define (waiter id)
  (make-thread
   (lambda ()
     (let loop ()
       (mutex-lock! m)
       (if open?
           (begin (mutex-unlock! m) id)
           (begin (mutex-unlock! m cv) (loop)))))))
(define ts (map (lambda (id) (thread-start! (waiter id))) '(a b c)))
(mutex-lock! m)
(set! open? #t)
(condition-variable-broadcast! cv)
(mutex-unlock! m)
(map thread-join! ts)                  ;=> (a b c)
```

## Time

SRFI 18 time objects represent absolute points in time and serve as timeouts. They are
unrelated to the time objects of [[srfi-19:]], and Guile's `(srfi 18)` and
`(srfi 19)` both export a `current-time` with different meanings.

> **Portability:** Chibi's SRFI 18 time objects have one-second resolution.
> [[seconds->time]] rounds to the nearest second and [[time->seconds]] returns
> an exact integer, while Guile returns exact rationals. Where sub-second
> precision matters, use relative timeouts given as numbers.

@proc current-time
(current-time) → time

Returns a time object for the current time.

```scheme
(time? (current-time))                 ;=> #t
(real? (time->seconds (current-time))) ;=> #t
```

@proc time?
(time? obj) → boolean

Returns `#t` if *obj* is an SRFI 18 time object.

```scheme
(time? (current-time))                 ;=> #t
(time? 10)                             ;=> #f
```

@proc time->seconds
(time->seconds time) → x

Returns *time* as seconds since an implementation-defined epoch.

```scheme
(time->seconds (seconds->time 1000))   ;=> 1000
```

@proc seconds->time
(seconds->time x) → time

Returns a time object for *x* seconds since the epoch used by [[time->seconds]].

Adding seconds to the current time builds an absolute deadline that several
calls can share:

```scheme
(define deadline (seconds->time (+ (time->seconds (current-time)) 0.05)))
(define m (make-mutex))
(mutex-lock! m deadline)               ;=> #t
(time? deadline)                       ;=> #t
```

## Exceptions

@proc current-exception-handler
(current-exception-handler) → proc

Returns the current exception handler.

```scheme
(procedure? (current-exception-handler))  ;=> #t
```

@proc with-exception-handler
(with-exception-handler handler thunk) → obj

Calls *thunk* with *handler* installed as the current exception handler.

This is the same binding as R7RS [[exceptions:with-exception-handler]] in both implementations.

```scheme
(with-exception-handler
  (lambda (e) 0)
  (lambda () (+ 1 (raise-continuable 'oops))))  ;=> 1
```

@proc raise
(raise obj) → does not return

Calls the current exception handler with *obj*.

SRFI 18 does not specify what happens if the handler returns.

> **Portability:** Guile's `(srfi 18)` exports `raise-continuable` under the name
> `raise`, so importing it replaces the R7RS `raise` and a returning handler's value
> becomes the value of the `raise` call. Chibi exports the R7RS `raise`, where a
> returning handler is an error. Portable code should use [[guard]] or call
> `raise-continuable` explicitly.

```scheme
(guard (e ((symbol? e) (list 'caught e)))
  (raise 'boom))                       ;=> (caught boom)
```

@proc join-timeout-exception?
(join-timeout-exception? obj) → boolean

Returns `#t` if *obj* is the exception raised when [[thread-join!]] times out without a *timeout-val*.

```scheme
(define m (make-mutex))
(mutex-lock! m)
(define t (thread-start! (make-thread (lambda () (mutex-lock! m)))))
(guard (e ((join-timeout-exception? e) 'timeout))
  (thread-join! t 0))                  ;=> timeout
(mutex-unlock! m)
(join-timeout-exception? 'x)           ;=> #f
```

@proc abandoned-mutex-exception?
(abandoned-mutex-exception? obj) → boolean

Returns `#t` if *obj* is the exception raised when [[mutex-lock!]] acquires an abandoned mutex.

```scheme skip=chibi
(define m (make-mutex))
(thread-join! (thread-start! (make-thread (lambda () (mutex-lock! m)))))
(guard (e (#t (abandoned-mutex-exception? e)))
  (mutex-lock! m))                     ;=> #t
```

@proc terminated-thread-exception?
(terminated-thread-exception? obj) → boolean

Returns `#t` if *obj* is the exception raised when joining a thread ended by [[thread-terminate!]].

```scheme skip=chibi
(define t (make-thread (lambda () (thread-sleep! 10))))
(thread-start! t)
(thread-terminate! t)
(guard (e (#t (terminated-thread-exception? e)))
  (thread-join! t))                    ;=> #t
```

@proc uncaught-exception?
(uncaught-exception? obj) → boolean

Returns `#t` if *obj* is the exception raised when joining a thread that ended with an uncaught exception.

```scheme skip=chibi
(define t (thread-start! (make-thread (lambda () (error "bad input" 7)))))
(guard (e ((uncaught-exception? e)
           (error-object-message (uncaught-exception-reason e))))
  (thread-join! t))                    ;=> "bad input"
```

see: uncaught-exception-reason

@proc uncaught-exception-reason
(uncaught-exception-reason exc) → obj

Returns the object that the joined thread raised and did not handle.

*exc* must satisfy [[uncaught-exception?]].

```scheme skip=chibi
(define t (thread-start! (make-thread (lambda () (raise '(code 503))))))
(guard (e ((uncaught-exception? e) (uncaught-exception-reason e)))
  (thread-join! t))                    ;=> (code 503)
```
