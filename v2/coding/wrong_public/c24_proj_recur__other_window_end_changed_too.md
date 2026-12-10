```python
# file: recur/series.py
"""The endless series of dates of a rule."""
import datetime

from .dates import add_months, days_in_month
from .rules import Daily, Weekly


def series(rule, start):
    """Yield the dates of `rule` anchored at `start`, in ascending order, without end.

    Daily(every=n):   start, start + n days, start + 2n days, ...
    Weekly(every=n, weekdays): weeks are counted from the Monday of the week that contains
                      `start`. In week 0, n, 2n, ... each listed weekday is an occurrence,
                      except days that lie before `start`.
    Monthly(every=n): occurrence number k (k = 0, 1, 2, ...) lies in the month k*n months after
                      the month of `start`, on the day-of-month of `start`; in a month that is
                      too short it lies on the last day of that month. A shortened occurrence
                      does not affect the following ones: 31 Jan, 28 Feb, 31 Mar, 30 Apr, ...
    """
    if isinstance(rule, Daily):
        day = start
        while True:
            yield day
            day += datetime.timedelta(days=rule.every)
    elif isinstance(rule, Weekly):
        monday = start - datetime.timedelta(days=start.weekday())
        week = 0
        while True:
            for weekday in rule.weekdays:
                day = monday + datetime.timedelta(days=7 * rule.every * week + weekday)
                if day >= start:
                    yield day
            week += 1
    else:
        k = 0
        while True:
            year, month = add_months(start.year, start.month, k * rule.every)
            yield datetime.date(year, month, min(start.day, days_in_month(year, month)))
            k += 1
```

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
        if day >= window_end:
            break
        if day > window_start:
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
