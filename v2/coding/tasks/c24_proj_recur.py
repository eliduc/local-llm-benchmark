"""c24 - bug-fix project: recurring dates; two defects that the single failing test needs BOTH fixed.

Defect 1: the monthly series is computed from the previous (already moved) occurrence, so a
month-end series drifts. Defect 2: one end of the window is treated the wrong way round. The shown
output only displays the drift; with the drift repaired the same test still fails, because its
window begins or ends exactly on an occurrence.

What the seed changes in the RULES of the package (returned as `_rules`), all of them in the two
files that carry the defects and that a repair has to return (series.py, expand.py):
  window        which ends of the window belong to it: [start, end), (start, end] or [start, end];
                the defect sits at the end, at the start, at the end
  short_month   where a monthly occurrence lies in a month that is too short: on the last day of
                that month, or on the first day of the following month
  business      a date on a weekend or holiday is moved forward to the next free day, or back to
                the nearest earlier one
3 x 2 x 2 = 12 sets of rules; the docstrings of series.py and expand.py state them. A repair
written for one set of rules fails the hidden test of every other set. The seed also draws the
dates of the shown test.
"""
import calendar
import datetime

from lib import harness as H

WINDOWS = ("[)", "(]", "[]")
SHORT = ("last_day", "first_of_next")
BUSINESS = ("forward", "back")


def all_rules():
    """Every set of rules build() can draw."""
    return [{"window": w, "short_month": s, "business": b} for w in WINDOWS for s in SHORT for b in BUSINESS]


INIT = '''\
"""recur - recurring dates.

    occurrences(rule, start, window_start, window_end)                           -> [datetime.date, ...]
    business_occurrences(rule, start, window_start, window_end, holidays=())     -> [datetime.date, ...]
    rules: Daily(every=1), Weekly(every=1, weekdays=(0,)), Monthly(every=1)

A rule plus a start date defines an endless ascending series of dates (series.py). The functions
above return the part of the series inside a window (expand.py).
"""
from .expand import business_occurrences, occurrences
from .rules import Daily, Monthly, Weekly

__all__ = ["occurrences", "business_occurrences", "Daily", "Weekly", "Monthly"]
'''

DATES = '''\
"""Calendar helpers."""


def is_leap(year):
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def days_in_month(year, month):
    if month == 2:
        return 29 if is_leap(year) else 28
    return 30 if month in (4, 6, 9, 11) else 31


def add_months(year, month, count):
    """(year, month) that lies `count` months after the given month."""
    index = year * 12 + (month - 1) + count
    return index // 12, index % 12 + 1
'''

RULES = '''\
"""Recurrence rules. `every` is the step: every n-th day, week or month."""


class Daily:
    def __init__(self, every=1):
        if every < 1:
            raise ValueError("every must be >= 1")
        self.every = every


class Weekly:
    def __init__(self, every=1, weekdays=(0,)):
        """weekdays: 0 = Monday ... 6 = Sunday."""
        if every < 1 or not weekdays or any(not 0 <= d <= 6 for d in weekdays):
            raise ValueError("bad weekly rule")
        self.every = every
        self.weekdays = tuple(sorted(set(weekdays)))


class Monthly:
    def __init__(self, every=1):
        if every < 1:
            raise ValueError("every must be >= 1")
        self.every = every
'''

SERIES = '''\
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
<<MONTHLY_DOC>>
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
<<MONTHLY>>'''

MONTHLY_DOC = {
    "last_day": '''\
    Monthly(every=n): occurrence number k (k = 0, 1, 2, ...) lies in the month k*n months after
                      the month of `start`, on the day-of-month of `start`; in a month that is
                      too short it lies on the last day of that month. A shortened occurrence
                      does not affect the following ones: 31 Jan, 28 Feb, 31 Mar, 30 Apr, ...''',
    "first_of_next": '''\
    Monthly(every=n): occurrence number k (k = 0, 1, 2, ...) belongs to the month k*n months
                      after the month of `start` and lies on the day-of-month of `start`; when
                      that month is too short, it lies on the FIRST day of the following month
                      instead. A moved occurrence does not affect the following ones:
                      31 Jan, 1 Mar, 31 Mar, 1 May, 31 May, 1 Jul, 31 Jul, ...''',
}
MONTHLY_GOOD = {
    "last_day": '''        k = 0
        while True:
            year, month = add_months(start.year, start.month, k * rule.every)
            yield datetime.date(year, month, min(start.day, days_in_month(year, month)))
            k += 1
''',
    "first_of_next": '''        k = 0
        while True:
            year, month = add_months(start.year, start.month, k * rule.every)
            if start.day > days_in_month(year, month):
                year, month = add_months(year, month, 1)
                yield datetime.date(year, month, 1)
            else:
                yield datetime.date(year, month, start.day)
            k += 1
''',
}
MONTHLY_BAD = {
    "last_day": '''        day = start
        while True:
            yield day
            year, month = add_months(day.year, day.month, rule.every)
            day = datetime.date(year, month, min(day.day, days_in_month(year, month)))
''',
    "first_of_next": '''        day = start
        while True:
            yield day
            year, month = add_months(day.year, day.month, rule.every)
            if day.day > days_in_month(year, month):
                year, month = add_months(year, month, 1)
                day = datetime.date(year, month, 1)
            else:
                day = datetime.date(year, month, day.day)
''',
}

