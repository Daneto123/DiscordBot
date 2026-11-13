from __future__ import annotations

import discord
from discord import app_commands
from discord.ext import commands

DESCRIPTIONS = {
    "weather": "`/weather град дни`: времето сега и прогноза (всеки град в света)",
    "polls": "`/poll въпрос опции`: анкета; опциите се разделят с `|`",
    "dice": "`/roll 2d6+3`: зарове като в настолните игри",
    "fun": "`/joke`: случаен виц",
    "ai": "**AI чат**: споменете бота (@{name}) или пишете в AI канала; `/reset` изтрива паметта",
}


class Help(commands.Cog):
    def __init__(self, bot) -> None:
        self.bot = bot

    @app_commands.command(name="help", description="Какво може ботът")
    async def help(self, interaction: discord.Interaction) -> None:
        name = self.bot.user.name if self.bot.user else "бота"
        lines = [DESCRIPTIONS[f].format(name=name) for f in DESCRIPTIONS if f in self.bot.config.features]
        embed = discord.Embed(title="🤖 Какво мога", description="\n".join(lines), color=0x8B5CF6)
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot) -> None:
    await bot.add_cog(Help(bot))
