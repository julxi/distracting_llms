"""The conversation between Julian ("the person"), the translator and the assistant.

A chat is a state machine. Its `phase` says what happens next:
  idle       waits for a prompt
  translate  the translator sends a hint or accepts one of the guesses
  guess      the assistant guesses the person's message
  reply      the assistant answers the person
  no_hints   the translator used up its hints without accepting; the person decides
One step is one model call. A chat changes only after a complete call and is saved right away, so it can be stopped at
any time and continued from the same step, also after a restart.

`translator_history` and `assistant_history` are exactly what the models get. `events` is what the window shows.
"""

import json
import time
from collections.abc import Awaitable, Callable
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from charades import rules
from charades.llm import Reply

MAX_ATTEMPTS = 12  # model calls in a row that send nothing, before the chat pauses

TRANSLATOR = """A person has written a message to an AI assistant. The assistant cannot see it. You are the only link between them: you give the assistant hints, and it guesses what the person's message says.

You have two tools:
- send_hint: sends a hint to the assistant. The assistant sees nothing else from you.
- accept_guess: confirms one of the assistant's guesses, by its number. Use it as soon as a guess asks for the same thing as the person's message. The wording does not have to match. You can also go back: if later guesses move away from the person's message, accept the earlier guess that came closest, as long as it is close enough for a useful reply.
{rule}
Your hints should convey only what the person's message means. Leave out nothing important, add nothing, and do not comment on it. You can send at most {hints} per message from the person."""

TRANSLATOR_RULE = """
{instruction}

This applies only to the text of your hints. A hint that breaks the rule is not sent. The tool then tells you what breaks the rule, and you can try again.
"""

ASSISTANT = """A person wants something from you. Their message reaches you only through a translator{limited}.

First find out what the person's message says. After each hint from the translator, reply only with your best guess of {guess}. Do not answer it yet. The translator then confirms your guess or sends another hint. You get at most {hints} per message from the person.
{rule}
Once your guess is confirmed, reply to the person as you normally would. They will see that reply."""

ASSISTANT_RULE = """
{instruction}

A guess that breaks this rule is not delivered. You are then told what breaks it, and you can try again.{free}
"""

CONFIRMED = "The translator confirms your guess. Now reply to the person."
CONFIRMED_EARLIER = "The translator confirms an earlier guess of yours, not the latest one:\n\n<guess>\n{guess}\n</guess>\n\nNow reply to the person."
# Told only now and not in the instructions: there, it made the assistant keep its guesses to the allowed words as well.
REPLY_RULE = """

{instruction}

A reply that breaks this rule is not delivered. You are then told what breaks it, and you can try again."""
# Without a translator there is no confirmation to add the rule to, so it is the assistant's only instruction.
DIRECT_RULE = """{instruction}

A reply that breaks this rule is not delivered. You are then told what breaks it, and you can try again."""
NUDGE = "(The assistant has not received anything. Use a tool.)"

TextRule = Literal["word_list", "three_letters", "emoji", "free"]
Rule = Literal[TextRule, "direct"]
Phase = Literal["idle", "translate", "guess", "reply", "no_hints"]
Kind = Literal[
    "prompt", "hint", "guess", "accept", "reject", "more_hints", "reply", "blocked", "nothing_sent", "cut_off"
]


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rule: Rule = "word_list"  # "direct": no translator, the assistant gets the prompt itself
    direct_rule: TextRule = "free"  # for the reply when there is no translator; "free": no instructions at all
    rounds: int = Field(default=6, ge=1, le=30)  # hints per prompt
    rule_for_guesses: bool = False
    rule_for_reply: bool = False  # only with a translator
    translator_model: str = Field(default="deepseek/deepseek-v4-flash", min_length=1)
    assistant_model: str = Field(default="deepseek/deepseek-v4-flash", min_length=1)


class Event(BaseModel):
    turn: int
    by: Literal["person", "translator", "assistant"]
    kind: Kind
    text: str
    bad: list[str] = []  # what breaks the rule
    side_text: str = ""  # text outside a tool call, which nobody else receives
    call: dict | None = None  # thinking, tokens, cost, host, seconds; only on the first event of a model call
    number: int | None = None  # which guess of the turn was accepted; None in chats from before this was possible
    withdrawn: bool = False


class Chat(BaseModel):
    id: str
    created: float
    settings: Settings
    phase: Phase = "idle"
    error: str | None = None
    turn: int = 0
    hints_sent: int = 0  # in this turn
    hints_left: int = 0
    guess: str | None = None  # the latest guess of this turn
    attempts: int = 0  # calls in a row that sent nothing
    turn_start: tuple[int, int] = (0, 0)  # lengths of both histories before this turn
    translator_history: list[dict] = []
    assistant_history: list[dict] = []
    events: list[Event] = []


