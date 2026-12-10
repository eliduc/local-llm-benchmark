"""c16 - SQL: recursive bill-of-materials rollup over a DAG (multiplicities along every path).

What the seed decides - every item reaches the prompt, and all but the names change what a correct
query has to do:
  names      both tables and their five columns
  NULL cost  a leaf without a cost contributes 0, or is costed at a default price per unit
  count      the leaf units / the number of different leaves / the number of paths to a leaf
  columns    the total cost before the count, or the count before the total cost
  order      total cost descending or ascending, ties by part ascending or descending
  example    two small assemblies with seeded quantities and one seeded price

build() asserts for every seed that each wrong answer below is told apart by at least one fixture.
"""
from lib import harness as H

SCHEMA = """CREATE TABLE <<PT>> (<<PC>> TEXT PRIMARY KEY, <<CC>> INTEGER);
CREATE TABLE <<BT>> (<<P>> TEXT NOT NULL, <<C>> TEXT NOT NULL, <<Q>> INTEGER NOT NULL, PRIMARY KEY (<<P>>, <<C>>));
"""

WALK = """WITH RECURSIVE walk(root, part, mult) AS (
  SELECT DISTINCT b.<<P>>, b.<<P>>, <<START>>
  FROM <<BT>> b
<<TOPS>>  <<UNION>>
  SELECT w.root, b.<<C>>, w.mult <<STEP>> b.<<Q>>
  FROM walk w JOIN <<BT>> b ON b.<<P>> = w.part
)
"""
TOPS = "  WHERE b.<<P>> NOT IN (SELECT <<C>> FROM <<BT>>)\n"

REF = WALK + """SELECT w.root,
       <<COLS>>
FROM walk w
LEFT JOIN <<PT>> p ON p.<<PC>> = w.part
WHERE w.part NOT IN (SELECT <<P>> FROM <<BT>>)
GROUP BY w.root
ORDER BY total_cost <<DIR1>>, w.root <<DIR2>>;
"""

# no recursion: only the first level
W_DIRECT = """SELECT b.<<P>>, <<COLS>>
FROM <<BT>> b LEFT JOIN <<PT>> p ON p.<<PC>> = b.<<C>>
WHERE b.<<P>> NOT IN (SELECT <<C>> FROM <<BT>>)
GROUP BY b.<<P>>
ORDER BY total_cost <<DIR1>>, b.<<P>> <<DIR2>>;
"""

# adds the cost of every node on the way, not only of the leaves
W_ALL_NODES = WALK + """SELECT w.root, <<COLS>>
FROM walk w LEFT JOIN <<PT>> p ON p.<<PC>> = w.part
GROUP BY w.root
ORDER BY total_cost <<DIR1>>, w.root <<DIR2>>;
"""

COLS = {True: "<<TOTAL>> AS total_cost,\n       <<COUNT>> AS leaf_count", False: "<<COUNT>> AS leaf_count,\n       <<TOTAL>> AS total_cost"}
LEAF = "w.part NOT IN (SELECT <<P>> FROM <<BT>>)"
# the count: (in the reference, in the answer without recursion, in the answer that keeps every node)
COUNT = {
    "units": ("SUM(w.mult)", "SUM(b.<<Q>>)", "SUM(CASE WHEN %s THEN w.mult ELSE 0 END)" % LEAF),
    "kinds": ("COUNT(DISTINCT w.part)", "COUNT(DISTINCT b.<<C>>)", "COUNT(DISTINCT CASE WHEN %s THEN w.part END)" % LEAF),
    "paths": ("COUNT(*)", "COUNT(*)", "SUM(CASE WHEN %s THEN 1 ELSE 0 END)" % LEAF),
}
COUNT_TEXT = {
    "units": "its total number of leaf units: the sum of `m` over all its leaf contributions",
    "kinds": "the number of DIFFERENT leaves it contains: every leaf counts once, however many paths lead to it and "
             "whatever the quantities are",
    "paths": "its number of leaf contributions, that is the number of different paths from it down to a leaf (the "
             "quantities do not matter for this column)",
}
# the count a wrong answer reports instead: (label, why, expression)
W_COUNT = {
    "units": ("leaf_rows_not_units", "counts the leaf contributions instead of adding up their units", "COUNT(*)"),
    "kinds": ("leaves_not_distinct", "counts a leaf once per path instead of once", "COUNT(w.part)"),
    "paths": ("paths_as_distinct_leaves", "counts the different leaves instead of the paths", "COUNT(DISTINCT w.part)"),
}