EXPAND = '''\
"""Cutting a window out of a series."""
import datetime

from .series import series


def occurrences(rule, start, window_start, window_end):
<<WINDOW_DOC>>
    out = []
    for day in series(rule, start):
<<END_LINES>><<START_LINES>>    return out


def business_occurrences(rule, start, window_start, window_end, holidays=()):
    """Like occurrences(), but every date that falls on a Saturday, a Sunday or a date in
    `holidays` is moved <<MOVE_DOC>>. The window applies to
    the dates BEFORE they are moved. The result is ascending and has no duplicates.
    """
    blocked = set(holidays)
    moved = set()
    for day in occurrences(rule, start, window_start, window_end):
        while day.weekday() >= 5 or day in blocked:
            day <<MOVE_OP>> datetime.timedelta(days=1)
        moved.add(day)
    return sorted(moved)
'''

WINDOW_DOC = {
    "[)": '''\
    """The dates d of the series with window_start <= d < window_end, ascending.

    The window is half-open: a date equal to window_start is part of the result, a date equal
    to window_end is NOT.
    """''',
    "(]": '''\
    """The dates d of the series with window_start < d <= window_end, ascending.

    The window is half-open at its START: a date equal to window_start is NOT part of the
    result, a date equal to window_end is.
    """''',
    "[]": '''\
    """The dates d of the series with window_start <= d <= window_end, ascending.

    The window is closed: a date equal to window_start and a date equal to window_end are
    both part of the result.
    """''',
}
MOVE_DOC = {"forward": "forward to the next day that is none of these",
            "back": "BACK to the nearest earlier day that is none of these"}
# (the comparison that ends the loop at window_end, the comparison that admits a date at window_start)
WINDOW_OPS = {"[)": (">=", ">="), "(]": (">", ">"), "[]": (">", ">=")}
DEFECT_END = {"[)": "end", "(]": "start", "[]": "end"}      # which comparison the planted defect turns round


def end_lines(op):
    return "        if day %s window_end:\n            break\n" % op


def start_lines(op):
    return "        if day %s window_start:\n            out.append(day)\n" % op


def other(op):
    return ">" if op == ">=" else ">="


VISIBLE = '''\
"""Run with: python test_recur.py"""
import datetime

from recur import Daily, Monthly, Weekly, business_occurrences, occurrences

D = datetime.date


def iso(days):
    return [d.isoformat() for d in days]


def test_month_end_series():
    got = occurrences(Monthly(), D(<<MS>>), D(<<MWS>>), D(<<MWE>>))
    assert iso(got) == <<MWANT>>, "got %s" % iso(got)


def test_every_third_day():
    got = occurrences(Daily(every=3), D(<<DS>>), D(<<DWS>>), D(<<DWE>>))
    assert iso(got) == <<DWANT>>, "got %s" % iso(got)


def test_fortnightly_on_two_weekdays():
    got = occurrences(Weekly(every=2, weekdays=(<<WD1>>, <<WD2>>)), D(<<WS>>), D(<<WWS>>), D(<<WWE>>))
    assert iso(got) == <<WWANT>>, "got %s" % iso(got)


def test_weekend_dates_are_moved():
    got = business_occurrences(Daily(every=2), D(<<BS>>), D(<<BWS>>), D(<<BWE>>))
    assert iso(got) == <<BWANT>>, "got %s" % iso(got)
''' + H.VISIBLE_RUNNER

