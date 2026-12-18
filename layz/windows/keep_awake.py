"""Windows: keeps the display on, and lets Windows see the moves as the user's activity."""

import ctypes
from ctypes import wintypes
from functools import cache
from types import TracebackType

ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001
ES_DISPLAY_REQUIRED = 0x00000002
_INPUT_MOUSE = 0
_MOUSEEVENTF_MOVE = 0x0001


class KeepDisplayAwake:
    """Keeps the display and the computer on for as long as the block runs.

    The request belongs to the thread that makes it, and Windows drops it when that thread
    ends, so a crash or a killed LayZ brings the normal sleep back. It does not hold off the
    screen saver or the idle lock: report_activity() does, with each move.
    """

    def __enter__(self) -> KeepDisplayAwake:
        _kernel32().SetThreadExecutionState(
            ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED
        )
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        _kernel32().SetThreadExecutionState(ES_CONTINUOUS)


def report_activity() -> None:
    """Sends a mouse move of zero pixels, which Windows counts as input without moving the
    pointer.

    pyautogui moves the pointer with SetCursorPos, which is not input: without this, the idle
    timer, the screen lock and apps' "Away" status would not see the moves.
    """
    move = _Input(type=_INPUT_MOUSE, mi=_MouseInput(dx=0, dy=0, dwFlags=_MOUSEEVENTF_MOVE))
    _user32().SendInput(1, ctypes.byref(move), ctypes.sizeof(_Input))


class _MouseInput(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class _Input(ctypes.Structure):
    # The union in Windows' INPUT is as large as its mouse member, so the mouse alone keeps
    # the size SendInput checks.
    _fields_ = [("type", wintypes.DWORD), ("mi", _MouseInput)]


@cache
def _kernel32() -> ctypes.WinDLL:
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.SetThreadExecutionState.restype = ctypes.c_uint32
    kernel32.SetThreadExecutionState.argtypes = [ctypes.c_uint32]
    return kernel32


@cache
def _user32() -> ctypes.WinDLL:
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.SendInput.restype = wintypes.UINT
    user32.SendInput.argtypes = [wintypes.UINT, ctypes.c_void_p, ctypes.c_int]
    return user32
