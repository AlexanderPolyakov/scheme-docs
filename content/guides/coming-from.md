---
title: Coming from Other Languages
summary: Rosetta tables from Python, JavaScript, Elixir, Rust, Clojure and Common Lisp, and the Scheme behaviours that surprise newcomers.
group: Getting started
order: 3
---

This page shows equivalent constructs from other languages side by side, and then
describes the places where Scheme behaves differently from what experience with
those languages suggests. The Scheme column uses R7RS-small, and entries marked
*SRFI n* need `(import (srfi n))`.

## From Python and JavaScript

| construct | Python | JavaScript | Scheme |
|---|---|---|---|
| variable | `x = 1` | `let x = 1` | `(define x 1)` |
| reassign | `x = 2` | `x = 2` | `(set! x 2)` |
| function | `def f(a, b): return a + b` | `function f(a, b) { return a + b }` | `(define (f a b) (+ a b))` |
| anonymous function | `lambda x: x * 2` | `x => x * 2` | `(lambda (x) (* x 2))` |
| variadic | `def f(*args)` | `function f(...args)` | `(define (f . args) ...)` |
| default argument | `def f(x=0)` | `function f(x = 0)` | [[case-lambda]] or a rest argument |
| spread / splat | `f(*xs)` | `f(...xs)` | `(apply f xs)` |
| local scope | (function body) | `{ let y = 2; ... }` | `(let ((y 2)) ...)` |
| conditional | `a if c else b` | `c ? a : b` | `(if c a b)` |
| if / elif / else | `if ...: elif ...: else:` | `if {} else if {} else {}` | [[cond]] |
| switch | `match x: case 1:` | `switch (x) { case 1: }` | [[case]] |
| logical | `a and b`, `a or b`, `not a` | `a && b`, `a \|\| b`, `!a` | `(and a b)`, `(or a b)`, `(not a)` |
| null / none | `None` | `null`, `undefined` | `#f` or `'()` by convention; no null |
| equality | `==`, `is` | `===`, `Object.is` | [[equal?]], [[eqv?]], [[eq?]] |
| integer division | `7 // 2` | `Math.floor(7 / 2)` | `(floor-quotient 7 2)` |
| list / array | `[1, 2, 3]` | `[1, 2, 3]` | `(list 1 2 3)` or `(vector 1 2 3)` |
| index | `xs[i]` | `xs[i]` | `(vector-ref v i)`, `(list-ref xs i)` |
| length | `len(xs)` | `xs.length` | [[length]], [[vector-length]], [[string-length]] |
| append | `xs + ys` | `[...xs, ...ys]` | `(append xs ys)` |
| map / filter | `[f(x) for x in xs if p(x)]` | `xs.filter(p).map(f)` | `(map f (filter p xs))` (*SRFI 1* `filter`) |
| reduce | `functools.reduce(f, xs, 0)` | `xs.reduce(f, 0)` | `(fold f 0 xs)` (*SRFI 1*; argument order differs) |
| dict / object | `{"a": 1}` | `{a: 1}`, `new Map()` | association list, or *SRFI 69* / *SRFI 125* hash table |
| loop | `for i in range(10):` | `for (let i = 0; i < 10; i++)` | named [[let]] or [[do]] |
| while | `while c:` | `while (c)` | named `let` with a test |
| string format | `f"{x} items"` | `` `${x} items` `` | `(string-append (number->string x) " items")` |
| print | `print(x)` | `console.log(x)` | `(display x) (newline)` |
| exception | `raise ValueError("bad")` | `throw new Error("bad")` | `(error "bad" irritant ...)` |
| try / except | `try: ... except E as e:` | `try {} catch (e) {}` | [[guard]] |
| finally | `finally:` | `finally {}` | [[dynamic-wind]] |
| record / class | `@dataclass class P:` | `class P {}` | [[define-record-type]] |
| import | `import m` | `import m from "m"` | `(import (m))` |
| tuple return | `return a, b` | `return [a, b]` | `(values a b)` |
| destructure | `a, b = f()` | `const [a, b] = f()` | `(let-values (((a b) (f))) ...)` |

## From Elixir and Rust

