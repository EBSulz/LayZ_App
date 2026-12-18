"""Builds the LayZ web server, for `make ui` and for the Mac and Windows apps alike."""

import logging
import socket
import threading
import time
import webbrowser
from logging.handlers import RotatingFileHandler
from pathlib import Path

import uvicorn

from layz.click_pad import ClickPad
from layz.ui.log_buffer import LogBuffer
from layz.ui.runner import Runner
from layz.ui.server import create_app

HOST = "127.0.0.1"
PORT = 8765
PANEL_URL = f"http://localhost:{PORT}/app"
LOG_LINES = 200
SERVER_START_TIMEOUT_SECONDS = 15

logger = logging.getLogger(__name__)


def set_up_logging(*handlers: logging.Handler) -> LogBuffer:
    """Logs to the given handlers and to a buffer that the control panel shows."""
    log_format = logging.Formatter("%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
    log_buffer = LogBuffer(LOG_LINES)
    for handler in (*handlers, log_buffer):
        handler.setFormatter(log_format)
    logging.basicConfig(level=logging.INFO, handlers=[*handlers, log_buffer])
    return log_buffer


def build_server(env_path: Path, log_buffer: LogBuffer) -> uvicorn.Server:
    click_pad = ClickPad()
    server: uvicorn.Server | None = None

    def request_exit() -> None:
        assert server is not None
        server.should_exit = True

    app = create_app(
        Runner(env_path, click_pad),
        click_pad,
        env_path,
        log_buffer,
        allowed_hosts={f"{HOST}:{PORT}", f"localhost:{PORT}"},
        request_exit=request_exit,
    )
    # Bound to 127.0.0.1 only: the page shows the bot token, so no other device may reach it.
    # log_config=None sends uvicorn's own lines through our handlers, so they reach the log.
    config = uvicorn.Config(app, host=HOST, port=PORT, access_log=False, log_config=None)
    server = uvicorn.Server(config)
    return server


def is_layz_running() -> bool:
    with socket.socket() as probe:
        return probe.connect_ex((HOST, PORT)) == 0


def start_app(data_dir: Path, log_file: Path) -> tuple[uvicorn.Server, threading.Thread]:
    """Starts the server of the desktop app in a thread, then opens the panel in the browser.

    The settings live in data_dir and the log in log_file, outside the app, so they survive
    an update.
    """
    data_dir.mkdir(parents=True, exist_ok=True)
    log_file.parent.mkdir(parents=True, exist_ok=True)
    log_buffer = set_up_logging(
        RotatingFileHandler(log_file, maxBytes=1_000_000, backupCount=1, encoding="utf-8")
    )
    server = build_server(data_dir / ".env", log_buffer)
    server_thread = threading.Thread(target=server.run, name="layz-server")
    server_thread.start()
    if _wait_until_started(server, server_thread):
        webbrowser.open(PANEL_URL)
    else:
        logger.error("The LayZ server did not start; see %s.", log_file)
    return server, server_thread


def _wait_until_started(server: uvicorn.Server, server_thread: threading.Thread) -> bool:
    deadline = time.monotonic() + SERVER_START_TIMEOUT_SECONDS
    while time.monotonic() < deadline and server_thread.is_alive():
        if server.started:
            return True
        time.sleep(0.1)
    return False
