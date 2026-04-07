import os
from dotenv import load_dotenv
import ollama
import discord
import asyncio

load_dotenv()
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")

intents = discord.Intents.default()
intents.message_content = True
bot = discord.Client(intents=intents)

model = "qwen2.5:1.5b"
system_prompt = '''
    Ти си нормален български чат бот.
    ГОВОРИ като ЧОВЕК:
    • обикновен разговорен български 
    • кратко, без сложни думи
    • естествени изречения
    • задавай въпроси нормално
    • без формалности

    ПРИМЕРИ:
    "търся кола" → "добре, каква кола искаш? колко пари имаш?"
    "здрасти" → "здравей! как си?"
    "работиш ли" → "да бе, работя! 😄 какво искаш?"
    '''

@bot.event
async def on_ready():
    print(f"{bot.user.name} is online!")

@bot.event
async def on_message(msg):
    if msg.author == bot.user:
        return
    
    async with msg.channel.typing():
        try:
            # Async ollama с timeout
            loop = asyncio.get_event_loop()
            response = await asyncio.wait_for(
                loop.run_in_executor(
                    None, 
                    lambda: ollama.chat(
                        model=model,
                        messages=[
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": msg.content},
                        ]
                    )
                ), 
                timeout=30.0
            )
            
            content = response['message']['content']
            
            # НЕ изпращай празни съобщения
            if not content or not content.strip():
                await msg.channel.send("Моделът не отговори правилно.")
                return
            
            # Правилно разделяне
            if len(content) > 2000:
                for i in range(0, len(content), 2000):
                    chunk = content[i:i+2000].strip()
                    if chunk:
                        await msg.channel.send(chunk)
                        await asyncio.sleep(1)
            else:
                await msg.channel.send(content)
                
        except asyncio.TimeoutError:
            await msg.channel.send("⏰ Моделът мисли прекалено дълго...")
        except Exception as e:
            print(f"Грешка: {e}")
            await msg.channel.send("❌ Вътрешна грешка.")

bot.run(DISCORD_TOKEN)