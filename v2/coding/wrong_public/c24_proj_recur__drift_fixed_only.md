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
