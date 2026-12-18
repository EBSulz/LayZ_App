"""The macOS privacy permissions LayZ needs, which only the user can grant in System Settings.

Accessibility lets LayZ move the mouse and click; Input Monitoring lets it hear ESC. macOS
grants them to the app that runs LayZ: LayZ.app, or the terminal when run with `make ui`.
"""

import ctypes
import subprocess
from functools import cache

import objc
from Foundation import NSDictionary

PERMISSIONS = ("accessibility", "input_monitoring")

_PRIVACY_SETTINGS = "x-apple.systempreferences:com.apple.preference.security"
_SETTINGS_URLS = {
    "accessibility": f"{_PRIVACY_SETTINGS}?Privacy_Accessibility",
    "input_monitoring": f"{_PRIVACY_SETTINGS}?Privacy_ListenEvent",
}
_HID_LISTEN_EVENT = 1  # kIOHIDRequestTypeListenEvent
_HID_ACCESS_GRANTED = 0  # kIOHIDAccessTypeGranted


def granted_permissions() -> dict[str, bool]:
    return {
        "accessibility": bool(_application_services().AXIsProcessTrusted()),
        "input_monitoring": _iokit().IOHIDCheckAccess(_HID_LISTEN_EVENT) == _HID_ACCESS_GRANTED,
    }


def ask_for_permission(permission: str) -> None:
    """Asks macOS to list LayZ under the permission, then opens that page of System Settings.

    Without the request, an app that never asked does not show up in the list, and the user
    would have to find it and add it with the + button.
    """
    if permission == "accessibility":
        prompt = NSDictionary.dictionaryWithDictionary_({"AXTrustedCheckOptionPrompt": True})
        _application_services().AXIsProcessTrustedWithOptions(objc.pyobjc_id(prompt))
    elif permission == "input_monitoring":
        _iokit().IOHIDRequestAccess(_HID_LISTEN_EVENT)
    else:
        raise ValueError(f"Unknown permission: {permission}")
    subprocess.run(["open", _SETTINGS_URLS[permission]], check=False)


@cache
def _application_services() -> ctypes.CDLL:
    library = ctypes.cdll.LoadLibrary(
        "/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices"
    )
    library.AXIsProcessTrusted.restype = ctypes.c_bool
    library.AXIsProcessTrustedWithOptions.restype = ctypes.c_bool
    library.AXIsProcessTrustedWithOptions.argtypes = [ctypes.c_void_p]
    return library


@cache
def _iokit() -> ctypes.CDLL:
    library = ctypes.cdll.LoadLibrary("/System/Library/Frameworks/IOKit.framework/IOKit")
    library.IOHIDCheckAccess.restype = ctypes.c_uint32
    library.IOHIDCheckAccess.argtypes = [ctypes.c_uint32]
    library.IOHIDRequestAccess.restype = ctypes.c_bool
    library.IOHIDRequestAccess.argtypes = [ctypes.c_uint32]
    return library
