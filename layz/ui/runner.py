import logging
import threading
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Protocol
from zoneinfo import ZoneInfo

from layz.app import Session
from layz.click_pad import ClickPad
from layz.config import ConfigError, Settings, load_settings
from layz.controller import Controller, State
from layz.env_file import read_env_file
from layz.schedule import is_past_stop_time

logger = logging.getLogger(__name__)

# A Telegram long poll lasts up to 25 s; a little more lets the old bot finish before a new one.
BOT_STOP_TIMEOUT_SECONDS = 40


class RunnerError(Exception):
    pass


class SessionLike(Protocol):
    controller: Controller

    @property
    def clicks_status(self) -> str: ...

    def run(self) -> None: ...

    def wait_until_bot_stopped(self, timeout: float) -> None: ...


class Runner:
    """Starts LayZ sessions in a background thread for the UI, one at a time."""

    def __init__(
        self,
        env_path: Path,
        click_pad: ClickPad,
        session_factory: Callable[[Settings, ClickPad], SessionLike] = Session,
        clock: Callable[[ZoneInfo], datetime] = datetime.now,
    ) -> None:
        self._env_path = env_path
        self._click_pad = click_pad
        self._session_factory = session_factory
        self._clock = clock
        self._lock = threading.Lock()
        self._session: SessionLike | None = None
        self._thread: threading.Thread | None = None

    @property
    def is_active(self) -> bool:
        with self._lock:
            return self._thread is not None and self._thread.is_alive()

    def start(self) -> str:
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                if self._session is not None and self._session.controller.state is State.STOPPED:
                    raise RunnerError("LayZ is still stopping. Try again in a few seconds.")
                raise RunnerError("LayZ is already running.")
            try:
                settings = load_settings(read_env_file(self._env_path))
            except ConfigError as error:
                raise RunnerError(f"Fix the settings first.\n{error}") from error
            if is_past_stop_time(self._clock(settings.timezone), settings.stop_at):
                raise RunnerError(
                    f"It is past today's stop time ({settings.stop_at:%H:%M}). "
                    "Set a later stop time to start LayZ now."
                )
            session = self._session_factory(settings, self._click_pad)
            self._session = session
            self._thread = threading.Thread(
                target=self._run_session, args=(session,), name="layz-session", daemon=True
            )
            self._thread.start()
            if settings.telegram is None:
                return "LayZ started, without Telegram: control it from this page or with ESC."
            return "LayZ started."

    def pause(self) -> str:
        return self._current_controller().pause()

    def resume(self) -> str:
        return self._current_controller().resume()

    def stop(self, reason: str) -> str:
        self._current_controller().stop(reason)
        return "LayZ is stopping."

    def status(self) -> dict[str, str | None]:
        with self._lock:
            if self._session is None:
                return {
                    "state": "not started",
                    "text": "LayZ has not started yet.",
                    "reason": None,
                    "clicks": None,
                }
            controller = self._session.controller
            state = controller.state
            stopping = state is State.STOPPED and self._thread is not None
            stopping = stopping and self._thread.is_alive()
            return {
                "state": "stopping" if stopping else state.value,
                "text": controller.status(),
                "reason": controller.stop_reason,
                "clicks": None if state is State.STOPPED else self._session.clicks_status,
            }

    def shutdown(self, reason: str, timeout: float) -> None:
        with self._lock:
            session, thread = self._session, self._thread
        if session is None or thread is None:
            return
        session.controller.stop(reason)
        thread.join(timeout)

    def _current_controller(self) -> Controller:
        with self._lock:
            if self._session is None or not self._thread or not self._thread.is_alive():
                raise RunnerError("LayZ is not running.")
            return self._session.controller

    @staticmethod
    def _run_session(session: SessionLike) -> None:
        try:
            session.run()
        except Exception:
            # Without this, a crash would only show in the terminal, not in the UI log.
            logger.exception("LayZ crashed.")
            session.controller.stop("it crashed; see the log")
        session.wait_until_bot_stopped(BOT_STOP_TIMEOUT_SECONDS)
