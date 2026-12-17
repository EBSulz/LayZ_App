import logging
from pathlib import Path

from layz.ui.launch import PANEL_URL, build_server, set_up_logging

ENV_PATH = Path(".env")


def main() -> None:
    log_buffer = set_up_logging(logging.StreamHandler())
    print(f"LayZ UI: open {PANEL_URL} in your browser. Ctrl+C quits.")
    build_server(ENV_PATH, log_buffer).run()


if __name__ == "__main__":
    main()
