"""Tests for the blog post importer (run with `make test`; no network needed).

Like test_arxiv_to_markdown.py, they cover only faults that leave plausible text behind: an image that
disappears, a footnote that cannot be looked up, a link that points nowhere. All of them happened, or nearly
did, while the first five posts were imported. The HTML is shortened from what the two sites serve.
"""

import pytest
from bs4 import BeautifulSoup
from post_to_markdown import PostConverter, simplify

LESSWRONG = "https://www.lesswrong.com/posts/abc/title"
SUBSTACK = "https://example.substack.com/p/title"


def convert(html, url):
    """Return the Markdown blocks, the footnotes as {label: text}, and the addresses of the images."""
    soup = BeautifulSoup(f"<article>{html}</article>", "lxml")
    notes = simplify(soup, soup.article, url)
    converter = PostConverter(url)
    blocks = converter.blocks(soup.article)
    return blocks, {label: " ".join(converter.blocks(note)) for label, note in notes}, list(converter.figures)


def test_image_inside_picture_source_survives_and_uses_the_original_address():
    blocks, _, images = convert(
        '<p><picture data-original-src="https://host/original.png"><source srcset="/dark">'
        '<img src="/proxy/1"></picture></p>',
        LESSWRONG,
    )
    assert blocks == ["![figure_01.png](figures/figure_01.png)"]
    assert images == ["https://host/original.png"]


def test_substack_footnotes_keep_their_labels():
    blocks, notes, _ = convert(
        '<p>Claim<a class="footnote-anchor" href="#footnote-1">1</a>.</p>'
        '<div class="footnote"><a class="footnote-number" href="#footnote-anchor-1">1</a>'
        '<div class="footnote-content"><p>Evidence.</p></div></div>',
        SUBSTACK,
    )
    assert blocks == ["Claim[^1]."]
    assert notes == {"1": "Evidence."}


def test_footnotes_copied_from_lesswrong_to_substack_are_numbered():
    blocks, notes, _ = convert(
        "<p>One<sup>[1]</sup> two<sup>[2]</sup>.</p><ol>"
        '<li><p><strong><a href="#fnrefx"><sup>^</sup></a></strong></p><p>First.</p></li>'
        '<li><p><strong><a href="#fnrefy"><sup>^</sup></a></strong></p><p>Second.</p></li></ol>',
        SUBSTACK,
    )
    assert blocks == ["One[^1] two[^2]."]
    assert notes == {"1": "First.", "2": "Second."}


def test_footnote_mark_without_its_note_is_an_error():
    with pytest.raises(AssertionError, match="do not match"):
        convert('<p>Claim<a class="footnote-anchor" href="#footnote-1">1</a>.</p>', SUBSTACK)


def test_links_made_relative_by_the_mirror_point_to_lesswrong_again():
    blocks, _, _ = convert('<p><a href="/posts/xyz/other">other post</a></p>', LESSWRONG)
    assert blocks == ["[other post](https://www.lesswrong.com/posts/xyz/other)"]
