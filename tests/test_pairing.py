from typing import Any

from layz.ui.pairing import (
    CODE_LENGTH,
    CODE_LIFETIME_SECONDS,
    CONNECTED_MESSAGE,
    Pairing,
    new_pairing_code,
)

CODE = "Ab3dE6gH9k"
OWNER = 111
STRANGER = 999


def message(update_id: int, chat_id: int, text: str) -> dict[str, Any]:
    chat = {"id": chat_id, "first_name": "Maria" if chat_id == OWNER else "Eve"}
    return {"update_id": update_id, "message": {"chat": chat, "text": text}}


class FakeClient:
    def __init__(self) -> None:
        self.pending: list[dict[str, Any]] = []
        self.offsets: list[int | None] = []
        self.sent: list[tuple[int, str]] = []

    def get_updates(self, offset: int | None, timeout_seconds: int) -> list[dict[str, Any]]:
        assert timeout_seconds == 0
        self.offsets.append(offset)
        updates, self.pending = self.pending, []
        return updates

    def send_message(self, chat_id: int, text: str) -> None:
        self.sent.append((chat_id, text))


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def make_pairing(client: FakeClient, clock: FakeClock | None = None) -> Pairing:
    return Pairing(client, "layz_maria_bot", CODE, clock or FakeClock())


def test_codes_are_random_and_fit_a_telegram_deep_link() -> None:
    codes = {new_pairing_code() for _ in range(50)}

    assert len(codes) == 50
    assert all(len(code) == CODE_LENGTH and code.isalnum() for code in codes)


def test_link_opens_the_bot_with_the_code() -> None:
    assert make_pairing(FakeClient()).link == f"https://t.me/layz_maria_bot?start={CODE}"


def test_waits_until_the_code_arrives() -> None:
    client = FakeClient()
    pairing = make_pairing(client)

    assert pairing.check().state == "waiting"

    client.pending = [message(5, OWNER, f"/start {CODE}")]
    status = pairing.check()

    assert (status.state, status.chat_id, status.name) == ("connected", OWNER, "Maria")
    assert client.sent == [(OWNER, CONNECTED_MESSAGE)]


def test_a_code_typed_by_hand_also_works() -> None:
    client = FakeClient()
    client.pending = [message(5, OWNER, f"  {CODE} ")]

    assert make_pairing(client).check().chat_id == OWNER


def test_messages_without_the_code_are_ignored() -> None:
    client = FakeClient()
    pairing = make_pairing(client)
    client.pending = [message(5, STRANGER, "/start"), message(6, STRANGER, "/start wrongcode")]

    assert pairing.check().state == "waiting"
    client.pending = [message(7, OWNER, f"/start {CODE}")]

    assert pairing.check().chat_id == OWNER
    assert client.offsets == [None, 7]
    assert client.sent == [(OWNER, CONNECTED_MESSAGE)]


def test_the_code_expires() -> None:
    client = FakeClient()
    clock = FakeClock()
    pairing = make_pairing(client, clock)

    clock.now += CODE_LIFETIME_SECONDS
    client.pending = [message(5, OWNER, f"/start {CODE}")]

    assert pairing.check().state == "expired"
    assert client.sent == []
