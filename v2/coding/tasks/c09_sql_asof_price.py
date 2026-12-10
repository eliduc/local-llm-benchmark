"""c09 - SQL: as-of join (the price in effect on the date of a sale), a NULL price, a rollup by period.

What the seed decides (all of it is stated in the prompt):
  names             one of four subject areas (prices/sales, rates/bookings, tariffs/deliveries,
                    fees/rentals) with its table and column names; the name of the date column of
                    the price table;
  the date boundary a price row applies from its date on (that day included), or from the day
                    after its date                                     (changes the result)
  a NULL price      a value: the item has no price from then on - or a placeholder row that is
                    ignored, so the price before it stays in effect    (changes the result)
  the period        one row per calendar month or per calendar year    (changes the result)
  column 3          the summed quantity of the unpriced rows, or their number   (changes the result)
  the column order  (period, revenue, unpriced) or (period, unpriced, revenue)
  the sort          earliest period first or latest period first
  the years and the numbers of the hidden fixtures.
The year and the numbers of the prompt's example follow from these rules and names (not from the
seed), so the prompt is a function of the rule set: instances with the same prompt have the same
rules, and instances with other prompts have other rules. A query written for another instance
(for example the reference of the public set) names other tables or returns other rows; the last
six wrong answers below are the reference with ONE rule of another instance.
"""
import random

from lib import harness as H

DOMAINS = [
    {"p_table": "prices", "s_table": "sales", "key": "product_id", "value": "price_cents", "date": "sold_on",
     "qty": "qty", "thing": "product", "price": "price", "event": "sale", "events": "sales"},
    {"p_table": "rates", "s_table": "bookings", "key": "room_id", "value": "rate_cents", "date": "booked_on",
     "qty": "nights", "thing": "room", "price": "rate", "event": "booking", "events": "bookings"},
    {"p_table": "tariffs", "s_table": "deliveries", "key": "meter_id", "value": "tariff_cents", "date": "delivered_on",
     "qty": "units", "thing": "meter", "price": "tariff", "event": "delivery", "events": "deliveries"},
    {"p_table": "fees", "s_table": "rentals", "key": "tool_id", "value": "fee_cents", "date": "rented_on",
     "qty": "days", "thing": "tool", "price": "fee", "event": "rental", "events": "rentals"},
]
FROM_INCLUSIVE = ["valid_from", "starts_on"]          # the row applies from that day on
FROM_EXCLUSIVE = ["changed_on", "announced_on"]       # the row applies from the day after
YEARS = [2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025]


