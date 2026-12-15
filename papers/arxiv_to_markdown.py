# /// script
# requires-python = ">=3.10"
# dependencies = ["beautifulsoup4", "lxml"]
# ///
"""Import an arXiv paper as Markdown.

Usage:  uv run papers/arxiv_to_markdown.py 2412.14093v2 greenblatt_2024_alignment_faking

Full procedure, including the licence check: docs/procedures/paper_download.md

Writes papers/<folder>/paper.md and papers/<folder>/figures/. Never touches summary.md.
Figures are saved as PNG only, because agents cannot view SVG; needs rsvg-convert (docs/TOOLS.md).
The source is arXiv's HTML rendering, not the PDF, because it keeps tables, footnotes and
formulas as structure. Papers without an arXiv HTML version need another route.

Transcripts and prompts become fenced code blocks: they contain literal tags such as
<user_input>, which Markdown viewers would otherwise hide. Colour and bold inside them are lost.

Raises on unknown HTML elements. After converting, it checks that every word of the source
survives and prints any that do not; read that list before trusting the output.
"""

import collections
import pathlib
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

from bs4 import BeautifulSoup, NavigableString, Tag
from bs4.element import PreformattedString

PAPERS = pathlib.Path(__file__).resolve().parent
BLOCK_TAGS = {
    "div",
    "p",
    "section",
    "article",
    "figure",
    "figcaption",
    "ul",
    "ol",
    "li",
    "table",
    "blockquote",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "svg",
    "dl",
    "dt",
    "dd",
}
BLOCK_CLASSES = {"ltx_p", "ltx_tabular", "ltx_listingline"}
INLINE_TAGS = {
    "span",
    "a",
    "em",
    "strong",
    "b",
    "i",
    "cite",
    "sup",
    "sub",
    "br",
    "math",
    "img",
    "object",
    "q",
    "code",
    "time",
    "thead",
    "tbody",
    "tfoot",
    "tr",
    "td",
    "th",
    "g",
    "foreignobject",
}


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "paper-import-script"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def fetch_figure(arxiv_id, source):
    """Return the figure's bytes, with SVG converted to PNG."""
    # Most papers use the first address; figures outside the LaTeX root folder need the second.
    try:
        data = fetch(f"https://arxiv.org/html/{source}")
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise
        data = fetch(f"https://arxiv.org/html/{arxiv_id}/{source}")
    if source.endswith(".svg"):
        # 1600 pixels wide keeps small chart labels readable; white because SVG backgrounds are transparent.
        data = subprocess.run(
            ["rsvg-convert", "--width", "1600", "--keep-aspect-ratio", "--background-color", "white"],
            input=data,
            stdout=subprocess.PIPE,
            check=True,
        ).stdout
        assert data.startswith(b"\x89PNG"), f"conversion of {source} did not produce a PNG"
    return data


def classes(node):
    return set(node.get("class", []))


def is_footnote(node):
    return "ltx_note" in classes(node)


def is_block(node):
    if not isinstance(node, Tag) or is_footnote(node) or node.name == "math":
        return False
    if node.name in BLOCK_TAGS or classes(node) & BLOCK_CLASSES:
        return True
    return any(is_block(child) for child in node.children)


def squash(text):
    return re.sub(r"\s+", " ", text)


def escape(text):
    return re.sub(r"([\\*<$`\[\]])", r"\\\1", text)


def wrap(text, mark):
    """Put emphasis marks inside surrounding whitespace, as Markdown requires."""
    core = text.strip()
    if not core:
        return text
    lead, trail = text[: len(text) - len(text.lstrip())], text[len(text.rstrip()) :]
    return f"{lead}{mark}{core}{mark}{trail}"


def code_span(text):
    text = squash(text).strip()
    if not text:
        return ""
    fence = "``" if "`" in text else "`"
    pad = " " if "`" in text else ""
    return f"{fence}{pad}{text}{pad}{fence}"


