"""Runs the command handlers with fake Discord objects (no network)."""

import asyncio
from types import SimpleNamespace

import discord
import ollama

from bot.cogs.ai import AIChat
from bot.cogs.dice import Dice
from bot.cogs.polls import Polls
from bot.cogs.weather import Weather
from bot.config import load_config
from tests.test_services import FORECAST_SAMPLE, GEOCODING_SAMPLE


class FakeResponse:
    def __init__(self):
        self.sent = []

    async def send_message(self, content=None, **kwargs):
        self.sent.append((content, kwargs))

    async def defer(self, **kwargs):
        pass


class FakeMessage:
    def __init__(self):
        self.reactions = []

    async def add_reaction(self, emoji):
        self.reactions.append(emoji)


class FakeInteraction:
    def __init__(self):
        self.response = FakeResponse()
        self.followup = SimpleNamespace(send=self._followup)
        self.followups = []
        self.message = FakeMessage()
        self.channel_id = 1

    async def _followup(self, content=None, **kwargs):
        self.followups.append((content, kwargs))

    async def original_response(self):
        return self.message


def run(coro):
    return asyncio.run(coro)


def fake_bot(**env):
    cfg = load_config({"DISCORD_TOKEN": "x", **env})
    return SimpleNamespace(config=cfg, user=SimpleNamespace(id=99, name="бот"), http_session=None)


# ---------------------------------------------------------------- polls


def test_poll_native():
    inter = FakeInteraction()
    cog = Polls(fake_bot())
    run(cog.poll.callback(cog, inter, "Какво ядем?", "пица | бургер | суши", 6, True))
    _, kwargs = inter.response.sent[0]
    poll = kwargs["poll"]
    assert isinstance(poll, discord.Poll)
    assert [a.text for a in poll.answers] == ["пица", "бургер", "суши"]
    assert poll.duration.total_seconds() == 6 * 3600
    assert poll.multiple


def test_poll_falls_back_to_reactions_for_many_options():
    inter = FakeInteraction()
    cog = Polls(fake_bot())
    options = " | ".join(f"опция {i}" for i in range(12))
    run(cog.poll.callback(cog, inter, "Голяма анкета", options, 24, False))
    _, kwargs = inter.response.sent[0]
    assert "embed" in kwargs
    assert len(inter.message.reactions) == 12


def test_poll_rejects_one_option():
    inter = FakeInteraction()
    cog = Polls(fake_bot())
    run(cog.poll.callback(cog, inter, "?", "само една", 24, False))
    content, kwargs = inter.response.sent[0]
    assert content.startswith("❌") and kwargs["ephemeral"]


# ---------------------------------------------------------------- dice


def test_roll():
    inter = FakeInteraction()
    cog = Dice(fake_bot())
    run(cog.roll.callback(cog, inter, "3d6+1"))
    assert inter.response.sent[0][0].startswith("🎲 3d6+1")
    run(cog.roll.callback(cog, inter, "много"))
    assert inter.response.sent[1][0].startswith("❌")


# ---------------------------------------------------------------- weather


class FakeHTTP:
    """Minimal stand-in for aiohttp.ClientSession.get(...)."""

    def __init__(self, routes):
        self.routes = routes

    def get(self, url, params=None):
        data = self.routes[url]

        class Ctx:
            status = 200

            async def __aenter__(self_inner):
                return self_inner

            async def __aexit__(self_inner, *exc):
                return False

            async def json(self_inner):
                return data

        return Ctx()


def test_weather_embed():
    from bot.services import weather as w

    bot = fake_bot()
    bot.http_session = FakeHTTP({w.GEOCODING_URL: GEOCODING_SAMPLE, w.FORECAST_URL: FORECAST_SAMPLE})
    inter = FakeInteraction()
    cog = Weather(bot)
    run(cog.weather.callback(cog, inter, "Пловдив", 3))
    embed = inter.followups[0][1]["embed"]
    assert "Пловдив, България" in embed.title
    assert "12°C" in embed.description
    assert len(embed.fields[0].value.splitlines()) == 3


