import Quartz

from layz.click_pad import Rect

# The Dock spans its whole display with one see-through window, which would hide every
# other window from the check below. The page keeps clicks away from its bottom edge instead.
SEE_THROUGH_OWNERS = {"Dock"}
MIN_VISIBLE_ALPHA = 0.05


def page_scale(pixel_ratio: float) -> float:
    """Screen points per page pixel: at 100% zoom, the browser measures in points too."""
    return 1.0


def is_screen_locked() -> bool:
    session = Quartz.CGSessionCopyCurrentDictionary()
    return bool(session and session.get("CGSSessionScreenIsLocked", False))


def window_at(x: int, y: int) -> Rect | None:
    """Bounds of the frontmost visible window under the point, menu bar and pop-ups included.

    Window bounds and owners need no Screen Recording permission; only window titles would.
    """
    windows = Quartz.CGWindowListCopyWindowInfo(
        Quartz.kCGWindowListOptionOnScreenOnly | Quartz.kCGWindowListExcludeDesktopElements,
        Quartz.kCGNullWindowID,
    )
    for window in windows or []:  # Front to back.
        if window.get("kCGWindowOwnerName") in SEE_THROUGH_OWNERS:
            continue
        if window.get("kCGWindowAlpha", 1.0) < MIN_VISIBLE_ALPHA:
            continue
        bounds = window.get("kCGWindowBounds")
        if not bounds:
            continue
        rect = Rect(bounds["X"], bounds["Y"], bounds["Width"], bounds["Height"])
        if rect.x <= x < rect.x + rect.width and rect.y <= y < rect.y + rect.height:
            return rect
    return None
