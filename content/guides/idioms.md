---
title: Idioms and Conventions
summary: Naming conventions, data representation, building lists and strings, optional arguments, assertions, multiple values, private helpers.
group: Language
order: 8
---

Scheme programmers follow a number of conventions, and the standard libraries
and SRFIs follow them too. None of them is enforced, so code that ignores
them still works, but it will look unfamiliar to other Scheme programmers.

## Naming

Identifiers are case-sensitive and may contain most punctuation characters. They
are written in lowercase with hyphens between words, as in `string-index` (rather
than `stringIndex`). By convention, punctuation in a name tells you something
about what it names:

| pattern | meaning | examples |
|---|---|---|
| `name?` | predicate; returns a boolean | `pair?`, `string=?`, `char-alphabetic?` |
| `name!` | mutates an argument or global state; result usually unspecified | `set-car!`, `vector-fill!`, `string-copy!` |
| `a->b` | converts an *a* to a *b* | `list->vector`, `string->number`, `exact->inexact` |
| `name*` | a variant of `name`, often sequential or taking a list | `let*`, `letrec*`, `cons*` (SRFI 1) |
| `%name` | internal or low-level; not for general use | implementation internals |
| `<name>` | a record type name | `(define-record-type <point> …)` |
| `make-name` | constructor | `make-vector`, `make-string`, `make-parameter` |
| `type-field` | record accessor | `point-x`, `error-object-message` |
| `set-type-field!`, `type-field-set!` | record modifier (both orders are common) | `set-point-x!`, `point-x-set!` |
| `call-with-name` | calls a procedure with a resource for its extent | `call-with-port`, `call-with-output-string` |
| `with-name` | runs a thunk in a modified dynamic context | `with-exception-handler`, `with-input-from-file` |
| `name/variant` | "with": a variant distinguished by the suffix | `call/cc`, `hash-table-ref/default`, `floor/` |
| `name-ci` | case-insensitive | `string-ci=?`, `char-ci<?`, `include-ci` |
| `current-name` | a parameter object | `current-output-port` |
| `*name*` | a global variable (Lisp "earmuffs"); less common in Scheme | |

Names of procedures that operate on a type usually begin with the type name, as
in `string-length`, `vector-ref` and `hash-table-set!`. The list operations are the
exception. For historical reasons they have no prefix (`length`, `append`,
`reverse`, `map`).

Procedures that return "a value or nothing" use `#f` to mean nothing. For
example, [[assq]] returns the matching pair or `#f`, [[member]] returns a tail of
the list or `#f`, and [[string->number]] returns a number or `#f`. You can test the
result directly:

```scheme
(define (port-from-config alist)
  (cond ((assq 'port alist) => cdr)
        (else 8080)))

(port-from-config '((host . "a") (port . 9000)))   ;=> 9000
(port-from-config '((host . "a")))                 ;=> 8080
```

These procedures return the pair or tail instead of the value so that the caller
can tell "found, and the value is `#f`" apart from "not found".

## Choosing a data representation

| representation | use for | notes |
|---|---|---|
| association list | small maps, maps built functionally, ordered or duplicate keys | O(n) lookup; extend by consing a new pair, which shadows older entries |
| hash table | large or frequently updated maps | not in R7RS-small; use [[srfi-69:]] or [[srfi-125:]] |
| record | values with a fixed set of named fields | [[define-record-type]] creates a disjoint type with a predicate |
| vector | fixed-size indexed data, tuples in tight code | O(1) access; fields named only by position |
| list | sequences processed front to back | O(1) prepend, O(n) everything else |

Scheme programmers use association lists for maps much larger than those for
which other languages would use a map type. Association lists are persistent,
which means that adding a binding does not change the old list.

```scheme
(define defaults '((color . red) (size . 10)))
(define custom (cons '(size . 12) defaults))   ; shadows, does not mutate

(cdr (assq 'size custom))     ;=> 12
(cdr (assq 'size defaults))   ;=> 10
(cdr (assq 'color custom))    ;=> red
```

Prefer records to lists or vectors when you need an ad-hoc struct. Expressions
like `(car p)` and `(vector-ref p 2)` say nothing about what the field means,
and a record's predicate distinguishes it from every other type:

