"""Helpers for the AI chat: cleaning replies and fitting Discord's limits."""

from __future__ import annotations

import re
from collections.abc import Iterable

DISCORD_LIMIT = 2000

_THINK = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)


def strip_mention(content: str, bot_id: int) -> str:
    """Removes <@id> / <@!id> of the bot from the message text."""
    return re.sub(rf"<@!?{bot_id}>", "", content).strip()


def clean_reply(text: str) -> str:
    """Drops the <think>…</think> block that reasoning models (qwen3) print."""
    text = _THINK.sub("", text)
    # An unfinished <think> (the model was cut off) hides everything after it.
    if "<think>" in text.lower():
        text = text[: text.lower().index("<think>")]
    return text.strip()


def split_message(text: str, limit: int = DISCORD_LIMIT) -> list[str]:
    """Splits long text into chunks under the limit, preferably at line breaks or spaces."""
    chunks: list[str] = []
    text = text.strip()
    while len(text) > limit:
        cut = text.rfind("\n", 0, limit)
        if cut < limit // 2:
            cut = text.rfind(" ", 0, limit)
        if cut < limit // 2:
            cut = limit
        chunks.append(text[:cut].rstrip())
        text = text[cut:].lstrip()
    if text:
        chunks.append(text)
    return chunks


def build_messages(system_prompt: str, history: Iterable[dict], user_text: str) -> list[dict]:
    return [{"role": "system", "content": system_prompt}, *history, {"role": "user", "content": user_text}]
