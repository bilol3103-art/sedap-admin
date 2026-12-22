.PHONY: run test lint build

run:
	python3 -m server.main

test:
	python3 -m unittest discover -s tests -v

lint:
	python3 scripts/lint.py

build:
	python3 scripts/build_check.py
