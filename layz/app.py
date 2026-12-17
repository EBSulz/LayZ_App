import logging
import random
from datetime import datetime

import pyautogui
from pynput import keyboard

from layz.bot import TelegramBot
from layz.commands import HELP, handle_command
from layz.config import Settings
from layz.controller import Controller, State
from layz.keep_awake import KeepDisplayAwake
from layz.mouse import move_to_random_point
from layz.schedule import pick_stop_deadline
from layz.screen import is_screen_locked
from layz.telegram_api import TelegramClient

logger = logging.getLogger(__name__)

PAUSED_CHECK_SECONDS = 1.0


def run(settings: Settings) -> None:
    def now() -> datetime:
        return datetime.now(settings.timezone)

    rng = random.Random()
    deadline = pick_stop_deadline(now(), settings.stop_at, settings.stop_jitter_minutes, rng)
    controller = Controller(now, is_screen_locked, deadline)
    bot = TelegramBot(
        TelegramClient(settings.telegram_bot_token),
        settings.telegram_chat_id,
        lambda text: handle_command(controller, text),
    )
    esc_listener = keyboard.Listener(on_press=lambda key: _stop_on_esc(controller, key))

    esc_listener.start()
    bot.start()
    bot.notify(f"LayZ started.\n{controller.status()}\n\n{HELP}")
    logger.info("LayZ started. Auto-stop at %s. Press ESC to quit.", f"{deadline:%H:%M}")
    try:
        # Paused or running, the screen must stay unlocked so /resume keeps working.
        with KeepDisplayAwake():
            _move_until_stopped(controller, rng)
    except KeyboardInterrupt:
        controller.stop("Ctrl+C on the Mac")
    finally:
        esc_listener.stop()
        bot.notify(f"LayZ stopped: {controller.stop_reason}.")
        bot.stop()
        logger.info("LayZ stopped: %s.", controller.stop_reason)


def _move_until_stopped(controller: Controller, rng: random.Random) -> None:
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
                except pyautogui.FailSafeException:
                    controller.stop("mouse pushed into a screen corner (fail-safe)")


def _stop_on_esc(controller: Controller, key: keyboard.Key | keyboard.KeyCode | None) -> None:
    if key == keyboard.Key.esc:
        controller.stop("ESC pressed on the Mac")
