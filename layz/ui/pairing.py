"""Finds the owner's chat id through Telegram, so nobody needs the command line for it."""

import secrets
import string
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

CODE_LIFETIME_SECONDS = 600
CODE_LENGTH = 10
CODE_ALPHABET = string.ascii_letters + string.digits
CONNECTED_MESSAGE = "Connected! LayZ will send its messages to this chat."


class PairingClient(Protocol):
    def get_updates(self, offset: int | None, timeout_seconds: int) -> list[dict[str, Any]]: ...

    def send_message(self, chat_id: int, text: str) -> None: ...


@dataclass(frozen=True)
class PairingStatus:
    state: str  # "waiting", "connected" or "expired"
    chat_id: int | None = None
    name: str | None = None


def new_pairing_code() -> str:
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))


class Pairing:
    """One attempt: the owner opens the bot with a one-time code, and LayZ notes their chat.

    The code is what tells the owner apart from anyone else who writes to the bot meanwhile.
    """

    def __init__(
        self,
        client: PairingClient,
        bot_username: str,
        code: str,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._client = client
        self._code = code
        self._clock = clock
        self._expires_at = clock() + CODE_LIFETIME_SECONDS
        self._offset: int | None = None
        self._lock = threading.Lock()
        self._status = PairingStatus("waiting")
        # Telegram's deep link: tapping Start sends "/start <code>" to the bot.
        self.link = f"https://t.me/{bot_username}?start={code}"

    def check(self) -> PairingStatus:
        """Looks once for the code among the bot's new messages; never waits."""
        with self._lock:
            if self._status.state == "waiting" and self._clock() >= self._expires_at:
                self._status = PairingStatus("expired")
            if self._status.state != "waiting":
                return self._status
            for update in self._client.get_updates(self._offset, timeout_seconds=0):
                self._offset = update["update_id"] + 1
                message = update.get("message") or {}
                if self._carries_code(message.get("text") or ""):
                    chat = message["chat"]
                    self._status = PairingStatus("connected", chat["id"], chat.get("first_name"))
                    self._client.send_message(chat["id"], CONNECTED_MESSAGE)
                    break
            return self._status

    def _carries_code(self, text: str) -> bool:
        # The deep link sends "/start <code>"; someone may also type the code by hand.
        return text.strip() in (f"/start {self._code}", self._code)
