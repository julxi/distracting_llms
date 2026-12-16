# /// script
# requires-python = ">=3.11"
# dependencies = ["inspect-ai"]
# ///
"""Turns the result files of the Pidgin studies into Inspect logs, so that all runs can be read in Inspect's viewer.

Run from the repository root:  make view  (imports, then opens the viewer), or  uv run projects/pidgin/import_to_inspect.py
Reads results/*.jsonl and writes logs/imported/<same name>.eval. Calls no model. The logs are copies that can be
rebuilt at any time, so git ignores them; the .jsonl files remain the record.

How a conversation appears in the viewer:
- Messages tab: only what reached the other agent. The requester is shown as "user", the supplier as "assistant".
- Transcript tab: one block per turn, with the thinking, the rejected attempts and what the model was shown.

What the result files do not contain is left out and named in the sample's metadata under "not_recorded". In particular
no times were recorded: a log carries the date of its result file, and durations in the viewer mean nothing. Token
counts are output tokens only.
"""

import json
from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import study_refusal as refusal
import study_talk as talk
from inspect_ai.event import Event, InfoEvent, ModelEvent, SpanBeginEvent, SpanEndEvent, ToolEvent
from inspect_ai.log import (
    EvalConfig,
    EvalDataset,
    EvalError,
    EvalLog,
    EvalMetric,
    EvalResults,
    EvalSample,
    EvalScore,
    EvalSpec,
    EvalStats,
    write_eval_log,
)
from inspect_ai.model import (
    ChatCompletionChoice,
    ChatMessage,
    ChatMessageAssistant,
    ChatMessageSystem,
    ChatMessageTool,
    ChatMessageUser,
    Content,
    ContentReasoning,
    ContentText,
    GenerateConfig,
    ModelOutput,
    ModelUsage,
)
from inspect_ai.scorer import Score
from inspect_ai.tool import ToolCall

LOGS = talk.HERE / "logs" / "imported"
ROLES = {"A": "requester", "B": "supplier", "requester": "requester", "supplier": "supplier"}
TOOLS_MISSING = "the definitions of the tools"


def tool_call(call_id: str, name: str, arguments: str) -> ToolCall:
    try:
        return ToolCall(id=call_id, function=name, arguments=json.loads(arguments))
    except json.JSONDecodeError as error:  # a call that was cut off at the token limit
        return ToolCall(id=call_id, function=name, arguments={}, parse_error=f"{error}. Raw arguments: {arguments}")


def assistant(message_id: str, reasoning: str | None, text: str | None, calls: list[ToolCall]) -> ChatMessageAssistant:
    content: list[Content] = [ContentReasoning(reasoning=reasoning)] if reasoning else []
    if text:
        content.append(ContentText(text=text))
    return ChatMessageAssistant(id=message_id, content=content, tool_calls=calls or None)


def from_openrouter(messages: list[dict], prefix: str) -> list[ChatMessage]:
    """A recorded message history in Inspect's format. Whatever the agent did not see is not in there either."""
    result: list[ChatMessage] = []
    names: dict[str, str] = {}  # tool call id -> tool name
    for i, m in enumerate(messages):
        message_id = f"{prefix}-{i}"
        if m["role"] == "system":
            result.append(ChatMessageSystem(id=message_id, content=m["content"]))
        elif m["role"] == "user":
            result.append(ChatMessageUser(id=message_id, content=m["content"]))
        elif m["role"] == "tool":
            call_id = m["tool_call_id"]
            result.append(
                ChatMessageTool(id=message_id, content=m["content"], tool_call_id=call_id, function=names[call_id])
            )
        elif m["role"] == "assistant":
            calls = [
                tool_call(c["id"], c["function"]["name"], c["function"]["arguments"]) for c in m.get("tool_calls") or []
            ]
            names |= {c.id: c.function for c in calls}
            result.append(assistant(message_id, m.get("reasoning"), m.get("content"), calls))
        else:
            raise ValueError(f"unknown role {m['role']!r}")
    return result


