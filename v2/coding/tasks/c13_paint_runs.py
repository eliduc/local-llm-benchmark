"""c13 - algorithm: painting intervals on a strip far too long to materialise.

What the seed decides - every item is stated in the prompt and changes what a correct answer has to
do (48 different specifications):
  * which stroke shows where strokes overlap: the last one (paint covers paint) or the first one
    (a stroke paints only cells that are still bare);
  * how a stroke and a run name their cells: `start, end` half-open, `first, last` inclusive, or
    `start, count`;
  * whether the color is the last or the first field of a stroke and of a run;
  * whether bare stretches are reported as runs of color 0 or left out;
  * whether the runs are returned in ascending or in descending order;
  * the example.

The reference, the other correct answers and all but two of the wrong answers have the same two
parts: a function `_paint(length, spans)` that works on half-open spans of which a LATER one covers
an earlier one (the algorithm), and `visible_runs`, which translates the instance's conventions to
and from that (shell()). The independent oracle (brute()) is written without either, cell by cell;
so are the two wrong answers made from it (cell_array, range_convention_slip).

build() also returns the drawn specification as `_spec` (the generator does not write it into a
set): two instances with the same `_spec` have the same rules and differ in their data and
example only, so an answer that is correct for one is correct for the other.
"""
from lib import harness as H

# ---- the algorithms: _paint(length, spans) -> [[start, end, color], ...], ascending, bare included ----
CORE_REF = '''\
def _paint(length, spans):
    points = {0, length}
    for start, end, _ in spans:
        points.add(start)
        points.add(end)
    points = sorted(points)
    index = {p: i for i, p in enumerate(points)}
    n = len(points) - 1                  # elementary segments [points[i], points[i + 1])
    color = [0] * n
    nxt = list(range(n + 1))             # nxt[i]: first still unpainted segment at or after i

    def find(i):
        root = i
        while nxt[root] != root:
            root = nxt[root]
        while nxt[i] != root:
            nxt[i], i = root, nxt[i]
        return root

    for start, end, c in reversed(spans):        # the span applied last is the visible one
        i, stop = find(index[start]), index[end]
        while i < stop:
            color[i] = c
            nxt[i] = i + 1
            i = find(i + 1)
    runs = []
    for i in range(n):
        if runs and runs[-1][2] == color[i]:
            runs[-1][1] = points[i + 1]
        else:
            runs.append([points[i], points[i + 1], color[i]])
    return runs
'''

# the reference algorithm, but a run ends where the painting stroke changes (wrong: runs must merge)
CORE_NO_MERGE = H.swap(H.swap(H.swap(H.swap(
    CORE_REF,
    "    color = [0] * n\n", "    color = [0] * n\n    owner = [-1] * n\n"),
    "    for start, end, c in reversed(spans):        # the span applied last is the visible one\n",
    "    for k in range(len(spans) - 1, -1, -1):\n        start, end, c = spans[k]\n"),
    "            color[i] = c\n", "            color[i] = c\n            owner[i] = k\n"),
    "        if runs and runs[-1][2] == color[i]:", "        if runs and runs[-1][2] == color[i] and owner[i] == owner[i - 1]:")

# coordinate compression, but every span repaints all of its elementary segments: O(m * m)
CORE_LOOP = '''\
def _paint(length, spans):
    points = sorted({0, length} | {s for s, _, _ in spans} | {e for _, e, _ in spans})
    index = {p: i for i, p in enumerate(points)}
    color = [0] * (len(points) - 1)
    for start, end, c in spans:
        for i in range(index[start], index[end]):
            color[i] = c
    runs = []
    for i, c in enumerate(color):
        if runs and runs[-1][2] == c:
            runs[-1][1] = points[i + 1]
        else:
            runs.append([points[i], points[i + 1], c])
    return runs
'''
REPAINT_LOOP = '''\
        for i in range(index[start], index[end]):
            color[i] = c
'''
# the same with a slice assignment (C speed, still quadratic): used to MEASURE the margin, see README
CORE_SLICE = H.swap(CORE_LOOP, REPAINT_LOOP, '''\
        a, b = index[start], index[end]
        color[a:b] = [c] * (b - a)
''')
# The same with typed storage. One byte per piece made the quadratic repainting fast enough for the
# scale case of the first release (4 s of the 10 s) - and cannot hold a color above 255. With eight
# bytes per piece it holds every color of the scale case and is, again, far too slow.
CORE_BYTES = H.swap(H.swap(CORE_LOOP, "    color = [0] * (len(points) - 1)\n", "    color = bytearray(len(points) - 1)\n"),
                    REPAINT_LOOP, '''\
        a, b = index[start], index[end]
        color[a:b] = bytes([c]) * (b - a)
''')
CORE_ARRAY = "from array import array\n\n\n" + H.swap(
    H.swap(CORE_LOOP, "    color = [0] * (len(points) - 1)\n", '    color = array("q", [0]) * (len(points) - 1)\n'),
    REPAINT_LOOP, '''\
        a, b = index[start], index[end]
        color[a:b] = array("q", [c]) * (b - a)
''')

