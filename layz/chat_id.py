"""Print the chat ids that recently messaged the bot, so the owner can put theirs in .env."""

import sys

from layz.config import ConfigError, read_bot_token
from layz.telegram_api import TelegramClient, TelegramError


def main() -> None:
    try:
        client = TelegramClient(read_bot_token())
        updates = client.get_updates(offset=None, timeout_seconds=0)
    except (ConfigError, TelegramError) as error:
        sys.exit(str(error))

    chats = {
        update["message"]["chat"]["id"]: update["message"]["chat"].get("first_name", "")
        for update in updates
        if "message" in update
    }
    if not chats:
        sys.exit(
            "No messages found. Send any message to your bot in Telegram, then run this again."
        )
    for chat_id, name in chats.items():
        print(f"TELEGRAM_CHAT_ID={chat_id}  ({name})")


if __name__ == "__main__":
    main()
