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
async def poll(ctx, *, question):
    # !poll пица|бургер|суш|донер|кебап|пържола|риба|пиле|салата|спагети|лазаня|пирошка|кюфте|мусака|баница|палачинка|торта|кола|ракия|чай
    options = [opt.strip() for opt in question.split('|') if opt.strip()]
    
    if len(options) > 20:
        await ctx.send("❌ Максимум 20 опции! `!poll оп1|оп2|...|оп20`")
        return
    if len(options) < 2:
        await ctx.send("📝 Минимум 2 опции! `!poll опция1|опция2`")
        return
    
    # Embed с всички опции
    embed = discord.Embed(title="📊 Гласувай сега!", description=question, color=0x00ff00)
    for i, option in enumerate(options):
        num = i + 1
        embed.add_field(name=f"{num}. {option}", value="​", inline=False)
    
    msg = await ctx.send(embed=embed)
    
    # Добавяне на 20 емоджи
    emojis = ['🇦','🇧','🇨','🇩','🇪','🇫','🇬','🇭','🇮','🇯',
              '🇰','🇱','🇲','🇳','🇴','🇵','🇶','🇷','🇸','🇹']
    
    for i in range(min(20, len(options))):
        await msg.add_reaction(emojis[i])


bot.run(DISCORD_TOKEN)

# Пример употреба:
# !poll пица|бургер|суш|кебап|пържола|риба|пиле|салата|спагети|лазаня