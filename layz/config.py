import os
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import time
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Settings:
    telegram_bot_token: str
    telegram_chat_id: int
    timezone: ZoneInfo
    stop_at: time
    stop_jitter_minutes: int


def read_bot_token(env: Mapping[str, str] | None = None) -> str:
    env = os.environ if env is None else env
    token = env.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise ConfigError(
            "TELEGRAM_BOT_TOKEN is missing. Copy .env.example to .env and fill it in."
        )
    return token


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    env = os.environ if env is None else env
    chat_id = env.get("TELEGRAM_CHAT_ID", "").strip()
    if not chat_id:
        raise ConfigError("TELEGRAM_CHAT_ID is missing. Run `make chat-id` to find yours.")
    try:
        return Settings(
            telegram_bot_token=read_bot_token(env),
            telegram_chat_id=int(chat_id),
            timezone=ZoneInfo(env.get("LAYZ_TIMEZONE", "Europe/Lisbon")),
            stop_at=time.fromisoformat(env.get("LAYZ_STOP_AT", "18:00")),
            stop_jitter_minutes=int(env.get("LAYZ_STOP_JITTER_MINUTES", "30")),
        )
    except (ValueError, ZoneInfoNotFoundError) as error:
        raise ConfigError(f"Invalid setting in .env: {error}") from error