def query(P, cmp=None, null_ignored=None, latest=False, max_price=False, inner=False, coalesce_revenue=True,
          measure=None, swap_cols=False, flip_sort=False, grain=None):
    """The reference query of the instance `P`; every keyword plants ONE mistake."""
    cmp = cmp or ("<=" if P["inclusive"] else "<")
    ignored = P["null_ignored"] if null_ignored is None else null_ignored
    period = "substr(s.%s, 1, %d)" % (P["date"], 7 if (grain or P["grain"]) == "month" else 4)
    order = "period" + (" DESC" if P["newest_first"] != flip_sort else "")
    cond = lambda p: ("%s.%s = s.%s" % (p, P["key"], P["key"])
                      + ("" if latest else " AND %s.%s %s s.%s" % (p, P["from"], cmp, P["date"]))
                      + (" AND %s.%s IS NOT NULL" % (p, P["value"]) if ignored else ""))
    if inner:
        cols = ["COALESCE(SUM(s.%s * p.%s), 0)" % (P["qty"], P["value"]), "0"]
        if P["unpriced_first"]:
            cols.reverse()
        return ("SELECT %s AS period, %s, %s\nFROM %s s\nJOIN %s p ON p.%s = s.%s\n"
                " AND p.%s = (SELECT MAX(p2.%s) FROM %s p2\n                      WHERE %s)\n"
                "GROUP BY period ORDER BY %s;\n"
                % (period, cols[0], cols[1], P["s_table"], P["p_table"], P["key"], P["key"],
                   P["from"], P["from"], P["p_table"], cond("p2"), order))
    if max_price:
        lookup = "(SELECT MAX(p.%s) FROM %s p\n           WHERE %s)" % (P["value"], P["p_table"], cond("p"))
    else:
        lookup = ("(SELECT p.%s FROM %s p\n           WHERE %s\n           ORDER BY p.%s DESC LIMIT 1)"
                  % (P["value"], P["p_table"], cond("p"), P["from"]))
    revenue = "SUM(CASE WHEN price IS NOT NULL THEN amount * price END)"
    if coalesce_revenue:
        revenue = "COALESCE(%s, 0)" % revenue
    if (measure or P["measure"]) == "qty":
        unpriced = "COALESCE(SUM(CASE WHEN price IS NULL THEN amount END), 0)"
    else:
        unpriced = "COUNT(CASE WHEN price IS NULL THEN 1 END)"
    cols = [revenue + " AS revenue_cents", unpriced + " AS unpriced"]
    if P["unpriced_first"] != swap_cols:
        cols.reverse()
    return ("WITH priced AS (\n  SELECT %s AS period, s.%s AS amount,\n         %s AS price\n  FROM %s s\n)\n"
            "SELECT period,\n       %s,\n       %s\nFROM priced\nGROUP BY period\nORDER BY %s;\n"
            % (period, P["qty"], lookup, P["s_table"], cols[0], cols[1], order))


def oracle(P, prices, sales):
    """The expected rows, computed without SQL."""
    groups = {}
    for _id, key, day, qty in sales:
        rows = [p for p in prices if p[0] == key and (p[1] <= day if P["inclusive"] else p[1] < day)
                and not (P["null_ignored"] and p[2] is None)]
        price = max(rows, key=lambda p: p[1])[2] if rows else None
        g = groups.setdefault(day[:7 if P["grain"] == "month" else 4], [0, 0])
        if price is None:
            g[1] += qty if P["measure"] == "qty" else 1
        else:
            g[0] += qty * price
    out = [[k, v[0], v[1]] for k, v in sorted(groups.items(), reverse=P["newest_first"])]
    return [[k, u, r] for k, r, u in out] if P["unpriced_first"] else out


