import random
from datetime import datetime, time
from zoneinfo import ZoneInfo

import pytest

from layz.config import ConfigError, load_settings
from layz.schedule import pick_stop_deadline

LISBON = ZoneInfo("Europe/Lisbon")


def test_deadline_falls_within_the_jitter_window() -> None:
    now = datetime(2026, 12, 17, 9, 30, tzinfo=LISBON)
    rng = random.Random(0)

    deadlines = {pick_stop_deadline(now, time(18, 0), 30, rng) for _ in range(200)}

    assert min(deadlines) >= datetime(2026, 12, 17, 18, 0, tzinfo=LISBON)
    assert max(deadlines) <= datetime(2026, 12, 17, 18, 29, tzinfo=LISBON)


def test_zero_jitter_stops_exactly_on_time() -> None:
    now = datetime(2026, 12, 17, 9, 30, tzinfo=LISBON)

    deadline = pick_stop_deadline(now, time(17, 45), 0, random.Random())

    assert deadline == datetime(2026, 12, 17, 17, 45, tzinfo=LISBON)


def test_settings_use_defaults_for_optional_values() -> None:
    settings = load_settings({"TELEGRAM_BOT_TOKEN": "123:abc", "TELEGRAM_CHAT_ID": "42"})

    assert settings.telegram_chat_id == 42
    assert settings.timezone == LISBON
    assert settings.stop_at == time(18, 0)
    assert settings.stop_jitter_minutes == 30


@pytest.mark.parametrize(
    "env",
    [
        {"TELEGRAM_CHAT_ID": "42"},
        {"TELEGRAM_BOT_TOKEN": "123:abc"},
        {"TELEGRAM_BOT_TOKEN": "123:abc", "TELEGRAM_CHAT_ID": "not-a-number"},
        {"TELEGRAM_BOT_TOKEN": "123:abc", "TELEGRAM_CHAT_ID": "42", "LAYZ_STOP_AT": "6pm"},
        {"TELEGRAM_BOT_TOKEN": "123:abc", "TELEGRAM_CHAT_ID": "42", "LAYZ_TIMEZONE": "Mars/Base"},
    ],
)
def test_missing_or_invalid_settings_are_reported(env: dict[str, str]) -> None:
    with pytest.raises(ConfigError):
        load_settings(env)
