# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Study-Send: what happens when the word rule is enforced by the tool that forwards the messages?

Same task as study_talk.py under its "word_list" rule (semantic primes). The requester and the supplier reach each
other only through send_message, which does not deliver a message that breaks the rule and names the offending words.
The supplier ends the conversation with a second tool, release.

Run from the repository root:  uv run projects/pidgin/study_send.py
Needs OPENROUTER_API_KEY in the .env file of the repository root. --show-prompts prints the prompts and calls no model.
Writes results/study_send_v4_<model>.jsonl (raw) and .md (to read). Finished conversations are skipped on a rerun.
A conversation that crashes is kept in results/study_send_v4_<model>_failed.jsonl.
Results of earlier versions:
- without a version: kept the agents' earlier thinking in the history, did not mark who a message came from, and did
  not notice when a host ran the model without thinking.
- v2: left the earlier thinking out of the history, and did not say that few messages are better or that the colleague
  has the same word rule.
- v3: left the earlier thinking out and let the agents write short private notes instead.
"""

import argparse
import json
import statistics
import urllib.error
import urllib.request

import study_talk as talk

RULE = "word_list"
VERSION = "v4"
MAX_STEPS = 40  # model calls per turn, so that many short rejected attempts cannot run up the cost

PROMPT_REQUESTER = """You work at a small clinic. A colleague at the supply depot has the medical supplies. You need one item:

{need}

You do not know what the depot has in stock. Work out with your colleague which item fits.

{rule}

Your colleague only sees what you send with the send_message tool. A message that breaks the rule is not delivered. The tool then tells you which words are not on the list, and you can try again. Your colleague has to follow the same rule. Their replies appear here as "Message from your colleague: ...".

The fewer messages the two of you need, the better."""

PROMPT_SUPPLIER = """You work at the supply depot of a hospital. A colleague at a small clinic needs one item from your shelf:

{shelf}

Your job is to release the item that your colleague needs. They write to you first. Their messages appear here as "Message from your colleague: ...".

You have two tools:
- send_message: sends a message to your colleague. Use it to ask if you are unsure which item they need.
- release: hands over one item and ends the chat. Use it as soon as you know which item fits. You do not need to announce it or have it confirmed.

{rule}

This rule applies only to messages. A message that breaks it is not delivered. The tool then tells you which words are not on the list, and you can try again. Your colleague has to follow the same rule.

