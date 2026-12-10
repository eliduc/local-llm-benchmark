"""ag04 - a new module plus wiring.

A table-export package with two output formats behind a registry, an allow-list and a
suffix map.  The task is to add a third format: a new module that renders a fixed-width
table by rules written in docs/SPEC.md (the seed draws the format's name, separator, rule
character, width limit, cut marker, header case and file suffix), and to wire it in THREE
places that live in two files.  The visible test exercises one plain table through one
entry point; the hidden battery checks every rule and every wiring point.
"""
from .common import NAME_POOLS, D, fill, lit, name_pool, swap

ID = "ag04_new_format"
TITLE = "Table export: add a new output format (new module + registration)"
CATEGORY = "feature-wiring"
DIFFICULTY = 3
MEASURES = ("Building to a written spec and finishing the job: a new module with exact formatting "
            "rules, wired into registry, allow-list and suffix map, inside the call limit.")

WORDS = ["anchor", "basalt", "cinder", "dynamo", "ember", "fathom", "gasket", "harbor", "ingot", "jigsaw",
         "kelp", "lantern", "mortar", "nickel", "oxbow", "pylon", "quartz", "rivet", "sextant", "trellis",
         "umber", "valve", "winch", "yarrow", "zinc"]
CITIES = ["Zoë", "Århus", "Łódź", "Köln", "Orléans", "Malmö"]

PACKAGES = name_pool(
    ["tab", "row", "sheet", "grid", "list", "table", "cell", "column", "record", "matrix", "report", "field"],
    ["out", "dump", "print", "export", "render", "writer", "text", "view", "show", "form"])
NAME_POOLS[ID] = PACKAGES
# the name of the new format: none of them is an identifier of the new module or of the registry
FORMATS = ["panel", "grid", "board", "slab", "ledger", "plate", "strip", "plank", "tile", "banner", "lattice", "rack",
           "stack", "deck", "matrix", "roster"]


# ---- oracle ---------------------------------------------------------------------------------
def is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def to_text(P, v):
    if v is None:
        return P["none"]
    if v is True:
        return "yes"
    if v is False:
        return "no"
    if isinstance(v, float):
        return "%.2f" % v
    return " ".join(str(v).split())


def render(P, rows, columns, naive=False):
    if not columns:
        raise ValueError("no columns")
    W, mark, sep = P["width"], P["mark"], P["sep"]

    def cut(text):
        if naive or len(text) <= W:
            return text
        return text[:W - 1] + mark

    head = [cut(c.upper() if P["upper"] else c) for c in columns]
    body = []
    for row in rows:
        cells = []
        for c in columns:
            v = row.get(c)
            num = isinstance(v, (int, float)) if naive else is_number(v)
            cells.append((cut(to_text(P, v)), num))
        body.append(cells)
    widths = [max([len(head[i])] + [len(r[i][0]) for r in body]) for i in range(len(columns))]
    first = sep.join(h.ljust(w) for h, w in zip(head, widths)).rstrip(" ")
    full = sum(widths) + len(sep) * (len(columns) - 1)
    lines = [first, P["rule"] * (len(first) if naive else full)]
    for cells in body:
        lines.append(sep.join((t.rjust(w) if num else t.ljust(w)) for (t, num), w in zip(cells, widths)).rstrip(" "))
    return "".join(ln + "\n" for ln in lines)


def csv_render(P, rows, columns):
    def q(text):
        return '"%s"' % text.replace('"', '""') if ("," in text or '"' in text) else text
    out = [",".join(q(c) for c in columns)]
    for row in rows:
        out.append(",".join(q(to_text(P, row.get(c))) for c in columns))
    return "\n".join(out) + "\n"


def kv_render(P, rows, columns):
    blocks = ["\n".join("%s=%s" % (c, to_text(P, row.get(c))) for c in columns) for row in rows]
    return "\n\n".join(blocks) + "\n"