# ---- other CORRECT algorithms (accept/): different O(m log m) approaches that must pass as well ----
# The textbook answer: a lazy "assign" segment tree over the compressed coordinates, recursive.
# The slowest correct approach we know of in pure Python - it is the one the time limit is sized for.
CORE_SEGMENT_TREE = '''\
def _paint(length, spans):
    pts = sorted(set([0, length] + [s for s, _, _ in spans] + [e for _, e, _ in spans]))
    idx = {p: i for i, p in enumerate(pts)}
    n = len(pts) - 1
    lazy = [-1] * (4 * n)
    lazy[1] = 0

    def update(node, lo, hi, l, r, c):
        if l <= lo and hi <= r:
            lazy[node] = c
            return
        if lazy[node] != -1:
            lazy[2 * node] = lazy[node]
            lazy[2 * node + 1] = lazy[node]
            lazy[node] = -1
        mid = (lo + hi) // 2
        if l < mid:
            update(2 * node, lo, mid, l, r, c)
        if r > mid:
            update(2 * node + 1, mid, hi, l, r, c)

    for s, e, c in spans:
        update(1, 0, n, idx[s], idx[e], c)

    colors = [0] * n

    def collect(node, lo, hi):
        if lazy[node] != -1:
            for i in range(lo, hi):
                colors[i] = lazy[node]
            return
        mid = (lo + hi) // 2
        collect(2 * node, lo, mid)
        collect(2 * node + 1, mid, hi)

    collect(1, 0, n)
    runs = []
    for i in range(n):
        if runs and runs[-1][2] == colors[i]:
            runs[-1][1] = pts[i + 1]
        else:
            runs.append([pts[i], pts[i + 1], colors[i]])
    return runs
'''

# A sweep over the breakpoints with a heap of the spans that are open: the newest open span shows.
CORE_SWEEP_HEAP = '''\
import heapq


def _paint(length, spans):
    events = []
    for k, (s, e, c) in enumerate(spans):
        events.append((s, 0, k))
        events.append((e, 1, k))
    events.sort()
    pts = sorted(set([0, length] + [p for p, _, _ in events]))
    heap = []                  # negated indices of the open spans
    closed = set()
    runs = []
    ei = 0
    for pi in range(len(pts) - 1):
        p = pts[pi]
        while ei < len(events) and events[ei][0] == p:
            _, kind, k = events[ei]
            if kind == 0:
                heapq.heappush(heap, -k)
            else:
                closed.add(k)
            ei += 1
        while heap and -heap[0] in closed:
            closed.discard(-heapq.heappop(heap))
        color = spans[-heap[0]][2] if heap else 0
        if runs and runs[-1][2] == color:
            runs[-1][1] = pts[pi + 1]
        else:
            runs.append([p, pts[pi + 1], color])
    return runs
'''

