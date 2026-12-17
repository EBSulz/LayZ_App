import os
import subprocess

import pytest

from layz.keep_awake import KeepDisplayAwake


def caffeinate_watching_us() -> bool:
    result = subprocess.run(
        ["pgrep", "-f", f"caffeinate -d -w {os.getpid()}"], capture_output=True, check=False
    )
    return result.returncode == 0


def test_caffeinate_runs_only_inside_the_block() -> None:
    assert not caffeinate_watching_us()

    with KeepDisplayAwake():
        assert caffeinate_watching_us()

    assert not caffeinate_watching_us()


def test_caffeinate_ends_when_the_block_raises() -> None:
    with pytest.raises(RuntimeError), KeepDisplayAwake():
        raise RuntimeError("boom")

    assert not caffeinate_watching_us()
