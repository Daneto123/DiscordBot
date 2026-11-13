from __future__ import annotations

from datetime import timedelta

import discord
from discord import app_commands
from discord.ext import commands

from ..services import polls as p


class Polls(commands.Cog):
    def __init__(self, bot) -> None:
        self.bot = bot

    @app_commands.command(name="poll", description="Анкета: опциите се разделят с |")
    @app_commands.describe(
        question="Въпросът",
        options="Опциите, разделени с | (напр. пица | бургер | суши)",
        hours="Колко часа да е отворена (1–768)",
        multiple="Може ли да се гласува за няколко опции",
    )
    async def poll(
        self,
        interaction: discord.Interaction,
        question: app_commands.Range[str, 1, p.MAX_QUESTION_LEN],
        options: str,
        hours: app_commands.Range[int, 1, p.MAX_HOURS] = 24,
        multiple: bool = False,
    ) -> None:
        answers = p.parse_options(options)
        try:
            kind = p.poll_kind(answers)
        except p.PollError as e:
            await interaction.response.send_message(f"❌ {e}", ephemeral=True)
            return

        if kind == "native":
            poll = discord.Poll(question=question, duration=timedelta(hours=hours), multiple=multiple)
            for answer in answers:
                poll.add_answer(text=answer)
            await interaction.response.send_message(poll=poll)
            return

        # Too many or too long options for a Discord poll: vote with reactions.
        embed = discord.Embed(
            title=f"📊 {question}",
            description="\n".join(p.reaction_lines(answers)),
            color=0x22C55E,
        )
        embed.set_footer(text="Гласувайте с реакциите отдолу")
        await interaction.response.send_message(embed=embed)
        message = await interaction.original_response()
        for letter in p.LETTERS[: len(answers)]:
            await message.add_reaction(letter)


async def setup(bot) -> None:
    await bot.add_cog(Polls(bot))
