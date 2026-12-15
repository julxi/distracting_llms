# Code checks. Needs uv (docs/TOOLS.md), which installs the tools at the versions in uv.lock.

# Another project's active virtual environment would only make uv print a warning.
unexport VIRTUAL_ENV

.PHONY: help check lint format-check types fix

help:
	@echo "make check   run all checks; changes nothing"
	@echo "make fix     format the code and apply safe lint fixes"
	@echo "Single checks: make lint | format-check | types"

check: lint format-check types

lint:
	uv run --locked ruff check .

format-check:
	uv run --locked ruff format --check .

types:
	uv run --locked mypy

fix:
	uv run --locked ruff check --fix .
	uv run --locked ruff format .
