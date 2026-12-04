;; Doctest driver: reads a case file produced by doctest.py and evaluates
;; every block in a fresh R7RS environment.
;; Case file format: a sequence of
;;   (block "id" ("(import specs)" ...) ((form-text kind expected-text) ...))
;; kind is one of: none, value, error, output, value+output
;; The implementation-specific prelude (imports and `make-env`) is prepended
;; by doctest.py; see PRELUDES there.

(define (read-all-from-string s)
  (let ((p (open-input-string s)))
    (let loop ((acc '()))
      (let ((x (read p)))
        (if (eof-object? x) (reverse acc) (loop (cons x acc)))))))

(define (->string obj)
  (let ((p (open-output-string))) (write obj p) (get-output-string p)))

(define (string-trim-right* s)
  (let loop ((i (string-length s)))
    (if (and (> i 0) (memv (string-ref s (- i 1)) '(#\space #\newline #\tab)))
        (loop (- i 1))
        (substring s 0 i))))

(define failures 0)
(define passes 0)
(define skipped 0)

(define (fail! id form msg)
  (set! failures (+ failures 1))
  (display "FAIL ") (display id) (newline)
  (display "  form:     ") (display form) (newline)
  (display "  ") (display msg) (newline))

(define (eval-capturing form env)
  ;; returns (values result-list output-string) ; result-list = list of values
  (let ((port (open-output-string)))
    (let ((vals (parameterize ((current-output-port port))
                  (call-with-values (lambda () (eval form env)) list))))
      (values vals (get-output-string port)))))

(define (expected-matches? vals expected-text)
  (cond
   ((and (>= (string-length expected-text) 2)
         (string=? (substring expected-text 0 2) "#<"))
    #t)                                   ; unreadable, skip
   (else
    (let ((exp (guard (e (#t 'unreadable)) (read-all-from-string expected-text))))
      (cond
       ((eq? exp 'unreadable) #f)
       ;; (values a b ...) notation
       ((and (= (length exp) 1) (pair? (car exp)) (eq? (caar exp) 'values))
        (equal? vals (cdar exp)))
       ((= (length vals) 1)
        (or (equal? (car vals) (car exp))
            (string=? (->string (car vals)) expected-text)))
       (else (equal? vals exp)))))))

(define (describe-condition e)
  (if (and (error-object? e) (string? (error-object-message e)))
      (string-append (error-object-message e) " " (->string (error-object-irritants e)))
      (->string e)))

(define (show-vals vals)
  (if (= (length vals) 1) (->string (car vals)) (->string (cons 'values vals))))

(define (check id form-text kind expected output-expected vals out)
  (case kind
    ((none) (set! passes (+ passes 1)))
    ((error) (fail! id form-text (string-append "expected an error, got: " (show-vals vals))))
    (else
     (let ((ok-val (or (not (memq kind '(value value+output)))
                       (expected-matches? vals expected)))
           (ok-out (or (not (memq kind '(output value+output)))
                       (string=? (string-trim-right* out)
                                 (string-trim-right* output-expected)))))
       (if (and ok-val ok-out)
           (set! passes (+ passes 1))
           (fail! id form-text
                  (string-append
                   (if ok-val ""
                       (string-append "expected: " expected "\n  got:      " (show-vals vals)))
                   (if ok-out ""
                       (string-append "\n  expected output: " (->string output-expected)
                                      "\n  got output:      " (->string out))))))))))

(define (run-case id env form-text kind expected output-expected)
  (guard (e (#t (if (eq? kind 'error)
                    (set! passes (+ passes 1))
                    (fail! id form-text (string-append "raised:   " (describe-condition e))))))
    (let loop ((fs (read-all-from-string form-text)) (vals '()) (out ""))
      (if (pair? fs)
          (call-with-values (lambda () (eval-capturing (car fs) env))
            (lambda (v o) (loop (cdr fs) v (string-append out o))))
          (check id form-text kind expected output-expected vals out)))))

(define (run-block blk)
  ;; blk = (block id (import-spec-text ...) cases)
  (let* ((id (list-ref blk 1))
         (specs (map (lambda (s) (car (read-all-from-string s))) (list-ref blk 2)))
         (env (guard (e (#t (set! skipped (+ skipped 1))
                            (display "SKIP ") (display id) (display " ")
                            (display (if (error-object? e) (describe-condition e) "cannot build environment"))
                            (newline)
                            #f))
                (apply make-env specs))))
    (when env
      (for-each (lambda (c)
                  (run-case id env (list-ref c 0) (list-ref c 1) (list-ref c 2) (list-ref c 3)))
                (list-ref blk 3)))))

(let* ((args (command-line))
       (file (list-ref args (- (length args) 1))))
  (with-input-from-file file
    (lambda ()
      (let loop ()
        (let ((blk (read)))
          (unless (eof-object? blk)
            (run-block blk)
            (loop))))))
  (display "passed: ") (display passes) (display "  failed: ") (display failures)
  (display "  skipped: ") (display skipped) (newline)
  (exit (if (= failures 0) 0 1)))
