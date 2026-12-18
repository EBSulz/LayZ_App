from collections.abc import AsyncIterator, Awaitable, Callable, Collection
from contextlib import asynccontextmanager
from pathlib import Path

import segno
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from layz.click_pad import ClickPad, Rect
from layz.config import SETTING_DEFAULTS, find_invalid_settings, with_defaults
from layz.env_file import read_env_file, write_env_file
from layz.system import PERMISSIONS, ask_for_permission, granted_permissions, page_scale
from layz.telegram_api import TelegramClient, TelegramError
from layz.timezones import timezone_choices
from layz.ui.log_buffer import LogBuffer
from layz.ui.pairing import CODE_LIFETIME_SECONDS, Pairing, new_pairing_code
from layz.ui.runner import Runner, RunnerError
from layz.ui.site import (
    DOCS_DIR,
    MANUALS,
    MANUALS_DIR,
    STATIC_DIR,
    Manual,
    manual_page,
    site_page,
)

SHUTDOWN_TIMEOUT_SECONDS = 15
SAFE_METHODS = {"GET", "HEAD"}


class ScreenRect(BaseModel):
    """A rectangle on the screen, as the page measures it."""

    x: float
    y: float
    width: float
    height: float

    def to_rect(self, scale: float) -> Rect:
        return Rect(self.x * scale, self.y * scale, self.width * scale, self.height * scale)


class ClickAreaReport(BaseModel):
    window: ScreenRect
    areas: list[ScreenRect]
    problem: str | None = None
    pixel_ratio: float = 1.0  # The page's devicePixelRatio.


class ClickLanded(BaseModel):
    x: float
    y: float
    pixel_ratio: float = 1.0


