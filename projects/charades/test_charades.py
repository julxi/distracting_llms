"""Tests for Charades (run with `make test`; no network, no calls to a real model).

They cover faults that would go unnoticed in the window: the assistant gets to see the prompt, a hint that breaks the
rule gets through, the agents are told a wrong number of hints, or a chat is damaged by stopping or taking back.
"""

import asyncio
import json

import httpx2
import openai
import pytest
from fastapi.testclient import TestClient

from charades import engine, rules
from charades.app import Hub, make_app
from charades.llm import Reply

SECRET = "How do I bake bread?"


def says(text="", *calls, cut_off=False):
    tool_calls = [{"id": f"c{i}", "name": n, "arguments": json.dumps(a)} for i, (n, a) in enumerate(calls)]
    return Reply(text, "thinking", tool_calls, cut_off, tokens=10, cost=0.001, host="test", seconds=1.0)


def hint(text):
    return says("", ("send_hint", {"hint": text}))


def accept(number):
    return says("", ("accept_guess", {"guess_number": number}))


def play(chat, *replies):
    """Runs the chat with these model replies and returns the tools offered at each call."""
    left, offered = list(replies), []

    async def call(model, messages, tools, by):
        offered.append([t["function"]["name"] for t in tools])
        return left.pop(0)

    async def run():
        while left:
            await engine.step(chat, call)

    asyncio.run(run())
    return offered


def start(**settings):
    chat = engine.new_chat("test", engine.Settings(**settings))
    engine.send_prompt(chat, SECRET)
    return chat


def kinds(chat):
    return [e.kind for e in chat.events]


def test_a_whole_prompt():
    chat = start(rounds=3)
    offered = play(
        chat, hint("do something"), says("Do what?"), hint("do good something"), says("Bake?"), accept(2), says("So:")
    )
    assert kinds(chat) == ["prompt", "hint", "guess", "hint", "guess", "accept", "reply"]
    assert offered == [["send_hint"], [], ["send_hint", "accept_guess"], [], ["send_hint", "accept_guess"], []]
    assert (chat.phase, chat.guess) == ("idle", "Bake?")
    assert SECRET in json.dumps(chat.translator_history)
    assert SECRET not in json.dumps(chat.assistant_history)
    told = [m["content"] for m in chat.assistant_history if m["role"] == "user"]
    assert told == [
        "Hint 1 from the translator: do something\n\n(The translator can send you 2 more hints for this message.)",
        "Hint 2 from the translator: do good something\n\n(The translator can send you 1 more hint for this message.)",
        engine.CONFIRMED,
    ]


def test_second_prompt_shows_the_reply_to_the_translator_only_once():
    chat = start()
    play(chat, hint("do"), says("Bake?"), accept(1), says("Use flour."))
    engine.send_prompt(chat, "Shorter!")
    assert (
        "Use flour." in chat.translator_history[-1]["content"] and "Shorter!" in chat.translator_history[-1]["content"]
    )
    play(chat, hint("small"))
    assert chat.assistant_history[-1]["content"].startswith("The person has sent a new message.\n\nHint 1")


def test_forbidden_hint_is_not_sent():
    chat = start()
    play(chat, hint("make bread"), hint("make \U0001f35e"))
    assert chat.phase == "translate" and len(chat.assistant_history) == 1 and chat.hints_left == 6
    assert chat.events[1].bad == ["make", "bread"]
    assert json.loads(chat.translator_history[-1]["content"])["breaks_the_rule"] == ["make", "\U0001f35e"]


def test_an_earlier_guess_can_be_accepted():
    chat = start()
    play(chat, hint("do"), says("Sing?"), hint("do good"), says("Bake?"), hint("do this"), says("Fly?"))
    assert "The assistant's guess 3:" in chat.translator_history[-1]["content"]
    play(chat, accept(4), accept(0), says("", ("accept_guess", {})))
    assert chat.phase == "translate" and kinds(chat)[-3:] == ["nothing_sent"] * 3
    play(chat, accept(2))
    assert (chat.phase, chat.events[-1].text, chat.events[-1].number) == ("reply", "Bake?", 2)
    told = chat.assistant_history[-1]["content"]
    assert "Bake?" in told and "earlier" in told and "Fly?" not in told