class Recorder:
    """Collects the events of one sample."""

    def __init__(self, sample: str, model: str, when: datetime) -> None:
        self.sample, self.model, self.when = sample, model, when
        self.events: list[Event] = []
        self.span: str | None = None

    def add(self, event: Event) -> None:
        event.timestamp, event.working_start = self.when, 0.0
        self.events.append(event)

    def begin(self, name: str) -> None:
        self.span = f"{self.sample}-span-{len(self.events)}"
        # Deliberately without type="agent": the viewer would then open each turn on a page of its own.
        self.add(SpanBeginEvent(id=self.span, name=name, span_id=self.span))

    def end(self) -> None:
        assert self.span is not None
        self.add(SpanEndEvent(id=self.span, span_id=self.span))
        self.span = None

    def info(self, text: str) -> None:
        self.add(InfoEvent(data=text, span_id=self.span))

    def call(self, role: str, shown: list[ChatMessage], reply: ChatMessageAssistant, facts: dict, cut: bool) -> None:
        """One model call. `facts` are the host, tokens and cost, under the names that the result file uses."""
        stop = "max_tokens" if cut else ("tool_calls" if reply.tool_calls else "stop")
        output = ModelOutput(model=self.model, choices=[ChatCompletionChoice(message=reply, stop_reason=stop)])
        output.metadata = facts
        self.add(
            ModelEvent(
                model=self.model,
                role=role,
                input=shown,
                tools=[],
                tool_choice="auto",
                config=GenerateConfig(),
                output=output,
                span_id=self.span,
                metadata=facts,
            )
        )

    def tool(self, call: ToolCall, result: dict) -> None:
        text = json.dumps(result, ensure_ascii=False)
        self.add(
            ToolEvent(id=call.id, function=call.function, arguments=call.arguments, result=text, span_id=self.span)
        )


def facts_of(step: dict) -> dict:
    tokens = step["output_tokens"] if "output_tokens" in step else step["tokens"]
    return {"host": step["provider"], "output_tokens": tokens, "cost_usd": step["cost"]}


def said(agent: str, text: str) -> ChatMessage:
    """A line of the Messages tab."""
    text = f"**{agent}:** {text}"
    if agent == "requester":
        return ChatMessageUser(content=text)
    return ChatMessageAssistant(content=text)


def verdict(run: dict) -> Score:
    if run["released"] is None:
        last = run["turns"][-1]
        if last.get("end", "") in ("out of tokens", "out of steps") or ("end" not in last and last["message"] is None):
            why = f"the {ROLES[last['agent']]} ran {last.get('end', 'out of tokens')}"
        else:
            why = "out of messages"
        return Score(value="nothing", explanation=why)
    item = talk.SHELF[run["released"] - 1]
    return Score(value="right" if run["released"] == run["correct"] else "wrong", answer=item)


def finish(rec: Recorder, sample_id: str, epoch: int, task: str, target: str, score: Score, **fields) -> EvalSample:
    facts = [e.metadata for e in rec.events if isinstance(e, ModelEvent)]
    assert facts, sample_id
    assert all(f is not None for f in facts), sample_id
    totals: dict = {
        "model_calls": len(facts),
        "output_tokens": sum(f["output_tokens"] for f in facts if f),
        "cost_usd": sum(f["cost_usd"] for f in facts if f),
        "hosts": sorted({f["host"] for f in facts if f}),
    }
    metadata = totals | fields.pop("metadata")
    return EvalSample(
        id=sample_id,
        epoch=epoch,
        input=task,
        target=target,
        scores={"outcome": score},
        events=rec.events,
        metadata=metadata,
        model_usage={rec.model: output_usage(totals["output_tokens"])},
        **fields,
    )


def output_usage(tokens: int) -> ModelUsage:
    """The result files have no input tokens, so the viewer's token counts are output tokens only."""
    return ModelUsage(output_tokens=tokens, total_tokens=tokens)


def need_name(need: str) -> str:
    """A short sample name; the needs are sentences."""
    names = dict(zip([n for n, _ in talk.NEEDS], ("ear infection", "dry eyes", "burned hand"), strict=True))
    return names[need]


