---
title: Records
summary: define-record-type: new disjoint types with named fields, constructors, predicates, accessors and modifiers.
group: Data types
order: 10
lib: (scheme base)
spec: [R7RS §5.6](https://small.r7rs.org/attachment/r7rs.pdf)
---

[[define-record-type]] creates a new data type whose values are called
*records*. Record types are disjoint from every other type, so a record is never
a pair, vector or procedure, and the type's predicate is false for everything
except instances of that type. R7RS has no other way to define a type, and the
form is the same one that SRFI 9 defines.

```scheme
(define-record-type point
  (make-point x y)
  point?
  (x point-x set-point-x!)
  (y point-y))

(define p (make-point 3 4))
(point-x p)       ;=> 3
(point? p)        ;=> #t
(point? (vector 3 4))  ;=> #f
(vector? p)       ;=> #f
```

R7RS does not define inheritance, reflection on record types or a printed
representation for records. It also has no generic way to list a record's fields
or to copy a record, so if you need copies, you have to write a copy procedure
for each type.

## Records for data abstraction

The procedures that `define-record-type` binds are the whole interface to the
type. A library that exports the predicate and accessors but not the constructor
or modifiers gives clients read-only values that only the library can create.
Fields whose accessors are not exported are private.

```scheme no-test
(define-library (bank account)
  (export open-account account? account-owner account-balance deposit!)
  (import (scheme base))
  (begin
    (define-record-type account
      (make-account owner balance)
      account?
      (owner account-owner)
      (balance account-balance set-account-balance!))
    (define (open-account owner) (make-account owner 0))
    (define (deposit! acct amount)
      (if (<= amount 0) (error "deposit!: amount must be positive" amount))
      (set-account-balance! acct (+ (account-balance acct) amount)))))
```

See [[library-ref:define-library]].

## Definition

@syntax define-record-type
(define-record-type name (constructor field ...) predicate (field accessor [modifier]) ...)

Defines a record type *name* with a constructor, a type predicate, and an accessor and optional modifier for each field.

`define-record-type` is a definition, so it may appear anywhere [[define]] may,
including at top level, in a library body and at the start of a body. Each
*field* is a symbol that names a field. Field names are not variables, so they
need not be distinct from other bindings. The form binds these identifiers:

- *name* to a representation of the record type. What it is, and what can be
  done with it, is implementation-specific.
- *constructor* to a procedure that takes one argument per *field* listed after it
  and returns a new record.
- *predicate* to a procedure that returns `#t` for records of this type and `#f`
  for any other object.
- each *accessor* to a procedure that takes a record and returns its *field*.
- each *modifier* to a procedure that takes a record and a value, stores the value
  in its *field*, and returns an unspecified value.

It is an error for the same field name to appear twice in the field specs or in
the constructor. It is an error to apply an accessor or modifier to an object
that is not an instance of the type, and to call the constructor with the wrong
number of arguments.

```scheme
(define-record-type point
  (make-point x y)
  point?
  (x point-x set-point-x!)
  (y point-y))

(define p (make-point 1 2))
(set-point-x! p 10)
(point-x p)            ;=> 10
(point-y p)            ;=> 2
(point-x 'not-a-point) ;=> error
(make-point 1)         ;=> error
```

In R7RS examples, the name of the type is conventionally written `<point>`. The
angle brackets are part of the identifier and have no special meaning.

### Constructor arguments

The constructor lists a subset of the fields in any order. Its arguments are
matched to fields by name rather than by their position in the field specs.

```scheme
(define-record-type interval
  (make-interval hi lo)
  interval?
  (lo interval-lo)
  (hi interval-hi))

(interval-lo (make-interval 10 1))  ;=> 1
```

A field omitted from the constructor has unspecified contents until a modifier
stores a value in it, so such a field needs a modifier, and your code should set
it before reading it.

```scheme
(define-record-type node
  (make-node value)
  node?
  (value node-value)
  (next node-next set-node-next!))

(define n (make-node 1))
(node-next n)          ; unspecified
(set-node-next! n '())
(node-next n)          ;=> ()
```

To supply defaults, wrap the constructor in a procedure:

```scheme
(define-record-type counter
  (raw-make-counter count step)
  counter?
  (count counter-count)
  (step counter-step))

(define (make-counter . step)
  (raw-make-counter 0 (if (null? step) 1 (car step))))

(counter-step (make-counter))    ;=> 1
(counter-step (make-counter 5))  ;=> 5
```

### Read-only fields

A field without a modifier cannot be changed through the type's interface.
Every field spec names an accessor, and R7RS has no syntax for a field without
one.

> **Portability:** chibi-scheme also accepts a field spec with no accessor,
> written `(field)`, but Guile rejects it.

### Identity and equality

Each constructor call returns a new record, distinct in the sense of [[eqv?]] from
every existing object, even when the type has no fields. Records are compared
by identity with [[eq?]] and [[eqv?]].

```scheme
(define-record-type point (make-point x y) point? (x point-x) (y point-y))
(define a (make-point 1 2))
(define b (make-point 1 2))
(eqv? a b)             ;=> #f
(eqv? a a)             ;=> #t
(equal? a b)           ; unspecified
```

R7RS describes [[equal?]] as recursing into pairs, vectors, strings and
bytevectors and applying `eqv?` to everything else, which makes `(equal? a b)`
false. Guile and chibi-scheme both compare records field by field and return
`#t`. Rather than relying on either behaviour, write a comparison procedure for the
type:

```scheme cont
(define (point=? p q)
  (and (= (point-x p) (point-x q))
       (= (point-y p) (point-y q))))
(point=? a b)          ;=> #t
```

### Generativity

Each evaluation of a `define-record-type` form creates a new type, distinct from
all others, even if the definition is textually identical. A record type defined
inside a procedure body is a fresh type on every call, and instances of one are
not recognized by the predicate of another.

```scheme
(define (make-type)
  (define-record-type thing (make-thing) thing?)
  (cons make-thing thing?))

(define t1 (make-type))
(define t2 (make-type))
((cdr t1) ((car t1)))  ;=> #t
((cdr t1) ((car t2)))  ;=> #f
```

For the same reason, reloading a file at the REPL creates a new type, and
records made before the reload fail the new predicate.

### Printing

How [[write]] and [[display]] print a record is implementation-specific. Guile
prints `#<point x: 1 y: 2>` and chibi-scheme prints `{point #43 1 2}`, and
neither form can be read back. When you need a stable external representation,
define a procedure that converts the record to a list or a string.

see: srfi-111:box, equal?, define
