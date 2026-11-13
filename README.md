# DiscordBot

[![tests](https://github.com/Daneto123/DiscordBot/actions/workflows/tests.yml/badge.svg)](https://github.com/Daneto123/DiscordBot/actions/workflows/tests.yml)

Discord бот на български: **AI чат** с локален модел през [Ollama](https://ollama.com), **времето** за всеки град, **анкети** и **зарове**. Всичко е в една програма, а в `.env` избирате кои функции да са включени. Може да ползвате само една от тях.

## Команди

| Команда | Какво прави |
|---|---|
| `/weather град дни` | Времето сега и прогноза до 7 дни за всеки град в света (Open-Meteo, без API ключ). |
| `/poll въпрос опции часове` | Истинска Discord анкета; опциите се разделят с `\|`. До 10 опции се ползва вградената анкета на Discord, а при повече (до 20) се гласува с реакции. |
| `/roll 2d6+3` | Зарове като в настолните игри: `d20`, `4d8-1`, или просто `20`. |
| `/joke` | Случаен виц. |
| `@бот текст` | AI чат. Ботът помни последните реплики в канала. |
| `/reset` | AI ботът забравя разговора в канала. |
| `/help` | Списък с включените команди. |

AI ботът отговаря, когато го споменете (`@бот`), в лични съобщения или на всяко съобщение в каналите от `AI_CHANNEL_IDS`. Никога не отговаря на други ботове, така че не може да се зацикли.

## 1. Създаване на бота в Discord

1. Отворете https://discord.com/developers/applications → **New Application**.
2. В раздела **Bot** натиснете **Reset Token** и копирайте токена. Той отива в `.env` и **никога не се качва в GitHub**.
3. Само ако ще ползвате `AI_CHANNEL_IDS`: пак в **Bot** включете **Message Content Intent**. За споменаване и лични съобщения не е нужен.

   <img width="969" height="718" alt="Права на бота" src="https://github.com/user-attachments/assets/b4fc1217-5354-432e-8c6e-327f6c5fc084" />

4. **OAuth2 → URL Generator:** отметнете scopes `bot` и `applications.commands`, а за права *Send Messages*, *Embed Links*, *Add Reactions*, *Read Message History* и *Send Polls*. Отворете генерирания линк, за да добавите бота в сървъра.

   <img width="431" height="131" alt="Токен" src="https://github.com/user-attachments/assets/8af3ebc8-5e8b-4f8a-a1b2-dac322df7e4e" />

## 2. Инсталация

Нужен е Python 3.11 или по-нов.

```bash
git clone https://github.com/Daneto123/DiscordBot.git
cd DiscordBot
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux / macOS
pip install -r requirements.txt
copy .env.example .env          # Windows  (Linux: cp .env.example .env)
```

Отворете `.env` и сложете токена в `DISCORD_TOKEN=`.

**За AI чата** инсталирайте [Ollama](https://ollama.com/download) и изтеглете модел:

```bash
ollama pull qwen3:4b
```

Моделът се сменя с `OLLAMA_MODEL` в `.env` (например `qwen2.5:1.5b` за по-слаб компютър). Ако не искате AI, сложете `FEATURES=weather,polls,dice,fun`.

## 3. Пускане

```bash
python -m bot
```

Slash командите се регистрират автоматично при старт. Ако в `.env` сложите `GUILD_ID` (ID на вашия сървър), те се появяват веднага там. Това е удобно, докато тествате.

## Настройки (`.env`)

| Настройка | По подразбиране | Значение |
|---|---|---|
| `DISCORD_TOKEN` | — | Токенът на бота (задължителен). |
| `FEATURES` | `all` | Кои функции да са включени: `weather`, `polls`, `dice`, `fun`, `ai`, разделени със запетая. |
| `GUILD_ID` | — | Сървър, в който командите да се появят веднага. |
| `OLLAMA_HOST` | `http://localhost:11434` | Къде работи Ollama. |
| `OLLAMA_MODEL` | `qwen3:4b` | Кой модел. |
| `AI_CHANNEL_IDS` | — | Канали, в които AI отговаря на всичко (изисква Message Content Intent). |
| `AI_HISTORY` | `6` | Колко реплики назад помни. |
| `AI_TIMEOUT` | `60` | Секунди чакане на модела. |
| `AI_SYSTEM_PROMPT_FILE` | — | Файл със собствена „личност“ за бота. |

## Да работи 24/7

**Docker** (ботът и Ollama заедно):

```bash
docker compose up -d
docker compose exec ollama ollama pull qwen3:4b
```

**Linux / Raspberry Pi без Docker:** готова systemd услуга има в [`deploy/discordbot.service`](deploy/discordbot.service). Вътре е описано как да се инсталира.

## Тестове

```bash
pip install -r requirements-dev.txt
pytest
```

Тестовете пускат всички команди с фалшиви Discord обекти, без интернет: анкети, зарове, времето с примерни данни от Open-Meteo и AI чата (споменаване, памет, дълги отговори, липсващ модел). Проверяват и че командите са валидни за Discord. GitHub Actions ги пуска при всеки push.

## Структура

```
bot/
  __main__.py      старт: python -m bot
  config.py        настройки от .env
  core.py          ботът: зарежда включените функции, регистрира командите
  cogs/            по един файл за всяка функция (weather, polls, dice, fun, ai, help)
  services/        логиката без Discord: Open-Meteo, зарове, анкети, текст за AI
tests/
deploy/            systemd услуга
```
