"""Windows: the screen lock, the window under a point and the display scale, from user32."""

import ctypes
from ctypes import wintypes
from functools import cache

from layz.click_pad import Rect

_GA_ROOT = 2
_UOI_NAME = 2
_DESKTOP_READOBJECTS = 0x0001
_USER_DESKTOP = "Default"


def make_dpi_aware() -> None:
    """Window bounds and cursor positions in physical pixels, the units pyautogui moves in.

    pyautogui does the same when it is imported; doing it first makes the units certain for
    every call, whatever imports first.
    """
    _user32().SetProcessDPIAware()


def page_scale(pixel_ratio: float) -> float:
    """Screen pixels per page pixel: the browser measures in pixels scaled by the display
    setting (125%, 150%…), which it reports as devicePixelRatio at 100% zoom."""
    return pixel_ratio


def is_screen_locked() -> bool:
    """The lock screen runs on its own desktop, which this process may not open."""
    user32 = _user32()
    desktop = user32.OpenInputDesktop(0, False, _DESKTOP_READOBJECTS)
    if not desktop:
        return True
    try:
        name = ctypes.create_unicode_buffer(256)
        found = user32.GetUserObjectInformationW(
            desktop, _UOI_NAME, name, ctypes.sizeof(name), None
        )
        return not found or name.value != _USER_DESKTOP
    finally:
        user32.CloseDesktop(desktop)


def window_at(x: int, y: int) -> Rect | None:
    """Bounds of the top-level window under the point, which may be a menu or a pop-up."""
    user32 = _user32()
    window = user32.WindowFromPoint(wintypes.POINT(x, y))
    if not window:
        return None
    bounds = wintypes.RECT()
    if not user32.GetWindowRect(user32.GetAncestor(window, _GA_ROOT), ctypes.byref(bounds)):
        return None
    return Rect(bounds.left, bounds.top, bounds.right - bounds.left, bounds.bottom - bounds.top)


@cache
def _user32() -> ctypes.WinDLL:
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.SetProcessDPIAware.restype = wintypes.BOOL
    user32.OpenInputDesktop.restype = wintypes.HANDLE
    user32.OpenInputDesktop.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    user32.GetUserObjectInformationW.restype = wintypes.BOOL
    user32.GetUserObjectInformationW.argtypes = [
        wintypes.HANDLE,
        ctypes.c_int,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD),
    ]
    user32.CloseDesktop.restype = wintypes.BOOL
    user32.CloseDesktop.argtypes = [wintypes.HANDLE]
    user32.WindowFromPoint.restype = wintypes.HWND
    user32.WindowFromPoint.argtypes = [wintypes.POINT]
    user32.GetAncestor.restype = wintypes.HWND
    user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
    user32.GetWindowRect.restype = wintypes.BOOL
    user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    return user32
