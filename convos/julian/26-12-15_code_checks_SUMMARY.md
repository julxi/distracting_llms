# SUMMARY: Code checks

**Last updated:** 26-12-15 (git hook and importer tests added)

Julian asked for code checks such as linting and `make check`, and later for a git hook and a few importer tests.

- `make check` runs ruff lint, ruff formatting, mypy and the tests without changing any code; `make fix` formats and applies safe lint fixes. Rules are in `pyproject.toml`, tool versions in `uv.lock`, instructions in `docs/CODING.md`, section "Code checks".
- [decided] A git hook runs `make check` before every commit that contains code. It checks the staged files, not the working folder, and skips commits with only records. `make hooks` switches it on, once per clone.
- [decided] The paper importer has a small set of tests, limited to errors that leave plausible but wrong text (tables, footnotes, transcripts, formulas) and to cases that must raise an error. Downloading and figure conversion are not tested.
- [verified: 26-12-15, one run per case] Each check caught planted defects, the tests caught ten deliberate faults in the importer, and the hook stopped and allowed the right commits in a throwaway clone.
- [concluded] mypy and the tests cover only `papers/`, because code under `projects/` will have its own dependencies. A new project needs its own runs of both. Ruff covers everything except Markdown, which it would otherwise reformat, including append-only LOGs.
- The importer was adapted to pass the checks, and now reports missing arXiv metadata clearly. [verified: 26-12-15, single run] Its output for the one stored paper is unchanged.

## Open items

None. A GitHub workflow was offered and not chosen.

## Source files

- LOG: `convos/julian/26-12-15_code_checks_LOG.md`
