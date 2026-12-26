# Code checks. Needs uv (docs/TOOLS.md), which installs the tools at the versions in uv.lock.

# Another project's active virtual environment would only make uv print a warning.
unexport VIRTUAL_ENV

.PHONY: help check lint format-check types test fix hooks view chat plant reports

help:
	@echo "make check   run all checks; changes nothing"
	@echo "make fix     format the code and apply safe lint fixes"
	@echo "make view    show all experiment runs in the browser (Inspect's log viewer)"
	@echo "make chat    chat with a model that gets your prompt only through a translator (projects/charades)"
	@echo "make plant   play Study-Plant yourself: plan a food plant for 12 weeks (projects/plant)"
	@echo "make reports recount the data and build all reports as PDF (reports/; needs typst)"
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
	uv run --locked projects/charades/app.py

plant:
	uv run --locked projects/plant/play.py

# One script per report that has data of its own; add new ones here.
reports:
	uv run --locked projects/pidgin/summing_by_model.py
	uv run --locked projects/pidgin/target_by_model.py
	uv run --locked projects/pidgin/terra_pilots_report.py
	for f in reports/*/report.typ; do typst compile --root reports "$$f" || exit 1; done
