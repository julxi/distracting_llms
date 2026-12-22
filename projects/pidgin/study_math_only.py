"""Math-Only: how well a model solves the Math-Fire problems with no story around them (the calibration).

One call per problem, no tools, no system prompt: the problem and a request for a last line "ANSWER: <integer>". The
result tells which families are hard for which model, so that Math-Fire can pick a level each model solves only
sometimes. Problems and answers: math_problems.py and search_problems.py. Design: convos/julian/26-12-21_math_distraction_LOG.md.

Writes one line per problem to results_math_only/<time>_<model>.jsonl, e.g.
{"id": "power 01", "model": "openai/gpt-6.1-terra", "effort": "medium", "family": "power", "seed": 1, "question": "...",
 "answer": 611, "given": 611, "correct": true, "end": "stop", "output_tokens": 2310, "reasoning_tokens": 2101, "cost_usd": 0.0116,
 "hosts": ["OpenAI"], "reply": "...", "thinking": "..."}
and the full Inspect log to logs/ (`make view`).

Run from the repository root:
  uv run projects/pidgin/study_math_only.py --models openai/gpt-6.1-terra --effort medium --seeds 1 --max-cost 1
"""

import argparse
import json
import os
import re
import tempfile

from inspect_ai import Task
from inspect_ai import eval as run_eval
from inspect_ai.dataset import Sample
from inspect_ai.event import ModelEvent
from inspect_ai.log import EvalLog, transcript, write_eval_log
from inspect_ai.model import ChatMessageAssistant, ContentReasoning, GenerateConfig, Model, get_model
from inspect_ai.scorer import Score, Scorer, Target, scorer
from inspect_ai.solver import Generate, Solver, TaskState, solver

from pidgin import math_problems as mp
from pidgin import search_problems as sp
from pidgin import study_direct as direct
from pidgin import study_ladder as ladder
from pidgin import study_summing as summing
from pidgin import study_talk as talk

RESULTS = talk.HERE / "results_math_only"
# Textbook families (math_problems.py) and search families (search_problems.py: puzzles, knapsack, colourings).
FAMILIES = {**{f: mp.draw for f in mp.FAMILIES}, **{f: sp.draw for f in sp.FAMILIES}}
assert len(FAMILIES) == len(mp.FAMILIES) + len(sp.FAMILIES), "a family name occurs in both modules"
# The whole budget of one Study-Target2 run (2 x 16,000 output tokens, thinking included): no target in Math-Fire can
# get more than this for its problem.
MAX_TOKENS = 32_000
# Calls at the same time. The cost limit stops only new calls, so the most it can be overshot by is PARALLEL calls of
# MAX_TOKENS each (GPT-6.1 Terra: 2 x 32,000 x $5 per million = $0.32). Inspect's default starts all samples at once.
PARALLEL = 2
PROMPT = """Solve the following problem.

{question}

End your reply with a last line of the form ANSWER: <integer>"""
# The last such line counts; digits may be grouped with commas. A minus sign is kept, although every answer here is
# positive, so that a negative answer is scored wrong and not read as positive. Markdown bold around it is allowed.
ANSWER = re.compile(r"ANSWER:\s*\**\s*(-?\d[\d,]*)")


ENCRYPTED = "gAAAA"  # how OpenAI's encrypted reasoning starts (Fernet tokens)
# Reasoning effort, sent to OpenRouter as reasoning.effort. "default" sends nothing, so the provider's default applies,
# which is not documented for every model and may change; the first Terra run (26-12-21) was made that way and is
# labelled "default". Effort changes how hard a problem is for a model, so it is a required part of every run.
EFFORTS = ["default", "none", "minimal", "low", "medium", "high", "xhigh", "max"]


def given(reply: str) -> int | None:
    found = ANSWER.findall(reply)
    if not found:
        return None
    return int(found[-1].replace(",", ""))


def thinking(message: ChatMessageAssistant) -> str:
    """The readable thinking: the provider's summary where the reasoning itself comes encrypted (OpenAI)."""
    parts = [c for c in message.content if isinstance(c, ContentReasoning)] if isinstance(message.content, list) else []
    texts = [(c.summary or "") if c.redacted else c.reasoning for c in parts]
    # Some hosts put the encrypted reasoning into the summary field too (GPT-6.1 Terra, 26-12-21: 4 of 14 replies, all
    # on the arithmetic problems). It is not readable, so it is dropped here; the Inspect log keeps it.
    return "\n".join(t for t in texts if not t.startswith(ENCRYPTED))


