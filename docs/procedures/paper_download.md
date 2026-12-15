# Downloading and Importing Papers

Read this before you search for, download or import a paper. All commands were run successfully on 26-12-15, from the project root. If one is missing on your machine, see `docs/TOOLS.md`.

Where things go and what may be committed: `papers/README.md`. Check there first, as we may already have the paper.

## Quick path: import an arXiv paper

1. **Get the exact version and the licence.**

   ```bash
   curl -sSL "https://export.arxiv.org/api/query?id_list=2601.10387" | grep -oE 'arxiv.org/abs/[^<"]+' | head -1
   curl -sSL https://arxiv.org/abs/2601.10387v1 | grep -oE 'href="[^"]+"[^>]*title="Rights to this article"'
   ```

2. **If the licence does not permit redistribution, add the paper to `.gitignore` now**, before any commit. arXiv's default licence, `nonexclusive-distrib`, is such a case. The rule and the lines to add are in `papers/README.md`.

3. **Import.** `uv` installs what the script needs, so there is nothing to set up.

   ```bash
   uv run papers/arxiv_to_markdown.py 2601.10387v1 lu_2026_assistant_axis
   ```

   Papers with many figures take longest, because the script pauses after each one.

4. **Check the copy** (next section), write `summary.md`, and add the paper to the table in `papers/README.md`.

## Import a blog post (Substack or LessWrong)

```bash
uv run papers/post_to_markdown.py https://blog.redwoodresearch.org/p/current-ais-seem-pretty-misaligned greenblatt_2026_current_ais_misaligned
```

- Works for any Substack blog, also under its own domain, and for `www.lesswrong.com`. Other sites stop with an error.
- The header of `paper.md` shows the licence the page states, and any copyright notice. Apply the table in `papers/README.md` **before** committing.
- Comments are not imported. Posts have no version number, so the header records the import date.
- It prints what it left out, dead images, and missing words. Read those lines, and compare the number of figures with the post.
- LessWrong posts come through the mirror `www.greaterwrong.com`. On 26-12-15 the mirror stopped answering after repeated requests (cause not confirmed), so fetch each post once and do not retry in a loop.

## Checking a copy

The script prints how many source words are missing from the Markdown. A few names glued to digits are harmless. It also warns about uneven tables and about parts arXiv could not convert; look at each of those places.

A word count cannot detect scrambled structure, so also:

- Compare one or two results tables with the PDF (`pdftotext -layout`).
- Check the cross-references. arXiv's HTML can point to the wrong figure or table: in Greenblatt et al. 2024, "Figure 18" stood where the PDF says "Figure 3". This lists disagreements:

  ```bash
  ID=2412.14093v2; DIR=papers/greenblatt_2024_alignment_faking
  curl -sSL https://arxiv.org/pdf/$ID | pdftotext - - | python3 -c '
  import re, sys
  def words(text):
      text = re.sub(r"\[\^\w+\]", "", text).replace("ﬁ", "fi").replace("ﬂ", "fl")
      return re.findall(r"[A-Za-z0-9]+(?:\.[0-9]+)*", text)
  pdf, md = words(sys.stdin.read()), words(open(sys.argv[1]).read())
  seen = {}
  for i in range(4, len(pdf)):
      seen.setdefault(tuple(pdf[i-4:i]), set()).add(pdf[i])
  for i in range(4, len(md)):
      if md[i-1] in ("Figure", "Figures", "Table", "Tables") and md[i][0].isdigit():
          found = seen.get(tuple(md[i-4:i]))
          if found and md[i].rstrip("abcdef") not in {f.rstrip("abcdef") for f in found}:
              print(" ".join(md[i-6:i+1]), "-> PDF:", ", ".join(sorted(found)))
  ' $DIR/paper.md
  ```

  Treat each line as a place to look, not as a correction. The number after `PDF:` comes from the same four words anywhere in the PDF, so it can belong to another sentence. `24.62` is a footnote number stuck to the reference. References whose surrounding words differ between the two versions are missed. List the real errors in the paper's `summary.md`.

## Looking at figures

The script saves every figure as PNG and converts SVGs on the way, because agents cannot view SVG. Open the files in `figures/` directly with the Read tool.

- Compare the charts with what the text claims. In Greenblatt et al. this exposed a claim that the paper's own tables do not support.
- Take numbers from a table when there is one; reading bar lengths is only approximate.
- If a label is too small to read, download the original SVG and convert it at a larger width: `rsvg-convert -w 4000 -b white figure.svg -o figure.png`. Its address is `https://arxiv.org/html/<id>v<n>/<name>.svg`. Keep the result out of the paper's folder.

## Finding papers and reading abstracts

- **Many abstracts at once.** One request takes a comma-separated list, and 50 IDs worked. This is the fastest way to check a literature list.

  ```bash
  curl -sSL "https://export.arxiv.org/api/query?id_list=2412.14093,2601.10387&max_results=50" | python3 -c '
  import sys, xml.etree.ElementTree as ET
  ns = {"a": "http://www.w3.org/2005/Atom", "x": "http://arxiv.org/schemas/atom"}
  for e in ET.parse(sys.stdin).getroot().findall("a:entry", ns):
      get = lambda tag: " ".join(e.findtext(tag, "", ns).split())
      print("##", get("a:id"), "|", get("a:published")[:10], "|", get("a:title"), "|", get("a:author/a:name"), "|", get("x:comment"))
      print(get("a:summary"), "\n")'
  ```

- **Search by words in the abstract.** Exact phrases only, so try several wordings. Finding nothing proves little.

  ```bash
  curl -sSL "https://export.arxiv.org/api/query?search_query=abs:%22goal+drift%22+AND+abs:%22language+model%22&max_results=10&sortBy=relevance" | grep '<title>'
  ```

- **Web search** finds candidates, but do not cite from its result summaries. One said a figure was not to be found although it is in the paper's abstract, and another garbled a result. Take claims and numbers from the abstract or full text.
- **Pause about three seconds between requests** to arXiv in loops.

## Sources other than arXiv

- **No HTML version on arXiv:** the script stops with an error. We have not needed another route yet. The PDF with `pdftotext -layout` gives readable text, but tables and formulas need repair by hand.
- **Other PDFs** (ACL Anthology, for example): `curl -sSL -o paper.pdf <url>`, then `pdftotext -layout paper.pdf -`.
- **LessWrong** refuses downloads (error 429). The same address on `www.greaterwrong.com` works; `papers/post_to_markdown.py` uses it.
- **Anthropic's blogs** (`alignment.anthropic.com`, `www.anthropic.com/research`) download normally as HTML.

Extend this file when you find a route that works or a new way for an import to fail.
