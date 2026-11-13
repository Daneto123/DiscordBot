"""Turning "пица | бургер | суши" into poll options."""

from __future__ import annotations

# Discord's native polls: up to 10 answers of up to 55 characters, a question of
# up to 300 characters, open for 1 to 768 hours (32 days).
NATIVE_MAX_ANSWERS = 10
NATIVE_MAX_ANSWER_LEN = 55
MAX_QUESTION_LEN = 300
MAX_HOURS = 768

# Older reaction-based poll for more answers.
REACTION_MAX_ANSWERS = 20
LETTERS = [chr(0x1F1E6 + i) for i in range(REACTION_MAX_ANSWERS)]  # 🇦 … 🇹


class PollError(ValueError):
    """The poll cannot be created."""


def parse_options(raw: str) -> list[str]:
    """Splits by "|" (or new lines), trims and drops empty and repeated options."""
    seen: set[str] = set()
    options: list[str] = []
    for part in raw.replace("\n", "|").split("|"):
        option = " ".join(part.split())
        key = option.casefold()
        if option and key not in seen:
            seen.add(key)
            options.append(option)
    return options


def poll_kind(options: list[str]) -> str:
    """'native' for a real Discord poll, 'reactions' when it does not fit."""
    if len(options) < 2:
        raise PollError("Трябват поне 2 различни опции, разделени с `|`, например: `пица | бургер`")
    if len(options) > REACTION_MAX_ANSWERS:
        raise PollError(f"Максимум {REACTION_MAX_ANSWERS} опции.")
    if len(options) <= NATIVE_MAX_ANSWERS and all(len(o) <= NATIVE_MAX_ANSWER_LEN for o in options):
        return "native"
    return "reactions"


def reaction_lines(options: list[str]) -> list[str]:
    return [f"{LETTERS[i]} {option}" for i, option in enumerate(options)]
