"""The parts of LayZ that work differently on macOS and on Windows, for the running system."""

import sys

if sys.platform == "win32":
    from layz.windows.keep_awake import KeepDisplayAwake, report_activity
    from layz.windows.permissions import PERMISSIONS, ask_for_permission, granted_permissions
    from layz.windows.screen import is_screen_locked, page_scale, window_at
else:
    from layz.mac.keep_awake import KeepDisplayAwake, report_activity
    from layz.mac.permissions import PERMISSIONS, ask_for_permission, granted_permissions
    from layz.mac.screen import is_screen_locked, page_scale, window_at

__all__ = [
    "PERMISSIONS",
    "KeepDisplayAwake",
    "ask_for_permission",
    "granted_permissions",
    "is_screen_locked",
    "page_scale",
    "report_activity",
    "window_at",
]