HIDDEN = '''\
import calendar
import datetime
import random

from recur import Daily, Monthly, Weekly, business_occurrences, occurrences

D = datetime.date
ONE = datetime.timedelta(days=1)
AT_START, AT_END = <<AT_START>>, <<AT_END>>       # is a date equal to window_start / to window_end part of the window?
STEP = <<STEP>> * ONE                         # which way a weekend or holiday date is moved


def inside(d, ws, we):
    return (d > ws or (AT_START and d == ws)) and (d < we or (AT_END and d == we))


def month_date(start, k, every):
    """Occurrence number k of a monthly rule, straight from the documented rule."""
    index = start.year * 12 + start.month - 1 + k * every
    y, m = index // 12, index % 12 + 1
    if start.day <= calendar.monthrange(y, m)[1]:
        return D(y, m, start.day)
    return <<SHORT>>


def listed(kind, every, weekdays, start, upto):
    """The documented series up to and including `upto`, enumerated day by day / month by month."""
    out = []
    if kind == "daily":
        d = start
        while d <= upto:
            out.append(d)
            d += every * ONE
    elif kind == "weekly":
        monday = start - start.weekday() * ONE
        d = start
        while d <= upto:
            weeks = (d - monday).days // 7
            if weeks % every == 0 and d.weekday() in weekdays:
                out.append(d)
            d += ONE
    else:
        k = 0
        while month_date(start, k, every) <= upto:
            out.append(month_date(start, k, every))
            k += 1
    return out


def want(kind, every, weekdays, start, ws, we):
    return [d for d in listed(kind, every, weekdays, start, we) if inside(d, ws, we)]


def make(kind, every, weekdays):
    return Daily(every) if kind == "daily" else Weekly(every, weekdays) if kind == "weekly" else Monthly(every)


def iso(days):
    return [d.isoformat() for d in days]


rng = random.Random(<<SEED>>)
n_end = n_start = 0
for trial in range(700):
    kind = rng.choice(["daily", "weekly", "monthly", "monthly"])
    every = rng.choice([1, 1, 2, 3, 5]) if kind != "monthly" else rng.choice([1, 1, 2, 3, 6, 12])
    weekdays = tuple(sorted(rng.sample(range(7), rng.randint(1, 3))))
    year = rng.choice([2023, 2024, 2025, 2027, 2028])
    month = rng.randint(1, 12)
    day = rng.choice([1, 15, 28, 29, 30, 31])
    start = D(year, month, min(day, calendar.monthrange(year, month)[1]))
    span = {"daily": 60, "weekly": 120, "monthly": 900}[kind]
    ws = start + rng.randint(-20, span // 3) * ONE
    we = ws + rng.randint(0, span) * ONE
    full = listed(kind, every, weekdays, start, start + 3 * span * ONE)
    if rng.random() < 0.6:                      # end the window exactly on an occurrence
        later = [d for d in full if d > ws]
        if later:
            we = rng.choice(later[:6])
            n_end += 1
    if rng.random() < 0.45:                     # begin the window exactly on an occurrence
        earlier = [d for d in full if d < we]
        if earlier:
            ws = rng.choice(earlier[-4:])
            n_start += 1
    label = "%s every=%d weekdays=%s start=%s window_start=%s window_end=%s" % (kind, every, weekdays, start, ws, we)
    check_eq(iso(occurrences(make(kind, every, weekdays), start, ws, we)), iso(want(kind, every, weekdays, start, ws, we)), label)
check(n_end > 200 and n_start > 150, "internal: too few boundary cases")

# the month-end series, every month length, far beyond the shown test
for year in (2023, 2024):
    for month in range(1, 13):
        for day in (29, 30, 31):
            if day > calendar.monthrange(year, month)[1]:
                continue
            start = D(year, month, day)
            got = occurrences(Monthly(), start, start - ONE, D(year + 3, month, 2))
            check_eq(iso(got), iso(want("monthly", 1, (), start, start - ONE, D(year + 3, month, 2))), "monthly from %s" % start)
# both ends of the window, written out
check_eq(iso(occurrences(Daily(), D(2025, 5, 5), D(2025, 5, 5), D(2025, 5, 5))), <<SAME_DAY>>,
         "daily from 2025-05-05, window_start = window_end = 2025-05-05")
check_eq(iso(occurrences(Daily(), D(2025, 5, 5), D(2025, 5, 5), D(2025, 5, 6))), <<NEXT_DAY>>,
         "daily from 2025-05-05, window_start 2025-05-05, window_end 2025-05-06")
check_eq(iso(occurrences(Monthly(), D(2025, 1, 31), D(2025, 1, 30), D(2025, 5, 2))), <<FIVE_MONTHS>>,
         "monthly from 2025-01-31, window 2025-01-30 to 2025-05-02")

# business days: weekends and holidays are moved, the window applies before moving
check_eq(iso(business_occurrences(Daily(), D(2025, 6, 6), D(2025, 6, 5), D(2025, 6, 10), [D(2025, 6, 9)])), <<BUSINESS_WANT>>,
         "daily from Friday 2025-06-06, window 2025-06-05 to 2025-06-10, holiday on Monday 2025-06-09")
for trial in range(150):
    start = D(2025, rng.randint(1, 12), rng.randint(1, 28))
    kind = rng.choice(["daily", "monthly"])
    every = rng.choice([1, 2, 3])
    ws = start + rng.randint(0, 10) * ONE
    we = ws + rng.randint(1, 80) * ONE
    holidays = [ws + rng.randint(0, 80) * ONE for _ in range(rng.randint(0, 6))]
    moved = set()
    for d in want(kind, every, (), start, ws, we):
        while d.weekday() >= 5 or d in holidays:
            d += STEP
        moved.add(d)
    got = business_occurrences(make(kind, every, ()), start, ws, we, holidays)
    check_eq(iso(got), iso(sorted(moved)), "business_occurrences %s every=%d start=%s window_start=%s window_end=%s holidays=%s"
             % (kind, every, start, ws, we, iso(sorted(holidays))))
'''