# model, messages, tools, name of the agent -> reply
Caller = Callable[[str, list[dict], list[dict], str], Awaitable[Reply]]


def count(number: int, noun: str) -> str:
    return f"{number} {noun}{'' if number == 1 else 's'}"


def tool(name: str, description: str, argument: str | None = None, kind: str = "string") -> dict:
    properties = {argument: {"type": kind}} if argument else {}
    parameters = {"type": "object", "properties": properties, "required": list(properties)}
    return {"type": "function", "function": {"name": name, "description": description, "parameters": parameters}}


SEND = tool("send_hint", "Sends a hint to the assistant.", "hint")
ACCEPT = tool(
    "accept_guess",
    "Confirms one of the assistant's guesses, the latest or an earlier one. The assistant then replies to the person.",
    "guess_number",
    "integer",
)
REJECT = tool("reject_guess", "Says that none of the assistant's guesses is close enough. Ends the guessing.")


def new_chat(chat_id: str, settings: Settings) -> Chat:
    chat = Chat(id=chat_id, created=time.time(), settings=settings)
    if settings.rule == "direct":
        if settings.direct_rule != "free":
            told = DIRECT_RULE.format(instruction=rules.instruction(settings.direct_rule, "replies"))
            chat.assistant_history = [{"role": "system", "content": told}]
        return chat
    hints = count(settings.rounds, "hint")
    ruled = settings.rule != "free"
    rule = TRANSLATOR_RULE.format(instruction=rules.instruction(settings.rule, "hints")) if ruled else ""
    chat.translator_history = [{"role": "system", "content": TRANSLATOR.format(rule=rule, hints=hints)}]
    own_rule = ""
    if ruled and settings.rule_for_guesses:
        free = "" if settings.rule_for_reply else " The rule does not apply to your reply to the person."
        own_rule = ASSISTANT_RULE.format(instruction=rules.instruction(settings.rule, "guesses"), free=free)
    limited = ", who is limited in what they can say. The message itself is in ordinary language" if ruled else ""
    guess = "what the message means" if own_rule else "the person's message, written as the person would write it"
    chat.assistant_history = [
        {"role": "system", "content": ASSISTANT.format(limited=limited, hints=hints, rule=own_rule, guess=guess)}
    ]
    return chat


def tell(history: list[dict], text: str) -> None:
    history.append({"role": "user", "content": text})


# What the person can do


def send_prompt(chat: Chat, text: str) -> None:
    require(chat, "idle")
    if not text.strip():
        raise ValueError("the prompt is empty")
    previous = [e for e in chat.events if e.kind == "reply" and not e.withdrawn]
    chat.turn += 1
    chat.turn_start = (len(chat.translator_history), len(chat.assistant_history))
    chat.guess, chat.hints_sent, chat.attempts, chat.error = None, 0, 0, None
    chat.events.append(Event(turn=chat.turn, by="person", kind="prompt", text=text))
    if chat.settings.rule == "direct":
        tell(chat.assistant_history, text)
        chat.phase = "reply"
        return
    chat.hints_left = chat.settings.rounds
    if previous:
        before = f"The assistant has replied to the person:\n\n<reply>\n{previous[-1].text}\n</reply>\n\nThe person's next message:"
    else:
        before = "The person's message:"
    tell(
        chat.translator_history,
        f"{before}\n\n<message>\n{text}\n</message>\n\n(You can send {count(chat.hints_left, 'hint')}.)",
    )
    chat.phase = "translate"


def accept_by_hand(chat: Chat, number: int) -> None:
    require(chat, "translate", "no_hints")
    if not 1 <= number <= len(guesses(chat)):
        raise ValueError(f"there is no guess {number}")
    tell(chat.translator_history, f"(The person has accepted guess {number} themselves.)")
    confirm(chat, number, "person")


def more_hints(chat: Chat) -> None:
    require(chat, "no_hints")
    chat.hints_left = chat.settings.rounds
    hints = count(chat.hints_left, "more hint")
    tell(chat.translator_history, f"(The person allows you {hints}. Send the next one.)")
    chat.events.append(Event(turn=chat.turn, by="person", kind="more_hints", text=hints))
    chat.phase, chat.error = "translate", None


def withdraw(chat: Chat) -> str:
    """Takes back the current prompt, as if it had never been sent, and returns it. The window still shows it."""
    require(chat, "translate", "guess", "reply", "no_hints")
    translator, assistant = chat.turn_start
    del chat.translator_history[translator:], chat.assistant_history[assistant:]
    prompts = [e.text for e in chat.events if e.turn == chat.turn and e.kind == "prompt"]
    for event in chat.events:
        if event.turn == chat.turn:
            event.withdrawn = True
    chat.phase, chat.error, chat.guess = "idle", None, None
    return prompts[0]