def build(rng):
    # ---- the seeded rules and names; every one of them is stated in the prompt ----------------
    P = dict(rng.choice(DOMAINS))
    P["inclusive"] = rng.random() < 0.5              # a row applies from its date on / from the day after
    P["from"] = rng.choice(FROM_INCLUSIVE if P["inclusive"] else FROM_EXCLUSIVE)
    P["null_ignored"] = rng.random() < 0.5           # a NULL price row is skipped / is "no price"
    P["grain"] = rng.choice(["month", "year"])
    P["measure"] = rng.choice(["qty", "count"])      # column 3: summed quantity / number of rows
    P["unpriced_first"] = rng.random() < 0.5         # column order
    P["newest_first"] = rng.random() < 0.5           # sort direction
    year = rng.choice(YEARS)                         # the first year of the hidden fixtures
    # The year and the numbers of the prompt's example come from the RULES, not from the seed: the
    # prompt is a function of the rule set, so two instances with the same rules have the same
    # prompt - and the generator, which never lets an instance keep the public prompt, never lets
    # one keep the public rules either (its reference answer would be a correct answer to it).
    ex_rng = random.Random("c09 example: %r" % (sorted(P.items()),))
    ex_year = ex_rng.choice(YEARS)
    ex = [ex_rng.randrange(3, 10) * 100, ex_rng.randrange(3, 10) * 100 + 50, ex_rng.randrange(2, 9) * 100] + \
         [ex_rng.randint(2, 6) for _ in range(5)]
    month = P["grain"] == "month"
    schema = ("CREATE TABLE %s (%s INTEGER NOT NULL, %s TEXT NOT NULL, %s INTEGER,\n"
              "                     PRIMARY KEY (%s, %s));\n"
              "CREATE TABLE %s (id INTEGER PRIMARY KEY, %s INTEGER NOT NULL, %s TEXT NOT NULL, %s INTEGER NOT NULL);\n"
              % (P["p_table"], P["key"], P["from"], P["value"], P["key"], P["from"],
                 P["s_table"], P["key"], P["date"], P["qty"]))
    ref = query(P)

    def d(m, day, first=year):
        """Date number `day` of the m-th of twelve stretches of the fixture, later stretches being
        later dates: the months of one year - or, for an instance that reports per year, March and
        September of six years in a row, so that the fixture has several periods either way.
        `first` is the year of the first stretch."""
        if month:
            return "%04d-%02d-%02d" % (first, m, day)
        return "%04d-%02d-%02d" % (first + (m - 1) // 2, 3 if m % 2 else 9, day)

    def fixture(prices, sales):
        setup = schema + H.sql_inserts(P["p_table"], prices) + H.sql_inserts(P["s_table"], sales)
        want = oracle(P, prices, sales)
        got = H.sqlite_rows(ref, setup)
        assert got == want, (got, want)
        return setup, want

    a, b, c = (rng.randrange(300, 2500, 25) for _ in range(3))
    prices = [
        (1, d(1, 10), a), (1, d(3, 1), a + 400), (1, d(5, 15), a - 150),          # rises, then falls
        (2, d(2, 1), b), (2, d(4, 1), None), (2, d(6, 1), b + 75),                # a NULL row for stretches 4-5
        (3, d(3, 20), c),
        (5, d(1, 2), None),                                                        # item 5: a NULL row and nothing else
    ]                                                                              # item 4: no row at all
    sales = [
        (1, d(1, 5), 3),      # before the first price: unpriced
        (1, d(1, 10), 2),     # exactly on the date of the first row
        (1, d(2, 28), 5),
        (1, d(3, 1), 1),      # exactly on the date of a change
        (1, d(4, 9), 4),
        (1, d(5, 14), 2), (1, d(5, 15), 2), (1, d(7, 2), 6),
        (2, d(2, 14), 7), (2, d(3, 31), 1), (2, d(4, 1), 2), (2, d(5, 20), 3), (2, d(6, 1), 4), (2, d(7, 30), 1),
        (3, d(3, 19), 9), (3, d(3, 20), 1), (3, d(8, 8), 2),
        (4, d(8, 9), 5),                                                           # unpriced next to priced ones
        (4, d(9, 1), 2), (5, d(10, 3), 4),                                         # periods with unpriced rows only
        (1, d(11, 5), 3), (3, d(11, 20), 2),                                       # a period with priced rows only
    ]
    rng.shuffle(sales)
    sales = [(i + 1,) + s for i, s in enumerate(sales)]
    setup, expected = fixture(prices, sales)
    rev, unp = (2, 1) if P["unpriced_first"] else (1, 2)
    assert any(r[rev] == 0 and r[unp] > 0 for r in expected) and any(r[unp] == 0 and r[rev] > 0 for r in expected)
    assert len(expected) == (11 if month else 6)

    def random_fixture(n_sales, with_prices=True):
        pr = []
        if with_prices:
            for pid in range(1, 5):
                days = sorted(rng.sample(range(1, 300), rng.randint(0, 4)))
                for dd in days:
                    pr.append((pid, d(1 + dd // 28 if dd // 28 < 12 else 12, 1 + dd % 28),
                               rng.choice([None, rng.randrange(100, 3000, 50), rng.randrange(100, 3000, 50)])))
            pr = list({(p[0], p[1]): p for p in pr}.values())
        sa = [(i + 1, rng.randint(1, 5), d(rng.randint(1, 12), rng.randint(1, 28)), rng.randint(1, 9)) for i in range(n_sales)]
        return pr, sa

    more = []
    for pr, sa in (random_fixture(0), random_fixture(12, with_prices=False), random_fixture(40), random_fixture(25),
                   ([(1, d(2, 1), None)], [(1, 1, d(2, 1), 3), (2, 1, d(2, 2), 4), (3, 1, d(1, 31), 1)]),
                   ([(1, d(1, 1), 500), (1, d(4, 1), None)],
                    [(1, 1, d(4, 1), 2), (2, 1, d(4, 2), 3), (3, 1, d(1, 1), 5), (4, 1, d(1, 2), 7), (5, 1, d(7, 7), 4)])):
        s, w = fixture(pr, sa)
        more.append({"setup": s, "expected": w})

    # ---- the prompt ---------------------------------------------------------------------------
    thing, price, event, events = P["thing"], P["price"], P["event"], P["events"]
    e = lambda m, day: d(m, day, ex_year)            # the dates of the example
    ex_p = [(1, e(1, 1), ex[0]), (1, e(3, 1), ex[1]), (2, e(1, 5), ex[2]), (2, e(1, 15), None)]
    ex_s = [(1, 1, e(1, 20), ex[3]), (2, 1, e(3, 1), ex[4]), (3, 2, e(1, 10), ex[5]), (4, 2, e(3, 3), ex[6]), (5, 3, e(3, 9), ex[7])]
    ex_rows = oracle(P, ex_p, ex_s)
    assert H.sqlite_rows(ref, schema + H.sql_inserts(P["p_table"], ex_p) + H.sql_inserts(P["s_table"], ex_s)) == ex_rows
    assert len(ex_rows) == 2
    if P["inclusive"]:
        change = ("a row means that from `%s` on (that day included) the %s's %s is `%s`, until the next row "
                  "of the same %s takes over" % (P["from"], thing, price, P["value"], thing))
        latest = "the latest `%s` that is not after `%s`" % (P["from"], P["date"])
    else:
        change = ("a row means that the %s's %s becomes `%s` on the day AFTER `%s` (%s dated `%s` itself still "
                  "gets the %s from before), until the next row of the same %s takes over"
                  % (thing, price, P["value"], P["from"], "a " + event, P["from"], price, thing))
        latest = "the latest `%s` that is strictly before `%s`" % (P["from"], P["date"])
    if P["null_ignored"]:
        null_text = ("`%s` may be NULL: such a row is a placeholder that never took effect. It must be ignored "
                     "completely, as if it were not in the table, so the %s from before it stays in effect."
                     % (P["value"], price))
        in_effect = ("The %s *in effect* for a %s is the `%s` of the row of the same %s with %s, looking only at "
                     "rows whose `%s` is not NULL. A %s is *unpriced* if no such row exists."
                     % (price, event, P["value"], thing, latest, P["value"], event))
    else:
        null_text = ("`%s` may be NULL: such a row takes effect like any other row, and while it is in effect the "
                     "%s has no %s (until a later row takes over)." % (P["value"], thing, price))
        in_effect = ("The %s *in effect* for a %s is the `%s` of the row of the same %s with %s. A %s is "
                     "*unpriced* if no such row exists or if that row's `%s` is NULL (do not fall back to an "
                     "earlier %s)."
                     % (price, event, P["value"], thing, latest, event, P["value"], price))
    per, fmt = ("month", "YYYY-MM") if month else ("year", "YYYY")
    col_rev = ("revenue in cents: the sum of `%s * %s in effect` over the %s's priced %s" % (P["qty"], price, per, events))
    if P["measure"] == "qty":
        col_unp = "the total `%s` of the %s's unpriced %s" % (P["qty"], per, events)
    else:
        col_unp = ("the number of the %s's unpriced %s (the rows are counted; their `%s` is not added up)"
                   % (per, events, P["qty"]))
    col2, col3 = (col_unp, col_rev) if P["unpriced_first"] else (col_rev, col_unp)
    prompt = (
        "SQLite database with two tables:\n\n```sql\n%s```\n\n"
        "`%s` records %s changes: %s. %s Dates are text in the form YYYY-MM-DD. A %s can have %s before its "
        "first %s row, or no %s rows at all.\n\n"
        "%s\n\n"
        "Write ONE query that returns one row per calendar %s (`%s`) in which at least one %s took place, with "
        "three columns:\n"
        "1. the %s as text `%s`;\n"
        "2. %s;\n"
        "3. %s.\n\n"
        "Columns 2 and 3 are 0, never NULL, when there is nothing to sum or to count. Sort by %s, %s.\n\n"
        "Example: %s (%s, %s, %s) %s and %s (id, %s, %s, %s) %s give %s.\n\n"
        % (schema, P["p_table"], price, change, null_text, thing, events, price, price,
           in_effect, per, fmt, event, per, fmt, col2, col3,
           per, "descending (the latest %s first)" % per if P["newest_first"] else "ascending (the earliest %s first)" % per,
           P["p_table"], P["key"], P["from"], P["value"], ", ".join(repr(p) for p in ex_p).replace("None", "NULL"),
           P["s_table"], P["key"], P["date"], P["qty"], ", ".join(repr(s) for s in ex_s),
           ", ".join(repr(tuple(r)) for r in ex_rows))
    ) + H.FOOTER_SQL

    def w(label, why, **mistake):
        return {"label": label, "why": why, "text": query(P, **mistake)}
    wrong = [
        w("latest_price", "uses the %s's most recent %s, not the one in effect on the date of the %s" % (thing, price, event),
          latest=True),
        w("max_price", "takes the highest earlier %s instead of the latest one" % price, max_price=True),
        w("inner_join", "inner join drops the unpriced %s, and the periods that have only those" % events, inner=True),
        w("null_revenue", "revenue is NULL instead of 0 for a period with only unpriced %s" % events, coalesce_revenue=False),
        # the reference with ONE rule of another instance of this task
        w("other_date_boundary",
          ("`%s` < `%s`: %s on the day of a change gets the old %s, this instance applies the new one that day"
           if P["inclusive"] else
           "`%s` <= `%s`: %s on the day of a change gets the new %s, this instance applies it from the next day")
          % (P["from"], P["date"], "a " + event, price), cmp="<" if P["inclusive"] else "<="),
        w("other_null_rule",
          ("treats a NULL %s as 'no %s from then on'; this instance ignores such rows" % (price, price)) if P["null_ignored"]
          else ("falls back to the last %s that is not NULL; in this instance a NULL %s means there is none" % (price, price)),
          null_ignored=not P["null_ignored"]),
        w("other_unpriced_measure",
          "column of the unpriced %s: %s" % (events, "their number instead of their summed `%s`" % P["qty"]
                                              if P["measure"] == "qty" else "their summed `%s` instead of their number" % P["qty"]),
          measure="count" if P["measure"] == "qty" else "qty"),
        w("columns_swapped", "revenue and the unpriced column in the order of other instances of this task", swap_cols=True),
        w("sort_other_direction", "periods sorted the other way round", flip_sort=True),
        w("other_period", "one row per %s instead of per %s" % (("year", "month") if month else ("month", "year")),
          grain="year" if month else "month"),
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
    return {"title": "SQL: revenue per period with the price in effect on the date of the sale", "group": "algorithmic",
            "category": "sql", "difficulty": 3,
            "measures": "as-of lookup (the latest row up to the date), exact date boundary, the rule for a NULL price, zero instead of NULL",
            "prompt": prompt, "verify_type": "sqlite",
            "data": {"setup": setup, "expected": expected, "more_cases": more},
            "ref": ref, "wrong": wrong, "_rules": {k: P[k] for k in ("inclusive", "null_ignored", "grain", "measure", "unpriced_first", "newest_first")}}