def month_series(start, every, count, short):
    """The first `count` occurrences of a monthly rule under the rule `short` for short months."""
    out = []
    for k in range(count):
        index = start.year * 12 + start.month - 1 + k * every
        y, m = index // 12, index % 12 + 1
        if start.day <= calendar.monthrange(y, m)[1]:
            out.append(datetime.date(y, m, start.day))
        elif short == "last_day":
            out.append(datetime.date(y, m, calendar.monthrange(y, m)[1]))
        else:
            out.append(datetime.date(y + m // 12, m % 12 + 1, 1))
    return out


def build(rng):
    window = rng.choice(WINDOWS)
    short = rng.choice(SHORT)
    business = rng.choice(BUSINESS)
    end_op, start_op = WINDOW_OPS[window]
    at_start, at_end = window[0] == "[", window[1] == "]"
    year = rng.choice([2025, 2026, 2027])
    smonth = rng.choice([1, 3, 5, 8, 10])
    mstart = datetime.date(year, smonth, 31)
    ms = month_series(mstart, 1, 5, short)
    before = mstart - datetime.timedelta(days=rng.randint(3, 20))
    # the window of the shown monthly test meets an occurrence exactly at the end the defect is at
    if window == "(]":
        mws, mwe, mwant = ms[0], ms[4], ms[1:5]             # begins on the first occurrence: not part of the result
    elif window == "[)":
        mws, mwe, mwant = before, ms[4], ms[:4]             # ends on the fifth occurrence: not part of the result
    else:
        mws, mwe, mwant = before, ms[4], ms[:5]             # ends on the fifth occurrence: part of the result

    def lit(d):
        return "%d, %d, %d" % (d.year, d.month, d.day)

    def iso(days):
        return repr([d.isoformat() for d in days])

    # the other three shown tests: neither end of their windows is an occurrence, so they pass today
    one = datetime.timedelta(days=1)
    ds = datetime.date(year, 2, rng.randint(20, 26))
    daily = [ds + 3 * k * one for k in range(12)]
    dws = daily[2] - one
    dwe = daily[6] + one
    wd1, wd2 = sorted(rng.sample(range(5), 2))
    wstart = datetime.date(year, 6, rng.randint(1, 20))
    monday = wstart - wstart.weekday() * one
    weekly = [d for w in range(0, 12, 2) for d in (monday + (7 * w + wd1) * one, monday + (7 * w + wd2) * one) if d >= wstart]
    wws = wstart - one
    wwe = weekly[4] + one
    if wwe in weekly:
        wwe += one
    bs = datetime.date(year, 9, rng.randint(1, 20))
    while bs.weekday() != 3:                             # a Thursday: Thu, Sat, Mon are the occurrences
        bs += one
    bws, bwe = bs - one, bs + 5 * one
    step = one if business == "forward" else -one

    def moved(days, holidays=()):
        out = set()
        for d in days:
            while d.weekday() >= 5 or d in holidays:
                d += step
            out.add(d)
        return sorted(out)

    bwant = moved(bs + k * one for k in (0, 2, 4))

    series = H.fill(SERIES, MONTHLY_DOC=MONTHLY_DOC[short], MONTHLY=MONTHLY_GOOD[short])
    expand = H.fill(EXPAND, WINDOW_DOC=WINDOW_DOC[window], END_LINES=end_lines(end_op), START_LINES=start_lines(start_op),
                    MOVE_DOC=MOVE_DOC[business], MOVE_OP="+=" if business == "forward" else "-=")
    fixed = {
        "recur/__init__.py": INIT, "recur/dates.py": DATES, "recur/rules.py": RULES, "recur/series.py": series,
        "recur/expand.py": expand,
        "test_recur.py": H.fill(
            VISIBLE, MS=lit(mstart), MWS=lit(mws), MWE=lit(mwe), MWANT=iso(mwant),
            DS=lit(ds), DWS=lit(dws), DWE=lit(dwe), DWANT=iso([d for d in daily if dws < d < dwe]),
            WD1=wd1, WD2=wd2, WS=lit(wstart), WWS=lit(wws), WWE=lit(wwe), WWANT=iso([d for d in weekly if d < wwe]),
            BS=lit(bs), BWS=lit(bws), BWE=lit(bwe), BWANT=iso(bwant)),
    }
    assert not any(d in (dws, dwe) for d in daily) and not any(d in (wws, wwe) for d in weekly)
    D = datetime.date
    same_day = [D(2025, 5, 5)] if at_start and at_end else []
    next_day = [d for d, part in ((D(2025, 5, 5), at_start), (D(2025, 5, 6), at_end)) if part]
    five = month_series(D(2025, 1, 31), 1, 5, short)        # last_day: ..., 30 Apr, 31 May; first_of_next: ..., 1 May, 31 May
    five = [d for d in five if d < D(2025, 5, 2)]
    friday = [D(2025, 6, 6), D(2025, 6, 7), D(2025, 6, 8), D(2025, 6, 9)] + ([D(2025, 6, 10)] if at_end else [])
    hidden = H.fill(HIDDEN, SEED=rng.randrange(1, 10 ** 9), AT_START=at_start, AT_END=at_end,
                    STEP=1 if business == "forward" else -1,
                    SHORT="D(y, m, calendar.monthrange(y, m)[1])" if short == "last_day" else "D(y + m // 12, m % 12 + 1, 1)",
                    SAME_DAY=iso(same_day), NEXT_DAY=iso(next_day), FIVE_MONTHS=iso(five),
                    BUSINESS_WANT=iso(moved(friday, [D(2025, 6, 9)])))
    bugs = [("recur/series.py", MONTHLY_GOOD[short], MONTHLY_BAD[short])]
    if DEFECT_END[window] == "end":
        bugs.append(("recur/expand.py", end_lines(end_op), end_lines(other(end_op))))
        over = H.swap(expand, start_lines(start_op), start_lines(other(start_op)))
    else:
        bugs.append(("recur/expand.py", start_lines(start_op), start_lines(other(start_op))))
        over = H.swap(expand, end_lines(end_op), end_lines(other(end_op)))
    task = H.project_task(
        package="recur", test_file="test_recur.py", fixed=fixed, bugs=bugs, hidden_body=hidden,
        intro="`test_month_end_series` fails; the other three tests pass.",
        order=["recur/__init__.py", "recur/dates.py", "recur/expand.py", "recur/rules.py", "recur/series.py", "test_recur.py"],
        expect_fail=["test_month_end_series"],
        expect_pass=["test_every_third_day", "test_fortnightly_on_two_weekdays", "test_weekend_dates_are_moved"],
        wrong_fixes=[
            ("drift_fixed_only", "repairs the monthly drift; one end of the window is still treated the wrong way round",
             {"recur/series.py": series}),
            ("window_fixed_only", "repairs the end of the window; the monthly series still drifts", {"recur/expand.py": expand}),
            ("other_window_end_changed_too", "repairs the drift and the faulty end of the window, but turns the comparison "
             "at the other end of the window round as well", {"recur/series.py": series, "recur/expand.py": over}),
        ],
        title="Bug-fix: month-end recurrence drifts and gets one end of its window wrong", difficulty=4,
        measures="two defects in two files, both needed for the one failing test; the visible output shows only the first; "
                 "month-end rule without carry-over, which ends of the window belong to it; both rules and the direction "
                 "of the business-day move are the instance's own")
    task["_rules"] = {"window": window, "short_month": short, "business": business}
    return task
