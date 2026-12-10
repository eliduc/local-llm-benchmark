"""c20 - SQL (hard): merge the bookings of a room into busy blocks.

The trap is containment: a long booking that contains shorter ones and is then reached by a later
booking. Comparing each row with the previous row's end (LAG) splits that block; the running
maximum of all earlier ends is required. That part is the same in every instance.

What the seed decides - every item reaches the prompt, and all but the names change what a correct
query has to do:
  names      the table and its four columns
  ranges     a booking is a half-open range [start, end) or a closed one, first day to last day
  link rule  bookings are linked when they share a day / also when they follow each other directly /
             also across a gap of up to 1, 2 or 3 free days
  column 5   distinct guests / maintenance rows (NULL guest) / length of the block in days
  order      room then first day ascending / room then first day descending / first day then room
  example    built from the link rule: one pair at exactly the allowed distance, one a day beyond

Bookings are designed as half-open ranges and stored in the instance's own convention. In stored
values a booking opens a new block exactly when its start is greater than `reach + t`, with reach
the largest stored end before it and t = (free days allowed) + (1 for closed ranges); the designed
fixture holds pairs at exactly the allowed distance and pairs one day beyond it. The expected rows
come from oracle(), which builds the blocks from the pairwise definition (connected components),
not by a sweep. build() asserts for every seed that each wrong answer is told apart by a fixture.
"""
from lib import harness as H

SCHEMA = "CREATE TABLE <<T>> (<<R>> TEXT NOT NULL, <<S>> INTEGER NOT NULL, <<E>> INTEGER NOT NULL, <<G>> TEXT);\n"

REF = """WITH ordered AS (
  SELECT rowid AS rid, <<R>>, <<S>>, <<E>>, <<G>>,
         <<REACH>> AS reach
  FROM <<T>>
), flagged AS (
  SELECT *, CASE WHEN reach IS NULL OR <<S>> > reach<<OFF>> THEN 1 ELSE 0 END AS opens
  FROM ordered
), numbered AS (
  SELECT *, SUM(opens) OVER (<<PART>>ORDER BY <<S>>, <<E>>, rid
                             ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS block
  FROM flagged
)
SELECT <<R>>, MIN(<<S>>) AS block_start, MAX(<<E>>) AS block_end,
       COUNT(*) AS n_bookings, <<COL5>> AS fifth
FROM numbered
GROUP BY <<R>>, block
ORDER BY <<ORDER>>;
"""
PART = "PARTITION BY <<R>> "
REACH = """MAX(<<E>>) OVER (<<PART>>ORDER BY <<S>>, <<E>>, rowid
                            ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING)"""
# compares with the PREVIOUS row only: a booking inside a longer earlier one resets the reach
REACH_LAG = "LAG(<<E>>) OVER (<<PART>>ORDER BY <<S>>, <<E>>, rowid)"

# column 5: the reference expression; for "days" the closed convention counts both end days
COL5 = {
    "guests": "COUNT(DISTINCT <<G>>)",
    "maintenance": "COUNT(*) - COUNT(<<G>>)",
    "days": "MAX(<<E>>) - MIN(<<S>>)<<PLUS>>",
}
# two wrong expressions for column 5: (label, why, expression)
W_COL5 = {
    "guests": [("guest_rows_counted", "COUNT(guest) counts rows, not distinct guests", "COUNT(<<G>>)"),
               ("null_guest_counted", "NULL guest counted as a guest", "COUNT(DISTINCT COALESCE(<<G>>, '?'))")],
    "maintenance": [("count_of_a_comparison", "COUNT(guest IS NULL) counts every row: the comparison is never NULL",
                     "COUNT(<<G>> IS NULL)"),
                    ("rows_minus_distinct_guests", "rows minus DISTINCT guests: a guest who booked twice is counted as maintenance",
                     "COUNT(*) - COUNT(DISTINCT <<G>>)")],
    "days": [("length_off_by_one", "the length of the block is off by one day for this kind of range", "MAX(<<E>>) - MIN(<<S>>)<<OTHERPLUS>>"),
             ("sum_of_booking_lengths", "adds up the lengths of the bookings: days covered twice are counted twice",
              "SUM(<<E>> - <<S>><<PLUS>>)")],
}
ORDER = {
    "room_first": "<<R>>, block_start",
    "room_latest": "<<R>>, block_start DESC",
    "first_room": "block_start, <<R>>",
}
ORDER_TEXT = {
    "room_first": "Sort by room ascending, then by the block's first day ascending.",
    "room_latest": "Sort by room ascending, and the blocks of one room by their first day descending (the latest block first).",
    "first_room": "Sort by the block's first day ascending, and blocks with the same first day by room ascending.",
}
W_ORDER = {"room_first": ("<<R>>, block_start DESC", "the blocks of a room sorted by first day descending"),
           "room_latest": ("<<R>>, block_start", "the blocks of a room sorted by first day ascending"),
           "first_room": ("<<R>>, block_start", "sorted by room first instead of by the block's first day")}

