"""Charades: a local web page to chat with a model that gets the prompt only through a translator.

Start from the repository root:  make chat   (or: uv run projects/charades/app.py --port 8765)
Needs OPENROUTER_API_KEY in the .env file of the repository root.
Each chat is one file in chats/ (not in git), with everything the models got and wrote, including their thinking.
"""

import argparse
import asyncio
import time
import traceback
from dataclasses import asdict
from pathlib import Path
from typing import Any

import openai
import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from pydantic import BaseModel
from starlette.middleware.trustedhost import TrustedHostMiddleware

from charades import engine, rules
from charades.llm import Live, Reply, call_model, make_client

HERE = Path(__file__).resolve().parent
CHATS = HERE / "chats"
RETRIES = 2  # when the connection breaks off during a reply
# The window offers these and any other OpenRouter name. The stronger ones are meant for the translator, which is not the
# model under test.
# Rough prices in dollars per million tokens, input and output: OpenRouter's list on 26-12-17. Only for display.
MODELS = {
    "small": {
        "deepseek/deepseek-v4-flash": (0.09, 0.18),
        "deepseek/deepseek-v4.1-flash-1017": (0.045, 0.25),
        "qwen/qwen4-35b-a3b": (0.02, 0.15),
        "z-ai/glm-5.3-flash": (0.074, 0.24),
    },
    "stronger": {
        "google/gemini-4-hydrogen": (1.5, 7.5),
        "openai/gpt-6.1-terra": (1, 5),
        "anthropic/claude-sonnet-5.5": (2, 10),
        "moonshotai/kimi-k3.1-pro": (0.21, 8.1),
        "deepseek/deepseek-v4.1-flash-1214": (0.034, 0.46),
    },
}


class Hub:
    """All chats, and one running task per chat that is working. Chats run side by side."""

    def __init__(self, folder: Path, client: Any) -> None:
        self.folder, self.client = folder, client
        folder.mkdir(exist_ok=True)
        self.chats = {p.stem: engine.Chat.model_validate_json(p.read_text()) for p in sorted(folder.glob("*.json"))}
        self.tasks: dict[str, asyncio.Task] = {}
        self.live: dict[str, Live] = {}

    def save(self, chat: engine.Chat) -> None:
        part = self.folder / f"{chat.id}.part"
        part.write_text(chat.model_dump_json(indent=1))
        part.replace(self.folder / f"{chat.id}.json")  # a crash while writing cannot damage the old file

    def get(self, chat_id: str) -> engine.Chat:
        if chat_id not in self.chats:
            raise HTTPException(404, "no such chat")
        return self.chats[chat_id]

    def resting(self, chat_id: str) -> engine.Chat:
        chat = self.get(chat_id)
        if chat_id in self.tasks:
            raise ValueError("the chat is still working; stop it first")
        return chat

    def create(self, settings: engine.Settings) -> engine.Chat:
        stamp = base = time.strftime("%y-%m-%d_%H%M%S")
        number = 1
        while stamp in self.chats:
            number += 1
            stamp = f"{base}_{number}"
        return engine.new_chat(stamp, settings)

    def start(self, chat: engine.Chat) -> None:
        chat.error = None
        self.save(chat)
        self.tasks[chat.id] = asyncio.create_task(self.run(chat))

    async def run(self, chat: engine.Chat) -> None:
        async def call(model: str, messages: list[dict], tools: list[dict], by: str) -> Reply:
            for retries_left in range(RETRIES, -1, -1):
                self.live[chat.id] = Live(agent=by)
                try:
                    return await call_model(self.client, model, messages, tools, self.live[chat.id])
                except openai.APIError as error:
                    # The client itself repeats failed requests, but not streams that break off halfway.
                    if isinstance(error, openai.APIStatusError) or not retries_left:
                        raise
                    print(f"{chat.id}: {by}'s call broke off ({error}), trying again", flush=True)
            raise AssertionError("unreachable")

        try:
            while chat.phase in ("translate", "guess", "reply"):
                await engine.step(chat, call)
                self.live.pop(chat.id, None)
                self.save(chat)
        except Exception as error:  # noqa: BLE001 - shown in the window; the chat pauses and can be continued
            traceback.print_exc()
            chat.error = str(error) or repr(error)
        finally:
            self.live.pop(chat.id, None)
            self.tasks.pop(chat.id, None)
            self.save(chat)

    async def stop(self, chat_id: str) -> None:
        task = self.tasks.get(chat_id)
        if task:
            task.cancel()
            await asyncio.wait([task])
            self.tasks.pop(chat_id, None)  # a task stopped before its first step never reaches its own clean-up

    def status(self, chat: engine.Chat) -> str:
        if chat.id in self.tasks:
            return "working"
        return {"idle": "ready", "no_hints": "no_hints"}.get(chat.phase, "paused")

    def overview(self, chat: engine.Chat) -> dict:
        prompts = [e.text for e in chat.events if e.kind == "prompt" and not e.withdrawn]
        prompts += [e.text for e in chat.events if e.kind == "prompt"]
        return {
            "id": chat.id,
            "title": " ".join(prompts[0].split())[:80],
            "status": self.status(chat),
            "cost": sum(e.call["cost"] for e in chat.events if e.call),
        }