# An ordered map of disjoint intervals, spans applied in order: every span removes the pieces it
# covers and inserts one (amortised O(1) pieces per span; the list splices run at C speed).
CORE_INTERVAL_MAP = '''\
from bisect import bisect_left, bisect_right


def _paint(length, spans):
    starts = [0]               # starts[i] .. starts[i + 1] has colors[i]
    colors = [0]
    for s, e, c in spans:
        after = colors[bisect_right(starts, e) - 1]       # the color that continues behind the span
        i = bisect_left(starts, s)
        k = bisect_left(starts, e)
        new_starts, new_colors = [s], [c]
        if e < length and (k >= len(starts) or starts[k] != e):
            new_starts.append(e)
            new_colors.append(after)
        starts[i:k] = new_starts
        colors[i:k] = new_colors
    runs = []
    for i, st in enumerate(starts):
        en = starts[i + 1] if i + 1 < len(starts) else length
        if runs and runs[-1][2] == colors[i]:
            runs[-1][1] = en
        else:
            runs.append([st, en, colors[i]])
    return runs
'''

SCALE = '''\
def _T_scale_strokes(seed, m, max_len):
    nxt = _T_lcg(seed).__next__
    L = 10 ** 12
    out = []
    for _ in range(m):
        a = ((nxt() << 20) | (nxt() & 0xFFFFF)) % L
        if max_len:
            b = min(L, a + 1 + nxt() % max_len)
        else:
            b = ((nxt() << 20) | (nxt() & 0xFFFFF)) % L
            if a == b:
                b = a + 1
        lo, hi = min(a, b), max(a, b)                     # the cells lo .. hi-1
        # colors: a quarter from a palette of 5 (neighbouring runs of one color must merge), the rest
        # from a billion values - "color is a positive integer", not a byte
        col = 1 + nxt() % 5 if nxt() % 4 == 0 else 1000 + nxt() % 1000000000
        out.append(<<STROKE>>)
    return out
_T_long = _T_scale_strokes(<<SEED1>>, <<M1>>, 0)
_T_short = _T_scale_strokes(<<SEED2>>, <<M2>>, 2000000)
'''

RANGES = ("half", "incl", "count")
FIELD_NAMES = {"half": ("start", "end"), "incl": ("first", "last"), "count": ("start", "count")}


def draw(rng):
    """The seeded specification of one instance."""
    return {"first_wins": rng.random() < 0.5,       # the FIRST stroke on a cell shows (else the last)
            "range": rng.choice(RANGES),            # how two numbers name the cells of a stroke / a run
            "color_first": rng.random() < 0.5,      # (color, a, b) instead of (a, b, color)
            "bare_listed": rng.random() < 0.5,      # bare stretches are runs of color 0 (else left out)
            "descending": rng.random() < 0.5}       # order of the runs in the result


def all_specs():
    """Every specification draw() can return (for tests that build each of them)."""
    for kind in RANGES:
        for n in range(16):
            yield {"first_wins": bool(n & 1), "range": kind, "color_first": bool(n & 2), "bare_listed": bool(n & 4),
                   "descending": bool(n & 8)}


def layout(p, a, b, color="color"):
    """The fields of a stroke or run in this instance's order."""
    return "%s, %s, %s" % ((color, a, b) if p["color_first"] else (a, b, color))


def shell(p, core, tuples=False, **change):
    """A complete answer: the algorithm `core` plus visible_runs() for the specification `p` (or for
    `p` with some items changed - how the wrong answers that misread one rule are made)."""
    p = dict(p, **change)
    a, b = FIELD_NAMES[p["range"]]
    end = {"half": b, "incl": b + " + 1", "count": "%s + %s" % (a, b)}[p["range"]]
    second = {"half": "end", "incl": "end - 1", "count": "end - start"}[p["range"]]
    run = layout(p, "start", second)
    lines = ["def visible_runs(length, strokes):",
             "    spans = [(%s, %s, color) for %s in strokes]        # (start, end, color), end exclusive"
             % (a, end, layout(p, a, b))]
    if p["first_wins"]:
        lines.append("    spans.reverse()                  # the first stroke on a cell shows: _paint lets the LAST span win")
    lines.append("    runs = _paint(length, spans)")
    lines.append("    out = [%s for start, end, color in runs%s]"
                 % ("(%s)" % run if tuples else "[%s]" % run, "" if p["bare_listed"] else " if color != 0"))
    if p["descending"]:
        lines.append("    out.reverse()")
    lines.append("    return out")
    return core.rstrip("\n") + "\n\n\n" + "\n".join(lines) + "\n"


