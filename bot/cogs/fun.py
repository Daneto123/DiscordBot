from __future__ import annotations

import random

import discord
from discord import app_commands
from discord.ext import commands

JOKES = [
    "Docker: „Аз съм самостоятелен!“ Също Docker: изисква 4 GB RAM. 😂",
    "GTX 1080: „Все още работя в 2026!“ 💪",
    "Има 10 вида хора: тези, които разбират двоичен код, и тези, които не.",
    "Програмист отива до магазина. Жена му: „Вземи хляб, а ако има яйца – вземи 6.“ Връща се с 6 хляба.",
    "Защо програмистите бъркат Хелоуин и Коледа? Защото Oct 31 == Dec 25.",
    "„Работи на моя компютър.“ – Тогава ще пратим твоя компютър на клиента.",
    "Git commit -m „оправих всичко“. Следващият commit: „оправих оправянето“.",
    "Колко програмисти трябват да сменят крушка? Нито един – това е хардуерен проблем.",
]


class Fun(commands.Cog):
    def __init__(self, bot) -> None:
        self.bot = bot

    @app_commands.command(name="joke", description="Случаен виц")
    async def joke(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_message(f"😂 {random.choice(JOKES)}")


async def setup(bot) -> None:
    await bot.add_cog(Fun(bot))
