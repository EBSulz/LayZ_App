import ctypes
import sys
import threading
import time
from unittest import mock

import pytest

from layz.click_pad import Rect
from layz.windows import desktop
from layz.windows.permissions import PERMISSIONS, granted_permissions

on_windows = pytest.mark.skipif(sys.platform != "win32", reason="calls the Windows API")


def test_windows_asks_for_no_permission() -> None:
    assert PERMISSIONS == ()
    assert granted_permissions() == {}


def test_a_second_launch_only_opens_the_panel_of_the_running_layz() -> None:
    with (
        mock.patch.object(desktop, "is_layz_running", return_value=True),
        mock.patch.object(desktop.webbrowser, "open") as open_page,
        mock.patch.object(desktop, "start_app") as start_app,
    ):
        desktop.main()

    open_page.assert_called_once_with(desktop.PANEL_URL)
    start_app.assert_not_called()


def test_the_app_runs_until_the_server_stops() -> None:
    server_thread = threading.Thread(target=lambda: time.sleep(0.2))
    server_thread.start()
    with (
        mock.patch.object(desktop, "is_layz_running", return_value=False),
        mock.patch.object(desktop, "make_dpi_aware") as make_dpi_aware,
        mock.patch.object(desktop, "start_app", return_value=(None, server_thread)) as start_app,
    ):
        desktop.main()

    make_dpi_aware.assert_called_once()
    start_app.assert_called_once_with(desktop.DATA_DIR, desktop.LOG_FILE)
    assert not server_thread.is_alive()


@on_windows
def test_keeping_awake_holds_the_display_only_inside_the_block() -> None:
    from layz.windows.keep_awake import (
        ES_CONTINUOUS,
        ES_DISPLAY_REQUIRED,
        ES_SYSTEM_REQUIRED,
        KeepDisplayAwake,
        _kernel32,
    )

    awake = ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED
    # SetThreadExecutionState returns the state it replaces, so setting the same one reads it.
    with KeepDisplayAwake():
        assert _kernel32().SetThreadExecutionState(awake) == awake
    assert _kernel32().SetThreadExecutionState(ES_CONTINUOUS) == ES_CONTINUOUS


@on_windows
def test_reporting_activity_resets_the_idle_timer() -> None:
    from layz.windows.keep_awake import report_activity

    class LastInputInfo(ctypes.Structure):
        _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint32)]

    def last_input_tick() -> int:
        info = LastInputInfo(cbSize=ctypes.sizeof(LastInputInfo))
        assert ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info))
        return info.dwTime

    before = last_input_tick()
    time.sleep(0.1)
    report_activity()

    assert last_input_tick() > before


@on_windows
def test_the_screen_answers_about_windows_and_the_lock() -> None:
    from layz.windows.screen import is_screen_locked, make_dpi_aware, window_at

    make_dpi_aware()

    assert isinstance(is_screen_locked(), bool)
    assert window_at(10, 10) is None or isinstance(window_at(10, 10), Rect)