| construct | Elixir | Rust | Scheme |
|---|---|---|---|
| binding | `x = 1` | `let x = 1;` | `(define x 1)` or `(let ((x 1)) ...)` |
| mutable binding | rebinding | `let mut x = 1; x = 2;` | every binding is mutable with [[set!]] |
| function | `def f(a), do: a + 1` | `fn f(a: i64) -> i64 { a + 1 }` | `(define (f a) (+ a 1))` |
| closure | `fn x -> x * 2 end` | `\|x\| x * 2` | `(lambda (x) (* x 2))` |
| multiple clauses by arity | `def f(a)`, `def f(a, b)` | (none) | [[case-lambda]] |
| pattern match on data | `case x do {:ok, v} -> ...` | `match x { Some(v) => ... }` | [[cond]] with predicates; no destructuring in R7RS |
| atom / enum tag | `:ok` | `Ok`, enum variant | symbol `'ok` |
| tagged result | `{:ok, v}` / `{:error, e}` | `Result<T, E>` | a value or `#f`; or [[raise]] |
| option | `nil` | `Option<T>` | `#f` for "no value" |
| pipeline | `x \|> f() \|> g()` | method chain | `(g (f x))`; *SRFI 197* `chain` |
| list | `[1, 2, 3]` (linked) | `vec![1, 2, 3]` | `(list 1 2 3)`; `(vector 1 2 3)` |
| cons / prepend | `[h \| t]` | `v.insert(0, h)` | `(cons h t)` |
| head / tail | `hd(l)`, `tl(l)` | `v[0]`, `&v[1..]` | `(car l)`, `(cdr l)` |
| enumerate a range | `Enum.map(0..9, f)` | `(0..10).map(f)` | `(map f (iota 10))` (*SRFI 1*) |
| fold | `Enum.reduce(l, 0, f)` | `iter.fold(0, f)` | `(fold f 0 l)` (*SRFI 1*) |
| map / HashMap | `%{a: 1}` | `HashMap::new()` | *SRFI 69* `make-hash-table` |
| struct | `defstruct` | `struct P { x: i64 }` | [[define-record-type]] |
| raise / panic | `raise "bad"` | `panic!("bad")` | `(error "bad")` |
| rescue / catch | `rescue e ->` | `catch_unwind`, `?` | [[guard]] |
| macro | `defmacro` / `quote` | `macro_rules!` | [[define-syntax]] with [[syntax-rules]] |
| module | `defmodule M` | `mod m;` | [[define-library]] |
| use / import | `import M` | `use m::f;` | `(import (only (m) f))` |
| recursion | tail calls optimized | no guaranteed TCO | tail calls guaranteed |

## From Clojure and Common Lisp

| construct | Clojure | Common Lisp | Scheme |
|---|---|---|---|
| global definition | `(def x 1)` | `(defvar *x* 1)` | `(define x 1)` |
| function | `(defn f [a] ...)` | `(defun f (a) ...)` | `(define (f a) ...)` |
| anonymous | `(fn [x] ...)`, `#(* % 2)` | `(lambda (x) ...)` | `(lambda (x) ...)` |
| rest args | `[a & more]` | `(a &rest more)` | `(a . more)` |
| optional / keyword args | `[& {:keys [k]}]` | `&optional`, `&key` | none; [[case-lambda]] or rest args |
| false values | `false`, `nil` | `nil` (= `'()`) | `#f` only |
| empty list | `()` (truthy) | `nil` (falsy) | `'()` (truthy) |
| call a function value | `(f x)` | `(funcall f x)` | `(f x)` |
| function as value | `f` | `#'f` | `f` |
| namespaces | Lisp-1 | Lisp-2 | Lisp-1: one namespace for procedures and variables |
| local binding | `(let [a 1 b a] ...)` (sequential) | `let`, `let*` | [[let]] (parallel), [[let*]] (sequential) |
| local functions | `letfn` | `flet`, `labels` | internal [[define]], [[letrec]] |
| progn | `do` | `progn` | [[begin]] |
| conditional | `cond`, `if`, `when` | `cond`, `if`, `when` | [[cond]], [[if]], [[when]], [[unless]] |
| loop | `loop` / `recur` | `loop`, `dolist`, `dotimes` | named [[let]], [[do]], [[for-each]] |
| first / rest | `first`, `rest` | `car`, `cdr` | [[car]], [[cdr]] |
| nth | `(nth xs i)` | `(nth i xs)` | `(list-ref xs i)` |
| assoc lookup | `(get m k)` | `(assoc k alist)` | `(assoc k alist)` returns the pair |
| keyword | `:key` | `:key` | symbol `'key` |
| equality | `=` | `eql`, `equal` | [[eqv?]], [[equal?]] |
| macro | `defmacro`, syntax-quote | `defmacro` | [[syntax-rules]] (hygienic) |
| gensym | `gensym`, `x#` | `gensym` | not needed: `syntax-rules` is hygienic |
| dynamic variable | `binding` | special variable | [[make-parameter]], [[parameterize]] |
| unwind-protect | `try` / `finally` | `unwind-protect` | [[dynamic-wind]] |
| conditions | `ex-info` / `try` | `handler-case` | [[guard]], [[with-exception-handler]] |
| multiple values | (none) | `values`, `multiple-value-bind` | [[values]], [[let-values]] |
| packages | `ns` | `defpackage` | [[define-library]] |

