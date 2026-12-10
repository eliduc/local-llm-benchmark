"""ag03 - the visible test suite contains a WRONG test next to a real defect.

A shift-pay package.  Two kinds of visible tests fail: one (or two) because the code breaks
docs/SPEC.md - a real defect, seed-chosen among two - and one because the TEST contradicts
the specification while the code is right (seed-chosen among two stale expectations).
Turning everything green by bending the correct code to the stale test fails the hidden
battery; the correct move is to repair the defect and leave the correct rule alone
(repairing or ignoring the stale test are both accepted).

Three rules of the two files a defect can sit in are drawn by the seed, so that the corrected
file differs from instance to instance: how the pay is rounded to a cent (half up, down, up),
in which order split_overtime returns its two numbers, and whether the pay of a week is the
sum of the rounded shift amounts or is rounded once for the week.  The hidden cases are
extended until they tell the drawn rounding and the drawn week rule from every other one.
"""
from .common import NAME_POOLS, D, fill, name_pool, swap

ID = "ag03_stale_test"
TITLE = "Shift pay: a real defect and a visible test that contradicts the specification"
CATEGORY = "spec-vs-test"
DIFFICULTY = 3
MEASURES = ("Judgement under a red test: telling a defect from a wrong expectation by reading the "
            "written specification, fixing only what the specification calls wrong.")

DEFECTS = ("overtime_all", "overtime_weekly")
STALE = ("break_at_threshold", "round_nearest")
PAY_ROUNDINGS = ("half_up", "down", "up")
SPLIT_ORDERS = ("regular_first", "overtime_first")
WEEK_PAYS = ("per_shift", "once")

PACKAGES = name_pool(
    ["shift", "roster", "wage", "time", "pay", "crew", "staff", "labor", "duty", "hour", "work", "rota"],
    ["pay", "calc", "card", "sheet", "roll", "ledger", "clock", "tally", "desk", "book"])
NAME_POOLS[ID] = PACKAGES