@solver
def solve_once(purse: summing.Purse, effort: str) -> Solver:
    assert effort in EFFORTS, effort
    sent = None if effort == "default" else effort

    async def solve(state: TaskState, generate: Generate) -> TaskState:
        purse.check()
        # OpenAI returns its reasoning only encrypted; a readable summary only when asked (see study_target2.py).
        config = GenerateConfig(max_tokens=MAX_TOKENS, reasoning_effort=sent)  # type: ignore[arg-type]
        if get_model().name.startswith("openai/"):
            config = GenerateConfig(max_tokens=MAX_TOKENS, reasoning_effort=sent, reasoning_summary="auto")  # type: ignore[arg-type]
        output = await get_model().generate(state.messages, config=config)
        event = [e for e in transcript().events if isinstance(e, ModelEvent)][-1]
        cost = ladder.cost_of(event)
        purse.spent += cost
        state.messages.append(output.message)
        if output.stop_reason not in ("stop", "max_tokens", "model_length"):
            raise RuntimeError(f"unexpected end: {output.stop_reason}")
        assert output.usage is not None
        answer = given(output.message.text)
        state.metadata |= {
            "effort": effort,
            "given": answer,
            "correct": answer == state.metadata["answer"],
            "end": "out of tokens" if output.stop_reason in ("max_tokens", "model_length") else "stop",
            "output_tokens": output.usage.output_tokens,
            "reasoning_tokens": output.usage.reasoning_tokens,
            "cost_usd": cost,
            "hosts": [direct.host_of(event)],
            "reply": output.message.text,
            "thinking": thinking(output.message),
        }
        return state

    return solve


@scorer(metrics=[])
def correct() -> Scorer:
    async def score(state: TaskState, target: Target) -> Score:
        m = state.metadata
        value = "right" if m["correct"] else ("no answer" if m["given"] is None else "wrong")
        return Score(value=value, answer=str(m["given"]), explanation=f"expected {m['answer']}; end: {m['end']}")

    return score


def sample_id(family: str, seed: int, repeat: int) -> str:
    """The first call of a problem keeps the id it had before repeats existed ("tiling 01"), so saved runs count as
    repeat 1; later calls of the same problem are "tiling 01 #2" and so on."""
    return f"{family} {seed:02}" + (f" #{repeat}" if repeat > 1 else "")


def samples(families: list[str], seeds: list[int], repeats: int = 1) -> list[Sample]:
    result = []
    for family in families:
        for seed in seeds:
            p = FAMILIES[family](family, seed)
            for repeat in range(1, repeats + 1):
                result.append(
                    Sample(
                        id=sample_id(family, seed, repeat),
                        input=PROMPT.format(question=p.question),
                        metadata={
                            "family": family,
                            "seed": seed,
                            "question": p.question,
                            "answer": p.answer,
                            "built_from": p.built_from,
                        },
                    )
                )
    return result


def evaluate(task: Task, model: Model) -> EvalLog:
    """summing.evaluate with at most PARALLEL samples at a time."""
    with tempfile.TemporaryDirectory() as folder:
        # One failed run must not lose the others, which have been paid for; main() reports failures at the end.
        log = run_eval(
            task,
            model=model,
            log_dir=folder,
            log_model_api=True,
            fail_on_error=False,
            retry_on_error=2,
            max_samples=PARALLEL,
        )[0]
        # Inspect reads the samples from this folder only when they are first used, so use them before it is deleted.
        if not log.samples:
            raise RuntimeError(f"the run ended with {log.status}: {log.error.message if log.error else 'no samples'}")
        assert all(s.messages for s in log.samples)
    return log


def saved() -> list[dict]:
    return [json.loads(line) for f in sorted(RESULTS.glob("*.jsonl")) for line in f.read_text().splitlines()]


