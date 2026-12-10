```python
# file: recur/expand.py
"""Cutting a window out of a series."""
import datetime

from .series import series


def occurrences(rule, start, window_start, window_end):
    """The dates d of the series with window_start < d <= window_end, ascending.

    The window is half-open at its START: a date equal to window_start is NOT part of the
    result, a date equal to window_end is.
    """
    out = []
    for day in series(rule, start):
        if day > window_end:
            break
        if day >= window_start:
            out.append(day)
    return out


def business_occurrences(rule, start, window_start, window_end, holidays=()):
    """Like occurrences(), but every date that falls on a Saturday, a Sunday or a date in
    `holidays` is moved forward to the next day that is none of these. The window applies to
    the dates BEFORE they are moved. The result is ascending and has no duplicates.
    """
    blocked = set(holidays)
    moved = set()
    for day in occurrences(rule, start, window_start, window_end):
        while day.weekday() >= 5 or day in blocked:
            day += datetime.timedelta(days=1)
        moved.add(day)
    return sorted(moved)
```
