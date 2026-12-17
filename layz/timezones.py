"""One timezone per UTC offset, each named after a well-known city, for the settings page."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# Europe stands in for Africa where they share an offset. The value is an IANA name, so
# daylight saving still follows each city's own rules.
CITY_TIMEZONES = {
    "Etc/GMT+12": "Baker Island",
    "Pacific/Pago_Pago": "Pago Pago",
    "Pacific/Honolulu": "Honolulu",
    "Pacific/Marquesas": "Marquesas Islands",
    "America/Anchorage": "Anchorage",
    "America/Los_Angeles": "Los Angeles",
    "America/Denver": "Denver",
    "America/Chicago": "Chicago",
    "America/New_York": "New York",
    "America/Halifax": "Halifax",
    "America/St_Johns": "St. John's",
    "America/Sao_Paulo": "Brasília",
    "America/Noronha": "Fernando de Noronha",
    "Atlantic/Azores": "Azores",
    "Europe/Lisbon": "Lisbon",
    "Europe/Paris": "Paris",
    "Europe/Athens": "Athens",
    "Europe/Moscow": "Moscow",
    "Asia/Tehran": "Tehran",
    "Asia/Dubai": "Dubai",
    "Asia/Kabul": "Kabul",
    "Asia/Karachi": "Karachi",
    "Asia/Kolkata": "New Delhi",
    "Asia/Kathmandu": "Kathmandu",
    "Asia/Dhaka": "Dhaka",
    "Asia/Yangon": "Yangon",
    "Asia/Bangkok": "Bangkok",
    "Asia/Shanghai": "Beijing",
    "Australia/Eucla": "Eucla",
    "Asia/Tokyo": "Tokyo",
    "Australia/Adelaide": "Adelaide",
    "Australia/Sydney": "Sydney",
    "Australia/Lord_Howe": "Lord Howe Island",
    "Pacific/Noumea": "Nouméa",
    "Pacific/Auckland": "Auckland",
    "Pacific/Chatham": "Chatham Islands",
    "Pacific/Tongatapu": "Nuku'alofa",
    "Pacific/Kiritimati": "Kiritimati",
}


def standard_offset(timezone_name: str) -> timedelta:
    """The offset without daylight saving, so a city keeps its place in the list all year."""
    reference = datetime(2026, 1, 1, tzinfo=ZoneInfo(timezone_name))
    return reference.utcoffset() - reference.dst()


def format_offset(offset: timedelta) -> str:
    total_minutes = int(offset.total_seconds() // 60)
    sign = "+" if total_minutes >= 0 else "−"
    hours, minutes = divmod(abs(total_minutes), 60)
    return f"UTC{sign}{hours:02d}:{minutes:02d}"


def timezone_choices() -> list[dict[str, str]]:
    """The cities from the westernmost offset to the easternmost, as value and label."""
    ordered = sorted(CITY_TIMEZONES, key=standard_offset)
    return [
        {"value": name, "label": f"{format_offset(standard_offset(name))} · {CITY_TIMEZONES[name]}"}
        for name in ordered
    ]
