"""Loads the bot without connecting to Discord and checks the commands."""

import asyncio

import pytest

from bot.config import ALL_FEATURES, ConfigError, load_config
from bot.core import DiscordBot


def make_config(**env):
    base = {"DISCORD_TOKEN": "test-token"}
    base.update(env)
    return load_config(base)


# ---------------------------------------------------------------- config


def test_config_defaults():
    cfg = make_config()
    assert cfg.features == frozenset(ALL_FEATURES)
    assert cfg.guild_id is None
    assert cfg.ollama_host == "http://localhost:11434"
    assert cfg.ai_channel_ids == frozenset()


def test_config_parses_values():
    cfg = make_config(
        FEATURES="weather, dice",
        GUILD_ID="123",
        AI_CHANNEL_IDS="1, 2;3",
        AI_HISTORY="4",
        OLLAMA_MODEL="qwen2.5:1.5b",
    )
    assert cfg.features == {"weather", "dice"}
    assert cfg.guild_id == 123
    assert cfg.ai_channel_ids == {1, 2, 3}
    assert cfg.ai_history == 4
    assert cfg.ollama_model == "qwen2.5:1.5b"


@pytest.mark.parametrize(
    "env",
    [
        {},
        {"DISCORD_TOKEN": "<YOUR_TOKEN_KEY>"},
        {"DISCORD_TOKEN": "x", "FEATURES": "weather,music"},
        {"DISCORD_TOKEN": "x", "GUILD_ID": "abc"},
        {"DISCORD_TOKEN": "x", "AI_CHANNEL_IDS": "general"},
        {"DISCORD_TOKEN": "x", "AI_HISTORY": "0"},
        {"DISCORD_TOKEN": "x", "AI_TIMEOUT": "бързо"},
    ],
)
def test_config_errors(env):
    with pytest.raises(ConfigError):
        load_config(env)


def test_system_prompt_from_file(tmp_path):
    prompt = tmp_path / "prompt.txt"
    prompt.write_text("Ти си пират.", encoding="utf-8")
    assert make_config(AI_SYSTEM_PROMPT_FILE=str(prompt)).ai_system_prompt == "Ти си пират."


# ---------------------------------------------------------------- bot


def command_names(features: str) -> set[str]:
    async def run():
        bot = DiscordBot(make_config(FEATURES=features))
        await bot.load_features()
        # Builds the payload Discord would receive; fails on invalid names,
        # descriptions or option limits.
        payloads = [cmd.to_dict(bot.tree) for cmd in bot.tree.get_commands()]
        await bot.close()
        return {p["name"] for p in payloads}

    return asyncio.run(run())


def test_all_features_load():
    assert command_names("all") == {"help", "weather", "poll", "roll", "joke", "reset"}


def test_only_selected_features_load():
    assert command_names("dice") == {"help", "roll"}
    assert command_names("weather,polls") == {"help", "weather", "poll"}


def test_message_content_intent_only_when_needed():
    assert not DiscordBot(make_config()).intents.message_content
    assert DiscordBot(make_config(AI_CHANNEL_IDS="42")).intents.message_content
    assert not DiscordBot(make_config(FEATURES="dice", AI_CHANNEL_IDS="42")).intents.message_content