TABLES = ["bookings", "reservations", "stays", "slots"]
ROOM_COLS = ["room", "unit", "cabin", "suite"]
GUEST_COLS = ["guest", "client", "tenant", "party"]
RANGE_COLS = {False: [("start_day", "end_day"), ("check_in", "check_out"), ("from_day", "until_day")],
              True: [("first_day", "last_day"), ("first_night", "last_night"), ("from_day", "to_day")]}
ROOMS = ["atlas", "birch", "comet", "delta", "ember", "fjord"]
GUESTS = ["ana", "ben", "cho", "dev", "eva", "fin", "gus"]


def oracle(rows, t, col5, order, closed):
    """The expected result from the pairwise definition: two bookings of a room are linked when the
    one that starts later has start <= end of the other + t (stored values); a busy block is a
    connected component. No sweep, no running maximum."""
    out = []
    for room in sorted({r[0] for r in rows}):
        mine = [r for r in rows if r[0] == room]
        comp = list(range(len(mine)))

        def find(i):
            while comp[i] != i:
                comp[i] = comp[comp[i]]
                i = comp[i]
            return i
        for i, a in enumerate(mine):
            for j, b in enumerate(mine):
                if i < j:
                    first, later = (a, b) if a[1] <= b[1] else (b, a)
                    if later[1] <= first[2] + t:
                        comp[find(i)] = find(j)
        blocks = {}
        for i, r in enumerate(mine):
            blocks.setdefault(find(i), []).append(r)
        for members in blocks.values():
            first, last = min(m[1] for m in members), max(m[2] for m in members)
            fifth = {"guests": len({m[3] for m in members if m[3] is not None}),
                     "maintenance": sum(1 for m in members if m[3] is None),
                     "days": last - first + (1 if closed else 0)}[col5]
            out.append([room, first, last, len(members), fifth])
    out.sort(key={"room_first": lambda r: (r[0], r[1]), "room_latest": lambda r: (r[0], -r[1]),
                  "first_room": lambda r: (r[1], r[0])}[order])
    return out


