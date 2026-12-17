"""Builds the LayZ web server, for `make ui` and for LayZ.app alike."""

import logging
import socket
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
