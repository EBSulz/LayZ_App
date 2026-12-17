import random
from datetime import datetime, time
from zoneinfo import ZoneInfo

import pytest

from layz.config import ConfigError, TelegramSettings, find_invalid_settings, load_settings
from layz.schedule import is_past_stop_time, pick_stop_deadline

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

    assert settings.telegram == TelegramSettings(bot_token="123:abc", chat_id=42)
    assert settings.timezone == LISBON
    assert settings.stop_at == time(18, 0)
    assert settings.stop_jitter_minutes == 30


@pytest.mark.parametrize(
    "env",
    [
        {"TELEGRAM_BOT_TOKEN": "123:abc", "TELEGRAM_CHAT_ID": "not-a-number"},
        {"TELEGRAM_BOT_TOKEN": "123:abc", "TELEGRAM_CHAT_ID": "42", "LAYZ_STOP_AT": "6pm"},
        {"TELEGRAM_BOT_TOKEN": "123:abc", "TELEGRAM_CHAT_ID": "42", "LAYZ_TIMEZONE": "Mars/Base"},
    ],
)
def test_missing_or_invalid_settings_are_reported(env: dict[str, str]) -> None:
    with pytest.raises(ConfigError):
        load_settings(env)


def test_each_invalid_setting_gets_its_own_message() -> None:
    env = {
        "TELEGRAM_BOT_TOKEN": "has space",
        "TELEGRAM_CHAT_ID": "abc",
        "LAYZ_TIMEZONE": "Mars/Base",
        "LAYZ_STOP_AT": "6pm",
        "LAYZ_STOP_JITTER_MINUTES": "-5",
    }

    with pytest.raises(ConfigError) as raised:
        load_settings(env)

    assert set(raised.value.errors) == set(env)


def test_empty_settings_are_not_invalid() -> None:
    assert find_invalid_settings({"TELEGRAM_BOT_TOKEN": "", "LAYZ_TIMEZONE": ""}) == {}


def test_telegram_is_optional() -> None:
    settings = load_settings({})

    assert settings.telegram is None
    assert settings.clicks_per_hour == 200


@pytest.mark.parametrize(
    ("env", "missing"),
    [
        ({"TELEGRAM_BOT_TOKEN": "123:abc"}, "TELEGRAM_CHAT_ID"),
        ({"TELEGRAM_CHAT_ID": "42"}, "TELEGRAM_BOT_TOKEN"),
    ],
)
def test_half_a_telegram_setup_is_an_error(env: dict[str, str], missing: str) -> None:
    with pytest.raises(ConfigError) as raised:
        load_settings(env)

    assert set(raised.value.errors) == {missing}
    assert "without Telegram" in raised.value.errors[missing]


def test_empty_optional_settings_fall_back_to_defaults() -> None:
    settings = load_settings(
        {"TELEGRAM_BOT_TOKEN": "123:abc", "TELEGRAM_CHAT_ID": "42", "LAYZ_STOP_AT": " "}
    )

    assert settings.stop_at == time(18, 0)


@pytest.mark.parametrize(
    ("hour", "minute", "expected"), [(17, 59, False), (18, 0, True), (19, 30, True)]
)
def test_past_stop_time(hour: int, minute: int, expected: bool) -> None:
    now = datetime(2026, 12, 17, hour, minute, tzinfo=LISBON)

    assert is_past_stop_time(now, time(18, 0)) is expected


@pytest.mark.parametrize(
    ("raw", "valid"), [("0", True), ("200", True), ("601", False), ("-1", False)]
)
def test_clicks_per_hour_range(raw: str, valid: bool) -> None:
    assert (
        "LAYZ_CLICKS_PER_HOUR" not in find_invalid_settings({"LAYZ_CLICKS_PER_HOUR": raw})
    ) is valid
