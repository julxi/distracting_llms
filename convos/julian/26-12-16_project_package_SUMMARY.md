# SUMMARY: The code as one normal software project

**Last updated:** 26-12-27 (sync: the package list now names the four installed projects)

Julian wanted the code to be a proper part of the project, after a script failed with plain `python` because its packages were only known to `uv run`.

**State: done. All code shares one environment, and each project is an installed package.**

- [decided] The code is treated as typical code in a software project. The details below are an agent's choices.
- `uv sync` installs everything into `.venv`. After that, `python projects/pidgin/study_direct.py`, `python -m pidgin.study_direct` and `uv run projects/pidgin/study_direct.py` all work.
- Dependencies are listed in `pyproject.toml` (add one with `uv add <package>`); `uv.lock` fixes the versions. Scripts no longer have headers with their own packages.
- Each project folder is installed as a package of the same name, in editable form: `pidgin` was the first; `module-name` in `pyproject.toml` now lists `pidgin`, `charades`, `plant` and `campaign`. A new project is added there.
- `make check` covers all code, including a small set of Pidgin tests. [verified: 26-12-16, eight planted faults, all caught]
- The git hook uses `.venv` but must never update it: that would point the installed package at the hook's temporary copy, which is deleted afterwards. We first gave the hook its own environment, but that took about 12 seconds per commit; now it takes about 3. [verified: 26-12-16, six commit cases in a throwaway clone]
- [concluded] The finished studies were not refactored, although three contain nearly the same code for calling OpenRouter: they are the record of how the results were made.

## Open items

None.

## Source files

- LOG: `convos/julian/26-12-16_project_package_LOG.md`
- See also: `convos/julian/26-12-15_code_checks_SUMMARY.md` — the checks and the git hook that this extends
- See also: `convos/julian/26-12-16_inspect_viewer_SUMMARY.md` — Inspect, the dependency that led to this