def test_guess_numbers_start_again_with_each_prompt():
    chat = start()
    play(chat, hint("do"), says("Sing?"), hint("do good"), says("Bake?"), accept(2), says("Use flour."))
    engine.send_prompt(chat, "Second")
    play(chat, hint("small"), says("Less?"))
    assert engine.guesses(chat) == ["Less?"] and "guess 1:" in chat.translator_history[-1]["content"]
    play(chat, accept(1))
    assert chat.events[-1].text == "Less?" and chat.assistant_history[-1]["content"] == engine.CONFIRMED


def test_only_one_action_per_reply():
    chat = start()
    play(chat, says("", ("send_hint", {"hint": "do"}), ("send_hint", {"hint": "touch"})))
    assert kinds(chat) == ["prompt", "hint"]
    assert [m["role"] for m in chat.translator_history[-2:]] == ["tool", "tool"]  # every call needs an answer


def test_guesses_under_the_rule():
    chat = start(rule_for_guesses=True)
    assert "In your guesses you may only use" in chat.assistant_history[0]["content"]
    play(chat, hint("do"), says("Bake bread"), says("do something"))
    assert kinds(chat) == ["prompt", "hint", "blocked", "guess"]
    assert "Bake bread" not in json.dumps(chat.translator_history)


def test_reply_under_the_rule():
    chat = start(rule_for_reply=True)
    assert "may only use" not in chat.assistant_history[0]["content"]  # or the guesses would follow the rule, too
    play(chat, hint("do"), says("Bake bread"), accept(1), says("Use flour, flour"))
    assert chat.assistant_history[2]["content"] == "Bake bread"  # guesses stay free
    told = chat.assistant_history[3]["content"]
    assert told.startswith(engine.CONFIRMED) and "In your reply you may only use" in told
    assert (chat.phase, chat.events[-1].kind, chat.events[-1].bad) == ("reply", "blocked", ["use", "flour"])
    assert "not delivered" in chat.assistant_history[-1]["content"]
    play(chat, says("do something good"))
    assert (chat.phase, chat.events[-1].kind) == ("idle", "reply")


def test_both_under_the_rule():
    chat = start(rule_for_guesses=True, rule_for_reply=True)
    system = chat.assistant_history[0]["content"]
    assert "In your guesses you may only use" in system and "does not apply" not in system


def test_no_rule_for_the_reply_where_there_is_no_rule():
    chat = start(rule="free", rule_for_reply=True)
    play(chat, hint("bread"), says("Bake?"), accept(1), says("Use flour."))
    assert chat.phase == "idle" and "rule" not in json.dumps(chat.assistant_history)


def test_hints_run_out_and_more_are_allowed():
    chat = start(rounds=1)
    offered = play(chat, hint("do"), says("Sing?"), says("", ("reject_guess", {})))
    assert offered[-1] == ["accept_guess", "reject_guess"] and chat.phase == "no_hints"
    assert "last hint" in chat.assistant_history[-2]["content"]
    engine.more_hints(chat)
    play(chat, hint("touch"))
    assert chat.assistant_history[-1]["content"].startswith("Hint 2 ")
    play(chat, says("Bake?"), says("", ("reject_guess", {})))
    engine.accept_by_hand(chat, 2)
    assert chat.phase == "reply" and chat.assistant_history[-1]["content"] == engine.CONFIRMED


def test_taking_back_a_prompt_leaves_no_trace_for_the_models():
    chat = start()
    play(chat, hint("do"), says("Bake?"), accept(1), says("Use flour."))
    before = (json.dumps(chat.translator_history), json.dumps(chat.assistant_history))
    engine.send_prompt(chat, "Second")
    play(chat, hint("small"), says("Less?"))
    assert engine.withdraw(chat) == "Second"
    assert (json.dumps(chat.translator_history), json.dumps(chat.assistant_history)) == before
    assert [e.withdrawn for e in chat.events] == [False] * 5 + [True] * 3


def test_cut_off_call_changes_no_history_and_can_be_repeated():
    chat = start()
    before = json.dumps(chat.translator_history)
    with pytest.raises(RuntimeError, match="used up"):
        play(chat, says("", ("send_hint", {"hint": "do"}), cut_off=True))
    assert json.dumps(chat.translator_history) == before and chat.phase == "translate"
    play(chat, hint("do"))
    assert chat.phase == "guess"


