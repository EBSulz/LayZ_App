import logging
import random
from datetime import datetime

import pyautogui
from pynput import keyboard

from layz.bot import TelegramBot
from layz.click_pad import ClickPad
from layz.clicks import Clicker
from layz.commands import HELP, handle_command
from layz.config import Settings
from layz.controller import Controller, State
from layz.keep_awake import KeepDisplayAwake
from layz.mouse import move_to_random_point
from layz.schedule import pick_stop_deadline
from layz.screen import is_screen_locked, window_at
from layz.telegram_api import TelegramClient

logger = logging.getLogger(__name__)

PAUSED_CHECK_SECONDS = 1.0


class Session:
    """One LayZ run: moves the mouse and answers Telegram until something stops it."""

    def __init__(self, settings: Settings, click_pad: ClickPad | None = None) -> None:
        def now() -> datetime:
            return datetime.now(settings.timezone)

        self._rng = random.Random()
        self._deadline = pick_stop_deadline(
            now(), settings.stop_at, settings.stop_jitter_minutes, self._rng
        )
        self.controller = Controller(now, is_screen_locked, self._deadline)
        self._bot = None
        if settings.telegram is not None:
            self._bot = TelegramBot(
                TelegramClient(settings.telegram.bot_token),
                settings.telegram.chat_id,
                lambda text: handle_command(self.controller, text),
            )
        self._esc_listener = keyboard.Listener(
            on_press=lambda key: _stop_on_esc(self.controller, key)
        )
        # Clicks need the LayZ page, which reports where it is safe to click.
        self._clicker = None
        if click_pad is not None and settings.clicks_per_hour > 0:
            self._clicker = Clicker(
                click_pad,
                settings.clicks_per_hour,
                self._rng,
                window_at=window_at,
                move_to=lambda x, y, seconds: pyautogui.moveTo(x, y, duration=seconds),
                click=pyautogui.click,
                notify=self._notify,
                wall_clock=now,
            )

    @property
    def clicks_status(self) -> str:
        return self._clicker.status if self._clicker else "Clicks off."

    def run(self) -> None:
        self._esc_listener.start()
        if self._bot is not None:
            self._bot.start()
        else:
            logger.info("No Telegram set up: control LayZ from this Mac only.")
        self._notify(f"LayZ started.\n{self.controller.status()}\n\n{HELP}")
        logger.info("LayZ started. Auto-stop at %s. Press ESC to quit.", f"{self._deadline:%H:%M}")
        try:
            # Paused or running, the screen must stay unlocked so /resume keeps working.
            with KeepDisplayAwake():
                _move_until_stopped(self.controller, self._rng, self._clicker)
        except KeyboardInterrupt:
            self.controller.stop("Ctrl+C on the Mac")
        finally:
            self._esc_listener.stop()
            self._notify(f"LayZ stopped: {self.controller.stop_reason}.")
            if self._bot is not None:
                self._bot.stop()
            logger.info("LayZ stopped: %s.", self.controller.stop_reason)

    def wait_until_bot_stopped(self, timeout: float) -> None:
        if self._bot is not None:
            self._bot.wait_until_stopped(timeout)

    def _notify(self, text: str) -> None:
        if self._bot is not None:
            self._bot.notify(text)


def run(settings: Settings) -> None:
    Session(settings).run()


def _move_until_stopped(
    controller: Controller, rng: random.Random, clicker: Clicker | None
) -> None:
    while True:
        controller.stop_if_past_deadline()
        match controller.state:
            case State.STOPPED:
                return
            case State.PAUSED:
                controller.wait_for_change(PAUSED_CHECK_SECONDS)
            case State.RUNNING:
                try:
                    move_to_random_point(rng)
                    # A move lasts seconds; /pause or /stop may have come in meanwhile.
                    if clicker is not None and controller.state is State.RUNNING:
                        clicker.click_if_due()
                except pyautogui.FailSafeException:
                    controller.stop("mouse pushed into a screen corner (fail-safe)")


def _stop_on_esc(controller: Controller, key: keyboard.Key | keyboard.KeyCode | None) -> None:
    if key == keyboard.Key.esc:
        controller.stop("ESC pressed on the Mac")