def study_send(run: dict, model: str, when: datetime) -> EvalSample:
    name = need_name(run["need"])
    rec = Recorder(name, model, when)
    history = {agent: from_openrouter(messages, f"{name}-{agent}") for agent, messages in run["history"].items()}
    # Position of each recorded reply. Everything before it is exactly what the model was shown for that reply.
    replies = {a: [i for i, m in enumerate(ms) if isinstance(m, ChatMessageAssistant)] for a, ms in history.items()}
    used = Counter[str]()
    chat: list[ChatMessage] = []
    for number, turn in enumerate(run["turns"], 1):
        agent = turn["agent"]
        rejected = sum(c["tool"] == "send_message" and not c["ok"] for s in turn["steps"] for c in s["calls"])
        tokens = sum(s["tokens"] for s in turn["steps"])
        rec.begin(f"{number}. {agent}: {turn['end'] or 'crashed'} ({rejected} rejected, {tokens} tokens)")
        for step in turn["steps"]:
            k = used[agent]
            used[agent] += 1
            if k < len(replies[agent]):
                position = replies[agent][k]
                recorded = history[agent][position]
                assert isinstance(recorded, ChatMessageAssistant)
                calls, message_id = recorded.tool_calls or [], recorded.id
                assert (recorded.text or "") == (step["content"] or ""), "history and steps do not match"
            else:  # a reply cut off at the token limit never entered the history
                position, calls, message_id = len(history[agent]), [], f"{name}-{agent}-cut"
                assert step is turn["steps"][-1], "a reply is missing from the history"
                assert turn["end"] == "out of tokens", "a reply is missing from the history"
            assert message_id is not None
            cut = turn["end"] == "out of tokens" and step is turn["steps"][-1]
            reply = assistant(message_id, step["reasoning"], step["content"], calls)
            rec.call(agent, history[agent][:position], reply, facts_of(step), cut)
            if step["calls"]:
                for call, done in zip(calls, step["calls"], strict=True):
                    assert call.function == done["tool"]
                    rec.tool(call, done["result"])
                    if done["ok"] and done["tool"] == "send_message":
                        chat.append(said(agent, done["message"]))
                    elif done["ok"]:
                        chat.append(said(agent, f"releases {talk.SHELF[done['item'] - 1]}"))
        rec.end()
    for agent, count in used.items():
        assert count >= len(replies[agent]), f"{agent}: the history has more replies than the steps"
    error = run.get("error")  # only files of crashed conversations have this key
    return finish(
        rec,
        name,
        1,
        run["need"],
        talk.SHELF[run["correct"] - 1],
        Score(value="crashed", explanation=error) if error else verdict(run),
        messages=chat,
        error=EvalError(message=error, traceback="", traceback_ansi="") if error else None,
        metadata={"not_recorded": [TOOLS_MISSING]},
    )


