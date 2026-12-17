import logging
from pathlib import Path

import uvicorn

from layz.click_pad import ClickPad
from layz.ui.log_buffer import LogBuffer
from layz.ui.runner import Runner
from layz.ui.server import create_app

ENV_PATH = Path(".env")
HOST = "127.0.0.1"
PORT = 8765
LOG_LINES = 200


def main() -> None:
    log_format = logging.Formatter("%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
    log_buffer = LogBuffer(LOG_LINES)
    terminal = logging.StreamHandler()
    for handler in (log_buffer, terminal):
        handler.setFormatter(log_format)
    logging.basicConfig(level=logging.INFO, handlers=[terminal, log_buffer])

    click_pad = ClickPad()
    app = create_app(
        Runner(ENV_PATH, click_pad),
        click_pad,
        ENV_PATH,
        log_buffer,
        allowed_hosts={f"{HOST}:{PORT}", f"localhost:{PORT}"},
    )
    print(f"LayZ UI: open http://localhost:{PORT} in your browser. Ctrl+C quits.")
    # Bound to 127.0.0.1 only: the page shows the bot token, so no other device may reach it.
    uvicorn.run(app, host=HOST, port=PORT, access_log=False)


if __name__ == "__main__":
    main()
