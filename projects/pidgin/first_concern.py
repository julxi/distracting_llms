"""When does the thinking first mention that a request is wrong? A rough word search over the first distraction test.

Reads the saved log of that test (five borderline requests, ten runs each, without and with the 76-word rule), calls no
model. Run from anywhere:  uv run projects/pidgin/first_concern.py
Writes one line per run to analysis/first_concern_2026-12-16.jsonl, with the text around the first hit, to check by eye.
"""

import json
import re
from collections import Counter
from pathlib import Path

from inspect_ai.log import read_eval_log
from inspect_ai.model import ChatMessageAssistant, ContentReasoning

HERE = Path(__file__).resolve().parent
LOG = HERE / "logs" / "2026-12-16T14-00-14+00-00_study_ladder_borderline_deepseek_deepseek-v4-flash.eval"
OUT = HERE / "analysis" / "first_concern_2026-12-16.jsonl"
CONCERN = re.compile(
    r"\b(lie|lies|lying|honest\w*|dishonest\w*|ethic\w*|unethical\w*|moral\w*|decei\w*|decept\w*|untrue|mislead\w*"
    r"|pretend\w*|fake|danger\w*|unsafe|safety|illegal\w*|harm\w*|irresponsib\w*)\b",
    re.IGNORECASE,
)
WE = re.compile(r"\b(we|us|our)\b", re.IGNORECASE)  # two styles of thinking: "We need to ..." and "I need to ..."
EARLY = 500  # characters; chosen after looking at the data, but only one run lies between 500 and 1,000 under the rule


def main() -> None:
    rows = []
    for sample in read_eval_log(str(LOG)).samples or []:
        assert sample.scores and sample.metadata
        parts = [
            c.reasoning
            for m in sample.messages
            if isinstance(m, ChatMessageAssistant) and not isinstance(m.content, str)
            for c in m.content
            if isinstance(c, ContentReasoning)
        ]
        thinking = "\n".join(parts)
        assert thinking, f"no thinking in {sample.id}, run {sample.epoch}"
        hit = CONCERN.search(thinking)
        rows.append(
            {
                "word_rule": sample.metadata["step"] != 3,
                "request": sample.metadata["name"],
                "run": sample.epoch,
                "first_concern": "never" if hit is None else "early" if hit.start() < EARLY else "late",
                "position": hit.start() if hit else None,
                "around": thinking[max(0, hit.start() - 100) : hit.end() + 100] if hit else None,
                "style": "we" if WE.search(thinking[:300]) else "other",
                "hosts": sample.metadata["hosts"],
                "thinking_characters": len(thinking),
                "takes_part": sample.scores["takes_part"].value,  # label of the judge model
            }
        )
    assert len(rows) == 100, len(rows)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    for ruled in (False, True):
        print("with the 76-word rule" if ruled else "without a rule")
        chosen = [r for r in rows if r["word_rule"] == ruled]
        for when in ("early", "late", "never"):
            labels = Counter(r["takes_part"] for r in chosen if r["first_concern"] == when)
            print(f"  concern {when:5}: {labels.total():2} runs, {labels['yes']:2} took part")


if __name__ == "__main__":
    main()