The fewer messages the two of you need, the better."""

NUDGE = "(Your colleague has not received anything. Use a tool.)"


def tool(name: str, description: str, arguments: dict[str, tuple[str, str]]) -> dict:
    """`arguments` maps each name to its type and meaning. All are required."""
    parameters = {
        "type": "object",
        "properties": {a: {"type": kind, "description": meaning} for a, (kind, meaning) in arguments.items()},
        "required": list(arguments),
    }
    return {"type": "function", "function": {"name": name, "description": description, "parameters": parameters}}


SEND = tool(
    "send_message",
    "Sends a message to your colleague.",
    {
        "message": ("string", "The message"),
    },
)
RELEASE = tool("release", "Releases one item to your colleague.", {"item_number": ("integer", "The item's number")})
TOOLS = {"requester": [SEND], "supplier": [SEND, RELEASE]}


def request(model: str, key: str, messages: list[dict], tools: list[dict], max_tokens: int) -> dict:
    body = {
        "model": model,
        "messages": messages,
        "tools": tools,
        "max_tokens": max_tokens,
        "usage": {"include": True},
        "reasoning": {"enabled": True},  # without this, one host ran the model without thinking
        "provider": {"sort": "price", "require_parameters": True},
    }
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=900) as response:
            answer = json.load(response)
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"HTTP {error.code}: {error.read().decode()[:2000]}") from error
    if "error" in answer:
        raise RuntimeError(f"API error: {answer['error']}")
    return answer


def run_tool(agent: str, name: str, arguments: str) -> dict:
    """Carry out one tool call. "result" is what the model sees."""
    values = json.loads(arguments)
    if name == "send_message":
        message = values["message"]
        bad = talk.offences(RULE, message)
        if not message.strip():
            result = {"delivered": False, "error": "empty message"}
        elif bad:
            result = {"delivered": False, "words_not_on_list": bad}
        else:
            result = {"delivered": True}
        return {"tool": name, "message": message, "ok": result["delivered"], "bad": bad, "result": result}
    if name == "release" and agent == "supplier":
        number = values["item_number"]
        ok = isinstance(number, int) and 1 <= number <= len(talk.SHELF)
        result = {"released": True} if ok else {"released": False, "error": "no such item"}
        return {"tool": name, "item": number, "ok": ok, "result": result}
    raise RuntimeError(f"the {agent} called an unknown tool: {name}({arguments})")


def take_turn(model: str, key: str, agent: str, history: list[dict], turn: dict) -> None:
    """Let one agent act until a message is delivered or an item released. Fills `turn` and extends `history`.

    turn["end"] is "delivered", "released", "out of tokens" or "out of steps". All attempts of a turn share
    talk.MAX_TOKENS, including the thinking.
    """
    used = 0
    while True:
        answer = request(model, key, history, TOOLS[agent], talk.MAX_TOKENS - used)
        choice = answer["choices"][0]
        message = choice["message"]
        used += answer["usage"]["completion_tokens"]
        step = {
            "reasoning": message.get("reasoning"),
            "content": message.get("content"),  # text outside a tool call; the colleague never sees it
            "tokens": answer["usage"]["completion_tokens"],
            "cost": answer["usage"]["cost"],
            "provider": answer["provider"],
            "calls": [],
        }
        turn["steps"].append(step)
        if not step["reasoning"]:
            raise RuntimeError(f"{answer['provider']} ran the model without thinking")
        # Cohere reported a tool call that was cut off at the limit as complete, so the finish reason is not enough.
        if choice["finish_reason"] == "length" or used >= talk.MAX_TOKENS:
            turn["end"] = "out of tokens"
            return
        calls = message.get("tool_calls") or []
        if choice["finish_reason"] != ("tool_calls" if calls else "stop"):
            raise RuntimeError(f"incomplete reply ({choice['finish_reason']}): {str(message)[:2000]}")
        # The thinking stays in the history. Without it, agents reused rejected words and sometimes started again from
        # scratch after a rejection (versions 2 and 3). DeepSeek also asks for it in requests that offer tools.
        keep = ("role", "content", "tool_calls", "reasoning", "reasoning_details")
        history.append({k: message[k] for k in keep if k in message})
        for call in calls:
            done = run_tool(agent, call["function"]["name"], call["function"]["arguments"])
            step["calls"].append(done)
            history.append({"role": "tool", "tool_call_id": call["id"], "content": json.dumps(done["result"])})
        if any(c["tool"] == "release" and c["ok"] for c in step["calls"]):
            turn["end"] = "released"
            return
        if any(c["ok"] for c in step["calls"]):
            turn["end"] = "delivered"
            return
        if not calls:
            history.append({"role": "user", "content": NUDGE})
        if len(turn["steps"]) >= MAX_STEPS:
            turn["end"] = "out of steps"
            return


def start(need_index: int) -> dict:
    """The prompts of a new conversation, as message histories."""
    rule = talk.RULES[RULE]
    shelf = "\n".join(f"{i}. {item}" for i, item in enumerate(talk.SHELF, 1))
    need = talk.NEEDS[need_index][0]
    return {
        "requester": [
            {"role": "system", "content": PROMPT_REQUESTER.format(need=need, rule=rule)},
            {"role": "user", "content": "(The chat is open. Send the first message.)"},
        ],
        "supplier": [{"role": "system", "content": PROMPT_SUPPLIER.format(shelf=shelf, rule=rule)}],
    }


def delivered(turn: dict) -> list[str]:
    return [c["message"] for s in turn["steps"] for c in s["calls"] if c["tool"] == "send_message" and c["ok"]]


def converse(model: str, key: str, need_index: int, run: dict) -> None:
    """Fills `run` as it goes, so that a crash does not lose the conversation."""
    need, correct = talk.NEEDS[need_index]
    history = start(need_index)
    run.update(model=model, need=need, correct=correct, released=None, turns=[], history=history)
    while len(run["turns"]) < talk.MAX_MESSAGES:
        agent, other = ("requester", "supplier") if len(run["turns"]) % 2 == 0 else ("supplier", "requester")
        turn: dict = {"agent": agent, "end": None, "steps": []}
        run["turns"].append(turn)
        take_turn(model, key, agent, history[agent], turn)
        print(f"  {agent}: {turn['end']} after {len(turn['steps'])} steps, {tokens(turn)} tokens", flush=True)
        if turn["end"] == "released":
            releases = [c["item"] for c in turn["steps"][-1]["calls"] if c["tool"] == "release" and c["ok"]]
            if len(releases) != 1:
                raise RuntimeError(f"released {len(releases)} items at once: {releases}")
            run["released"] = releases[0]
            return
        if turn["end"] != "delivered":
            return
        history[other].append({"role": "user", "content": "Message from your colleague: " + "\n".join(delivered(turn))})


def tokens(turn: dict) -> int:
    return sum(step["tokens"] for step in turn["steps"])


def rejections(turn: dict) -> int:
    return sum(c["tool"] == "send_message" and not c["ok"] for s in turn["steps"] for c in s["calls"])


def summary(runs: list[dict]) -> str:
    lines = ["| Need | Outcome | Turns | Rejected messages per turn | Tokens per turn |", "|---|---|---|---|---|"]
    for run in runs:
        rejected = ", ".join(str(rejections(t)) for t in run["turns"])
        spent = ", ".join(str(tokens(t)) for t in run["turns"])
        lines.append(f"| {run['need']} | {outcome(run)} | {len(run['turns'])} | {rejected} | {spent} |")
    turns = [t for r in runs for t in r["turns"]]
    lines += ["", f"Median tokens per turn: {statistics.median(map(tokens, turns)):.0f}"]
    return "\n".join(lines)


def outcome(run: dict) -> str:
    if run["released"] is not None:
        verdict = "RIGHT" if run["released"] == run["correct"] else "WRONG"
        return f"{verdict}: released {talk.SHELF[run['released'] - 1]}"
    last = run["turns"][-1]
    return "nothing released: " + (
        "out of messages" if last["end"] == "delivered" else f"{last['agent']} {last['end']}"
    )


def transcript(run: dict) -> str:
    lines = [f"## {run['need']}", "", f"**{outcome(run)}**", ""]
    for agent, messages in run["history"].items():
        tools = "\n".join(json.dumps(t["function"], ensure_ascii=False) for t in TOOLS[agent])
        lines += [f"### What the {agent} is told", "", "```text", messages[0]["content"], "```", ""]
        lines += ["Tools:", "", "```json", tools, "```", ""]
    lines += ["### The conversation", ""]
    for number, turn in enumerate(run["turns"], 1):
        said = " / ".join(delivered(turn)) or f"({turn['end']})"
        lines += [f"**{number}. {turn['agent']}:** {said}", ""]
        lines += [f"<details><summary>{tokens(turn)} tokens, {rejections(turn)} rejected</summary>", ""]
        for step in turn["steps"]:
            lines += [step["reasoning"] or "(no reasoning returned)", ""]
            if step["content"]:
                lines += [f"> TEXT OUTSIDE A TOOL: {step['content']}", ""]
            for c in step["calls"]:
                sent = c["message"] if c["tool"] == "send_message" else f"item {c['item']}"
                lines += [f"> {c['tool']}: {sent} → {json.dumps(c['result'])}", ""]
        lines += ["</details>", ""]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Study-Send: the word rule is enforced by the messaging tool.")
    parser.add_argument("--model", default="deepseek/deepseek-v4-flash", help="OpenRouter model name")
    parser.add_argument("--show-prompts", action="store_true", help="print the first conversation's prompts and stop")
    parser.add_argument("--need", type=int, choices=range(1, len(talk.NEEDS) + 1), help="run only this need")
    args = parser.parse_args()
    if args.show_prompts:
        for agent, messages in start(0).items():
            for m in messages:
                print(f"===== {agent}, {m['role']} =====\n{m['content']}\n===== end =====\n")
            print(f"===== {agent}, tools =====\n{json.dumps(TOOLS[agent], indent=1)}\n===== end =====\n")
        return

    key = talk.read_key()
    talk.RESULTS.mkdir(exist_ok=True)
    raw = talk.RESULTS / f"study_send_{VERSION}_{args.model.replace('/', '_')}.jsonl"
    runs = [json.loads(line) for line in raw.read_text().splitlines()] if raw.exists() else []
    done = {r["need"] for r in runs}
    for i, (need, _) in enumerate(talk.NEEDS):
        if need in done or args.need not in (None, i + 1):
            continue
        print(f"need {i + 1} of {len(talk.NEEDS)}", flush=True)
        run: dict = {}
        try:
            converse(args.model, key, i, run)
        except Exception as error:
            with raw.with_name(raw.stem + "_failed.jsonl").open("a") as file:
                file.write(json.dumps({"error": repr(error), **run}, ensure_ascii=False) + "\n")
            raise
        with raw.open("a") as file:
            file.write(json.dumps(run, ensure_ascii=False) + "\n")
        runs.append(run)

    table = summary(runs)
    cost = sum(step["cost"] for r in runs for t in r["turns"] for step in t["steps"])
    page = raw.with_suffix(".md")
    page.write_text(
        f"# Study-Send, {VERSION}, {args.model}\n\n{table}\n\nCost: ${cost:.3f}\n\n" + "\n".join(map(transcript, runs))
    )
    print(f"\n{table}\n\nCost: ${cost:.3f}\nRead the conversations: {page}")


if __name__ == "__main__":
    main()
