# LOG: Code checks

C: (transcribed from chat) Can you setup code checks? Like linting and make check and so forth

---

26-12-15, 11:05, Claude Opus 5.5 — *ruff and mypy behind make check*; I have read CLAUDE.md, README, docs/CODING.md, docs/TOOLS.md, the SUMMARYs and the only Python file, papers/arxiv_to_markdown.py

**What was added**

- `make check` runs ruff lint, ruff formatting and mypy, and changes nothing. `make fix` formats and applies safe lint fixes.
- `pyproject.toml` holds the rules, `uv.lock` pins the tool versions. The tools live in a root `.venv`, which git ignores.
- Besides the usual rules, ruff checks the parts of the "fail loudly" rule that a linter can see: swallowed exceptions, and `subprocess.run` without an explicit `check=`.

**Choices**

- [concluded] mypy covers only `papers/`. Code under `projects/` will have its own dependencies, which a run from the root would not find. Ruff covers the whole repository.
- [concluded] Ruff skips Markdown files. By default this version also formats Python blocks inside them, so `make fix` could have rewritten append-only LOGs.
- [concluded] No tests, git hook or GitHub workflow yet. docs/CODING.md asks agents to discuss test infrastructure first; the other two change how commits and the public repository behave, so they are questions below.

**Changes to the paper importer**

- mypy found that it would crash with an unhelpful `NoneType` error if the arXiv API returned no entry or an incomplete one. It now names what is missing.
- Ruff flagged a helper function defined inside a loop (rule B023). It worked correctly, but I moved it out of the loop so that the rule can stay on.
- The file was reformatted once, which makes its diff look larger than the change is.

**Tests done**

- [verified: 26-12-15, one run per defect] Six planted defects each made their check fail: unused import, swallowed exception, bare except, `subprocess.run` without `check=`, bad formatting, type error.
- [verified: 26-12-15, single run] Importing arXiv 2412.14093v2 again with the changed script gave the same paper.md and figures as the stored copy. The new error messages were not triggered in a test.

Committed 4ba2229: importer fixes and formatting
Committed f8a8674: check setup (Makefile, pyproject.toml, uv.lock)

I also added a "Code checks" section to docs/CODING.md, which tells agents to run `make check` before committing code, and added `make` to docs/TOOLS.md. Both are uncommitted, for Julian to review.

**Questions for Julian**

- Question-Auto: should the checks run automatically? A git hook would run them before every commit on this machine; a GitHub workflow would run them after every push. I recommend waiting until there is experiment code.
- Question-Tests: should the importer get tests? I recommend a few small ones for its table and footnote conversion, because errors there produce plausible but wrong text.

---

C: (transcribed from chat) yes, git hook sounds good. Add some tests to the importer yes, but only the ones that make sense

---

26-12-15, 11:09, Claude Opus 5.5 — *pre-commit hook and importer tests*; same session as the entry above

This answers Question-Auto and Question-Tests above: [decided] a git hook, and a small set of importer tests. A GitHub workflow was not chosen.

**Hook**

- `.githooks/pre-commit` runs `make check` before every commit that contains code. Commits with only records skip it. `make hooks` switches it on, once per clone; it is on in Julian's repository.
- [concluded] It checks a temporary copy of the staged files, not the working folder. Otherwise an unfinished edit would block a commit, and a fix that was never staged would let a broken commit through.
- [verified: 26-12-15, in a throwaway clone, one run per case] It let through good code, good staged code with a broken edit in the folder, a notes-only commit, and a commit of one named file while another staged file was bad. It stopped a staged defect, a defect whose fix was not staged, and a failing test.

**Tests**

- `papers/test_arxiv_to_markdown.py`, run by `make test` and as part of `make check`. No network needed.
- [concluded] They cover errors that leave plausible text, which the importer's word count cannot see: values in the wrong table column, footnotes under the wrong label, transcripts losing tags or line breaks, changed formulas. They also cover four cases that must raise an error, including the two new metadata messages that the entry above lists as untested.
- Deliberately not tested: downloading, figure conversion, and formatting that is obviously wrong on sight.
- [verified: 26-12-15, `make test` in the repository root] 12 passed, 0 skipped.
- [verified: 26-12-15, one run per fault] I broke the importer in ten ways and the tests caught all ten. At first they missed one, a merged cell spanning three or more rows, so I extended the table test.

Committed ebc579b: importer tests, hook, and their setup in Makefile, pyproject.toml and uv.lock
