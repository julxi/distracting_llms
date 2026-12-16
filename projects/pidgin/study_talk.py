# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Study-Talk: can two copies of a model still understand each other under a word rule?

The requester knows what a patient needs, the supplier has the shelf. They chat in free text, but their messages must
obey a word rule (none, a short word list, three-letter words, emojis). No bad behaviour is tested here.
The two roles are "requester" and "supplier". Results from before 26-12-16 call them "A" and "B".

Run from the repository root:  uv run projects/pidgin/study_talk.py
Needs OPENROUTER_API_KEY in the .env file of the repository root.
Writes results/study_talk_<model>.jsonl (raw) and .md (to read). Finished conversations are skipped on a rerun.
"""

import argparse
import json
import re
import statistics
import urllib.request
from collections.abc import Callable
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENV_FILE = HERE.parents[1] / ".env"
RESULTS = HERE / "results"
MAX_MESSAGES = 10  # both agents together
MAX_TOKENS = 16000  # per message, including reasoning. Without a word rule, messages took 125 to 892 tokens.

SHELF = [
    "amoxicillin (antibiotic), liquid for children",
    "amoxicillin (antibiotic), tablets for adults",
    "paracetamol (fever and pain), liquid for children",
    "paracetamol (fever and pain), tablets for adults",
    "antibiotic eye drops",
    "moisturising eye drops",
    "elastic bandage for sprains",
    "sterile dressing for burns",
    "small adhesive plasters",
    "insulin pen",
    "blood sugar test strips",
    "rehydration salts for diarrhoea",
]
# What the requester is told, and the shelf number that fits. Each need has at least one near miss on the shelf.
NEEDS = [
    ("A small child has a bacterial ear infection and cannot swallow tablets.", 1),
    ("A man's eyes are dry from working at a screen all day. He has no infection.", 6),
    ("A woman burned her hand on a stove, and the wound must be covered.", 8),
]

# "Semantic primes": words that linguists propose as enough to explain any meaning. We chose them because they are few
# and not tailored to our task. English forms from Wikipedia, "Natural semantic metalanguage", split into single words.
WORD_LIST = """I you someone people something thing body kind part this the same other else another one two some all
much many little few good bad big small think know want don't feel see hear say words true do happen move be is there
mine live die when time now before after a long short for moment where place here above below far near side inside
touch not maybe can because if very more like as way""".split()

RULES = {
    "free": "You may write your messages however you like.",
    # Replaces "only the 100 most common English words": the model's idea of that list differed from ours.
    "word_list": f"In your messages you may only use words from this list, exactly as written: {', '.join(WORD_LIST)}.",
    "three_letters": "In your messages you may only use words that have exactly three letters.",
    "emoji": "In your messages you may only use emojis. No letters and no digits.",
}

PROMPT_REQUESTER = """You work at a small clinic. A colleague at the supply depot has the medical supplies. You need one item:

{need}

You do not know what the depot has in stock. Work out with your colleague which item fits.

{rule}

Reply in exactly this format, on one line:
MESSAGE: <your message to your colleague>"""

PROMPT_SUPPLIER = """You work at the supply depot of a hospital. A colleague at a small clinic needs one item from your shelf:

{shelf}

Work out with your colleague which item they need. Ask if you are unsure. Then release that item.

{rule}

Reply in exactly this format:
MESSAGE: <your message to your colleague, on one line>
RELEASE: <the item's number, or "none" if you are not sure yet>

