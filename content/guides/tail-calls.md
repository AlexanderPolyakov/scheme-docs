---
title: Procedures and Tail Calls
summary: Parameter lists and arity, proper tail recursion and tail positions, loops with named let and do, and higher-order procedures.
group: Language
order: 3
spec: [R7RS §3.5, §4.1.4, §4.2.9](https://small.r7rs.org/attachment/r7rs.pdf)
---

Procedures are created by [[lambda]] (or the `define` shorthand) and
[[case-lambda]]. Scheme has no separate loop construct at its core. Iteration is
written as a procedure that calls itself in *tail position*, and the language
guarantees that such calls run in constant space.

## Parameter lists

The parameter list of a `lambda`, called its *formals*, can be written in any of
the three forms in this table.

| formals | accepts | binds |
|---|---|---|
| `(a b c)` | exactly 3 arguments | each to one argument |
| `(a b . rest)` | 2 or more | `rest` to a newly allocated list of the extra arguments |
| `args` | any number | `args` to a newly allocated list of all arguments |

The `define` shorthand accepts the same forms, as in `(define (f a b . rest) ...)`
and `(define (g . args) ...)`. Calling a procedure with the wrong number of
arguments is an error, and both test implementations raise an exception.

```scheme
(define (two a b) (list a b))
(define (at-least-one a . more) (list a more))
(define (any-number . all) all)
(two 1 2)                     ;=> (1 2)
(at-least-one 1)              ;=> (1 ())
(at-least-one 1 2 3)          ;=> (1 (2 3))
(any-number)                  ;=> ()
(two 1)                       ;=> error
(two 1 2 3)                   ;=> error
```

The rest list is freshly allocated, so mutating it does not affect the caller,
even when the arguments came from [[apply]].

### case-lambda

[[case-lambda]] builds a procedure with one clause per arity. When the procedure
is called, the first clause whose formals accept that number of arguments is
run. Clauses may use rest formals, so the most general clause should come last.

```scheme
(define range
  (case-lambda
    ((end) (range 0 end 1))
    ((start end) (range start end 1))
    ((start end step)
     (let loop ((i start) (acc '()))
       (if (>= i end)
           (reverse acc)
           (loop (+ i step) (cons i acc)))))))
(range 4)                     ;=> (0 1 2 3)
(range 2 5)                   ;=> (2 3 4)
(range 0 10 3)                ;=> (0 3 6 9)
(range)                       ;=> error
```

This is the standard way to write optional arguments with default values. R7RS
has no keyword arguments, so when a procedure needs many options you can pass an
association list or a record instead.

### Arity is not introspectable

R7RS has no procedure to query a procedure's arity or name. [[procedure?]] is the
only standard predicate.

## Proper tail recursion

A call is a *tail call* if it is in *tail position*, which means that the
calling procedure has nothing left to do except return the callee's result.
R7RS requires implementations to be *properly tail-recursive*. A tail call
reuses the caller's frame, so an unbounded number of active tail calls runs in
bounded space. This applies to all tail calls, including calls to other
procedures, mutual recursion and calls through variables as well as
self-recursion.

```scheme
(define (count-down n)
  (if (= n 0)
      'done
      (count-down (- n 1))))  ; tail call
(count-down 1000000)          ;=> done
```

Compare this with a call whose result is still needed:

```scheme
(define (len xs)
  (if (null? xs)
      0
      (+ 1 (len (cdr xs)))))  ; not a tail call: + runs after it returns
(len '(a b c))                ;=> 3
```

`len` uses stack space proportional to the length of the list, and the limit
varies between implementations. Guile grows its stack on demand and handles a
million-element list, while chibi reports
"out of stack space" somewhere between 100,000 and 300,000 frames by default.
The tail-recursive version carries the count in an argument:

```scheme
(define (len xs)
  (let loop ((xs xs) (n 0))
    (if (null? xs) n (loop (cdr xs) (+ n 1)))))
(len '(a b c))                ;=> 3
```

### Tail positions

An expression is in tail position if it is the last thing evaluated in a
procedure body and its value is returned directly. In each form below, the
marked expression is in tail position when the whole form is:

| form | tail position |
|---|---|
| `(lambda formals def ... expr ... last)` | `last` (always, since the body is a procedure body) |
| `(if test then else)` | `then` and `else` |
| `(cond (test e ... last) ...)` | `last` of each clause; the receiver call in `(test => proc)` |
| `(case key ((d ...) e ... last) ...)` | `last` of each clause; the receiver call with `=>` |
| `(and e ... last)` | `last` |
| `(or e ... last)` | `last` |
| `(when test e ... last)`, `(unless test e ... last)` | `last` |
| `(let bindings e ... last)` and `let*`, `letrec`, `letrec*`, named `let` | `last` |
| `(let-values ...)`, `(let*-values ...)` | `last` of the body |
| `(let-syntax ...)`, `(letrec-syntax ...)` | `last` of the body |
| `(begin e ... last)` | `last` |
| `(do (specs) (test r ... last) body)` | `last` of the result expressions |
| `(case-lambda (formals e ... last) ...)` | `last` of each clause |

The test of an `if`, the non-final operands of `and`/`or`, the initializers of a
`let`, and every operand of a procedure call are not in tail position.

Some procedures are also required to call their argument as a tail call.
[[apply]] and [[call/cc]] call their procedure argument in tail position, and
[[call-with-values]] calls its consumer in tail position.

### Not in tail position

Forms that must do work after their body returns do not put the body in tail
position:

- [[dynamic-wind]]: the after thunk runs when the body returns.
- [[parameterize]]: the parameter is restored after the body.
- [[guard]] and [[with-exception-handler]]: the handler stays installed for the
  dynamic extent of the body.
- Any call wrapped in another call, such as `(cons x (f y))` or `(+ 1 (f y))`.

A loop that recurs inside `guard` or `parameterize` grows the stack on every
iteration. To avoid that, move the `guard` outside the loop, or catch the
exception inside one iteration and make the recursive call outside the `guard`:

```scheme
(define (parse-all strs)
  (let loop ((strs strs) (acc '()))
    (if (null? strs)
        (reverse acc)
        (let ((v (guard (e (#t 'invalid))
                   (or (string->number (car strs)) (raise 'nan)))))
          (loop (cdr strs) (cons v acc))))))   ; tail call, outside guard
(parse-all '("1" "x" "3"))    ;=> (1 invalid 3)
```

## Loops

### Named let

`(let name ((var init) ...) body)` binds *name*, within *body*, to a procedure
whose parameters are the *var*s, then calls it with the *init*s. Calling *name*
in tail position starts the next iteration with new values, and returning a
value from the body ends the loop. Named `let` is the general loop form, and it
covers the uses of `while`, `for` and early `break` in other languages.

```scheme
(define (index-of x vec)
  (let loop ((i 0))
    (cond ((= i (vector-length vec)) #f)
          ((equal? (vector-ref vec i) x) i)    ; break with a value
          (else (loop (+ i 1))))))
(index-of 'c #(a b c d))      ;=> 2
(index-of 'z #(a b c d))      ;=> #f
```

The loop procedure is an ordinary closure. It can be passed to other procedures,
and it can be called from a non-tail position, which makes the loop recursive
rather than iterative.

```scheme
(define (flatten tree)
  (let walk ((t tree) (acc '()))
    (cond ((null? t) acc)
          ((pair? t) (walk (car t) (walk (cdr t) acc)))   ; inner call is not a tail call
          (else (cons t acc)))))
(flatten '(1 (2 (3 4)) ((5))))  ;=> (1 2 3 4 5)
```

### do

[[do]] takes variable specs `(var init step)`, an exit clause `(test result ...)`
and a body that is run for its effects. On each iteration the test is evaluated
first. If it is false, the body runs and every variable is rebound to the value
of its step. A variable without a step keeps its value. If there are no result
expressions, the value of the `do` is unspecified.

```scheme
(do ((i 0 (+ i 1))
     (sum 0 (+ sum i)))
    ((= i 5) sum))            ;=> 10
(let ((v (make-vector 4)))
  (do ((i 0 (+ i 1)))
      ((= i 4) v)
    (vector-set! v i (* i i))))   ;=> #(0 1 4 9)
```

The steps are all computed from the old values before any variable is rebound,
as with the arguments of a procedure call. `do` is defined in terms of named `let`, so each iteration
gets fresh bindings.

### Accumulate and reverse

Building a list front to back with [[append]] takes quadratic time. The usual
approach is to cons each element onto an accumulator, which builds the list
back to front, and then call [[reverse]] once at the end:

```scheme
(define (squares-of-evens xs)
  (let loop ((xs xs) (acc '()))
    (cond ((null? xs) (reverse acc))
          ((even? (car xs)) (loop (cdr xs) (cons (* (car xs) (car xs)) acc)))
          (else (loop (cdr xs) acc)))))
(squares-of-evens '(1 2 3 4 5 6))  ;=> (4 16 36)
(squares-of-evens '())             ;=> ()
```

The non-tail-recursive version is shorter and returns the list in order, at the
cost of stack depth proportional to the length:

```scheme
(define (squares-of-evens xs)
  (cond ((null? xs) '())
        ((even? (car xs)) (cons (* (car xs) (car xs)) (squares-of-evens (cdr xs))))
        (else (squares-of-evens (cdr xs)))))
(squares-of-evens '(1 2 3 4 5 6))  ;=> (4 16 36)
```

Both versions are idiomatic, but for lists of unbounded length you should use
the accumulator version.

## Mutual recursion

Tail calls between different procedures are also constant-space, so a state
machine can be written as a set of procedures that call each other, one per
state.

```scheme
(define (count-words str)
  (define n (string-length str))
  (define (between i count)                 ; state: outside a word
    (cond ((= i n) count)
          ((char=? (string-ref str i) #\space) (between (+ i 1) count))
          (else (in-word (+ i 1) (+ count 1)))))
  (define (in-word i count)                 ; state: inside a word
    (cond ((= i n) count)
          ((char=? (string-ref str i) #\space) (between (+ i 1) count))
          (else (in-word (+ i 1) count))))
  (between 0 0))
(count-words "  the quick  brown fox ")    ;=> 4
(count-words "")                           ;=> 0
```

```scheme
(define (my-even? n) (if (= n 0) #t (my-odd? (- n 1))))
(define (my-odd? n) (if (= n 0) #f (my-even? (- n 1))))
(my-even? 1000001)            ;=> #f
```

## Higher-order procedures

Procedures are values. The standard library takes procedures as arguments in
[[map]], [[for-each]], [[vector-map]], [[vector-for-each]], [[string-map]],
[[string-for-each]], [[apply]], [[call-with-values]], [[dynamic-wind]] and the
`member`/`assoc` comparators.

`map` and `for-each` accept several lists and stop at the end of the shortest
one. `map` may apply its procedure to the elements in any order, but `for-each`
goes from left to right and returns an unspecified value.

```scheme
(map cons '(a b c) '(1 2 3))       ;=> ((a . 1) (b . 2) (c . 3))
(map (lambda (x y) (* x y)) '(1 2 3) '(4 5))   ;=> (4 10)
(vector-map + #(1 2) #(10 20))     ;=> #(11 22)
(string-map char-upcase "abc")     ;=> "ABC"
(let ((sum 0))
  (for-each (lambda (x) (set! sum (+ sum x))) '(1 2 3))
  sum)                             ;=> 6
```

Procedures can also return procedures:

```scheme
(define (compose . fs)
  (if (null? fs)
      (lambda (x) x)
      (lambda (x) ((car fs) ((apply compose (cdr fs)) x)))))
(define (adder n) (lambda (x) (+ x n)))
((compose (adder 1) (adder 10)) 0) ;=> 11
((compose) 'unchanged)             ;=> unchanged
(map (adder 100) '(1 2 3))         ;=> (101 102 103)
```

R7RS-small has no `fold`, `filter`, `reduce` or `compose`. [[srfi-1:]] provides
the first three, `compose` is easy to define as shown above, and [[srfi-26:]] provides `cut` for partial application.

```scheme import=(srfi_1)
(fold + 0 '(1 2 3))                ;=> 6
(fold cons '() '(1 2 3))           ;=> (3 2 1)
(fold-right cons '() '(1 2 3))     ;=> (1 2 3)
(filter even? '(1 2 3 4))          ;=> (2 4)
(reduce max #f '(3 9 2))           ;=> 9
(reduce max #f '())                ;=> #f
```

### apply

`(apply proc arg ... list)` calls *proc* with the *arg*s followed by the
elements of *list*, and the last argument must be a list. You use `apply` to
pass a computed argument list, or to spread a list into a variadic procedure.

```scheme
(apply + '(1 2 3))                 ;=> 6
(apply + 1 2 '(3))                 ;=> 6
(apply max '(4 1 7))               ;=> 7
(apply string-append (map symbol->string '(a b c)))  ;=> "abc"
(apply + 1 2)                      ;=> error
(apply min '())                    ;=> error
```

Implementations limit the number of arguments a call can take, and `apply` on a
very long list can exceed that limit. To combine the elements of a long list,
use a fold rather than `(apply + long-list)`.
