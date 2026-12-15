# /// script
# requires-python = ">=3.10"
# dependencies = ["beautifulsoup4", "lxml"]
# ///
"""Import a blog post from Substack or LessWrong as Markdown.

Usage:  uv run papers/post_to_markdown.py https://blog.redwoodresearch.org/p/current-ais-seem-pretty-misaligned greenblatt_2026_current_ais_misaligned

Full procedure, including the licence check: docs/procedures/paper_download.md

Writes papers/<folder>/paper.md and papers/<folder>/figures/. Never touches summary.md.
Only the post itself is imported, not the comments. Posts can be edited after publication and have
no version number, so the header records the day of the import.

LessWrong refuses downloads, so its posts are fetched from the mirror www.greaterwrong.com.

The conversion is shared with arxiv_to_markdown.py; this script only rewrites the page into
the markup that converter knows. Like there, unknown elements raise, and words that do not
survive are printed.
"""

import datetime
import json
import re
import sys
import time
import urllib.error
import urllib.parse

from arxiv_to_markdown import PAPERS, Converter, classes, fetch, squash, words
from bs4 import BeautifulSoup, Tag

JUNK = (
    "script, style, button, svg, nav.contents, .subscription-widget-wrap, .header-anchor-parent, "
    ".image-link-expand, .footnote-back-link"
)


class PostConverter(Converter):
    def __init__(self, page_url):
        super().__init__(arxiv_id=None)
        self.page_url = page_url

    def inline(self, node):
        if isinstance(node, Tag) and "footnote-label" in classes(node):
            return f"[^{node.get_text(strip=True)}]"
        return super().inline(node)

    def image(self, node):
        # Prefer the original over the page's own copy: Substack resizes it, and the LessWrong mirror relays it.
        if node.has_attr("data-attrs"):
            source = json.loads(node["data-attrs"])["src"]
        elif node.has_attr("data-original-src"):
            source = node["data-original-src"]
        else:
            source = node["src"]
        source = urllib.parse.urljoin(self.page_url, source)
        name = self.figures.setdefault(source, f"figure_{len(self.figures) + 1:02d}.png")
        return f"![{name}](figures/{name})"


def is_lesswrong(url):
    return urllib.parse.urlsplit(url).netloc == "www.lesswrong.com"


def metadata(soup, url):
    """Title, subtitle, authors and publication date as the page states them."""
    if is_lesswrong(url):
        meta = soup.select_one(".top-post-meta")
        milliseconds = int(meta.select_one(".date")["data-js-date"])
        return {
            "title": squash(soup.select_one(".post h1").get_text()).strip(),
            "subtitle": "",
            "authors": ", ".join(a.get_text(strip=True) for a in meta.select(".author")),
            "published": datetime.datetime.fromtimestamp(milliseconds / 1000, datetime.timezone.utc).date().isoformat(),
        }
    entries = [json.loads(s.string) for s in soup.select('script[type="application/ld+json"]')]
    articles = [entry for entry in entries if "datePublished" in entry]
    assert len(articles) == 1, f"expected one article description in the page, found {len(articles)}"
    subtitle = soup.select_one("h3.subtitle")  # optional on Substack
    return {
        "title": squash(articles[0]["headline"]).strip(),
        "subtitle": squash(subtitle.get_text()).strip() if subtitle else "",
        "authors": ", ".join(author["name"] for author in articles[0]["author"]),
        "published": articles[0]["datePublished"][:10],
    }


