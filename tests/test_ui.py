import random
import time as clock_time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from layz.click_pad import ClickPad, Rect
from layz.config import Settings
from layz.controller import Controller, State
from layz.telegram_api import TelegramError
from layz.ui.log_buffer import LogBuffer
from layz.ui.runner import Runner, RunnerError
from layz.ui.server import create_app
from layz.ui.site import MANUALS

LISBON = ZoneInfo("Europe/Lisbon")
AFTERNOON = datetime(2026, 12, 17, 14, 0, tzinfo=LISBON)
DEADLINE = datetime(2026, 12, 17, 18, 17, tzinfo=LISBON)
HOST = "127.0.0.1:8765"
PAGE_ORIGIN = {"Origin": f"http://{HOST}"}
VALID_ENV = "TELEGRAM_BOT_TOKEN=123:abc\nTELEGRAM_CHAT_ID=42\nLAYZ_STOP_AT=18:00\n"


class FakeSession:
    """Runs until stopped, without touching the mouse, the keyboard or Telegram."""

    clicks_status = "Clicks off."

    def __init__(self, settings: Settings, click_pad: ClickPad) -> None:
        self.settings = settings
        self.controller = Controller(lambda: AFTERNOON, lambda: False, DEADLINE)

    def run(self) -> None:
        while self.controller.state is not State.STOPPED:
            self.controller.wait_for_change(0.05)

    def wait_until_bot_stopped(self, timeout: float) -> None:
        pass


class CrashingSession(FakeSession):
    def run(self) -> None:
        raise RuntimeError("boom")


def wait_for_state(runner: Runner, state: str) -> None:
    for _ in range(100):
        if runner.status()["state"] == state:
            return
        clock_time.sleep(0.01)
    raise AssertionError(f"State stayed {runner.status()['state']}, expected {state}.")


@pytest.fixture
def env_path(tmp_path: Path) -> Path:
    path = tmp_path / ".env"
    path.write_text(VALID_ENV)
    return path


def make_runner(
    env_path: Path,
    now: datetime = AFTERNOON,
    session=FakeSession,
    click_pad: ClickPad | None = None,
) -> Runner:
    return Runner(
        env_path,
        click_pad or ClickPad(),
        session_factory=session,
        clock=lambda tz: now.astimezone(tz),
    )


def test_runner_starts_pauses_resumes_and_stops(env_path: Path) -> None:
    runner = make_runner(env_path)
    assert runner.status()["state"] == "not started"

    assert runner.start() == "LayZ started."
    assert runner.status()["state"] == "running"
    assert runner.status()["clicks"] == "Clicks off."
    assert runner.pause() == "Paused at 14:00."
    assert runner.resume() == "Resumed at 14:00."
    runner.stop("Stop button in the UI")

    wait_for_state(runner, "stopped")
    assert runner.status()["reason"] == "Stop button in the UI"
    assert not runner.is_active


def test_runner_can_start_again_after_a_stop(env_path: Path) -> None:
    runner = make_runner(env_path)
    runner.start()
    runner.stop("test")
    wait_for_state(runner, "stopped")

    runner.start()

    assert runner.status()["state"] == "running"
    runner.shutdown("test", timeout=1)


def test_runner_refuses_a_second_start(env_path: Path) -> None:
    runner = make_runner(env_path)
    runner.start()

    with pytest.raises(RunnerError, match="already running"):
        runner.start()
    runner.shutdown("test", timeout=1)


def test_runner_starts_without_telegram(tmp_path: Path) -> None:
    runner = make_runner(tmp_path / ".env")

    runner.start()

    assert runner.status()["state"] == "running"
    runner.shutdown("test", timeout=1)


def test_runner_refuses_to_start_with_half_a_telegram_setup(tmp_path: Path) -> None:
    env_path = tmp_path / ".env"
    env_path.write_text("TELEGRAM_BOT_TOKEN=123:abc\n")
    runner = make_runner(env_path)

    with pytest.raises(RunnerError, match="TELEGRAM_CHAT_ID is missing"):
        runner.start()


def test_runner_refuses_to_start_after_the_stop_time(env_path: Path) -> None:
    runner = make_runner(env_path, now=datetime(2026, 12, 17, 18, 5, tzinfo=LISBON))

    with pytest.raises(RunnerError, match="past today's stop time"):
        runner.start()


def test_runner_commands_need_a_running_session(env_path: Path) -> None:
    runner = make_runner(env_path)

    with pytest.raises(RunnerError, match="not running"):
        runner.pause()


def test_a_crashed_session_shows_as_stopped(env_path: Path) -> None:
    runner = make_runner(env_path, session=CrashingSession)

    runner.start()

    wait_for_state(runner, "stopped")
    assert "crashed" in (runner.status()["reason"] or "")