# ---- repository files -----------------------------------------------------------------------
SPEC = D('''
    # @@PKG@@ - specification

    `@@PKG@@` renders tables - a list of row dicts plus a list of column names - as text.

    ## 1. Entry points - `@@PKG@@/api.py`

    - `export(rows, columns, fmt=None) -> str` renders with the format `fmt`
      (`settings.DEFAULT_FORMAT` when omitted). A format that is not in
      `settings.ALLOWED_FORMATS` raises `FormatNotAllowed` (a `ValueError`).
    - `output_name(stem, fmt=None) -> str` is `stem` plus `settings.FILE_SUFFIX[fmt]`.

    ## 2. Registry - `@@PKG@@/formats/__init__.py`

    - `get_renderer(name)` returns the `render(rows, columns)` function of a format;
      an unknown name raises `UnknownFormat` (a `KeyError`).
    - `available()` returns the sorted list of registered format names.

    ## 3. Cells - `@@PKG@@/cells.py`

    - `to_text(value) -> str`: `None` becomes @@NONE_REPR@@, `True`/`False` become `yes`/`no`,
      floats get two decimals, everything else is `str(value)` with runs of whitespace
      collapsed to single spaces.
    - `is_number(value) -> bool`: true for `int` and `float`, false for `bool`.

    ## 4. Existing formats

    `csv` (`formats/csv_fmt.py`) and `kv` (`formats/kv_fmt.py`). They must keep working
    unchanged.

    ## 5. New format: `@@FMT@@`  (not implemented yet)

    Add the module `@@PKG@@/formats/@@FMT@@_fmt.py` with one public function
    `render(rows, columns) -> str`, like the other formats, producing a fixed-width table.

    Rules

    1. Cell text. Every data cell is `cells.to_text(value)`; a column missing from a row
       counts as `None`. The header cell of a column is its name@@HEADER_RULE@@.
    2. Width limit. Any cell text - header cells included - longer than @@W@@ characters is
       cut to its first @@W1@@ characters followed by `@@MARK@@` (so it is @@W@@ long).
    3. Column width. A column is as wide as its longest cell text after rule 2, the header
       cell included.
    4. Alignment. A data cell whose value is a number (`cells.is_number`) is right-aligned
       in its column. Every other data cell and every header cell is left-aligned.
       Padding uses spaces.
    5. Lines. The cells of a line are joined with `@@SEP_REPR@@` (@@SEP_LEN@@ characters).
       Trailing spaces are then removed from the line.
    6. Rule line. Between the header and the data there is one line consisting only of
       `@@RULE@@` characters. Its length is the full table width: the sum of the column
       widths plus @@SEP_LEN@@ for every gap between two columns - also when the header
       line became shorter by rule 5.
    7. Output. Header line, rule line, then one line per row in the given order. Every
       line, the last one included, ends with `"\\n"`. With no rows the output is just the
       header line and the rule line.
    8. An empty `columns` list raises `ValueError`.

    Example - `render(@@EX_ROWS@@, @@EX_COLS@@)` returns these lines:

    @@EXAMPLE@@

    Registration - the format must be reachable everywhere the others are:

    - the registry knows it under the name `"@@FMT@@"`: `get_renderer("@@FMT@@")` returns the
      new module's `render`, and `available()` lists it;
    - callers may request it: `"@@FMT@@"` is in `settings.ALLOWED_FORMATS` (existing entries stay);
    - its file suffix is `"@@SUFFIX@@"`: `output_name("report", "@@FMT@@")` is `"report@@SUFFIX@@"`;
    - the default format does not change.
''')

README = D('''
    # @@PKG@@

    Text exports of tabular data. Formats are small modules under `@@PKG@@/formats/`,
    looked up through a registry; `docs/SPEC.md` has the details.

        from @@PKG@@.api import export
        print(export([{"item": "bolt", "qty": 40}], ["item", "qty"], "csv"))

        python -m unittest discover -s tests -t .
''')

INIT = D('''
    """@@PKG@@ - text exports of tabular data (see docs/SPEC.md)."""
    from .api import FormatNotAllowed, export, output_name

    __all__ = ["FormatNotAllowed", "export", "output_name"]
''')

API = D('''
    """Entry points used by the applications."""
    from . import settings
    from .formats import get_renderer


    class FormatNotAllowed(ValueError):
        """The requested format is not in settings.ALLOWED_FORMATS."""


    def _checked(fmt):
        fmt = fmt or settings.DEFAULT_FORMAT
        if fmt not in settings.ALLOWED_FORMATS:
            raise FormatNotAllowed(fmt)
        return fmt


    def export(rows, columns, fmt=None):
        return get_renderer(_checked(fmt))(rows, columns)


    def output_name(stem, fmt=None):
        return stem + settings.FILE_SUFFIX[_checked(fmt)]
''')

