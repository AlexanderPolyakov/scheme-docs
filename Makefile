PY ?= python3

.PHONY: build test lint coverage check serve clean

build:
	$(PY) tools/build.py

test:
	$(PY) tools/doctest.py

lint:
	$(PY) tools/lint.py

coverage:
	$(PY) tools/coverage.py

check: lint test coverage
	$(PY) tools/build.py --strict

serve: build
	cd site && $(PY) -m http.server 8000

clean:
	rm -rf site
