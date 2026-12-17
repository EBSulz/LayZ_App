import logging
import random
import time
from collections.abc import Callable
from datetime import datetime

from layz.click_pad import ClickPad, ClickSkipped, Rect

logger = logging.getLogger(__name__)

# The gap between clicks follows a normal distribution around the average gap, with this
# standard deviation as a share of it, so clicks never come at an even, robotic pace.
GAP_SPREAD = 0.3
MIN_GAP_SECONDS = 1.0
CONFIRM_TIMEOUT_SECONDS = 3.0


def next_click_gap(clicks_per_hour: int, rng: random.Random) -> float:
    average = 3600 / clicks_per_hour
    while True:
        gap = rng.gauss(average, average * GAP_SPREAD)
        if gap >= MIN_GAP_SECONDS:
            return gap


class Clicker:
    """Clicks the empty sides of the LayZ page at the configured pace, only when it is safe."""

    def __init__(
        self,
        pad: ClickPad,
        clicks_per_hour: int,
        rng: random.Random,
        *,
        window_at: Callable[[int, int], Rect | None],
        move_to: Callable[[int, int, float], None],
        click: Callable[[], None],
        notify: Callable[[str], None],
        clock: Callable[[], float] = time.monotonic,
        wall_clock: Callable[[], datetime] = datetime.now,
    ) -> None:
        self._pad = pad
        self._clicks_per_hour = clicks_per_hour
        self._rng = rng
        self._window_at = window_at
        self._move_to = move_to
        self._click = click
        self._notify = notify
        self._clock = clock
        self._wall_clock = wall_clock
        self._next_click_at = clock() + next_click_gap(clicks_per_hour, rng)
        self._clicks_done = 0
        self._turned_off = False
        self._status = f"Clicks on: about {clicks_per_hour} per hour. None yet."

    @property
    def status(self) -> str:
        return self._status

    def click_if_due(self) -> None:
        if self._turned_off or self._clock() < self._next_click_at:
            return
        self._next_click_at = self._clock() + next_click_gap(self._clicks_per_hour, self._rng)
        try:
            x, y = self._pad.pick_point(self._rng)
            self._require_page_on_top(x, y)
            self._move_to(x, y, round(self._rng.uniform(0.4, 1.2), 2))
            # The pointer took a moment to get there; a window may have opened over the page.
            self._require_page_on_top(x, y)
            self._pad.expect_click(x, y)
            self._click()
        except ClickSkipped as skipped:
            self._set_status(f"Skipped a click: {skipped}.", logging.WARNING)
            return

        if self._pad.wait_for_click_to_land(CONFIRM_TIMEOUT_SECONDS):
            self._clicks_done += 1
            self._status = (
                f"Clicks on: about {self._clicks_per_hour} per hour. "
                f"{self._clicks_done} so far, last at {self._wall_clock():%H:%M}."
            )
            return
        # The page did not see the click, so it went somewhere else: stop rather than risk more.
        self._turned_off = True
        message = (
            "Clicks turned off: a click did not reach the LayZ page. "
            "Stop and start LayZ to try again."
        )
        self._set_status(message, logging.ERROR)
        self._notify(message)

    def _require_page_on_top(self, x: int, y: int) -> None:
        if not self._pad.is_page_window(self._window_at(x, y)):
            raise ClickSkipped("another window covers the LayZ page")

    def _set_status(self, status: str, level: int) -> None:
        if status != self._status:
            logger.log(level, status)
        self._status = status