def simplify(soup, body, url):
    """Rewrite the post in place for Converter. Returns its footnotes as (label, element)."""
    images = len(body.select("img"))
    for junk in body.select(JUNK):
        text = squash(junk.get_text()).strip()
        if text and junk.name not in ("script", "style") and not re.fullmatch(r"\^", text):
            print(f"left out: {text[:150]!r}")
        junk.extract()

    for tag in body.select("strong, b"):
        tag["class"] = ["ltx_font_bold"]
    for tag in body.select("em, i"):
        tag["class"] = ["ltx_font_italic"]
    for tag in body.select("code"):
        tag["class"] = ["ltx_font_typewriter"]
    for link in body.select("a[href]"):
        if link["href"].startswith("/") and is_lesswrong(url):
            link["href"] = f"https://www.lesswrong.com{link['href']}"  # the mirror makes these relative
    for image in body.select("a img"):
        image.find_parent("a").unwrap()  # links to the same picture
    for picture in body.select("picture[data-original-src]"):
        for image in picture.select("img"):
            image["data-original-src"] = picture["data-original-src"]
    for wrapper in body.select("picture, source"):
        wrapper.unwrap()  # the parser puts the image inside <source>, so removing that would lose it
    if body.select("h1"):  # the post's title is the only level-1 heading in our copy
        for heading in body.select("h1, h2, h3, h4, h5"):
            heading.name = f"h{int(heading.name[1]) + 1}"

    for mark in body.select("a.footnote-anchor, .footnote-reference"):
        reference = soup.new_tag("span", attrs={"class": "footnote-label"})
        reference.string = mark.get_text(strip=True).strip("[]")
        mark.replace_with(reference)
    notes = []
    # A post copied from LessWrong to Substack loses the footnote markup: the marks are plain "[3]" and the
    # notes a list at the end, in order, each starting with a "^" that links back.
    copied = [
        link.find_parent("li") for link in body.select('li a[href^="#fnref"]') if link.get_text(strip=True) == "^"
    ]
    if copied:
        for mark in body.select("sup"):
            if re.fullmatch(r"\[\d+\]", mark.get_text(strip=True)):
                reference = soup.new_tag("span", attrs={"class": "footnote-label"})
                reference.string = mark.get_text(strip=True).strip("[]")
                mark.replace_with(reference)
        for number, note in enumerate(copied, start=1):
            note.select_one('a[href^="#fnref"]').extract()
            notes.append((str(number), note.extract()))
        for rest in body.select("ol, ul"):
            if not rest.find("li"):
                rest.extract()  # the list that held the notes
    for note in body.select("div.footnote, li.footnote-item"):
        number = note.select_one("a.footnote-number")  # Substack; LessWrong has an attribute instead
        label = number.get_text(strip=True) if number else note["data-footnote-index"]
        notes.append((label, note.select_one(".footnote-content").extract()))
        note.extract()
    for section in body.select(".footnote-section"):
        assert not section.get_text(strip=True), "text left in the footnote section"
        section.extract()

    kept = sum(len(part.select("img")) for part in [body, *(note for _, note in notes)])
    assert kept == images, f"{images} images in the post, but {kept} left after clean-up"
    used = {label.get_text() for part in [body, *(n for _, n in notes)] for label in part.select(".footnote-label")}
    assert used == {label for label, _ in notes}, f"footnote marks {used} do not match {len(notes)} footnotes"
    return notes


def main(url, folder):
    url = url.split("?")[0].split("#")[0]
    page_url = url.replace("www.lesswrong.com", "www.greaterwrong.com")
    page = fetch(page_url).decode("utf8")
    soup = BeautifulSoup(page, "lxml")
    bodies = soup.select(".post-body" if is_lesswrong(url) else ".available-content .body.markup")
    assert len(bodies) == 1, f"expected one post body, found {len(bodies)}; is this Substack or LessWrong?"
    body = bodies[0]
    meta = metadata(soup, url)
    licence = re.search(r"https?://creativecommons\.org/(?:licenses|publicdomain)/[^\"'\s<]+", page)
    footer = soup.select_one(".footer, footer")
    copyright_line = re.search(r"©[^·∙\n]{0,80}", footer.get_text(" ")) if footer else None

    notes = simplify(soup, body, url)
    source_words = words(" ".join(part.get_text(" ") for part in [body, *(note for _, note in notes)]))

    converter = PostConverter(page_url)
    text = "\n\n".join(converter.blocks(body))
    footnotes = "\n\n".join(
        f"[^{label}]: " + "\n\n".join(converter.blocks(note)).replace("\n", "\n    ") for label, note in notes
    )
    stated = licence.group(0) if licence else "none stated"
    if copyright_line:
        stated += f" (page footer: {squash(copyright_line.group(0)).strip()})"
    header = (
        f"# {meta['title']}\n\n"
        + (f"*{meta['subtitle']}*\n\n" if meta["subtitle"] else "")
        + f"- **Authors:** {meta['authors']}\n"
        f"- **Source:** {url} (blog post, published {meta['published']}, imported {datetime.date.today()})\n"
        f"- **Licence:** {stated}\n"
        f"- **This copy:** converted automatically from the web page by `papers/post_to_markdown.py`, without the "
        f"comments. Do not edit; cite the original.\n\n---\n\n"
    )
    target = PAPERS / folder
    (target / "figures").mkdir(parents=True, exist_ok=True)
    for source, name in converter.figures.items():
        try:
            data = fetch(source)
        except urllib.error.HTTPError as error:
            if error.code != 404:
                raise
            # Cross-posts can carry dead images. The post is still worth having, so mark the gap in the text.
            print(f"WARNING: {name} is broken on the page itself: {source}")
            gap = f"*[Image missing: its address in the post is broken, {source}]*"
            text, footnotes = (part.replace(f"![{name}](figures/{name})", gap) for part in (text, footnotes))
            continue
        assert data.startswith(b"\x89PNG"), f"{source} is not a PNG: starts with {data[:12]!r}"
        (target / "figures" / name).write_bytes(data)
        time.sleep(0.5)
    # Written last, so that a failed run never leaves a paper.md that looks complete.
    ending = f"\n\n---\n\n## Footnotes\n\n{footnotes}\n" if notes else "\n"
    (target / "paper.md").write_text(header + text + ending, encoding="utf8")

    missing = source_words - words(text + "\n" + footnotes)
    print(
        f"{folder}: {sum(source_words.values())} source words, {len(converter.figures)} figures, {len(notes)} footnotes"
    )
    print(f"words missing from the Markdown: {sum(missing.values())}", missing.most_common(40))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
