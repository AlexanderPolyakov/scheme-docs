---
title: Scheme in One Page
summary: A dense tour of the whole language, from syntax and data to macros, continuations and libraries.
group: Getting started
order: 2
---

This page is a condensed tour of R7RS-small. Each section describes one part of
the language, shows a few examples, and links to the reference pages for the
details. The examples assume that the standard R7RS-small libraries are imported.
[Libraries and programs](#libraries-and-programs) shows how a program imports
them.

## Syntax

A Scheme program is a sequence of *expressions* written in parenthesized prefix
notation. The first element of a list is the operator and the remaining elements
are its operands. Scheme has no infix operators, so arithmetic and comparison are
ordinary procedure calls and there is no operator precedence to remember.

```scheme
(+ 1 2)                  ;=> 3
(+ 1 (* 2 3))            ;=> 7
(* 2 (+ 1 2) (- 10 4))   ;=> 36
(+)                      ;=> 0
(- 5)                    ;=> -5
```

Identifiers are case-sensitive and may contain most punctuation characters, so
`list->vector`, `set-car!`, `null?`, `*global*`, `<point>` and `+` are all
ordinary identifiers. By convention, names of predicates end in `?`, names of
procedures that mutate their arguments end in `!`, and conversion procedures
use `->` between the source and target types.

There are three kinds of comments:

- `;` comments out the rest of the line.
- `#| ... |#` is a block comment. Block comments can be nested.
- `#;` comments out the next datum, which is useful for disabling a whole form.

[[syntax:]] describes the full lexical syntax.

```scheme
(define (square x) (* x x))
#;(define (square x) (+ x x))    ; this whole form is ignored
(square 5)                       ;=> 25
```

## Data

The following table lists the basic types, some literals of each type, and the
predicate that recognizes it.

| type | examples | predicate |
|---|---|---|
| boolean | `#t` `#f` `#true` `#false` | [[boolean?]] |
| exact integer | `42` `-7` `#xff` `#b1010` `12345678901234567890` | [[exact-integer?]] |
| exact rational | `1/3` `-22/7` | [[rational?]] |
| inexact real | `3.14` `1e10` `+inf.0` `+nan.0` | [[real?]] |
| character | `#\a` `#\space` `#\newline` `#\x3bb` | [[char?]] |
| string | `"hello\n"` | [[string?]] |
| symbol | `'foo` `'set-car!` `'|with spaces|` | [[symbol?]] |
| pair / list | `'(1 2 3)` `'(a . b)` `'()` | [[pair?]], [[list?]], [[null?]] |
| vector | `#(1 2 3)` | [[vector?]] |
| bytevector | `#u8(0 255)` | [[bytevector?]] |
| procedure | `car` `(lambda (x) x)` | [[procedure?]] |

Integers have arbitrary precision, and dividing one exact integer by another
produces an exact rational instead of a truncated integer or a float. If any
operand of an arithmetic operation is inexact, the result is inexact.

```scheme
(expt 2 100)             ;=> 1267650600228229401496703205376
(/ 7 2)                  ;=> 7/2
(/ 7 2.0)                ;=> 3.5
(+ 1/2 1/3)              ;=> 5/6
(inexact 1/3)            ;=> 0.3333333333333333
(exact 2.5)              ;=> 5/2
(quotient 7 2)           ;=> 3
(floor/ -7 2)            ;=> (values -4 1)
(truncate/ -7 2)         ;=> (values -3 -1)
```

The [[numbers:]] page describes the numeric tower and all of the arithmetic
procedures.

### Truth

Only `#f` is false. Every other value, including `0`, `""` and the empty list
`'()`, counts as true in a conditional.

```scheme
(if 0 'yes 'no)          ;=> yes
(if '() 'yes 'no)        ;=> yes
(if "" 'yes 'no)         ;=> yes
(if #f 'yes 'no)         ;=> no
(not '())                ;=> #f
```

### Symbols and quote

A symbol is an interned name. Two symbols with the same spelling are the same
object, so [[eq?]] compares them in constant time. [[quote]] (written `'`)
returns its operand without evaluating it. For example, `'foo` is the symbol
`foo`, and `'(+ 1 2)` is a list of three elements instead of a call to `+`.

```scheme
'foo                     ;=> foo
(eq? 'foo 'foo)          ;=> #t
'(+ 1 2)                 ;=> (+ 1 2)
(car '(+ 1 2))           ;=> +
(symbol? (car '(+ 1 2))) ;=> #t
(eq? 'abc 'ABC)          ;=> #f
```

Numbers, strings, characters, booleans and vectors evaluate to themselves, so
they do not need to be quoted.

### Equality

Scheme has three general equivalence predicates. From strictest to loosest:

- [[eq?]] returns `#t` if both arguments are the same object. It is reliable for
  symbols, `'()`, booleans and object identity.
- [[eqv?]] is like `eq?`, but it also considers numbers equal when they have the
  same exactness and value, and characters equal when they are the same character.
- [[equal?]] is like `eqv?`, but it also compares pairs, vectors, strings and
  bytevectors recursively by structure.

There are also type-specific comparisons for numbers ([[=]]), characters
([[char=?]]) and strings ([[string=?]]).

```scheme
(eq? '() '())                  ;=> #t
(eqv? 2 2)                     ;=> #t
(eqv? 2 2.0)                   ;=> #f
(= 2 2.0)                      ;=> #t
(eqv? "abc" "abc")             ;=> #f
(equal? "abc" "abc")           ;=> #t
(equal? '(1 #(2 "x")) (list 1 (vector 2 "x")))  ;=> #t
(eq? 100000000000 100000000000) ; unspecified
```

## Definitions

[[define]] binds a variable. The procedure shorthand `(define (name arg ...) body)`
is equivalent to binding a [[lambda]].

```scheme
(define pi 3.14159)
(define (area r) (* pi r r))
(define area2 (lambda (r) (* pi r r)))
(area 2)                 ;=> 12.56636
(= (area 2) (area2 2))   ;=> #t
```

[[define-values]] binds several variables from an expression that returns
multiple values. [[set!]] assigns to an existing binding.

```scheme
(define-values (q r) (floor/ 17 5))
(list q r)               ;=> (3 2)
(define counter 0)
(set! counter (+ counter 1))
counter                  ;=> 1
```

A `define` at the start of a body creates a local binding. Internal definitions
work like [[letrec*]], so they are visible to each other and are initialized in
order. See [[evaluation:]] for the precise rules.

```scheme
(define (hypot a b)
  (define (sq x) (* x x))
  (define sum (+ (sq a) (sq b)))
  (sqrt sum))
(hypot 3 4)              ;=> 5
```

## Procedures and closures

[[lambda]] creates a procedure. Procedures are first-class values and close over
the variables in scope where they are created. A closure refers to the variables
it captures rather than to copies of them, so if one closure changes a captured
variable with [[set!]], every other closure that captured it sees the new value.

```scheme
(define (make-counter)
  (let ((n 0))
    (lambda ()
      (set! n (+ n 1))
      n)))
(define c1 (make-counter))
(define c2 (make-counter))
(c1)                     ;=> 1
(c1)                     ;=> 2
(c2)                     ;=> 1
```

A procedure returns the value of the last expression in its body. Scheme has no
`return` statement, so to exit early you use a conditional or an escape
continuation.

### Arity

A parameter list can be fixed, have a rest parameter after a dot, or be a single
symbol that receives all arguments as a list. [[case-lambda]] dispatches on the
number of arguments. R7RS does not have keyword arguments.

```scheme
(define (f a b . rest) (list a b rest))
(f 1 2)                  ;=> (1 2 ())
(f 1 2 3 4)              ;=> (1 2 (3 4))
(define (g . all) all)
(g)                      ;=> ()
(g 1 2)                  ;=> (1 2)
((lambda args (length args)) 'a 'b 'c)  ;=> 3
(f 1)                    ;=> error
```

```scheme
(define greet
  (case-lambda
    (() (greet "world"))
    ((name) (string-append "hello, " name))
    ((greeting name) (string-append greeting ", " name))))
(greet)                  ;=> "hello, world"
(greet "ada")            ;=> "hello, ada"
(greet "hi" "ada")       ;=> "hi, ada"
```

[[apply]] calls a procedure with arguments taken from a list. Any arguments
between the procedure and the list are added to the front of the list.

```scheme
(apply + '(1 2 3))       ;=> 6
(apply max 0 '(3 9 2))   ;=> 9
(apply list 'a 'b '(c d)) ;=> (a b c d)
```

[[tail-calls:]] has more on parameter lists and tail calls.

## Local bindings

[[let]] binds variables in parallel, which means the init expressions cannot see
each other's bindings. [[let*]] binds them one after another. [[letrec]] and
[[letrec*]] make all the bindings visible to all the inits, which is what you need
for mutually recursive local procedures.

```scheme
(define x 10)
(let ((x 1) (y x)) (list x y))    ;=> (1 10)
(let* ((x 1) (y x)) (list x y))   ;=> (1 1)
(letrec ((even? (lambda (n) (if (= n 0) #t (odd? (- n 1)))))
         (odd?  (lambda (n) (if (= n 0) #f (even? (- n 1))))))
  (even? 100))                    ;=> #t
```

[[let-values]] and [[let*-values]] bind the results of multiple-value
expressions.

```scheme
(let-values (((q r) (truncate/ 17 5))
             ((a . rest) (values 1 2 3)))
  (list q r a rest))              ;=> (3 2 1 (2 3))
```

## Conditionals

[[if]] takes a test, a consequent and an optional alternative. Without an
alternative, a false test returns an unspecified value.

```scheme
(if (> 3 2) 'yes 'no)    ;=> yes
(if #f #f)               ; unspecified
```

[[cond]] tests a series of clauses in order, and an `else` clause at the end
handles every remaining case. A clause of the form `(test => proc)` passes the
test's value to *proc*, which is the usual way to look something up and then use
the result.

```scheme
(define (classify n)
  (cond ((< n 0) 'negative)
        ((= n 0) 'zero)
        (else 'positive)))
(classify -5)            ;=> negative
(classify 0)             ;=> zero
(cond ((assv 2 '((1 . one) (2 . two))) => cdr)
      (else 'none))      ;=> two
(cond ((memv 9 '(1 2)) => car)
      (else 'none))      ;=> none
```

[[case]] compares a value against literal data with [[eqv?]]. That works for
symbols, numbers and characters, but two strings with the same contents are
usually not `eqv?`, so `case` is not suitable for dispatching on strings.

```scheme
(define (kind c)
  (case c
    ((#\a #\e #\i #\o #\u) 'vowel)
    ((#\space #\newline) 'whitespace)
    (else 'other)))
(kind #\e)               ;=> vowel
(kind #\z)               ;=> other
(case "a" (("a") 'matched) (else 'not-matched))  ;=> not-matched
```

[[when]] and [[unless]] run a body for effect when the test is true or false.
[[and]] and [[or]] short-circuit, and they return the value that decided the
result instead of converting it to a boolean.

```scheme
(and 1 2 3)              ;=> 3
(and 1 #f 3)             ;=> #f
(and)                    ;=> #t
(or #f '() 3)            ;=> ()
(or)                     ;=> #f
(or (assq 'k '()) 'default)  ;=> default
```

## Iteration

Scheme has no `while` or `for` loop. Loops are written as recursive procedure
calls, and every implementation is required to execute calls in tail position
without growing the stack, so a tail-recursive loop runs in constant space.

```scheme
(define (count-up n)
  (let loop ((i 0))
    (if (< i n) (loop (+ i 1)) i)))
(count-up 1000000)       ;=> 1000000
```

The usual loop form is *named let*. `(let name ((var init) ...) body)` binds
*name* to a procedure whose parameters are the variables, and calls it with the
inits. Calling *name* in tail position starts the next iteration, and returning
a value ends the loop.

To build a list in a loop, the usual approach is to accumulate the elements with
[[cons]] and call [[reverse]] at the end.

```scheme
(define (evens-below n)
  (let loop ((i 0) (acc '()))
    (cond ((>= i n) (reverse acc))
          ((even? i) (loop (+ i 1) (cons i acc)))
          (else (loop (+ i 1) acc)))))
(evens-below 10)         ;=> (0 2 4 6 8)
```

[[do]] is a loop form that has variables, step expressions and an exit test.

```scheme
(do ((i 0 (+ i 1))
     (acc '() (cons (* i i) acc)))
    ((= i 5) (reverse acc)))     ;=> (0 1 4 9 16)
```

To iterate over a collection, you can use the higher-order procedures. [[map]]
and [[for-each]] accept several lists and stop at the end of the shortest one.

```scheme
(map (lambda (x) (* x x)) '(1 2 3))  ;=> (1 4 9)
(map + '(1 2 3) '(10 20 30))         ;=> (11 22 33)
(map + '(1 2 3) '(10 20))            ;=> (11 22)
(for-each (lambda (x) (display x)) '(1 2 3))  ;-| 123
```

R7RS-small itself has no `filter` or `fold`. Those and the rest of the common
list procedures, such as [[srfi-1:fold]], [[srfi-1:filter]], [[srfi-1:reduce]]
and [[srfi-1:delete]], are in [[srfi-1:]].

```scheme import=(srfi_1)
(filter odd? '(1 2 3 4 5))           ;=> (1 3 5)
(fold + 0 '(1 2 3 4))                ;=> 10
(fold cons '() '(1 2 3))             ;=> (3 2 1)
(iota 5)                             ;=> (0 1 2 3 4)
```

## Lists

A list is a chain of pairs that ends in `'()`. [[cons]] adds an element to the
front in constant time, and [[car]] and [[cdr]] return the first element and the
rest of the list. Lists are the default sequence type, but access by index takes
O(n) time. See [[lists:]].

```scheme
(define xs (list 1 2 3))
(cons 0 xs)              ;=> (0 1 2 3)
(car xs)                 ;=> 1
(cdr xs)                 ;=> (2 3)
(cadr xs)                ;=> 2
(length xs)              ;=> 3
(append xs '(4 5))       ;=> (1 2 3 4 5)
(list-ref xs 2)          ;=> 3
(reverse xs)             ;=> (3 2 1)
(memv 2 xs)              ;=> (2 3)
(car '())                ;=> error
```

Association lists, which are lists of pairs, are commonly used as small maps.
[[assq]], [[assv]] and [[assoc]] look up a key and return the whole pair, or `#f`
if the key is not present.

```scheme
(define colors '((red . "#f00") (green . "#0f0")))
(assq 'green colors)             ;=> (green . "#0f0")
(cdr (assq 'green colors))       ;=> "#0f0"
(assq 'blue colors)              ;=> #f
(assoc "b" '(("a" . 1) ("b" . 2)))  ;=> ("b" . 2)
```

## Vectors

Vectors are fixed-length arrays with constant-time indexed access. Indices are
exact integers starting at zero, and range arguments are half-open, `[start, end)`.
See [[vectors:]].

```scheme
(define v (make-vector 3 0))
(vector-set! v 0 'a)
v                        ;=> #(a 0 0)
(vector-ref #(1 2 3) 1)  ;=> 2
(vector-length #(1 2 3)) ;=> 3
(vector->list #(1 2 3 4) 1 3)    ;=> (2 3)
(vector-map * #(1 2 3) #(4 5 6)) ;=> #(4 10 18)
(vector-ref #(1 2 3) 3)  ;=> error
```

## Strings and characters

Strings are sequences of Unicode characters indexed by exact integers.
[[string-ref]] returns a character, which is written like `#\a`. Strings built
with [[make-string]], [[string]] or [[string-copy]] are mutable, but string
literals are immutable. See [[strings:]] and [[chars:]].

```scheme
(string-length "héllo")          ;=> 5
(string-ref "abc" 1)             ;=> #\b
(substring "hello world" 6 11)   ;=> "world"
(string-append "foo" "-" "bar")  ;=> "foo-bar"
(string->number "42")            ;=> 42
(string->number "forty-two")     ;=> #f
(number->string 255 16)          ;=> "ff"
(string->symbol "abc")           ;=> abc
(string-upcase "straße")         ;=> "STRASSE"
(string=? "a" "a")               ;=> #t
(string<? "apple" "banana")      ;=> #t
(char->integer #\A)              ;=> 65
```

R7RS-small has no string interpolation and no `format` procedure. You can build
output with [[string-append]], [[number->string]] or a string port, and
[[srfi-28:]] provides a minimal `format`.

```scheme
(define out (open-output-string))
(write 'point out)
(write-string " at " out)
(write (list 1 2) out)
(get-output-string out)          ;=> "point at (1 2)"
```

## Hash tables

R7RS-small does not include hash tables, so programs use [[srfi-69:]] (available
in Guile and chibi) or its successor [[srfi-125:]]. By default, keys are compared
with [[equal?]].

```scheme import=(srfi_69)
(define h (make-hash-table))
(hash-table-set! h 'apples 3)
(hash-table-set! h "pears" 5)
(hash-table-ref/default h 'apples 0)    ;=> 3
(hash-table-ref/default h "pears" 0)    ;=> 5
(hash-table-ref/default h 'kiwis 0)     ;=> 0
(hash-table-update!/default h 'apples (lambda (n) (+ n 1)) 0)
(hash-table-ref h 'apples)              ;=> 4
(hash-table-size h)                     ;=> 2
```

## Records

[[define-record-type]] defines a new disjoint type with a constructor, a
predicate, accessors and optional modifiers. Fields without a modifier are
read-only.

```scheme
(define-record-type point
  (make-point x y)
  point?
  (x point-x set-point-x!)
  (y point-y))
(define p (make-point 3 4))
(point? p)               ;=> #t
(point? '(3 4))          ;=> #f
(point-x p)              ;=> 3
(set-point-x! p 10)
(point-x p)              ;=> 10
(point-y '(3 4))         ;=> error
```

The standard does not define inheritance for record types or a printed
representation for records. See [[records:]].

## Quasiquote

[[quasiquote]] (written `` ` ``) quotes a structure that acts as a template.
Inside it, [[unquote]] (`,`) evaluates an expression and inserts the result, and
[[unquote-splicing]] (`,@`) inserts the elements of a list in place.

```scheme
(define n 3)
(define xs '(a b))
`(n is ,n)               ;=> (n is 3)
`(1 ,(+ 1 1) ,@xs end)   ;=> (1 2 a b end)
`(1 ,xs)                 ;=> (1 (a b))
`#(1 ,n)                 ;=> #(1 3)
`((key . ,n))            ;=> ((key . 3))
```

## Multiple values

A procedure can return several values with [[values]]. To receive them, the
caller uses [[call-with-values]], [[let-values]], [[define-values]] or `receive`
from [[srfi-8:]]. It is an error to return multiple values to a context that
expects a single value.

```scheme
(define (min-max xs)
  (values (apply min xs) (apply max xs)))
(min-max '(3 1 4 1 5))           ;=> (values 1 5)
(call-with-values (lambda () (min-max '(3 1 4))) list)  ;=> (1 4)
(let-values (((lo hi) (min-max '(3 1 4))))
  (- hi lo))                     ;=> 3
(exact-integer-sqrt 17)          ;=> (values 4 1)
```

## Errors and exceptions

[[error]] raises an error object carrying a message and a list of *irritants*.
[[raise]] raises any value. [[guard]] catches raised objects. It binds the object
to a variable and then tests clauses that look like `cond` clauses, and if no
clause matches, it raises the object again.

```scheme
(define (safe-div a b)
  (guard (e ((error-object? e)
             (list 'failed (error-object-message e) (error-object-irritants e))))
    (if (= b 0)
        (error "division by zero" a)
        (/ a b))))
(safe-div 10 4)          ;=> 5/2
(safe-div 1 0)           ;=> (failed "division by zero" (1))
```

```scheme
(guard (e ((symbol? e) (list 'caught e))
          ((string? e) (string-append "caught " e)))
  (raise 'oops))         ;=> (caught oops)
(guard (e ((string? e) 'string))
  (raise 42))            ;=> error
(guard (e (#t 'anything))
  (vector-ref (vector) 0))  ;=> anything
```

When an implementation detects an error such as `(car '())` or an unbound
variable, it usually raises an object that [[guard]] can catch, but the report
does not require it, and the object's type and message are
implementation-specific. [[with-exception-handler]] installs a handler that runs
without unwinding the stack, which is what you need for [[raise-continuable]] and
for logging. [[dynamic-wind]] runs cleanup code whenever control leaves a block.
[[errors:]] and [[exceptions:]] have the details.

## Parameters

A parameter is a procedure that holds a dynamically scoped value.
[[make-parameter]] creates one, and [[parameterize]] rebinds it for the dynamic
extent of a body. The old value is restored when the body exits, whether it
returns normally or not. The current output port is a parameter.

```scheme
(define indent (make-parameter 0))
(define (show-indent) (indent))
(show-indent)                    ;=> 0
(parameterize ((indent 4))
  (show-indent))                 ;=> 4
(show-indent)                    ;=> 0
```

An optional converter procedure validates or transforms each new value, including
the initial one.

```scheme
(define width (make-parameter 80 (lambda (x) (if (integer? x) x (error "bad width" x)))))
(parameterize ((width 120)) (width))   ;=> 120
(parameterize ((width 'wide)) (width)) ;=> error
```

See [[parameters:]].

## Macros

[[define-syntax]] with [[syntax-rules]] defines pattern-based macros. Each rule
consists of a pattern and a template, and `...` in either one repeats the
preceding element. The macros are *hygienic*, which means that identifiers
introduced by the template cannot capture or be captured by identifiers at the
use site.

```scheme
(define-syntax swap!
  (syntax-rules ()
    ((_ a b)
     (let ((tmp a))
       (set! a b)
       (set! b tmp)))))
(define tmp 1)
(define y 2)
(swap! tmp y)
(list tmp y)             ;=> (2 1)
```

The template's `tmp` is renamed, so swapping a user variable called `tmp` works.
Literals listed in the first argument of `syntax-rules` match only themselves, as
`in` does here.

```scheme
(define-syntax my-for
  (syntax-rules (in)
    ((_ x in lst body ...)
     (for-each (lambda (x) body ...) lst))))
(my-for n in '(1 2 3) (display (* n 10)) (display " "))  ;-| 10 20 30
```

A macro can be recursive by expanding into a use of itself.

```scheme
(define-syntax my-or
  (syntax-rules ()
    ((_) #f)
    ((_ e) e)
    ((_ e r ...) (let ((t e)) (if t t (my-or r ...))))))
(my-or #f 2 (car '()))   ;=> 2
(let ((t 5)) (my-or #f t))  ;=> 5
```

`syntax-rules` is the only macro system in R7RS-small. Procedural macro systems
such as `syntax-case` and `er-macro-transformer` are implementation extensions.
See [[macros:]] and
[[macro-ref:]].

## Continuations

[[call/cc]] captures the rest of the computation as a procedure. Calling it
abandons the current computation and returns to the capture point with the given
values. It is most often used for a non-local exit.

```scheme
(define (find-first pred lst)
  (call/cc
    (lambda (return)
      (for-each (lambda (x) (when (pred x) (return x))) lst)
      #f)))
(find-first even? '(1 3 4 5 6))  ;=> 4
(find-first even? '(1 3 5))      ;=> #f
```

Continuations are re-entrant, so a continuation can be invoked after the
`call/cc` that created it has returned. Generators and coroutines are built this
way. [[dynamic-wind]] runs code when control leaves a region and when it
re-enters it. For error handling, [[guard]] is usually a better fit than
`call/cc`. See [[continuations:]].

## Lazy evaluation

[[delay]] makes a promise, and [[force]] evaluates it the first time and caches
the result. [[delay-force]] lets iterative lazy algorithms run in constant space.
Streams are provided by [[srfi-41:]].

```scheme
(define count 0)
(define p (delay (begin (set! count (+ count 1)) (* 6 7))))
(force p)                ;=> 42
(force p)                ;=> 42
count                    ;=> 1
```

## Input and output

All input and output goes through ports. [[display]] writes output meant for
people to read, and [[write]] writes output that [[read]] can parse back.

```scheme
(display "a\"b")         ;-| a"b
(write "a\"b")           ;-| "a\"b"
(write '(1 "two" #\3))   ;-| (1 "two" #\3)
(display #\3)            ;-| 3
```

String ports let you read from a string or write to one.

```scheme
(read (open-input-string "(1 2 . (3))"))         ;=> (1 2 3)
(read-line (open-input-string "first\nsecond"))  ;=> "first"
(let ((p (open-input-string "")))
  (eof-object? (read-char p)))                   ;=> #t
```

For files, use [[call-with-output-file]], [[with-input-from-file]] and
[[open-input-file]]. See [[ports:]] and [[io:]].

## Libraries and programs

Code is organized into libraries. A library has a name (a list of identifiers
and integers), declares what it exports and imports, and contains definitions.
[[define-library]] is not an expression and cannot be evaluated at a REPL by
`eval`, so a library normally lives in its own file.

```scheme no-test
;; file: geometry/shapes.sld
(define-library (geometry shapes)
  (export make-circle circle-area)
  (import (scheme base) (scheme inexact))
  (begin
    (define-record-type circle (make-circle r) circle? (r circle-r))
    (define (circle-area c)
      (* (acos -1) (circle-r c) (circle-r c)))))
```

A *program* is a file that starts with one or more [[import]] declarations
followed by definitions and expressions. A program can use only what it imports,
and even `define` and `+` come from `(scheme base)`.

```scheme no-test
;; file: main.scm
(import (scheme base)
        (scheme write)
        (prefix (geometry shapes) geo:))

(display (geo:circle-area (geo:make-circle 2)))
(newline)
```

Import sets can be filtered with `only`, `except`, `prefix` and `rename`.
[[cond-expand]] selects code depending on the implementation or on which
libraries are available. The following table lists the standard libraries.

| library | contents |
|---|---|
| `(scheme base)` | core syntax, numbers, lists, strings, vectors, bytevectors, control, exceptions, parameters, ports |
| `(scheme case-lambda)` | [[case-lambda]] |
| `(scheme char)` | Unicode character and string case operations |
| `(scheme complex)` | complex number accessors |
| `(scheme cxr)` | `caddr` and the other three- and four-level accessors |
| `(scheme eval)` | [[eval]], [[environment]] |
| `(scheme file)` | file ports, [[file-exists?]], [[delete-file]] |
| `(scheme inexact)` | [[sqrt]], [[exp]], [[sin]] and other transcendental functions |
| `(scheme lazy)` | [[delay]], [[force]], [[delay-force]] |
| `(scheme load)` | [[load]] |
| `(scheme process-context)` | [[command-line]], [[exit]], environment variables |
| `(scheme read)` | [[read]] |
| `(scheme repl)` | [[interaction-environment]] |
| `(scheme time)` | [[current-second]], [[current-jiffy]] |
| `(scheme write)` | [[write]], [[display]] |
| `(scheme r5rs)` | the R5RS names, for old code |

See [[modules:]] and [[library-ref:]]. The [[libraries:]] index lists every
identifier, grouped by library.
