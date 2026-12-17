"""LayZ.app: starts the web server, opens the control panel and lives in the Dock.

The server runs in a thread because macOS wants the main thread for the app's event loop,
which answers the Dock: clicking the icon opens the panel again, and Quit stops LayZ.
"""

import logging
import threading
import time
import webbrowser
from logging.handlers import RotatingFileHandler
from pathlib import Path

import objc
import uvicorn
from AppKit import NSApplication, NSApplicationActivationPolicyRegular, NSObject, NSTerminateNow
from PyObjCTools import AppHelper

from layz.ui.launch import PANEL_URL, build_server, is_layz_running, set_up_logging

DATA_DIR = Path.home() / "Library" / "Application Support" / "LayZ"
LOG_FILE = Path.home() / "Library" / "Logs" / "LayZ" / "layz.log"
SERVER_START_TIMEOUT_SECONDS = 15
SERVER_STOP_TIMEOUT_SECONDS = 30

logger = logging.getLogger(__name__)


class DockDelegate(NSObject):
    # No type annotations on these methods: PyObjC reads them while it builds the class, when
    # the name DockDelegate does not exist yet, and the app would crash at launch.
    def initWithServer_thread_(self, server, server_thread):
        self = objc.super(DockDelegate, self).init()
        if self is None:
            return None
        self.server = server
        self.server_thread = server_thread
        return self

    def applicationShouldHandleReopen_hasVisibleWindows_(self, app, visible):
        webbrowser.open(PANEL_URL)
        return False

    def applicationShouldTerminate_(self, app):
        # Quit from the Dock: stop LayZ cleanly (mouse, caffeinate, Telegram) before exiting.
        self.server.should_exit = True
        self.server_thread.join(SERVER_STOP_TIMEOUT_SECONDS)
        return NSTerminateNow


def main() -> None:
    if is_layz_running():
        webbrowser.open(PANEL_URL)
        return

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    log_buffer = set_up_logging(RotatingFileHandler(LOG_FILE, maxBytes=1_000_000, backupCount=1))
    server = build_server(DATA_DIR / ".env", log_buffer)
    server_thread = threading.Thread(target=server.run, name="layz-server")
    server_thread.start()
    if _wait_until_started(server, server_thread):
        webbrowser.open(PANEL_URL)
    else:
        logger.error("The LayZ server did not start; see %s.", LOG_FILE)

    app = NSApplication.sharedApplication()
    app.setActivationPolicy_(NSApplicationActivationPolicyRegular)
    delegate = DockDelegate.alloc().initWithServer_thread_(server, server_thread)
    app.setDelegate_(delegate)
    # Quit from the panel stops the server first; then the app follows.
    threading.Thread(
        target=_quit_app_after, args=(server_thread,), name="layz-quit-watch", daemon=True
    ).start()
    AppHelper.runEventLoop()


def _wait_until_started(server: uvicorn.Server, server_thread: threading.Thread) -> bool:
    deadline = time.monotonic() + SERVER_START_TIMEOUT_SECONDS
    while time.monotonic() < deadline and server_thread.is_alive():
        if server.started:
            return True
        time.sleep(0.1)
    return False


def _quit_app_after(server_thread: threading.Thread) -> None:
    server_thread.join()
    AppHelper.callAfter(NSApplication.sharedApplication().terminate_, None)


if __name__ == "__main__":
    main()
