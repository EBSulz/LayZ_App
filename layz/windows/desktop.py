"""LayZ.exe: starts the web server and opens the control panel in the browser.

It has no window or icon of its own: the panel's "Sair do LayZ" button closes it, and opening
LayZ.exe again while it runs only opens the panel.
"""

import os
import webbrowser
from pathlib import Path

from layz.ui.launch import PANEL_URL, is_layz_running, start_app
from layz.windows.screen import make_dpi_aware

# The same folders Windows names in APPDATA and LOCALAPPDATA, which are always set there.
DATA_DIR = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")) / "LayZ"
LOG_FILE = (
    Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    / "LayZ"
    / "Logs"
    / "layz.log"
)


def main() -> None:
    if is_layz_running():
        webbrowser.open(PANEL_URL)
        return

    make_dpi_aware()
    _, server_thread = start_app(DATA_DIR, LOG_FILE)
    server_thread.join()


if __name__ == "__main__":
    main()