```scheme
(define-record-type <point>
  (make-point x y)
  point?
  (x point-x)
  (y point-y set-point-y!))

(define p (make-point 1 2))
(point-x p)          ;=> 1
(point? p)           ;=> #t
(point? (vector 1 2)) ;=> #f
(vector? p)          ;=> #f
```

Where other languages use an enumeration, Scheme code usually uses symbols, which
you can compare with [[eq?]] and dispatch on with [[case]].

## Building lists

### Accumulate and reverse

Lists grow at the front, so a loop that produces a list conses each element onto
an accumulator and then reverses the accumulator once at the end:

```scheme
(define (evens-squared lst)
  (let loop ((xs lst) (acc '()))
    (cond ((null? xs) (reverse acc))
          ((even? (car xs)) (loop (cdr xs) (cons (square (car xs)) acc)))
          (else (loop (cdr xs) acc)))))

(evens-squared '(1 2 3 4 5 6))   ;=> (4 16 36)
(evens-squared '())              ;=> ()
```

The recursive call to `loop` is a tail call, so the loop runs in constant stack
space. Because [[reverse]] is called only once, the whole procedure is O(n).

### Do not append in a loop

`(append acc (list x))` copies `acc` on every iteration, which makes the loop
O(n²):

```scheme no-test
;; quadratic
(let loop ((xs lst) (acc '()))
  (if (null? xs)
      acc
      (loop (cdr xs) (append acc (list (f (car xs)))))))
```

Accumulate in reverse instead, or use [[map]] when the transformation is
element-wise. If you are building a list from several pieces, collect the pieces
and call `append` once with `(apply append pieces)`.

### Non-tail recursion

The direct recursive form is also idiomatic, and often clearer. It uses stack
proportional to the list length, which is fine for lists of ordinary size in
implementations with growable stacks (Guile, chibi and most others):

```scheme
(define (evens-squared* lst)
  (cond ((null? lst) '())
        ((even? (car lst)) (cons (square (car lst)) (evens-squared* (cdr lst))))
        (else (evens-squared* (cdr lst)))))

(evens-squared* '(1 2 3 4))   ;=> (4 16)
```

### Folds

A fold expresses a loop that threads an accumulator through a list. R7RS-small
has no fold procedure, so the standard ones are [[srfi-1:fold]] and
[[srfi-1:fold-right]] from SRFI 1. `fold` passes the element to the procedure first
and the accumulator second:

```scheme import=(srfi_1)
(fold + 0 '(1 2 3))                           ;=> 6
(fold cons '() '(1 2 3))                      ;=> (3 2 1)
(fold-right cons '() '(1 2 3))                ;=> (1 2 3)
(fold (lambda (x best) (max x best)) 0 '(3 9 4))   ;=> 9
```

A fold works well when the loop body is a single combining step. When the loop
has several exits or several accumulators, a named [[let]] is usually clearer.

## Building strings

[[string-append]] allocates a new string each time, so appending in a loop is
quadratic. A better approach is to write to a string port and extract the result
once at the end:

```scheme
(define (join strings sep)
  (let ((out (open-output-string)))
    (let loop ((ss strings) (first #t))
      (when (pair? ss)
        (unless first (write-string sep out))
        (write-string (car ss) out)
        (loop (cdr ss) #f)))
    (get-output-string out)))

(join '("a" "b" "c") ", ")   ;=> "a, b, c"
(join '("a") ", ")           ;=> "a"
(join '() ", ")              ;=> ""
```

String ports also let any procedure that writes to a port produce a string,
including [[write]] for converting a datum to its printed form:

```scheme
(define (->string obj)
  (let ((out (open-output-string)))
    (write obj out)
    (get-output-string out)))

(->string '(1 "two" #\3))   ;=> "(1 \"two\" #\\3)"
```

If you already have a list of pieces, `(apply string-append pieces)` makes only
one allocation. Strings in R7RS are mutable, but programs rarely build them with
[[string-set!]], because implementations that store strings as UTF-8 may make
indexed access and mutation slower than O(1).

## Optional and keyword arguments

[[case-lambda]] dispatches on argument count and is the idiomatic way to give
parameters defaults:

```scheme
(define read-config
  (case-lambda
    ((name)       (read-config name 'json #f))
    ((name fmt)   (read-config name fmt #f))
    ((name fmt strict?) (list name fmt strict?))))

(read-config "app")                 ;=> ("app" json #f)
(read-config "app" 'toml)           ;=> ("app" toml #f)
(read-config "app" 'toml #t)        ;=> ("app" toml #t)
(read-config)                       ;=> error
```

For one or two trailing optional arguments, a rest parameter also works:

```scheme
(define (greet name . opt)
  (let ((greeting (if (pair? opt) (car opt) "hello")))
    (string-append greeting ", " name)))

(greet "ann")          ;=> "hello, ann"
(greet "ann" "hi")     ;=> "hi, ann"
(greet "ann" "hi" 3)   ;=> "hi, ann"
```

The last line shows the weakness of this approach. Extra arguments are silently
ignored unless the procedure checks for them, whereas `case-lambda` raises an
error.

R7RS has no keyword arguments. Code that needs many options takes an
association list or a record, or uses [[parameterize]] for settings that apply
to a whole dynamic extent, such as the output port, a precision or a logging
level. Guile (through `lambda*` and `define*` with `#:key`) and several other
implementations support keyword arguments, but they are not portable.

## Assertions and argument checks

R7RS-small has no `assert`. You can write a short macro that includes the
failed expression in the error message:

```scheme
(define-syntax assert
  (syntax-rules ()
    ((_ expr)
     (unless expr (error "assertion failed" 'expr)))))

(define (average xs)
  (assert (pair? xs))
  (/ (apply + xs) (length xs)))

(average '(1 2 3 6))   ;=> 3
(average '())          ;=> error
(guard (e (#t (error-object-irritants e)))
  (average '()))       ;=> ((pair? xs))
```

A common practice is to check arguments at public entry points and let internal
procedures assume their input is valid. Errors from primitives such as `(car '())`
are "it is an error" cases, and their messages vary between implementations
([[errors:]]). An explicit check gives a message that names your procedure.

## Multiple values versus lists

[[values]] returns several results without allocating a container. It suits a
procedure that has a small, fixed number of results which the caller immediately
binds to names:

```scheme
(define (min-max xs)
  (let loop ((xs (cdr xs)) (lo (car xs)) (hi (car xs)))
    (if (null? xs)
        (values lo hi)
        (loop (cdr xs) (min lo (car xs)) (max hi (car xs))))))

(min-max '(3 1 4 1 5))   ;=> (values 1 5)

(let-values (((lo hi) (min-max '(3 1 4 1 5))))
  (- hi lo))             ;=> 4

(call-with-values (lambda () (floor/ 7 2)) list)   ;=> (3 1)
```

When the results are data, return a list or a record instead. That is the case
when their number varies, when they are stored, or when they are passed on to
other procedures. Multiple values are not first-class objects. You cannot store
them in a variable, and passing them to a continuation that expects one value is
an error:

```scheme no-test
(+ 1 (values 2 3))   ; it is an error; some implementations use the first value
```

R7RS provides [[let-values]], [[let*-values]], [[define-values]] and
[[call-with-values]] for receiving multiple values, and [[srfi-8:]] adds `receive`.

## Private helpers

In a library, a helper is private if the library does not export it
([[modules:]]). Scheme has no other form of access control, and none is needed.

Inside a single procedure, internal definitions keep helpers local and give them
access to the procedure's arguments:

```scheme
(define (word-count s)
  (define (space? c) (char=? c #\space))
  (define (count i in-word n)
    (cond ((= i (string-length s)) (if in-word (+ n 1) n))
          ((space? (string-ref s i)) (count (+ i 1) #f (if in-word (+ n 1) n)))
          (else (count (+ i 1) #t n))))
  (count 0 #f 0))

(word-count "the quick  brown fox")   ;=> 4
(word-count "")                       ;=> 0
(word-count "   ")                    ;=> 0
```

Internal definitions must come before the body's expressions. They work like
[[letrec*]], so each definition may refer to the ones before it, and all of them
may refer to each other inside lambda bodies.