class Converter:
    def __init__(self, arxiv_id):
        self.arxiv_id = arxiv_id
        self.figures = {}  # source path -> local file name
        self.footnotes = []  # (label, markdown)
        self.in_table = False

    # ---- inline -------------------------------------------------------------
    def inline(self, node):
        if isinstance(node, PreformattedString):  # comments, doctype
            return ""
        if isinstance(node, NavigableString):
            return escape(squash(str(node)))
        if is_footnote(node):
            return self.footnote(node)
        cls = classes(node)
        if node.name == "math":
            tex = squash(node["alttext"]).strip()
            if self.in_table:
                # A bare | would end the cell, and escaping it as \\| would turn |x| into the norm of x.
                tex = tex.replace("\\|", "\\Vert ").replace("|", "\\vert ")
            return f"${tex}$"
        if node.name == "br":
            return " "
        if node.name in ("img", "object"):
            return self.image(node)
        if node.name == "sup":
            return f"<sup>{self.children(node)}</sup>"
        if "ltx_lstlisting" in cls or "ltx_font_typewriter" in cls:
            return code_span(node.get_text())
        if node.name not in INLINE_TAGS and node.name not in BLOCK_TAGS:
            raise ValueError(f"unknown inline element <{node.name}> class={cls}")
        text = self.children(node)
        if node.name in ("td", "th") or "ltx_td" in cls:
            return f"{text} "  # cell of a nested table: keep its words apart
        if node.name == "a" and node.get("href", "").startswith("http") and "arxiv.org/html" not in node["href"]:
            return f"[{text.strip()}]({node['href']})" if text.strip() else text
        if "ltx_font_bold" in cls:
            text = wrap(text, "**")
        if "ltx_font_italic" in cls or node.name == "em":
            text = wrap(text, "*")
        return text

    def children(self, node):
        return "".join(self.inline(child) for child in node.children)

    def image(self, node):
        source = node["data"] if node.name == "object" else node["src"]
        if source.startswith("data:"):
            raise ValueError("embedded data image inside the article is not handled")
        name = source.split("/", 1)[1].replace("../", "").replace("/", "__")
        if name.endswith(".svg"):
            name = name.removesuffix(".svg") + ".png"  # converted in fetch_figure
        if self.figures.get(source, name) != name or name in (n for s, n in self.figures.items() if s != source):
            raise ValueError(f"two figures would be saved as {name}")
        self.figures[source] = name
        return f"![{name}](figures/{name})"

    def footnote(self, node):
        if "ltx_role_footnotemark" in classes(node):
            return f"[^{node.select_one('.ltx_note_mark').get_text(strip=True)}]"
        content = node.select_one(".ltx_note_content")
        label = node.select_one(".ltx_note_mark").get_text(strip=True)
        for junk in content.select(".ltx_note_mark, .ltx_tag_note, .ltx_note_type"):
            if junk.find_parent(class_="ltx_note_content") is content:
                junk.extract()
        slot = len(self.footnotes)
        self.footnotes.append(None)  # keeps order when footnotes nest
        self.footnotes[slot] = (label, "\n\n".join(self.blocks(content)))
        return f"[^{label}]"

    # ---- preformatted -------------------------------------------------------
    def raw(self, node):
        """Plain text with line breaks kept, for transcripts and prompts."""
        if isinstance(node, PreformattedString):
            return ""
        if isinstance(node, NavigableString):
            return re.sub(r"[ \t\r\n]+", " ", str(node))
        if node.name == "br":
            return "\n"
        if node.name == "math":
            return node["alttext"]
        if is_footnote(node):
            return self.footnote(node)
        text = "".join(self.raw(child) for child in node.children)
        if is_block(node) and (classes(node) & {"ltx_p", "ltx_listingline"} or node.name in ("p", "li")):
            return f"{text}\n"
        return text

    def fenced(self, node):
        lines = [line.rstrip().replace("\xa0", " ") for line in self.raw(node).split("\n")]
        # Leading single spaces come from HTML indentation, not from the paper.
        lines = [line[1:] if line.startswith(" ") and not line.startswith("  ") else line for line in lines]
        text = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip("\n")
        text = re.sub(r"^ +(?=\S)", "", text)  # HTML indentation before the first word
        fence = "`" * max(3, 1 + max((len(m) for m in re.findall(r"`+", text)), default=0))
        return f"{fence}text\n{text}\n{fence}"

    # ---- equations ----------------------------------------------------------
    def equations(self, node):
        """LaTeXML lays displayed equations out as tables; write one display formula per row."""
        out = []
        for row in node.find_all("tr"):
            tex = " ".join(squash(m["alttext"]).strip() for m in row.find_all("math"))
            number = " ".join(
                tag.get_text(strip=True) for tag in row.select(".ltx_tag_equation, .ltx_tag_equationgroup")
            )
            rest = row.get_text(" ", strip=True) if not tex else ""
            if tex:
                out.append(f"$${tex}$$ {number}".rstrip())
            elif rest:
                out.append(escape(squash(rest)))
        return out

    # ---- tables -------------------------------------------------------------
    def table(self, node):
        """Pipe table. A merged cell's text is repeated in every row it spans, so that each row
        reads correctly alone; across columns it is written once and followed by blanks."""
        self.in_table = True
        try:
            rows = self.table_rows(node)
        finally:
            self.in_table = False
        if not rows:
            raise ValueError(f"table without rows: {node.get('id')}")
        if not any(any(r) for r in rows):
            return ""  # layout-only table
        width = max(map(len, rows))
        uneven = [len(r) for r in rows if len(r) != width]
        if uneven:
            print(f"WARNING: table {node.get('id')} has rows of width {uneven}, expected {width}")
        rows = [r + [""] * (width - len(r)) for r in rows]
        out = ["| " + " | ".join(r) + " |" for r in rows]
        return "\n".join([out[0], "|" + "---|" * width, *out[1:]])

    def table_rows(self, node):
        def is_table(tag):
            return tag.name == "table" or "ltx_tabular" in classes(tag)

        def own(found):
            # LaTeX multi-line cells arrive as tables inside cells; their rows are not rows of this table.
            return [tag for tag in found if tag.find_parent(is_table) is node]

        def span(cell):
            styled = re.search(r"ltx_colspan_(\d+)", " ".join(classes(cell)))
            return int(cell.get("colspan") or (styled.group(1) if styled else 1))

        def fill_carried(cells):
            while len(cells) in carried:
                column = len(cells)
                text, left = carried.pop(column)
                cells.append(text)
                if left > 1:
                    carried[column] = (text, left - 1)

        rows: list[list[str]] = []
        carried: dict[int, tuple[str, int]] = {}  # column -> (text, rows still to fill)
        for row in own(node.find_all(lambda t: t.name == "tr" or "ltx_tr" in classes(t))):
            cells: list[str] = []
            for cell in own(row.find_all(lambda t: t.name in ("td", "th") or "ltx_td" in classes(t))):
                fill_carried(cells)
                text = squash(self.children(cell)).strip().replace("|", "\\|")
                rowspan = int(cell.get("rowspan", "1"))
                for offset in range(span(cell)):
                    value = text if offset == 0 else ""
                    if rowspan > 1:
                        carried[len(cells)] = (value, rowspan - 1)
                    cells.append(value)
            fill_carried(cells)
            rows.append(cells)
        return rows

    # ---- blocks -------------------------------------------------------------
    def blocks(self, node):
        out: list[str] = []
        run: list[str] = []

        def flush():
            text = squash("".join(run)).strip()
            if text:
                out.append(text)
            run.clear()

        for child in node.children:
            if is_block(child):
                flush()
                out += self.block(child)
            else:
                run.append(self.inline(child))
        flush()
        return out

    def block(self, node):
        cls = classes(node)
        if re.fullmatch(r"h[1-6]", node.name):
            return [f"{'#' * int(node.name[1])} {squash(self.children(node)).strip()}"]
        if node.name == "svg":
            boxes = node.find_all("foreignobject")
            if not boxes:
                raise ValueError(f"vector drawing without text: {node.get('id')}")
            return [self.fenced(box) for box in boxes]
        if "ltx_listing" in cls:
            return [self.fenced(node)]
        if node.name == "table" and cls & {"ltx_equation", "ltx_equationgroup", "ltx_eqn_table"}:
            return self.equations(node)
        if node.name == "table" or "ltx_tabular" in cls:
            return [text for text in [self.table(node)] if text]
        if node.name in ("ul", "ol"):
            return [self.list(node)]
        if node.name == "figcaption":
            return [f"*Caption.* {squash(self.children(node)).strip()}"]
        if node.name == "blockquote":
            inner = "\n\n".join(self.blocks(node))
            return ["\n".join(f"> {line}".rstrip() for line in inner.split("\n"))]
        if node.name == "g" or node.name in BLOCK_TAGS or node.name in INLINE_TAGS:
            return self.blocks(node)
        raise ValueError(f"unknown block element <{node.name}> class={cls}")

    def list(self, node):
        items = []
        for item in node.find_all("li", recursive=False):
            tag = item.find(class_="ltx_tag", recursive=False)
            label = tag.extract().get_text(strip=True) if tag else "•"
            marker = "-"
            if re.fullmatch(r"\d+\.", label):
                marker = label
            prefix = "" if marker == label or label in "•–-∗*·◦" else f"{escape(label)} "
            body = "\n\n".join(self.blocks(item))
            pad = " " * (len(marker) + 1)
            lines = (prefix + body).split("\n")
            items.append("\n".join([f"{marker} {lines[0]}"] + [(pad + x if x else x) for x in lines[1:]]))
        return "\n".join(items)