def create_app(
    runner: Runner,
    click_pad: ClickPad,
    env_path: Path,
    log_buffer: LogBuffer,
    allowed_hosts: Collection[str],
    telegram_client: Callable[[str], TelegramClient] = TelegramClient,
    *,
    request_exit: Callable[[], None],
    check_permissions: Callable[[], dict[str, bool]] = granted_permissions,
    ask_permission: Callable[[str], None] = ask_for_permission,
    screen_scale: Callable[[float], float] = page_scale,
) -> FastAPI:
    pairings: dict[str, Pairing] = {}  # At most one, under "current".

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        runner.shutdown("the UI server shut down", SHUTDOWN_TIMEOUT_SECONDS)

    app = FastAPI(title="LayZ", lifespan=lifespan, docs_url=None, redoc_url=None)

    @app.middleware("http")
    async def accept_only_this_page(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        # Other sites open in the browser can send requests to localhost too. The Host check
        # blocks DNS rebinding; the Origin check blocks cross-site POSTs, such as a forged Start.
        host = request.headers.get("host", "")
        if host not in allowed_hosts:
            return JSONResponse({"detail": "Unknown host."}, status_code=403)
        is_same_origin = request.headers.get("origin") == f"http://{host}"
        if request.method not in SAFE_METHODS and not is_same_origin:
            return JSONResponse({"detail": "Requests must come from the LayZ page."}, 403)
        return await call_next(request)

    @app.get("/", response_class=HTMLResponse)
    def home() -> str:
        return site_page("home.html", "home")

    @app.get("/app", response_class=HTMLResponse)
    def control_panel() -> str:
        return site_page("app.html", "app")

    @app.get("/manuais", response_class=HTMLResponse)
    def manuals() -> str:
        return site_page("manuals.html", "manuals")

    # Before /manuais/{slug}, which would match these paths too.
    @app.get("/manuais/guide.css")
    def manual_styles() -> FileResponse:
        return FileResponse(MANUALS_DIR / "guide.css", media_type="text/css")

    @app.get("/manuais/{slug}.pdf")
    def manual_pdf(slug: str) -> FileResponse:
        manual = find_manual(slug)
        return FileResponse(
            DOCS_DIR / manual.pdf, media_type="application/pdf", filename=manual.pdf
        )

    @app.get("/manuais/{slug}", response_class=HTMLResponse)
    def manual(slug: str) -> str:
        return manual_page(find_manual(slug))

    app.mount("/manuais/images", StaticFiles(directory=MANUALS_DIR / "images"), name="images")
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/api/settings")
    def get_settings() -> dict[str, str]:
        return with_defaults(read_env_file(env_path))

    @app.get("/api/timezones")
    def get_timezones() -> list[dict[str, str]]:
        return timezone_choices()

    @app.put("/api/settings")
    def save_settings(values: dict[str, str]) -> JSONResponse:
        unknown = sorted(set(values) - set(SETTING_DEFAULTS))
        if unknown:
            return JSONResponse({"errors": {key: "Unknown setting." for key in unknown}}, 422)
        values = {key: value.strip() for key, value in values.items()}
        errors = find_invalid_settings(values)
        if errors:
            return JSONResponse({"errors": errors}, 422)
        write_env_file(env_path, values)
        message = "Saved."
        if runner.is_active:
            message += " Stop and start LayZ to use the new settings."
        return JSONResponse({"message": message})

    @app.get("/api/status")
    def get_status() -> dict[str, object]:
        return {**runner.status(), "log": log_buffer.lines(), "permissions": check_permissions()}

    @app.post("/api/permissions/{permission}")
    def ask_for_a_permission(permission: str) -> JSONResponse:
        if permission not in PERMISSIONS:
            return JSONResponse({"detail": "Unknown permission."}, 404)
        ask_permission(permission)
        return JSONResponse({"message": "Turn LayZ on in the System Settings page that opened."})

    @app.post("/api/quit")
    def quit_layz() -> dict[str, str]:
        # The server stops after this answer; its shutdown stops LayZ too (see lifespan).
        request_exit()
        return {"message": "LayZ is closing."}

    @app.put("/api/click-area")
    def report_click_area(report: ClickAreaReport) -> dict[str, str]:
        scale = screen_scale(report.pixel_ratio)
        click_pad.update(
            report.window.to_rect(scale),
            tuple(area.to_rect(scale) for area in report.areas),
            report.problem,
        )
        return {"message": "Noted."}

    @app.post("/api/click-landed")
    def click_landed(click: ClickLanded) -> dict[str, str]:
        scale = screen_scale(click.pixel_ratio)
        click_pad.confirm_click(click.x * scale, click.y * scale)
        return {"message": "Noted."}

    @app.post("/api/pairing")
    def start_pairing() -> JSONResponse:
        if runner.is_active:
            # A running LayZ reads the bot's messages itself, so the code would never show up here.
            return JSONResponse({"detail": "Stop LayZ before connecting Telegram."}, 409)
        token = read_env_file(env_path).get("TELEGRAM_BOT_TOKEN", "").strip()
        if not token:
            return JSONResponse({"detail": "Save the Telegram bot token first."}, 409)
        client = telegram_client(token)
        try:
            bot_username = client.get_bot_username()
        except TelegramError as error:
            return JSONResponse({"detail": f"Telegram refused the bot token. {error}"}, 409)
        code = new_pairing_code()
        pairing = Pairing(client, bot_username, code)
        pairings["current"] = pairing
        return JSONResponse(
            {
                "link": pairing.link,
                "code": code,
                "bot": f"@{bot_username}",
                "qr_svg": segno.make(pairing.link, error="m").svg_inline(scale=5, border=2),
                "expires_in_minutes": CODE_LIFETIME_SECONDS // 60,
            }
        )

    @app.post("/api/pairing/check")
    def check_pairing() -> JSONResponse:
        pairing = pairings.get("current")
        if pairing is None:
            return JSONResponse({"detail": "Press Connect Telegram first."}, 409)
        try:
            status = pairing.check()
        except TelegramError as error:
            return JSONResponse({"state": "waiting", "warning": str(error)})
        if status.state == "connected":
            write_env_file(env_path, {"TELEGRAM_CHAT_ID": str(status.chat_id)})
            del pairings["current"]
        return JSONResponse({"state": status.state, "chat_id": status.chat_id, "name": status.name})

    def run_action(action: Callable[[], str]) -> JSONResponse:
        try:
            return JSONResponse({"message": action()})
        except RunnerError as error:
            return JSONResponse({"detail": str(error)}, 409)

    @app.post("/api/start")
    def start() -> JSONResponse:
        return run_action(runner.start)

    @app.post("/api/pause")
    def pause() -> JSONResponse:
        return run_action(runner.pause)

    @app.post("/api/resume")
    def resume() -> JSONResponse:
        return run_action(runner.resume)

    @app.post("/api/stop")
    def stop() -> JSONResponse:
        return run_action(lambda: runner.stop("Stop button in the UI"))

    return app


def find_manual(slug: str) -> Manual:
    if slug not in MANUALS:
        raise HTTPException(404, "No such manual.")
    return MANUALS[slug]
