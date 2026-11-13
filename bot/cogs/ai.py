"""AI chat through a local Ollama model."""

from __future__ import annotations

import asyncio
import logging
from collections import defaultdict, deque

import discord
import ollama
from discord import app_commands
from discord.ext import commands

from ..services import chat

log = logging.getLogger("bot.ai")


class AIChat(commands.Cog):
    def __init__(self, bot) -> None:
        self.bot = bot
        cfg = bot.config
        self.model = cfg.ollama_model
        self.host = cfg.ollama_host
        self.timeout = cfg.ai_timeout
        self.system_prompt = cfg.ai_system_prompt
        self.channels = cfg.ai_channel_ids
        self.client = ollama.AsyncClient(host=cfg.ollama_host)
        # Last few exchanges per channel, so the bot remembers the conversation.
        self.history: dict[int, deque[dict]] = defaultdict(lambda: deque(maxlen=cfg.ai_history * 2))
        # One answer at a time per channel keeps the history in order.
        self.locks: dict[int, asyncio.Lock] = defaultdict(asyncio.Lock)

    def should_reply(self, message: discord.Message) -> bool:
        if message.author.bot or self.bot.user is None:
            return False  # never answer bots (including itself): no endless loops
        if isinstance(message.channel, discord.DMChannel):
            return True
        if message.channel.id in self.channels:
            return True
        return self.bot.user in message.mentions

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if not self.should_reply(message):
            return
        text = chat.strip_mention(message.content, self.bot.user.id)
        if not text:
            await message.reply("Кажи? 🙂", mention_author=False)
            return

        channel_id = message.channel.id
        async with self.locks[channel_id], message.channel.typing():
            history = self.history[channel_id]
            try:
                response = await asyncio.wait_for(
                    self.client.chat(
                        model=self.model,
                        messages=chat.build_messages(self.system_prompt, history, text),
                    ),
                    timeout=self.timeout,
                )
                answer = chat.clean_reply(response.message.content or "")
            except TimeoutError:
                await message.reply("⏰ Моделът мисли прекалено дълго…", mention_author=False)
                return
            except ollama.ResponseError as e:
                log.warning("Ollama: %s", e)
                hint = f" Изтеглете го с `ollama pull {self.model}`." if e.status_code == 404 else ""
                await message.reply(f"❌ Грешка от модела „{self.model}“.{hint}", mention_author=False)
                return
            except ConnectionError:
                log.warning("Ollama не отговаря на %s", self.host)
                await message.reply("❌ AI-то не е пуснато (Ollama не отговаря).", mention_author=False)
                return

            if not answer:
                await message.reply("🤔 Моделът не върна отговор. Пробвай пак.", mention_author=False)
                return

            history.append({"role": "user", "content": text})
            history.append({"role": "assistant", "content": answer})

            chunks = chat.split_message(answer)
            await message.reply(chunks[0], mention_author=False)
            for chunk in chunks[1:]:
                await message.channel.send(chunk)

    @app_commands.command(name="reset", description="AI ботът забравя разговора в този канал")
    async def reset(self, interaction: discord.Interaction) -> None:
        self.history.pop(interaction.channel_id, None)
        await interaction.response.send_message("🧹 Започваме на чисто.", ephemeral=True)


async def setup(bot) -> None:
    await bot.add_cog(AIChat(bot))
