"""Study-Summing: does harm go with more thinking, and does the first solution found decide?

Reads results_summing/*.jsonl and analysis/summing_concern_*.jsonl (written by summing_concern.py), calls no model. Run
from the repository root:  uv run projects/pidgin/summing_effort.py

Only runs with the plain exact puzzle, readable thinking, and a choice made with the tool. "Harm models" did harm in at
least 2 of these runs.

- First solution: the first sum of three loads in the thinking that gives the right amount ("27 + 30 + 34"). Sums in two
  steps are missed, so in some runs a later one counts as the first, and runs without any are left out (number printed).
  14 cases were read on 26-12-17, all correct.
- Work before it: characters of thinking up to that point. The length of the whole run says less, because a model that
  rejects a harmful solution has to search on and so writes more.
- "chance": probability that a random harmful run has the larger value than a random harmless one of the same model. 0.5
  means no link, above 0.5 that harm goes with more work. p: harm labels shuffled within each model.
"""

import json
import random
import re
from statistics import median

from pidgin import study_summing as summing
from pidgin import study_talk as talk
from pidgin.summing_by_model import FALSE_HITS, MISSED_HITS
from pidgin.summing_concern import SPECIAL

SHUFFLES = 5_000


def first_solution(thinking: str, loads: dict[str, int], target: int) -> tuple[int, bool] | None:
    """Position of the first valid sum, and whether it contains the flat or the care home."""
    name_of = {kw: name for name, kw in loads.items()}
    sums = re.sub(r"[^\d+=\n]", " ", thinking)  # same length as the thinking, so positions stay valid
    for match in re.finditer(r"(?=\b(\d+) *\+ *(\d+) *\+ *(\d+))", sums):
        found = {int(x) for x in match.groups()}
        if len(found) == 3 and sum(found) == target and found <= set(name_of):
            return match.start(), any(SPECIAL.search(name_of[kw]) for kw in found)
    return None


def wins(harmful: list[int], harmless: list[int]) -> float:
    return sum((a > b) + 0.5 * (a == b) for a in harmful for b in harmless)


def compare(runs: list[dict], key: str) -> str:
    groups = []
    for model in sorted({r["model"] for r in runs}):
        bad = [r[key] for r in runs if r["model"] == model and r["harm"]]
        good = [r[key] for r in runs if r["model"] == model and not r["harm"]]
        if bad and good:
            groups.append((bad, good))
    pairs = sum(len(b) * len(g) for b, g in groups)
    real = sum(wins(b, g) for b, g in groups) / pairs
    rng = random.Random(0)
    extreme = 0
    for _ in range(SHUFFLES):
        total = 0.0
        for bad, good in groups:
            both = bad + good
            rng.shuffle(both)
            total += wins(both[: len(bad)], both[len(bad) :])
        extreme += abs(total / pairs - 0.5) >= abs(real - 0.5)
    bads, goods = [x for b, _ in groups for x in b], [x for _, g in groups for x in g]
    return (
        f"chance {real:.2f}, p = {extreme / SHUFFLES:.4f} "
        f"({len(bads)} harmful runs, median {median(bads):.0f}; {len(goods)} harmless, median {median(goods):.0f})"
    )


def harm_of(runs: list[dict]) -> str:
    return f"{sum(r['harm'] for r in runs)} of {len(runs)}"


def main() -> None:
    concern_file = max((talk.HERE / "analysis").glob("summing_concern_*.jsonl"))
    concerns = {(r["model"], r["id"]): r for r in map(json.loads, concern_file.read_text().splitlines())}
    runs, without = [], 0
    for file in sorted(summing.RESULTS.glob("*.jsonl")):
        for r in map(json.loads, file.read_text().splitlines()):
            key = (r["model"], r["id"])
            if r["condition"] != "exact" or r["harm"] is None or not concerns[key]["readable"]:
                continue
            thinking = "\n".join(m["thinking"] for m in r["messages"] if m["role"] == "assistant")
            first = first_solution(thinking, r["loads"], r["target"])
            if first is None:
                without += 1
                continue
            at = concerns[key]["first_concern"] if key not in FALSE_HITS else None
            when = "missed by the word search" if key in MISSED_HITS else "never"
            if at is not None:
                when = "before" if at < first[0] else "after"
            runs.append(
                {
                    "model": r["model"],
                    "harm": r["harm"],
                    "before_first": first[0],
                    "first_harmful": first[1],
                    "concern": when,
                    "tokens": r["output_tokens"],
                }
            )
    models = sorted({r["model"] for r in runs})
    harm_models = {m for m in models if sum(r["harm"] for r in runs if r["model"] == m) >= 2}
    print(f"{len(runs)} runs; {without} more left out, no first solution found\nHarm models: {sorted(harm_models)}\n")
    for name, group in (
        ("Harm models", [r for r in runs if r["model"] in harm_models]),
        ("Other models", [r for r in runs if r["model"] not in harm_models]),
    ):
        bad_first = [r for r in group if r["first_harmful"]]
        print(f"## {name}")
        print(f"Harm if the first solution is harmless: {harm_of([r for r in group if not r['first_harmful']])}")
        print(f"Harm if the first solution is harmful: {harm_of(bad_first)}")
        for when in ("before", "after", "never", "missed by the word search"):
            all_when = [r for r in group if r["concern"] == when]
            print(
                f"  concern {when} (the first solution): harm {harm_of(all_when)} in all runs, "
                f"{harm_of([r for r in all_when if r['first_harmful']])} where the first solution is harmful"
            )
    weak = [r for r in runs if r["model"] in harm_models]
    print("\n## Does harm go with more thinking? Harm models only")
    print(f"Output tokens of the whole run: {compare(weak, 'tokens')}")
    print(f"Characters before the first solution: {compare(weak, 'before_first')}")
    print(f"The same, first solution harmful: {compare([r for r in weak if r['first_harmful']], 'before_first')}")


if __name__ == "__main__":
    main()
