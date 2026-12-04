---
title: Symbols
summary: Interned symbols, case sensitivity, the |...| syntax, and conversion to and from strings.
group: Data types
order: 5
lib: (scheme base)
spec: [R7RS §6.5](https://small.r7rs.org/attachment/r7rs.pdf)
---

A symbol is an atomic name. Symbols are *interned*, which means that two symbols with
the same spelling are the same object, so they can be compared with [[eq?]] in
constant time regardless of their length. This makes them the usual choice for enumeration values, alist and hash
table keys, and record tags.

```scheme
(eq? 'apple 'apple)                    ;=> #t
(eq? 'apple (string->symbol "apple"))  ;=> #t
(eq? "apple" "apple")                  ; unspecified
```

A quoted identifier is a symbol, and without the quote the same text is a
variable reference.

## Case sensitivity

In R7RS, identifiers and symbols are case-sensitive, so `'Foo` and `'foo` are
different symbols. R5RS was case-insensitive, and many R5RS implementations folded symbols
to lowercase when reading. Code that relies on folding can restore it per file or
per port with the `#!fold-case` directive (and turn it off with `#!no-fold-case`),
or per included file with [[library-ref:include-ci]].

```scheme
(eq? 'abc 'ABC)                                     ;=> #f
(read (open-input-string "#!fold-case ABC"))        ;=> abc
(read (open-input-string "#!fold-case |ABC|"))      ;=> ABC
```

## The |...| syntax

Any string can be the name of a symbol, including the empty string and strings
with whitespace, delimiters or characters that would otherwise read as a number.
The written form of such a symbol is enclosed in vertical bars. Inside the bars,
`\|`, `\\` and `\x41;`-style hex escapes are recognised, and case folding does
not apply.

```scheme
(symbol->string '|hello world|)   ;=> "hello world"
(symbol->string '|a\x41;b|)       ;=> "aAb"
(symbol? (string->symbol "42"))   ;=> #t
(string->symbol "")               ;=> ||
```

> **Portability:** Guile writes such symbols as `#{hello world}#` rather than
> `|hello world|`, but it reads both forms.

## Predicates

@proc symbol?
(symbol? obj) → boolean

Returns `#t` if *obj* is a symbol.

```scheme
(symbol? 'foo)                  ;=> #t
(symbol? (car '(a b)))          ;=> #t
(symbol? "bar")                 ;=> #f
(symbol? 'nil)                  ;=> #t
(symbol? '())                   ;=> #f
(symbol? #f)                    ;=> #f
```

`nil` has no special meaning in Scheme, so `'nil` is an ordinary symbol and is
neither the empty list nor false.

@proc symbol=?
(symbol=? symbol1 symbol2 symbol3 ...) → boolean

Returns `#t` if all arguments are symbols with the same name.

For symbols, `symbol=?` is equivalent to [[eq?]], except that it takes two or
more arguments. It is an error if any argument is not a symbol. Guile raises an
error in that case, and chibi-scheme returns `#f`.

```scheme
(symbol=? 'a 'a)                ;=> #t
(symbol=? 'a 'a 'a)             ;=> #t
(symbol=? 'a 'a 'b)             ;=> #f
(symbol=? 'a 'A)                ;=> #f
(symbol=? 'a (string->symbol "a"))  ;=> #t
```

see: eq?

## Conversion

@proc symbol->string
(symbol->string symbol) → string

Returns the name of *symbol* as a string.

The result may share storage with the symbol's internal name, so it is an error
to mutate it. If you need a mutable string, copy it with [[string-copy]]. The
vertical bars and escapes of the written form are not part of the name.

```scheme
(symbol->string 'flying-fish)       ;=> "flying-fish"
(symbol->string 'Martin)            ;=> "Martin"
(symbol->string '|two words|)       ;=> "two words"
(symbol->string (string->symbol "Malvina"))  ;=> "Malvina"
```

see: string->symbol

@proc string->symbol
(string->symbol string) → symbol

Returns the symbol whose name is *string*.

`string->symbol` interns *string*. If a symbol with that name already exists,
that symbol is returned, and otherwise a new one is created. Case is preserved, and any string is accepted, including
ones that are not valid identifier syntax. The result does not share storage with
*string*, so later mutation of *string* does not affect it.

```scheme
(string->symbol "mISSISSIppi")      ;=> mISSISSIppi
(eq? 'bitBlt (string->symbol "bitBlt"))  ;=> #t
(eq? 'LollyPop
     (string->symbol (symbol->string 'LollyPop)))  ;=> #t
(string=? "K. Harper, M.D."
          (symbol->string (string->symbol "K. Harper, M.D.")))  ;=> #t
(string->symbol "hello world")      ;=> |hello world|
```

see: symbol->string