PART_TABLES = ["parts", "items", "stock", "catalog"]
PART_COLS = ["part", "code", "sku", "part_no"]
COST_COLS = ["unit_cost", "cost", "price", "unit_price"]
BOM_TABLES = ["bom", "structure", "uses", "recipe"]
BOM_COLS = [("parent", "child", "qty"), ("assembly", "component", "quantity"), ("whole", "piece", "pieces"),
            ("product", "input", "amount")]
WORDS = ["axle", "bolt", "cam", "disc", "edge", "fork", "gear", "hub", "idler", "jack", "knob", "lever", "mount", "nut",
         "pin", "quill", "rod", "shaft", "tube", "union", "valve", "washer", "yoke", "zip"]


def oracle(parts, bom, default, count, cost_first, dir1, dir2):
    """The expected result, straight from the definitions (no SQL): every path is walked."""
    cost = dict(parts)
    children = {}
    for p, c, q in bom:
        children.setdefault(p, []).append((c, q))
    tops = set(children) - {c for _, c, _ in bom}

    def leaves(node, mult):
        if node not in children:
            return [(node, mult)]
        return [x for c, q in children[node] for x in leaves(c, mult * q)]
    rows = []
    for t in tops:
        found = leaves(t, 1)
        total = sum(m * (default if cost.get(leaf) is None else cost[leaf]) for leaf, m in found)
        number = {"units": sum(m for _, m in found), "kinds": len({leaf for leaf, _ in found}), "paths": len(found)}[count]
        rows.append((t, total, number))
    rows.sort(key=lambda r: r[0], reverse=dir2 == "DESC")
    rows.sort(key=lambda r: r[1], reverse=dir1 == "DESC")           # stable: ties keep the order by part
    return [[t, total, number] if cost_first else [t, number, total] for t, total, number in rows]


