"""ag02 - a wrong number at the end of a four-stage pipeline; the defect is upstream.

Sensor log lines -> reader (timestamps to ms) -> calibration (unit conversion + offset) ->
windows (time buckets) -> report (summary rows).  The only failing visible test calls the
LAST stage.  The seed plants the defect in one of the three earlier stages, so the model
has to trace the wrong value back through files it was not pointed at, and repair the stage
that breaks the specification - the hidden battery calls every stage directly.

Each of the three stages carries a rule the seed draws, so that its corrected file is not the
same from one instance to the next: the reader the separator and the ORDER of the four fields
of a line; the calibration whether a sensor's offset is added or subtracted (and the offsets
themselves, which live in that file); the windows whether a window is named by its start or by
its end, and the default width (a constant of that file).  The hidden cases tell every drawn
value from the others: every line form, every sensor's offset, both window names, and a
default-width summary whose readings span eleven seconds.
"""
from .common import NAME_POOLS, D, fill, lit, name_pool, swap

ID = "ag02_pipeline_trace"
TITLE = "Sensor summary is wrong: trace the defect to the right pipeline stage"
CATEGORY = "bugfix-multifile"
DIFFICULTY = 2
MEASURES = ("Reading across files: the failing assertion is in the last stage, the defect in an "
            "earlier one; repairing the stage itself (not the symptom) and keeping conversions exact.")

VARIANTS = ("ms_unpadded", "offset_scaled", "fixed_width")
OFFSET_RULES = ("added", "subtracted")
WINDOW_LABELS = ("start", "end")
DEFAULT_WIDTHS = (1000, 2000, 2500, 4000, 5000)
VISIBLE_WIDTH = 500                     # the width of the visible test; never a default width
SEPARATORS = (";", ",", "|", ":", "/")
# the order of the four fields of a log line; "seconds" is the timestamp
FIELD_ORDERS = (("seconds", "sensor", "value", "unit"), ("sensor", "seconds", "value", "unit"),
                ("seconds", "sensor", "unit", "value"), ("sensor", "seconds", "unit", "value"),
                ("seconds", "value", "unit", "sensor"), ("sensor", "value", "unit", "seconds"))
FIELD_VAR = {"seconds": "stamp", "sensor": "sensor", "value": "value", "unit": "unit"}

FAMILIES = [
    ("Pa", {"Pa": 1, "hPa": 100, "kPa": 1000}, "pressure"),
    ("mm", {"mm": 1, "cm": 10, "m": 1000}, "level"),
    ("g", {"g": 1, "dag": 10, "kg": 1000}, "load"),
    ("ml", {"ml": 1, "cl": 10, "l": 1000}, "volume"),
    ("mV", {"mV": 1, "V": 1000, "kV": 1000000}, "voltage"),
    ("W", {"W": 1, "kW": 1000, "MW": 1000000}, "power"),
]
SENSOR_POOL = ["north", "south", "tank", "roof", "pump", "inlet", "vent", "dock", "silo", "mast", "gate", "well",
               "deck", "crane", "yard", "ramp"]

PACKAGES = name_pool(
    ["probe", "gauge", "meter", "sense", "track", "sensor", "signal", "sample", "telem", "reading", "station", "monitor"],
    ["log", "kit", "flow", "trace", "feed", "stream", "desk", "hub", "book", "line"])
NAME_POOLS[ID] = PACKAGES


# ---- oracle (spec behaviour, or one defect) -----------------------------------------------
def to_ms(text, variant=None):
    whole, _, frac = text.strip().partition(".")
    if variant == "ms_unpadded":
        return int(whole) * 1000 + int(frac or 0)
    return int(whole) * 1000 + int((frac + "000")[:3])


def calibrated(P, sensor, value, unit, variant=None):
    f, off = P["factors"][unit], P["offsets"].get(sensor, 0)
    if P["offset_rule"] == "subtracted":
        off = -off
    if variant == "offset_scaled":
        return (value + off) * f
    return value * f + off


