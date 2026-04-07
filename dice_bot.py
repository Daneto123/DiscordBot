import discord
import aiohttp
import os
from dotenv import load_dotenv

load_dotenv()
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")

intents = discord.Intents.default()
intents.message_content = True
bot = discord.Client(intents=intents)

bot = commands.Bot(command_prefix='$', intents=commands.Intents.default())


@bot.command()
async def dice(ctx, sides: int = 6):
    if sides > 100: await ctx.send("Макс 100!"); return
    result = secrets.randbelow(sides) + 1
    await ctx.send(f"🎲 **{result}/{sides}** {'🎉 КРИТИЧЕН!' if result == sides else ''}")


bot.run(DISCORD_TOKEN)с