@pytest.fixture
def click_pad() -> ClickPad:
    return ClickPad()


class FakeTelegram:
    """Stands in for TelegramClient: one bot, messages queued by the test."""

    def __init__(self) -> None:
        self.tokens: list[str] = []
        self.pending: list[dict] = []
        self.sent: list[tuple[int, str]] = []
        self.refuse_token = False

    def __call__(self, token: str) -> FakeTelegram:
        self.tokens.append(token)
        return self

    def get_bot_username(self) -> str:
        if self.refuse_token:
            raise TelegramError("getMe failed: 401 Unauthorized")
        return "layz_maria_bot"

    def get_updates(self, offset: int | None, timeout_seconds: int) -> list[dict]:
        updates, self.pending = self.pending, []
        return updates

    def send_message(self, chat_id: int, text: str) -> None:
        self.sent.append((chat_id, text))


@pytest.fixture
def telegram() -> FakeTelegram:
    return FakeTelegram()


class FakeSystem:
    """Stands in for the operating system: permissions, screen units and the server's exit."""

    def __init__(self) -> None:
        self.permissions = {"accessibility": True, "input_monitoring": True}
        self.asked: list[str] = []
        self.exit_requested = False
        self.scales_by_pixel_ratio = False  # True on Windows, False on macOS.

    def request_exit(self) -> None:
        self.exit_requested = True

    def screen_scale(self, pixel_ratio: float) -> float:
        return pixel_ratio if self.scales_by_pixel_ratio else 1.0


@pytest.fixture
def system() -> FakeSystem:
    return FakeSystem()


@pytest.fixture
def client(
    env_path: Path, click_pad: ClickPad, telegram: FakeTelegram, system: FakeSystem
) -> TestClient:
    log_buffer = LogBuffer(10)
    runner = make_runner(env_path, click_pad=click_pad)
    app = create_app(
        runner,
        click_pad,
        env_path,
        log_buffer,
        allowed_hosts={HOST},
        telegram_client=telegram,
        request_exit=system.request_exit,
        check_permissions=lambda: dict(system.permissions),
        ask_permission=system.asked.append,
        screen_scale=system.screen_scale,
    )
    with TestClient(app, base_url=f"http://{HOST}") as test_client:
        yield test_client


@pytest.mark.parametrize(
    ("path", "title", "current_link"),
    [
        ("/", "<title>LayZ</title>", '<a href="/" aria-current="page">'),
        ("/app", "<title>LayZ · Painel</title>", '<a href="/app" aria-current="page">'),
        ("/manuais", "<title>LayZ · Manuais</title>", '<a href="/manuais" aria-current="page">'),
    ],
)
def test_site_pages_are_served_with_the_top_bar_marking_their_tab(
    client: TestClient, path: str, title: str, current_link: str
) -> None:
    response = client.get(path)

    assert response.status_code == 200
    assert title in response.text
    assert '<nav class="site-nav"' in response.text
    assert response.text.count('aria-current="page"') == 1
    assert current_link in response.text


@pytest.mark.parametrize("slug", sorted(MANUALS))
def test_every_manual_is_served_under_the_manuals_tab(client: TestClient, slug: str) -> None:
    response = client.get(f"/manuais/{slug}")

    assert response.status_code == 200
    assert '<a href="/manuais" aria-current="page">' in response.text
    assert '<link rel="stylesheet" href="guide.css">' in response.text


@pytest.mark.parametrize("slug", sorted(MANUALS))
def test_every_manual_has_its_pdf(client: TestClient, slug: str) -> None:
    response = client.get(f"/manuais/{slug}.pdf")

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")
    assert MANUALS[slug].pdf in response.headers["content-disposition"]


def test_manual_styles_and_images_are_served(client: TestClient) -> None:
    assert client.get("/manuais/guide.css").headers["content-type"].startswith("text/css")
    assert client.get("/manuais/images/layz-control.png").headers["content-type"] == "image/png"
    assert client.get("/static/nav.css").status_code == 200


@pytest.mark.parametrize(
    "path", ["/manuais/unknown", "/manuais/unknown.pdf", "/manuais/..%2F..%2Fpyproject.toml"]
)
def test_only_listed_manuals_are_served(client: TestClient, path: str) -> None:
    assert client.get(path).status_code == 404


def test_settings_include_defaults_for_missing_values(client: TestClient) -> None:
    settings = client.get("/api/settings").json()

    assert settings["TELEGRAM_BOT_TOKEN"] == "123:abc"
    assert settings["LAYZ_TIMEZONE"] == "Europe/Lisbon"
    assert settings["LAYZ_STOP_JITTER_MINUTES"] == "30"