SETTINGS = D('''
    """Deployment settings."""

    DEFAULT_FORMAT = "csv"

    # formats a caller may request through api.export / api.output_name
    ALLOWED_FORMATS = ("csv", "kv")

    # suffix of the files written for each format
    FILE_SUFFIX = {
        "csv": ".csv",
        "kv": ".txt",
    }
''')

CELLS = D('''
    """Conversion of cell values to text, shared by all formats."""

    NONE_TEXT = @@NONE_REPR@@


    def is_number(value):
        return isinstance(value, (int, float)) and not isinstance(value, bool)


    def to_text(value):
        if value is None:
            return NONE_TEXT
        if value is True:
            return "yes"
        if value is False:
            return "no"
        if isinstance(value, float):
            return "%.2f" % value
        return " ".join(str(value).split())
''')

FORMATS_INIT = D('''
    """Registry of output formats.  A format is a module with render(rows, columns) -> str."""
    from . import csv_fmt, kv_fmt


    class UnknownFormat(KeyError):
        """No format is registered under that name."""


    _RENDERERS = {
        "csv": csv_fmt.render,
        "kv": kv_fmt.render,
    }


    def get_renderer(name):
        try:
            return _RENDERERS[name]
        except KeyError:
            raise UnknownFormat(name) from None


    def available():
        return sorted(_RENDERERS)
''')

CSV_FMT = D('''
    """Comma-separated values with a header line."""
    from ..cells import to_text


    def _quote(text):
        if "," in text or '"' in text:
            return '"%s"' % text.replace('"', '""')
        return text


    def render(rows, columns):
        lines = [",".join(_quote(c) for c in columns)]
        for row in rows:
            lines.append(",".join(_quote(to_text(row.get(c))) for c in columns))
        return "\\n".join(lines) + "\\n"
''')

KV_FMT = D('''
    """key=value blocks, one block per row, separated by blank lines."""
    from ..cells import to_text


    def render(rows, columns):
        blocks = []
        for row in rows:
            blocks.append("\\n".join("%s=%s" % (c, to_text(row.get(c))) for c in columns))
        return "\\n\\n".join(blocks) + "\\n"
''')

NEW_FMT = D('''
    """Fixed-width table (docs/SPEC.md section 5)."""
    from ..cells import is_number, to_text

    WIDTH_LIMIT = @@W@@
    CUT_MARK = @@MARK_REPR@@
    SEPARATOR = @@SEP_REPR@@
    RULE_CHAR = @@RULE_REPR@@


    def _cut(text):
        if len(text) > WIDTH_LIMIT:
            return text[:WIDTH_LIMIT - 1] + CUT_MARK
        return text


    def render(rows, columns):
        columns = list(columns)
        if not columns:
            raise ValueError("at least one column is required")
        head = [_cut(@@HEAD_EXPR@@) for c in columns]
        body = []
        for row in rows:
            body.append([(_cut(to_text(row.get(c))), is_number(row.get(c))) for c in columns])
        widths = [max([len(head[i])] + [len(cells[i][0]) for cells in body]) for i in range(len(columns))]
        lines = [SEPARATOR.join(h.ljust(w) for h, w in zip(head, widths)).rstrip(" ")]
        lines.append(RULE_CHAR * (sum(widths) + len(SEPARATOR) * (len(columns) - 1)))
        for cells in body:
            parts = [(text.rjust(w) if number else text.ljust(w)) for (text, number), w in zip(cells, widths)]
            lines.append(SEPARATOR.join(parts).rstrip(" "))
        return "".join(line + "\\n" for line in lines)
''')

NAIVE_FMT = D('''
    """Fixed-width table."""
    from ..cells import to_text

    SEPARATOR = @@SEP_REPR@@


    def render(rows, columns):
        if not columns:
            raise ValueError("at least one column is required")
        head = [@@HEAD_EXPR@@ for c in columns]
        body = [[to_text(row.get(c)) for c in columns] for row in rows]
        widths = [max([len(head[i])] + [len(r[i]) for r in body]) for i in range(len(columns))]
        header = SEPARATOR.join(h.ljust(w) for h, w in zip(head, widths)).rstrip()
        lines = [header, @@RULE_REPR@@ * len(header)]
        for row, texts in zip(rows, body):
            parts = []
            for c, text, w in zip(columns, texts, widths):
                if isinstance(row.get(c), (int, float)):
                    parts.append(text.rjust(w))
                else:
                    parts.append(text.ljust(w))
            lines.append(SEPARATOR.join(parts).rstrip())
        return "\\n".join(lines) + "\\n"
''')

