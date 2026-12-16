"""One streamed model call through OpenRouter. While it runs, `live` shows what has arrived so far."""

import time
from dataclasses import dataclass, field
from typing import Any

from openai import AsyncOpenAI
from pidgin.study_talk import read_key

MAX_TOKENS = 16000  # per call, including the thinking


@dataclass
class Live:
    agent: str
    started: float = field(default_factory=time.time)
    thinking: str = ""
    text: str = ""
    draft: str = ""  # arguments of tool calls, as raw JSON


@dataclass
class Reply:
    text: str
    thinking: str
    calls: list[dict]  # tool calls: id, name, arguments (JSON text)
    cut_off: bool
    tokens: int
    cost: float
    host: str
    seconds: float

    def for_history(self) -> dict:
        """Keeps the thinking: in Pidgin's Study-Send, agents without it tried rejected words again."""
        message: dict[str, Any] = {"role": "assistant", "content": self.text}
        if self.thinking:
            message["reasoning"] = self.thinking
        if self.calls:
            message["tool_calls"] = [
                {"id": c["id"], "type": "function", "function": {"name": c["name"], "arguments": c["arguments"]}}
                for c in self.calls
            ]
        return message


def make_client() -> AsyncOpenAI:
    return AsyncOpenAI(base_url="https://openrouter.ai/api/v1", api_key=read_key(), timeout=900)


async def call_model(client: AsyncOpenAI, model: str, messages: list[dict], tools: list[dict], live: Live) -> Reply:
    request: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "max_tokens": MAX_TOKENS,
        "stream": True,
        "extra_body": {
            "usage": {"include": True},
            "reasoning": {"enabled": True},  # without this, one host ran the model without thinking
            "provider": {"sort": "price", "require_parameters": True},
        },
    }
    if tools:
        request["tools"] = tools
    calls: dict[int, dict] = {}
    finish = usage = host = None
    async with await client.chat.completions.create(**request) as stream:
        async for chunk in stream:
            extra = chunk.model_extra or {}
            if extra.get("error"):
                raise RuntimeError(f"API error: {extra['error']}")
            host = extra.get("provider") or host
            usage = chunk.usage or usage
            for choice in chunk.choices:
                finish = choice.finish_reason or finish
                live.thinking += (choice.delta.model_extra or {}).get("reasoning") or ""
                live.text += choice.delta.content or ""
                for part in choice.delta.tool_calls or []:
                    call = calls.setdefault(part.index, {"id": "", "name": "", "arguments": ""})
                    call["id"] = part.id or call["id"]
                    if part.function:
                        call["name"] = part.function.name or call["name"]
                        call["arguments"] += part.function.arguments or ""
                        live.draft += part.function.arguments or ""
    if usage is None or finish is None:
        raise RuntimeError(f"the stream ended early (finish reason {finish}, usage {usage})")
    if finish not in ("stop", "tool_calls", "length"):
        raise RuntimeError(f"unexpected end of the reply: {finish}")
    cost = (usage.model_extra or {})["cost"]
    return Reply(
        text=live.text,
        thinking=live.thinking,
        calls=[{k: c[k] for k in ("id", "name", "arguments")} for _, c in sorted(calls.items())],
        # One host reported a reply that was cut off at the limit as complete, so the finish reason is not enough.
        cut_off=finish == "length" or usage.completion_tokens >= MAX_TOKENS,
        tokens=usage.completion_tokens,
        cost=cost,
        host=host or "unknown host",
        seconds=time.time() - live.started,
    )
