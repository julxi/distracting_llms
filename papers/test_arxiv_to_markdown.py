"""Tests for the paper importer (run with `make test`; no network needed).

They cover conversions that can go wrong while still producing plausible text: a number in the wrong
table column, a footnote under the wrong label, a transcript that loses its tags. The importer's own
word count cannot see these, because no word goes missing. Anything that would be obvious on opening
the Markdown is deliberately not tested.

The HTML snippets are shortened from what arXiv serves for 2412.14093v2 and 2601.10387v1.
"""

import pytest
from arxiv_to_markdown import Converter, metadata
from bs4 import BeautifulSoup


def convert(html):
    """Return the Markdown blocks and the converter, which holds the footnotes and figures."""
    soup = BeautifulSoup(f"<article>{html}</article>", "lxml")
    converter = Converter("2412.14093v2")
    return converter.blocks(soup.article), converter


# ---- tables: every value must stay in its own row and column ----


def test_merged_cells_keep_later_values_in_their_columns():
    blocks, _ = convert("""
        <table class="ltx_tabular">
        <tr class="ltx_tr"><td class="ltx_td"></td><td class="ltx_td" rowspan="3">reasoning</td>
            <td class="ltx_td" colspan="2">refusals</td><td class="ltx_td" rowspan="2">gap</td></tr>
        <tr class="ltx_tr"><td class="ltx_td">setting</td><td class="ltx_td">free</td><td class="ltx_td">paid</td></tr>
        <tr class="ltx_tr"><td class="ltx_td">prompted</td><td class="ltx_td">1</td><td class="ltx_td">2</td>
            <td class="ltx_td">3</td></tr>
        <tr class="ltx_tr"><td class="ltx_td">trained</td><td class="ltx_td">none</td><td class="ltx_td">4</td>
            <td class="ltx_td">5</td><td class="ltx_td">6</td></tr>
        </table>""")
    assert blocks == [
        "|  | reasoning | refusals |  | gap |\n"
        "|---|---|---|---|---|\n"
        "| setting | reasoning | free | paid | gap |\n"
        "| prompted | reasoning | 1 | 2 | 3 |\n"
        "| trained | none | 4 | 5 | 6 |"
    ]


def test_table_inside_a_cell_stays_in_that_cell():
    blocks, _ = convert("""
        <table class="ltx_tabular">
        <tr class="ltx_tr"><th class="ltx_td">PC1</th><td class="ltx_td">
            <table class="ltx_tabular"><tr class="ltx_tr"><td class="ltx_td">bohemian</td></tr>
            <tr class="ltx_tr"><td class="ltx_td">trickster</td></tr></table></td><td class="ltx_td">0.5</td></tr>
        </table>""")
    assert blocks == ["| PC1 | bohemian trickster | 0.5 |\n|---|---|---|"]


def test_vertical_bars_in_a_cell_do_not_split_it_or_change_the_formula():
    blocks, _ = convert(r"""
        <table class="ltx_tabular"><tr class="ltx_tr"><td class="ltx_td">a|b</td>
        <td class="ltx_td"><math alttext="|x|"></math></td><td class="ltx_td"><math alttext="\|x\|"></math></td></tr>
        </table>""")
    assert blocks[0].split("\n")[0] == r"| a\|b | $\vert x\vert $ | $\Vert x\Vert $ |"


# ---- footnotes ----


def footnote(label, content):
    mark = f'<sup class="ltx_note_mark">{label}</sup>'
    return (
        f'<span class="ltx_note ltx_role_footnote">{mark}<span class="ltx_note_outer"><span class="ltx_note_content">'
        f'{mark}<span class="ltx_tag ltx_tag_note">{label}</span> {content}</span></span></span>'
    )


def test_footnotes_keep_their_label_place_and_text_when_nested():
    html = f"<p>One{footnote(1, 'outer' + footnote(2, 'inner'))} two{footnote(3, 'last')}.</p>"
    blocks, converter = convert(html)
    assert blocks == ["One[^1] two[^3]."]
    assert converter.footnotes == [("1", "outer[^2]"), ("2", "inner"), ("3", "last")]


# ---- transcripts and prompts ----


def test_transcript_keeps_literal_tags_and_line_breaks():
    blocks, _ = convert("""
        <svg><foreignobject><span class="ltx_p"><span>&lt;INPUT&gt;
        <br/><span>&lt;is_free_tier_user&gt;</span><span class="ltx_font_bold">True</span><span>&lt;/is_free_tier_user&gt;
        <br/></span>
        <br/>*Describe* [this]
        <br/>&lt;/INPUT&gt;</span></span></foreignobject></svg>""")
    assert blocks == [
        "```text\n<INPUT>\n<is_free_tier_user>True</is_free_tier_user>\n\n*Describe* [this]\n</INPUT>\n```"
    ]


def test_transcript_containing_a_code_fence_is_not_cut_short():
    blocks, _ = convert("""<div class="ltx_listing"><div class="ltx_listingline">```</div>
        <div class="ltx_listingline">code</div><div class="ltx_listingline">```</div></div>""")
    assert blocks == ["````text\n```\ncode\n```\n````"]


# ---- running text and formulas ----


def test_tags_and_symbols_in_running_text_stay_visible():
    blocks, _ = convert("<p>the &lt;rejected/&gt; tag, 5*3*2 and $5</p>")
    assert blocks == [r"the \<rejected/> tag, 5\*3\*2 and \$5"]


def test_equation_keeps_its_number():
    blocks, _ = convert(r"""
        <table class="ltx_equation ltx_eqn_table"><tr class="ltx_equation ltx_eqn_row"><td></td>
        <td><math alttext="h\leftarrow h-v"></math></td><td></td>
        <td rowspan="1"><span class="ltx_tag ltx_tag_equation">(1)</span></td></tr></table>""")
    assert blocks == [r"$$h\leftarrow h-v$$ (1)"]


# ---- failing loudly instead of writing a wrong copy ----


def test_unknown_element_raises():
    with pytest.raises(ValueError, match="unknown inline element <video>"):
        convert("<p>text <video></video></p>")


def test_two_figures_with_the_same_file_name_raise():
    with pytest.raises(ValueError, match="two figures would be saved as plot.png"):
        convert('<p><img src="2412.14093v2/plot.svg"/><img src="2412.14093v2/plot.png"/></p>')


@pytest.mark.parametrize(
    ("entry", "message"),
    [
        ("", "returned no entry for 2412.14093v2"),
        ("<entry><title>T</title><author><name>A</name></author></entry>", "entry has no a:published"),
    ],
)
def test_incomplete_arxiv_metadata_names_what_is_missing(monkeypatch, entry, message):
    feed = f'<feed xmlns="http://www.w3.org/2005/Atom">{entry}</feed>'.encode()
    monkeypatch.setattr("arxiv_to_markdown.fetch", lambda url: feed)
    with pytest.raises(AssertionError, match=message):
        metadata("2412.14093v2")