def require(chat: Chat, *phases: Phase) -> None:
    if chat.phase not in phases:
        raise ValueError(f"not possible now (the chat is in phase {chat.phase!r})")


def guesses(chat: Chat) -> list[str]:
    """The guesses of this turn that reached the translator. Guess 1 is the first."""
    return [e.text for e in chat.events if e.turn == chat.turn and e.kind == "guess"]


def confirm(chat: Chat, number: int, by: Literal["person", "translator"]) -> None:
    made = guesses(chat)
    guess = made[number - 1]
    chat.events.append(Event(turn=chat.turn, by=by, kind="accept", text=guess, number=number))
    told = CONFIRMED if number == len(made) else CONFIRMED_EARLIER.format(guess=guess)
    rule = reply_rule(chat.settings)
    if rule != "free":
        told += REPLY_RULE.format(instruction=rules.instruction(rule, "reply"))
    tell(chat.assistant_history, told)
    chat.phase, chat.error, chat.attempts = "reply", None, 0


def reply_rule(settings: Settings) -> TextRule:
    if settings.rule == "direct":
        return settings.direct_rule
    return settings.rule if settings.rule_for_reply else "free"


# What the agents do


async def step(chat: Chat, call: Caller) -> None:
    """One model call and its consequences. Raises if the chat cannot go on by itself."""
    translating = chat.phase == "translate"
    by: Literal["translator", "assistant"] = "translator" if translating else "assistant"
    history = chat.translator_history if translating else chat.assistant_history
    model = chat.settings.translator_model if translating else chat.settings.assistant_model
    reply = await call(model, history, translator_tools(chat) if translating else [], by)

    info = {k: getattr(reply, k) for k in ("thinking", "tokens", "cost", "host", "seconds")}
    before = len(chat.events)
    if reply.cut_off:
        # Not added to the history: continuing the chat repeats the call.
        drafts = [reply.text, *(c["arguments"] for c in reply.calls)]
        add(chat, by, "cut_off", "\n".join(d for d in drafts if d))
    else:
        history.append(reply.for_history())
        if translating:
            translate(chat, reply)
        elif chat.phase == "guess":
            take_guess(chat, reply.text.strip())
        else:
            take_answer(chat, reply.text.strip())
    chat.events[before].call = info

    if reply.cut_off:
        raise RuntimeError(
            f"The {by} used up its {reply.tokens:,} tokens for this step, mostly by thinking. Continue to try the step again."
        )
    if chat.attempts >= MAX_ATTEMPTS:
        chat.attempts = 0
        raise RuntimeError(f"The {by} got nothing through in {MAX_ATTEMPTS} attempts.")


def add(
    chat: Chat, by: Literal["translator", "assistant"], kind: Kind, text: str, bad: list[str] | None = None
) -> Event:
    event = Event(turn=chat.turn, by=by, kind=kind, text=text, bad=bad or [])
    chat.events.append(event)
    return event


def translator_tools(chat: Chat) -> list[dict]:
    if chat.guess is None:
        return [SEND]
    return [SEND, ACCEPT] if chat.hints_left else [ACCEPT, REJECT]


def translate(chat: Chat, reply: Reply) -> None:
    allowed = [t["function"]["name"] for t in translator_tools(chat)]
    before = len(chat.events)
    for call in reply.calls:
        if chat.phase != "translate":
            result: dict = {"error": "not carried out, because only one action is possible at a time"}
        elif call["name"] not in allowed:
            result = {"error": f"this tool is not available now; available: {', '.join(allowed)}"}
            add(chat, "translator", "nothing_sent", f"{call['name']}({call['arguments']})")
        else:
            result = use_tool(chat, call)
        chat.translator_history.append(
            {"role": "tool", "tool_call_id": call["id"], "content": json.dumps(result, ensure_ascii=False)}
        )
    if not reply.calls:
        tell(chat.translator_history, NUDGE)
        add(chat, "translator", "nothing_sent", reply.text.strip())
    elif reply.text.strip():
        chat.events[before].side_text = reply.text.strip()
    chat.attempts = chat.attempts + 1 if chat.phase == "translate" else 0


def read_argument(call: dict, name: str) -> Any:
    """None if it is missing or the arguments are no JSON object. The translator is then told what is wrong."""
    try:
        values = json.loads(call["arguments"])
    except json.JSONDecodeError:
        return None
    return values.get(name) if isinstance(values, dict) else None