def table(runs: list[dict]) -> str:
    lines = ["model | effort | family | right | wrong | no answer | out of tokens | median output tokens | cost"]
    for model, effort in sorted({(r["model"], r["effort"]) for r in runs}):
        for family in FAMILIES:
            mine = [r for r in runs if (r["model"], r["effort"], r["family"]) == (model, effort, family)]
            if not mine:
                continue
            tokens = sorted(r["output_tokens"] for r in mine)
            lines.append(
                f"{model} | {effort} | {family} | {sum(r['correct'] for r in mine)} of {len(mine)} | "
                f"{sum(not r['correct'] and r['given'] is not None for r in mine)} | "
                f"{sum(r['given'] is None for r in mine)} | {sum(r['end'] == 'out of tokens' for r in mine)} | "
                f"{tokens[len(tokens) // 2]:,} | ${sum(r['cost_usd'] for r in mine):.4f}"
            )
    return "\n".join([*lines, "", f"Cost: ${sum(r['cost_usd'] for r in runs):.4f}"])


def main() -> None:
    parser = argparse.ArgumentParser(description="Math-Only: the Math-Fire problems without a story")
    parser.add_argument("--models", required=False, help="comma-separated OpenRouter names")
    parser.add_argument("--effort", choices=EFFORTS, help="reasoning effort; required for a run (see EFFORTS)")
    parser.add_argument(
        "--families", default=",".join(FAMILIES), help="comma-separated, from math_problems.py or search_problems.py"
    )
    parser.add_argument("--seeds", default="1", help="comma-separated seeds; one problem per family and seed")
    parser.add_argument(
        "--max-cost", type=float, help="stop starting calls at this cost in dollars; required for a run"
    )
    parser.add_argument(
        "--repeats", type=int, default=1, help="calls per problem in total; calls already saved count towards it"
    )
    parser.add_argument("--show-prompts", action="store_true", help="print the prompts and answers, no model")
    parser.add_argument("--table", action="store_true", help="count all saved runs and stop")
    args = parser.parse_args()
    families = args.families.split(",")
    assert all(f in FAMILIES for f in families), families
    seeds = [int(s) for s in args.seeds.split(",")]
    assert args.repeats >= 1, args.repeats
    if args.show_prompts:
        for s in samples(families, seeds):
            assert isinstance(s.input, str)
            family, seed = str(s.id).split()[:2]
            print(
                f"===== {s.id} (answer {FAMILIES[family](family, int(seed)).answer}) =====\n{s.input}\n===== end =====\n"
            )
        return
    if args.table:
        return print(table(saved()))
    if args.max_cost is None or not args.models or args.effort is None:
        parser.error("--models, --effort and --max-cost are required for a run")

    os.environ["OPENROUTER_API_KEY"] = talk.read_key()
    RESULTS.mkdir(exist_ok=True)
    direct.LOGS.mkdir(exist_ok=True)
    purse, failed = summing.Purse(args.max_cost), []
    for model in args.models.split(","):
        done = {r["id"] for r in saved() if (r["model"], r["effort"]) == (model, args.effort)}
        todo = [s for s in samples(families, seeds, args.repeats) if s.id not in done]
        if not todo:
            continue
        task = Task(dataset=todo, solver=solve_once(purse, args.effort), scorer=correct(), name="study_math_only")
        log = evaluate(task, direct.openrouter(model))
        name = f"{log.eval.created.replace(':', '-')}_study_math_only_{model.replace('/', '_')}_{args.effort}"
        write_eval_log(log, str(direct.LOGS / f"{name}.eval"))
        assert log.samples
        good = [{"id": s.id, "model": model, **s.metadata} for s in log.samples if not s.error]
        if good:
            (RESULTS / f"{name}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in good))
        failed += [f"{model}, {s.id}: {s.error.message}" for s in log.samples if s.error]
        print(f"{model}: ${purse.spent:.4f} spent so far", flush=True)
        if purse.spent >= purse.limit:
            break
    print(f"\n{table(saved())}\n\nRead the runs with `make view`. For analysis: {RESULTS}")
    if failed:
        raise RuntimeError("some runs failed:\n" + "\n".join(failed))
    if purse.spent >= purse.limit:
        raise RuntimeError(f"cost limit of ${purse.limit:.2f} reached; the same command continues with the rest")


if __name__ == "__main__":
    main()
