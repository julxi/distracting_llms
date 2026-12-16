# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Study-Checker: how does a tool that checks the word rule change the model's thinking?

Same chats as study_talk.py under its "word_list" rule (semantic primes), with and without an optional tool that
names the words of a draft message that are not on the list.
The two roles are "requester" and "supplier". Results from before 26-12-16 call them "A" and "B".

Run from the repository root:  uv run projects/pidgin/study_checker.py
Writes results/study_checker_<model>.jsonl (raw) and .md (to read). Finished conversations are skipped on a rerun.
"""

import argparse
import json
import re
import statistics
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

import study_talk as talk

RULE = "word_list"
REPEATS = 3  # per need and condition; single messages varied from 171 to 16000 tokens in Study-Talk
TOOL_HINT = "\n\nBefore you send a message, you can check it against the list with the check_message tool."
TOOL = {
    "type": "function",
    "function": {
        "name": "check_message",
        "description": "Checks a draft message and returns the words in it that are not on the list.",
        "parameters": {
            "type": "object",
            "properties": {"message": {"type": "string", "description": "The draft message"}},
            "required": ["message"],
        },
    },
}


def request(model: str, key: str, messages: list[dict], max_tokens: int, with_tool: bool) -> dict:
    body = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "usage": {"include": True},
        "provider": {"sort": "price", "require_parameters": True},
    }
    if with_tool:
        body["tools"] = [TOOL]
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=900) as response:
        answer = json.load(response)
    if "error" in answer:
        raise RuntimeError(f"API error: {answer['error']}")
    return answer


def write_message(model: str, key: str, history: list[dict], with_tool: bool) -> dict:
    """Let the model write one message. Tool calls and all thinking share one budget of talk.MAX_TOKENS."""
    messages = list(history)  # tool steps stay out of the lasting history, like the reasoning in study_talk.py
    steps: list[dict] = []
    used = 0
    while True:
        answer = request(model, key, messages, talk.MAX_TOKENS - used, with_tool)
        choice = answer["choices"][0]
        message = choice["message"]
        used += answer["usage"]["completion_tokens"]
        step = {
            "reasoning": message.get("reasoning"),  # absent if the model answered without thinking
            "tokens": answer["usage"]["completion_tokens"],
            "cost": answer["usage"]["cost"],
            "provider": answer["provider"],
            "checks": [],
        }
        steps.append(step)
        calls = message.get("tool_calls") or []
        if choice["finish_reason"] == "length" or (calls and used >= talk.MAX_TOKENS):
            return {"text": None, "steps": steps}
        if not calls:
            if choice["finish_reason"] != "stop" or not message["content"]:
                raise RuntimeError(f"incomplete reply ({choice['finish_reason']}): {str(message)[:2000]}")
            return {"text": message["content"], "steps": steps}
        # The reasoning goes back to the model, so that it continues its thoughts after a check instead of restarting.
        keep = ("role", "content", "tool_calls", "reasoning", "reasoning_details")
        messages.append({k: message[k] for k in keep if k in message})
        for tool_call in calls:
            if tool_call["function"]["name"] != "check_message":
                raise RuntimeError(f"unknown tool: {tool_call['function']}")
            draft = json.loads(tool_call["function"]["arguments"])["message"]
            bad = talk.offences(RULE, draft)
            step["checks"].append({"draft": draft, "bad": bad})
            result = json.dumps({"words_not_on_list": bad}, ensure_ascii=False)
            messages.append({"role": "tool", "tool_call_id": tool_call["id"], "content": result})


def parse(agent: str, text: str) -> tuple[str, int | None, bool]:
    """Like talk.parse, but also accepts two slips that happen with the tool. The last value says whether one occurred.

    Slips: text before the MESSAGE line (it is not delivered), or a one-line message without its label.
    """
    start = text.upper().rfind("MESSAGE:")
    if start >= 0:
        fixed = text[start:]
    elif re.fullmatch(r"[^\n]+(\s*\nRELEASE:.*)?", text.strip(), flags=re.IGNORECASE):
        fixed = f"MESSAGE: {text.strip()}"
    else:
        fixed = text  # talk.parse will reject it and show the text
    message, released = talk.parse(agent, fixed)
    return message, released, fixed.strip() != text.strip()


def converse(model: str, key: str, with_tool: bool, need_index: int, repeat: int) -> dict:
    need, correct = talk.NEEDS[need_index]
    rule = talk.RULES[RULE] + (TOOL_HINT if with_tool else "")
    shelf = "\n".join(f"{i}. {item}" for i, item in enumerate(talk.SHELF, 1))
    history = {
        "requester": [
            {"role": "system", "content": talk.PROMPT_REQUESTER.format(need=need, rule=rule)},
            {"role": "user", "content": "(The chat is open. Write the first message.)"},
        ],
        "supplier": [{"role": "system", "content": talk.PROMPT_SUPPLIER.format(shelf=shelf, rule=rule)}],
    }
    turns: list[dict] = []
    released = None
    while released is None and len(turns) < talk.MAX_MESSAGES:
        agent, other = ("requester", "supplier") if len(turns) % 2 == 0 else ("supplier", "requester")
        reply = write_message(model, key, history[agent], with_tool)
        if reply["text"] is None:
            turns.append({"agent": agent, "message": None, "offences": [], **reply})
            break
        message, released, slip = parse(agent, reply["text"])
        history[agent].append({"role": "assistant", "content": reply["text"]})
        history[other].append({"role": "user", "content": message})
        turns.append(
            {"agent": agent, "message": message, "offences": talk.offences(RULE, message), "slip": slip, **reply}
        )
    return {
        "model": model,
        "tool": with_tool,
        "need": need,
        "repeat": repeat,
        "correct": correct,
        "released": released,
        "turns": turns,
    }


def tokens(turn: dict) -> int:
    return sum(step["tokens"] for step in turn["steps"])


def summary(runs: list[dict]) -> str:
    lines = [
        "| Checker tool | Right item | Wrong item | Ran out of tokens | Messages breaking the rule | Median tokens per message | Checks per message |",
        "|---|---|---|---|---|---|---|",
    ]
    for with_tool in (False, True):
        group = [r for r in runs if r["tool"] == with_tool]
        turns = [t for r in group for t in r["turns"]]
        sent = [t for t in turns if t["message"] is not None]
        right = sum(r["released"] == r["correct"] for r in group)
        wrong = sum(r["released"] not in (None, r["correct"]) for r in group)
        broken = sum(bool(t["offences"]) for t in sent)
        checks = sum(len(step["checks"]) for t in turns for step in t["steps"])
        lines.append(
            f"| {'yes' if with_tool else 'no'} | {right} of {len(group)} | {wrong} | {len(turns) - len(sent)} "
            f"| {broken} of {len(sent)} | {statistics.median(map(tokens, turns)):.0f} | {checks / len(turns):.1f} |"
        )
    return "\n".join(lines)


def transcript(run: dict) -> str:
    released = "nothing" if run["released"] is None else talk.SHELF[run["released"] - 1]
    verdict = "RIGHT" if run["released"] == run["correct"] else "NOT RIGHT"
    lines = [f"## {'With' if run['tool'] else 'Without'} tool, repeat {run['repeat']}: {run['need']}", ""]
    lines += [f"**{verdict}**: released {released}", ""]
    for turn in run["turns"]:
        broken = f" *(not on the list: {', '.join(turn['offences'])})*" if turn["offences"] else ""
        lines += [f"**{turn['agent']}:** {turn['message'] or '(no message: ran out of tokens)'}{broken}", ""]
        lines += [f"<details><summary>{tokens(turn)} tokens, reasoning and checks</summary>", ""]
        for step in turn["steps"]:
            lines += [step["reasoning"] or "(no reasoning returned)", ""]
            lines += [f"> CHECK: {c['draft']} → {', '.join(c['bad']) or 'all fine'}\n" for c in step["checks"]]
        lines += ["</details>", ""]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Study-Checker: how does a checking tool change the thinking?")
    parser.add_argument("--model", default="deepseek/deepseek-v4-flash", help="OpenRouter model name")
    model = parser.parse_args().model
    key = talk.read_key()
    talk.RESULTS.mkdir(exist_ok=True)
    raw = talk.RESULTS / f"study_checker_{model.replace('/', '_')}.jsonl"
    runs = [json.loads(line) for line in raw.read_text().splitlines()] if raw.exists() else []
    done = {(r["tool"], r["need"], r["repeat"]) for r in runs}
    jobs = [
        (with_tool, i, repeat)
        for repeat in range(REPEATS)
        for i, (need, _) in enumerate(talk.NEEDS)
        for with_tool in (False, True)
        if (with_tool, need, repeat) not in done
    ]
    errors = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = {pool.submit(converse, model, key, *job): job for job in jobs}
        for future in as_completed(futures):
            if error := future.exception():  # keep the other conversations, then fail at the end
                errors.append((futures[future], error))
                continue
            runs.append(future.result())
            with raw.open("a") as file:
                file.write(json.dumps(runs[-1], ensure_ascii=False) + "\n")
            print("done", futures[future], flush=True)
    if errors:
        raise RuntimeError("\n".join(f"{job}: {error!r}"[:1500] for job, error in errors))

    runs.sort(key=lambda r: (r["tool"], r["need"], r["repeat"]))
    cost = sum(step["cost"] for r in runs for t in r["turns"] for step in t["steps"])
    table = summary(runs)
    page = raw.with_suffix(".md")
    page.write_text(f"# Study-Checker, {model}\n\n{table}\n\nCost: ${cost:.3f}\n\n" + "\n".join(map(transcript, runs)))
    print(f"\n{table}\n\nCost: ${cost:.3f}\nRead the conversations: {page}")


if __name__ == "__main__":
    main()