def test_saving_valid_settings_writes_the_env_file(client: TestClient, env_path: Path) -> None:
    response = client.put(
        "/api/settings",
        json={"TELEGRAM_CHAT_ID": " 99 ", "LAYZ_STOP_AT": "17:30"},
        headers=PAGE_ORIGIN,
    )

    assert response.status_code == 200
    assert response.json() == {"message": "Saved."}
    assert "TELEGRAM_CHAT_ID=99\n" in env_path.read_text()
    assert "LAYZ_STOP_AT=17:30\n" in env_path.read_text()


def test_invalid_settings_are_reported_per_field_and_not_saved(
    client: TestClient, env_path: Path
) -> None:
    response = client.put(
        "/api/settings",
        json={"TELEGRAM_CHAT_ID": "abc", "LAYZ_TIMEZONE": "Mars/Base", "LAYZ_STOP_AT": "17:00"},
        headers=PAGE_ORIGIN,
    )

    assert response.status_code == 422
    assert set(response.json()["errors"]) == {"TELEGRAM_CHAT_ID", "LAYZ_TIMEZONE"}
    assert env_path.read_text() == VALID_ENV


def test_unknown_settings_are_refused(client: TestClient, env_path: Path) -> None:
    response = client.put("/api/settings", json={"PATH": "/tmp"}, headers=PAGE_ORIGIN)

    assert response.status_code == 422
    assert env_path.read_text() == VALID_ENV


def test_buttons_drive_layz_and_status_follows(client: TestClient) -> None:
    assert client.post("/api/start", headers=PAGE_ORIGIN).json() == {"message": "LayZ started."}
    assert client.get("/api/status").json()["state"] == "running"

    saved = client.put("/api/settings", json={"LAYZ_STOP_AT": "17:00"}, headers=PAGE_ORIGIN)
    assert "Stop and start LayZ" in saved.json()["message"]

    assert client.post("/api/pause", headers=PAGE_ORIGIN).status_code == 200
    assert client.get("/api/status").json()["state"] == "paused"
    assert client.post("/api/stop", headers=PAGE_ORIGIN).status_code == 200


def test_status_reports_missing_permissions(client: TestClient, system: FakeSystem) -> None:
    system.permissions["input_monitoring"] = False

    permissions = client.get("/api/status").json()["permissions"]

    assert permissions == {"accessibility": True, "input_monitoring": False}


def test_the_page_can_ask_for_each_known_permission(client: TestClient, system: FakeSystem) -> None:
    for permission in ("accessibility", "input_monitoring"):
        assert client.post(f"/api/permissions/{permission}", headers=PAGE_ORIGIN).status_code == 200

    assert client.post("/api/permissions/camera", headers=PAGE_ORIGIN).status_code == 404
    assert system.asked == ["accessibility", "input_monitoring"]


def test_quit_asks_the_server_to_exit(client: TestClient, system: FakeSystem) -> None:
    response = client.post("/api/quit", headers=PAGE_ORIGIN)

    assert response.json() == {"message": "LayZ is closing."}
    assert system.exit_requested


def test_quit_from_another_site_is_refused(client: TestClient, system: FakeSystem) -> None:
    response = client.post("/api/quit", headers={"Origin": "http://evil.example"})

    assert response.status_code == 403
    assert not system.exit_requested


def test_commands_without_a_session_are_conflicts(client: TestClient) -> None:
    response = client.post("/api/resume", headers=PAGE_ORIGIN)

    assert response.status_code == 409
    assert response.json() == {"detail": "LayZ is not running."}


@pytest.mark.parametrize("headers", [{}, {"Origin": "https://evil.example"}])
def test_changes_from_other_sites_are_refused(client: TestClient, headers: dict) -> None:
    assert client.post("/api/start", headers=headers).status_code == 403
    assert client.put("/api/settings", json={}, headers=headers).status_code == 403
    assert client.get("/api/status").json()["state"] == "not started"


def test_unknown_hosts_are_refused(client: TestClient) -> None:
    response = client.get("/api/settings", headers={"Host": "evil.example:8765"})

    assert response.status_code == 403


def test_timezone_choices_are_served_with_labels(client: TestClient) -> None:
    timezones = client.get("/api/timezones").json()

    assert {"value": "America/Sao_Paulo", "label": "UTC−03:00 · Brasília"} in timezones
    assert {"value": "Europe/Lisbon", "label": "UTC+00:00 · Lisbon"} in timezones


