import random

import pyautogui

from layz.system import report_activity


def move_to_random_point(rng: random.Random) -> None:
    """Glide the pointer to a random point in the middle of the main screen.

    The middle half keeps away from the corners, where macOS hot corners live and where
    pyautogui's fail-safe triggers. The move blocks for its whole duration (1 to 8 s).
    """
    width, height = pyautogui.size()
    x = rng.randint(width // 4, width * 3 // 4)
    y = rng.randint(height // 4, height * 3 // 4)
    pyautogui.moveTo(x, y, duration=round(rng.uniform(1, 8), 2))
    report_activity()
