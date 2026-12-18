import os
import subprocess
from types import TracebackType


class KeepDisplayAwake:
    """Keeps the display on, and so the screen unlocked, for as long as the block runs.

    Runs macOS `caffeinate -d`, which holds off the idle screen saver even when a
    management profile enforces it. `-w` ties caffeinate to this process, so it also ends
    if LayZ crashes or is killed and the normal idle lock comes back.
    """

    def __init__(self) -> None:
        self._process: subprocess.Popen[bytes] | None = None

    def __enter__(self) -> KeepDisplayAwake:
        self._process = subprocess.Popen(["caffeinate", "-d", "-w", str(os.getpid())])
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if self._process is None:
            return
        self._process.terminate()
        self._process.wait(timeout=5)


def report_activity() -> None:
    """Nothing to do: pyautogui moves the pointer with mouse events, which macOS counts as the
    user's input."""
