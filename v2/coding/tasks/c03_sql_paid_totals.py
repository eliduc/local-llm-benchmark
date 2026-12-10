"""c03 - SQL sanity: LEFT JOIN aggregate with a filter in the right place, NULLs and empty tables.

What the seed decides (all of it is stated in the prompt):
  names             the two tables, the foreign key, the amount column, the status column, the
                    status value that counts, the nullable column that selects the reported rows;
  which rows        the first table's rows whose nullable column is NOT NULL, or those where it IS
                    NULL                                              (changes the result)
  a NULL amount     counted and summed as 0, or neither counted nor summed   (changes the count)
  the column order  (name, count, sum) or (name, sum, count)         (changes the result)
  the sort          by the count or by the sum, descending or ascending, ties by name ascending or
                    descending                                        (changes the row order)
The amounts of the prompt's example follow from these rules and names (not from the seed), so the
prompt is a function of the rule set: instances with the same prompt have the same rules, and
instances with other prompts have other rules. A query written for another instance (for example
the reference of the public set) names other tables or returns other rows; the last five wrong
answers below are the reference with ONE rule of another instance.
"""
import random

from lib import harness as H

PARENTS = [("customers", "customer"), ("clients", "client"), ("members", "member"), ("accounts", "account")]
CHILDREN = [("orders", "order"), ("invoices", "invoice"), ("payments", "payment"), ("bookings", "booking")]
AMOUNTS = ["amount_cents", "total_cents", "value_cents"]
STATUS_COLS = ["status", "state"]
COUNTED = ["paid", "settled", "cleared", "captured", "confirmed", "approved"]
OTHERS = ["pending", "refunded", "void", "disputed", "draft", "failed"]
# the nullable column of the first table: (name, values it takes when it is not NULL)
KEEP_NOT_NULL = [("region", ["north", "south", "east", "west"]), ("segment", ["retail", "trade", "public", "partner"])]
KEEP_NULL = [("closed_on", ["2024-03-31", "2024-11-02", "2025-01-15", "2025-06-30"]),
             ("blocked_on", ["2024-02-29", "2024-09-17", "2025-04-01", "2025-08-08"])]
NAMES = ["Abbot", "Brandt", "Castell", "Dunmore", "Ebner", "Farrow", "Galvez", "Hoyle", "Ibsen", "Jarvis",
         "Kessler", "Lindqvist", "Moreau", "Nakata", "Okafor", "Pruitt", "Quist", "Rosales", "Sato", "Thorne"]


def an(word):
    return ("an " if word[0] in "aeiou" else "a ") + word


def query(P, join="LEFT JOIN", status_in_where=False, like=False, coalesce=True, count_wrong=False,
          keep=True, tiebreak=True, swap_cols=False, flip_dir=False, other_key=False, flip_tie=False):
    """The reference query of the instance `P`; every keyword plants ONE mistake."""
    amt = "o." + P["amt"]
    conds = ["o.%s %s '%s'" % (P["st_col"], "LIKE" if like else "=", P["status"])]
    if not P["null_zero"] and not count_wrong:
        conds.append(amt + " IS NOT NULL")
    on = "o.%s = c.id" % P["fk"]
    where = ["c.%s IS %sNULL" % (P["flag"], "" if P["keep_null"] else "NOT ")] if keep else []
    if status_in_where:
        where += conds
    else:
        on += " AND " + " AND ".join(conds)
    count = "COUNT(%s) AS n_rows" % (amt if P["null_zero"] and count_wrong else "o.id")
    total = ("COALESCE(SUM(%s), 0)" if coalesce else "SUM(%s)") % amt + " AS total"
    cols = [count, total] if P["count_first"] != swap_cols else [total, count]
    key = "total" if (P["sort_by"] == "sum") != other_key else "n_rows"
    order = "%s %s" % (key, "DESC" if P["desc"] != flip_dir else "ASC")
    if tiebreak:
        order += ", c.name %s" % ("DESC" if P["name_desc"] != flip_tie else "ASC")
    return ("SELECT c.name,\n       %s,\n       %s\nFROM %s c\n%s %s o ON %s\n%sGROUP BY c.id, c.name\nORDER BY %s;\n"
            % (cols[0], cols[1], P["parent"], join, P["child"], on,
               "WHERE %s\n" % " AND ".join(where) if where else "", order))