def test_the_page_reports_where_to_click(client: TestClient, click_pad: ClickPad) -> None:
    report = {
        "window": {"x": 0, "y": 0, "width": 1920, "height": 1080},
        "areas": [{"x": 24, "y": 120, "width": 500, "height": 800}],
        "problem": None,
    }

    assert client.put("/api/click-area", json=report, headers=PAGE_ORIGIN).status_code == 200
    assert click_pad.is_page_window(Rect(0, 0, 1920, 1080))


def test_the_page_confirms_clicks_that_land_on_it(client: TestClient, click_pad: ClickPad) -> None:
    click_pad.expect_click(100, 500)

    response = client.post("/api/click-landed", json={"x": 101, "y": 499}, headers=PAGE_ORIGIN)

    assert response.status_code == 200
    assert click_pad.wait_for_click_to_land(0)


def test_page_pixels_become_screen_pixels_with_the_display_scale(
    client: TestClient, click_pad: ClickPad, system: FakeSystem
) -> None:
    system.scales_by_pixel_ratio = True
    report = {
        "window": {"x": -8, "y": -8, "width": 1296, "height": 736},
        "areas": [{"x": 24, "y": 120, "width": 200, "height": 400}],
        "problem": None,
        "pixel_ratio": 1.5,
    }

    client.put("/api/click-area", json=report, headers=PAGE_ORIGIN)
    x, y = click_pad.pick_point(random.Random(0))
    click_pad.expect_click(x, y)
    client.post(
        "/api/click-landed",
        json={"x": x / 1.5, "y": y / 1.5, "pixel_ratio": 1.5},
        headers=PAGE_ORIGIN,
    )

    assert click_pad.is_page_window(Rect(-12, -12, 1944, 1104))
    assert 36 <= x <= 336 and 180 <= y <= 780
    assert click_pad.wait_for_click_to_land(0)


def test_screen_points_need_no_scale_on_macos(
    client: TestClient, click_pad: ClickPad, system: FakeSystem
) -> None:
    report = {
        "window": {"x": 0, "y": 25, "width": 1440, "height": 875},
        "areas": [{"x": 24, "y": 120, "width": 200, "height": 400}],
        "problem": None,
        "pixel_ratio": 2,
    }

    client.put("/api/click-area", json=report, headers=PAGE_ORIGIN)

    assert click_pad.is_page_window(Rect(0, 25, 1440, 875))


def test_pairing_saves_the_chat_id_of_whoever_sends_the_code(
    client: TestClient, env_path: Path, telegram: FakeTelegram
) -> None:
    env_path.write_text("TELEGRAM_BOT_TOKEN=123:abc\nTELEGRAM_CHAT_ID=\n")

    started = client.post("/api/pairing", headers=PAGE_ORIGIN).json()

    assert telegram.tokens == ["123:abc"]
    assert started["link"] == f"https://t.me/layz_maria_bot?start={started['code']}"
    assert started["qr_svg"].startswith("<svg")
    check = client.post("/api/pairing/check", headers=PAGE_ORIGIN).json()
    assert check["state"] == "waiting"

    telegram.pending = [
        {"update_id": 1, "message": {"chat": {"id": 999}, "text": "hello"}},
        {
            "update_id": 2,
            "message": {
                "chat": {"id": 42, "first_name": "Maria"},
                "text": f"/start {started['code']}",
            },
        },
    ]
    check = client.post("/api/pairing/check", headers=PAGE_ORIGIN).json()

    assert check == {"state": "connected", "chat_id": 42, "name": "Maria"}
    assert "TELEGRAM_CHAT_ID=42\n" in env_path.read_text()
    assert [chat for chat, _ in telegram.sent] == [42]


def test_pairing_needs_a_saved_token(client: TestClient, env_path: Path) -> None:
    env_path.write_text("TELEGRAM_CHAT_ID=\n")

    response = client.post("/api/pairing", headers=PAGE_ORIGIN)

    assert response.status_code == 409
    assert response.json()["detail"] == "Save the Telegram bot token first."


def test_pairing_reports_a_refused_token(client: TestClient, telegram: FakeTelegram) -> None:
    telegram.refuse_token = True

    response = client.post("/api/pairing", headers=PAGE_ORIGIN)

    assert response.status_code == 409
    assert "refused the bot token" in response.json()["detail"]


def test_pairing_waits_for_layz_to_stop(client: TestClient) -> None:
    client.post("/api/start", headers=PAGE_ORIGIN)

    response = client.post("/api/pairing", headers=PAGE_ORIGIN)

    assert response.status_code == 409
    assert response.json()["detail"] == "Stop LayZ before connecting Telegram."
    client.post("/api/stop", headers=PAGE_ORIGIN)


def test_pairing_check_before_start_is_a_conflict(client: TestClient) -> None:
    assert client.post("/api/pairing/check", headers=PAGE_ORIGIN).status_code == 409
