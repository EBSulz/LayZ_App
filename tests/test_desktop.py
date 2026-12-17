import threading
from unittest import mock

from AppKit import NSTerminateNow

from layz import desktop


class FakeServer:
    def __init__(self) -> None:
        self.should_exit = False


def test_quitting_from_the_dock_stops_the_server_first() -> None:
    server = FakeServer()
    server_thread = threading.Thread(target=lambda: None)
    server_thread.start()
    delegate = desktop.DockDelegate.alloc().initWithServer_thread_(server, server_thread)

    assert delegate.applicationShouldTerminate_(None) == NSTerminateNow
    assert server.should_exit
    assert not server_thread.is_alive()


def test_clicking_the_dock_icon_opens_the_panel() -> None:
    delegate = desktop.DockDelegate.alloc().initWithServer_thread_(FakeServer(), None)

    with mock.patch.object(desktop.webbrowser, "open") as open_page:
        delegate.applicationShouldHandleReopen_hasVisibleWindows_(None, False)

    open_page.assert_called_once_with(desktop.PANEL_URL)


def test_a_second_launch_only_opens_the_panel_of_the_running_layz() -> None:
    with (
        mock.patch.object(desktop, "is_layz_running", return_value=True),
        mock.patch.object(desktop.webbrowser, "open") as open_page,
        mock.patch.object(desktop, "build_server") as build_server,
    ):
        desktop.main()

    open_page.assert_called_once_with(desktop.PANEL_URL)
    build_server.assert_not_called()
