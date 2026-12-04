---
title: Ports
summary: Textual and binary ports, current ports, string, bytevector and file ports, closing.
group: Input & output
order: 1
lib: (scheme base)
spec: [R7RS §6.13.1](https://small.r7rs.org/attachment/r7rs.pdf)
---

A *port* is a source or sink of data. Input ports deliver data and output ports
accept it. Every I/O procedure takes the port as an optional last argument that
defaults to the current port. The procedures that read and write through ports
are documented on [[io:]].

```scheme
(define in (open-input-string "hello world"))
(read in)                       ;=> hello
(read-char in)                  ;=> #\space
(define out (open-output-string))
(write 'x out)
(get-output-string out)         ;=> "x"
```

## Textual and binary ports

A *textual* port carries characters and is used with [[read-char]], [[read-line]],
[[write-string]], [[read]] and [[write]]. A *binary* port carries bytes and is used
with [[read-u8]], [[read-bytevector]] and [[write-u8]]. It is an error to apply a
textual operation to a binary port, or a binary operation to a textual port.
Whether a port can be both is implementation-dependent. In Guile every port is
both textual and binary, while chibi keeps string ports textual-only.

Text encoding and line-ending translation for file ports are implementation-defined,
and R7RS has no procedure to choose an encoding.

## Closing

Closing a port releases its underlying resource. Closing a port that is already
closed has no effect, and it is an error to read from or write to a closed port.
Garbage collection is not guaranteed to close ports, so you should close file
ports explicitly or use [[call-with-port]], which closes the port only when its
procedure returns normally.

## Errors

Opening a file that cannot be opened signals an error that satisfies
[[exceptions:file-error?]]. Errors while parsing data with [[read]] satisfy
[[exceptions:read-error?]].

> **Portability:** Guile 3.0 signals a plain error rather than one that satisfies
> `file-error?` when a file cannot be opened or deleted. If the code must run on
> Guile, catch file errors with a `guard` clause that does not depend on
> `file-error?`.

## Predicates

@proc port?
(port? obj) → boolean

Returns `#t` if *obj* is a port.

```scheme
(port? (open-input-string ""))  ;=> #t
(port? (current-output-port))   ;=> #t
(port? "")                      ;=> #f
```

see: input-port?, textual-port?

@proc input-port?
(input-port? obj) → boolean
(output-port? obj) → boolean
alias: output-port?

Returns `#t` if *obj* is an input port (`input-port?`) or an output port (`output-port?`).

A closed port still satisfies the predicate it satisfied when it was open, so use
[[input-port-open?]] to test whether a port is still usable.

```scheme
(input-port? (open-input-string "a"))   ;=> #t
(input-port? (open-output-string))      ;=> #f
(output-port? (open-output-bytevector)) ;=> #t
(output-port? 'stdout)                  ;=> #f
(let ((p (open-input-string "a")))
  (close-port p)
  (input-port? p))                      ;=> #t
```

@proc textual-port?
(textual-port? obj) → boolean
(binary-port? obj) → boolean
alias: binary-port?

Returns `#t` if *obj* is a textual port (`textual-port?`) or a binary port (`binary-port?`).

A port may satisfy both predicates in implementations that do not separate the two
kinds.

```scheme
(textual-port? (open-input-string ""))        ;=> #t
(binary-port? (open-input-bytevector #u8()))  ;=> #t
(textual-port? (current-output-port))         ;=> #t
(textual-port? 42)                            ;=> #f
(binary-port? (open-input-string ""))         ; unspecified: #f in chibi, #t in Guile
```

@proc input-port-open?
(input-port-open? port) → boolean
(output-port-open? port) → boolean
alias: output-port-open?

Returns `#t` if *port* is open and capable of input (`input-port-open?`) or output (`output-port-open?`).

```scheme
(define p (open-input-string "abc"))
(input-port-open? p)          ;=> #t
(close-port p)
(input-port-open? p)          ;=> #f
(define q (open-output-string))
(close-output-port q)
(output-port-open? q)         ;=> #f
```

## Current ports

@param current-input-port
(current-input-port) → port

Returns the default textual input port, a parameter that `parameterize` can rebind.

Every input procedure whose *port* argument is omitted reads from this port. The
initial value is implementation-defined and is normally standard input. You can
rebind it with [[parameters:parameterize]], and the old binding is restored when
the body exits, including when it exits by an escape.

```scheme
(parameterize ((current-input-port (open-input-string "42 rest")))
  (read))                                 ;=> 42
(parameterize ((current-input-port (open-input-string "l1\nl2")))
  (read-line))                            ;=> "l1"
(input-port? (current-input-port))        ;=> #t
```

see: with-input-from-file, current-output-port

@param current-output-port
(current-output-port) → port

Returns the default textual output port, a parameter that `parameterize` can rebind.

Every output procedure whose *port* argument is omitted, including [[display]] and
[[newline]], writes to this port. The initial value is implementation-defined
and is normally standard output. Rebinding it to a string port captures output:

```scheme
(define out (open-output-string))
(parameterize ((current-output-port out))
  (display "total: ")
  (write 42))
(get-output-string out)                   ;=> "total: 42"
(output-port? (current-output-port))      ;=> #t
```

see: with-output-to-file, current-error-port

@param current-error-port
(current-error-port) → port

Returns the default textual port for error messages, a parameter that `parameterize` can rebind.

The initial value is implementation-defined and is normally standard error. No
standard procedure writes to it implicitly, so you have to pass it explicitly.

```scheme
(define err (open-output-string))
(parameterize ((current-error-port err))
  (display "warning" (current-error-port)))
(get-output-string err)                   ;=> "warning"
```

## String ports

@proc open-input-string
(open-input-string string) → port

Returns a textual input port that delivers the characters of *string*.

The effect of modifying *string* while the port is in use is unspecified. Reading
past the last character returns an end-of-file object.

```scheme
(define p (open-input-string "(a b) 42"))
(read p)                      ;=> (a b)
(read p)                      ;=> 42
(eof-object? (read p))        ;=> #t
(read-line (open-input-string "a\nb"))  ;=> "a"
```

@proc open-output-string
(open-output-string) → port

Returns a textual output port that accumulates characters for [[get-output-string]].

```scheme
(define out (open-output-string))
(write "hi" out)
(write-char #\! out)
(get-output-string out)       ;=> "\"hi\"!"
```

@proc get-output-string
(get-output-string port) → string

Returns a string of the characters written to *port* so far.

Each call returns a new string, and the port keeps accumulating characters after
the call. It is an error if *port* was not created by [[open-output-string]].
Retrieve the string before closing the port, because both Guile and chibi raise
an error on a closed string port.

```scheme
(define out (open-output-string))
(get-output-string out)       ;=> ""
(write-string "ab" out)
(get-output-string out)       ;=> "ab"
(write-string "cd" out)
(get-output-string out)       ;=> "abcd"
(close-port out)
(get-output-string out)       ;=> error
```

```scheme
(get-output-string (open-input-string "x"))  ;=> error
```

## Bytevector ports

@proc open-input-bytevector
(open-input-bytevector bytevector) → port

Returns a binary input port that delivers the bytes of *bytevector*.

```scheme
(define p (open-input-bytevector (bytevector 1 2 3)))
(read-u8 p)                   ;=> 1
(read-bytevector 5 p)         ;=> #u8(2 3)
(eof-object? (read-u8 p))     ;=> #t
```

@proc open-output-bytevector
(open-output-bytevector) → port

Returns a binary output port that accumulates bytes for [[get-output-bytevector]].

```scheme
(define out (open-output-bytevector))
(write-u8 1 out)
(write-bytevector (bytevector 2 3) out)
(get-output-bytevector out)   ;=> #u8(1 2 3)
```

@proc get-output-bytevector
(get-output-bytevector port) → bytevector

Returns a bytevector of the bytes written to *port* so far.

Each call returns a newly allocated bytevector. It is an error if *port* was not
created by [[open-output-bytevector]].

```scheme
(define out (open-output-bytevector))
(get-output-bytevector out)   ;=> #u8()
(write-u8 255 out)
(get-output-bytevector out)   ;=> #u8(255)
(get-output-bytevector (open-output-string))  ;=> error
```

To encode text, use [[bytevectors:string->utf8]] rather than a port.

## File ports

@proc open-input-file
(open-input-file string) → port
(open-binary-input-file string) → port
alias: open-binary-input-file
lib: (scheme file)

Opens the file named *string* and returns a textual (`open-input-file`) or binary (`open-binary-input-file`) input port.

If the file does not exist or cannot be opened, an error satisfying
[[exceptions:file-error?]] is signalled. The port stays open until it is closed,
so [[call-with-input-file]] or [[call-with-port]] is usually a better choice.

```scheme
(open-input-file "/nonexistent/data.txt")  ;=> error
```

```scheme skip=guile
(file-error?
  (guard (e (#t e))
    (open-input-file "/nonexistent/data.txt")))  ;=> #t
```

```scheme no-test
(define p (open-binary-input-file "image.png"))
(read-bytevector 8 p)   ; the PNG signature
(close-port p)
```

@proc open-output-file
(open-output-file string) → port
(open-binary-output-file string) → port
alias: open-binary-output-file
lib: (scheme file)

Creates the file named *string* and returns a textual (`open-output-file`) or binary (`open-binary-output-file`) output port.

If the file cannot be opened, an error satisfying [[exceptions:file-error?]] is
signalled. If the file already exists, the effect is unspecified, and both Guile
and chibi truncate it. R7RS has no append mode.

```scheme
(open-output-file "/nonexistent/dir/out.txt")  ;=> error
```

```scheme no-test
(define p (open-output-file "out.txt"))
(write-string "line 1\n" p)
(close-port p)
```

@proc call-with-input-file
(call-with-input-file string proc) → obj ...
lib: (scheme file)

Opens the file named *string* for textual input, calls *proc* with the port and returns its values.

The port is closed when *proc* returns, but if *proc* escapes through a
continuation, the port is left open. This procedure is equivalent to
`(call-with-port (open-input-file string) proc)`. It signals an error that
satisfies [[exceptions:file-error?]] if the file cannot be opened.

```scheme no-test
(call-with-input-file "config.scm" read)   ; first datum of the file
(call-with-input-file "notes.txt"
  (lambda (p)
    (let loop ((n 0))
      (if (eof-object? (read-line p)) n (loop (+ n 1))))))  ; line count
```

```scheme
(call-with-input-file "/nonexistent/x" read)  ;=> error
```

see: with-input-from-file

@proc call-with-output-file
(call-with-output-file string proc) → obj ...
lib: (scheme file)

Opens the file named *string* for textual output, calls *proc* with the port and returns its values.

The port is closed when *proc* returns, but if *proc* escapes, the port is left
open. Existing files are handled as by [[open-output-file]].

```scheme no-test
(call-with-output-file "data.scm"
  (lambda (p)
    (write '(config (debug #t)) p)
    (newline p)))
```

```scheme
(call-with-output-file "/nonexistent/dir/x" (lambda (p) 'done))  ;=> error
```

@proc with-input-from-file
(with-input-from-file string thunk) → obj ...
lib: (scheme file)

Calls *thunk* with [[current-input-port]] bound to a new input port on the file *string*.

The binding is made as by [[parameters:parameterize]]. When *thunk* returns, the
port is closed, the previous current input port is restored, and the values of
*thunk* are returned. If *thunk* escapes, the binding is undone as with
`parameterize`, and whether the port is closed is unspecified.

```scheme no-test
(with-input-from-file "words.txt" read-line)   ; first line of the file
(with-input-from-file "data.scm"
  (lambda ()
    (let loop ((acc '()))
      (let ((x (read)))
        (if (eof-object? x) (reverse acc) (loop (cons x acc)))))))
```

```scheme
(with-input-from-file "/nonexistent/x" read)  ;=> error
```

To read from a string in the same way, bind the current input port directly, as
in `(parameterize ((current-input-port (open-input-string s))) (thunk))`.

see: call-with-input-file

@proc with-output-to-file
(with-output-to-file string thunk) → obj ...
lib: (scheme file)

Calls *thunk* with [[current-output-port]] bound to a new output port on the file *string*.

The port is closed, the previous port restored and escapes handled in the same
way as for [[with-input-from-file]]. Existing files
are handled as by [[open-output-file]]. Every [[display]], [[write]] and
[[newline]] without an explicit port inside *thunk* goes to the file.

```scheme no-test
(with-output-to-file "report.txt"
  (lambda ()
    (display "total: ")
    (write 42)
    (newline)))
```

```scheme
(with-output-to-file "/nonexistent/dir/x" (lambda () 'done))  ;=> error
```

@proc file-exists?
(file-exists? string) → boolean
lib: (scheme file)

Returns `#t` if the file named *string* exists when the call is made.

Guile and chibi also return `#t` for directories. The answer can be out of date
by the time the file is opened, so it is better to handle the error from
[[open-input-file]] than to test first.

```scheme
(file-exists? "/nonexistent/x")   ;=> #f
(file-exists? "/")                ;=> #t
```

@proc delete-file
(delete-file string) → unspecified
lib: (scheme file)

Deletes the file named *string*.

If the file does not exist or cannot be deleted, an error satisfying
[[exceptions:file-error?]] is signalled.

```scheme
(delete-file "/nonexistent/x")    ;=> error
```

```scheme no-test
(when (file-exists? "out.tmp")
  (delete-file "out.tmp"))
```

## Closing ports

@proc call-with-port
(call-with-port port proc) → obj ...

Calls *proc* with *port*, closes *port* when *proc* returns, and returns the values of *proc*.

If *proc* exits by an escape through a continuation or by a raised exception,
the port is not closed, because the continuation may be re-entered. When the
port must be closed on every exit, combine `call-with-port` with
[[exceptions:guard]] or [[control:dynamic-wind]].

```scheme
(call-with-port (open-input-string "x y") read)  ;=> x
(define p (open-input-string "x y"))
(call-with-port p read)
(input-port-open? p)                    ;=> #f
```

An escape leaves the port open:

```scheme
(define p (open-input-string "x y"))
(call/cc
  (lambda (k)
    (call-with-port p (lambda (port) (k 'escaped)))))  ;=> escaped
(input-port-open? p)                    ;=> #t
```

see: call-with-input-file, close-port

@proc close-port
(close-port port) → unspecified

Closes *port*, releasing its underlying resource.

If the port is both an input and an output port, both sides are closed. Closing
an already closed port has no effect.

```scheme
(define p (open-input-string "abc"))
(close-port p)
(close-port p)                ; no effect
(input-port-open? p)          ;=> #f
(read-char p)                 ;=> error
```

@proc close-input-port
(close-input-port port) → unspecified
(close-output-port port) → unspecified
alias: close-output-port

Closes the input side (`close-input-port`) or output side (`close-output-port`) of *port*.

For a port that is both input and output, such as a socket, each side can be
closed separately. It is an error to apply `close-input-port` to a port that is not
an input port, or `close-output-port` to one that is not an output port. Closing a
closed port has no effect.

```scheme
(define in (open-input-string "abc"))
(close-input-port in)
(input-port-open? in)         ;=> #f
(define out (open-output-string))
(close-output-port out)
(close-output-port out)       ; no effect
(output-port-open? out)       ;=> #f
```

see: close-port