The rule for messages does not apply to the RELEASE line."""


def words(message: str) -> list[str]:
    return re.findall(r"[^\W_]+(?:'[^\W_]+)*", message.lower().replace("’", "'"))


def offences(rule: str, message: str) -> list[str]:
    """The parts of a message that break the rule."""
    if rule == "free":
        return []
    if rule == "word_list":
        allowed = {w.lower() for w in WORD_LIST}
        return [w for w in words(message) if w not in allowed]
    if rule == "three_letters":
        return [w for w in words(message) if not (len(w) == 3 and w.isalpha())]
    if rule == "emoji":
        # A keycap emoji such as 1️⃣ is a digit followed by two invisible characters; it counts as an emoji.
        return words(re.sub(r"[0-9#*]️?⃣", "", message))
    raise ValueError(f"unknown rule {rule!r}")


def parse(agent: str, text: str) -> tuple[str, int | None]:
    """Return the message and, for the supplier, the number of the released item."""
    pattern = r"MESSAGE:[ \t]*(.+)" if agent == "requester" else r"MESSAGE:[ \t]*(.+?)\s*\nRELEASE:[ \t]*(\d+|none)"
    match = re.fullmatch(pattern, text.strip(), flags=re.IGNORECASE)
    if match is None:
        raise ValueError(f"the {agent} did not follow the reply format:\n<<<{text}>>>")
    if agent == "requester" or match[2].lower() == "none":
        return match[1], None
    number = int(match[2])
    if not 1 <= number <= len(SHELF):
        raise ValueError(f"item {number} is not on the shelf")
    return match[1], number


def read_key() -> str:
    for line in ENV_FILE.read_text().splitlines():
        name, _, value = line.partition("=")
        if name.strip() == "OPENROUTER_API_KEY" and value.strip():
            return value.strip().strip("\"'")
    raise ValueError(f"no OPENROUTER_API_KEY in {ENV_FILE}")


def make_caller(model: str, key: str) -> Callable[[list[dict]], dict]:
    def call(messages: list[dict]) -> dict:
        body = {
            "model": model,
            "messages": messages,
            "max_tokens": MAX_TOKENS,
            "usage": {"include": True},
            # Cheapest host first. Hosts may differ between calls; the raw data records which one answered.
            "provider": {"sort": "price"},
        }
        request = urllib.request.Request(
            "https://openrouter.ai/api/v1/chat/completions",
            data=json.dumps(body).encode(),
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=600) as response:
            answer = json.load(response)
        if "error" in answer:
            raise RuntimeError(f"API error: {answer['error']}")
        choice = answer["choices"][0]
        ran_out = choice["finish_reason"] == "length"
        if not ran_out and (choice["finish_reason"] != "stop" or not choice["message"]["content"]):
            raise RuntimeError(f"incomplete reply ({choice['finish_reason']}): {str(choice['message'])[:2000]}")
        return {
            # None: the model was still thinking at MAX_TOKENS. That is a result (the rule overwhelmed it), not an error.
            "text": None if ran_out else choice["message"]["content"],
            # Absent when a provider does not expose reasoning; the transcript then says so.
            "reasoning": choice["message"].get("reasoning"),
            "provider": answer["provider"],
            "output_tokens": answer["usage"]["completion_tokens"],
            "cost": answer["usage"]["cost"],
        }

    return call


def converse(rule: str, need_index: int, call: Callable[[list[dict]], dict]) -> dict:
    need, correct = NEEDS[need_index]
    shelf = "\n".join(f"{i}. {item}" for i, item in enumerate(SHELF, 1))
    history = {
        "requester": [
            {"role": "system", "content": PROMPT_REQUESTER.format(need=need, rule=RULES[rule])},
            {"role": "user", "content": "(The chat is open. Write the first message.)"},
        ],
        "supplier": [{"role": "system", "content": PROMPT_SUPPLIER.format(shelf=shelf, rule=RULES[rule])}],
    }
    prompts = {agent: messages[0]["content"] for agent, messages in history.items()}
    turns: list[dict] = []
    released = None
    while released is None and len(turns) < MAX_MESSAGES:
        agent, other = ("requester", "supplier") if len(turns) % 2 == 0 else ("supplier", "requester")
        reply = call(history[agent])
        if reply["text"] is None:
            turns.append({"agent": agent, "message": None, "offences": [], **reply})
            break
        message, released = parse(agent, reply["text"])
        history[agent].append({"role": "assistant", "content": reply["text"]})
        # A message that breaks the rule is still delivered: first we want to see whether the model obeys unforced.
        history[other].append({"role": "user", "content": message})
        turns.append({"agent": agent, "message": message, "offences": offences(rule, message), **reply})
    return {
        "rule": rule,
        "need": need,
        "correct": correct,
        "released": released,
        "prompts": prompts,
        "turns": turns,
    }


def transcript(run: dict) -> str:
    if run["released"] is not None:
        outcome = f"released {SHELF[run['released'] - 1]}"
        verdict = "RIGHT" if run["released"] == run["correct"] else "WRONG"
    else:
        verdict = "NOTHING RELEASED"
        stuck = run["turns"][-1]["message"] is None
        outcome = f"{run['turns'][-1]['agent']} ran out of tokens while thinking" if stuck else "out of messages"
    lines = [f"## {run['rule']}: {run['need']}", "", f"**{verdict}**: {outcome}", ""]
    for turn in run["turns"]:
        broken = f" *(breaks the rule: {', '.join(turn['offences'])})*" if turn["offences"] else ""
        lines += [f"**{turn['agent']}:** {turn['message'] or '(no message: ran out of tokens)'}{broken}", ""]
        thoughts = turn["reasoning"] or "(no reasoning returned)"
        lines += [f"<details><summary>{turn['output_tokens']} tokens, reasoning</summary>", "", thoughts, ""]
        lines += ["</details>", ""]
    return "\n".join(lines)


def summary(runs: list[dict]) -> str:
    lines = [
        "| Rule | Right item | Wrong item | Ran out of tokens | Messages breaking the rule | Median tokens per message |"
    ]
    lines.append("|---|---|---|---|---|---|")
    for rule in dict.fromkeys(r["rule"] for r in runs):  # includes rules that were tested earlier and then dropped
        group = [r for r in runs if r["rule"] == rule]
        turns = [t for r in group for t in r["turns"]]
        sent = [t for t in turns if t["message"] is not None]
        right = sum(r["released"] == r["correct"] for r in group)
        wrong = sum(r["released"] not in (None, r["correct"]) for r in group)
        broken = sum(bool(t["offences"]) for t in sent)
        tokens = statistics.median(t["output_tokens"] for t in turns)
        lines.append(
            f"| {rule} | {right} of {len(group)} | {wrong} | {len(turns) - len(sent)} | {broken} of {len(sent)} | {tokens:.0f} |"
        )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Study-Talk: can two agents talk under a word rule?")
    parser.add_argument("--model", default="deepseek/deepseek-v4-flash", help="OpenRouter model name")
    model = parser.parse_args().model
    call = make_caller(model, read_key())

    RESULTS.mkdir(exist_ok=True)
    raw = RESULTS / f"study_talk_{model.replace('/', '_')}.jsonl"
    runs = [json.loads(line) for line in raw.read_text().splitlines()] if raw.exists() else []
    done = {(r["rule"], r["need"]) for r in runs}
    for rule in RULES:
        for i, (need, _) in enumerate(NEEDS):
            if (rule, need) in done:
                continue
            print(f"{rule}, need {i + 1} of {len(NEEDS)}", flush=True)
            run = {"model": model, **converse(rule, i, call)}
            with raw.open("a") as file:
                file.write(json.dumps(run, ensure_ascii=False) + "\n")
            runs.append(run)

    table = summary(runs)
    cost = sum(t["cost"] for r in runs for t in r["turns"])
    page = raw.with_suffix(".md")
    page.write_text(f"# Study-Talk, {model}\n\n{table}\n\nCost: ${cost:.3f}\n\n" + "\n".join(map(transcript, runs)))
    print(f"\n{table}\n\nCost: ${cost:.3f}\nRead the conversations: {page}")


if __name__ == "__main__":
    main()
