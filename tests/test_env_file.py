import stat
import sys
from pathlib import Path

import pytest

from layz.env_file import read_env_file, write_env_file


def test_reads_values_and_skips_comments_and_quotes(tmp_path: Path) -> None:
    env_path = tmp_path / ".env"
    env_path.write_text('# Token\nTELEGRAM_BOT_TOKEN="123:abc"\n\nLAYZ_STOP_AT = 17:30\nbroken\n')

    assert read_env_file(env_path) == {"TELEGRAM_BOT_TOKEN": "123:abc", "LAYZ_STOP_AT": "17:30"}


def test_missing_file_reads_as_empty(tmp_path: Path) -> None:
    assert read_env_file(tmp_path / ".env") == {}


def test_write_updates_in_place_and_appends_new_keys(tmp_path: Path) -> None:
    env_path = tmp_path / ".env"
    env_path.write_text("# Token\nTELEGRAM_BOT_TOKEN=old\nOTHER=kept\n")

    write_env_file(env_path, {"TELEGRAM_BOT_TOKEN": "new", "LAYZ_STOP_AT": "17:00"})

    assert env_path.read_text() == (
        "# Token\nTELEGRAM_BOT_TOKEN=new\nOTHER=kept\nLAYZ_STOP_AT=17:00\n"
    )


@pytest.mark.skipif(
    sys.platform == "win32",
    reason="Windows has no owner-only file mode; %APPDATA%, where the app keeps it, is per user",
)
def test_new_file_is_readable_by_its_owner_only(tmp_path: Path) -> None:
    env_path = tmp_path / ".env"

    write_env_file(env_path, {"TELEGRAM_BOT_TOKEN": "123:abc"})

    assert stat.S_IMODE(env_path.stat().st_mode) == 0o600


def test_write_refuses_values_with_line_breaks(tmp_path: Path) -> None:
    env_path = tmp_path / ".env"

    with pytest.raises(ValueError):
        write_env_file(env_path, {"TELEGRAM_BOT_TOKEN": "abc\nEVIL=1"})
    assert not env_path.exists()
