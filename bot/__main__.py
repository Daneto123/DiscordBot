"""Start the bot: python -m bot"""

import logging
import sys

import discord
from dotenv import load_dotenv

from .config import ConfigError, load_config
from .core import DiscordBot


def main() -> int:
    load_dotenv()
    discord.utils.setup_logging(level=logging.INFO)
    try:
        config = load_config()
    except ConfigError as e:
        print(f"❌ {e}", file=sys.stderr)
        return 1

    bot = DiscordBot(config)
    try:
        bot.run(config.token, log_handler=None)
    except discord.LoginFailure:
        print("❌ Discord не прие токена. Проверете DISCORD_TOKEN в .env.", file=sys.stderr)
        return 1
    except discord.PrivilegedIntentsRequired:
        print(
            "❌ AI_CHANNEL_IDS изисква Message Content Intent. Включете го в "
            "Discord Developer Portal → Bot → Privileged Gateway Intents.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
