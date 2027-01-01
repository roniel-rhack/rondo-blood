.PHONY: build test terminal compatibility
build:
	blood build

test:
	blood check
	blood test
	blood lint

terminal: build
	python3 tests/terminal.py

compatibility: build
	python3 tests/compatibility.py