def build(rng):
    T, R, G = rng.choice(TABLES), rng.choice(ROOM_COLS), rng.choice(GUEST_COLS)
    closed = rng.random() < 0.5
    S, E = rng.choice(RANGE_COLS[closed])
    gap = rng.choice([-1, 0, 0, 1, 2, 3])            # free days allowed between linked bookings; -1: they must share a day
    t = gap + (1 if closed else 0)
    col5 = rng.choice(sorted(COL5))
    order = rng.choice(sorted(ORDER))
    plus = " + 1" if closed else ""
    other_plus = "" if closed else " + 1"

    def off(n):
        return "" if n == 0 else " + %d" % n if n > 0 else " - %d" % -n

    def q(threshold=t, reach=REACH, part=PART, col=None, order_by=None):
        text = REF
        for name, value in (("REACH", reach), ("PART", part), ("COL5", col or COL5[col5]), ("ORDER", order_by or ORDER[order])):
            text = text.replace("<<%s>>" % name, value)      # these hold placeholders themselves
        return H.fill(text, OFF=off(threshold), PLUS=plus, OTHERPLUS=other_plus, T=T, R=R, S=S, E=E, G=G)

    schema = H.fill(SCHEMA, T=T, R=R, S=S, E=E, G=G)
    ref = q()
    fixtures = []

    def stored(rows):
        """Designed half-open ranges [s, e) in the instance's convention."""
        return [(room, s, e - 1 if closed else e, guest) for room, s, e, guest in rows]

    def fixture(rows):
        rows = stored(rows)
        setup = schema + H.sql_inserts(T, rows)
        want = oracle(rows, t, col5, order, closed)
        got = H.sqlite_rows(ref, setup)
        assert got == want, (got, want)
        fixtures.append((setup, want))
        return setup, want

    r = rng.sample(ROOMS, 4)
    g = rng.sample(GUESTS, 6)
    d = rng.randrange(10, 200)
    near = gap                 # start of a booking = end of the one before + near: exactly the allowed distance
    far = gap + 1              # ... + far: one day beyond it
    rows = [
        # containment: a long stay, two short ones inside it, then one that reaches only the long stay
        (r[0], d, d + 20, g[0]), (r[0], d + 2, d + 4, g[1]), (r[0], d + 6, d + 8, g[1]), (r[0], d + 15, d + 25, g[2]),
        # a booking at exactly the allowed distance joins the block; the next one is a day too far
        (r[0], d + 25 + near, d + 27 + near, None), (r[0], d + 27 + near + far, d + 29 + near + far, g[0]),
        # same guest twice in one block, a block of maintenance only (NULL guest), identical rows
        (r[1], d, d + 3, g[3]), (r[1], d + 1, d + 5, g[3]), (r[1], d + 5 + near, d + 7 + near, g[4]),
        (r[1], d + 40, d + 42, None), (r[1], d + 41, d + 43, None),
        (r[1], d + 80, d + 82, g[5]), (r[1], d + 80, d + 82, g[5]),
        # a chain where each booking is linked to its neighbour only, each at exactly the allowed distance
        (r[2], d, d + 4, g[0]), (r[2], d + 4 + near, d + 8 + near, g[1]), (r[2], d + 8 + 2 * near, d + 12 + 2 * near, g[2]),
        (r[2], d + 12 + 3 * near, d + 14 + 3 * near, None),
        # rooms are independent: two separate blocks of this room both lie inside the long stay of the
        # first room; and its last booking is a day too far to join the block before it
        (r[3], d + 1, d + 2, g[4]), (r[3], d + 10, d + 12, g[2]), (r[3], d + 50, d + 60, g[4]), (r[3], d + 55, d + 56, None),
        (r[3], d + 60 + far, d + 70 + far, g[1]),
    ]
    rng.shuffle(rows)
    setup, expected = fixture(rows)
    assert len(expected) == 10, expected

    def random_rows(n_rooms, n):
        rooms = rng.sample(ROOMS, n_rooms)
        out = []
        for _ in range(n):
            s = rng.randrange(1, 40)
            out.append((rng.choice(rooms), s, s + rng.choice([1, 1, 2, 3, 5, 12]), rng.choice(GUESTS[:4] + [None])))
        return out

    more = []
    for rs in ([], random_rows(2, 25), random_rows(3, 45), [(r[0], 5, 9, None)], random_rows(1, 30),
               [(r[1], 1, 30, g[0]), (r[1], 2, 3, g[1]), (r[1], 4, 5, g[1]), (r[1], 29, 31, g[0]),
                (r[1], 31 + far, 32 + far, None)]):
        s, w = fixture(rs)
        more.append({"setup": s, "expected": w})

    x = rng.randrange(0, 20)                      # the example: its days and its three guests are seeded as well
    e1, e2, e3 = rng.sample(["ann", "bob", "cy", "dan", "eve", "flo", "gil", "hal"], 3)
    ex = stored([("r1", x + 1, x + 10, e1), ("r1", x + 2, x + 3, e2), ("r1", x + 8, x + 12, e1),
                 ("r1", x + 12 + near, x + 14 + near, None), ("r1", x + 14 + near + far, x + 15 + near + far, e3),
                 ("r2", x + 2, x + 3, None)])
    ex_rows = oracle(ex, t, col5, order, closed)
    assert H.sqlite_rows(ref, schema + H.sql_inserts(T, ex)) == ex_rows and len(ex_rows) == 3

    if closed:
        occupies = ("A booking occupies the room named in `%s` on every day from `%s` to `%s`, both included, with "
                    "`%s <= %s`." % (R, S, E, S, E))
        follows = "the second starts on the day after the last day of the first"
        third = "the block's last day (largest `%s`)" % E
    else:
        occupies = ("A booking occupies the room named in `%s` for the half-open day range `[%s, %s)`, with "
                    "`%s < %s`: `%s` is the first day on which the room is free again." % (R, S, E, S, E, E))
        follows = "the second starts on the day the first one ends"
        third = "the block's end (largest `%s`)" % E
    if gap < 0:
        linked = ("they have at least one day in common. Two bookings that only follow each other (%s) are NOT linked"
                  % follows)
    elif gap == 0:
        linked = ("they have at least one day in common, or follow each other without a free day between them (%s)"
                  % follows)
    else:
        linked = ("they have at least one day in common, follow each other directly, or leave at most %d free day%s "
                  "between them (%s on which neither of the two occupies the room)"
                  % (gap, "" if gap == 1 else "s", "a day" if gap == 1 else "days"))
    formula = "B.%s < A.%s" % (S, E) if t == -1 else "B.%s <= A.%s%s" % (S, E, off(t))
    col5_text = {
        "guests": "the number of DISTINCT non-NULL `%s` values in the block (0 if all its bookings have a NULL `%s`)" % (G, G),
        "maintenance": "the number of booking rows in the block whose `%s` is NULL" % G,
        "days": ("the length of the block in days: column 3 minus column 2%s%s"
                 % (", plus 1 (the first and the last day both count)" if closed else "",
                    "; free days inside the block are part of it" if gap > 0 else "")),
    }[col5]
    prompt = (
        "SQLite database with one table of room bookings:\n\n```sql\n%s```\n\n"
        "%s `%s` may be NULL (a maintenance block: the room is occupied but nobody stays in it). Bookings of one "
        "room may overlap in any way, including one booking lying completely inside another, and the same row "
        "may occur twice.\n\n"
        "Two bookings of the same room are *linked* when %s. In terms of the columns: if A is the one of the "
        "two that starts first (either of them when they start on the same day), they are linked exactly when "
        "`%s`.\n\n"
        "A *busy block* of a room is a maximal set of its bookings that hang together: two bookings belong to the "
        "same block if they are linked directly or through a chain of other bookings of that room.\n\n"
        "Write ONE query that returns one row per busy block, with five columns:\n"
        "1. the room (`%s`);\n"
        "2. the block's first day (smallest `%s`);\n"
        "3. %s;\n"
        "4. the number of booking rows in the block;\n"
        "5. %s.\n\n"
        "%s The table may be empty.\n\n"
        "Example: rows (%s, %s, %s, %s) %s give %s.\n\n"
        % (schema, occupies, G, linked, formula, R, S, third, col5_text, ORDER_TEXT[order], R, S, E, G,
           ", ".join(repr(x) for x in ex).replace("None", "NULL"), ", ".join(repr(tuple(x)) for x in ex_rows))
    ) + H.FOOTER_SQL

    wrong = [
        {"label": "lag_previous_end", "why": "compares with the previous row's end only: breaks when a booking lies inside an earlier one",
         "text": q(reach=REACH_LAG)},
        {"label": "merges_too_little", "why": "link rule one day too strict: two bookings at exactly the allowed distance start separate blocks",
         "text": q(threshold=t - 1)},
        {"label": "merges_too_much", "why": "link rule one day too generous: two bookings one day beyond the allowed distance are merged",
         "text": q(threshold=t + 1)},
        {"label": "rooms_not_separated", "why": "blocks computed across rooms (no PARTITION BY room)", "text": q(part="")},
        {"label": "sort_order", "why": W_ORDER[order][1], "text": q(order_by=W_ORDER[order][0])},
    ]
    wrong[3:3] = [{"label": label, "why": why, "text": q(col=expr)} for label, why, expr in W_COL5[col5]]

    def told_apart(query):
        for s, w in fixtures:
            try:
                if H.sqlite_rows(query, s) != w:
                    return True
            except Exception:                # noqa: BLE001 - a query that does not run is told apart as well
                return True
        return False
    for x in wrong:
        assert x["text"] != ref and told_apart(x["text"]), x["label"]
    return {"title": "SQL: merge bookings into busy blocks per room", "group": "algorithmic", "category": "sql",
            "difficulty": 5,
            "measures": "interval merging in SQL (running maximum, not LAG), the stated link rule at its boundary, a stated count per block with NULL, per-room partitions",
            "prompt": prompt, "verify_type": "sqlite",
            "data": {"setup": setup, "expected": expected, "more_cases": more},
            "ref": ref, "wrong": wrong, "_rules": {"link_threshold": t, "column_5": col5, "both_end_days_count": bool(closed and col5 == "days"), "order": order}}