def test_weather_unknown_city():
    from bot.services import weather as w

    bot = fake_bot()
    bot.http_session = FakeHTTP({w.GEOCODING_URL: {}})
    inter = FakeInteraction()
    cog = Weather(bot)
    run(cog.weather.callback(cog, inter, "Хиксвилл", 3))
    assert "Не намерих" in inter.followups[0][0]


# ---------------------------------------------------------------- AI


class FakeChannel:
    def __init__(self, channel_id=5):
        self.id = channel_id
        self.sent = []

    def typing(self):
        class Typing:
            async def __aenter__(self):
                return self

            async def __aexit__(self, *exc):
                return False

        return Typing()

    async def send(self, content):
        self.sent.append(content)


class FakeUserMessage:
    def __init__(self, content, mentions=(), bot_author=False, channel=None):
        self.content = content
        self.mentions = list(mentions)
        self.author = SimpleNamespace(bot=bot_author)
        self.channel = channel or FakeChannel()
        self.replies = []

    async def reply(self, content, **kwargs):
        self.replies.append(content)


class FakeOllama:
    def __init__(self, answer=None, error=None):
        self.answer = answer
        self.error = error
        self.calls = []

    async def chat(self, model, messages):
        self.calls.append(messages)
        if self.error:
            raise self.error
        return SimpleNamespace(message=SimpleNamespace(content=self.answer))


def make_ai(answer=None, error=None, **env):
    bot = fake_bot(**env)
    cog = AIChat(bot)
    cog.client = FakeOllama(answer, error)
    return cog, bot


def test_ai_ignores_messages_without_mention_and_bots():
    cog, bot = make_ai("здравей")
    run(cog.on_message(FakeUserMessage("просто съобщение")))
    run(cog.on_message(FakeUserMessage("<@99> ехо", mentions=[bot.user], bot_author=True)))
    assert cog.client.calls == []


def test_ai_answers_mentions_and_remembers():
    cog, bot = make_ai("<think>мисля</think>Здравей! Как си?")
    msg = FakeUserMessage("<@99> здрасти", mentions=[bot.user])
    run(cog.on_message(msg))
    assert msg.replies == ["Здравей! Как си?"]
    assert cog.client.calls[0][-1] == {"role": "user", "content": "здрасти"}

    msg2 = FakeUserMessage("<@99> добре", mentions=[bot.user], channel=msg.channel)
    run(cog.on_message(msg2))
    roles = [m["role"] for m in cog.client.calls[1]]
    assert roles == ["system", "user", "assistant", "user"]


def test_ai_answers_everything_in_ai_channel():
    cog, _ = make_ai("да", AI_CHANNEL_IDS="5")
    msg = FakeUserMessage("без споменаване", channel=FakeChannel(5))
    run(cog.on_message(msg))
    assert msg.replies == ["да"]


def test_ai_splits_long_answers():
    cog, bot = make_ai("дума " * 1000)
    msg = FakeUserMessage("<@99> разкажи", mentions=[bot.user])
    run(cog.on_message(msg))
    assert len(msg.replies) == 1 and len(msg.channel.sent) >= 1
    assert all(len(c) <= 2000 for c in msg.replies + msg.channel.sent)


def test_ai_reports_missing_ollama_and_model():
    cog, bot = make_ai(error=ConnectionError("down"))
    msg = FakeUserMessage("<@99> ало", mentions=[bot.user])
    run(cog.on_message(msg))
    assert "Ollama не отговаря" in msg.replies[0]

    cog, bot = make_ai(error=ollama.ResponseError("model not found", 404))
    msg = FakeUserMessage("<@99> ало", mentions=[bot.user])
    run(cog.on_message(msg))
    assert "ollama pull" in msg.replies[0]


def test_reset_clears_history():
    cog, bot = make_ai("ок")
    msg = FakeUserMessage("<@99> здрасти", mentions=[bot.user], channel=FakeChannel(1))
    run(cog.on_message(msg))
    assert cog.history[1]
    inter = FakeInteraction()
    run(cog.reset.callback(cog, inter))
    assert 1 not in cog.history
