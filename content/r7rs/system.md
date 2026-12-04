---
title: Process and Time
summary: Command-line arguments, environment variables, exiting, wall-clock time and jiffies.
group: System
order: 2
lib: (scheme process-context)
spec: [R7RS §6.14](https://small.r7rs.org/attachment/r7rs.pdf)
---

The process context procedures are in `(scheme process-context)` and the clocks are
in `(scheme time)`. All of them describe the host process, so results depend on how the
program was started.

## Two clocks

R7RS provides two clocks. [[current-second]] returns wall-clock time as an inexact
number of seconds since the epoch, which makes it suitable for timestamps.
[[current-jiffy]] returns a monotonic-style counter in implementation-defined units
([[jiffies-per-second]]), counted from an arbitrary origin that stays fixed for the
run. You should use jiffies to measure intervals, and the difference between two
jiffy values is exact.

```scheme
(define start (current-jiffy))
(define elapsed (- (current-jiffy) start))
(exact? elapsed)                      ;=> #t
(>= elapsed 0)                        ;=> #t
(/ elapsed (jiffies-per-second))      ; elapsed seconds, as an exact rational
```

For calendar dates, time zones and formatting see [[srfi-19:]].

## Exiting and dynamic-wind

[[exit]] runs the after thunks of every active [[dynamic-wind]] before it
terminates the program, so cleanup code still runs. [[emergency-exit]] terminates
immediately without running them.

```scheme no-test
(dynamic-wind
  (lambda () #f)
  (lambda () (exit 3))
  (lambda () (display "cleanup\n")))  ; prints "cleanup", then exit status 3
```

## Command line and environment

@proc command-line
(command-line) → list

Returns the command line passed to the process as a list of strings.

The first string is the command name, and whether it is a program path, a script
name or something else is implementation-dependent. The remaining strings are the
arguments, passed through unprocessed. It is an error to mutate the list or its strings.

```scheme
(list? (command-line))                ;=> #t
(string? (car (command-line)))        ;=> #t
```

```scheme no-test
;; $ guile --r7rs prog.scm -v input.txt
(command-line)                        ; ("prog.scm" "-v" "input.txt")
```

For option parsing see [[srfi-37:]].

@proc get-environment-variable
(get-environment-variable name) → string or #f

Returns the value of the environment variable *name*, or `#f` if it is not set.

*name* is a string, and whether names are case-sensitive depends on the operating
system. It is an error to mutate the returned string.

```scheme
(get-environment-variable "SCHEME_DOCS_UNSET_VAR")  ;=> #f
(string? (get-environment-variable "PATH"))         ;=> #t
```

```scheme no-test
(or (get-environment-variable "EDITOR") "vi")       ; "vi" when EDITOR is unset
```

see: get-environment-variables

@proc get-environment-variables
(get-environment-variables) → alist

Returns all environment variables as an association list of name and value strings.

Each element is `(name . value)`. The order is unspecified. It is an error to mutate
the list or its strings. R7RS provides no procedure to set environment variables.

```scheme
(define env (get-environment-variables))
(string? (car (car env)))             ;=> #t
(string? (cdr (car env)))             ;=> #t
(string? (cdr (assoc "PATH" env)))    ;=> #t
```

see: get-environment-variable

## Exiting

@proc exit
(exit) → does not return
(exit obj) → does not return

Runs all outstanding [[dynamic-wind]] after procedures, then terminates the program with an exit status derived from *obj*.

With no argument, or with `#t`, the program exits normally (status 0 on POSIX).
With `#f`, it exits abnormally (status 1 in Guile and chibi). For any other *obj*
the translation is implementation-defined, but Guile and chibi both use an exact
integer as the process exit status.

Because the after thunks run, cleanup registered with `dynamic-wind` happens even
when `exit` is called from deep inside the program.

```scheme no-test
(exit)          ; status 0
(exit #t)       ; status 0
(exit #f)       ; status 1
(exit 3)        ; status 3
```

> **Portability:** Guile implements `exit` by raising a quit exception, so a
> catch-all [[guard]] clause (`(e (#t ...))` or `else`) around the call intercepts
> it and the program continues. In chibi `exit` cannot be caught. To stay portable,
> write guard clauses that test specific predicates such as [[error-object?]].

```scheme no-test
(define (main args)
  (unless (= (length args) 2)
    (display "usage: prog FILE\n" (current-error-port))
    (exit 2))
  (process (cadr args)))
(main (command-line))
```

see: emergency-exit

@proc emergency-exit
(emergency-exit) → does not return
(emergency-exit obj) → does not return

Terminates the program without running outstanding [[dynamic-wind]] after procedures.

*obj* is translated to an exit status as for [[exit]]. This procedure is meant for
a child process after a fork, or for cases where the cleanup code itself is broken.
In other cases you should use `exit`.

```scheme no-test
(dynamic-wind
  (lambda () #f)
  (lambda () (emergency-exit 4))
  (lambda () (display "never printed\n")))  ; exit status 4
```

see: exit

## Time

@proc current-second
(current-second) → real
lib: (scheme time)

Returns an inexact number of seconds since midnight, 1 January 1970, on the TAI time scale.

R7RS specifies TAI (International Atomic Time), which has no leap seconds. Its
epoch is ten seconds before midnight UTC. Exact TAI is rarely available, and R7RS
permits approximating it from UTC. Guile and chibi return POSIX time plus the
current TAI−UTC offset of 37 seconds, so the value runs 37 seconds ahead of
`date +%s` and you need to subtract the offset before converting it to a UTC date.
R7RS specifies neither the accuracy nor the precision of this clock. The clock jumps when the system time is changed, so do
not use it to measure intervals.

```scheme
(inexact? (current-second))           ;=> #t
(> (current-second) 1.5e9)            ;=> #t
```

see: current-jiffy

@proc current-jiffy
(current-jiffy) → k
lib: (scheme time)

Returns the number of jiffies elapsed since an arbitrary epoch, as an exact integer.

The epoch is constant within a run of the program. A jiffy is an
implementation-defined fraction of a second given by [[jiffies-per-second]]. To time
a piece of code, take the difference of two readings.

```scheme
(exact-integer? (current-jiffy))      ;=> #t
(let* ((t0 (current-jiffy))
       (t1 (current-jiffy)))
  (<= t0 t1))                         ;=> #t
```

```scheme no-test
(define (time-thunk thunk)
  (let ((t0 (current-jiffy)))
    (thunk)
    (exact->inexact (/ (- (current-jiffy) t0) (jiffies-per-second)))))
```

see: jiffies-per-second, current-second

@proc jiffies-per-second
(jiffies-per-second) → k
lib: (scheme time)

Returns the number of jiffies per SI second, an exact integer constant for the run.

Guile counts in nanoseconds (`1000000000`) and chibi in milliseconds (`1000`).

```scheme
(exact-integer? (jiffies-per-second)) ;=> #t
(positive? (jiffies-per-second))      ;=> #t
```

see: current-jiffy
