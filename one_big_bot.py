import discord
from discord.ext import commands
import aiohttp
import os
from dotenv import load_dotenv
import secrets
import random

load_dotenv()
DISCORD_TOKEN = os.getenv('DISCORD_TOKEN')

intents = discord.Intents.default()
intents.message_content = True  # За четене на съобщения
bot = commands.Bot(command_prefix='$', intents=intents)

# Координати за България + кирилица/латиница
CITY_COORDS = {
    "софия": (42.6977, 23.3219), "СофИя": (42.6977, 23.3219), "sofia": (42.6977, 23.3219), "Sofia": (42.6977, 23.3219),
    "пловдив": (42.1404, 24.7492), "Пловдив": (42.1404, 24.7492), "plovdiv": (42.1404, 24.7492), "Plovdiv": (42.1404, 24.7492),
    "варна": (43.2145, 27.9124), "Варна": (43.2145, 27.9124), "varna": (43.2145, 27.9124), "Varna": (43.2145, 27.9124),
    "бургас": (42.5049, 27.4662), "Бургас": (42.5049, 27.4662), "burgas": (42.5049, 27.4662), "Burgas": (42.5049, 27.4662),
    "русе": (43.8475, 25.9534), "Русе": (43.8475, 25.9534), "ruse": (43.8475, 25.9534),
    "стара загора": (42.4258, 25.6342), "Стара Загора": (42.4258, 25.6342)
}

BG_JOKES = ["Docker: 'Аз съм самостоятелен!' 😂", "GTX 1080: Все още работя 2026! 💪"]

# WMO Weather кодове → емоджи
WEATHER_CODES = {
    0: "☀️", 1: "☀️", 2: "⛅", 3: "☁️", 45: "🌫️", 48: "🌫️",
    51: "🌦️", 53: "🌦️", 55: "🌧️", 61: "🌧️", 63: "🌧️", 65: "🌧️",
    71: "🌨️", 73: "🌨️", 75: "❄️", 80: "🌦️", 95: "⛈️"
}

@bot.event
async def on_ready():
    print(f"🚀 {bot.user} с Open-Meteo API!")

@bot.command()
async def weather(ctx, *, city_input="София"):
    # Намери координати
    coords = None
    display_city = "София"
    for city_name, coord in CITY_COORDS.items():
        if city_name.lower() in city_input.lower():
            coords = coord
            display_city = city_name.title()
            break
    
    if not coords:
        await ctx.send("🌍 **Градове:** софия/sofia, пловдив/plovdiv, варна/varna, бургас/burgas")
        return
    
    # Open-Meteo API (БЕЗ КЛЮЧ!)
    lat, lon = coords
    url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&hourly=temperature_2m,relative_humidity_2m,rain,weather_code&forecast_days=1&timezone=Europe%2FSofia"
    
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            if resp.status == 200:
                data = await resp.json()
                # Текущо време (последен час)
                current_hour = len(data['hourly']['time']) - 1
                temp = data['hourly']['temperature_2m'][current_hour]
                humidity = data['hourly']['relative_humidity_2m'][current_hour]
                rain = data['hourly']['rain'][current_hour]
                wcode = data['hourly']['weather_code'][current_hour]
                
                emoji = WEATHER_CODES.get(wcode, "🌤️")
                rain_text = f"🌧️ {rain}mm" if rain > 0 else ""
                
                await ctx.send(f"{emoji} **{display_city}**: {temp:.0f}°C, {humidity}% влажност {rain_text}")
            else:
                await ctx.send(f"❌ {display_city} - проблем с API-то...")

# Останалите команди (dice, poll, joke)...
@bot.command()
async def dice(ctx, sides: int = 6):
    if sides > 100: await ctx.send("Макс 100!"); return
    result = secrets.randbelow(sides) + 1
    await ctx.send(f"🎲 **{result}/{sides}** {'🎉 КРИТИЧЕН!' if result == sides else ''}")

@bot.command()
async def poll(ctx, *, question):
    options = [opt.strip() for opt in question.split('|') if opt.strip()]
    if len(options) > 20: await ctx.send("❌ Макс 20 опции!"); return
    if len(options) < 2: await ctx.send("`!poll оп1|оп2`"); return
    
    embed = discord.Embed(title="📊 Гласувай!", description=question)
    for i, opt in enumerate(options): embed.add_field(name=f"{i+1}. {opt}", value="​", inline=False)
    
    msg = await ctx.send(embed=embed)
    emojis = ['🇦','🇧','🇨','🇩','🇪','🇫','🇬','🇭','🇮','🇯','🇰','🇱','🇲','🇳','🇴','🇵','🇶','🇷','🇸','🇹']
    for i in range(min(20, len(options))): await msg.add_reaction(emojis[i])

@bot.command()
async def joke(ctx):
    await ctx.send(f"😂 **{random.choice(BG_JOKES)}**")

bot.run(DISCORD_TOKEN)