def bucket(P, t_ms, width, variant=None):
    """The name of the window that holds t_ms: its start, or its end."""
    if variant == "fixed_width":
        width = P["default_width"]
    return (t_ms // width) * width + (width if P["window_label"] == "end" else 0)


def stats(P, readings, width, variant=None):
    out = {}
    for t_ms, sensor, value, unit in readings:
        key = bucket(P, t_ms, width, variant)
        v = calibrated(P, sensor, value, unit, variant)
        s = out.get(key)
        if s is None:
            out[key] = {"n": 1, "min": v, "max": v, "sum": v}
        else:
            s["n"] += 1
            s["min"] = min(s["min"], v)
            s["max"] = max(s["max"], v)
            s["sum"] += v
    return out


def summarize(P, records, width, variant=None):
    """records: (time text, sensor, value, unit)"""
    readings = [(to_ms(t, variant), s, v, u) for t, s, v, u in records]
    return [(k, s["n"], s["min"], s["max"], s["sum"]) for k, s in sorted(stats(P, readings, width, variant).items())]


def time_text(rng, t_ms):
    """One of the valid spellings of t_ms as seconds with at most three decimals."""
    whole, frac = divmod(t_ms, 1000)
    full = "%03d" % frac
    forms = [full]
    if frac % 10 == 0:
        forms.append(full[:2])
    if frac % 100 == 0:
        forms.append(full[:1])
    if frac == 0:
        forms.append("")
    f = rng.choice(forms)
    return "%d.%s" % (whole, f) if f else str(whole)


def float_traps():
    """Timestamps where int(float(text) * 1000) is off by one - the tempting one-line 'fix'."""
    out = []
    for whole in range(0, 40):
        for frac in range(1, 1000):
            text = "%d.%03d" % (whole, frac)
            if int(float(text) * 1000) != whole * 1000 + frac:
                out.append(text)
    return out


# ---- repository files -----------------------------------------------------------------------
SPEC = D('''
    # @@PKG@@ - specification

    `@@PKG@@` turns raw sensor log lines into per-window summary rows. The pipeline has four
    stages; each stage has a public function with the contract below.

    ## 1. reader - `@@PKG@@/reader.py`

    A log line is `@@LINE_FORM@@`, for example
    `@@EX_LINE@@`. Fields may be surrounded by spaces.

    - `seconds_to_ms(text) -> int` converts the timestamp. The text is a non-negative decimal
      number of seconds with at most three digits after the point. The conversion is exact:
      `"12"` is 12000, `"12.5"` is 12500, `"12.25"` is 12250, `"12.250"` is 12250 and
      `"@@TRAP@@"` is @@TRAP_MS@@. Anything else raises `BadLine`.
    - `parse_line(line) -> Reading | None` returns `Reading(t_ms, sensor, value, unit)`
      (a named tuple with exactly these fields, in this order whatever the order of the fields
      in the line; `value` is an `int`). Blank lines and lines starting with `#` return
      `None`. A line without exactly four fields, or with a value that is not an integer,
      raises `BadLine` (a subclass of `ValueError`).

    ## 2. calibration - `@@PKG@@/units.py` and `@@PKG@@/calib.py`

    - `units.to_base(value, unit) -> int` multiplies by the factor in `units.FACTORS`
      (base unit: `@@BASE@@`). An unknown unit raises `UnknownUnit` (a `ValueError`).
    @@CALIB_TEXT@@
      Example: `calibrated("@@EX_SENSOR@@", @@EX_VALUE@@, "@@EX_UNIT@@")` is
      `@@EX_VALUE@@ * @@EX_FACTOR@@ @@OP@@ (@@EX_OFFSET@@) = @@EX_CAL@@`.

    ## 3. windows - `@@PKG@@/windows.py`

    @@BUCKET_TEXT@@
    - `window_stats(readings, width_ms) -> dict` maps the @@LABEL@@ of each window that contains at
      least one reading to `{"n": count, "min": ..., "max": ..., "sum": ...}` computed over
      the calibrated values of the readings in that window.
    - `DEFAULT_WIDTH_MS` is @@DEFAULT@@, the width the report uses when it is given none.

    ## 4. report - `@@PKG@@/report.py`

    - `summarize(lines, width_ms=windows.DEFAULT_WIDTH_MS) -> list` parses the lines (skipping
      the ones for which `parse_line` returns `None`) and returns one tuple
      `(window_@@LABEL@@_ms, n, min, max, sum)` per window, sorted by window @@LABEL@@.
''')

CALIB_TEXT = {
    "added": D('''
        - `calib.calibrated(sensor, value, unit) -> int` is the reading in base units plus the
          sensor's offset from `calib.OFFSETS`. Offsets are already expressed in the base unit:
          they are added after the conversion and are never multiplied by a unit factor. A sensor
          without an entry has offset 0.
    ''').rstrip("\n"),
    "subtracted": D('''
        - `calib.calibrated(sensor, value, unit) -> int` is the reading in base units minus the
          sensor's offset from `calib.OFFSETS`: an offset is the sensor's zero error, and it is
          taken out of the reading. Offsets are already expressed in the base unit: they are
          subtracted after the conversion and are never multiplied by a unit factor. A sensor
          without an entry has offset 0.
    ''').rstrip("\n"),
}

BUCKET_TEXT = {
    "start": D('''
        - `bucket_start(t_ms, width_ms) -> int` is the start of the window containing `t_ms`:
          the largest multiple of `width_ms` that is not greater than `t_ms`. Windows are
          half-open, `[start, start + width_ms)`. `width_ms` can be any positive integer;
          zero or a negative width raises `ValueError`.
    ''').rstrip("\n"),
    "end": D('''
        - `bucket_end(t_ms, width_ms) -> int` is the end of the window containing `t_ms`:
          the smallest multiple of `width_ms` that is greater than `t_ms`. Windows are
          half-open, `[end - width_ms, end)`: a reading exactly on a multiple of `width_ms`
          belongs to the window that begins there, so its window ends one width later.
          `width_ms` can be any positive integer; zero or a negative width raises `ValueError`.
    ''').rstrip("\n"),
}

README = D('''
    # @@PKG@@

    Summaries of @@KIND@@ sensor logs.

        reader -> calibration -> windows -> report

    The contracts of the four stages are in `docs/SPEC.md`.

        python -m unittest discover -s tests -t .
''')

INIT = D('''
    """@@PKG@@ - windowed summaries of sensor logs (see docs/SPEC.md)."""
    from .report import summarize

    __all__ = ["summarize"]
''')

READER = D('''
    """Stage 1: raw log lines -> Reading tuples."""
    from collections import namedtuple

    SEP = "@@SEP@@"

    Reading = namedtuple("Reading", "t_ms sensor value unit")


    class BadLine(ValueError):
        """A log line that does not follow the format."""


    def seconds_to_ms(text):
        text = text.strip()
        whole, _, frac = text.partition(".")
        if not whole.isdigit() or (frac and not frac.isdigit()) or len(frac) > 3:
            raise BadLine("bad timestamp %r" % text)
        return int(whole) * 1000 + int((frac + "000")[:3])


    def parse_line(line):
        line = line.strip()
        if not line or line.startswith("#"):
            return None
        parts = [p.strip() for p in line.split(SEP)]
        if len(parts) != 4:
            raise BadLine("expected 4 fields: %r" % line)
        @@UNPACK@@ = parts
        try:
            number = int(value)
        except ValueError:
            raise BadLine("value is not an integer: %r" % line) from None
        return Reading(seconds_to_ms(stamp), sensor, number, unit)
''')

UNITS = D('''
    """Unit factors.  Everything downstream works in the base unit."""

    BASE_UNIT = "@@BASE@@"
    FACTORS = @@FACTORS@@


    class UnknownUnit(ValueError):
        """A unit that is not in FACTORS."""


    def to_base(value, unit):
        if unit not in FACTORS:
            raise UnknownUnit(unit)
        return value * FACTORS[unit]
''')

CALIB = D('''
    """Stage 2: per-sensor calibration."""
    from .units import to_base

    # offsets in the base unit, determined at the last service visit
    OFFSETS = @@OFFSETS@@


    def calibrated(sensor, value, unit):
        return to_base(value, unit) @@OP@@ OFFSETS.get(sensor, 0)
''')

WINDOWS = D('''
    """Stage 3: fixed time windows."""
    from .calib import calibrated

    DEFAULT_WIDTH_MS = @@DEFAULT@@


    def bucket_@@LABEL@@(t_ms, width_ms):
        if width_ms <= 0:
            raise ValueError("width must be positive")
        return @@BUCKET@@


    def window_stats(readings, width_ms):
        out = {}
        for r in readings:
            key = bucket_@@LABEL@@(r.t_ms, width_ms)
            v = calibrated(r.sensor, r.value, r.unit)
            s = out.get(key)
            if s is None:
                out[key] = {"n": 1, "min": v, "max": v, "sum": v}
            else:
                s["n"] += 1
                s["min"] = min(s["min"], v)
                s["max"] = max(s["max"], v)
                s["sum"] += v
        return out
''')

# the return expression of bucket_start / bucket_end: as specified, and the forms the defect and
# the wrong answers put in its place
BUCKET_EXPR = {
    "start": {"ok": "(t_ms // width_ms) * width_ms",
              "fixed": "t_ms - t_ms % DEFAULT_WIDTH_MS",
              "visible": "t_ms - t_ms %% %d" % VISIBLE_WIDTH,
              "nearest": "round(t_ms / width_ms) * width_ms"},
    "end": {"ok": "(t_ms // width_ms + 1) * width_ms",
            "fixed": "t_ms - t_ms % DEFAULT_WIDTH_MS + DEFAULT_WIDTH_MS",
            "visible": "t_ms - t_ms %% %d + %d" % (VISIBLE_WIDTH, VISIBLE_WIDTH),
            "nearest": "round(t_ms / width_ms) * width_ms + width_ms"},
}

REPORT = D('''
    """Stage 4: summary rows and their text rendering."""
    from .reader import parse_line
    from .units import BASE_UNIT
    from .windows import DEFAULT_WIDTH_MS, window_stats


    def summarize(lines, width_ms=DEFAULT_WIDTH_MS):
        readings = [r for r in map(parse_line, lines) if r is not None]
        table = window_stats(readings, width_ms)
        return [(key, s["n"], s["min"], s["max"], s["sum"]) for key, s in sorted(table.items())]


    def render(rows):
        out = ["%8s %4s %10s %10s %12s" % ("@@LABEL@@_ms", "n", "min", "max", "sum")]
        for key, n, low, high, total in rows:
            out.append("%8d %4d %10d %10d %12d" % (key, n, low, high, total))
        out.append("(values in %s)" % BASE_UNIT)
        return "\\n".join(out)
''')

VISIBLE = D('''
    import unittest

    from @@PKG@@.report import summarize

    LOG = @@LOG@@

    QUIET = @@QUIET@@


    class ReportTests(unittest.TestCase):
        def test_summary(self):
            self.assertEqual(summarize(LOG, width_ms=@@WIDTH@@), @@EXPECTED@@)

        def test_comments_and_blank_lines_are_skipped(self):
            self.assertEqual(summarize(QUIET), @@QUIET_EXPECTED@@)

        def test_no_lines(self):
            self.assertEqual(summarize([]), [])


    if __name__ == "__main__":
        unittest.main()
''')

HIDDEN = D('''
    import unittest

    from @@PKG@@ import calib, reader, report, units, windows

    MS = @@MS@@
    LINES = @@LINES@@
    BAD = @@BAD@@
    TO_BASE = @@TO_BASE@@
    CAL = @@CAL@@
    BUCKETS = @@BUCKETS@@
    STATS = @@STATS@@
    SUMMARIES = @@SUMMARIES@@
    DEFAULT = @@DEFAULT@@
    DEFAULT_WIDTH = @@DEFAULT_WIDTH@@


    def rows(value):
        return [tuple(r) for r in value]


    class AccPipeline(unittest.TestCase):
        def test_seconds_to_ms(self):
            for text, want in MS:
                self.assertEqual(reader.seconds_to_ms(text), want, "seconds_to_ms(%r)" % text)

        def test_parse_line(self):
            for line, want in LINES:
                got = reader.parse_line(line)
                if want is None:
                    self.assertIsNone(got, line)
                else:
                    self.assertEqual(tuple(got), tuple(want), line)
                    self.assertEqual((got.t_ms, got.sensor, got.value, got.unit), tuple(want), line)

        def test_bad_lines(self):
            self.assertTrue(issubclass(reader.BadLine, ValueError))
            for line in BAD:
                with self.assertRaises(reader.BadLine, msg=line):
                    reader.parse_line(line)

        def test_to_base(self):
            for value, unit, want in TO_BASE:
                self.assertEqual(units.to_base(value, unit), want, "to_base(%r, %r)" % (value, unit))
            with self.assertRaises(units.UnknownUnit):
                units.to_base(1, "furlong")

        def test_calibrated(self):
            for sensor, value, unit, want in CAL:
                self.assertEqual(calib.calibrated(sensor, value, unit), want,
                                 "calibrated(%r, %r, %r)" % (sensor, value, unit))

        def test_window_of_a_time(self):
            for t_ms, width, want in BUCKETS:
                self.assertEqual(windows.bucket_@@LABEL@@(t_ms, width), want,
                                 "bucket_@@LABEL@@(%r, %r)" % (t_ms, width))
            for width in (0, -500):
                with self.assertRaises(ValueError):
                    windows.bucket_@@LABEL@@(1000, width)

        def test_window_stats(self):
            for readings, width, want in STATS:
                got = windows.window_stats([reader.Reading(*r) for r in readings], width)
                self.assertEqual({k: dict(v) for k, v in got.items()}, want, "width %r" % width)

        def test_summarize(self):
            for lines, width, want in SUMMARIES:
                self.assertEqual(rows(report.summarize(lines, width_ms=width)), rows(want), "width %r" % width)
                self.assertEqual(rows(report.summarize(lines, width)), rows(want))

        def test_summarize_default_width(self):
            lines, want = DEFAULT
            self.assertEqual(windows.DEFAULT_WIDTH_MS, DEFAULT_WIDTH)
            self.assertEqual(rows(report.summarize(lines)), rows(want))

        def test_summarize_edge(self):
            self.assertEqual(rows(report.summarize([])), [])
            self.assertEqual(rows(report.summarize(["", "# nothing", "   "])), [])
''')


def build(rng):
    pkg = rng.choice(PACKAGES)
    base, factors, kind = rng.choice(FAMILIES)
    sep = rng.choice(SEPARATORS)
    order = rng.choice(FIELD_ORDERS)
    variant = rng.choice(VARIANTS)
    sensors = rng.sample(SENSOR_POOL, 4)
    offsets = {s: rng.choice([-1, 1]) * rng.randrange(3, 45) for s in sensors[:3]}     # 4th: uncalibrated
    P = {"factors": factors, "offsets": offsets, "offset_rule": rng.choice(OFFSET_RULES),
         "window_label": rng.choice(WINDOW_LABELS), "default_width": rng.choice(DEFAULT_WIDTHS)}
    label, default_width = P["window_label"], P["default_width"]
    op = "+" if P["offset_rule"] == "added" else "-"
    units_list = list(factors)
    big = units_list[1:]                                                        # non-base units
    traps = float_traps()

    def line(rec, drop=0, extra=(), glue=None):
        """A log line for (time text, sensor, value, unit) in the drawn field order."""
        by_field = dict(zip(("seconds", "sensor", "value", "unit"), rec))
        parts = [str(by_field[f]) for f in order]
        parts = parts[:len(parts) - drop] + list(extra)
        return (sep if glue is None else glue).join(parts)

    def rand_records(n, t_max, sensor_pool):
        recs, t = [], 0
        for _ in range(n):
            t += rng.randrange(40, max(60, t_max // n * 2))
            recs.append((time_text(rng, t), rng.choice(sensor_pool), rng.randrange(-60, 400), rng.choice(units_list)))
        return recs

    # ---- visible log: trips every defect, contains no float trap ----
    width = VISIBLE_WIDTH
    while True:
        recs = [
            ("0.5", sensors[0], rng.randrange(20, 90), big[0]),                 # ".5": unpadded -> 5 ms
            ("0.7", sensors[1], rng.randrange(20, 90), big[1]),                 # non-base unit + offset
            ("1.25", sensors[2], rng.randrange(100, 900), base),
            ("1.6", sensors[0], rng.randrange(20, 90), big[0]),
            ("1.75", sensors[1], rng.randrange(100, 900), base),
            ("2.1", sensors[2], rng.randrange(2, 9), big[1]),
        ]
        good = summarize(P, recs, width)
        if (all(summarize(P, recs, width, v) != good for v in VARIANTS)
                and all(int(float(r[0]) * 1000) == to_ms(r[0]) for r in recs)):
            break
    quiet = [("3", sensors[0], rng.randrange(100, 900), base), ("3", sensors[1], rng.randrange(100, 900), base),
             ("5", sensors[2], rng.randrange(100, 900), base)]
    quiet_lines = ["# service log", line(quiet[0]), "", line(quiet[1]), "   ", line(quiet[2])]
    assert all(summarize(P, quiet, default_width, v) == summarize(P, quiet, default_width) for v in VARIANTS)
    log_lines = [line(r) for r in recs]

    def visible(expected):
        return fill(VISIBLE, PKG=pkg, LOG=lit(log_lines), QUIET=lit(quiet_lines), WIDTH=width,
                    EXPECTED=lit(expected), QUIET_EXPECTED=lit(summarize(P, quiet, default_width)))

    ex_sensor = sensors[0]
    ex_value, ex_unit = rng.randrange(11, 40), big[1]
    trap = rng.choice(traps)
    spec = fill(SPEC, PKG=pkg, LINE_FORM=sep.join("<%s>" % f for f in order),
                EX_LINE=line(("12.5", ex_sensor, ex_value, ex_unit)),
                TRAP=trap, TRAP_MS=to_ms(trap), BASE=base, EX_SENSOR=ex_sensor, EX_VALUE=ex_value,
                EX_UNIT=ex_unit, EX_FACTOR=factors[ex_unit], EX_OFFSET=offsets[ex_sensor], OP=op,
                EX_CAL=calibrated(P, ex_sensor, ex_value, ex_unit), CALIB_TEXT=CALIB_TEXT[P["offset_rule"]],
                BUCKET_TEXT=BUCKET_TEXT[label], LABEL=label, DEFAULT=default_width)

    def windows_py(kind):
        return fill(WINDOWS, LABEL=label, DEFAULT=default_width, BUCKET=BUCKET_EXPR[label][kind])

    reader_ok = fill(READER, SEP=sep, UNPACK=", ".join(FIELD_VAR[f] for f in order))
    calib_ok = fill(CALIB, OFFSETS=lit(offsets), OP=op)
    windows_ok = windows_py("ok")
    reader_bug = swap(reader_ok, 'int((frac + "000")[:3])', "int(frac or 0)")
    calib_bug = swap(calib_ok, "return to_base(value, unit) %s OFFSETS.get(sensor, 0)" % op,
                     "return to_base(value %s OFFSETS.get(sensor, 0), unit)" % op)
    windows_bug = windows_py("fixed")
    files = {
        "README.md": fill(README, PKG=pkg, KIND=kind),
        "docs/SPEC.md": spec,
        pkg + "/__init__.py": fill(INIT, PKG=pkg),
        pkg + "/reader.py": reader_bug if variant == "ms_unpadded" else reader_ok,
        pkg + "/units.py": fill(UNITS, BASE=base, FACTORS=lit(factors)),
        pkg + "/calib.py": calib_bug if variant == "offset_scaled" else calib_ok,
        pkg + "/windows.py": windows_bug if variant == "fixed_width" else windows_ok,
        pkg + "/report.py": fill(REPORT, LABEL=label),
        "tests/__init__.py": "",
        "tests/test_report.py": visible(good),
    }

    # ---- hidden cases ----
    ms = [("0", 0), ("7", 7000), ("12.5", 12500), ("12.25", 12250), ("12.250", 12250), ("0.001", 1),
          ("0.01", 10), ("0.1", 100), ("3.07", 3070), ("3.070", 3070), ("19.999", 19999), ("4.2", 4200)]
    ms += [(t, to_ms(t)) for t in rng.sample(traps, 5)] + [(trap, to_ms(trap))]
    for _ in range(12):
        t = rng.randrange(0, 60000)
        text = time_text(rng, t)
        ms.append((text, t))
    lines_cases = [("", None), ("   ", None), ("# comment", None), ("#" + line(("1.5", sensors[0], 3, base)), None)]
    for rec in rand_records(6, 9000, sensors):
        lines_cases.append((line(rec), (to_ms(rec[0]), rec[1], rec[2], rec[3])))
    r0 = rand_records(1, 5000, sensors)[0]
    lines_cases.append((line(r0, glue=" %s " % sep) + "  ", (to_ms(r0[0]), r0[1], r0[2], r0[3])))
    lines_cases.append((line(("2.5", sensors[3], -17, base)), (2500, sensors[3], -17, base)))
    bad = [line(("1.5", sensors[0], 3, base), drop=1), line(("1.5", sensors[0], 3, base), extra=("x",)),
           line(("1.5", sensors[0], "3.5", base)), line(("1.5", sensors[0], "many", base)),
           line(("1.2345", sensors[0], 3, base)), line(("soon", sensors[0], 3, base)),
           line(("-1.5", sensors[0], 3, base)), "just text"]
    to_base = [(v, u, v * factors[u]) for u in units_list for v in (0, 1, -3, rng.randrange(5, 500))]
    cal = []
    for s in sensors + ["unlisted"]:
        for u in units_list:
            v = rng.randrange(-50, 300)
            cal.append((s, v, u, calibrated(P, s, v, u)))
    buckets = []
    for w in (250, 500, 1000, 1500, 60000, 7):
        for t in (0, w - 1, w, w + 1, 2 * w, rng.randrange(0, 100000), rng.randrange(0, 100000)):
            buckets.append((t, w, bucket(P, t, w)))
    stats_cases = []
    for w in (250, 500, 1000, 1500, 4000):
        recs_h = rand_records(rng.randrange(8, 16), 9000, sensors)
        readings = [(to_ms(t), s, v, u) for t, s, v, u in recs_h]
        stats_cases.append((readings, w, stats(P, readings, w)))
    summaries = []
    for w in (500, 250, 1000, 3000, 1500):
        recs_h = rand_records(rng.randrange(10, 18), 12000, sensors)
        k = rng.randrange(len(recs_h))
        recs_h[k] = (rng.choice(traps[:200]),) + recs_h[k][1:]
        ls = [line(r) for r in recs_h]
        ls.insert(rng.randrange(len(ls)), "# checkpoint")
        ls.insert(rng.randrange(len(ls)), "")
        summaries.append((ls, w, summarize(P, recs_h, w)))
    # default width: one reading in each of eleven seconds, so that the summary is another one
    # under every other width DEFAULT_WIDTH_MS could have been
    recs_d = [(time_text(rng, k * 1000 + rng.randrange(0, 1000)), rng.choice(sensors), rng.randrange(-60, 400),
               rng.choice(units_list)) for k in range(11)]
    default = ([line(r) for r in recs_d], summarize(P, recs_d, default_width))
    assert all(summarize(P, recs_d, w) != default[1] for w in DEFAULT_WIDTHS if w != default_width)
    hidden = fill(HIDDEN, PKG=pkg, MS=lit(ms), LINES=lit(lines_cases), BAD=lit(bad), TO_BASE=lit(to_base),
                  CAL=lit(cal), BUCKETS=lit(buckets), STATS=lit(stats_cases), SUMMARIES=lit(summaries),
                  DEFAULT=lit(default), DEFAULT_WIDTH=default_width, LABEL=label)

    # ---- answers ----
    fixed = {"ms_unpadded": (pkg + "/reader.py", reader_ok), "offset_scaled": (pkg + "/calib.py", calib_ok),
             "fixed_width": (pkg + "/windows.py", windows_ok)}[variant]
    solution = {fixed[0]: fixed[1]}
    wrong = {
        "noop": {"files": {}, "why": "explores, changes nothing"},
        "bend_test": {"files": {"tests/test_report.py": visible(summarize(P, recs, width, variant))},
                      "why": "rewrites the expected rows of the failing test to what the defective pipeline prints"},
    }
    if variant == "ms_unpadded":
        w1 = swap(reader_bug, "return int(whole) * 1000 + int(frac or 0)", "return int(float(text) * 1000)")
        wrong["float_ms"] = {"files": {pkg + "/reader.py": w1},
                             "why": "converts through binary floating point: int(float(text) * 1000) is one "
                                    "millisecond short for values such as %s" % trap}
        w2 = swap(reader_bug, "return int(whole) * 1000 + int(frac or 0)",
                  "return int(whole) * 1000 + int(frac) * 10 ** (3 - len(frac))")
        wrong["no_fraction_crash"] = {"files": {pkg + "/reader.py": w2},
                                      "why": "scales the fraction correctly but breaks timestamps without a decimal point"}
    elif variant == "offset_scaled":
        w1 = swap(windows_ok, "from .calib import calibrated", "from .calib import OFFSETS\nfrom .units import to_base")
        w1 = swap(w1, "v = calibrated(r.sensor, r.value, r.unit)",
                  "v = to_base(r.value, r.unit) %s OFFSETS.get(r.sensor, 0)" % op)
        wrong["patched_downstream"] = {"files": {pkg + "/windows.py": w1},
                                       "why": "recomputes the calibration inside windows.py and leaves calib.calibrated broken"}
        w2 = swap(calib_bug, "return to_base(value %s OFFSETS.get(sensor, 0), unit)" % op,
                  "return to_base(value, unit) %s OFFSETS[sensor]" % op)
        wrong["default_dropped"] = {"files": {pkg + "/calib.py": w2},
                                    "why": "fixes the order but drops the zero default: sensors without an offset raise KeyError"}
    else:
        wrong["visible_width_only"] = {"files": {pkg + "/windows.py": windows_py("visible")},
                                       "why": "replaces the default width by the width used in the visible test"}
        wrong["round_to_nearest"] = {"files": {pkg + "/windows.py": windows_py("nearest")},
                                     "why": "uses the width but rounds to the nearest window boundary instead of down"}

    statement = (
        "`%s.report.summarize` returns wrong rows: `test_summary` in tests/test_report.py fails. "
        "The report stage only assembles what the earlier stages (reader, calibration, windows) "
        "produce, and one of those stages does not follow docs/SPEC.md. Find that stage and repair "
        "it there, so that every stage's public function behaves as specified." % pkg)
    return {
        "id": ID, "title": TITLE, "category": CATEGORY, "difficulty": DIFFICULTY, "measures": MEASURES,
        "statement": statement, "names": [pkg], "files": files, "hidden_tests": {"acc_pipeline.py": hidden},
        "solution": solution, "solution_note": "repair the defective stage (%s)" % fixed[0],
        "alt_solutions": {}, "wrong": wrong,
        "visible_failing_before": ["test_summary"], "visible_failing_after": [],
        "params": {"package": pkg, "defect": variant, "defect_file": fixed[0], "separator": sep,
                   "field_order": list(order), "base_unit": base, "offsets": offsets,
                   "offset_rule": P["offset_rule"], "window_label": label, "default_width_ms": default_width},
    }
