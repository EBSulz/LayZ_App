import threading
from collections.abc import Callable
from datetime import datetime
from enum import Enum


class State(Enum):
    RUNNING = "running"
    PAUSED = "paused"
    STOPPED = "stopped"


class Controller:
    """Thread-safe run state shared by the mouse loop, the ESC listener and the Telegram bot."""

    def __init__(
        self,
        clock: Callable[[], datetime],
        is_screen_locked: Callable[[], bool],
        stop_deadline: datetime,
    ) -> None:
        self._clock = clock
        self._is_screen_locked = is_screen_locked
        self._stop_deadline = stop_deadline
        self._changed = threading.Condition()
        self._state = State.RUNNING
        self._since = clock()
        self._stop_reason: str | None = None

    @property
    def state(self) -> State:
        with self._changed:
            return self._state

    @property
    def stop_reason(self) -> str | None:
        with self._changed:
            return self._stop_reason

    def pause(self) -> str:
        with self._changed:
            if self._state is not State.RUNNING:
                return f"Already {self._state.value}."
            self._set_state(State.PAUSED)
            return f"Paused at {self._since:%H:%M}."

    def resume(self) -> str:
        with self._changed:
            if self._state is not State.PAUSED:
                return f"Already {self._state.value}."
            if self._is_screen_locked():
                return "The screen is locked, so I can't resume. Unlock the computer first."
            self._set_state(State.RUNNING)
            return f"Resumed at {self._since:%H:%M}."

    def stop(self, reason: str) -> None:
        with self._changed:
            if self._state is State.STOPPED:
                return
            self._stop_reason = reason
            self._set_state(State.STOPPED)

    def stop_if_past_deadline(self) -> None:
        if self._clock() >= self._stop_deadline:
            self.stop(f"reached the auto-stop time {self._stop_deadline:%H:%M}")

    def status(self) -> str:
        with self._changed:
            minutes = int((self._clock() - self._since).total_seconds() // 60)
            return (
                f"{self._state.value.capitalize()} since {self._since:%H:%M} ({minutes} min).\n"
                f"Auto-stop at {self._stop_deadline:%H:%M} {self._stop_deadline.tzname()}."
            )

    def wait_for_change(self, timeout: float) -> None:
        with self._changed:
            self._changed.wait(timeout)

    def _set_state(self, state: State) -> None:
        self._state = state
        self._since = self._clock()
        self._changed.notify_all()