def build(rng):
    PT, PC, CC, BT = rng.choice(PART_TABLES), rng.choice(PART_COLS), rng.choice(COST_COLS), rng.choice(BOM_TABLES)
    P, C, Q = rng.choice(BOM_COLS)
    default = rng.choice([0, 0, 1, 2, 5, 10])
    count = rng.choice(sorted(COUNT))
    cost_first = rng.random() < 0.5
    dir1, dir2 = rng.choice([("DESC", "ASC"), ("ASC", "ASC"), ("DESC", "DESC"), ("ASC", "DESC")])
    flip = {"ASC": "DESC", "DESC": "ASC"}
    total_zero = "COALESCE(SUM(%%s * p.%s), 0)" % CC                # NULL costs add nothing, never a NULL total
    total_default = "SUM(%%s * COALESCE(p.%s, %d))" % (CC, default)
    total = total_default if default else total_zero

    def q(template, which=0, total_=None, number=None, d1=dir1, d2=dir2, union="UNION ALL", start="1", step="*", tops=TOPS,
          cost_first_=cost_first):
        text = template
        mult = "b.%s" % Q if which == 1 else "w.mult"
        for name, value in (("COLS", COLS[cost_first_]), ("TOPS", tops), ("TOTAL", (total_ or total) % mult),
                            ("COUNT", number or COUNT[count][which])):
            text = text.replace("<<%s>>" % name, value)             # these hold placeholders themselves
        return H.fill(text, UNION=union, START=start, STEP=step, DIR1=d1, DIR2=d2, PT=PT, PC=PC, CC=CC, BT=BT, P=P, C=C, Q=Q)

    schema = H.fill(SCHEMA, PT=PT, PC=PC, CC=CC, BT=BT, P=P, C=C, Q=Q)
    ref = q(REF)
    fixtures = []

    def fixture(parts, bom):
        setup = schema + H.sql_inserts(PT, parts) + H.sql_inserts(BT, bom)
        want = oracle(parts, bom, default, count, cost_first, dir1, dir2)
        got = H.sqlite_rows(ref, setup)
        assert got == want, (got, want)
        fixtures.append((setup, want))
        return setup, want

    w = rng.sample(WORDS, 16)
    T1, T2, T3, T4, A, B, C_, D = ["%s_kit" % x for x in w[:4]] + ["%s_asm" % x for x in w[4:8]]
    L1, L2, L3, L4, L5, L6, SOLO, UNUSED = w[8:16]
    c1, c2, c3 = rng.randrange(5, 90), rng.randrange(5, 90), rng.randrange(100, 400)
    parts = [(T1, None), (T2, None), (T3, None), (T4, None), (A, None), (B, 5000), (C_, None), (D, None),
             (L1, c1), (L2, c2), (L3, c3), (L4, None), (L5, None), (L6, 7), (SOLO, 999), (UNUSED, None)]
    bom = [
        (T1, A, 2), (T1, B, 3), (T1, L1, 1),
        (A, D, 3), (B, D, 2),            # T1 reaches D by two paths with the SAME product (2*3 = 3*2)
        (A, L2, 3), (B, L2, 2),          # ... and L2 too
        (D, L3, 2), (D, L4, 5),          # L4 has no cost of its own
        (T2, B, 1), (T2, C_, 4), (C_, L1, 2), (C_, L6, 1), (C_, D, 1),
        (T3, L4, 2), (T3, L5, 9),        # all leaves without a cost: 11 units at the default price (total 0, not NULL, without one)
        (T4, L5, 11),                    # ties T3 on the total, whatever the default price: the part decides
    ]
    rng.shuffle(parts)
    rng.shuffle(bom)
    setup, expected = fixture(parts, bom)
    totals = {r[0]: r[1 if cost_first else 2] for r in expected}
    assert len(expected) == 4 and totals[T3] == totals[T4] == 11 * default

    def random_fixture(n_top, n_mid, n_leaf):
        names = rng.sample(WORDS, n_top + n_mid + n_leaf)
        tops, mids, leaves = names[:n_top], names[n_top:n_top + n_mid], names[n_top + n_mid:]
        edges = {}
        for i, m in enumerate(mids):                     # a mid part uses later mids and leaves
            for c in rng.sample(mids[i + 1:] + leaves, min(len(mids[i + 1:] + leaves), rng.randint(1, 3))):
                edges[(m, c)] = rng.randint(1, 4)
        for t in tops:
            for c in rng.sample(mids + leaves, rng.randint(1, 3)):
                edges[(t, c)] = rng.randint(1, 4)
        used = {c for _, c in edges}
        for m in mids:                                   # every mid is used by something above it
            if m not in used:
                edges[(rng.choice(tops), m)] = rng.randint(1, 3)
        ps = [(n, None if n in tops else rng.choice([None, rng.randrange(1, 60)]) if n in leaves
               else rng.choice([None, None, 1234])) for n in names]
        return ps, [(p, c, q_) for (p, c), q_ in edges.items()]

    more = []
    for ps, bm in (([(L1, 5), (L2, None)], []), ([], []), random_fixture(2, 3, 4), random_fixture(3, 4, 5),
                   ([(T1, None), (L1, None)], [(T1, L1, 3)]), random_fixture(1, 5, 3)):
        s, wnt = fixture(ps, bm)
        more.append({"setup": s, "expected": wnt})

    frame, spokes = rng.choice([700, 800, 900, 1200]), rng.choice([24, 28, 32, 36])
    ex_parts = [("bike", None), ("cart", None), ("wheel", None), ("frame", frame), ("spoke", 2), ("rim", None)]
    ex_bom = [("bike", "wheel", 2), ("bike", "frame", 1), ("bike", "spoke", 4), ("cart", "wheel", 4),
              ("wheel", "spoke", spokes), ("wheel", "rim", 1)]
    ex_rows = oracle(ex_parts, ex_bom, default, count, cost_first, dir1, dir2)
    assert H.sqlite_rows(ref, schema + H.sql_inserts(PT, ex_parts) + H.sql_inserts(BT, ex_bom)) == ex_rows
    if default:
        null_rule = ("A leaf whose `%s` is NULL is costed at the default price of %d per unit, so it contributes "
                     "`m * %d`. Only leaves count: a `%s` stored on a part that itself contains other parts is ignored"
                     % (CC, default, default, CC))
    else:
        null_rule = ("A leaf whose `%s` is NULL contributes cost 0. Only leaves count: a `%s` stored on a part that "
                     "itself contains other parts is ignored. The total is 0, never NULL, when no leaf has a cost" % (CC, CC))
    cost_text = "its total cost: the sum over all its leaf contributions of `m * %s` of the leaf. %s" % (CC, null_rule)
    second, third = (cost_text, COUNT_TEXT[count]) if cost_first else (COUNT_TEXT[count], cost_text)
    word = {"ASC": "ascending", "DESC": "descending"}
    prompt = (
        "SQLite database with two tables describing a bill of materials:\n\n```sql\n%s```\n\n"
        "A `%s` row says that one unit of `%s` contains `%s` units of `%s`; `%s` is at least 1. The structure has no "
        "cycles, but it is not a tree: a part can be contained in several other parts, and the same part can "
        "be reached from an assembly through several different paths. Every part named in `%s` has a "
        "row in `%s`.\n\n"
        "Definitions:\n"
        "- A *leaf* is a part that never appears as `%s` in `%s`.\n"
        "- A *top-level assembly* is a part that appears as `%s` in `%s` and never as `%s`.\n"
        "- For a top-level assembly, every path from it down to a leaf contributes `m` units of that "
        "leaf, where `m` is the PRODUCT of the `%s` values along the path. Contributions of different "
        "paths add up, also when two paths end at the same leaf with the same `m`.\n\n"
        "Write ONE query that returns one row per top-level assembly, with three columns in this order:\n"
        "1. the assembly's `%s`;\n"
        "2. %s;\n"
        "3. %s.\n\n"
        "Sort by total cost %s, then by `%s` %s. Parts that are in `%s` but not in "
        "`%s` are not assemblies and do not appear. `%s` may be empty.\n\n"
        "Example: %s (%s, %s) %s and %s (%s, %s, %s) %s give %s.\n\n"
        % (schema, BT, P, Q, C, Q, BT, PT, P, BT, P, BT, C, Q, PC, second, third,
           word[dir1], PC, word[dir2], PT, BT, BT,
           PT, PC, CC, ", ".join(repr(p) for p in ex_parts).replace("None", "NULL"),
           BT, P, C, Q, ", ".join(repr(b) for b in ex_bom), ", ".join(repr(tuple(r)) for r in ex_rows))
    ) + H.FOOTER_SQL

    no_default = "SUM(%%s * p.%s)" % CC
    wrong = [
        {"label": "union_dedup", "why": "UNION instead of UNION ALL: equal rows from different paths collapse",
         "text": q(REF, union="UNION")},
        {"label": "direct_children_only", "why": "no recursion: only the first level is costed", "text": q(W_DIRECT, which=1)},
        {"label": "adds_quantities", "why": "quantities along a path are added instead of multiplied",
         "text": q(REF, start="0", step="+")},
        {"label": "costs_every_node", "why": "adds the cost of intermediate assemblies, not only of leaves",
         "text": q(W_ALL_NODES, which=2)},
        {"label": "null_total", "why": "no rule for a NULL cost at all: SUM over the stored costs only (NULL when there is none)",
         "text": q(REF, total_=no_default)},
        {"label": "all_parents", "why": "reports sub-assemblies as well as top-level assemblies", "text": q(REF, tops="")},
        {"label": "tie_order", "why": "equal totals sorted by part %s" % word[flip[dir2]], "text": q(REF, d2=flip[dir2])},
        {"label": "cost_order", "why": "sorted by total cost %s" % word[flip[dir1]], "text": q(REF, d1=flip[dir1])},
        {"label": W_COUNT[count][0], "why": "column %d %s" % (3 if cost_first else 2, W_COUNT[count][1]),
         "text": q(REF, number=W_COUNT[count][2])},
        {"label": "columns_swapped", "why": "columns 2 and 3 in the other order", "text": q(REF, cost_first_=not cost_first)},
    ]
    if default:
        wrong.append({"label": "null_cost_as_zero", "why": "a leaf without a cost contributes 0 instead of the default price %d" % default,
                      "text": q(REF, total_=total_zero)})

    def told_apart(query):
        for s, wnt in fixtures:
            try:
                if H.sqlite_rows(query, s) != wnt:
                    return True
            except Exception:                # noqa: BLE001 - a query that does not run is told apart as well
                return True
        return False
    for x in wrong:
        assert x["text"] != ref and told_apart(x["text"]), x["label"]
    return {"title": "SQL: bill-of-materials rollup over a DAG", "group": "algorithmic", "category": "sql",
            "difficulty": 4,
            "measures": "recursive CTE with path products, UNION ALL vs UNION on a DAG, leaf-only costing, the stated rule for a NULL cost, a stated count, column order and row order",
            "prompt": prompt, "verify_type": "sqlite",
            "data": {"setup": setup, "expected": expected, "more_cases": more},
            "ref": ref, "wrong": wrong, "_rules": {"default_price": default, "count": count, "cost_first": cost_first, "cost_order": dir1, "tie_order": dir2}}
