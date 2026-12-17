import random
import statistics
from datetime import datetime

import pytest

from layz.click_pad import REPORT_MAX_AGE_SECONDS, ClickPad, ClickSkipped, Rect
from layz.clicks import MIN_GAP_SECONDS, Clicker, next_click_gap

WINDOW = Rect(0, 0, 1920, 1080)
LEFT_SIDE = Rect(24, 120, 500, 800)


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def pad(clock: FakeClock) -> ClickPad:
    pad = ClickPad(clock)
    pad.update(WINDOW, (LEFT_SIDE,), problem=None)
    return pad


def test_gaps_follow_a_normal_distribution_around_the_average() -> None:
    rng = random.Random(1)

    gaps = [next_click_gap(200, rng) for _ in range(5000)]

    assert statistics.mean(gaps) == pytest.approx(18, abs=0.3)
    assert statistics.stdev(gaps) == pytest.approx(18 * 0.3, abs=0.3)
    assert min(gaps) >= MIN_GAP_SECONDS


def test_points_fall_inside_the_reported_areas(pad: ClickPad) -> None:
    rng = random.Random(2)

    for _ in range(200):
        x, y = pad.pick_point(rng)
        assert LEFT_SIDE.x <= x <= LEFT_SIDE.x + LEFT_SIDE.width
        assert LEFT_SIDE.y <= y <= LEFT_SIDE.y + LEFT_SIDE.height


@pytest.mark.parametrize(
    ("areas", "problem", "reason"),
    [
        ((LEFT_SIDE,), "the LayZ tab is hidden", "the LayZ tab is hidden"),
        ((), None, "too narrow"),
    ],
)
def test_no_point_when_the_page_cannot_take_clicks(
    pad: ClickPad, areas: tuple[Rect, ...], problem: str | None, reason: str
) -> None:
    pad.update(WINDOW, areas, problem)

    with pytest.raises(ClickSkipped, match=reason):
        pad.pick_point(random.Random())


def test_no_point_when_the_page_stopped_reporting(pad: ClickPad, clock: FakeClock) -> None:
    clock.now += REPORT_MAX_AGE_SECONDS + 1

    with pytest.raises(ClickSkipped, match="not open"):
        pad.pick_point(random.Random())


def test_clicks_elsewhere_do_not_count_as_landed(pad: ClickPad) -> None:
    pad.expect_click(100, 500)

    pad.confirm_click(300, 500)

    assert not pad.wait_for_click_to_land(0)


class FakeMouse:
    def __init__(self, pad: ClickPad, lands: bool = True) -> None:
        self.pad = pad
        self.lands = lands
        self.position: tuple[int, int] | None = None
        self.clicks: list[tuple[int, int]] = []

    def move_to(self, x: int, y: int, seconds: float) -> None:
        self.position = (x, y)

    def click(self) -> None:
        assert self.position is not None
        self.clicks.append(self.position)
        if self.lands:
            self.pad.confirm_click(*self.position)


def wait_with_page_open(pad: ClickPad, clock: FakeClock, seconds: float) -> None:
    clock.now += seconds
    pad.update(WINDOW, (LEFT_SIDE,), problem=None)  # The page reports every 2 s.


def make_clicker(
    pad: ClickPad, clock: FakeClock, mouse: FakeMouse, top_window: Rect | None = WINDOW
) -> tuple[Clicker, list[str]]:
    notes: list[str] = []
    clicker = Clicker(
        pad,
        200,
        random.Random(3),
        window_at=lambda x, y: top_window,
        move_to=mouse.move_to,
        click=mouse.click,
        notify=notes.append,
        clock=clock,
        wall_clock=lambda: datetime(2026, 12, 17, 14, 5),
    )
    return clicker, notes


def test_clicks_only_once_the_gap_has_passed(pad: ClickPad, clock: FakeClock) -> None:
    mouse = FakeMouse(pad)
    clicker, _ = make_clicker(pad, clock, mouse)

    clicker.click_if_due()
    assert mouse.clicks == []

    wait_with_page_open(pad, clock, 60)
    clicker.click_if_due()

    assert len(mouse.clicks) == 1
    assert clicker.status == "Clicks on: about 200 per hour. 1 so far, last at 14:05."


def test_skips_the_click_when_another_window_covers_the_page(
    pad: ClickPad, clock: FakeClock
) -> None:
    mouse = FakeMouse(pad)
    clicker, _ = make_clicker(pad, clock, mouse, top_window=Rect(300, 300, 800, 600))
    wait_with_page_open(pad, clock, 60)

    clicker.click_if_due()

    assert mouse.clicks == []
    assert clicker.status == "Skipped a click: another window covers the LayZ page."


def test_turns_clicks_off_when_a_click_misses_the_page(pad: ClickPad, clock: FakeClock) -> None:
    mouse = FakeMouse(pad, lands=False)
    clicker, notes = make_clicker(pad, clock, mouse)
    clicker._pad.wait_for_click_to_land = lambda timeout: False  # No 3 s wait in tests.

    wait_with_page_open(pad, clock, 60)
    clicker.click_if_due()
    wait_with_page_open(pad, clock, 60)
    clicker.click_if_due()

    assert len(mouse.clicks) == 1
    assert clicker.status.startswith("Clicks turned off")
    assert notes == [clicker.status]