VISIBLE = D('''
    import unittest

    from @@PKG@@.api import FormatNotAllowed, export, output_name

    ROWS = @@ROWS@@
    COLUMNS = @@COLS@@


    class ExportTests(unittest.TestCase):
        def test_csv(self):
            self.assertEqual(export(ROWS, COLUMNS, "csv"), @@X_CSV@@)

        def test_kv(self):
            self.assertEqual(export(ROWS[:2], COLUMNS, "kv"), @@X_KV@@)

        def test_default_format_is_csv(self):
            self.assertEqual(export(ROWS, COLUMNS), export(ROWS, COLUMNS, "csv"))
            self.assertEqual(output_name("report"), "report.csv")

        def test_unknown_format_is_rejected(self):
            with self.assertRaises(FormatNotAllowed):
                export(ROWS, COLUMNS, "xml")

        def test_@@FMT@@_basic(self):
            expected = (
    @@X_NEW_LINES@@
            )
            self.assertEqual(export(ROWS, COLUMNS, "@@FMT@@"), expected)


    if __name__ == "__main__":
        unittest.main()
''')

HIDDEN = D('''
    import importlib
    import unittest

    from @@PKG@@ import api, formats, settings

    NAME = "@@FMT@@"
    SUFFIX = "@@SUFFIX@@"
    BASIC = @@BASIC@@
    ALIGN = @@ALIGN@@
    NONES = @@NONES@@
    CUTS = @@CUTS@@
    RULES = @@RULES@@
    EMPTY = @@EMPTY@@
    NUMBERS = @@NUMBERS@@
    RANDOM = @@RANDOM@@
    OLD = @@OLD@@


    def module():
        return importlib.import_module("@@PKG@@.formats.%s_fmt" % NAME)


    class AccFormat(unittest.TestCase):
        def run_cases(self, cases):
            render = module().render
            for rows, columns, want in cases:
                self.assertEqual(render(rows, columns), want, "render(%r, %r)" % (rows, columns))

        def test_module_exists(self):
            self.assertTrue(callable(module().render))

        def test_registry(self):
            rows, columns, want = BASIC[0]
            self.assertEqual(formats.get_renderer(NAME)(rows, columns), want)
            self.assertEqual(list(formats.available()), sorted(["csv", "kv", NAME]))
            with self.assertRaises(formats.UnknownFormat):
                formats.get_renderer("xml")

        def test_allowed_and_default(self):
            self.assertIn(NAME, settings.ALLOWED_FORMATS)
            self.assertIn("csv", settings.ALLOWED_FORMATS)
            self.assertIn("kv", settings.ALLOWED_FORMATS)
            self.assertEqual(settings.DEFAULT_FORMAT, "csv")
            with self.assertRaises(api.FormatNotAllowed):
                api.export([], ["a"], "xml")

        def test_suffix(self):
            self.assertEqual(settings.FILE_SUFFIX[NAME], SUFFIX)
            self.assertEqual(api.output_name("report", NAME), "report" + SUFFIX)
            self.assertEqual(api.output_name("report", "kv"), "report.txt")
            self.assertEqual(api.output_name("report"), "report.csv")

        def test_export_entry_point(self):
            for rows, columns, want in BASIC:
                self.assertEqual(api.export(rows, columns, NAME), want)

        def test_alignment(self):
            self.run_cases(ALIGN)

        def test_none_and_missing(self):
            self.run_cases(NONES)

        def test_width_limit(self):
            self.run_cases(CUTS)

        def test_rule_line_and_trailing_spaces(self):
            self.run_cases(RULES)

        def test_no_rows(self):
            self.run_cases(EMPTY)

        def test_no_columns(self):
            with self.assertRaises(ValueError):
                module().render([{"a": 1}], [])
            with self.assertRaises(ValueError):
                module().render([], [])

        def test_numbers(self):
            self.run_cases(NUMBERS)

        def test_random_tables(self):
            self.run_cases(RANDOM)

        def test_existing_formats_unchanged(self):
            for fmt, rows, columns, want in OLD:
                self.assertEqual(api.export(rows, columns, fmt), want, fmt)
''')