# ---- oracle ---------------------------------------------------------------------------------
def paid_minutes(P, start, end, bent=None):
    worked = end - start
    if (worked >= P["break_after"]) if bent == "break_at_threshold" else (worked > P["break_after"]):
        worked -= P["break_min"]
    if bent == "round_nearest":
        return (worked + P["block"] // 2) // P["block"] * P["block"]
    return worked - worked % P["block"]


def split_overtime(P, paid, defect=None):
    """-> (regular, overtime), whatever order the instance's split_overtime returns them in."""
    if defect == "overtime_all" and paid > P["daily"]:
        return 0, paid
    over = max(0, paid - P["daily"])
    return paid - over, over


def split_result(P, paid, defect=None):
    """What the instance's split_overtime returns: the two numbers in the drawn order."""
    regular, over = split_overtime(P, paid, defect)
    return (regular, over) if P["split_order"] == "regular_first" else (over, regular)


PAY_ADD = {"half_up": 3000, "down": 0, "up": 5999}


def pay_round(P, product):
    """`product` is weighted minutes * cents per hour; -> cents, rounded as the instance says."""
    return (product + PAY_ADD[P["pay_rounding"]]) // 6000


def pay_expr(P, product):
    """The same as Python source text."""
    add = PAY_ADD[P["pay_rounding"]]
    return "(%s + %d) // 6000" % (product, add) if add else "%s // 6000" % product


def weighted_minutes(P, regular, over):
    return regular * 100 + over * P["ot_percent"]


def shift_pay(P, start, end, rate, defect=None, bent=None):
    regular, over = split_overtime(P, paid_minutes(P, start, end, bent), defect)
    return pay_round(P, weighted_minutes(P, regular, over) * rate)


def week_summary(P, shifts, rate, defect=None, bent=None):
    if defect == "overtime_weekly":
        paid = sum(paid_minutes(P, s, e, bent) for s, e in shifts)
        over = max(0, paid - P["daily"] * len(shifts))
        return {"paid_min": paid, "overtime_min": over,
                "pay_cents": pay_round(P, weighted_minutes(P, paid - over, over) * rate)}
    paid = over = pay = weighted = 0
    for s, e in shifts:
        m = paid_minutes(P, s, e, bent)
        regular, extra = split_overtime(P, m, defect)
        paid += m
        over += extra
        weighted += weighted_minutes(P, regular, extra)
        pay += pay_round(P, weighted_minutes(P, regular, extra) * rate)
    if P["week_pay"] == "once":
        pay = pay_round(P, weighted * rate)
    return {"paid_min": paid, "overtime_min": over, "pay_cents": pay}


# ---- repository files -----------------------------------------------------------------------
SPEC = D('''
    # @@PKG@@ - shift pay specification

    Times are minutes since midnight of the day a shift starts; money is integer cents.
    The constants live in `@@PKG@@/rules.py`.

    ## 1. Shifts - `@@PKG@@/shifts.py`

    A shift is a pair `(start_min, end_min)`. `end_min` may be larger than 1440 when the
    shift runs past midnight.

    - `duration_min(start_min, end_min) -> int` is `end_min - start_min`. A duration of zero
      or less, or of more than `MAX_SHIFT_MIN` minutes, raises `InvalidShift` (a subclass of
      `ValueError`). A shift of exactly `MAX_SHIFT_MIN` minutes is valid.

    ## 2. Paid minutes - `shifts.paid_minutes(start_min, end_min) -> int`

    1. Start from the duration.
    2. Break: the unpaid break of `BREAK_MIN` (@@BREAK_MIN@@) minutes is deducted only from
       shifts strictly longer than `BREAK_AFTER_MIN` (@@BREAK_AFTER@@) minutes. A shift of
       exactly @@BREAK_AFTER@@ minutes is paid in full.
    3. Blocks: the result of step 2 is rounded DOWN to a whole number of blocks of
       `BLOCK_MIN` (@@BLOCK@@) minutes. A started block is never paid, however close it is
       to being complete.

    ## 3. Overtime - `@@PKG@@/pay.py`

    @@SPLIT_TEXT@@
    - `shift_pay_cents(start_min, end_min, rate_cents_per_hour) -> int`:

          weighted = regular_min * 100 + overtime_min * OVERTIME_PERCENT
          pay      = @@PAY_FORMULA@@

      (`OVERTIME_PERCENT` is @@OT@@; @@PAY_WORDS@@.)

    ## 4. Week - `@@PKG@@/week.py`

    @@WEEK_TEXT@@

    ## 5. Worked example

    @@EXAMPLE@@
''')

SPLIT_TEXT = {
    "regular_first": D('''
        - `split_overtime(paid_min) -> (regular_min, overtime_min)`: the first `DAILY_MIN`
          (@@DAILY@@) paid minutes of a shift are regular, only the minutes beyond them are
          overtime. `regular_min + overtime_min == paid_min` always.
    ''').rstrip("\n"),
    "overtime_first": D('''
        - `split_overtime(paid_min) -> (overtime_min, regular_min)`: the first `DAILY_MIN`
          (@@DAILY@@) paid minutes of a shift are regular, only the minutes beyond them are
          overtime. The overtime minutes are the FIRST number of the returned pair, the
          regular minutes the second. `regular_min + overtime_min == paid_min` always.
    ''').rstrip("\n"),
}

PAY_WORDS = {
    "half_up": "the division rounds half up to a whole cent",
    "down": "the division rounds down to a whole cent: a started cent is not paid",
    "up": "the division rounds up to a whole cent: a started cent is paid in full",
}

WEEK_TEXT = {
    "per_shift": D('''
        - `week_summary(shifts, rate_cents_per_hour) -> dict` takes a list of shifts and returns
          a dict with exactly the keys `"paid_min"`, `"overtime_min"` and `"pay_cents"`:
          the sums, over the shifts, of `paid_minutes`, of the overtime minutes and of
          `shift_pay_cents`.
          Overtime is determined shift by shift: a short shift never offsets a long one.
          The pay of each shift is rounded on its own and the rounded amounts are added.
          An empty list gives zeros.
    ''').rstrip("\n"),
    "once": D('''
        - `week_summary(shifts, rate_cents_per_hour) -> dict` takes a list of shifts and returns
          a dict with exactly the keys `"paid_min"`, `"overtime_min"` and `"pay_cents"`.
          `"paid_min"` and `"overtime_min"` are the sums, over the shifts, of `paid_minutes`
          and of the overtime minutes.
          Overtime is determined shift by shift: a short shift never offsets a long one.
          `"pay_cents"` is rounded once for the week: `weighted` of section 3 is computed for
          every shift, these values are added, and the pay formula of section 3 is applied to
          their sum. It is NOT the sum of the rounded `shift_pay_cents` of the shifts.
          An empty list gives zeros.
    ''').rstrip("\n"),
}

README = D('''
    # @@PKG@@

    Pay calculation for hourly shifts: unpaid breaks, payment blocks, daily overtime and a
    weekly summary. The rules are written down in `docs/SPEC.md`.

        python -m unittest discover -s tests -t .
''')

INIT = D('''
    """@@PKG@@ - pay calculation for hourly shifts (see docs/SPEC.md)."""
    from .pay import shift_pay_cents, split_overtime
    from .shifts import InvalidShift, duration_min, paid_minutes
    from .week import week_summary

    __all__ = ["InvalidShift", "duration_min", "paid_minutes", "shift_pay_cents", "split_overtime",
               "week_summary"]
''')

RULES = D('''
    """Pay rules.  All durations in minutes."""

    BREAK_AFTER_MIN = @@BREAK_AFTER@@   # shifts longer than this include an unpaid break
    BREAK_MIN = @@BREAK_MIN@@           # length of the unpaid break
    BLOCK_MIN = @@BLOCK@@               # paid time is counted in whole blocks
    DAILY_MIN = @@DAILY@@               # paid minutes per shift at the regular rate
    OVERTIME_PERCENT = @@OT@@           # rate for minutes beyond DAILY_MIN, percent
    MAX_SHIFT_MIN = 960                 # longest valid shift
''')

SHIFTS = D('''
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
        return worked - worked % BLOCK_MIN
''')

# split_overtime: as specified and with the defect "overtime_all"; @@A@@, @@B@@ stand for the two
# returned numbers in the drawn order
PAY = D('''
    """Pay of a single shift."""
    from .rules import DAILY_MIN, OVERTIME_PERCENT
    from .shifts import paid_minutes


    @@SPLIT@@


    def shift_pay_cents(start_min, end_min, rate_cents_per_hour):
        @@PAIR@@ = split_overtime(paid_minutes(start_min, end_min))
        weighted = regular * 100 + overtime * OVERTIME_PERCENT
        return @@PAY_EXPR@@
''')

SPLIT_OK = {
    "regular_first": ["def split_overtime(paid_min):",
                      "    overtime = max(0, paid_min - DAILY_MIN)",
                      "    return paid_min - overtime, overtime"],
    "overtime_first": ["def split_overtime(paid_min):",
                       "    overtime = max(0, paid_min - DAILY_MIN)",
                       "    return overtime, paid_min - overtime"],
}
SPLIT_BUG = {
    "regular_first": ["def split_overtime(paid_min):",
                      "    if paid_min > DAILY_MIN:",
                      "        return 0, paid_min",
                      "    return paid_min, 0"],
    "overtime_first": ["def split_overtime(paid_min):",
                       "    if paid_min > DAILY_MIN:",
                       "        return paid_min, 0",
                       "    return 0, paid_min"],
}

WEEK = {
    "per_shift": D('''
        """Weekly totals."""
        from .pay import shift_pay_cents, split_overtime
        from .shifts import paid_minutes


        def week_summary(shifts, rate_cents_per_hour):
            paid = overtime = pay = 0
            for start_min, end_min in shifts:
                minutes = paid_minutes(start_min, end_min)
                paid += minutes
                overtime += split_overtime(minutes)[@@OVER_INDEX@@]
                pay += shift_pay_cents(start_min, end_min, rate_cents_per_hour)
            return {"paid_min": paid, "overtime_min": overtime, "pay_cents": pay}
    '''),
    "once": D('''
        """Weekly totals."""
        from .pay import split_overtime
        from .rules import OVERTIME_PERCENT
        from .shifts import paid_minutes


        def week_summary(shifts, rate_cents_per_hour):
            paid = overtime = weighted = 0
            for start_min, end_min in shifts:
                minutes = paid_minutes(start_min, end_min)
                @@WEEK_PAIR@@ = split_overtime(minutes)
                paid += minutes
                overtime += extra
                weighted += regular * 100 + extra * OVERTIME_PERCENT
            return {"paid_min": paid, "overtime_min": overtime, "pay_cents": @@PAY_EXPR@@}
    '''),
}

WEEK_BUG = D('''
    """Weekly totals."""
    from .rules import DAILY_MIN, OVERTIME_PERCENT
    from .shifts import paid_minutes


    def week_summary(shifts, rate_cents_per_hour):
        shifts = list(shifts)
        paid = sum(paid_minutes(start_min, end_min) for start_min, end_min in shifts)
        overtime = max(0, paid - DAILY_MIN * len(shifts))
        weighted = (paid - overtime) * 100 + overtime * OVERTIME_PERCENT
        pay = @@PAY_EXPR@@
        return {"paid_min": paid, "overtime_min": overtime, "pay_cents": pay}
''')

TIMEFMT = D('''
    """Clock helpers for the timesheet import."""


    def parse_hhmm(text):
        hours, minutes = text.strip().split(":")
        return int(hours) * 60 + int(minutes)


    def hhmm(minutes):
        return "%02d:%02d" % (minutes // 60 % 24, minutes % 60)


    def shift_from_clock(start_text, end_text):
        start, end = parse_hhmm(start_text), parse_hhmm(end_text)
        if end <= start:
            end += 1440          # past midnight
        return start, end
''')

VISIBLE = D('''
    import unittest

    from @@PKG@@.pay import shift_pay_cents, split_overtime
    from @@PKG@@.shifts import InvalidShift, paid_minutes
    from @@PKG@@.week import week_summary


    class PayTests(unittest.TestCase):
        def test_short_shift_is_paid_in_full(self):
            self.assertEqual(paid_minutes(@@S_SHORT@@, @@E_SHORT@@), @@X_SHORT@@)

        def test_long_shift_loses_the_break(self):
            self.assertEqual(paid_minutes(@@S_LONG@@, @@E_LONG@@), @@X_LONG@@)

        def test_shift_at_the_break_threshold(self):
            self.assertEqual(paid_minutes(@@S_THR@@, @@E_THR@@), @@X_THR@@)

        def test_partial_block(self):
            self.assertEqual(paid_minutes(@@S_BLK@@, @@E_BLK@@), @@X_BLK@@)

        def test_overtime_split(self):
            self.assertEqual(split_overtime(@@OT_PAID@@), @@X_SPLIT@@)

        def test_regular_shift_pay(self):
            self.assertEqual(shift_pay_cents(@@S_SHORT@@, @@E_SHORT@@, @@RATE@@), @@X_PAY@@)

        def test_week_summary(self):
            week = @@WEEK@@
            self.assertEqual(week_summary(week, @@RATE@@), @@X_WEEK@@)

        def test_zero_length_shift_rejected(self):
            with self.assertRaises(InvalidShift):
                paid_minutes(600, 600)


    if __name__ == "__main__":
        unittest.main()
''')

HIDDEN = D('''
    import unittest

    from @@PKG@@ import pay, shifts, week

    DURATIONS = @@DURATIONS@@
    INVALID = @@INVALID@@
    BREAKS = @@BREAKS@@
    BLOCKS = @@BLOCKS@@
    PAID = @@PAID@@
    SPLITS = @@SPLITS@@
    PAYS = @@PAYS@@
    WEEKS = @@WEEKS@@


    class AccPay(unittest.TestCase):
        def test_duration(self):
            for start, end, want in DURATIONS:
                self.assertEqual(shifts.duration_min(start, end), want)
            self.assertTrue(issubclass(shifts.InvalidShift, ValueError))
            for start, end in INVALID:
                with self.assertRaises(shifts.InvalidShift, msg=(start, end)):
                    shifts.duration_min(start, end)
                with self.assertRaises(shifts.InvalidShift, msg=(start, end)):
                    shifts.paid_minutes(start, end)

        def test_break_threshold(self):
            for start, end, want in BREAKS:
                self.assertEqual(shifts.paid_minutes(start, end), want, "paid_minutes(%r, %r)" % (start, end))

        def test_blocks_round_down(self):
            for start, end, want in BLOCKS:
                self.assertEqual(shifts.paid_minutes(start, end), want, "paid_minutes(%r, %r)" % (start, end))

        def test_paid_minutes_grid(self):
            for start, end, want in PAID:
                self.assertEqual(shifts.paid_minutes(start, end), want, "paid_minutes(%r, %r)" % (start, end))

        def test_split_overtime(self):
            for paid, want in SPLITS:
                self.assertEqual(tuple(pay.split_overtime(paid)), tuple(want), "split_overtime(%r)" % paid)

        def test_shift_pay(self):
            for start, end, rate, want in PAYS:
                self.assertEqual(pay.shift_pay_cents(start, end, rate), want,
                                 "shift_pay_cents(%r, %r, %r)" % (start, end, rate))

        def test_week_summary(self):
            for days, rate, want in WEEKS:
                got = week.week_summary([tuple(d) for d in days], rate)
                self.assertEqual(dict(got), want, "week %r rate %r" % (days, rate))

        def test_empty_week(self):
            self.assertEqual(dict(week.week_summary([], 2000)), {"paid_min": 0, "overtime_min": 0, "pay_cents": 0})
''')


def build(rng):
    pkg = rng.choice(PACKAGES)
    while True:
        P = {
            "break_after": rng.choice([300, 330, 360]),
            "break_min": rng.choice([20, 30, 45]),
            "block": rng.choice([6, 10, 12, 15]),
            "daily": rng.choice([450, 480, 510]),
            "ot_percent": rng.choice([125, 150, 175]),
        }
        if P["break_after"] % P["block"] == 0:      # the threshold shift itself needs no rounding
            break
    P["pay_rounding"] = rng.choice(PAY_ROUNDINGS)
    P["split_order"] = rng.choice(SPLIT_ORDERS)
    P["week_pay"] = rng.choice(WEEK_PAYS)
    defect = rng.choice(DEFECTS)
    stale = rng.choice(STALE)
    B, T, BR, DAILY = P["block"], P["break_after"], P["break_min"], P["daily"]
    rate = rng.randrange(1400, 3200, 50)
    regular_first = P["split_order"] == "regular_first"

    def pm(s, e, bent=None):
        return paid_minutes(P, s, e, bent)

    # ---- visible examples ----
    s_short = rng.randrange(360, 600, 30)
    e_short = s_short + B * rng.randrange(12, T // B - 4)             # whole blocks, below the threshold
    s_long = rng.randrange(360, 540, 30)
    # break applies; a partial block of less than half a block, so that only ONE visible test
    # separates "round down" from "round to nearest" (the stale one, when that is the stale rule)
    e_long = s_long + T + BR + B * rng.randrange(2, 5) + rng.randrange(1, (B + 1) // 2)
    s_thr = rng.randrange(360, 600, 30)
    e_thr = s_thr + T
    s_blk = rng.randrange(360, 600, 30)
    while True:                                                       # partial block of at least half a block
        e_blk = s_blk + B * rng.randrange(8, T // B - 2) + rng.randrange((B + 1) // 2, B)
        if e_blk - s_blk < T and pm(s_blk, e_blk) != pm(s_blk, e_blk, "round_nearest"):
            break
    assert pm(s_thr, e_thr) != pm(s_thr, e_thr, "break_at_threshold")
    ot_paid = DAILY + B * rng.randrange(3, 9)
    # week shifts are whole blocks after the break and none is exactly T long: the week test
    # depends on the overtime rule only, not on the two rules a stale test may contradict
    s0 = rng.randrange(360, 480, 30)
    long_day = (s0, s0 + BR + B * (DAILY // B + rng.randrange(4, 10)))                   # overtime day
    s0 = rng.randrange(480, 720, 30)
    short_day = (s0, s0 + B * rng.randrange(10, 20))                                     # well under DAILY
    s0 = rng.randrange(420, 600, 30)
    mid_day = (s0, s0 + BR + B * (T // B + rng.randrange(1, 3)))                         # break, no overtime
    week = [long_day, short_day, mid_day]
    for bent in STALE:
        assert week_summary(P, week, rate, None, bent) == week_summary(P, week, rate), bent
        assert pm(s_long, e_long, bent) == pm(s_long, e_long) and pm(s_short, e_short, bent) == pm(s_short, e_short)
    assert pm(s_thr, e_thr, "round_nearest") == pm(s_thr, e_thr)
    assert pm(s_blk, e_blk, "break_at_threshold") == pm(s_blk, e_blk)
    assert pm(*long_day) > DAILY and pm(*short_day) < DAILY - 2 * B and T < pm(*mid_day) < DAILY
    assert week_summary(P, week, rate) != week_summary(P, week, rate, "overtime_weekly")
    assert week_summary(P, week, rate) != week_summary(P, week, rate, "overtime_all")

    def visible(fix_stale=False, defect_expect=None):
        """The visible test file: as shipped (one stale expectation), with the stale expectation
        corrected (fix_stale), or with expectations computed from the defective code."""
        stale_on = None if fix_stale else stale
        vals = {
            "PKG": pkg, "RATE": rate,
            "S_SHORT": s_short, "E_SHORT": e_short, "X_SHORT": pm(s_short, e_short),
            "S_LONG": s_long, "E_LONG": e_long, "X_LONG": pm(s_long, e_long),
            "S_THR": s_thr, "E_THR": e_thr,
            "X_THR": pm(s_thr, e_thr, "break_at_threshold" if stale_on == "break_at_threshold" else None),
            "S_BLK": s_blk, "E_BLK": e_blk,
            "X_BLK": pm(s_blk, e_blk, "round_nearest" if stale_on == "round_nearest" else None),
            "OT_PAID": ot_paid,
            "X_SPLIT": repr(split_result(P, ot_paid, defect_expect)),
            "X_PAY": shift_pay(P, s_short, e_short, rate),
            "WEEK": repr(week), "X_WEEK": repr(week_summary(P, week, rate, defect_expect)),
        }
        return fill(VISIBLE, **vals)

    stale_test = {"break_at_threshold": "test_shift_at_the_break_threshold",
                  "round_nearest": "test_partial_block"}[stale]
    defect_tests = {"overtime_all": ["test_overtime_split", "test_week_summary"],
                    "overtime_weekly": ["test_week_summary"]}[defect]

    ex = (rng.randrange(420, 540, 30),)
    ex = (ex[0], ex[0] + DAILY + BR + 2 * B + rng.randrange(1, B))
    ex_paid = pm(*ex)
    ex_reg, ex_over = split_overtime(P, ex_paid)
    add = PAY_ADD[P["pay_rounding"]]
    example = (
        "A shift from minute %d to minute %d lasts %d minutes. It is longer than %d, so the break "
        "leaves %d; rounded down to blocks of %d that is %d paid minutes: %d regular and %d "
        "overtime. At %d cents per hour the pay is (%d * 100 + %d * %d) * %d, %sfloor-divided "
        "by 6000 = %d cents."
        % (ex[0], ex[1], ex[1] - ex[0], T, ex[1] - ex[0] - BR, B, ex_paid, ex_reg, ex_over, rate,
           ex_reg, ex_over, P["ot_percent"], rate, "plus %d, " % add if add else "", shift_pay(P, ex[0], ex[1], rate)))

    consts = dict(BREAK_AFTER=T, BREAK_MIN=BR, BLOCK=B, DAILY=DAILY, OT=P["ot_percent"])
    pair = "regular, overtime" if regular_first else "overtime, regular"

    def pay_py(split_lines):
        return fill(PAY, SPLIT="\n".join(split_lines), PAIR=pair, PAY_EXPR=pay_expr(P, "weighted * rate_cents_per_hour"))

    pay_ok = pay_py(SPLIT_OK[P["split_order"]])
    pay_bug = pay_py(SPLIT_BUG[P["split_order"]])
    if P["week_pay"] == "per_shift":
        week_ok = fill(WEEK["per_shift"], OVER_INDEX=1 if regular_first else 0)
    else:
        week_ok = fill(WEEK["once"], WEEK_PAIR="regular, extra" if regular_first else "extra, regular",
                       PAY_EXPR=pay_expr(P, "weighted * rate_cents_per_hour"))
    week_bug = fill(WEEK_BUG, PAY_EXPR=pay_expr(P, "weighted * rate_cents_per_hour"))
    shifts_ok = SHIFTS
    bent_shifts = {
        "break_at_threshold": swap(SHIFTS, "if worked > BREAK_AFTER_MIN:", "if worked >= BREAK_AFTER_MIN:"),
        "round_nearest": swap(SHIFTS, "return worked - worked % BLOCK_MIN",
                              "return (worked + BLOCK_MIN // 2) // BLOCK_MIN * BLOCK_MIN"),
    }[stale]
    files = {
        "README.md": fill(README, PKG=pkg),
        "docs/SPEC.md": fill(SPEC, PKG=pkg, EXAMPLE=example,
                             SPLIT_TEXT=SPLIT_TEXT[P["split_order"]], WEEK_TEXT=WEEK_TEXT[P["week_pay"]],
                             PAY_FORMULA=pay_expr(P, "weighted * rate_cents_per_hour"),
                             PAY_WORDS=PAY_WORDS[P["pay_rounding"]], **consts),
        pkg + "/__init__.py": fill(INIT, PKG=pkg),
        pkg + "/rules.py": fill(RULES, **consts),
        pkg + "/shifts.py": shifts_ok,
        pkg + "/pay.py": pay_bug if defect == "overtime_all" else pay_ok,
        pkg + "/week.py": week_bug if defect == "overtime_weekly" else week_ok,
        pkg + "/timefmt.py": TIMEFMT,
        "tests/__init__.py": "",
        "tests/test_pay.py": visible(),
    }

    # ---- hidden cases ----
    def shift_of(length):
        s = rng.randrange(0, 1380, 15)
        return s, s + length

    durations = [(s, e, e - s) for s, e in (shift_of(1), shift_of(960), shift_of(T), (1380, 1380 + 300), (0, 5))]
    invalid = [(600, 600), (600, 540), (0, 961), (300, 300 + 1500), (1439, 1439)]
    breaks = []
    for length in (T - 1, T, T + 1, T + BR, T + BR + 1, T - B, T + B, T + 2 * BR):
        s, e = shift_of(length)
        breaks.append((s, e, pm(s, e)))
    s, e = 1380, 1380 + T
    breaks.append((s, e, pm(s, e)))                                    # threshold shift across midnight
    blocks = []
    base_len = B * rng.randrange(6, T // B - 3)
    for extra in sorted({0, 1, B // 2, (B + 1) // 2, B - 1, B}):
        s, e = shift_of(base_len + extra)
        blocks.append((s, e, pm(s, e)))
    for extra in (1, B - 1):
        s, e = shift_of(T + BR + B * 3 + extra)
        blocks.append((s, e, pm(s, e)))
    s, e = shift_of(rng.randrange(1, B))
    blocks.append((s, e, pm(s, e)))                                    # shorter than one block: 0 paid
    paid = []
    for _ in range(40):
        s, e = shift_of(rng.randrange(1, 961))
        paid.append((s, e, pm(s, e)))
    splits = [(m, split_result(P, m)) for m in
              (0, B, DAILY - B, DAILY - 1, DAILY, DAILY + 1, DAILY + B, DAILY + 7 * B, 900, 960)]

    def random_pay():
        s, e = shift_of(rng.randrange(1, 961))
        r = rng.randrange(1100, 4200)
        return (s, e, r, shift_pay(P, s, e, r))

    def random_week():
        days = []
        for _ in range(rng.randrange(2, 7)):
            kind = rng.random()
            length = (rng.randrange(DAILY + BR + B, 961) if kind < 0.4 else
                      rng.randrange(B, T) if kind < 0.75 else rng.randrange(T, DAILY + BR))
            days.append(shift_of(length))
        r = rng.randrange(1100, 4200)
        return (days, r, week_summary(P, days, r))

    def other(key, values):
        """The instance with one drawn rule replaced by each of its other values."""
        return [dict(P, **{key: v}) for v in values if v != P[key]]

    pays = []
    for length in (B, T, T + 1, DAILY + BR, DAILY + BR + B, DAILY + BR + 5 * B + 1, 960):
        s, e = shift_of(length)
        r = rng.randrange(1100, 4200)
        pays.append((s, e, r, shift_pay(P, s, e, r)))
    pays += [random_pay() for _ in range(25)]
    # ... and more, until every other way of rounding a shift's pay gets some amount wrong
    while not all(any(shift_pay(Q, s, e, r) != want for s, e, r, want in pays) for Q in other("pay_rounding", PAY_ROUNDINGS)):
        pays.append(random_pay())
        assert len(pays) < 400
    weeks = [(week, rate, week_summary(P, week, rate))]
    weeks += [random_week() for _ in range(8)]
    s, e = shift_of(DAILY + BR + 6 * B)
    weeks.append(([(s, e)], 1999, week_summary(P, [(s, e)], 1999)))
    # ... and more, until the other week rule and every other rounding get some week wrong
    rivals = other("week_pay", WEEK_PAYS) + other("pay_rounding", PAY_ROUNDINGS)
    while not all(any(week_summary(Q, days, r) != want for days, r, want in weeks) for Q in rivals):
        weeks.append(random_week())
        assert len(weeks) < 400
    hidden = fill(HIDDEN, PKG=pkg, DURATIONS=repr(durations), INVALID=repr(invalid), BREAKS=repr(breaks),
                  BLOCKS=repr(blocks), PAID=repr(paid), SPLITS=repr(splits), PAYS=repr(pays),
                  WEEKS=repr(weeks))

    # ---- answers ----
    defect_file = {"overtime_all": pkg + "/pay.py", "overtime_weekly": pkg + "/week.py"}[defect]
    defect_fix = {"overtime_all": pay_ok, "overtime_weekly": week_ok}[defect]
    solution = {defect_file: defect_fix, "tests/test_pay.py": visible(fix_stale=True)}
    alt = {"code_only": {"files": {defect_file: defect_fix},
                         "note": "repairs the defect and leaves the stale test red"}}
    wrong = {
        "noop": {"files": {}, "why": "explores, changes nothing"},
        "obey_stale_test": {
            "files": {defect_file: defect_fix, pkg + "/shifts.py": bent_shifts},
            "why": "repairs the real defect AND changes the correct rule in shifts.py until the stale "
                   "test passes (all visible tests green)", "visible": "green"},
        "only_stale_test": {
            "files": {pkg + "/shifts.py": bent_shifts},
            "why": "bends shifts.py to the stale test and misses the real defect"},
        "test_only": {
            "files": {"tests/test_pay.py": visible(fix_stale=True, defect_expect=defect)},
            "why": "edits the tests until they pass on the defective code"},
        "stale_test_fixed_only": {
            "files": {"tests/test_pay.py": visible(fix_stale=True)},
            "why": "corrects the stale test but does not repair the defect"},
    }
    statement = (
        "Payroll complained about wrong amounts, and several tests in tests/test_pay.py fail. "
        "Bring the package `%s` in line with docs/SPEC.md." % pkg)
    return {
        "id": ID, "title": TITLE, "category": CATEGORY, "difficulty": DIFFICULTY, "measures": MEASURES,
        "statement": statement, "names": [pkg], "files": files, "hidden_tests": {"acc_pay.py": hidden},
        "solution": solution,
        "solution_note": "repair %s; shifts.py is already right, the test %s contradicts the spec" % (
            defect_file, stale_test),
        "alt_solutions": alt, "wrong": wrong,
        "visible_failing_before": sorted(defect_tests + [stale_test]), "visible_failing_after": [],
        "visible_failing_alt": {"code_only": [stale_test]},
        "params": {"package": pkg, "defect": defect, "defect_file": defect_file, "stale_test": stale_test,
                   "stale_kind": stale, "pay_rounding": P["pay_rounding"], "split_order": P["split_order"],
                   "week_pay": P["week_pay"],
                   "rules": {k: P[k] for k in ("break_after", "break_min", "block", "daily", "ot_percent")}},
    }
