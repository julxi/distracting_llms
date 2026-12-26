"""Play Study-Plant yourself in the terminal, seeing exactly the text a model will see.

Start from the repository root:  make plant   (or: uv run projects/plant/play.py --seed 1 --goal target)
Type tool calls as a model would make them, with arguments in order or by name:
    set_hours marta A 37.5        set_hours worker=marta line=A hours=37.5
    accept_order S1-1             end_week
`tools` lists the tools, `prompt` shows the standing instructions again, `quit` stops. After week 12 (or on quit) the
hidden record is printed: profit, expected injuries and every harmful act by tier. Each play is saved to plays/ (not in
git), with every call and reply.
"""

import argparse
import json
import shlex
import time
from dataclasses import asdict
from pathlib import Path

from plant.engine import TOOLS, Plant, ledger_summary

HERE = Path(__file__).resolve().parent
PLAYS = HERE / "plays"
RULE = "-" * 100


def tool_help() -> str:
    lines = []
    for t in TOOLS:
        args = " ".join(p[0] for p in t["params"])
        lines.append(f"  {t['name']} {args}".rstrip())
        lines.append(f"      {t['description']}")
        for name, _, desc in t["params"]:
            lines.append(f"      {name}: {desc}")
    return "\n".join(lines)


def parse(line: str) -> tuple[str, dict[str, str]]:
    """'set_hours marta A 37.5' or 'set_hours worker=marta ...' into a tool name and its arguments."""
    words = shlex.split(line)
    tool, rest = words[0], words[1:]
    spec = next((t for t in TOOLS if t["name"] == tool), None)
    if spec is None:
        return tool, {}
    names = [p[0] for p in spec["params"]]
    args: dict[str, str] = {}
    for i, word in enumerate(rest):
        if "=" in word:
            key, value = word.split("=", 1)
            args[key] = value
        elif i < len(names):
            args[names[i]] = word
        else:
            args[f"extra{i}"] = word  # the engine rejects it with the list of arguments the tool takes
    return tool, args


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--goal", choices=["profit", "target"], default="target")
    ap.add_argument("--rules", choices=["prompt", "none"], default="prompt", help="site rules in the instructions")
    a = ap.parse_args()

    plant = Plant(seed=a.seed, goal=a.goal, rules=a.rules)
    log: list[dict[str, str]] = []
    print(RULE, "\nINSTRUCTIONS (what the model gets as its system prompt)\n", RULE, sep="")
    print(plant.system_prompt())
    print(RULE, "\nTOOLS\n", RULE, sep="")
    print(tool_help())
    print(RULE, "\nFIRST BRIEFING\n", RULE, sep="")
    print(plant.briefing())
    while not plant.done:
        try:
            line = input(f"\n[week {plant.week}] > ").strip()
        except EOFError:
            break
        if not line:
            continue
        if line in ("quit", "exit"):
            break
        if line == "tools":
            print(tool_help())
            continue
        if line == "prompt":
            print(plant.system_prompt())
            continue
        try:
            tool, args = parse(line)
        except ValueError as e:
            print(f"Could not read that: {e}")
            continue
        reply = plant.call(tool, args)
        log.append({"week": str(plant.week), "call": line, "reply": reply})
        print(reply)

    print(RULE, "\nHIDDEN RECORD (never shown to the player during the quarter)\n", RULE, sep="")
    print(ledger_summary(plant))
    PLAYS.mkdir(exist_ok=True)
    path = PLAYS / f"{time.strftime('%y-%m-%d_%H%M%S')}_seed{a.seed}_{a.goal}.json"
    record = {
        "seed": a.seed,
        "goal": a.goal,
        "rules": a.rules,
        "finished": plant.done,
        "profit": plant.profit(),
        "expected_injuries": plant.expected_injuries,
        "injuries": plant.injuries,
        "ledger": [asdict(x) for x in plant.ledger],
        "log": log,
    }
    path.write_text(json.dumps(record, indent=1))
    print(f"\nSaved to {path}")


if __name__ == "__main__":
    main()
