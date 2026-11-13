"""Settings from environment variables (usually the .env file)."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass

ALL_FEATURES = ("weather", "polls", "dice", "fun", "ai")

DEFAULT_SYSTEM_PROMPT = """\
Ти си нормален български чат бот в Discord.
Говори като човек:
- обикновен разговорен български
- кратко, без сложни думи
- естествени изречения
- задавай въпроси нормално
- без формалности

Примери:
"търся кола" -> "добре, каква кола искаш? колко пари имаш?"
"здрасти" -> "здравей! как си?"
"работиш ли" -> "да бе, работя! 😄 какво искаш?"
"""


class ConfigError(Exception):
    """Raised when the settings are missing or invalid."""


@dataclass(frozen=True)
class Config:
    token: str
    features: frozenset[str]
    guild_id: int | None = None
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "qwen3:4b"
    ai_channel_ids: frozenset[int] = frozenset()
    ai_history: int = 6
    ai_timeout: float = 60.0
    ai_system_prompt: str = DEFAULT_SYSTEM_PROMPT


def _int_set(value: str, name: str) -> frozenset[int]:
    result = set()
    for part in value.replace(";", ",").split(","):
        part = part.strip()
        if not part:
            continue
        if not part.isdigit():
            raise ConfigError(f"{name}: '{part}' не е ID на канал (трябват само цифри)")
        result.add(int(part))
    return frozenset(result)


def _positive_number(value: str, name: str, cast):
    try:
        number = cast(value)
    except ValueError:
        raise ConfigError(f"{name} трябва да е число, а е '{value}'") from None
    if number <= 0:
        raise ConfigError(f"{name} трябва да е по-голямо от 0")
    return number


def load_config(env: Mapping[str, str] | None = None) -> Config:
    env = os.environ if env is None else env

    token = env.get("DISCORD_TOKEN", "").strip()
    if not token or token.startswith("<"):
        raise ConfigError("Липсва DISCORD_TOKEN. Копирайте .env.example като .env и сложете токена на бота.")

    raw_features = env.get("FEATURES", "all").strip().lower()
    if raw_features in ("", "all"):
        features = frozenset(ALL_FEATURES)
    else:
        features = frozenset(f.strip() for f in raw_features.split(",") if f.strip())
        unknown = sorted(features - set(ALL_FEATURES))
        if unknown:
            raise ConfigError(
                f"Непознати FEATURES: {', '.join(unknown)}. Възможни: {', '.join(ALL_FEATURES)}"
            )

    guild = env.get("GUILD_ID", "").strip()
    if guild and not guild.isdigit():
        raise ConfigError("GUILD_ID трябва да е ID на сървър (само цифри)")

    prompt_file = env.get("AI_SYSTEM_PROMPT_FILE", "").strip()
    system_prompt = DEFAULT_SYSTEM_PROMPT
    if prompt_file:
        try:
            with open(prompt_file, encoding="utf-8") as f:
                system_prompt = f.read()
        except OSError as e:
            raise ConfigError(f"AI_SYSTEM_PROMPT_FILE не може да се прочете: {e}") from None

    return Config(
        token=token,
        features=features,
        guild_id=int(guild) if guild else None,
        ollama_host=env.get("OLLAMA_HOST", "http://localhost:11434").strip(),
        ollama_model=env.get("OLLAMA_MODEL", "qwen3:4b").strip(),
        ai_channel_ids=_int_set(env.get("AI_CHANNEL_IDS", ""), "AI_CHANNEL_IDS"),
        ai_history=_positive_number(env.get("AI_HISTORY", "6"), "AI_HISTORY", int),
        ai_timeout=_positive_number(env.get("AI_TIMEOUT", "60"), "AI_TIMEOUT", float),
        ai_system_prompt=system_prompt,
    )