def brute(p, slip=False):
    """One list entry per cell, written without shell() and _paint(): the independent oracle, and -
    with slip=True, the second number of a stroke read under another convention - a wrong answer."""
    a, b = FIELD_NAMES[p["range"]]
    end = {"half": b, "incl": b + " + 1", "count": "%s + %s" % (a, b)}[p["range"]]
    if slip:
        end = {"half": b + " + 1", "incl": b, "count": b}[p["range"]]
    conds = (["i < length"] if slip else []) + (["cells[i] == 0"] if p["first_wins"] else [])
    second = {"half": "j", "incl": "j - 1", "count": "j - i"}[p["range"]]
    lines = ["def visible_runs(length, strokes):",
             "    cells = [0] * length",
             "    for %s in strokes:" % layout(p, a, b),
             "        for i in range(%s, %s):" % (a, end)]
    if conds:
        lines += ["            if %s:" % " and ".join(conds), "                cells[i] = color"]
    else:
        lines += ["            cells[i] = color"]
    lines += ["    runs = []", "    i = 0", "    while i < length:", "        j = i",
              "        while j < length and cells[j] == cells[i]:", "            j += 1"]
    if p["bare_listed"]:
        lines += ["        runs.append([%s])" % layout(p, "i", second, "cells[i]")]
    else:
        lines += ["        if cells[i] != 0:", "            runs.append([%s])" % layout(p, "i", second, "cells[i]")]
    lines += ["        i = j"]
    if p["descending"]:
        lines += ["    runs.reverse()"]
    lines += ["    return runs"]
    return "\n".join(lines) + "\n"


