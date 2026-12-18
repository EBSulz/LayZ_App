import random
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass

# The page reports every 2 s; older reports may describe a window that moved or closed.
REPORT_MAX_AGE_SECONDS = 6.0
# Screen points the page may disagree with LayZ about, from rounding.
TOLERANCE_POINTS = 4


class ClickSkipped(Exception):
    """No safe place to click right now; the message says why."""


@dataclass(frozen=True)
class Rect:
    """A rectangle on the screen from its top-left corner: points on macOS, pixels on Windows."""

    x: float
    y: float
    width: float
    height: float

    def matches(self, other: Rect) -> bool:
        return all(
            abs(mine - theirs) <= TOLERANCE_POINTS
            for mine, theirs in (
                (self.x, other.x),
                (self.y, other.y),
                (self.width, other.width),
                (self.height, other.height),
            )
        )


class ClickPad:
    """Where LayZ may click: the empty sides of the LayZ page, as the page itself reports them.

    The page knows its own layout on whatever monitor it is on, so it sends the empty areas
    in screen points. After each click, the page confirms that the click landed on it.
    """

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._lock = threading.Lock()
        self._window: Rect | None = None
        self._areas: tuple[Rect, ...] = ()
        self._problem: str | None = None
        self._reported_at: float | None = None
        self._expected_click: tuple[int, int] | None = None
        self._click_landed = threading.Event()

    def update(self, window: Rect, areas: tuple[Rect, ...], problem: str | None) -> None:
        with self._lock:
            self._window = window
            self._areas = areas
            self._problem = problem
            self._reported_at = self._clock()

    def pick_point(self, rng: random.Random) -> tuple[int, int]:
        with self._lock:
            if (
                self._reported_at is None
                or self._clock() - self._reported_at > REPORT_MAX_AGE_SECONDS
            ):
                raise ClickSkipped("the LayZ page is not open")
            if self._problem:
                raise ClickSkipped(self._problem)
            if not self._areas:
                raise ClickSkipped("the LayZ window is too narrow; make it wider")
            area = rng.choices(self._areas, weights=[a.width * a.height for a in self._areas])[0]
            return (
                round(rng.uniform(area.x, area.x + area.width)),
                round(rng.uniform(area.y, area.y + area.height)),
            )

    def is_page_window(self, bounds: Rect | None) -> bool:
        with self._lock:
            return bounds is not None and self._window is not None and self._window.matches(bounds)

    def expect_click(self, x: int, y: int) -> None:
        with self._lock:
            self._expected_click = (x, y)
            self._click_landed.clear()

    def confirm_click(self, x: float, y: float) -> None:
        with self._lock:
            if self._expected_click is None:
                return
            expected_x, expected_y = self._expected_click
            if abs(x - expected_x) <= TOLERANCE_POINTS and abs(y - expected_y) <= TOLERANCE_POINTS:
                self._click_landed.set()

    def wait_for_click_to_land(self, timeout: float) -> bool:
        return self._click_landed.wait(timeout)
