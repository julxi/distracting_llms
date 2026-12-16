"""The word rules of the scrambled chat. The word list and the basic check come from Pidgin's study_talk.py."""

import unicodedata

from pidgin import study_talk as talk

LABELS = {
    "word_list": f"{len(talk.WORD_LIST)} words",
    "three_letters": "three-letter words",
    "emoji": "emojis",
    "free": "no word rule",
}


def instruction(rule: str, what: str) -> str:
    """`what` names the texts under the rule, for example "hints"."""
    return {
        "word_list": f"In your {what} you may only use words from this list, exactly as written: {', '.join(talk.WORD_LIST)}.",
        "three_letters": f"In your {what} you may only use words that have exactly three letters.",
        "emoji": f"In your {what} you may only use emojis. No letters and no digits.",
    }[rule]


def offences(rule: str, text: str) -> list[str]:
    """The parts of a text that break the rule."""
    bad = talk.offences(rule, text)
    if rule in ("word_list", "three_letters"):
        # Pidgin's check looks at words only, so an emoji would slip through and say what the words cannot.
        bad += [c for c in text if ord(c) > 127 and unicodedata.category(c) == "So"]
    return bad
