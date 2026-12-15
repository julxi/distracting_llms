# Code checks. Needs uv (docs/TOOLS.md), which installs the tools at the versions in uv.lock.

# Another project's active virtual environment would only make uv print a warning.
unexport VIRTUAL_ENV

.PHONY: help check lint format-check types test fix hooks

help:
	@echo "make check   run all checks; changes nothing"
	@echo "make fix     format the code and apply safe lint fixes"
	@echo "make hooks   run the checks before every commit that contains code (once per clone)"
	@echo "Single checks: make lint | format-check | types | test"

check: lint format-check types test

lint:
	uv run --locked ruff check .

format-check:
	uv run --locked ruff format --check .

types:
	uv run --locked mypy

test:
	uv run --locked pytest

fix:
	uv run --locked ruff check --fix .
	uv run --locked ruff format .

hooks:
	git config core.hooksPath .githooks