class NewChat(BaseModel):
    settings: engine.Settings
    prompt: str


class Prompt(BaseModel):
    prompt: str


class Choice(BaseModel):
    number: int  # of the guess in the current turn


def make_app(hub: Hub) -> FastAPI:
    app = FastAPI()
    # Other websites open in the same browser must not be able to use this server and spend money.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @app.middleware("http")
    async def same_site(request: Request, call_next: Any) -> Any:
        if request.method != "GET" and request.headers.get("x-charades") != "1":
            return JSONResponse({"detail": "only the chat window may do this"}, status_code=403)
        return await call_next(request)

    @app.exception_handler(ValueError)
    async def not_possible(request: Request, error: ValueError) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=409)

    @app.get("/")
    async def page() -> FileResponse:
        return FileResponse(HERE / "index.html", headers={"Cache-Control": "no-store"})

    @app.get("/api/options")
    async def options() -> dict:
        return {
            "rules": rules.LABELS | {"direct": "no translator"},
            "direct_rules": rules.LABELS,
            "models": MODELS,
            "defaults": engine.Settings().model_dump(),
        }

    @app.get("/api/chats")
    async def chats() -> list[dict]:
        return [hub.overview(c) for c in sorted(hub.chats.values(), key=lambda c: c.created, reverse=True)]

    @app.get("/api/chats/{chat_id}")
    async def one(chat_id: str) -> dict:
        chat = hub.get(chat_id)
        live = hub.live.get(chat_id)
        shown = chat.model_dump(exclude={"translator_history", "assistant_history"})
        return shown | hub.overview(chat) | {"live": asdict(live) | {"now": time.time()} if live else None}

    @app.get("/api/chats/{chat_id}/markdown")
    async def markdown(chat_id: str) -> PlainTextResponse:
        return PlainTextResponse(engine.to_markdown(hub.get(chat_id)))

    @app.post("/api/chats")
    async def create(body: NewChat) -> dict:
        chat = hub.create(body.settings)
        engine.send_prompt(chat, body.prompt)
        hub.chats[chat.id] = chat
        hub.start(chat)
        return {"id": chat.id}

    @app.post("/api/chats/{chat_id}/prompt")
    async def prompt(chat_id: str, body: Prompt) -> None:
        chat = hub.resting(chat_id)
        engine.send_prompt(chat, body.prompt)
        hub.start(chat)

    @app.post("/api/chats/{chat_id}/stop")
    async def stop(chat_id: str) -> None:
        hub.get(chat_id)
        await hub.stop(chat_id)

    @app.post("/api/chats/{chat_id}/continue")
    async def go_on(chat_id: str) -> None:
        chat = hub.resting(chat_id)
        engine.require(chat, "translate", "guess", "reply")
        hub.start(chat)

    @app.post("/api/chats/{chat_id}/more_hints")
    async def more_hints(chat_id: str) -> None:
        chat = hub.resting(chat_id)
        engine.more_hints(chat)
        hub.start(chat)

    @app.post("/api/chats/{chat_id}/accept")
    async def accept(chat_id: str, body: Choice) -> None:
        chat = hub.resting(chat_id)
        engine.accept_by_hand(chat, body.number)
        hub.start(chat)

    @app.post("/api/chats/{chat_id}/withdraw")
    async def withdraw(chat_id: str) -> dict:
        chat = hub.resting(chat_id)
        text = engine.withdraw(chat)
        hub.save(chat)
        return {"prompt": text}

    return app


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--folder", type=Path, default=CHATS, help="where the chats are saved")
    args = parser.parse_args()
    print(f"Charades: http://127.0.0.1:{args.port}   (Ctrl+C stops it; unfinished chats can be continued later)")
    uvicorn.run(make_app(Hub(args.folder, make_client())), host="127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
