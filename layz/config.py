import os
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import time
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class ConfigError(Exception):
    """Invalid or missing settings, with one message per setting name."""

    def __init__(self, errors: dict[str, str]) -> None:
        self.errors = errors
        super().__init__("\n".join(errors.values()))


@dataclass(frozen=True)
class TelegramSettings:
    bot_token: str
    chat_id: int


@dataclass(frozen=True)
class Settings:
    telegram: TelegramSettings | None  # None: no phone control; LayZ runs from the computer only.
    timezone: ZoneInfo
    stop_at: time
    stop_jitter_minutes: int
    clicks_per_hour: int


# Every setting LayZ reads, with the value used when it is empty or absent.
SETTING_DEFAULTS = {
    "TELEGRAM_BOT_TOKEN": "",
    "TELEGRAM_CHAT_ID": "",
    "LAYZ_TIMEZONE": "Europe/Lisbon",
    "LAYZ_STOP_AT": "18:00",
    "LAYZ_STOP_JITTER_MINUTES": "30",
    "LAYZ_CLICKS_PER_HOUR": "200",
}

# Telegram is optional, but half of it would leave someone thinking the phone works when it
# does not, so either setting alone is an error.
_HALF_TELEGRAM_MESSAGES = {
    "TELEGRAM_BOT_TOKEN": (
        "TELEGRAM_BOT_TOKEN is missing. Get one from @BotFather in Telegram, "
        "or clear TELEGRAM_CHAT_ID to run without Telegram."
    ),
    "TELEGRAM_CHAT_ID": (
        "TELEGRAM_CHAT_ID is missing. Press Connect Telegram on the LayZ page (or run "
        "`make chat-id`), or clear TELEGRAM_BOT_TOKEN to run without Telegram."
    ),
}


def _parse_token(raw: str) -> str:
    if any(character.isspace() or character in "\"'#" for character in raw):
        raise ValueError
    return raw


def _parse_jitter(raw: str) -> int:
    minutes = int(raw)
    if minutes < 0:
        raise ValueError
    return minutes


# One click every 6 s on average. Each mouse move between clicks takes 1 to 8 s, so a
# faster pace could not be kept anyway.
MAX_CLICKS_PER_HOUR = 600


def _parse_clicks_per_hour(raw: str) -> int:
    clicks = int(raw)
    if not 0 <= clicks <= MAX_CLICKS_PER_HOUR:
        raise ValueError
    return clicks


_PARSERS: dict[str, tuple[Callable[[str], Any], str]] = {
    "TELEGRAM_BOT_TOKEN": (
        _parse_token,
        "TELEGRAM_BOT_TOKEN must not contain spaces, quotes or #.",
    ),
    "TELEGRAM_CHAT_ID": (int, "TELEGRAM_CHAT_ID must be a number, such as 123456789."),
    "LAYZ_TIMEZONE": (ZoneInfo, "LAYZ_TIMEZONE must be a timezone name, such as Europe/Lisbon."),
    "LAYZ_STOP_AT": (time.fromisoformat, "LAYZ_STOP_AT must be a time as HH:MM, such as 18:00."),
    "LAYZ_STOP_JITTER_MINUTES": (
        _parse_jitter,
        "LAYZ_STOP_JITTER_MINUTES must be a whole number of minutes, 0 or more.",
    ),
    "LAYZ_CLICKS_PER_HOUR": (
        _parse_clicks_per_hour,
        f"LAYZ_CLICKS_PER_HOUR must be a whole number from 0 (no clicks) to {MAX_CLICKS_PER_HOUR}.",
    ),
}


def with_defaults(env: Mapping[str, str]) -> dict[str, str]:
    return {key: env.get(key, "").strip() or default for key, default in SETTING_DEFAULTS.items()}


def find_invalid_settings(env: Mapping[str, str]) -> dict[str, str]:
    """Messages for the settings that are filled in but invalid; empty ones are not checked here."""
    errors = {}
    for key, value in with_defaults(env).items():
        parse, message = _PARSERS[key]
        if not value:
            continue
        try:
            parse(value)
        except ValueError, ZoneInfoNotFoundError:
            errors[key] = message
    return errors


def read_bot_token(env: Mapping[str, str] | None = None) -> str:
    env = os.environ if env is None else env
    token = env.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        message = "TELEGRAM_BOT_TOKEN is missing. Get one from @BotFather in Telegram."
        raise ConfigError({"TELEGRAM_BOT_TOKEN": message})
    return token


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    values = with_defaults(os.environ if env is None else env)
    token, chat_id = values["TELEGRAM_BOT_TOKEN"], values["TELEGRAM_CHAT_ID"]
    errors = {}
    if bool(token) != bool(chat_id):
        missing = "TELEGRAM_CHAT_ID" if token else "TELEGRAM_BOT_TOKEN"
        errors[missing] = _HALF_TELEGRAM_MESSAGES[missing]
    errors |= find_invalid_settings(values)
    if errors:
        raise ConfigError(errors)
    return Settings(
        telegram=TelegramSettings(token, int(chat_id)) if token else None,
        timezone=ZoneInfo(values["LAYZ_TIMEZONE"]),
        stop_at=time.fromisoformat(values["LAYZ_STOP_AT"]),
        stop_jitter_minutes=int(values["LAYZ_STOP_JITTER_MINUTES"]),
        clicks_per_hour=int(values["LAYZ_CLICKS_PER_HOUR"]),
    )
