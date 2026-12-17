# Tools Agents Need

Command-line tools that work in this repository relies on. Read this when setting up a new machine, or when a command is missing.

**Check what is missing** (prints nothing if all is well):

```bash
for t in git make curl uv python3 pdftotext pdftoppm rsvg-convert typst; do command -v $t >/dev/null || echo "missing: $t"; done
```

| Tool | Needed for | Install on Ubuntu or Mint |
|---|---|---|
| `git` | Version control | `sudo apt install git` |
| `make` | Running the code checks (`make check`) | `sudo apt install make` |
| `curl` | Downloading papers and abstracts | `sudo apt install curl` |
| `uv` | Installing the project (`uv sync`) and running its scripts | See [docs.astral.sh/uv](https://docs.astral.sh/uv/getting-started/installation/) |
| `python3` (3.10 or newer) | Short helper snippets; they need no extra packages | `sudo apt install python3` |
| `pdftotext`, `pdftoppm` | Checking paper copies against the PDF; turning PDF pages into images | `sudo apt install poppler-utils` |
| `rsvg-convert` | Importing papers: turns SVG figures into PNGs, because agents cannot view SVGs | `sudo apt install librsvg2-bin` |
| `typst` | Building the reports in `reports/` as PDF (`make reports`) | See [github.com/typst/typst](https://github.com/typst/typst#installation) |

## Rules

- **Agents do not install system tools themselves.** If one is missing, tell the user what it is for and give the install command.
- **Run scripts with `uv run`, and add packages with `uv add`, not `pip install`.** On Julian's machine, `python3` can point to the virtual environment of another project, so `pip` would change that project.
- **When work starts to depend on a new tool, add it** to the table and to the check command.

## Considered, not needed so far

- `docling` or `marker` (PDF to Markdown): only for papers without an HTML version on arXiv. Large downloads, and probably slow without a graphics card.
- `pandoc`: our import script does the conversion.
- `gh` (GitHub from the command line): only for work with pull requests or issues.