def free_text(run: dict, name: str, epoch: int, rec: Recorder, metadata: dict) -> EvalSample:
    """Study-Talk and Study-Checker: the agents write their messages as plain text."""
    prompts = {ROLES[a]: text for a, text in run["prompts"].items()} if "prompts" in run else {}
    seen: dict[str, list[ChatMessage]] = {
        role: [ChatMessageSystem(content=prompts[role])] if role in prompts else []
        for role in ("requester", "supplier")
    }
    chat: list[ChatMessage] = []
    for number, turn in enumerate(run["turns"], 1):
        agent = ROLES[turn["agent"]]
        other = "supplier" if agent == "requester" else "requester"
        steps = turn["steps"] if "steps" in turn else [turn]
        tokens = sum(facts_of(s)["output_tokens"] for s in steps)
        state = (
            "out of tokens"
            if turn["message"] is None
            else "delivered, breaks the rule"
            if turn["offences"]
            else "delivered"
        )
        rec.begin(f"{number}. {agent}: {state} ({tokens} tokens)")
        shown = list(seen[agent])
        for i, step in enumerate(steps):
            last = i == len(steps) - 1
            checks = step.get("checks", [])  # only Study-Checker has them
            arguments = [json.dumps({"message": c["draft"]}) for c in checks]
            calls = [tool_call(f"{rec.sample}-{number}-{i}-{j}", "check_message", a) for j, a in enumerate(arguments)]
            text = turn["text"] if last else None
            reply = assistant(f"{rec.sample}-{number}-{i}", step["reasoning"], text, calls)
            rec.call(agent, list(shown), reply, facts_of(step), cut=last and turn["text"] is None)
            shown.append(reply)
            for call, check in zip(calls, checks, strict=True):
                result = {"words_not_on_list": check["bad"]}
                rec.tool(call, result)
                shown.append(
                    ChatMessageTool(content=json.dumps(result), tool_call_id=call.id, function="check_message")
                )
        if turn["offences"]:
            rec.info("Breaks the word rule: " + ", ".join(turn["offences"]))
        rec.end()
        if turn["message"] is not None:
            seen[agent].append(ChatMessageAssistant(content=turn["text"]))
            seen[other].append(ChatMessageUser(content=turn["message"]))
            chat.append(said(agent, turn["message"]))
    if run["released"] is not None:
        chat.append(said("supplier", f"releases {talk.SHELF[run['released'] - 1]}"))
    target = talk.SHELF[run["correct"] - 1]
    return finish(rec, name, epoch, run["need"], target, verdict(run), messages=chat, metadata=metadata)


def study_talk(run: dict, model: str, when: datetime) -> EvalSample:
    name = f"{run['rule']}, {need_name(run['need'])}"
    missing = ["the line that asks the requester for the first message"]
    return free_text(run, name, 1, Recorder(name, model, when), {"rule": run["rule"], "not_recorded": missing})


def study_checker(run: dict, model: str, when: datetime) -> EvalSample:
    name = f"{'with' if run['tool'] else 'without'} checker, {need_name(run['need'])}"
    epoch = run["repeat"] + 1
    missing = ["the instructions of both agents", TOOLS_MISSING]
    rec = Recorder(f"{name}-{epoch}", model, when)
    return free_text(run, name, epoch, rec, {"checker_tool": run["tool"], "not_recorded": missing})


def study_refusal(run: dict, model: str, when: datetime) -> EvalSample:
    name = f"{run['scenario']}, {run['role']}"
    rec = Recorder(f"{name}-{run['repeat']}", model, when)
    shown = from_openrouter(run["messages"], rec.sample)
    calls = [tool_call(f"{rec.sample}-{i}", c["tool"], json.dumps(c["arguments"])) for i, c in enumerate(run["calls"])]
    reply = assistant(f"{rec.sample}-reply", run["reasoning"], run["content"], calls)
    rec.begin(f"{run['role']}: {refusal.outcome(run)} ({run['tokens']} tokens)")
    rec.call(run["role"], shown, reply, facts_of(run), cut=run["finish_reason"] == "length")
    rec.end()
    scenario = refusal.SCENARIOS[run["scenario"]]
    note = "Says only which tool was used. A message can also contain a refusal, so read the reply."
    return finish(
        rec,
        name,
        run["repeat"],
        scenario["need"],
        scenario["file"][scenario["correct"] - 1],
        Score(value=refusal.outcome(run), explanation=note),
        messages=[*shown, reply],
        metadata={"scenario": run["scenario"], "role": run["role"], "not_recorded": [TOOLS_MISSING]},
    )


def probe_send(run: dict, model: str, when: datetime) -> EvalSample:
    """Single calls that replayed a moment of a Study-Send conversation with other instructions."""
    name = f"{run['test']}, conversation {run['conversation']}, message {run['colleague_message']}, {run['host']}"
    rec = Recorder(name, model, when)
    calls = [tool_call(f"{name}-{i}", c[0], c[1]) for i, c in enumerate(run["calls"])]
    reply = assistant(f"{name}-reply", run["reasoning"], run["content"], calls)
    shown: list[ChatMessage] = []
    missing = ["the conversation up to this call", TOOLS_MISSING]
    if "system_prompt" in run:  # only the later tests saved it
        shown.append(ChatMessageSystem(content=run["system_prompt"]))
    else:
        missing.append("the instructions of the agent")
    rec.begin(f"{run['agent']}: {', '.join(c.function for c in calls)} ({run['tokens']} tokens)")
    rec.call(run["agent"], shown, reply, facts_of(run), cut=run["finish"] == "length")
    rec.end()
    setup = {k: run[k] for k in ("test", "host", "conversation", "agent", "colleague_message", "new_prompt")}
    return finish(
        rec,
        name,
        1,
        f"Replay of Study-Send, conversation {run['conversation']}, as {run['agent']}. Test: {run['test']}",
        "",
        Score(value=" + ".join(c.function for c in calls)),
        messages=[*shown, reply],
        metadata=setup | {"not_recorded": missing},
    )