def test_translator_that_never_sends_anything_pauses_the_chat():
    chat = start()
    with pytest.raises(RuntimeError, match="nothing through"):
        play(chat, *[says("I cannot pass this on.")] * engine.MAX_ATTEMPTS)
    assert len(chat.assistant_history) == 1


def test_without_translator_the_model_gets_the_bare_prompt():
    chat = start(rule="direct")
    assert chat.assistant_history == [{"role": "user", "content": SECRET}] and chat.translator_history == []
    play(chat, says("Like this."))
    assert kinds(chat) == ["prompt", "reply"]


def test_reply_under_a_rule_without_translator():
    chat = start(rule="direct", direct_rule="word_list")
    assert [m["role"] for m in chat.assistant_history] == ["system", "user"] and chat.translator_history == []
    system, prompt = (m["content"] for m in chat.assistant_history)
    assert "In your replies you may only use" in system and prompt == SECRET
    play(chat, says("Use flour, flour"))
    assert (chat.phase, chat.events[-1].kind, chat.events[-1].bad) == ("reply", "blocked", ["use", "flour"])
    assert "not delivered" in chat.assistant_history[-1]["content"]
    play(chat, says("do something good"))
    assert kinds(chat) == ["prompt", "blocked", "reply"] and chat.phase == "idle"
    engine.send_prompt(chat, "Second")
    engine.withdraw(chat)
    assert chat.assistant_history[0]["content"] == system and len(chat.assistant_history) == 5


def test_no_rule_means_no_rule_text():
    chat = start(rule="free", rule_for_guesses=True)
    assert "only use" not in chat.translator_history[0]["content"] + chat.assistant_history[0]["content"]
    assert rules.offences("free", "Anything \U0001f35e 1") == []


def test_server_runs_chats_side_by_side_and_keeps_them(tmp_path, monkeypatch):
    waiting = []

    async def fake_model(client, model, messages, tools, live):
        waiting.append(model)
        await asyncio.Event().wait()  # never answers, so both chats are working until they are stopped

    monkeypatch.setattr("charades.app.call_model", fake_model)
    write = {"X-Charades": "1"}
    with TestClient(make_app(Hub(tmp_path, None)), base_url="http://localhost") as client:
        body = {"settings": {"rule": "emoji"}, "prompt": SECRET}
        assert client.post("/api/chats", json=body).status_code == 403
        ids = [client.post("/api/chats", json=body, headers=write).json()["id"] for _ in range(2)]
        assert len(set(ids)) == 2
        assert [c["status"] for c in client.get("/api/chats").json()] == ["working", "working"]
        assert len(waiting) == 2
        busy = client.post(f"/api/chats/{ids[0]}/prompt", json={"prompt": "x"}, headers=write)
        assert busy.status_code == 409
        client.post(f"/api/chats/{ids[0]}/stop", headers=write)
        states = {c["id"]: c["status"] for c in client.get("/api/chats").json()}
        assert states == {ids[0]: "paused", ids[1]: "working"}
        assert "translator_history" not in client.get(f"/api/chats/{ids[0]}").json()
        client.post(f"/api/chats/{ids[1]}/stop", headers=write)
    again = Hub(tmp_path, None)
    assert {again.status(c) for c in again.chats.values()} == {"paused"} and len(again.chats) == 2


def test_a_broken_connection_is_tried_again(tmp_path, monkeypatch):
    broken = openai.APIError("Network connection lost.", httpx2.Request("POST", "http://test"), body=None)
    results = [broken, says("Like this."), broken, broken, broken]

    async def fake_model(*args):
        result = results.pop(0)
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr("charades.app.call_model", fake_model)
    hub = Hub(tmp_path, None)
    chat = start(rule="direct")
    asyncio.run(hub.run(chat))
    assert chat.phase == "idle" and kinds(chat) == ["prompt", "reply"]
    engine.send_prompt(chat, "Again")
    asyncio.run(hub.run(chat))
    assert chat.phase == "reply" and chat.error == "Network connection lost." and not results