def oracle(P, parents, children, tie="name"):
    """The expected rows, computed without SQL. `tie` other than "name" orders equal rows by id
    (ascending or descending): what a query WITHOUT the tie-break returns, used to make sure that
    the main fixture tells such a query apart whichever way the engine leaves the ties."""
    rows = []
    for pid, name, flag in parents:
        if (flag is None) != P["keep_null"]:
            continue
        hit = [c for c in children if c[1] == pid and c[3] == P["status"] and (P["null_zero"] or c[2] is not None)]
        rows.append((pid, name, len(hit), sum(c[2] or 0 for c in hit)))
    if tie == "name":
        rows.sort(key=lambda r: r[1], reverse=P["name_desc"])
    else:
        rows.sort(key=lambda r: r[0], reverse=(tie == "id_desc"))
    rows.sort(key=lambda r: r[3] if P["sort_by"] == "sum" else r[2], reverse=P["desc"])      # stable
    return [[r[1], r[2], r[3]] if P["count_first"] else [r[1], r[3], r[2]] for r in rows]


def build(rng):
    # ---- the seeded rules and names; every one of them is stated in the prompt ----------------
    parent, p1 = rng.choice(PARENTS)
    child, c1 = rng.choice(CHILDREN)
    keep_null = rng.random() < 0.5
    flag, flag_values = rng.choice(KEEP_NULL if keep_null else KEEP_NOT_NULL)
    status = rng.choice(COUNTED)
    others = rng.sample(OTHERS, 4)
    P = {"parent": parent, "child": child, "fk": p1 + "_id", "amt": rng.choice(AMOUNTS),
         "st_col": rng.choice(STATUS_COLS), "status": status, "flag": flag, "keep_null": keep_null,
         "null_zero": rng.random() < 0.5,            # a NULL amount: counted and summed as 0 / left out
         "count_first": rng.random() < 0.5,          # column order: (name, count, sum) / (name, sum, count)
         "sort_by": rng.choice(["sum", "count"]), "desc": rng.random() < 0.5, "name_desc": rng.random() < 0.5}
    # The amounts and the other status of the prompt's example come from the RULES and names, not
    # from the seed: the prompt is a function of the rule set, so two instances with the same rules
    # have the same prompt - and the generator, which never lets an instance keep the public prompt,
    # never lets one keep the public rules either (its reference would be a correct answer to it).
    ex_rng = random.Random("c03 example: %r" % (sorted(P.items()),))
    ex_amounts = [ex_rng.randrange(2, 10) * 100 for _ in range(5)] + [ex_rng.randrange(1, 10) * 50]
    ex_other = ex_rng.choice(OTHERS)
    schema = ("CREATE TABLE %s (id INTEGER PRIMARY KEY, name TEXT NOT NULL, %s TEXT);\n"
              "CREATE TABLE %s (id INTEGER PRIMARY KEY, %s INTEGER NOT NULL, %s INTEGER, %s TEXT NOT NULL);\n"
              % (parent, flag, child, P["fk"], P["amt"], P["st_col"]))
    ref = query(P)

    def kept():                                     # a value of the nullable column of a row that is reported
        return None if keep_null else rng.choice(flag_values)

    def dropped():
        return rng.choice(flag_values) if keep_null else None

    def fixture(parents, children):
        setup = schema + H.sql_inserts(parent, parents) + H.sql_inserts(child, children)
        want = oracle(P, parents, children)
        got = H.sqlite_rows(ref, setup)
        assert got == want, (got, want)
        return setup, want

    def designed():
        a = rng.randrange(1200, 9000)
        o = []
        o += [(1, a, status), (1, a + 350, status), (1, 900, others[0])]            # ordinary
        o += [(2, 7000, status)]                                                     # a row that is not reported
        o += [(3, 2 * a + 350, status)]                                              # ties row 1 on the sum
        o += [(4, None, status), (4, None, status)]                                  # only NULL amounts
        o += [(5, 4000, others[1]), (5, 100, others[2])]                             # nothing with the status
        o += [(5, 650, status.upper()), (9, 77, status.capitalize())]                # another letter case is another status
        o += [(6, None, status)]
        o += [(7, None, status), (7, a - 100, status), (7, 60, others[0])]           # NULL amount among others
        o += [(9, 15, status), (9, 5, status), (9, 7, status)]                       # the most rows, a small sum:
        #                                           first by the count, nowhere near first by the sum. 8 has no rows at all
        rng.shuffle(o)
        rows = [(i + 1,) + r for i, r in enumerate(o)]
        flags = [dropped() if i in (2, 6) else kept() for i in range(1, 10)]
        n = rng.sample(NAMES, 9)
        for _ in range(200):
            # equal rows must come out wrong both in id order and in reverse id order, so that a
            # query without the tie-break fails whichever way the engine leaves them
            par = [(i + 1, n[i], flags[i]) for i in range(9)]
            want = oracle(P, par, rows)
            if want != oracle(P, par, rows, "id_asc") and want != oracle(P, par, rows, "id_desc"):
                return par, rows
            rng.shuffle(n)
        raise AssertionError("no arrangement of the names separates a query without the tie-break")

    def random_fixture(n_par, n_ch):
        n = rng.sample(NAMES, n_par)
        par = [(i + 1, n[i], rng.choice([kept, kept, dropped])()) for i in range(n_par)]
        ch = [(i + 1, rng.randint(1, n_par), rng.choice([None, 500, 500, 1250, 2000, rng.randrange(100, 9999)]),
               rng.choice([status, status, status] + others + [status.upper()])) for i in range(n_ch)]
        return par, ch

    par, ch = designed()
    setup, expected = fixture(par, ch)
    cnt, tot = (1, 2) if P["count_first"] else (2, 1)
    assert any(r[cnt] == 0 for r in expected) and any(r[tot] == 0 for r in expected) and len(expected) == 7
    assert P["null_zero"] == any(r[cnt] > 0 and r[tot] == 0 for r in expected)
    more = []
    p2, _ = random_fixture(5, 0)
    for ps, cs in ((p2, []), ([], []), random_fixture(8, 30), random_fixture(6, 14),
                   ([(1, NAMES[3], kept()), (2, NAMES[1], kept())], [(1, 2, 300, others[0]), (2, 1, None, others[1])])):
        s, w = fixture(ps, cs)
        more.append({"setup": s, "expected": w})

    # ---- the prompt ---------------------------------------------------------------------------
    k0, k1 = (flag_values[0], flag_values[2]) if not keep_null else (None, None)
    d0 = flag_values[1] if keep_null else None
    ex_p = [(1, "Ames", k0), (2, "Birk", d0), (3, "Cole", k1), (4, "Dorn", k0)]
    x = ex_amounts
    ex_c = [(1, 1, x[0], status), (2, 1, None, status), (3, 3, x[1], ex_other), (4, 2, x[2], status),
            (5, 4, x[3], status), (6, 4, x[4], status), (7, 3, x[5], status.upper())]
    ex_rows = oracle(P, ex_p, ex_c)
    assert H.sqlite_rows(ref, schema + H.sql_inserts(parent, ex_p) + H.sql_inserts(child, ex_c)) == ex_rows
    which = "that %s's %s whose `%s` is exactly '%s'" % (p1, child, P["st_col"], status)
    if not P["null_zero"]:
        which += " and whose `%s` is not NULL" % P["amt"]
    if P["count_first"]:
        col2, col3 = "the number of " + which, "the sum of `%s` over those same %s" % (P["amt"], child)
    else:
        col2, col3 = "the sum of `%s` over %s" % (P["amt"], which), "the number of those same %s" % child
    if P["null_zero"]:
        null_note = ("A NULL `%s` does not exclude %s: such %s is counted like any other, and it adds 0 to the sum."
                     % (P["amt"], an(c1), an(c1)))
    else:
        null_note = ("%s whose `%s` is NULL is left out of both columns: it is neither counted nor summed."
                     % (an(c1).capitalize(), P["amt"]))
    sort_col = (2 if P["count_first"] else 3) if P["sort_by"] == "count" else (3 if P["count_first"] else 2)
    prompt = (
        "SQLite database with two tables:\n\n```sql\n%s```\n\n"
        "`%s.%s` may be NULL. `%s.%s` may be NULL (%s whose amount is not known yet). The names in `%s` are "
        "unique. Either table may be empty.\n\n"
        "Write ONE query that returns one row for every %s whose `%s` %s, with three columns:\n"
        "1. the %s's name;\n"
        "2. %s;\n"
        "3. %s.\n\n"
        "The `%s` is compared exactly as it is written: '%s' in another letter case is a different value. %s "
        "%s with no such %s still appears, with 0 and 0 (never NULL).\n\n"
        "Sort by column %d (the %s), %s; rows that are equal there are ordered by name, %s.\n\n"
        "Example: with %s (id, name, %s) %s and %s (id, %s, %s, %s) %s the result is %s.\n\n"
        % (schema, parent, flag, child, P["amt"], an(c1), parent,
           p1, flag, "is NULL" if keep_null else "is not NULL", p1, col2, col3,
           P["st_col"], status, null_note, an(p1).capitalize(), child,
           sort_col, "number" if P["sort_by"] == "count" else "sum",
           "largest first" if P["desc"] else "smallest first",
           "descending (Z before A)" if P["name_desc"] else "ascending (A before Z)",
           parent, flag, ", ".join(repr(r) for r in ex_p).replace("None", "NULL"),
           child, P["fk"], P["amt"], P["st_col"], ", ".join(repr(r) for r in ex_c).replace("None", "NULL"),
           ", ".join(repr(tuple(r)) for r in ex_rows))
    ) + H.FOOTER_SQL

    def w(label, why, **mistake):
        return {"label": label, "why": why, "text": query(P, **mistake)}
    wrong = [
        w("inner_join", "INNER JOIN drops the rows without a matching %s" % c1, join="JOIN"),
        w("filter_in_where", "the status filter in WHERE turns the LEFT JOIN into an inner join", status_in_where=True),
        w("no_coalesce", "SUM over no rows / only NULLs returns NULL instead of 0", coalesce=False),
        w("count_amount", ("COUNT(%s) skips the rows with a NULL amount, which this instance counts" % P["amt"])
          if P["null_zero"] else "the rows with a NULL amount are counted, which this instance leaves out",
          count_wrong=True),
        w("excluded_rows_kept", "the rule that selects the reported rows by `%s` is not applied" % flag, keep=False),
        w("no_tiebreak", "no secondary sort by name", tiebreak=False),
        w("status_case_insensitive", "status compared with LIKE (case-insensitive in SQLite): rows in another letter case are counted",
          like=True),
        # the reference with ONE rule of another instance of this task
        w("columns_swapped", "the count and the sum in the column order of other instances of this task", swap_cols=True),
        w("sort_other_direction", "the first sort key in the opposite direction", flip_dir=True),
        w("sort_other_column", "sorted by the %s instead of the %s" % (("count", "sum") if P["sort_by"] == "sum" else ("sum", "count")),
          other_key=True),
        w("tiebreak_other_direction", "equal rows ordered by name %s, this instance orders them %s"
          % (("ascending", "descending") if P["name_desc"] else ("descending", "ascending")), flip_tie=True),
        {"label": "selects_other_rows", "why": "reports the rows whose `%s` is %sNULL - the opposite selection"
                                               % (flag, "NOT " if keep_null else ""),
         "text": query(dict(P, keep_null=not keep_null))},
    ]
    fixtures = [(setup, expected)] + [(m["setup"], m["expected"]) for m in more]

    def caught(q, cases):
        for s, want in cases:
            try:
                if H.sqlite_rows(q, s) != want:
                    return True
            except Exception:
                return True
        return False
    for bad in wrong:                         # on every seed: the MAIN fixture alone catches each of them
        assert caught(bad["text"], fixtures[:1]), bad["label"]
    return {"title": "SQL: per-owner count and sum with NULLs and owners without rows", "group": "algorithmic",
            "category": "sql", "difficulty": 2,
            "measures": "outer join with the filter in the ON clause, COUNT vs SUM over NULL, empty tables, tie order",
            "prompt": prompt, "verify_type": "sqlite",
            "data": {"setup": setup, "expected": expected, "more_cases": more},
            "ref": ref, "wrong": wrong, "_rules": {k: P[k] for k in ("keep_null", "null_zero", "count_first", "sort_by", "desc", "name_desc")}}
