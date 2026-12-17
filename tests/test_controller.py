from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from layz.commands import HELP, handle_command
from layz.controller import Controller, State

LISBON = ZoneInfo("Europe/Lisbon")
START = datetime(2026, 12, 17, 14, 0, tzinfo=LISBON)
DEADLINE = datetime(2026, 12, 17, 18, 17, tzinfo=LISBON)


class FakeClock:
    def __init__(self) -> None:
        self.now = START

    def __call__(self) -> datetime:
        return self.now

    def advance(self, minutes: int) -> None:
        self.now += timedelta(minutes=minutes)


class FakeScreen:
    def __init__(self) -> None:
        self.locked = False

    def __call__(self) -> bool:
        return self.locked


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def screen() -> FakeScreen:
    return FakeScreen()


@pytest.fixture
def controller(clock: FakeClock, screen: FakeScreen) -> Controller:
    return Controller(clock, screen, DEADLINE)


def test_starts_running(controller: Controller) -> None:
    assert controller.state is State.RUNNING


def test_pause_then_resume(controller: Controller, clock: FakeClock) -> None:
    clock.advance(5)
    assert handle_command(controller, "/pause") == "Paused at 14:05."
    assert controller.state is State.PAUSED

    clock.advance(3)
    assert handle_command(controller, "/resume") == "Resumed at 14:08."
    assert controller.state is State.RUNNING


def test_resume_refused_while_screen_is_locked(controller: Controller, screen: FakeScreen) -> None:
    handle_command(controller, "/pause")
    screen.locked = True

    reply = handle_command(controller, "/resume")

    assert "locked" in reply
    assert controller.state is State.PAUSED


def test_pause_twice_and_resume_while_running_are_no_ops(controller: Controller) -> None:
    assert handle_command(controller, "/resume") == "Already running."
    handle_command(controller, "/pause")
    assert handle_command(controller, "/pause") == "Already paused."


def test_status_shows_state_duration_and_deadline(controller: Controller, clock: FakeClock) -> None:
    handle_command(controller, "/pause")
    clock.advance(7)

    reply = handle_command(controller, "/status")

    assert "Paused since 14:00 (7 min)" in reply
    assert "Auto-stop at 18:17" in reply


def test_stop_command_stops_without_reply(controller: Controller) -> None:
    assert handle_command(controller, "/stop") is None
    assert controller.state is State.STOPPED
    assert controller.stop_reason == "/stop from Telegram"


def test_nothing_resumes_after_stop(controller: Controller) -> None:
    controller.stop("ESC pressed on the Mac")

    assert handle_command(controller, "/resume") == "Already stopped."
    controller.stop("another reason")
    assert controller.stop_reason == "ESC pressed on the Mac"


def test_stops_once_the_deadline_passes(controller: Controller, clock: FakeClock) -> None:
    clock.now = DEADLINE - timedelta(minutes=1)
    controller.stop_if_past_deadline()
    assert controller.state is State.RUNNING

    clock.now = DEADLINE
    controller.stop_if_past_deadline()
    assert controller.state is State.STOPPED
    assert controller.stop_reason == "reached the auto-stop time 18:17"


@pytest.mark.parametrize("text", ["/PAUSE", "/pause@LayZBot", "  /pause now "])
def test_command_variants_are_understood(controller: Controller, text: str) -> None:
    handle_command(controller, text)
    assert controller.state is State.PAUSED


@pytest.mark.parametrize("text", ["/start", "/help", "hello", ""])
def test_unknown_text_gets_help(controller: Controller, text: str) -> None:
    assert handle_command(controller, text) == HELP
    assert controller.state is State.RUNNING
