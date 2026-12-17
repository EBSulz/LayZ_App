from typing import Any

import pytest
import requests

from layz.bot import TelegramBot
from layz.telegram_api import TelegramClient, TelegramError

OWNER = 111
STRANGER = 999


def text_update(update_id: int, chat_id: int, text: str) -> dict[str, Any]:
    return {"update_id": update_id, "message": {"chat": {"id": chat_id}, "text": text}}


class FakeClient:
    def __init__(self, batches: list[list[dict[str, Any]]]) -> None:
        self.batches = batches
        self.offsets: list[int | None] = []
        self.sent: list[tuple[int, str]] = []

    def get_updates(self, offset: int | None, timeout_seconds: int) -> list[dict[str, Any]]:
        self.offsets.append(offset)
        return self.batches.pop(0) if self.batches else []

    def send_message(self, chat_id: int, text: str) -> None:
        self.sent.append((chat_id, text))


def make_bot(client: FakeClient, received: list[str]) -> TelegramBot:
    def handle(text: str) -> str:
        received.append(text)
        return f"ok {text}"

    return TelegramBot(client, OWNER, handle)  # type: ignore[arg-type]


def test_answers_the_owner() -> None:
    client = FakeClient([[text_update(1, OWNER, "/pause")]])
    received: list[str] = []

    make_bot(client, received).poll_once(timeout_seconds=0)

    assert received == ["/pause"]
    assert client.sent == [(OWNER, "ok /pause")]


def test_ignores_other_chats() -> None:
    client = FakeClient([[text_update(1, STRANGER, "/stop")]])
    received: list[str] = []

    make_bot(client, received).poll_once(timeout_seconds=0)

    assert received == []
    assert client.sent == []


def test_ignores_updates_without_text() -> None:
    client = FakeClient([[{"update_id": 1, "edited_message": {}}, {"update_id": 2, "message": {}}]])
    received: list[str] = []

    make_bot(client, received).poll_once(timeout_seconds=0)

    assert received == []


def test_confirms_each_update_with_the_next_offset() -> None:
    client = FakeClient([[text_update(5, OWNER, "/status")], []])
    bot = make_bot(client, [])

    bot.poll_once(timeout_seconds=0)
    bot.poll_once(timeout_seconds=0)

    assert client.offsets == [None, 6]


def test_start_skips_commands_sent_before_launch(monkeypatch: pytest.MonkeyPatch) -> None:
    client = FakeClient([[text_update(7, OWNER, "/stop")], []])
    received: list[str] = []
    bot = make_bot(client, received)
    monkeypatch.setattr("layz.bot.threading.Thread.start", lambda thread: None)

    bot.start()
    bot.poll_once(timeout_seconds=0)

    assert received == []
    assert client.offsets == [None, 8]


def test_client_errors_hide_the_token() -> None:
    class FailingSession(requests.Session):
        def post(self, url: str, **kwargs: Any) -> requests.Response:  # type: ignore[override]
            raise requests.ConnectionError(f"cannot reach {url}")

    client = TelegramClient("123:secret", session=FailingSession())

    with pytest.raises(TelegramError) as error:
        client.send_message(OWNER, "hi")

    assert "secret" not in str(error.value)
    assert "<token>" in str(error.value)