## Surprises

### Only `#f` is false

In a conditional, every value other than `#f` counts as true, including `0`,
`""`, `'()` and empty vectors. Procedures that find nothing return `#f` rather
than `'()` or a null value. Unlike Common Lisp, Scheme keeps the empty list and
false apart, so `'()` is true and `#f` is not an empty list.

```scheme
(if '() 'true 'false)    ;=> true
(if 0 'true 'false)      ;=> true
(null? #f)               ;=> #f
(eq? '() #f)             ;=> #f
(memv 4 '(1 2 3))        ;=> #f
```

### `eq?`, `eqv?` and `equal?`

[[eq?]] tests identity. Its result on numbers and characters is unspecified, and
on strings it compares the string objects rather than their contents. Use [[eqv?]]
for numbers and characters, [[equal?]] for strings and structure, and [[=]] when
you want numeric equality across exactness. `equal?` does not treat `2` and `2.0`
as equal.

```scheme
(eqv? 1.0 1)             ;=> #f
(= 1.0 1)                ;=> #t
(equal? 1.0 1)           ;=> #f
(eqv? "a" "a")           ;=> #f
(equal? "a" "a")         ;=> #t
(eq? 'sym 'sym)          ;=> #t
(= 'a 'a)                ;=> error
```

The same three-way split applies to [[member]]/[[memv]]/[[memq]] and
[[assoc]]/[[assv]]/[[assq]]. [[case]] compares with `eqv?`, which means it cannot
dispatch on strings.

### Every form returns a value, sometimes an unspecified one

Scheme has no `return` statement, and the value of a body is the value of its
last expression. Forms used for their effect, such as [[set!]], [[vector-set!]],
[[for-each]], [[display]], and a one-armed [[if]] or [[when]] whose test is false,
return unspecified values. A REPL may print such a value as nothing, as
`#<unspecified>` or as `#<undef>`. If a procedure ends with one of these forms, its
result is meaningless, so end the body with the value you want to return.

```scheme
(define (bump! v)
  (vector-set! v 0 (+ 1 (vector-ref v 0)))
  v)                     ; return v explicitly
(bump! (vector 1))       ;=> #(2)
(when #f 'never)         ; unspecified
```

### Literals are immutable

Quoted lists, quoted vectors and string literals are constants, and it is an
error to mutate them. chibi raises an exception when you try, but Guile does not
always do so, which means the bug can go unnoticed. If you intend to mutate a
data structure, build it with [[list]], [[vector]], [[string-copy]] or
[[make-string]].

```scheme no-test
(define s "hello")
(string-set! s 0 #\j)               ; error: literal string
(define s2 (string-copy "hello"))
(string-set! s2 0 #\j)              ; fine
```

### Maps: association lists and SRFI hash tables

R7RS-small has no hash table. For small maps, Scheme programs use an association
list, which is a list of `(key . value)` pairs that is searched linearly. To
"update" an association list, cons a new pair onto the front. The new pair
shadows the old one, and nothing is mutated. For large tables, use [[srfi-69:]] or
[[srfi-125:]].

```scheme
(define m '((a . 1) (b . 2)))
(define m2 (cons '(a . 10) m))
(cdr (assq 'a m2))       ;=> 10
(cdr (assq 'a m))        ;=> 1
(assq 'z m)              ;=> #f
```

`assq` returns the whole pair rather than the value. Call `cdr` on the result only
after checking that it is not `#f`, or use `cond` with `=>`.

### Numbers are exact by default

Integer arithmetic never overflows, and `/` on integers produces an exact
rational. You get floating-point numbers only from inexact literals or inexact
operations. Inexact division by zero returns `+inf.0`, but exact division by zero
raises an error.

```scheme
(/ 1 3)                  ;=> 1/3
(* 1.0 1/3)              ;=> 0.3333333333333333
(inexact 1/3)            ;=> 0.3333333333333333
(/ 1.0 0.0)              ;=> +inf.0
(/ 1 0)                  ;=> error
(round 2.5)              ;=> 2.0     ; rounds to even, stays inexact
(exact (round 2.6))      ;=> 3
(integer? 3.0)           ;=> #t
(exact-integer? 3.0)     ;=> #f
```

