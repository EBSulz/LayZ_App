from datetime import timedelta

from layz.timezones import CITY_TIMEZONES, format_offset, standard_offset, timezone_choices


def test_there_is_one_city_per_offset() -> None:
    offsets = [standard_offset(name) for name in CITY_TIMEZONES]

    assert len(offsets) == len(set(offsets))


def test_choices_go_from_west_to_east() -> None:
    labels = [choice["label"] for choice in timezone_choices()]

    assert labels[0] == "UTC−12:00 · Baker Island"
    assert labels[-1] == "UTC+14:00 · Kiritimati"


def test_offsets_ignore_daylight_saving_in_both_hemispheres() -> None:
    assert standard_offset("Europe/Lisbon") == timedelta(0)
    assert standard_offset("Australia/Sydney") == timedelta(hours=10)


def test_offsets_with_minutes_are_formatted() -> None:
    assert format_offset(timedelta(hours=5, minutes=45)) == "UTC+05:45"
    assert format_offset(timedelta(hours=-3, minutes=-30)) == "UTC−03:30"
