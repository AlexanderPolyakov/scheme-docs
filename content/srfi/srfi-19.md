---
title: "SRFI 19: Time Data Types and Procedures"
summary: Time objects for UTC, TAI, monotonic and CPU clocks, durations, calendar dates, Julian days and date formatting.
group: Concurrency & time
order: 2
lib: (srfi 19)
spec: [SRFI 19](https://srfi.schemers.org/srfi-19/srfi-19.html)
imports: (srfi 19)
---

SRFI 19 defines two data types. A *time* is a count of seconds and nanoseconds on a
named clock. A *date* is a broken-down calendar time (year, month, day, hour, …) with
a fixed offset from UTC. The SRFI provides procedures that convert between the
clocks, between times and dates, to and from Julian days, and between dates and
strings. The SRFI is final.

R7RS `(scheme time)` provides only [[system:current-second]] and
[[system:current-jiffy]], so SRFI 19 is the portable choice when you need calendars
and date formatting. Guile provides `(srfi 19)`, but Chibi does not.

## Time types

| Constant | Clock |
|---|---|
| [[time-utc]] | seconds since 1970-01-01T00:00:00Z, without leap seconds (POSIX time) |
| [[time-tai]] | International Atomic Time; counts leap seconds, 37 s ahead of UTC since 2017 |
| [[time-monotonic]] | a clock that never goes backwards; in Guile, the same scale as TAI |
| [[time-duration]] | an interval rather than a point in time |
| [[time-process]] | CPU time used by the current process |
| [[time-thread]] | CPU time used by the current thread |

Every time object carries its type. Comparisons and differences require both
arguments to have the same type and signal an error otherwise, so you have to convert
one of the times first. The nanosecond field is in `[0, 999999999]` for non-negative
times, but a negative duration may carry negative nanoseconds.

## Dates and zone offsets

The *zone offset* of a date is given in seconds east of UTC, so `3600` means
`+01:00` and `-18000` means `-05:00`. The offset is a fixed number and has no
daylight-saving rules attached to it the way a time zone does. Procedures that build
dates (`time-utc->date`, `julian-day->date`, [[current-date]], and [[string->date]]
without `~z`) default the offset to the local time zone, so their results depend on
the machine. If the result must be reproducible, pass *tz-offset* explicitly.

```scheme
(define d (make-date 0 30 15 9 4 12 2026 0))
(date->string d "~Y-~m-~d ~H:~M:~S")                      ;=> "2026-12-04 09:15:30"
(date->string (time-utc->date (date->time-utc d) 3600) "~4") ;=> "2026-12-04T10:15:30+0100"
```

Guile prints times and dates as `#<time ...>` and `#<date ...>`, so the examples on
this page read their fields with accessors instead.

> **Note:** Guile's `(srfi 19)` exports `current-time`, which shadows Guile's
> built-in procedure of that name and differs from SRFI 18's `current-time`. If you
> import both `(srfi 18)` and `(srfi 19)` into the same library, add a prefix to one
> of them.

## Constants

@const time-utc
alias: time-tai, time-monotonic, time-duration, time-process, time-thread

Name the six time types.

Each constant's value is the symbol of the same name. You pass these values to
[[make-time]], [[current-time]] and [[time-resolution]], and compare them with the
result of [[time-type]] using `eq?`.

```scheme
time-utc                               ;=> time-utc
(eq? time-tai 'time-tai)               ;=> #t
(time-type (make-time time-duration 0 5))  ;=> time-duration
```

## Current time

@proc current-time
(current-time) → time
(current-time time-type) → time

Returns the current time on the clock named by *time-type*, defaulting to [[time-utc]].

It is an error to pass `time-duration` as *time-type*. Guile also signals an error
for `time-thread`.

```scheme
(time-type (current-time))                  ;=> time-utc
(time-type (current-time time-monotonic))   ;=> time-monotonic
(time-type (current-time time-process))     ;=> time-process
(current-time time-duration)                ;=> error
```

@proc current-date
(current-date) → date
(current-date tz-offset) → date

Returns the current date in the zone *tz-offset* seconds east of UTC.

*tz-offset* defaults to the local time zone.

```scheme
(date-zone-offset (current-date 0))         ;=> 0
(date-zone-offset (current-date -18000))    ;=> -18000
(date? (current-date))                      ;=> #t
```

@proc current-julian-day
(current-julian-day) → real
(current-modified-julian-day) → real
alias: current-modified-julian-day

Returns the current Julian day or Modified Julian day.

Guile returns exact rationals. [[date->julian-day]] describes Julian days in more
detail.

```scheme
(> (current-julian-day) 2460000)            ;=> #t
(exact? (current-modified-julian-day))      ;=> #t
```

@proc time-resolution
(time-resolution) → k
(time-resolution time-type) → k

Returns the resolution in nanoseconds of the clock named by *time-type*.

*time-type* defaults to [[time-utc]]. Guile reports 1000 for the wall clocks, which
means microsecond resolution.

```scheme
(exact-integer? (time-resolution))          ;=> #t
(positive? (time-resolution time-tai))      ;=> #t
```

## Time objects

@proc make-time
(make-time time-type nanosecond second) → time

Returns a new time of type *time-type* with the given fields.

The nanoseconds come before the seconds in the argument list. Guile does not
validate the fields, and an out-of-range nanosecond produces a time that later
arithmetic handles incorrectly.

```scheme
(define t (make-time time-utc 500000000 10))
(time-second t)                        ;=> 10
(time-nanosecond t)                    ;=> 500000000
(time-type t)                          ;=> time-utc
```

@proc time?
(time? obj) → boolean

Returns `#t` if *obj* is an SRFI 19 time object.

```scheme
(time? (make-time time-duration 0 1))  ;=> #t
(time? (current-date))                 ;=> #f
(time? 10)                             ;=> #f
```

@proc time-type
(time-type time) → symbol
(time-second time) → integer
(time-nanosecond time) → integer
alias: time-second, time-nanosecond

Return the type, whole seconds and nanoseconds of *time*.

```scheme
(define t (make-time time-tai 250 1700000000))
(time-type t)                          ;=> time-tai
(time-second t)                        ;=> 1700000000
(time-nanosecond t)                    ;=> 250
```

@proc set-time-type!
(set-time-type! time time-type) → unspecified
(set-time-second! time integer) → unspecified
(set-time-nanosecond! time integer) → unspecified
alias: set-time-second!, set-time-nanosecond!

Store a new type, seconds or nanoseconds in *time*.

`set-time-type!` only changes the type label and does not convert the value. To
move a time from one clock to another, use the conversion procedures.

```scheme
(define t (make-time time-utc 0 100))
(set-time-second! t 200)
(set-time-nanosecond! t 5)
(list (time-second t) (time-nanosecond t))  ;=> (200 5)
(set-time-type! t time-tai)
(time-type t)                               ;=> time-tai
(time-second t)                             ;=> 200
```

@proc copy-time
(copy-time time) → time

Returns a new time with the same type and fields as *time*.

```scheme
(define a (make-time time-duration 0 5))
(define b (copy-time a))
(set-time-second! b 9)
(time-second a)                        ;=> 5
(time-second b)                        ;=> 9
```

## Comparison

@proc time=?
(time=? time1 time2) → boolean
(time<? time1 time2) → boolean
(time<=? time1 time2) → boolean
(time>? time1 time2) → boolean
(time>=? time1 time2) → boolean
alias: time<?, time<=?, time>?, time>=?

Compare two times of the same type.

Each procedure takes exactly two arguments. An error is signalled if the types
differ, even when the two times represent the same instant.

```scheme
(define a (make-time time-utc 0 1))
(define b (make-time time-utc 500000000 1))
(time<? a b)                           ;=> #t
(time=? a (make-time time-utc 0 1))    ;=> #t
(time>=? a a)                          ;=> #t
(time>? a a)                           ;=> #f
(time=? a (make-time time-tai 0 1))    ;=> error
```

## Arithmetic

@proc time-difference
(time-difference time1 time2) → time
(time-difference! time1 time2) → time
alias: time-difference!

Returns *time1* minus *time2* as a [[time-duration]].

Both arguments must have the same type. `time-difference!` may reuse *time1* for the
result, and Guile does so, which means you should only use the return value
afterwards and not *time1*. The difference between two TAI times counts leap seconds,
but the difference between two UTC times does not.

```scheme
(define a (make-time time-utc 0 10))
(define b (make-time time-utc 500000000 7))
(define d (time-difference a b))
(time-type d)                          ;=> time-duration
(list (time-second d) (time-nanosecond d))  ;=> (2 500000000)
(define n (time-difference b a))
(list (time-second n) (time-nanosecond n))  ;=> (-2 -500000000)
(time-difference a (make-time time-tai 0 1))  ;=> error
```

For example, the last day of 2016 ended with a leap second, so it is one second
longer in TAI:

```scheme
(define (day-length ->time)
  (time-second (time-difference (->time (make-date 0 0 0 0 1 1 2017 0))
                                (->time (make-date 0 0 0 0 31 12 2016 0)))))
(day-length date->time-utc)            ;=> 86400
(day-length date->time-tai)            ;=> 86401
```

@proc add-duration
(add-duration time duration) → time
(add-duration! time duration) → time
(subtract-duration time duration) → time
(subtract-duration! time duration) → time
alias: add-duration!, subtract-duration, subtract-duration!

Returns *time* plus or minus *duration*, with the type of *time*.

*duration* must have type [[time-duration]], and an error is signalled otherwise.
The `!` forms may modify and return *time*. Adding 86400 seconds to a UTC time moves
it by one calendar day only when no leap second falls in between. SRFI 19 has no
procedure for adding to the fields of a date.

```scheme
(define t (make-time time-utc 0 10))
(define d (make-time time-duration 500000000 1))
(time-second (add-duration t d))       ;=> 11
(time-nanosecond (add-duration t d))   ;=> 500000000
(time-second (subtract-duration t d))  ;=> 8
(time-second t)                        ;=> 10
(add-duration t t)                     ;=> error
```

```scheme
(define t (make-time time-tai 0 4))
(define r (subtract-duration! t (make-time time-duration 0 1)))
(time-second r)                        ;=> 3
```

## Dates

@proc make-date
(make-date nanosecond second minute hour day month year zone-offset) → date

Returns a new date with the given fields.

The fields are given from the smallest unit to the largest, followed by the zone
offset in seconds east of UTC. Their ranges are *nanosecond* `[0, 999999999]`,
*second* `[0, 60]` (60 for a leap second), *minute* `[0, 59]`, *hour* `[0, 23]`, *day*
`[1, 31]` and *month* `[1, 12]`. Guile does not validate the fields, so it accepts an
impossible date such as February 31 and normalizes it when the date is converted to a
time.

```scheme
(define d (make-date 0 5 4 3 2 1 2026 -18000))
(date-year d)                          ;=> 2026
(date-hour d)                          ;=> 3
(date->string d "~4")                  ;=> "2026-01-02T03:04:05-0500"
(date->string (time-utc->date (date->time-utc (make-date 0 0 0 0 31 2 2024 0)) 0) "~1")
                                       ;=> "2024-03-02"
```

@proc date?
(date? obj) → boolean

Returns `#t` if *obj* is a date.

```scheme
(date? (make-date 0 0 0 0 1 1 2000 0)) ;=> #t
(date? (current-time))                 ;=> #f
```

@proc date-year
(date-year date) → integer
(date-month date) → integer
(date-day date) → integer
(date-hour date) → integer
(date-minute date) → integer
(date-second date) → integer
(date-nanosecond date) → integer
(date-zone-offset date) → integer
alias: date-month, date-day, date-hour, date-minute, date-second, date-nanosecond, date-zone-offset

Return the fields of *date*.

Dates are immutable, and SRFI 19 defines no setters for them.

```scheme
(define d (make-date 250 5 4 3 2 1 2026 3600))
(list (date-year d) (date-month d) (date-day d))           ;=> (2026 1 2)
(list (date-hour d) (date-minute d) (date-second d))       ;=> (3 4 5)
(date-nanosecond d)                                        ;=> 250
(date-zone-offset d)                                       ;=> 3600
```

@proc date-year-day
(date-year-day date) → k

Returns the day of the year of *date*, 1 for January 1.

```scheme
(date-year-day (make-date 0 0 0 0 1 1 2026 0))    ;=> 1
(date-year-day (make-date 0 0 0 0 31 12 2026 0))  ;=> 365
(date-year-day (make-date 0 0 0 0 31 12 2024 0))  ;=> 366
```

@proc date-week-day
(date-week-day date) → k

Returns the day of the week of *date*, 0 for Sunday through 6 for Saturday.

```scheme
(date-week-day (make-date 0 0 0 0 4 12 2026 0))   ;=> 5
(date-week-day (make-date 0 0 0 0 6 12 2026 0))   ;=> 0
```

@proc date-week-number
(date-week-number date day-of-week-starting-week) → integer

Returns the week of the year of *date*, counting from 0 at the first full week.

Weeks begin on *day-of-week-starting-week*, which is 0 for Sunday and 1 for Monday.
In Guile, days in the partial week before the first such day yield -1. If you need
ISO 8601 week numbers, use `date->string` with `~V`.

```scheme
(define d (make-date 0 0 0 0 29 2 2024 0))   ; a Thursday; 2024-01-01 is a Monday
(date-week-number d 0)                       ;=> 7
(date-week-number d 1)                       ;=> 8
(date-week-number (make-date 0 0 0 0 6 1 2024 0) 0)  ;=> -1
(date->string d "~V")                        ;=> "09"
```

## Converting between clocks

@proc time-utc->time-tai
(time-utc->time-tai time) → time
(time-utc->time-tai! time) → time
(time-tai->time-utc time) → time
(time-tai->time-utc! time) → time
alias: time-utc->time-tai!, time-tai->time-utc, time-tai->time-utc!

Converts between UTC and TAI times, applying the leap-second table.

The `!` forms may modify and return their argument. UTC time has no representation
for a leap second, so a TAI time that falls inside one maps to the UTC second after
it.

```scheme
(define u (make-time time-utc 0 1483228800))   ; 2017-01-01T00:00:00Z
(time-second (time-utc->time-tai u))           ;=> 1483228837
(time-type (time-utc->time-tai u))             ;=> time-tai
(time-second (time-tai->time-utc (make-time time-tai 0 1483228837)))  ;=> 1483228800
(time-second (time-utc->time-tai (make-time time-utc 0 1483228799)))  ;=> 1483228835
```

@proc time-monotonic->time-utc
(time-monotonic->time-utc time) → time
(time-monotonic->time-utc! time) → time
(time-monotonic->time-tai time) → time
(time-monotonic->time-tai! time) → time
(time-utc->time-monotonic time) → time
(time-utc->time-monotonic! time) → time
(time-tai->time-monotonic time) → time
(time-tai->time-monotonic! time) → time
alias: time-monotonic->time-utc!, time-monotonic->time-tai, time-monotonic->time-tai!, time-utc->time-monotonic, time-utc->time-monotonic!, time-tai->time-monotonic, time-tai->time-monotonic!

Converts between monotonic time and UTC or TAI.

The relation between the monotonic clock and the others is implementation-dependent.
In Guile, monotonic time uses the TAI scale, so the TAI conversions only change the
type.

```scheme
(define m (make-time time-monotonic 0 1483228837))
(time-second (time-monotonic->time-utc m))     ;=> 1483228800
(time-second (time-monotonic->time-tai m))     ;=> 1483228837
(time-type (time-utc->time-monotonic (make-time time-utc 0 0)))  ;=> time-monotonic
```

## Converting between times and dates

@proc time-utc->date
(time-utc->date time) → date
(time-utc->date time tz-offset) → date
(time-tai->date time) → date
(time-tai->date time tz-offset) → date
(time-monotonic->date time) → date
(time-monotonic->date time tz-offset) → date
alias: time-tai->date, time-monotonic->date

Returns the date of *time* in the zone *tz-offset* seconds east of UTC.

*tz-offset* defaults to the local time zone. When `time-tai->date` is given an
instant inside a leap second, the resulting date has 60 in its second field.

```scheme
(define t (make-time time-utc 0 0))
(date->string (time-utc->date t 0) "~4")       ;=> "1970-01-01T00:00:00Z"
(date->string (time-utc->date t 3600) "~4")    ;=> "1970-01-01T01:00:00+0100"
(date-second (time-tai->date (make-time time-tai 0 1483228836) 0))  ;=> 60
```

@proc date->time-utc
(date->time-utc date) → time
(date->time-tai date) → time
(date->time-monotonic date) → time
alias: date->time-tai, date->time-monotonic

Returns the instant denoted by *date* as a time of the named type.

The zone offset of *date* is taken into account, and out-of-range fields are
normalized.

```scheme
(time-second (date->time-utc (make-date 0 0 0 0 1 1 1970 0)))      ;=> 0
(time-second (date->time-utc (make-date 0 0 0 1 1 1 1970 3600)))   ;=> 0
(time-second (date->time-tai (make-date 0 0 0 0 1 1 2026 0)))      ;=> 1767225637
(time-type (date->time-monotonic (make-date 0 0 0 0 1 1 2026 0)))  ;=> time-monotonic
```

## Julian days

The *Julian day* is the number of days since noon UTC on 1 January 4713 BC in the
proleptic Julian calendar. It can be fractional, and its day boundaries fall at noon.
The *Modified Julian day* is the Julian day minus 2400000.5, so its days begin at
midnight and MJD 0 is 1858-11-17. Guile returns exact rationals, which you can pass
to `inexact` for display.

@proc date->julian-day
(date->julian-day date) → real
(date->modified-julian-day date) → real
alias: date->modified-julian-day

Returns the Julian day or Modified Julian day of *date*.

```scheme
(date->julian-day (make-date 0 0 0 12 1 1 2000 0))            ;=> 2451545
(date->julian-day (make-date 0 0 0 13 1 1 2000 3600))         ;=> 2451545
(inexact (date->julian-day (make-date 0 0 0 0 1 1 2000 0)))   ;=> 2451544.5
(date->modified-julian-day (make-date 0 0 0 0 1 1 2000 0))    ;=> 51544
(date->modified-julian-day (make-date 0 0 0 0 17 11 1858 0))  ;=> 0
```

@proc time-utc->julian-day
(time-utc->julian-day time) → real
(time-utc->modified-julian-day time) → real
(time-tai->julian-day time) → real
(time-tai->modified-julian-day time) → real
(time-monotonic->julian-day time) → real
(time-monotonic->modified-julian-day time) → real
alias: time-utc->modified-julian-day, time-tai->julian-day, time-tai->modified-julian-day, time-monotonic->julian-day, time-monotonic->modified-julian-day

Returns the Julian day or Modified Julian day of *time*.

```scheme
(time-utc->julian-day (make-time time-utc 0 0))               ;=> 4881175/2
(time-utc->modified-julian-day (make-time time-utc 0 0))      ;=> 40587
(time-utc->modified-julian-day (make-time time-utc 0 86400))  ;=> 40588
```

@proc julian-day->date
(julian-day->date jd) → date
(julian-day->date jd tz-offset) → date
(modified-julian-day->date mjd) → date
(modified-julian-day->date mjd tz-offset) → date
alias: modified-julian-day->date

Returns the date of a Julian day or Modified Julian day in the zone *tz-offset*.

*tz-offset* defaults to the local time zone.

```scheme
(date->string (julian-day->date 2451545 0) "~4")         ;=> "2000-01-01T12:00:00Z"
(date->string (modified-julian-day->date 51544 0) "~4")  ;=> "2000-01-01T00:00:00Z"
(date->string (julian-day->date 2451545 -18000) "~4")    ;=> "2000-01-01T07:00:00-0500"
```

@proc julian-day->time-utc
(julian-day->time-utc jd) → time
(julian-day->time-tai jd) → time
(julian-day->time-monotonic jd) → time
(modified-julian-day->time-utc mjd) → time
(modified-julian-day->time-tai mjd) → time
(modified-julian-day->time-monotonic mjd) → time
alias: julian-day->time-tai, julian-day->time-monotonic, modified-julian-day->time-utc, modified-julian-day->time-tai, modified-julian-day->time-monotonic

Returns the instant of a Julian day or Modified Julian day as a time of the named type.

```scheme
(time-second (julian-day->time-utc 2451545))             ;=> 946728000
(time-second (modified-julian-day->time-utc 40587))      ;=> 0
(time-type (julian-day->time-tai 2451545))               ;=> time-tai
```

## Formatting and parsing

@proc date->string
(date->string date) → string
(date->string date format-string) → string

Returns *date* formatted according to *format-string*.

*format-string* defaults to `"~c"`. Characters other than `~` are copied to the
output, and each `~` directive is replaced as shown in the table below. An unknown
directive signals an error. The names of days and months and the layouts of `~c`,
`~x` and `~X` come from the locale, and the examples show the C locale.

| Directive | Output |
|---|---|
| `~~` | a literal `~` |
| `~a` / `~A` | abbreviated / full weekday name: `Fri`, `Friday` |
| `~b` / `~B` | abbreviated / full month name: `Dec`, `December` |
| `~h` | same as `~b` |
| `~c` | locale date and time: `Fri Dec 04 09:15:30Z 2026` |
| `~d` | day of month, `01`–`31` |
| `~e` | day of month, space-padded, ` 1`–`31` |
| `~D` | `~m/~d/~y` |
| `~f` | seconds with fraction: `30.5` |
| `~H` | hour, `00`–`23` |
| `~I` | hour, `01`–`12` |
| `~k` | hour, space-padded, ` 0`–`23` |
| `~l` | hour, space-padded, ` 1`–`12` |
| `~j` | day of year, `001`–`366` |
| `~m` | month, `01`–`12` |
| `~M` | minute, `00`–`59` |
| `~n` | newline |
| `~N` | nanoseconds, 9 digits |
| `~p` | `AM` / `PM` |
| `~r` | `~I:~M:~S ~p` |
| `~s` | seconds since the UTC epoch |
| `~S` | second, `00`–`60` |
| `~t` | tab |
| `~T` | `~H:~M:~S` |
| `~U` | week of year, weeks starting Sunday, `00`–`53` |
| `~V` | ISO 8601 week of year, `01`–`53` |
| `~W` | week of year, weeks starting Monday, `00`–`53` |
| `~w` | day of week, `0` (Sunday)–`6` |
| `~x` | locale date: `12/04/26` |
| `~X` | locale time: `09:15:30` |
| `~y` | year, last two digits |
| `~Y` | year, at least four digits |
| `~z` | zone offset, RFC 822 style: `+0100`, `-0530` |
| `~Z` | zone name |
| `~1` | `~Y-~m-~d` (ISO 8601 date) |
| `~2` | `~H:~M:~S~z` |
| `~3` | `~H:~M:~S` |
| `~4` | `~Y-~m-~dT~H:~M:~S~z` (ISO 8601 date and time) |
| `~5` | `~Y-~m-~dT~H:~M:~S` |

> **Portability:** Guile writes `Z` rather than `+0000` for `~z` when the offset is
> zero, and writes `00` rather than `12` for `~I` at midnight.

```scheme
(define d (make-date 500000000 30 15 9 4 12 2026 0))
(date->string d "~Y-~m-~d ~H:~M:~S")   ;=> "2026-12-04 09:15:30"
(date->string d "~4")                  ;=> "2026-12-04T09:15:30Z"
(date->string d "~A, ~d ~B ~Y")        ;=> "Friday, 04 December 2026"
(date->string d "~j ~w ~V")            ;=> "338 5 49"
(date->string d "~f ~N")               ;=> "30.5 500000000"
(date->string d "~r")                  ;=> "09:15:30 AM"
(date->string d "100~~")               ;=> "100~"
(date->string d "~q")                  ;=> error
```

```scheme
(define d (make-date 0 0 0 14 4 12 2026 -19800))
(date->string d "~4")                  ;=> "2026-12-04T14:00:00-0530"
(date->string d "~I ~p ~z")            ;=> "02 PM -0530"
(date->string d "~s")                  ;=> "1796412600"
```

@proc string->date
(string->date string template) → date

Parses *string* according to *template* and returns a date.

*template* uses the directives in the table below. Literal characters in
*template* must match the input, and a mismatch or an unknown directive signals an
error. *template* must set the year, month and day, and Guile signals an error if it
does not. Time-of-day fields that the template does not set are zero. The zone offset
defaults to the local time zone, so you should include `~z` if the result must not
depend on the machine. Field ranges are not checked.

| Directive | Skips | Reads |
|---|---|---|
| `~~` | nothing | `~` |
| `~a` / `~A` | to a letter | abbreviated / full weekday name (ignored) |
| `~b` / `~B` / `~h` | to a letter | abbreviated / full month name |
| `~d` | to a digit | day, up to 2 digits |
| `~e` | nothing | day, space-padded |
| `~H` | to a digit | hour, up to 2 digits |
| `~k` | nothing | hour, space-padded |
| `~m` | to a digit | month, up to 2 digits |
| `~M` | to a digit | minute, up to 2 digits |
| `~S` | to a digit | second, up to 2 digits |
| `~N` | to a digit | fraction of a second (Guile extension) |
| `~y` | nothing | two-digit year, placed within 50 years of the current year |
| `~Y` | to a digit | year, up to 4 digits |
| `~z` | to `Z`, `z`, `+` or `-` | zone offset: `Z` or `±hhmm` |

```scheme
(define d (string->date "2026-12-04T09:15:30+0200" "~Y-~m-~dT~H:~M:~S~z"))
(list (date-year d) (date-month d) (date-day d))   ;=> (2026 12 4)
(date-hour d)                                      ;=> 9
(date-zone-offset d)                               ;=> 7200
(date->string d "~4")                              ;=> "2026-12-04T09:15:30+0200"
```

```scheme
(define d (string->date "Dec 4, 2026 7:05 Z" "~b ~d, ~Y ~H:~M ~z"))
(date->string d "~4")                              ;=> "2026-12-04T07:05:00Z"
(date-nanosecond (string->date "2026-12-04 30.25 Z" "~Y-~m-~d ~S.~N ~z"))  ;=> 250000000
(string->date "09:15 Z" "~H:~M ~z")                ;=> error
(string->date "2026-12-04" "~Y/~m/~d")             ;=> error
```
