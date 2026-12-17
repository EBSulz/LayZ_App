import logging
import threading
from collections.abc import Callable

from layz.telegram_api import TelegramClient, TelegramError

logger = logging.getLogger(__name__)

LONG_POLL_SECONDS = 25
RETRY_SECONDS = 5


class TelegramBot:
    """Polls Telegram in a background thread and answers only the owner's chat."""

    def __init__(
        self,
        client: TelegramClient,
        owner_chat_id: int,
        handle_text: Callable[[str], str | None],
    ) -> None:
        self._client = client
        self._owner_chat_id = owner_chat_id
        self._handle_text = handle_text
        self._offset: int | None = None
        self._stopping = threading.Event()
        # Daemon thread: a long poll in progress must not keep the app alive after it stops.
        self._thread = threading.Thread(target=self._poll_forever, name="telegram-bot", daemon=True)

    def start(self) -> None:
        self._skip_pending_updates()
        self._thread.start()

    def stop(self) -> None:
        self._stopping.set()

    def wait_until_stopped(self, timeout: float) -> None:
        """Waits for the long poll in progress to end, so a new bot can poll without a conflict."""
        if self._thread.is_alive():
            self._thread.join(timeout)

    def notify(self, text: str) -> None:
        try:
            self._client.send_message(self._owner_chat_id, text)
        except TelegramError as error:
            logger.warning("Could not send a Telegram message: %s", error)

    def poll_once(self, timeout_seconds: int) -> None:
        for update in self._client.get_updates(self._offset, timeout_seconds):
            self._offset = update["update_id"] + 1
            message = update.get("message") or {}
            text = message.get("text")
            if text is None:
                continue
            chat_id = message["chat"]["id"]
            if chat_id != self._owner_chat_id:
                logger.warning("Ignored a message from chat %s, which is not the owner.", chat_id)
                continue
            reply = self._handle_text(text)
            if reply:
                self.notify(reply)

    def _skip_pending_updates(self) -> None:
        # Commands sent while LayZ was not running, such as an old /stop, must not run now.
        try:
            pending = self._client.get_updates(offset=None, timeout_seconds=0)
        except TelegramError as error:
            logger.warning("Could not read pending Telegram messages: %s", error)
            return
        if pending:
            self._offset = pending[-1]["update_id"] + 1

    def _poll_forever(self) -> None:
        while not self._stopping.is_set():
            try:
                self.poll_once(LONG_POLL_SECONDS)
            except TelegramError as error:
                logger.warning("Telegram polling failed, retrying in %ss: %s", RETRY_SECONDS, error)
                self._stopping.wait(RETRY_SECONDS)