def build(rng):
    pkg = rng.choice(PACKAGES)
    fmt = rng.choice(FORMATS)
    rule = rng.choice(["-", "=", "~", "."])
    P = {
        "sep": rng.choice([" | ", "  ", " ; ", " : "]),
        "rule": rule,
        "width": rng.choice([8, 10, 12, 14]),
        "mark": rng.choice([m for m in ["~", ">", "+", "*"] if m != rule]),
        "none": rng.choice(["-", "n/a", "NULL", "(none)"]),
        "upper": rng.random() < 0.5,
    }
    suffix = rng.choice([".%s.txt" % fmt, ".%s" % fmt, ".%s" % fmt[:3]])
    W = P["width"]

    def word(maxlen=None):
        w = rng.choice(WORDS)
        return w if maxlen is None else w[:maxlen]

    # ---- visible example: plain text + ints, nothing cut, last header widest in its column ----
    col_a = rng.choice(["item", "part", "name"])
    col_b = rng.choice(["qty", "count", "units"])
    col_c = rng.choice(["status", "location", "category"])[:W]
    vis_cols = [col_a, col_b, col_c]
    vis_rows = []
    for _ in range(3):
        vis_rows.append({col_a: word(W), col_b: rng.choice([rng.randrange(1, 10), rng.randrange(10, 100), rng.randrange(100, 2000)]),
                         col_c: word(len(col_c) - 1)})
    vis_rows[0][col_b] = rng.randrange(1, 10)
    vis_rows[1][col_b] = rng.randrange(1000, 9999)
    x_new = render(P, vis_rows, vis_cols)
    assert x_new == render(P, vis_rows, vis_cols, naive=True)          # the plain example hides the subtle rules
    new_lines = "\n".join("            %r" % (ln + "\n") for ln in x_new.splitlines())

    ex_cols = ["name", "qty", "ok"]
    ex_rows = [{"name": "bolt", "qty": 40, "ok": True}, {"name": word() + " " + word() + " " + word(), "qty": 7}]
    example = "\n".join("    " + repr(ln + "\n") for ln in render(P, ex_rows, ex_cols).splitlines())
    header_rule = " converted to upper case" if P["upper"] else ", exactly as given"

    spec = fill(SPEC, PKG=pkg, FMT=fmt, NONE_REPR="`%s`" % P["none"], HEADER_RULE=header_rule, W=W, W1=W - 1,
                MARK=P["mark"], SEP_REPR=repr(P["sep"]), SEP_LEN=len(P["sep"]), RULE=P["rule"],
                EX_ROWS=repr(ex_rows), EX_COLS=repr(ex_cols), EXAMPLE=example, SUFFIX=suffix)
    visible = fill(VISIBLE, PKG=pkg, FMT=fmt, ROWS=lit(vis_rows), COLS=repr(vis_cols),
                   X_CSV=repr(csv_render(P, vis_rows, vis_cols)), X_KV=repr(kv_render(P, vis_rows[:2], vis_cols)),
                   X_NEW_LINES=new_lines)
    files = {
        "README.md": fill(README, PKG=pkg),
        "docs/SPEC.md": spec,
        pkg + "/__init__.py": fill(INIT, PKG=pkg),
        pkg + "/api.py": API,
        pkg + "/settings.py": SETTINGS,
        pkg + "/cells.py": fill(CELLS, NONE_REPR=repr(P["none"])),
        pkg + "/formats/__init__.py": FORMATS_INIT,
        pkg + "/formats/csv_fmt.py": CSV_FMT,
        pkg + "/formats/kv_fmt.py": KV_FMT,
        "tests/__init__.py": "",
        "tests/test_export.py": visible,
    }

    # ---- hidden cases ----
    def case(rows, cols):
        return (rows, cols, render(P, rows, cols))

    basic = [case(vis_rows, vis_cols), case(ex_rows, ex_cols)]
    align = [
        case([{"a": "x", "n": 5, "f": True}, {"a": "longer", "n": 12345, "f": False}], ["a", "n", "f"]),
        case([{"n": 1, "t": "1"}, {"n": 100, "t": "100"}, {"n": -20, "t": "-20"}], ["n", "t"]),
        case([{"flag": True, "v": 3}, {"flag": False, "v": 30}, {"flag": None, "v": 300}], ["flag", "v"]),
        case([{"k": 7, "wide": "ab"}, {"k": 70, "wide": "abcdef"}], ["wide", "k"]),
    ]
    nones = [
        case([{"a": None, "b": 2}, {"b": 30}, {"a": "set", "b": None}], ["a", "b"]),
        case([{"a": 1}, {"c": 3}], ["a", "b", "c"]),
        case([{}], ["only"]),
        case([{"a": "", "b": "x"}, {"a": "y", "b": ""}], ["a", "b"]),
    ]
    long1 = "x" * W
    long2 = "y" * (W + 1)
    long3 = " ".join(word() for _ in range(4))
    cuts = [
        case([{"t": long1}, {"t": long2}, {"t": "z"}], ["t"]),
        case([{"t": long3, "n": 5}], ["t", "n"]),
        case([{"c": 1}], ["c" * (W + 3)]),
        case([{"header_exactly": 1}], ["h" * W]),
        case([{"n": 10 ** (W + 2), "t": "a"}], ["n", "t"]),
        case([{"t": "tab\tand\nnewline " + long1}], ["t"]),
    ]
    rules = [
        case([{"a": "1234567", "b": "x"}], ["a", "b"]),                # header shorter than the table
        case([{"a": "q", "b": ""}], ["a", "bb"]),                      # empty last cell: separator kept, spaces cut
        case([{"left": "ab", "right": "c"}, {"left": "abcd", "right": "cdefg"}], ["left", "right"]),
        case([{"p": "x", "q": "y", "r": "zzzzzz"}], ["p", "q", "r"]),
    ]
    empty = [case([], ["a"]), case([], ["first", "second", "third"]), case([], ["x" * (W + 5), "y"])]
    numbers = [
        case([{"v": 1.5}, {"v": -2.25}, {"v": 10.0}, {"v": 3}], ["v"]),
        case([{"v": 0.005, "w": -7}, {"v": 123456.789, "w": 0}], ["v", "w"]),
        case([{"v": 2, "s": "2"}, {"v": 2.0, "s": "2.0"}, {"v": True, "s": "True"}], ["v", "s"]),
    ]
    pool = ["item", "qty", "price", "note", "ok", "city", "owner", "code", "total", "stock"]

    def value(kind):
        r = rng.random()
        if r < 0.12:
            return None
        if kind == "int":
            return rng.choice([rng.randrange(-99, 100), rng.randrange(1000, 10 ** 6)])
        if kind == "float":
            return round(rng.uniform(-500, 5000), rng.choice([1, 2, 3]))
        if kind == "bool":
            return rng.random() < 0.5
        if kind == "city":
            return rng.choice(CITIES)
        return " ".join(word() for _ in range(rng.choice([1, 1, 2, 3])))

    random_cases = []
    for _ in range(8):
        cols = rng.sample(pool, rng.randrange(1, 6))
        kinds = {c: rng.choice(["int", "float", "bool", "text", "text", "city"]) for c in cols}
        rows = []
        for _ in range(rng.randrange(1, 6)):
            row = {c: value(kinds[c]) for c in cols if rng.random() > 0.1}
            rows.append(row)
        random_cases.append(case(rows, cols))
    old_rows = [{"item": 'say "hi"', "qty": 3, "ok": True}, {"item": "a,b", "qty": None, "ok": False}, {"qty": 2.5}]
    old_cols = ["item", "qty", "ok"]
    old = [("csv", old_rows, old_cols, csv_render(P, old_rows, old_cols)),
           ("kv", old_rows, old_cols, kv_render(P, old_rows, old_cols)),
           (None, vis_rows, vis_cols, csv_render(P, vis_rows, vis_cols))]
    hidden = fill(HIDDEN, PKG=pkg, FMT=fmt, SUFFIX=suffix, BASIC=repr(basic), ALIGN=repr(align), NONES=repr(nones),
                  CUTS=repr(cuts), RULES=repr(rules), EMPTY=repr(empty), NUMBERS=repr(numbers),
                  RANDOM=repr(random_cases), OLD=repr(old))

    # ---- answers ----
    head_expr = "c.upper()" if P["upper"] else "c"
    new_mod = fill(NEW_FMT, W=W, MARK_REPR=repr(P["mark"]), SEP_REPR=repr(P["sep"]), RULE_REPR=repr(P["rule"]),
                   HEAD_EXPR=head_expr)
    naive_mod = fill(NAIVE_FMT, SEP_REPR=repr(P["sep"]), RULE_REPR=repr(P["rule"]), HEAD_EXPR=head_expr)
    reg = swap(FORMATS_INIT, "from . import csv_fmt, kv_fmt", "from . import csv_fmt, kv_fmt, %s_fmt" % fmt)
    reg = swap(reg, '    "kv": kv_fmt.render,\n', '    "kv": kv_fmt.render,\n    "%s": %s_fmt.render,\n' % (fmt, fmt))
    allowed = swap(SETTINGS, 'ALLOWED_FORMATS = ("csv", "kv")', 'ALLOWED_FORMATS = ("csv", "kv", "%s")' % fmt)
    full_settings = swap(allowed, '    "kv": ".txt",\n', '    "kv": ".txt",\n    "%s": "%s",\n' % (fmt, suffix))
    mod_path = "%s/formats/%s_fmt.py" % (pkg, fmt)
    solution = {mod_path: new_mod, pkg + "/formats/__init__.py": reg, pkg + "/settings.py": full_settings}

    inline = swap(FORMATS_INIT, "from . import csv_fmt, kv_fmt\n", "from . import csv_fmt, kv_fmt\n" + new_mod.split('"""\n', 1)[1].replace("from ..cells", "from ..cells") + "\n")
    inline = swap(inline, '    "kv": kv_fmt.render,\n', '    "kv": kv_fmt.render,\n    "%s": render,\n' % fmt)
    wrong = {
        "noop": {"files": {}, "why": "explores, changes nothing"},
        "module_only": {"files": {mod_path: new_mod},
                        "why": "writes the new module and never registers it"},
        "not_allowed": {"files": {mod_path: new_mod, pkg + "/formats/__init__.py": reg},
                        "why": "module + registry entry, but the format is missing from settings.ALLOWED_FORMATS"},
        "no_suffix": {"files": {mod_path: new_mod, pkg + "/formats/__init__.py": reg, pkg + "/settings.py": allowed},
                      "why": "everything the visible test needs, but no FILE_SUFFIX entry (output_name breaks)",
                      "visible": "green"},
        "naive_render": {"files": {mod_path: naive_mod, pkg + "/formats/__init__.py": reg,
                                   pkg + "/settings.py": full_settings},
                         "why": "fully wired, but the renderer skips the width limit, right-aligns booleans and "
                                "draws the rule only as wide as the stripped header line",
                         "visible": "green"},
        "inline_no_module": {"files": {pkg + "/formats/__init__.py": inline, pkg + "/settings.py": full_settings},
                             "why": "implements the renderer inside the registry file; the required module does not exist",
                             "visible": "green"},
    }
    statement = (
        "Add the output format `%s` to the package `%s`, as specified in section 5 of docs/SPEC.md: "
        "a new module that renders the table, and its registration so that the format works through "
        "every entry point the existing formats work through. `test_%s_basic` in tests/test_export.py "
        "fails for now because the format does not exist." % (fmt, pkg, fmt))
    return {
        "id": ID, "title": TITLE, "category": CATEGORY, "difficulty": DIFFICULTY, "measures": MEASURES,
        "statement": statement, "names": [pkg, fmt], "files": files, "hidden_tests": {"acc_format.py": hidden},
        "solution": solution,
        "solution_note": "new module %s, registry entry, ALLOWED_FORMATS and FILE_SUFFIX" % mod_path,
        "alt_solutions": {}, "wrong": wrong,
        "visible_failing_before": ["test_%s_basic" % fmt], "visible_failing_after": [],
        "params": {"package": pkg, "format": fmt, "separator": P["sep"], "rule_char": P["rule"],
                   "width_limit": W, "cut_mark": P["mark"], "none_text": P["none"],
                   "header_upper": P["upper"], "suffix": suffix},
    }