### Tail calls are guaranteed; other recursion is not free

In every conforming implementation, a call in tail position does not grow the
stack. This holds for calls to other procedures and for mutual recursion too, so
loops are written as tail-recursive procedures. A call that is not in tail
position, such as the recursive call inside `(+ 1 (len (cdr xs)))`, does consume
stack. Guile grows its stack on demand, but chibi runs out after a few hundred
thousand frames. See [[tail-calls:]] for details.

```scheme
(define (count-to n)
  (let loop ((i 0))
    (if (= i n) i (loop (+ i 1)))))
(count-to 1000000)       ;=> 1000000
```

### `define` inside a body is local

A `define` at the start of a procedure body creates a local binding that is
scoped to that body and has [[letrec*]] semantics. It does not create or modify a
global variable. Internal definitions must come before the body's expressions.
Unlike some languages, Scheme does not create a global when you assign to an
unbound variable, and using [[set!]] on a variable that has no binding is an
error.

```scheme
(define x 'global)
(define (f)
  (define x 'local)
  x)
(f)                      ;=> local
x                        ;=> global
```

### One namespace for procedures and variables

Procedures and variables share one namespace, so a variable named `list` shadows
the procedure [[list]] within its scope. This happens most often with parameter
names such as `list`, `string`, `vector` and `length`.

```scheme
(define (wrap list) (list 1 2))   ; list is the argument here
(wrap (lambda args (cons 'called args)))  ;=> (called 1 2)
(wrap '(a b))            ;=> error
```

### Case sensitivity

In R7RS, identifiers and symbols are case-sensitive, so `Foo` and `foo` are
different identifiers. R5RS and earlier were case-insensitive, and older code that
mixes cases may need the `#!fold-case` directive (see [[syntax:]]) or
[[include-ci]].

```scheme
(eq? 'Hello 'hello)      ;=> #f
(symbol->string 'Hello)  ;=> "Hello"
```

### Order of evaluation of arguments is unspecified

When Scheme evaluates `(f (a) (b))`, it may call `b` before `a`. Implementations
differ in the order they use, and some use a different order in interpreted and
compiled code. If the order of effects matters, sequence them with [[let*]] or
[[begin]]. [[map]] does not specify the order in which it applies its procedure
either, so use [[for-each]] when you want the effects.

```scheme no-test
(list (read-char port) (read-char port))   ; order unspecified
(let* ((a (read-char port))
       (b (read-char port)))
  (list a b))                              ; a is read first
```

### Lists are linked; `length` and `list-ref` are O(n)

Lists are chains of mutable pairs. [[length]] walks the whole list, [[list-ref]]
takes linear time, and [[append]] copies every argument except the last. If you
need random access, use a vector. When you build a list, cons onto the front and
reverse the result once at the end.

### Characters and strings are different types

`#\a` is a character, `"a"` is a string of one character, and `'a` is a symbol.
These are three different types, so they are never `equal?` to each other.

```scheme
(equal? #\a "a")         ;=> #f
(string-ref "abc" 0)     ;=> #\a
(string #\a)             ;=> "a"
(string->symbol "a")     ;=> a
```

### Multiple values are not a tuple

[[values]] returns several values to a continuation that accepts them. Multiple
values are not a data structure. You cannot store them in a variable, and passing
them to a context that expects one value is an error. You receive them with
[[call-with-values]], [[let-values]] or [[define-values]]. If the caller should
hold the results as one value, return a list or a record instead.

```scheme
(call-with-values (lambda () (values 1 2)) +)   ;=> 3
(let-values (((q r) (floor/ 7 2))) (list q r))  ;=> (3 1)
```

### No optional or keyword arguments

R7RS supports fixed parameters, a rest parameter and [[case-lambda]], but it has
no syntax for optional or keyword arguments. To give an argument a default, you
can write `case-lambda` clauses that call the full form, or inspect a rest list.

```scheme
(define (pad s . opt)
  (let ((width (if (pair? opt) (car opt) 8)))
    (string-append (make-string (max 0 (- width (string-length s))) #\space) s)))
(pad "42")               ;=> "      42"
(pad "42" 4)             ;=> "  42"
```

### No `format`, no string interpolation

In R7RS-small, you build strings with [[string-append]] and [[number->string]],
or by writing to a string port opened with [[open-output-string]]. [[srfi-28:]]
defines a minimal `format` that supports `~a` and `~s`.
