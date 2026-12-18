"""LayZ.app: starts the web server, opens the control panel and lives in the Dock.

The server runs in a thread because macOS wants the main thread for the app's event loop,
which answers the Dock: clicking the icon opens the panel again, and Quit stops LayZ.
"""

import threading
import webbrowser
from pathlib import Path

import objc
from AppKit import NSApplication, NSApplicationActivationPolicyRegular, NSObject, NSTerminateNow
from PyObjCTools import AppHelper

from layz.ui.launch import PANEL_URL, is_layz_running, start_app

DATA_DIR = Path.home() / "Library" / "Application Support" / "LayZ"
LOG_FILE = Path.home() / "Library" / "Logs" / "LayZ" / "layz.log"
SERVER_STOP_TIMEOUT_SECONDS = 30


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

    server, server_thread = start_app(DATA_DIR, LOG_FILE)
    app = NSApplication.sharedApplication()
    app.setActivationPolicy_(NSApplicationActivationPolicyRegular)
    delegate = DockDelegate.alloc().initWithServer_thread_(server, server_thread)
    app.setDelegate_(delegate)
    # Quit from the panel stops the server first; then the app follows.
    threading.Thread(
        target=_quit_app_after, args=(server_thread,), name="layz-quit-watch", daemon=True
    ).start()
    AppHelper.runEventLoop()


def _quit_app_after(server_thread: threading.Thread) -> None:
    server_thread.join()
    AppHelper.callAfter(NSApplication.sharedApplication().terminate_, None)


if __name__ == "__main__":
    main()
