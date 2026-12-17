import random
from datetime import datetime, time, timedelta


def pick_stop_deadline(
    now: datetime, stop_at: time, jitter_minutes: int, rng: random.Random
) -> datetime:
    """Today's stop time plus a random number of minutes, in the timezone of `now`."""
    base = now.replace(hour=stop_at.hour, minute=stop_at.minute, second=0, microsecond=0)
    return base + timedelta(minutes=rng.randrange(max(jitter_minutes, 1)))


def is_past_stop_time(now: datetime, stop_at: time) -> bool:
    return now.time() >= stop_at
