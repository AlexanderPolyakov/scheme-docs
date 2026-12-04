---
title: Reading and Writing
summary: Reading characters, lines, data and bytes; write, display and datum labels; end of file.
group: Input & output
order: 2
lib: (scheme base)
spec: [R7RS §6.13.2–6.13.3](https://small.r7rs.org/attachment/r7rs.pdf)
---

Every procedure on this page takes the port as an optional last argument. Input
procedures use [[ports:current-input-port]] by default, and output procedures
use [[ports:current-output-port]]. Character procedures require a textual port
and byte procedures require a binary port. [[ports:]] describes how to create
ports.

```scheme
(read-line (open-input-string "a\nb"))     ;=> "a"
(read (open-input-string "(1 . 2) x"))     ;=> (1 . 2)
(write "hi")                               ;-| "hi"
(display "hi")                             ;-| hi
```

## End of file

Input procedures return an *end-of-file object* when no more data is available.
You should test for it with [[eof-object?]] rather than compare against a
particular value. The EOF object is not a character, string or list, and it
cannot be produced by [[read]]. The port stays open at end of file, and reading
from it again returns another EOF object.

## Evaluation order

Argument evaluation order is unspecified, so `(list (read-char p) (read-char p))`
can return the characters in either order, and chibi in fact evaluates
arguments right to left. To make reads happen in a fixed order, sequence them
with `let*` or `begin`:

```scheme
(define p (open-input-string "ab"))
(let* ((x (read-char p))
       (y (read-char p)))
  (list x y))                              ;=> (#\a #\b)
```

## End of file objects

@proc eof-object
(eof-object) → eof-object

Returns an end-of-file object.

The result is not necessarily unique, so test for it with [[eof-object?]]. It
is useful as the return value of a custom reader that needs to signal end of
input.

```scheme
(eof-object? (eof-object))                 ;=> #t
(eof-object? (read-char (open-input-string "")))  ;=> #t
```

@proc eof-object?
(eof-object? obj) → boolean

Returns `#t` if *obj* is an end-of-file object.

```scheme
(eof-object? (read (open-input-string "")))       ;=> #t
(eof-object? (read-line (open-input-string "")))  ;=> #t
(eof-object? "")                                  ;=> #f
(eof-object? '())                                 ;=> #f
```

## Reading characters

@proc read-char
(read-char) → char or eof-object
(read-char port) → char or eof-object

Returns the next character from *port* and advances past it, or an EOF object at end of input.

On an interactive port, `read-char` blocks until a character is available.

```scheme
(define p (open-input-string "ab"))
(read-char p)                 ;=> #\a
(read-char p)                 ;=> #\b
(eof-object? (read-char p))   ;=> #t
(eof-object? (read-char p))   ;=> #t
```

see: peek-char, read-string

@proc peek-char
(peek-char) → char or eof-object
(peek-char port) → char or eof-object

Returns the next character from *port* without advancing, or an EOF object at end of input.

The result is what the next [[read-char]] would return, so repeated calls
return the same character. On an interactive port, `peek-char` blocks until a
character is available.

```scheme
(define p (open-input-string "ab"))
(peek-char p)                 ;=> #\a
(peek-char p)                 ;=> #\a
(read-char p)                 ;=> #\a
(peek-char p)                 ;=> #\b
(eof-object? (peek-char (open-input-string "")))  ;=> #t
```

@proc read-line
(read-line) → string or eof-object
(read-line port) → string or eof-object

Returns the next line of text from *port* without its line terminator, or an EOF object at end of input.

A line ends at a linefeed, a carriage return, or a carriage return followed by a
linefeed. The terminator is consumed but not included in the result. If end of
file is reached after some characters, those characters are returned. An empty
line yields `""`, and only a call made at end of file yields an EOF object, so a
trailing newline does not produce a final empty line.

```scheme
(read-line (open-input-string "a\nb"))     ;=> "a"
(read-line (open-input-string "abc"))      ;=> "abc"
(read-line (open-input-string "\n"))       ;=> ""
(eof-object? (read-line (open-input-string "")))  ;=> #t
```

```scheme
(define p (open-input-string "a\n\nb\n"))
(read-line p)                 ;=> "a"
(read-line p)                 ;=> ""
(read-line p)                 ;=> "b"
(eof-object? (read-line p))   ;=> #t
```

```scheme skip=guile
(read-line (open-input-string "a\r\nb"))   ;=> "a"
(read-line (open-input-string "a\rb"))     ;=> "a"
```

> **Portability:** Guile 3.0 ends lines only at linefeed. For `"a\r\nb"` it returns
> `"a\r"`, and a lone carriage return does not end a line. If a file may have
> CRLF line endings, you need to strip the trailing `#\return` yourself.

@proc read-string
(read-string k) → string or eof-object
(read-string k port) → string or eof-object

Returns a newly allocated string of the next *k* characters from *port*, or fewer if end of file comes first.

An EOF object is returned only if no characters are available before end of
file. If *k* is 0, the result is `""`.

```scheme
(define p (open-input-string "hello"))
(read-string 3 p)             ;=> "hel"
(read-string 3 p)             ;=> "lo"
(eof-object? (read-string 3 p))  ;=> #t
(read-string 0 (open-input-string "abc"))  ;=> ""
```

@proc char-ready?
(char-ready?) → boolean
(char-ready? port) → boolean

Returns `#t` if a character is available on *port* without blocking.

If it returns `#t`, the next [[read-char]] on *port* does not block. It also
returns `#t` at end of file, which lets you tell end of file apart from an
interactive port with no input pending, and the following `read-char` then
returns an EOF object. String ports are always ready.

```scheme
(char-ready? (open-input-string "a"))   ;=> #t
(char-ready? (open-input-string ""))    ;=> #t
```

```scheme no-test
;; poll standard input without blocking
(if (char-ready?)
    (read-char)
    'nothing-yet)
```

see: u8-ready?

## Reading data

@proc read
(read) → obj
(read port) → obj
lib: (scheme read)

Parses the next datum in external representation from *port* and returns it.

`read` skips whitespace and comments (`;`, `#| |#` and `#;`), then reads one
datum and leaves *port* positioned after it. The datum is returned as data
without being evaluated, so `'x` reads as the list `(quote x)`. Reading supports the full datum syntax of the [[syntax:]] page,
including `#!fold-case` directives and datum labels (`#0=`, `#0#`) for shared and
circular structure.

An EOF object is returned if end of file occurs before any datum starts. If end of file
occurs inside a datum, or the input is malformed, an error satisfying
[[exceptions:read-error?]] is signalled.

```scheme
(read (open-input-string "  ; comment\n (a . b) rest"))  ;=> (a . b)
(read (open-input-string "'x"))           ;=> (quote x)
(read (open-input-string "#;(skipped) 5"))  ;=> 5
(read (open-input-string "#e1.5"))        ;=> 3/2
(eof-object? (read (open-input-string "   ")))  ;=> #t
```

```scheme
(read (open-input-string "(1 2"))         ;=> error
(read (open-input-string ")"))            ;=> error
(read-error?
  (guard (e (#t e))
    (read (open-input-string "\"open"))))   ;=> #t
```

```scheme skip=guile
(define x (read (open-input-string "#0=(a b . #0#)")))
(eq? x (cddr x))                          ;=> #t
```

> **Portability:** Guile 3.0 does not read datum labels and signals a read error
> for `#0=` syntax.

see: write, string->symbol

## Reading bytes

@proc read-u8
(read-u8) → byte or eof-object
(read-u8 port) → byte or eof-object

Returns the next byte from binary *port* and advances past it, or an EOF object at end of input.

```scheme
(define p (open-input-bytevector (bytevector 1 255)))
(read-u8 p)                   ;=> 1
(read-u8 p)                   ;=> 255
(eof-object? (read-u8 p))     ;=> #t
```

@proc peek-u8
(peek-u8) → byte or eof-object
(peek-u8 port) → byte or eof-object

Returns the next byte from binary *port* without advancing, or an EOF object at end of input.

```scheme
(define p (open-input-bytevector (bytevector 7 8)))
(peek-u8 p)                   ;=> 7
(peek-u8 p)                   ;=> 7
(read-u8 p)                   ;=> 7
(eof-object? (peek-u8 (open-input-bytevector (bytevector))))  ;=> #t
```

@proc u8-ready?
(u8-ready?) → boolean
(u8-ready? port) → boolean

Returns `#t` if a byte is available on binary *port* without blocking.

This is the binary counterpart of [[char-ready?]], and it also returns `#t` at
end of file.

```scheme
(u8-ready? (open-input-bytevector (bytevector 1)))  ;=> #t
(u8-ready? (open-input-bytevector (bytevector)))    ;=> #t
```

@proc read-bytevector
(read-bytevector k) → bytevector or eof-object
(read-bytevector k port) → bytevector or eof-object

Returns a newly allocated bytevector of the next *k* bytes from *port*, or fewer if end of file comes first.

An EOF object is returned only if no bytes are available before end of file.

```scheme
(define p (open-input-bytevector (bytevector 1 2 3)))
(read-bytevector 2 p)         ;=> #u8(1 2)
(read-bytevector 2 p)         ;=> #u8(3)
(eof-object? (read-bytevector 2 p))  ;=> #t
(read-bytevector 0 (open-input-bytevector (bytevector 1)))  ;=> #u8()
```

@proc read-bytevector!
(read-bytevector! bytevector) → k or eof-object
(read-bytevector! bytevector port) → k or eof-object
(read-bytevector! bytevector port start) → k or eof-object
(read-bytevector! bytevector port start end) → k or eof-object

Reads up to `end - start` bytes from *port* into *bytevector* at *start* and returns the number of bytes read.

*start* defaults to 0 and *end* to the length of *bytevector*. Fewer bytes are read
if end of file comes first. An EOF object is returned if no bytes are available
before end of file, except that the result is 0 when `start` = `end`. Bytes
outside the range are left unchanged.

```scheme
(define buf (make-bytevector 4 0))
(read-bytevector! buf (open-input-bytevector (bytevector 1 2)) 1)  ;=> 2
buf                                                                ;=> #u8(0 1 2 0)
(read-bytevector! buf (open-input-bytevector (bytevector 9)) 2 2)  ;=> 0
(eof-object? (read-bytevector! buf (open-input-bytevector (bytevector))))  ;=> #t
```

## Writing data

`write`, `write-shared` and `write-simple` produce external representations that
[[read]] can parse back into an [[equivalence:equal?]] datum (for readable objects).
The only difference between them is how they use datum labels:

| procedure | labels for cycles | labels for shared, non-cyclic structure | on circular input |
|---|---|---|---|
| `write` | yes | no | terminates |
| `write-shared` | yes | yes | terminates |
| `write-simple` | no | no | does not terminate |

[[display]] produces human-readable output, so strings and characters are printed
as their contents.

@proc write
(write obj) → unspecified
(write obj port) → unspecified
lib: (scheme write)

Writes the external representation of *obj* to *port*, using datum labels only for cycles.

Strings are written in double quotes with `\` and `"` escaped and control characters
as escapes such as `\n`. Characters use `#\` notation. Symbols that would not read
back as the same symbol are written between vertical bars. Labels are used only
for objects that form part of a cycle, and shared structure that is not cyclic is
written out in full, once per occurrence. Quote forms may print as either
`(quote x)` or `'x`.

```scheme
(write "a\"b\n")              ;-| "a\"b\n"
(write #\a)                   ;-| #\a
(write #\space)               ;-| #\space
(write '(1 "two" #\3 4.5))    ;-| (1 "two" #\3 4.5)
(write (string->symbol "Hi")) ;-| Hi
```

```scheme
(define x (list 1 2))
(write (list x x))            ;-| ((1 2) (1 2))
```

```scheme skip=guile
(define c (list 1 2))
(set-cdr! (cdr c) c)
(write c)                     ;-| #0=(1 2 . #0#)
```

The implementation chooses the label numbers.

> **Portability:** Guile 3.0 does not use datum labels in `write`. It prints a
> cycle as `(1 2 . #-1#)`, which cannot be read back, so on Guile you should
> use `write-shared` for circular data.

see: write-shared, display, read

@proc write-shared
(write-shared obj) → unspecified
(write-shared obj port) → unspecified
lib: (scheme write)

Writes the external representation of *obj* to *port*, using datum labels for all shared pairs and vectors.

Every pair or vector that occurs more than once in *obj*, cyclically or not, is
written once with a `#n=` label and referenced afterwards as `#n#`. The output reads
back with the same sharing. Symbols, numbers and characters are never labelled.
In all other respects `write-shared` works like [[write]].

```scheme skip=guile
(define x (list 1 2))
(write-shared (list x x))     ;-| (#0=(1 2) #0#)
(define c (list 'a))
(set-cdr! c c)
(write-shared c)              ;-| #0=(a . #0#)
(write-shared '(a a))         ;-| (a a)
```

The implementation chooses the label numbers. Chibi starts at `#0=` and Guile
starts at `#1=`. Guile also labels shared strings.

```scheme skip=chibi
(define x (list 1 2))
(write-shared (list x x))     ;-| (#1=(1 2) #1#)
```

@proc write-simple
(write-simple obj) → unspecified
(write-simple obj port) → unspecified
lib: (scheme write)

Writes the external representation of *obj* to *port* without datum labels.

Shared structure is written once per occurrence, and the procedure does not
terminate on circular input. It is useful when the output must be readable by
tools that do not support labels and you know the data is acyclic.

```scheme
(define x (list 1 2))
(write-simple (list x x))     ;-| ((1 2) (1 2))
(write-simple "a\tb")         ;-| "a\tb"
```

@proc display
(display obj) → unspecified
(display obj port) → unspecified
lib: (scheme write)

Writes a human-readable representation of *obj* to *port*.

Strings print as their characters, as by [[write-string]], and characters as by
[[write-char]], including those nested inside lists and vectors. Symbols are not
escaped. The representation of other objects is unspecified (Guile and chibi use
the `write` form), but `display` always terminates on circular structure. In
general the output does not read back as the same datum.

```scheme
(display "a\"b")              ;-| a"b
(display #\x)                 ;-| x
(display 'sym)                ;-| sym
(display 1/2)                 ;-| 1/2
```

```scheme skip=chibi
(display '("a" #\b c))        ;-| (a b c)
```

> **Portability:** chibi 0.12 displays strings and characters nested inside lists
> and vectors with quotes and `#\` in the same way as `write`, so the example
> above prints `("a" #\b c)`.

see: write, write-string

## Writing characters and strings

@proc write-char
(write-char char) → unspecified
(write-char char port) → unspecified

Writes *char* to *port* as the character itself, without `#\` notation.

```scheme
(write-char #\a)              ;-| a
(write-char #\x3bb)           ;-| λ
```

@proc write-string
(write-string string) → unspecified
(write-string string port) → unspecified
(write-string string port start) → unspecified
(write-string string port start end) → unspecified

Writes the characters of *string* from *start* to *end* to *port*.

The range is `[start, end)` and defaults to the whole string. No quotes or
escapes are added.

```scheme
(write-string "hello")                    ;-| hello
(write-string "hello" (current-output-port) 1 3)  ;-| el
(write-string "a\"b")                     ;-| a"b
```

@proc newline
(newline) → unspecified
(newline port) → unspecified

Writes an end of line to *port*.

Guile and chibi write a linefeed, and any platform-specific translation happens
in the port.

```scheme
(define out (open-output-string))
(newline out)
(get-output-string out)       ;=> "\n"
```

```scheme
(begin (display "a") (newline) (display "b"))
;-| a
;-| b
```

## Writing bytes

@proc write-u8
(write-u8 byte) → unspecified
(write-u8 byte port) → unspecified

Writes *byte*, an exact integer in [0, 255], to binary *port*.

It is an error if *byte* is out of range, and both Guile and chibi signal an
error in that case.

```scheme
(define out (open-output-bytevector))
(write-u8 0 out)
(write-u8 255 out)
(get-output-bytevector out)   ;=> #u8(0 255)
(write-u8 256 out)            ;=> error
```

@proc write-bytevector
(write-bytevector bytevector) → unspecified
(write-bytevector bytevector port) → unspecified
(write-bytevector bytevector port start) → unspecified
(write-bytevector bytevector port start end) → unspecified

Writes the bytes of *bytevector* from *start* to *end* to binary *port*.

The range is `[start, end)` and defaults to the whole bytevector.

```scheme
(define out (open-output-bytevector))
(write-bytevector (bytevector 1 2 3 4) out 1 3)
(get-output-bytevector out)   ;=> #u8(2 3)
(write-bytevector (bytevector 9) out)
(get-output-bytevector out)   ;=> #u8(2 3 9)
```

## Buffering

@proc flush-output-port
(flush-output-port) → unspecified
(flush-output-port port) → unspecified

Sends any output buffered in *port* to the underlying file or device.

Output ports may buffer their output, so you should flush before waiting for
input from the other side of a pipe or terminal, or before a process exits
without closing the port. Flushing has no visible effect on string and
bytevector ports.

```scheme
(define out (open-output-string))
(write-string "x" out)
(flush-output-port out)
(get-output-string out)       ;=> "x"
```

```scheme no-test
(display "Name: ")
(flush-output-port)           ; make the prompt visible before blocking
(read-line)
```