def required_text(element, path, ns):
    text = element.findtext(path, None, ns)
    assert text, f"arXiv API entry has no {path}"
    return text


def metadata(arxiv_id):
    ns = {"a": "http://www.w3.org/2005/Atom"}
    entry = ET.fromstring(fetch(f"https://export.arxiv.org/api/query?id_list={arxiv_id}")).find("a:entry", ns)
    assert entry is not None, f"the arXiv API returned no entry for {arxiv_id}"
    page = fetch(f"https://arxiv.org/abs/{arxiv_id}").decode("utf8")
    licence = re.search(r'href="([^"]+)"[^>]*title="Rights to this article"', page)
    return {
        "title": squash(required_text(entry, "a:title", ns)),
        "authors": ", ".join(required_text(a, "a:name", ns) for a in entry.findall("a:author", ns)),
        "published": required_text(entry, "a:published", ns)[:10],
        "updated": required_text(entry, "a:updated", ns)[:10],
        "licence": licence.group(1) if licence else "none stated",
    }


def words(text):
    return collections.Counter(re.findall(r"[^\W_]+", text))


def main(arxiv_id, folder):
    if not re.fullmatch(r"\d{4}\.\d{4,5}v\d+", arxiv_id):
        raise ValueError("give the arXiv ID with its version, e.g. 2412.14093v2, so the copy is reproducible")
    if not shutil.which("rsvg-convert"):
        raise RuntimeError("rsvg-convert is missing; see docs/TOOLS.md")
    meta = metadata(arxiv_id)
    soup = BeautifulSoup(fetch(f"https://arxiv.org/html/{arxiv_id}").decode("utf8"), "lxml")
    article = soup.select_one("article.ltx_document")
    assert article is not None, "no arXiv HTML version of this paper"
    for error in article.select(".ltx_ERROR"):
        assert error.parent is not None  # always inside the article
        # Usually one unsupported LaTeX package in one figure, so not worth rejecting the paper.
        print(
            f"WARNING: arXiv could not convert {error.get_text()!r}; content near it may be missing or "
            f"garbled: {squash(error.parent.get_text())[:120]!r}"
        )
    # Dropped on purpose: authors come from the arXiv API (the HTML mangles affiliations),
    # ltx_listing_data is a base64 duplicate of each listing.
    for junk in article.select(
        ".ltx_authors, .ltx_dates, .ltx_listing_data, nav, button, script, style, h1.ltx_title_document"
    ):
        junk.decompose()

    reference = BeautifulSoup(str(article), "lxml")
    for math in reference.find_all("math"):
        math.replace_with(f" {math['alttext']} ")
    for mark in reference.select(".ltx_note_mark, .ltx_tag_note, .ltx_note_type"):
        mark.decompose()
    source_words = words(reference.get_text())

    converter = Converter(arxiv_id)
    body = "\n\n".join(converter.blocks(article))
    notes = "\n\n".join(f"[^{label}]: " + text.replace("\n", "\n    ") for label, text in converter.footnotes)
    header = (
        f"# {meta['title']}\n\n"
        f"- **Authors:** {meta['authors']}\n"
        f"- **Source:** https://arxiv.org/abs/{arxiv_id} (first published {meta['published']}, this version {meta['updated']})\n"
        f"- **Licence:** {meta['licence']}\n"
        f"- **This copy:** converted automatically from arXiv's HTML by `papers/arxiv_to_markdown.py`. "
        f"Layout, and colour or bold inside transcripts, are lost. Figure, table and footnote numbers in the text can differ from the PDF; check the PDF before citing one. Do not edit; cite the original.\n\n---\n\n"
    )
    target = PAPERS / folder
    (target / "figures").mkdir(parents=True, exist_ok=True)
    for source, name in converter.figures.items():
        (target / "figures" / name).write_bytes(fetch_figure(arxiv_id, source))
        time.sleep(0.5)
    # Written last, so that a failed run never leaves a paper.md that looks complete.
    (target / "paper.md").write_text(header + body + "\n\n---\n\n## Footnotes\n\n" + notes + "\n", encoding="utf8")

    missing = source_words - words(body + "\n" + notes)
    print(
        f"{folder}: {sum(source_words.values())} source words, {len(converter.figures)} figures, "
        f"{len(converter.footnotes)} footnotes"
    )
    print(f"words missing from the Markdown: {sum(missing.values())}", missing.most_common(40))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
