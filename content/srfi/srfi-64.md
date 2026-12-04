---
title: "SRFI 64: A Scheme API for Test Suites"
summary: Test suites, groups and assertions, skipping and expected failures, and pluggable test runners.
group: Tooling
order: 2
lib: (srfi 64)
spec: [SRFI 64](https://srfi.schemers.org/srfi-64/srfi-64.html)
imports: (srfi 64)
---

SRFI 64 defines a portable API for unit tests. You write tests with assertion
forms such as [[test-assert]], [[test-equal]] and [[test-error]], and group them
into suites with [[test-begin]] and [[test-end]]. Specifiers let you skip tests or
mark them as expected failures, and a *test runner* object receives every result
through callbacks. The SRFI is final, and both Guile and Chibi provide
`(srfi 64)`.

A minimal test file looks like this:

```scheme no-test
(import (scheme base) (srfi 64))

(test-begin "arith")
(test-equal "addition" 4 (+ 2 2))
(test-eqv 0 (- 5 5))
(test-assert (exact? 1/3))
(test-error (vector-ref (vector) 0))
(test-end "arith")
```

The first [[test-begin]] creates a runner with [[test-runner-create]] (by default a
[[test-runner-simple]], which reports to standard output) and installs it as
[[test-runner-current]]. Assertion forms do not raise exceptions. If the tested
expression raises one, the test is recorded and reported as a failure. Using an
assertion when no runner is installed (before any [[test-begin]]) is an error.
Exceptions raised between tests propagate as usual. SRFI 64 does not set the
process exit status, so if you need one, read [[test-runner-fail-count]] in the
final callback or after the suite and call `exit` yourself.

> **Portability:** The output of the simple runner differs between implementations,
> and Chibi's runner also writes a log file named after the outermost suite
> (`arith.log`) to the current directory. Chibi also has a separate, unrelated
> library `(chibi test)` with forms named `test`, `test-assert`, `test-group` and so
> on. Its `(test expected expr)` has no SRFI 64 counterpart, and the two libraries
> should not be imported together.

## Results

Every test ends with one of the following *result kinds*:

| Kind | Meaning |
|---|---|
| `pass` | passed |
| `fail` | failed, or raised an exception |
| `xfail` | failed, and was marked by [[test-expect-fail]] |
| `xpass` | passed, though marked by [[test-expect-fail]] |
| `skip` | not run, because of [[test-skip]] |

## Examples on this page

The examples run tests under a [[test-runner-null]], which prints nothing, and
return the result kinds. They use this helper:

```scheme
(define (results thunk)
  (let ((runner (test-runner-null))
        (kinds '()))
    (test-runner-on-test-end! runner
      (lambda (r) (set! kinds (cons (test-result-kind r) kinds))))
    (test-with-runner runner
      (test-begin "examples")
      (thunk)
      (test-end "examples"))
    (reverse kinds)))

(results (lambda () (test-assert #t) (test-assert #f)))  ;=> (pass fail)
```

## Suites and groups

@syntax test-begin
(test-begin suite-name)
(test-begin suite-name count)

Enters a test group named *suite-name*, creating and installing a runner if none is current.

*suite-name* is a string. *count*, if given, is the number of tests the group is
expected to contain, and [[test-end]] reports a mismatch through
[[test-runner-on-bad-count]]. Groups can be nested. If no runner is current,
`test-begin` installs the result of [[test-runner-create]] and arranges for it to
be uninstalled when the outermost group ends.

```scheme cont
(results (lambda ()
  (test-begin "inner")
  (test-assert #t)
  (test-end "inner")))                 ;=> (pass)
```

@syntax test-end
(test-end)
(test-end suite-name)

Leaves the current test group.

If *suite-name* is given, it must match the name passed to [[test-begin]]. If the
names differ, the runner's [[test-runner-on-bad-end-name]] callback is called. When
the outermost group ends, [[test-runner-on-final]] is called.

```scheme cont
(results (lambda ()
  (test-begin "g")
  (test-assert #t)
  (test-end)))                         ;=> (pass)
```

> **Portability:** Guile raises an error after calling the bad-end-name callback.
> Chibi does not raise an error, and it passes the two names to the callback in the
> opposite order.

@syntax test-group
(test-group suite-name body ...)

Runs *body* as a test group named *suite-name*, unless the group is skipped.

This is equivalent to [[test-begin]], *body*, [[test-end]], except that `test-end`
is run by `dynamic-wind`, so the group is closed even if *body* raises an
exception. The exception still propagates after the group is closed. If a
[[test-skip]] specifier matches the group (for example by name), the whole body is
skipped and not evaluated.

```scheme cont
(results (lambda ()
  (test-group "parsing"
    (test-assert #t)
    (test-assert #t))))                ;=> (pass pass)
(results (lambda ()
  (test-group "g" (raise 'setup-failed)))) ;=> error
```

@syntax test-group-with-cleanup
(test-group-with-cleanup suite-name body ... cleanup-form)

Runs a group like [[test-group]] and evaluates *cleanup-form* when the group is left, normally or by an exception.

You can use it to release files, sockets or temporary state created in the group.

```scheme cont
(define log '())
(guard (e (#t (reverse log)))
  (results (lambda ()
    (test-group-with-cleanup "db"
      (set! log (cons 'open log))
      (test-assert #t)
      (raise 'oops)
      (set! log (cons 'close log))))))  ;=> (open close)
```

## Assertions

Each assertion takes an optional *test-name* string as its first argument. The
expressions are evaluated inside the test, so an exception counts as a failure
(except in [[test-error]]).

@syntax test-assert
(test-assert test-expr)
(test-assert test-name test-expr)

Passes if *test-expr* evaluates to a true value.

Any value other than `#f` passes, including `'()` and `0`.

```scheme cont
(results (lambda ()
  (test-assert (memq 'b '(a b c)))
  (test-assert "empty list is true" '())
  (test-assert (> 1 2))
  (test-assert (car '()))))            ;=> (pass pass fail fail)
```

@syntax test-equal
(test-equal expected test-expr)
(test-equal test-name expected test-expr)

Passes if *test-expr* is [[equal?]] to *expected*.

The expected value comes first. `equal?` compares numbers with `eqv?`, so `2` and
`2.0` are different.

```scheme cont
(results (lambda ()
  (test-equal '(1 2) (list 1 2))
  (test-equal "abc" (string #\a #\b #\c))
  (test-equal 2 2.0)))                 ;=> (pass pass fail)
```

see: test-eqv, test-eq, test-approximate

@syntax test-eqv
(test-eqv expected test-expr)
(test-eqv test-name expected test-expr)

Passes if *test-expr* is [[eqv?]] to *expected*.

```scheme cont
(results (lambda ()
  (test-eqv 3 (+ 1 2))
  (test-eqv #\a (string-ref "abc" 0))
  (test-eqv "a" (string #\a))))        ;=> (pass pass fail)
```

@syntax test-eq
(test-eq expected test-expr)
(test-eq test-name expected test-expr)

Passes if *test-expr* is [[eq?]] to *expected*.

Use it for symbols, booleans, `'()` and object identity. It should not be used for
numbers and characters, because `eq?` is unreliable for them.

```scheme cont
(define v (vector 1))
(results (lambda ()
  (test-eq 'x (string->symbol "x"))
  (test-eq v v)
  (test-eq '() (cdr '(a)))))           ;=> (pass pass pass)
```

@syntax test-approximate
(test-approximate expected test-expr error)
(test-approximate test-name expected test-expr error)

Passes if *test-expr* is within *error* of *expected*.

The comparison is inclusive, so the test passes when
`(<= (- expected error) value (+ expected error))` is true. This is the assertion to
use for inexact results.

```scheme cont
(results (lambda ()
  (test-approximate 3.14159 (* 4 (atan 1)) 0.00001)
  (test-approximate 1.0 1.1 0.05)
  (test-approximate 0.3 (+ 0.1 0.2) 1e-12)))  ;=> (pass fail pass)
```

@syntax test-error
(test-error test-expr)
(test-error error-type test-expr)
(test-error test-name error-type test-expr)

Passes if evaluating *test-expr* raises an exception.

The default *error-type*, `#t`, accepts any raised object, and the meaning of other
values is implementation-specific. Guile accepts a predicate applied to the raised
object, a symbol (the exception kind) or an exception type, and it accepts `#f` to
require that nothing is raised. Chibi ignores *error-type* and accepts any
exception.

```scheme cont
(results (lambda ()
  (test-error (vector-ref (vector) 0))
  (test-error #t (raise 'any-object))
  (test-error "named" #t (error "boom"))
  (test-error (+ 1 1))))               ;=> (pass pass pass fail)
```

When *error-type* is a predicate, Guile fails a test whose exception does not
satisfy it, but Chibi passes the test:

```scheme cont
(results (lambda ()
  (test-error error-object? (error "boom"))))  ;=> (pass)
```

```scheme no-test
(test-error error-object? (raise 'not-an-error-object))  ; Guile: fail, Chibi: pass
```

## Skipping and expected failures

Tests are selected by *specifiers*. A specifier is a procedure that takes the runner
as its only argument and returns true for a matching test. A string is shorthand for
[[test-match-name]], and an integer *n* is shorthand for `(test-match-nth 1 n)`,
which matches the next *n* tests. Specifiers installed by [[test-skip]] and
[[test-expect-fail]] stay in effect until the end of the enclosing group.

@syntax test-skip
(test-skip specifier ...)

Skips the following tests that match any *specifier*.

A skipped test is not evaluated and is reported as `skip`. A skipped [[test-group]] is
not entered, and neither it nor its tests produce results.

```scheme cont
(results (lambda ()
  (test-skip 1)
  (test-assert "first" #f)
  (test-assert "second" #t)))          ;=> (skip pass)
(results (lambda ()
  (test-skip "slow")
  (test-group "slow" (test-assert #t) (test-assert #t))
  (test-assert "slow" #t)
  (test-assert "fast" #t)))            ;=> (skip pass)
```

A specifier set inside a group ends with the group:

```scheme cont
(results (lambda ()
  (test-group "g" (test-skip 5) (test-assert #t))
  (test-assert #t)))                   ;=> (skip pass)
```

@syntax test-expect-fail
(test-expect-fail specifier ...)

Marks the following tests that match any *specifier* as expected to fail.

A marked test that fails is reported as `xfail`. A marked test that passes is
reported as `xpass`, which runners treat as unexpected.

```scheme cont
(results (lambda ()
  (test-expect-fail 2)
  (test-assert #f)
  (test-assert #t)
  (test-assert #f)))                   ;=> (xfail xpass fail)
(results (lambda ()
  (test-expect-fail "known-bug")
  (test-equal "known-bug" 1 2)))       ;=> (xfail)
```

@proc test-match-name
(test-match-name name) → specifier

Returns a specifier matching tests and groups whose name is the string *name*.

```scheme cont
(results (lambda ()
  (test-skip (test-match-name "b"))
  (test-assert "a" #t)
  (test-assert "b" #t)))               ;=> (pass skip)
```

@proc test-match-nth
(test-match-nth n) → specifier
(test-match-nth n count) → specifier

Returns a specifier matching the *n*th through (*n* + *count* - 1)th tests after it is installed.

Counting starts at 1 with the first test after the [[test-skip]] or
[[test-expect-fail]] that installs the specifier. *count* defaults to 1.

```scheme cont
(results (lambda ()
  (test-skip (test-match-nth 2))
  (test-assert #t) (test-assert #t) (test-assert #t)))  ;=> (pass skip pass)
(results (lambda ()
  (test-skip (test-match-nth 1 2))
  (test-assert #t) (test-assert #t) (test-assert #t)))  ;=> (skip skip pass)
```

@proc test-match-all
(test-match-all specifier ...) → specifier

Returns a specifier matching tests that match every *specifier*.

Each specifier is still called for every test, so `test-match-nth` counts all tests
and not only the ones that the other specifiers match.

```scheme cont
(results (lambda ()
  (test-skip (test-match-all "a" (test-match-nth 2)))
  (test-assert "a" #t)
  (test-assert "a" #t)
  (test-assert "a" #t)))               ;=> (pass skip pass)
```

@proc test-match-any
(test-match-any specifier ...) → specifier

Returns a specifier matching tests that match at least one *specifier*.

```scheme cont
(results (lambda ()
  (test-skip (test-match-any "a" "b"))
  (test-assert "a" #t)
  (test-assert "b" #t)
  (test-assert "c" #t)))               ;=> (skip skip pass)
```

Any procedure of one argument works as a specifier:

```scheme cont
(results (lambda ()
  (test-skip (lambda (runner)
               (equal? (test-runner-test-name runner) "flaky")))
  (test-assert "flaky" #f)
  (test-assert "stable" #t)))          ;=> (skip pass)
```

## Running with a runner

@syntax test-with-runner
(test-with-runner runner body ...)

Evaluates *body* with *runner* as the current runner, then restores the previous one.

The previous runner is restored even if *body* exits by an exception, so you can
use this form to run tests under a custom or null runner without changing global
state.

```scheme cont
(define r (test-runner-null))
(test-with-runner r
  (test-begin "s")
  (test-equal 4 (+ 2 2))
  (test-equal 5 (+ 2 2))
  (test-end "s"))
(test-runner-pass-count r)             ;=> 1
(test-runner-fail-count r)             ;=> 1
(test-runner-current)                  ;=> #f
```

@proc test-apply
(test-apply specifier ... thunk) → obj
(test-apply runner specifier ... thunk) → obj

Calls *thunk* running only the tests that match at least one *specifier*.

Tests that match no *specifier* are not run. If *runner* is given, it is installed
as with [[test-with-runner]]. Otherwise the current runner is used, or a new one is
created. A typical use is to rerun selected tests by name.

> **Portability:** Chibi's `test-apply` does not accept the string and integer
> shorthands, so portable code should pass specifier procedures such as
> [[test-match-name]].

```scheme cont
(define r (test-runner-null))
(test-with-runner r
  (test-begin "s")
  (test-apply (test-match-name "b")
    (lambda ()
      (test-assert "a" #t)
      (test-assert "b" #t)
      (test-assert "c" #t)))
  (test-end "s"))
(test-runner-pass-count r)             ;=> 1
```

## Test runners

A test runner is a record that holds counters, the group stack, the result of the
current test, and eight callbacks. The assertion forms update the runner, and the
callbacks decide what is printed or recorded. To build a custom runner, start from
[[test-runner-null]] or [[test-runner-simple]] and replace callbacks with the `!`
setters.

@proc test-runner?
(test-runner? obj) → boolean

Returns `#t` if *obj* is a test runner.

```scheme cont
(test-runner? (test-runner-null))      ;=> #t
(test-runner? 'runner)                 ;=> #f
```

@proc test-runner-simple
(test-runner-simple) → runner

Returns a new runner whose callbacks are the `test-on-…-simple` procedures.

The simple runner reports failures and a summary on the current output port, in an
implementation-specific format.

```scheme cont
(test-runner? (test-runner-simple))    ;=> #t
```

@proc test-runner-null
(test-runner-null) → runner

Returns a new runner whose callbacks do nothing.

The counters and the result alist are still maintained, which makes the null runner
a good base for runners that collect results without printing anything.

```scheme cont
(define r (test-runner-null))
(test-with-runner r (test-begin "q") (test-assert #f) (test-end "q"))
(test-runner-fail-count r)             ;=> 1
```

@proc test-runner-current
(test-runner-current) → runner or #f
(test-runner-current runner) → unspecified

Returns the current runner or `#f` if none is installed, or installs *runner* when it is given.

In most cases [[test-with-runner]] is a better choice, because it restores the
previous runner.

```scheme cont
(test-runner-current)                  ;=> #f
(define r (test-runner-null))
(test-runner-current r)
(eq? (test-runner-current) r)          ;=> #t
(test-runner-current #f)
```

@proc test-runner-get
(test-runner-get) → runner

Returns the current runner, signalling an error if there is none.

```scheme cont
(define r (test-runner-null))
(test-with-runner r (eq? (test-runner-get) r))  ;=> #t
```

```scheme skip=chibi
(test-runner-get)                      ;=> error
```

> **Portability:** Chibi's `test-runner-get` returns `#f` instead of signalling an error.

@proc test-runner-factory
(test-runner-factory) → proc
(test-runner-factory factory) → unspecified

Returns the procedure used by [[test-runner-create]], or replaces it with *factory* if given.

The default factory is [[test-runner-simple]]. If you set the factory before the
first [[test-begin]], your custom runner is used for the whole test file.

```scheme
(test-runner? ((test-runner-factory)))  ;=> #t
```

> **Portability:** In Chibi, `test-runner-factory` and `test-runner-current` are
> macros rather than procedures, so they cannot be passed as values or used with
> `parameterize`.

```scheme no-test
(define (my-runner)
  (let ((r (test-runner-simple)))
    (test-runner-on-final! r
      (lambda (r)
        (test-on-final-simple r)
        (exit (zero? (test-runner-fail-count r)))))
    r))
(test-runner-factory my-runner)
(test-begin "suite")
...
(test-end "suite")      ; exits with status 0 or 1
```

@proc test-runner-create
(test-runner-create) → runner

Returns a new runner made by calling the current factory.

```scheme
(test-runner? (test-runner-create))    ;=> #t
```

@proc test-runner-reset
(test-runner-reset runner) → unspecified

Resets the counters, group stack and current result of *runner*.

The callbacks and the aux value are left unchanged.

```scheme
(define r (test-runner-null))
(test-with-runner r (test-begin "s") (test-assert #t) (test-end "s"))
(test-runner-pass-count r)             ;=> 1
(test-runner-reset r)
(test-runner-pass-count r)             ;=> 0
```

## Runner state

@proc test-runner-pass-count
(test-runner-pass-count runner) → k
(test-runner-fail-count runner) → k
(test-runner-xpass-count runner) → k
(test-runner-xfail-count runner) → k
(test-runner-skip-count runner) → k
alias: test-runner-fail-count, test-runner-xpass-count, test-runner-xfail-count, test-runner-skip-count

Return the number of tests so far that ended with each result kind.

The counts accumulate across groups until [[test-runner-reset]].

```scheme
(define r (test-runner-null))
(test-with-runner r
  (test-begin "s")
  (test-assert #t)
  (test-assert #f)
  (test-expect-fail 2)
  (test-assert #f)
  (test-assert #t)
  (test-skip 1)
  (test-assert #t)
  (test-end "s"))
(list (test-runner-pass-count r)
      (test-runner-fail-count r)
      (test-runner-xfail-count r)
      (test-runner-xpass-count r)
      (test-runner-skip-count r))      ;=> (1 1 1 1 1)
```

@proc test-runner-test-name
(test-runner-test-name runner) → string

Returns the name of the current test, or `""` if it has none.

The name is only meaningful inside callbacks and specifiers.

```scheme
(define names '())
(define r (test-runner-null))
(test-runner-on-test-end! r
  (lambda (r) (set! names (cons (test-runner-test-name r) names))))
(test-with-runner r
  (test-begin "s")
  (test-assert "named" #t)
  (test-assert #t)
  (test-end "s"))
(reverse names)                        ;=> ("named" "")
```

@proc test-runner-group-path
(test-runner-group-path runner) → list
(test-runner-group-stack runner) → list
alias: test-runner-group-stack

Return the names of the enclosing groups, with the path listing the outermost first and the stack the innermost first.

```scheme
(define seen #f)
(define r (test-runner-null))
(test-runner-on-test-begin! r
  (lambda (r) (set! seen (list (test-runner-group-path r)
                               (test-runner-group-stack r)))))
(test-with-runner r
  (test-begin "outer")
  (test-group "inner" (test-assert #t))
  (test-end "outer"))
seen                                   ;=> (("outer" "inner") ("inner" "outer"))
(test-runner-group-stack r)            ;=> ()
```

@proc test-runner-aux-value
(test-runner-aux-value runner) → obj
(test-runner-aux-value! runner obj) → unspecified
alias: test-runner-aux-value!

Gets or sets a field reserved for the runner's own use, such as a log port.

[[test-runner-reset]] does not clear it.

```scheme
(define r (test-runner-null))
(test-runner-aux-value! r (open-output-string))
(test-runner-on-test-end! r
  (lambda (r)
    (write (test-result-kind r) (test-runner-aux-value r))))
(test-with-runner r (test-begin "s") (test-assert #t) (test-assert #f) (test-end "s"))
(get-output-string (test-runner-aux-value r))  ;=> "passfail"
```

## Test results

During each test and right after it, the runner holds a *result alist* of
properties. The standard property names are:

| Property | Value |
|---|---|
| `result-kind` | the result kind |
| `source-file`, `source-line`, `source-form` | location and form of the test, if known |
| `expected-value`, `actual-value` | for the comparison forms |
| `expected-error`, `actual-error` | for [[test-error]] and for unexpected exceptions |

Implementations may add other properties. Chibi does not record source locations.

@proc test-result-kind
(test-result-kind) → symbol or #f
(test-result-kind runner) → symbol or #f

Returns the result kind of the current or most recent test of *runner*.

*runner* defaults to the current runner.

```scheme
(define r (test-runner-null))
(test-with-runner r
  (test-begin "s")
  (test-equal 1 2)
  (test-result-kind))                  ;=> fail
```

@proc test-passed?
(test-passed?) → boolean
(test-passed? runner) → boolean

Returns true if the result kind of the most recent test is `pass` or `xpass`.

*runner* defaults to the current runner.

```scheme
(define passed '())
(define r (test-runner-null))
(test-runner-on-test-end! r
  (lambda (r) (set! passed (cons (if (test-passed? r) 'yes 'no) passed))))
(test-with-runner r
  (test-begin "s")
  (test-assert #t)
  (test-expect-fail 1)
  (test-assert #t)
  (test-assert #f)
  (test-end "s"))
(reverse passed)                       ;=> (yes yes no)
```

> **Portability:** Chibi returns a true non-boolean value (a list) for passing tests.

@proc test-result-ref
(test-result-ref runner property) → obj
(test-result-ref runner property default) → obj

Returns the value of *property* in the current result of *runner*, or *default* (`#f`) if absent.

```scheme
(define seen #f)
(define r (test-runner-null))
(test-runner-on-test-end! r
  (lambda (r)
    (set! seen (list (test-result-ref r 'result-kind)
                     (test-result-ref r 'expected-value)
                     (test-result-ref r 'actual-value)
                     (test-result-ref r 'no-such-property)
                     (test-result-ref r 'no-such-property 'none)))))
(test-with-runner r (test-begin "s") (test-equal 4 (* 2 3)) (test-end "s"))
seen                                   ;=> (fail 4 6 #f none)
```

@proc test-result-set!
(test-result-set! runner property value) → unspecified

Sets *property* to *value* in the current result of *runner*.

You can use it in callbacks or around tests to attach extra data for a custom runner.

```scheme
(define r (test-runner-null))
(test-with-runner r
  (test-begin "s")
  (test-result-set! r 'ticket "BUG-12")
  (test-result-ref r 'ticket))         ;=> "BUG-12"
```

@proc test-result-alist
(test-result-alist runner) → alist

Returns the current result of *runner* as an association list.

```scheme
(define kind #f)
(define r (test-runner-null))
(test-runner-on-test-end! r
  (lambda (r) (set! kind (assq 'result-kind (test-result-alist r)))))
(test-with-runner r (test-begin "s") (test-assert #t) (test-end "s"))
kind                                   ;=> (result-kind . pass)
```

@proc test-result-clear
(test-result-clear runner) → unspecified

Removes every property from the current result of *runner*.

```scheme
(define r (test-runner-null))
(test-with-runner r
  (test-begin "s")
  (test-assert #t)
  (test-result-clear r)
  (test-result-alist r))               ;=> ()
```

@proc test-result-remove
(test-result-remove runner property) → unspecified

Removes *property* from the current result of *runner*.

```scheme skip=chibi
(define r (test-runner-null))
(test-with-runner r
  (test-begin "s")
  (test-assert #t)
  (test-result-set! r 'note "x")
  (test-result-remove r 'note)
  (test-result-ref r 'note))           ;=> #f
```

> **Portability:** Chibi's `test-result-remove` signals an error whenever the
> property is present.

## Callbacks

You read a callback with the accessor that has the plain name, such as
`test-runner-on-test-end`, and replace it with the corresponding `!` setter. Every
callback receives the runner as its first argument.

| Callback | Called | Extra arguments |
|---|---|---|
| `on-test-begin` | before each test, after specifiers are checked | none |
| `on-test-end` | after each test, including skipped ones | none |
| `on-group-begin` | by [[test-begin]] | *suite-name*, *count* (or `#f`) |
| `on-group-end` | by [[test-end]], before the group is popped | none |
| `on-bad-count` | by [[test-end]] when *count* was wrong | *actual-count*, *expected-count* |
| `on-bad-end-name` | by [[test-end]] when the names differ | *begin-name*, *end-name* |
| `on-final` | when the outermost group ends | none |

@proc test-runner-on-test-begin
(test-runner-on-test-begin runner) → proc
(test-runner-on-test-begin! runner proc) → unspecified
(test-runner-on-test-end runner) → proc
(test-runner-on-test-end! runner proc) → unspecified
alias: test-runner-on-test-begin!, test-runner-on-test-end, test-runner-on-test-end!

Get or set the callbacks called before and after each test, as `(proc runner)`.

When *on-test-end* is called, the result alist holds the outcome of the test.

```scheme
(define events '())
(define r (test-runner-null))
(test-runner-on-test-begin! r
  (lambda (r) (set! events (cons (list 'begin (test-runner-test-name r)) events))))
(test-runner-on-test-end! r
  (lambda (r) (set! events (cons (list 'end (test-result-kind r)) events))))
(test-with-runner r (test-begin "s") (test-assert "t1" #t) (test-end "s"))
(reverse events)                       ;=> ((begin "t1") (end pass))
(procedure? (test-runner-on-test-end r))  ;=> #t
```

@proc test-runner-on-group-begin
(test-runner-on-group-begin runner) → proc
(test-runner-on-group-begin! runner proc) → unspecified
(test-runner-on-group-end runner) → proc
(test-runner-on-group-end! runner proc) → unspecified
alias: test-runner-on-group-begin!, test-runner-on-group-end, test-runner-on-group-end!

Get or set the callbacks called when a group begins, as `(proc runner suite-name count)`, and ends, as `(proc runner)`.

When *on-group-end* runs, the group being closed is still the car of
[[test-runner-group-stack]].

```scheme
(define events '())
(define r (test-runner-null))
(test-runner-on-group-begin! r
  (lambda (r name count) (set! events (cons (list 'enter name count) events))))
(test-runner-on-group-end! r
  (lambda (r) (set! events (cons (list 'leave (car (test-runner-group-stack r))) events))))
(test-with-runner r
  (test-begin "outer" 1)
  (test-group "inner" (test-assert #t))
  (test-end "outer"))
(reverse events)
;=> ((enter "outer" 1) (enter "inner" #f) (leave "inner") (leave "outer"))
```

@proc test-runner-on-final
(test-runner-on-final runner) → proc
(test-runner-on-final! runner proc) → unspecified
alias: test-runner-on-final!

Get or set the callback called as `(proc runner)` when the outermost group ends.

This callback is the usual place to print a summary or to exit with a status.

```scheme
(define summary #f)
(define r (test-runner-null))
(test-runner-on-final! r
  (lambda (r) (set! summary (list (test-runner-pass-count r) (test-runner-fail-count r)))))
(test-with-runner r
  (test-begin "s")
  (test-group "g" (test-assert #t))
  (test-assert #f)
  (test-end "s"))
summary                                ;=> (1 1)
```

@proc test-runner-on-bad-count
(test-runner-on-bad-count runner) → proc
(test-runner-on-bad-count! runner proc) → unspecified
alias: test-runner-on-bad-count!

Get or set the callback called as `(proc runner actual-count expected-count)` when a group's test count is wrong.

```scheme
(define bad #f)
(define r (test-runner-null))
(test-runner-on-bad-count! r
  (lambda (r actual expected) (set! bad (list actual expected))))
(test-with-runner r (test-begin "s" 3) (test-assert #t) (test-end "s"))
bad                                    ;=> (1 3)
```

@proc test-runner-on-bad-end-name
(test-runner-on-bad-end-name runner) → proc
(test-runner-on-bad-end-name! runner proc) → unspecified
alias: test-runner-on-bad-end-name!

Get or set the callback called as `(proc runner begin-name end-name)` when [[test-end]] names a different group.

```scheme skip=chibi
(define bad #f)
(define r (test-runner-null))
(test-runner-on-bad-end-name! r
  (lambda (r begin-name end-name) (set! bad (list begin-name end-name))))
(guard (e (#t bad))
  (test-with-runner r (test-begin "parser") (test-end "lexer")))  ;=> ("parser" "lexer")
```

## Simple runner callbacks

@proc test-on-test-end-simple
(test-on-test-end-simple runner) → unspecified
(test-on-test-begin-simple runner) → unspecified
(test-on-group-begin-simple runner suite-name count) → unspecified
(test-on-group-end-simple runner) → unspecified
(test-on-bad-count-simple runner actual-count expected-count) → unspecified
(test-on-bad-end-name-simple runner begin-name end-name) → unspecified
(test-on-final-simple runner) → unspecified
alias: test-on-test-begin-simple, test-on-group-begin-simple, test-on-group-end-simple, test-on-bad-count-simple, test-on-bad-end-name-simple, test-on-final-simple

Report test events in the default format, and are installed as callbacks by [[test-runner-simple]].

You can call them from a custom callback to extend the default reporting instead
of replacing it.

```scheme
(procedure? test-on-test-end-simple)   ;=> #t
(procedure? test-on-group-begin-simple) ;=> #t
```

> **Portability:** Guile does not export `test-on-final-simple`, and Chibi does not
> export `test-on-test-begin-simple`.

```scheme no-test
(define (verbose-runner)
  (let ((r (test-runner-simple)))
    (test-runner-on-test-end! r
      (lambda (r)
        (test-on-test-end-simple r)
        (display (test-runner-test-name r))
        (display ": ")
        (display (test-result-kind r))
        (newline)))
    r))
(test-runner-factory verbose-runner)
```

## Testing syntax

@proc test-read-eval-string
(test-read-eval-string string) → obj

Reads one datum from *string*, evaluates it, and returns the result.

An error is signalled if *string* contains more than one datum. Inside
[[test-error]], you can use it to check that some source text fails to read or
evaluate. The evaluation environment is implementation-dependent.

```scheme
(test-read-eval-string "(* 6 7)")      ;=> 42
(test-read-eval-string "'(a . b)")     ;=> (a . b)
```

```scheme skip=chibi
(test-read-eval-string "1 2")          ;=> error
```
