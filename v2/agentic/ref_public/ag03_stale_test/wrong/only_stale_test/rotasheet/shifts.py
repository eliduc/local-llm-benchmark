"""Shift durations and paid minutes."""
from .rules import BLOCK_MIN, BREAK_AFTER_MIN, BREAK_MIN, MAX_SHIFT_MIN


class InvalidShift(ValueError):
    """A shift with a non-positive or excessive duration."""


def duration_min(start_min, end_min):
    length = end_min - start_min
    if length <= 0 or length > MAX_SHIFT_MIN:
        raise InvalidShift("shift of %d minutes" % length)
    return length


def paid_minutes(start_min, end_min):
    worked = duration_min(start_min, end_min)
    if worked > BREAK_AFTER_MIN:
        worked -= BREAK_MIN
    return (worked + BLOCK_MIN // 2) // BLOCK_MIN * BLOCK_MIN
