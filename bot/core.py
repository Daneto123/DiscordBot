"""The bot itself: loads the enabled features and registers slash commands."""

from __future__ import annotations

import logging

import aiohttp
import discord
from discord.ext import commands

from .config import Config

log = logging.getLogger("bot")


class DiscordBot(commands.Bot):
    def __init__(self, config: Config) -> None:
        intents = discord.Intents.default()
        # Message Content is a privileged intent. It is only needed when the AI
        # answers every message in chosen channels; mentions and DMs work
        # without it.
        intents.message_content = "ai" in config.features and bool(config.ai_channel_ids)
        super().__init__(
            command_prefix=commands.when_mentioned,
            intents=intents,
            help_command=None,
        )
        self.config = config
        self.http_session: aiohttp.ClientSession | None = None

    async def load_features(self) -> None:
        """Loads one extension per enabled feature (plus /help)."""
        await self.load_extension("bot.cogs.help")
        for feature in sorted(self.config.features):
            await self.load_extension(f"bot.cogs.{feature}")
            log.info("Включено: %s", feature)

    async def setup_hook(self) -> None:
        self.http_session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15))
        await self.load_features()

        if self.config.guild_id:
            # Commands for one server show up instantly (handy while testing).
            guild = discord.Object(id=self.config.guild_id)
            self.tree.copy_global_to(guild=guild)
            synced = await self.tree.sync(guild=guild)
        else:
            synced = await self.tree.sync()
        log.info("Регистрирани slash команди: %s", ", ".join(f"/{c.name}" for c in synced))

    async def on_ready(self) -> None:
        log.info("🚀 %s е онлайн в %d сървъра", self.user, len(self.guilds))

    async def close(self) -> None:
        if self.http_session is not None:
            await self.http_session.close()
        await super().close()
