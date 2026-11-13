from __future__ import annotations

from datetime import datetime

import discord
from discord import app_commands
from discord.ext import commands

from ..services import weather as w


class Weather(commands.Cog):
    def __init__(self, bot) -> None:
        self.bot = bot

    @app_commands.command(name="weather", description="Времето сега и прогноза за следващите дни")
    @app_commands.describe(
        city="Град, на кирилица или латиница (напр. Пловдив, Plovdiv, Berlin)",
        days="Колко дни прогноза (0 = само сега)",
    )
    async def weather(
        self,
        interaction: discord.Interaction,
        city: app_commands.Range[str, 1, 100] = "София",
        days: app_commands.Range[int, 0, 7] = 3,
    ) -> None:
        await interaction.response.defer(thinking=True)
        session = self.bot.http_session
        try:
            place = await w.find_place(session, city)
            if place is None:
                await interaction.followup.send(f"🌍 Не намерих град „{city}“. Пробвай с друго изписване.")
                return
            forecast = await w.get_forecast(session, place, days)
        except w.WeatherError as e:
            await interaction.followup.send(f"❌ Времето не е достъпно в момента: {e}")
            return

        embed = discord.Embed(
            title=f"{w.describe(forecast.current.code)[0]} {place.label}",
            description=w.format_current(forecast.current),
            color=0x3B82F6,
        )
        if days > 0 and forecast.days:
            today = forecast.days[0].day
            embed.add_field(
                name="Прогноза",
                value="\n".join(w.format_day(d, today) for d in forecast.days[:days]),
                inline=False,
            )
        embed.set_footer(text=f"Open-Meteo · {datetime.now():%H:%M}")
        await interaction.followup.send(embed=embed)


async def setup(bot) -> None:
    await bot.add_cog(Weather(bot))
