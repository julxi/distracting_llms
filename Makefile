# Code checks. Needs uv (docs/TOOLS.md), which installs the tools at the versions in uv.lock.

# Another project's active virtual environment would only make uv print a warning.
unexport VIRTUAL_ENV

.PHONY: help check lint format-check types test fix hooks view chat

help:
	@echo "make check   run all checks; changes nothing"
	@echo "make fix     format the code and apply safe lint fixes"
	@echo "make view    show all experiment runs in the browser (Inspect's log viewer)"
	@echo "make chat    chat with a model that gets your prompt only through a translator (projects/scrambled_chat)"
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

# Rebuilds the imported logs each time, so that new results of the older scripts show up too.
view:
	uv run --locked projects/pidgin/import_to_inspect.py
	uv run --locked inspect view start --log-dir projects/pidgin/logs

chat:
	uv run --locked projects/scrambled_chat/app.py