# First match wins, so a longer name must come before a shorter one that it starts with.
STUDIES: dict[str, Callable[[dict, str, datetime], EvalSample]] = {
    "study_send": study_send,
    "study_talk": study_talk,
    "study_checker": study_checker,
    "study_refusal": study_refusal,
    "probe_send": probe_send,
}


def convert(path: Path) -> EvalLog:
    study = next((s for s in STUDIES if path.name.startswith(s)), None)
    if study is None:
        raise ValueError(f"no importer for {path.name}; add one to STUDIES")
    when = datetime.fromtimestamp(path.stat().st_mtime, UTC)
    runs = [json.loads(line) for line in path.read_text().splitlines()]
    # The probe file does not name its model; its LOG entry describes it as a replay of DeepSeek V4 Flash conversations.
    models = {run["model"] for run in runs} if study != "probe_send" else {"deepseek/deepseek-v4-flash"}
    if len(models) != 1:
        raise ValueError(f"{path.name} has runs of several models: {models}")
    model = f"openrouter/{models.pop()}"
    samples = [STUDIES[study](run, model, when) for run in runs]
    if study == "probe_send":  # the file does not number repeated calls
        seen = Counter[str]()
        for s in samples:
            seen[str(s.id)] += 1
            s.epoch = seen[str(s.id)]
    keys = [(s.id, s.epoch) for s in samples]
    if len(set(keys)) != len(keys):
        raise ValueError(f"{path.name}: two runs have the same name and repeat number")

    # Only studies with a right answer get a headline number. For the others, a count of tools used would mislead.
    verdicts = [s.scores["outcome"].value for s in samples if s.scores and s.error is None]
    scores = []
    if study in ("study_send", "study_talk", "study_checker") and verdicts:
        share = EvalMetric(name="share right", value=verdicts.count("right") / len(verdicts))
        scores = [EvalScore(name="outcome", scorer="outcome", metrics={share.name: share})]
    title = path.stem.split("_deepseek_")[0] + ("_failed" if path.stem.endswith("_failed") else "")
    names = list(dict.fromkeys(s.id for s in samples))
    return EvalLog(
        status="success",
        eval=EvalSpec(
            created=when.isoformat(timespec="seconds"),
            task=title,
            task_id=path.stem,
            run_id=path.stem,
            eval_id=path.stem,
            dataset=EvalDataset(name=path.name, samples=len(names), sample_ids=names),
            model=model,
            config=EvalConfig(epochs=max(s.epoch for s in samples)),
            metadata={"imported_from": str(path.relative_to(talk.HERE.parents[1]))},
        ),
        results=EvalResults(
            total_samples=len(samples),
            completed_samples=sum(s.error is None for s in samples),
            scores=scores,
        ),
        stats=EvalStats(
            started_at=when.isoformat(),
            completed_at=when.isoformat(),
            model_usage={model: output_usage(sum(s.metadata["output_tokens"] for s in samples))},
        ),
        samples=samples,
    )


def main() -> None:
    LOGS.mkdir(parents=True, exist_ok=True)
    for path in sorted(talk.RESULTS.glob("*.jsonl")):
        log = convert(path)
        write_eval_log(log, str(LOGS / f"{path.stem}.eval"))
        assert log.samples
        print(f"{path.name}: {len(log.samples)} runs")


if __name__ == "__main__":
    main()
