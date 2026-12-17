from typing import Any

import requests

API_URL = "https://api.telegram.org/bot{token}/{method}"


class TelegramError(Exception):
    pass


class TelegramClient:
    """Minimal client for the few Bot API methods LayZ needs."""

    def __init__(self, token: str, session: requests.Session | None = None) -> None:
        self._token = token
        self._session = session or requests.Session()

    def get_updates(self, offset: int | None, timeout_seconds: int) -> list[dict[str, Any]]:
        params: dict[str, int] = {"timeout": timeout_seconds}
        if offset is not None:
            params["offset"] = offset
        # The HTTP timeout must outlast Telegram's long-poll wait.
        return self._call("getUpdates", params, http_timeout=timeout_seconds + 10)

    def get_bot_username(self) -> str:
        return self._call("getMe", {}, http_timeout=10)["username"]

    def send_message(self, chat_id: int, text: str) -> None:
        self._call("sendMessage", {"chat_id": chat_id, "text": text}, http_timeout=10)

    def _call(self, method: str, params: dict[str, Any], http_timeout: float) -> Any:
        url = API_URL.format(token=self._token, method=method)
        try:
            response = self._session.post(url, json=params, timeout=http_timeout)
            response.raise_for_status()
            return response.json()["result"]
        except (requests.RequestException, ValueError, KeyError) as error:
            # requests puts the URL, and so the bot token, in its error messages.
            message = str(error).replace(self._token, "<token>")
            raise TelegramError(f"{method} failed: {message}") from None