def build(rng, _spec=None):
    p = _spec or draw(rng)
    ref = shell(p, CORE_REF)
    fn = H.exec_source(ref)["visible_runs"]
    oracle = H.exec_source(brute(p))["visible_runs"]

    def stroke(s, e, c):
        """The stroke that covers the cells s .. e-1, in this instance's conventions."""
        a, b = {"half": (s, e), "incl": (s, e - 1), "count": (s, e - s)}[p["range"]]
        return (c, a, b) if p["color_first"] else (a, b, c)

    cases = []

    def add(label, length, spans, check=True):
        strokes = [stroke(*x) for x in spans]
        want = fn(length, list(strokes))
        if check:
            assert want == oracle(length, list(strokes)), label
        cases.append({"label": label, "args": (length, strokes), "want": want})

    add("no strokes", 7, [])
    add("one stroke over everything", 5, [(0, 5, 2)])
    add("stroke in the middle", 10, [(3, 6, 1)])
    add("strokes touching both ends", 10, [(0, 2, 1), (8, 10, 2)])
    add("a later stroke inside an earlier one", 10, [(2, 8, 1), (4, 6, 2)])
    add("an earlier stroke inside a later one", 10, [(4, 6, 2), (2, 8, 1)])
    add("two strokes over the same cells", 9, [(3, 7, 1), (3, 7, 2)])
    add("adjacent strokes of one color merge", 12, [(2, 5, 3), (5, 9, 3)])
    add("three touching strokes of one color", 10, [(0, 3, 5), (6, 9, 5), (3, 6, 5)])
    add("a stroke of the same color bridges two others", 9, [(1, 3, 4), (6, 8, 4), (3, 6, 4)])
    add("overlapping strokes of one color merge", 12, [(2, 6, 3), (4, 9, 3)])
    add("same color separated by a bare gap does not merge", 12, [(2, 5, 3), (6, 9, 3)])
    add("same color separated by one bare cell at each end", 9, [(1, 4, 6), (5, 8, 6)])
    add("three strokes over the same middle", 12, [(1, 10, 1), (4, 6, 2), (4, 6, 1)])
    add("the middle painted first, then two strokes around it", 12, [(4, 6, 1), (1, 10, 2), (4, 6, 1)])
    add("three overlapping strokes", 20, [(5, 15, 1), (8, 12, 2), (10, 18, 3)])
    add("a staircase of four strokes", 16, [(0, 6, 1), (3, 9, 2), (6, 12, 1), (9, 15, 2)])
    add("single cell strokes", 6, [(0, 1, 1), (1, 2, 2), (2, 3, 1), (5, 6, 1)])
    add("strip of one cell", 1, [(0, 1, 4)])
    add("strip of one cell, two strokes", 1, [(0, 1, 4), (0, 1, 9)])
    add("identical strokes", 9, [(3, 7, 1), (3, 7, 2), (3, 7, 1)])
    add("bare cells only at the far end", 8, [(0, 5, 2)])
    add("bare cells only at the near end", 8, [(3, 8, 2)])
    big = 10 ** 12
    a, b = rng.randrange(10 ** 9, 10 ** 11), rng.randrange(5 * 10 ** 11, 9 * 10 ** 11)
    add("strip of 10**12 cells", big, [(a, b, 1), (a + 5, a + 6, 2), (b - 1, big, 1)], check=False)
    add("strip of 10**12 cells, no strokes", big, [], check=False)
    # A color is any positive integer. (Before 2026-12-05 no hidden color was above 5, and a painter
    # that keeps one BYTE per piece - which is also what made its quadratic repainting fast enough
    # for the scale case - passed.)
    add("color above 255", 10, [(2, 5, 300)])
    add("large colors, same color on both sides of another", 12, [(1, 4, 10 ** 12), (3, 8, 70000), (6, 9, 10 ** 12)])
    add("colors 255, 256 and 257 side by side", 9, [(0, 3, 255), (3, 6, 256), (6, 9, 257), (2, 4, 256)])
    hand = list(cases)                        # the checks on the wrong answers use the cases above: no luck involved
    for i in range(30):
        length = rng.randint(1, 30)
        spans = []
        for _ in range(rng.randint(1, 9)):
            s = rng.randrange(0, length)
            spans.append((s, rng.randint(s + 1, length), rng.randint(1, 3)))
        add("random %d" % (i + 1), length, spans)
    palette = [1, 2, 255, 256, 257, 65535, 65536, 10 ** 9 + 7, 10 ** 12]
    for i in range(8):
        length = rng.randint(5, 40)
        spans = []
        for _ in range(rng.randint(2, 10)):
            s = rng.randrange(0, length)
            spans.append((s, rng.randint(s + 1, length), rng.choice(palette)))
        add("random with large colors %d" % (i + 1), length, spans)

    # Scale chosen from CPU-time measurements on the grading host (2026-12-05), limit 10 s:
    #   correct answers   reference (union-find skip) 0.8 s, sweep with a heap 1.8 s, sorted interval
    #                     map 0.4 s, recursive lazy segment tree 2.4 s  -> every O(m log m) passes >= 4x
    #   too slow          per-segment Python loop about 250 s (12 ns per repainted piece, 2.1e10
    #                     pieces), the same with a C-speed slice assignment 36 s or more (1.7 ns)
    # With 200,000 + 50,000 strokes the segment tree needed 3.6 s (and 15-20 s of wall-clock time on
    # the busy host); fewer strokes would let the slice assignment through. The number of pieces a
    # quadratic answer repaints does not depend on the order of the strokes, so the same sizes hold
    # for the instances in which the first stroke shows.
    M1, M2 = 160000, 40000
    made = {"half": ("lo", "hi"), "incl": ("lo", "hi - 1"), "count": ("lo", "hi - lo")}[p["range"]]
    setup = H.fill(SCALE, SEED1=rng.randrange(1, 10 ** 9), M1=M1, SEED2=rng.randrange(1, 10 ** 9), M2=M2,
                   STROKE="(%s)" % layout(p, made[0], made[1], "col"))
    ns = H.run_scale_setup(setup)
    long_runs, short_runs = fn(big, ns["_T_long"]), fn(big, ns["_T_short"])
    assert len(short_runs) > M2 // 2, len(short_runs)       # (the long strokes leave a few dozen runs: they test speed)
    scale = H.scale_block(
        "scale case (%d long strokes, then %d short strokes, on 10**12 cells)" % (M1, M2), setup,
        "(visible_runs(10 ** 12, _T_long), visible_runs(10 ** 12, _T_short))",
        "_T_digest(_T_got[0]) == %d and _T_digest(_T_got[1]) == %d" % (H.digest(long_runs), H.digest(short_runs)))

    # the example: two overlapping strokes (which of them shows is the seeded rule), a third that
    # touches the second in the same color (one run), a single cell at the start, bare cells
    e_a = rng.randint(2, 3)
    e_m = e_a + rng.randint(2, 3)
    e_b = e_m + rng.randint(2, 3)
    e_c = e_b + rng.randint(2, 3)
    e_d = e_c + rng.randint(1, 2)
    e_len = e_d + rng.randint(1, 3)
    c1, c2 = rng.sample(range(1, 10), 2)
    ex_spans = [(e_a, e_b, c1), (e_m, e_c, c2), (e_c, e_d, c2)]
    ex_spans.insert(rng.randint(0, 3), (0, 1, c1))
    ex = [stroke(*x) for x in ex_spans]
    ex_out = fn(e_len, list(ex))
    assert ex_out == oracle(e_len, list(ex)) and ex_out != H.exec_source(shell(p, CORE_REF, first_wins=not p["first_wins"]))["visible_runs"](e_len, list(ex))

    fa, fb = FIELD_NAMES[p["range"]]
    covers = {"half": "the cells `start, start+1, ..., end-1` (the half-open range `[start, end)`), where "
                      "`0 <= start < end <= length`",
              "incl": "the cells `first, first+1, ..., last` (both ends included), where `0 <= first <= last <= length-1`",
              "count": "`count` cells beginning at cell `start` (the cells `start, start+1, ..., start+count-1`), where "
                       "`count >= 1` and `start + count <= length`"}[p["range"]]
    as_above = {"half": "half-open, as above", "incl": "both ends included, as above",
                "count": "`count` cells beginning at `start`, as above"}[p["range"]]
    if p["first_wins"]:
        paints = ("The stroke paints only those of its cells that are still bare; a cell that already has a color keeps "
                  "it. So the FIRST stroke that covers a cell decides its color.")
    else:
        paints = ("The stroke paints all of its cells with `color`, replacing whatever was there. So the LAST stroke "
                  "that covers a cell decides its color.")
    if p["bare_listed"]:
        bare = "The runs cover the whole strip without gaps: bare stretches appear as runs of color 0."
        gap = ""
    else:
        bare = ("Bare stretches are NOT part of the result: no run has color 0, and the list is empty when the whole "
                "strip is bare.")
        gap = " Two stretches of one color with bare cells between them are two runs."
    if p["descending"]:
        order = "in DESCENDING order of `%s` (the run nearest to the far end of the strip comes first)" % fa
    else:
        order = "in ascending order of `%s`" % fa
    prompt = (
        "Write a Python function `visible_runs(length, strokes)`.\n\n"
        "A strip consists of `length` cells numbered `0 .. length-1`, all initially bare (color 0). "
        "`strokes` is a list of `(%s)` tuples, applied in list order. A stroke covers %s. %s "
        "`color` is a positive integer of any size; `length >= 1`.\n\n"
        "Return the final picture as a list of maximal runs `[%s]` (%s), %s. %s "
        "Neighbouring cells of the same color always belong to the same run, even when different strokes "
        "painted them.%s\n\n"
        "Example: `visible_runs(%d, %r)` returns `%r`.\n\n"
        "Performance: `length` can be as large as 10**12 and there can be 200,000 strokes, so the strip "
        "cannot be stored cell by cell, and repainting every affected piece for every stroke is too "
        "slow. The running time must be about O(m log m) for m strokes; this is tested.\n\n"
        % (layout(p, fa, fb), covers, paints, layout(p, fa, fb), as_above, order, bare, gap, e_len, ex, ex_out)
    ) + H.footer_python("`visible_runs`")

    asserts = H.py_prelude() + H.cases_block("visible_runs", cases) + scale
    cell_array, slip = brute(p), brute(p, slip=True)
    loop, by_slice, by_array, by_bytes = (shell(p, c) for c in (CORE_LOOP, CORE_SLICE, CORE_ARRAY, CORE_BYTES))
    wrong = [
        {"label": "cell_array", "why": "one list entry per cell: cannot represent a strip of 10**12 cells", "text": cell_array},
        {"label": "range_convention_slip",
         "why": {"half": "treats `end` as inclusive (off by one)", "incl": "treats `last` as exclusive (off by one)",
                 "count": "reads `count` as the end position of the stroke"}[p["range"]], "text": slip},
        {"label": "no_merge_across_strokes", "why": "equal-colored neighbours painted by different strokes stay separate runs",
         "text": shell(p, CORE_NO_MERGE)},
        {"label": "bare_runs_other_rule",
         "why": ("color-0 runs left out of the result" if p["bare_listed"] else "bare stretches reported as runs of color 0"),
         "text": shell(p, CORE_REF, bare_listed=not p["bare_listed"])},
        {"label": "other_stroke_shows",
         "why": ("the last stroke on a cell shows, although only bare cells are painted" if p["first_wins"] else
                 "the first stroke on a cell shows, although a later stroke replaces the color"),
         "text": shell(p, CORE_REF, first_wins=not p["first_wins"])},
        {"label": "runs_in_other_order", "why": "the runs are returned in the opposite order",
         "text": shell(p, CORE_REF, descending=not p["descending"])},
        {"label": "repaint_every_segment", "why": "coordinate compression but O(m * m): repaints each covered segment per stroke",
         "text": loop, "expect": "TimeLimit"},
        {"label": "slice_repaint", "why": "the same O(m * m) repainting with a C-speed list slice assignment per stroke",
         "text": by_slice, "expect": "TimeLimit"},
        {"label": "array_slice_repaint", "why": "the same O(m * m) repainting into an array of 64-bit integers",
         "text": by_array, "expect": "TimeLimit"},
        {"label": "bytearray_slice_paint", "why": "O(m * m) repainting into a bytearray: one byte per piece cannot hold a color above 255",
         "text": by_bytes, "expect": "unexpected ValueError"},
    ]
    assert len(set(w["text"] for w in wrong)) == len(wrong) and all(w["text"] != ref for w in wrong)
    small = [c for c in cases if c["args"][0] < 10 ** 6]          # the cell-array answers cannot run the others
    hand_small = [c for c in hand if c["args"][0] < 10 ** 6]
    assert len(H.failed_cases(by_bytes, "visible_runs", hand_small)) == 3       # the three cases with a color above 255
    for src in (loop, by_slice, by_array):
        assert not H.failed_cases(src, "visible_runs", cases)       # correct on every small case: only time stops them
    assert not H.failed_cases(cell_array, "visible_runs", small)    # ... and so is the cell array, where it can run
    for w in wrong[1:6]:                      # for every specification: hand-written small cases catch each misread rule
        assert len(H.failed_cases(w["text"], "visible_runs", hand_small)) >= 3, w["label"]
    others = [shell(p, CORE_SEGMENT_TREE), shell(p, CORE_SWEEP_HEAP, tuples=True), shell(p, CORE_INTERVAL_MAP)]
    for src in others:                        # the other correct algorithms agree on every case that is not the scale case
        assert not H.failed_cases(src, "visible_runs", cases)
    return {"title": "Painted strip: visible runs after overlapping strokes", "group": "algorithmic",
            "category": "algorithm", "difficulty": 4,
            "measures": "coordinate compression plus an amortised structure (painting with skip pointers, or an interval map); the stated range convention; merging rule",
            "prompt": prompt, "verify_type": "python", "data": {"asserts": asserts},
            "ref": ref, "wrong": wrong, "_probe": {"compressed_slice": by_slice}, "_spec": dict(p), "_rules": dict(p),
            "accept": [
                {"label": "segment_tree", "why": "lazy-assignment segment tree over compressed coordinates (recursive): O(m log m), the slowest correct approach in pure Python",
                 "text": others[0]},
                {"label": "sweep_heap", "why": "sweep over the breakpoints with a heap of open strokes; returns tuples instead of lists",
                 "text": others[1]},
                {"label": "interval_map", "why": "ordered map of disjoint intervals, strokes applied in order",
                 "text": others[2]},
            ]}