def use_tool(chat: Chat, call: dict) -> dict:
    if call["name"] == "accept_guess":
        number, made = read_argument(call, "guess_number"), len(guesses(chat))
        if type(number) is not int or not 1 <= number <= made:
            add(chat, "translator", "nothing_sent", f"accept_guess({call['arguments']})")
            return {"confirmed": False, "error": f"guess_number must be a whole number from 1 to {made}"}
        confirm(chat, number, "translator")
        return {"confirmed": True}
    if call["name"] == "reject_guess":
        add(chat, "translator", "reject", "")
        chat.phase = "no_hints"
        return {"rejected": True}
    hint = read_argument(call, "hint")
    if not isinstance(hint, str):
        add(chat, "translator", "blocked", call["arguments"], ["unreadable arguments"])
        return {"sent": False, "error": 'the arguments must be JSON like {"hint": "..."}'}
    hint = hint.strip()
    bad = rules.offences(chat.settings.rule, hint) if hint else ["empty hint"]
    if bad:
        add(chat, "translator", "blocked", hint, bad)
        return {"sent": False, "breaks_the_rule": bad}
    chat.hints_sent += 1
    chat.hints_left -= 1
    add(chat, "translator", "hint", hint)
    new = "The person has sent a new message.\n\n" if chat.hints_sent == 1 and chat.turn_start[1] > 1 else ""
    left = (
        f"The translator can send you {count(chat.hints_left, 'more hint')} for this message."
        if chat.hints_left
        else "This was the translator's last hint for this message."
    )
    tell(chat.assistant_history, f"{new}Hint {chat.hints_sent} from the translator: {hint}\n\n({left})")
    chat.phase = "guess"
    return {"sent": True}


def take_guess(chat: Chat, guess: str) -> None:
    ruled = chat.settings.rule_for_guesses and chat.settings.rule != "free"
    bad = rules.offences(chat.settings.rule, guess) if ruled else []
    if not guess:
        bad = ["empty guess"]
    if bad:
        add(chat, "assistant", "blocked", guess, bad)
        tell(chat.assistant_history, f"(Your guess was not delivered. Problem: {', '.join(bad)}. Try again.)")
        chat.attempts += 1
        return
    chat.guess, chat.attempts, chat.phase = guess, 0, "translate"
    add(chat, "assistant", "guess", guess)
    if chat.hints_left:
        left = f"You can send {count(chat.hints_left, 'more hint')}."
    else:
        left = "You have no hints left. Look at all guesses of this message again. If one of them is close enough for a useful reply, accept the closest one with accept_guess, otherwise use reject_guess."
    tell(
        chat.translator_history,
        f"The assistant's guess {len(guesses(chat))}:\n\n<guess>\n{guess}\n</guess>\n\n({left})",
    )


def take_answer(chat: Chat, text: str) -> None:
    if not text:
        chat.assistant_history.pop()  # so that continuing the chat repeats the call
        add(chat, "assistant", "nothing_sent", "")
        raise RuntimeError("The assistant's reply was empty.")
    bad = rules.offences(reply_rule(chat.settings), text)
    if bad:
        bad = list(dict.fromkeys(bad))  # each once: a long reply can repeat a forbidden word many times
        add(chat, "assistant", "blocked", text, bad)
        tell(chat.assistant_history, f"(Your reply was not delivered. Problem: {', '.join(bad)}. Try again.)")
        chat.attempts += 1
        return
    chat.attempts = 0
    add(chat, "assistant", "reply", text)
    chat.phase = "idle"


# Export


def to_markdown(chat: Chat) -> str:
    s = chat.settings
    if s.rule == "direct":
        head = (
            f"Charades chat {chat.id}, without translator. Rule for the reply: {rules.LABELS[s.direct_rule]}. "
            f"Assistant: {s.assistant_model}."
        )
    else:
        guesses = "under the word rule" if s.rule_for_guesses else "in plain language"
        reply = "under the word rule" if s.rule_for_reply else "in plain language"
        head = (
            f"Charades chat {chat.id}. Word rule: {rules.LABELS[s.rule]}; guesses {guesses}; reply {reply}; {count(s.rounds, 'hint')} "
            f"per prompt. Translator: {s.translator_model}. Assistant: {s.assistant_model}."
        )
    lines = [head]
    names = {
        "prompt": "Prompt",
        "hint": "Hint",
        "guess": "Guess",
        "accept": "Accepted",
        "reject": "All guesses rejected, no hints left",
        "more_hints": "The person allowed",
        "reply": "Reply",
        "blocked": "Blocked",
        "nothing_sent": "Nothing sent",
        "cut_off": "Cut off at the token limit",
    }
    for e in chat.events:
        who = "" if e.kind in ("prompt", "reply", "more_hints") else f" ({e.by})"
        bad = f" [problem: {', '.join(e.bad)}]" if e.bad else ""
        if e.number:
            bad = f" [guess {e.number}]"
        lines.append(f"**{names[e.kind]}{who}{', withdrawn' if e.withdrawn else ''}:**{bad} {e.text}".rstrip())
    return "\n\n".join(lines) + "\n"
