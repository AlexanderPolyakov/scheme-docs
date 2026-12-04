---
title: "SRFI 37: args-fold"
summary: A functional command-line parser that folds option and operand processors over the argument list.
group: Tooling
order: 1
lib: (srfi 37)
spec: [SRFI 37](https://srfi.schemers.org/srfi-37/srfi-37.html)
imports: (srfi 37)
---

SRFI 37 parses command-line arguments in the POSIX and GNU style. It handles
short options (`-v`), grouped short options (`-vx`), long options (`--verbose`),
option arguments, the `--` terminator and operands, in any order. The SRFI is
final. R7RS itself provides only [[system:command-line]], which returns the raw
list of strings. Guile provides `(srfi 37)`, but Chibi does not.

The parser is written as a fold. Each *option* pairs a list of names with a
processor procedure. [[args-fold]] walks the arguments from left to right and
calls the matching processor with the current *seeds*, and the values that the
processor returns become the seeds for the next step. Nothing is stored in global
state, and the seeds can be any values you like, such as an alist, a record or
several counters.

## Recognized syntax

| Argument | Meaning |
|---|---|
| `-v` | short option `#\v` |
| `-vx` | short options `#\v` then `#\x` |
| `-ofile`, `-o file` | short option `#\o` with argument `"file"` (if `o` takes an argument) |
| `--verbose` | long option `"verbose"` |
| `--output=file` | long option `"output"` with argument `"file"` |
| `--` | end of options; every later argument is an operand |
| `-` | an operand (conventionally standard input) |
| anything else | an operand |

A long option takes its argument only when it is attached with `=`, as in
`--output=file`. Guile signals an error for `--output file` when `output`
requires an argument (see [Errors](#errors)). Inside a group, the first short option that takes an
argument consumes the rest of the string, so `-vofile` means `-v -o file`. If that
option is the last character of the group, it takes the next argument instead.

## Errors

The SRFI does not specify what happens with malformed input. Guile signals an
error when a required argument is missing (`-o` at the end, or `--output` without
`=`) and when a long option that takes no argument is given one (`--verbose=yes`).
Unknown options do not cause an error. They are passed to the
*unrecognized-option-proc*, which decides what to do with them.

## A complete parser

```scheme
(define (parse-command-line args)
  (define (set key value)
    (lambda (opt name arg config operands)
      (values (cons (cons key (or value arg)) config) operands)))
  (define options
    (list (option '(#\h "help") #f #f (set 'help #t))
          (option '(#\v "verbose") #f #f
                  (lambda (opt name arg config operands)
                    (let ((n (cond ((assq 'verbosity config) => cdr) (else 0))))
                      (values (cons (cons 'verbosity (+ n 1)) config) operands))))
          (option '(#\o "output") #t #f (set 'output #f))
          (option '(#\j "jobs") #t #f
                  (lambda (opt name arg config operands)
                    (let ((n (string->number arg)))
                      (if (and n (exact-integer? n) (positive? n))
                          (values (cons (cons 'jobs n) config) operands)
                          (error "--jobs expects a positive integer" arg)))))
          (option '("color") #f #t (set 'color #f))))
  (call-with-values
    (lambda ()
      (args-fold args
                 options
                 (lambda (opt name arg config operands)
                   (error "unknown option" name))
                 (lambda (operand config operands)
                   (values config (cons operand operands)))
                 '()                          ; config: an alist, newest first
                 '()))                        ; operands, reversed
    (lambda (config operands)
      (values config (reverse operands)))))

(define (run . args)
  (call-with-values (lambda () (parse-command-line args)) list))

(run "-vv" "--output=out.txt" "src/a.scm" "-j" "4" "src/b.scm")
;=> (((jobs . 4) (output . "out.txt") (verbosity . 2) (verbosity . 1)) ("src/a.scm" "src/b.scm"))
(run "--color" "--color=never" "--" "-v")
;=> (((color . "never") (color . #f)) ("-v"))
(run "-x")                                    ;=> error
(run "--jobs=many")                           ;=> error
(run "--output")                              ;=> error
```

Because the alist is built newest first, its first matching entry holds the last
value given on the command line, so `(cdr (assq 'verbosity config))` is the final
count. In a real program you would pass `(cdr (command-line))` to skip the program
name.

## Options

@proc option
(option names required-arg? optional-arg? processor) → option

Returns an option recognized under each of *names* and handled by *processor*.

*names* is a list of characters (short names) and strings (long names, without the
leading `--`). *required-arg?* and *optional-arg?* say whether the option takes an
argument. If both are `#f`, the option takes no argument, and it is an error for
both to be true. *processor* is called as `(processor option name arg seed ...)`,
where *name* is the character or string that was actually used, *arg* is the
argument string or `#f`, and the seeds are the current values. The processor
returns the new seeds as multiple values, one per seed.

```scheme
(define verbose (option '(#\v "verbose") #f #f
                        (lambda (opt name arg seed) (cons name seed))))
(args-fold '("-v" "--verbose") (list verbose)
           (lambda (opt name arg seed) seed)
           (lambda (operand seed) seed)
           '())                                ;=> ("verbose" #\v)
```

An option with an optional argument receives `#f` when none is attached:

```scheme
(define level (option '(#\l "level") #f #t
                      (lambda (opt name arg seed) (cons arg seed))))
(define (levels . args)
  (reverse (args-fold args (list level)
                      (lambda (opt name arg seed) seed)
                      (lambda (operand seed) (cons (list 'operand operand) seed))
                      '())))
(levels "--level" "--level=3" "-l7")          ;=> (#f "3" "7")
(levels "--level" "5")                        ;=> (#f (operand "5"))
(levels "-l" "-x")                            ;=> ("-x")
```

> **Note:** In Guile, a short option with an optional argument takes the next
> argument string when nothing follows it in its own string, even if that string
> begins with `-`, as the last example shows. To avoid this, attach optional
> arguments directly, as in `-l7` or `--level=7`.

@proc option-names
(option-names option) → list
(option-required-arg? option) → boolean
(option-optional-arg? option) → boolean
(option-processor option) → proc
alias: option-required-arg?, option-optional-arg?, option-processor

Return the fields of *option* as given to [[option]].

These accessors are useful in a shared processor that dispatches on the option,
and for generating `--help` text from the option list.

```scheme
(define o (option '(#\o "output") #t #f (lambda (opt name arg seed) seed)))
(option-names o)                       ;=> (#\o "output")
(option-required-arg? o)               ;=> #t
(option-optional-arg? o)               ;=> #f
(procedure? (option-processor o))      ;=> #t
```

## Parsing

@proc args-fold
(args-fold args options unrecognized-option-proc operand-proc seed ...) → obj ...

Folds the processors of *options* and *operand-proc* over *args*, left to right, and returns the final seeds.

*args* is a list of strings, normally `(cdr (command-line))`. Each option that is
found is passed to its processor, and each operand is passed to
`(operand-proc operand seed ...)`. Both kinds of procedure return the new seeds as
multiple values. If there are no seeds, the processors take and return no seed
values and do their work by side effect.

An option that is not in *options* is passed to
`(unrecognized-option-proc option name arg seed ...)`, where *option* is a fresh
option whose names list is `(name)`. If you want to reject unknown options, raise
an error in this procedure, and if you want to collect them, return them in a
seed. In Guile, an unknown long option given with `=` arrives with the `=` and the
value still in *name*, and *arg* is `#f`. An unknown short option in a group does
not end the group.

```scheme
(define (collect . args)
  (call-with-values
    (lambda ()
      (args-fold args '()
                 (lambda (opt name arg unknown operands)
                   (values (cons name unknown) operands))
                 (lambda (operand unknown operands)
                   (values unknown (cons operand operands)))
                 '() '()))
    (lambda (unknown operands) (list (reverse unknown) (reverse operands)))))
(collect "a" "-xy" "b" "--zz" "--k=1")  ;=> ((#\x #\y "zz" "k=1") ("a" "b"))
(collect "-" "--" "-x" "--")            ;=> (() ("-" "-x" "--"))
(collect)                               ;=> (() ())
```

With a single seed, the result is that seed:

```scheme
(args-fold '("a" "b" "c") '()
           (lambda (opt name arg n) n)
           (lambda (operand n) (+ n 1))
           0)                           ;=> 3
(args-fold '() '() #f #f 'unchanged)    ;=> unchanged
```

The following example shows the errors that Guile raises for malformed options:

```scheme
(define out (option '(#\o "output") #t #f (lambda (opt name arg seed) (cons arg seed))))
(define quiet (option '(#\q "quiet") #f #f (lambda (opt name arg seed) seed)))
(define (parse . args)
  (args-fold args (list out quiet)
             (lambda (opt name arg seed) seed)
             (lambda (operand seed) (cons operand seed))
             '()))
(parse "-o" "x" "--output=y" "-oz")     ;=> ("z" "y" "x")
(parse "--output" "x")                  ;=> error
(parse "-o")                            ;=> error
(parse "--quiet=yes")                   ;=> error
```
