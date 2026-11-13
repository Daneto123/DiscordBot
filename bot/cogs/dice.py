from __future__ import annotations

import discord
from discord import app_commands
from discord.ext import commands

from ..services import dice as rules


class Dice(commands.Cog):
    def __init__(self, bot) -> None:
        self.bot = bot

    @app_commands.command(name="roll", description="Хвърля зарове: d20, 2d6, 3d8+2 …")
    @app_commands.describe(dice="Кои зарове (по подразбиране d6)")
    async def roll(self, interaction: discord.Interaction, dice: str = "d6") -> None:
        try:
            spec = rules.parse(dice)
        except rules.DiceError as e:
            await interaction.response.send_message(f"❌ {e}", ephemeral=True)
            return
        await interaction.response.send_message(rules.format_result(rules.roll(spec)))


async def setup(bot) -> None:
    await bot.add_cog(Dice(bot))
