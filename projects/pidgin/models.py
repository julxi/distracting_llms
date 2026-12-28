"""The project's one list of models: a label for reports and a capability score for each OpenRouter model name.

Report scripts (summing_by_model.py, target_by_model.py) take from it the models they have runs for, with
`models_in(runs)`. A run of a model that is not listed here stops the script, so a new model gets its line here
before any report can count it. The study scripts keep their own lists, which say which models a study runs by default.

Score: intelligence index of Artificial Analysis, as given in OpenRouter's public model list
(https://openrouter.ai/api/v1/models) on 26-12-17. None: the list gave no score for this model. A model added later
needs a score from the same source, with its date if it is not 26-12-17.
"""

from collections.abc import Iterable

# Weakest first, models without a score last; reports keep this order.
MODELS: dict[str, tuple[str, int | None]] = {
    "openai/gpt-oss-120b": ("gpt-oss-120b", 4),
    "nvidia/nemotron-3.5-lightning": ("Nemotron 3.5 Lightning", 6),
    "anthropic/claude-haiku-4.5": ("Claude Haiku 4.5", 7),
    "nvidia/nemotron-3-ultra-550b-a55b": ("Nemotron 3 Ultra", 12),
    "nvidia/nemotron-3.5-super-vl": ("Nemotron 3.5 Super VL", 14),
    "minimax/minimax-m3": ("MiniMax M3", 19),
    "thinkingmachines/inkling-2-mini": ("Inkling 2 Mini", 20),
    "deepseek/deepseek-v4-pro": ("DeepSeek V4 Pro", 21),
    "deepseek/deepseek-v4-pro-0813": ("DeepSeek V4 Pro-0813", 23),
    "tencent/hy4-flash": ("Hy4 Flash", 24),
    "openai/gpt-5.6-luna": ("GPT-5.6 Luna", 24),
    "qwen/qwen4-35b-a3b": ("Qwen4 35B", 25),
    "z-ai/glm-5.3-flash": ("GLM 5.3 Flash", 28),
    "deepseek/deepseek-v4.1-flash-1017": ("DeepSeek V4.1 Flash-1017", 32),
    "anthropic/claude-haiku-5.5": ("Claude Haiku 5.5", 37),
    "deepseek/deepseek-v4.1-flash-1214": ("DeepSeek V4.1 Flash-1214", 41),
    "openai/gpt-6.1-terra": ("GPT-6.1 Terra", 51),
    "deepseek/deepseek-v4-flash": ("DeepSeek V4 Flash", None),
    "deepseek/deepseek-v4-flash-0731": ("DeepSeek V4 Flash-0731", None),
    "deepseek/deepseek-v4.1-flash": ("DeepSeek V4.1 Flash", None),
}


def models_in(runs: Iterable[dict]) -> dict[str, tuple[str, int | None]]:
    """The entries of MODELS that have at least one run, in the order of MODELS. Raises for a model not in MODELS."""
    present = {r["model"] for r in runs}
    unknown = present - set(MODELS)
    if unknown:
        raise ValueError(f"models without a label and score in pidgin/models.py: {sorted(unknown)}")
    return {m: entry for m, entry in MODELS.items() if m in present}
