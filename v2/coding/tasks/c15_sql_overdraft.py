"""c15 - SQL: end-of-day running balance, first overdraft, recovery (NULL if never), a fourth figure.

What the seed decides - every item reaches the prompt, and the last four change what a correct
query has to do:
  names      the table and its three columns
  limit      the overdraft limit F: 0 or a negative amount
  boundary   a balance is overdrawn when it is below F, or when it is at or below F
  column 4   the lowest balance / the number of overdrawn days / the closing balance
  order      by account / by the first overdrawn day, ascending or descending
  example    built from the limit, so that it shows the boundary rule of this instance

The designed fixture is written in LEVELS: units of `u` above the limit. Level 0 is a balance of
exactly F - the one value on which the two boundary rules disagree; it stands at a possible first
overdraft, at a possible recovery and in an account that never goes lower. build() asserts for
every seed that each wrong answer below is told apart by at least one fixture.
"""
from lib import harness as H

SCHEMA = "CREATE TABLE <<T>> (<<A>> TEXT NOT NULL, <<D>> INTEGER NOT NULL, <<X>> INTEGER);\n"

# <<LOW>> / <<OK>>: the comparison with the limit, e.g. "< -150" / ">= -150"
HEAD = """WITH daily AS (
  SELECT <<A>>, <<D>>, SUM(COALESCE(<<X>>, 0)) AS change
  FROM <<T>> GROUP BY <<A>>, <<D>>
), bal AS (
  SELECT <<A>>, <<D>>,
         SUM(change) OVER (<<PARTITION>>) AS balance
  FROM daily
), low AS (
  SELECT <<A>>, MIN(<<D>>) AS first_low FROM bal WHERE balance <<LOW>> GROUP BY <<A>>
)
"""

REF = HEAD + """SELECT n.<<A>>,
       n.first_low,
       (SELECT MIN(b.<<D>>) FROM bal b
         WHERE b.<<A>> = n.<<A>> AND <<LATER>>b.balance <<OK>>) AS recovery_day,
       <<COL4>> AS fourth
FROM low n
ORDER BY <<ORDER>>;
"""

# running sum row by row inside a day: sees balances that never existed at the end of a day
W_PER_ROW = """WITH bal AS (
  SELECT <<A>>, <<D>>,
         SUM(COALESCE(<<X>>, 0)) OVER (PARTITION BY <<A>> ORDER BY <<D>>, rowid
                                       ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS balance
  FROM <<T>>
), low AS (
  SELECT <<A>>, MIN(<<D>>) AS first_low FROM bal WHERE balance <<LOW>> GROUP BY <<A>>
)
SELECT n.<<A>>, n.first_low,
       (SELECT MIN(b.<<D>>) FROM bal b WHERE b.<<A>> = n.<<A>> AND b.<<D>> > n.first_low AND b.balance <<OK>>),
       <<COL4>>
FROM low n ORDER BY <<ORDER>>;
"""

W_INNER = HEAD + """SELECT n.<<A>>, n.first_low, MIN(b.<<D>>), <<COL4>>
FROM low n JOIN bal b ON b.<<A>> = n.<<A>> AND b.<<D>> > n.first_low AND b.balance <<OK>>
GROUP BY n.<<A>>, n.first_low
ORDER BY <<ORDER>>;
"""

PARTITION = "PARTITION BY <<A>> ORDER BY <<D>>"
LATER = "b.<<D>> > n.first_low AND "
COL4 = {
    "lowest": "(SELECT MIN(x.balance) FROM bal x WHERE x.<<A>> = n.<<A>>)",
    "days": "(SELECT COUNT(*) FROM bal x WHERE x.<<A>> = n.<<A>> AND x.balance <<LOW>>)",
    "closing": "(SELECT x.balance FROM bal x WHERE x.<<A>> = n.<<A>> ORDER BY x.<<D>> DESC LIMIT 1)",
}
COL4_TEXT = {
    "lowest": "the lowest end-of-day balance over all ledger days of the account",
    "days": "the number of ledger days of the account on which it is overdrawn (all of them, also those "
            "after a recovery)",
    "closing": "the end-of-day balance of the account's last ledger day",
}
# the balance of the first overdrawn day, reported as the lowest / as the closing balance
W_COL4_FIRST = "(SELECT x.balance FROM bal x WHERE x.<<A>> = n.<<A>> AND x.<<D>> = n.first_low)"
# overdrawn ROWS of the table instead of overdrawn days
W_COL4_ROWS = ("(SELECT COUNT(*) FROM <<T>> r JOIN bal x ON x.<<A>> = r.<<A>> AND x.<<D>> = r.<<D>> "
               "WHERE r.<<A>> = n.<<A>> AND x.balance <<LOW>>)")
ORDER = {
    "account": "n.<<A>>",
    "first": "n.first_low, n.<<A>>",
    "first_desc": "n.first_low DESC, n.<<A>>",
}
ORDER_TEXT = {
    "account": "Sort by account ascending.",
    "first": "Sort by column 2 (the first overdrawn day) ascending, and accounts with the same first "
             "overdrawn day by account ascending.",
    "first_desc": "Sort by column 2 (the first overdrawn day) descending, so that the latest comes first, "
                  "and accounts with the same first overdrawn day by account ascending.",
}
# the order a wrong answer uses instead
W_ORDER = {"account": ("n.first_low, n.<<A>>", "sorted by the first overdrawn day instead of by account"),
           "first": ("n.<<A>>", "sorted by account instead of by the first overdrawn day"),
           "first_desc": ("n.first_low DESC, n.<<A>> DESC", "accounts with the same first overdrawn day sorted descending")}

TABLES = ["ledger", "postings", "entries", "movements", "transfers"]
ACCOUNT_COLS = ["account", "acct", "account_id", "holder"]
DAY_COLS = ["day", "day_no", "posted_on", "on_day"]
DELTA_COLS = ["delta", "amount", "cents", "net"]
ACCOUNTS = ["acorn", "birch", "cedar", "dogwood", "elder", "fir", "ginkgo", "hazel", "ivy", "juniper", "kapok",
            "larch", "maple", "nutmeg"]


def oracle(rows, limit, inclusive, col4, order):
    """The expected result, straight from the definitions (no SQL)."""
    low = (lambda b: b <= limit) if inclusive else (lambda b: b < limit)
    by = {}
    for acc, day, delta in rows:
        by.setdefault(acc, {}).setdefault(day, 0)
        by[acc][day] += delta or 0
    out = []
    for acc in by:
        bal, series = 0, []
        for day in sorted(by[acc]):
            bal += by[acc][day]
            series.append((day, bal))
        neg = [d for d, b in series if low(b)]
        if not neg:
            continue
        rec = next((d for d, b in series if d > neg[0] and not low(b)), None)
        fourth = {"lowest": min(b for _, b in series), "days": len(neg), "closing": series[-1][1]}[col4]
        out.append([acc, neg[0], rec, fourth])
    out.sort(key={"account": lambda r: r[0], "first": lambda r: (r[1], r[0]), "first_desc": lambda r: (-r[1], r[0])}[order])
    return out


def account_rows(name, start_level, unit, day0, plan):
    """Rows of one account from a plan of (day offset, target level[, changes before the last row
    of the day[, number of NULL rows]]). Levels and changes are in units above the limit; a target
    of None is a day that holds only a NULL row (the level stays)."""
    rows, level = [], start_level
    for step in plan:
        off, target = step[0], step[1]
        pre = list(step[2]) if len(step) > 2 else []
        nulls = step[3] if len(step) > 3 else 0
        if target is None:
            rows.append((name, day0 + off, None))
            continue
        for p in pre + [target - level - sum(pre)]:
            rows.append((name, day0 + off, p * unit))
        rows += [(name, day0 + off, None)] * nulls
        level = target
    return rows


def build(rng):
    T, A, D, X = rng.choice(TABLES), rng.choice(ACCOUNT_COLS), rng.choice(DAY_COLS), rng.choice(DELTA_COLS)
    u = rng.choice([10, 20, 25, 50])
    inclusive = rng.random() < 0.5
    # start level f: every account starts at balance 0 = limit + f * u. "At or below 0" would make an
    # account that has not moved yet overdrawn, so the limit 0 goes with "below" only.
    f = rng.choice([1, 2, 3, 4, 6]) if inclusive else rng.choice([0, 0, 1, 2, 3, 4, 6])
    limit = -f * u
    col4 = rng.choice(sorted(COL4))
    order = rng.choice(sorted(ORDER))
    low_op, ok_op = ("<=", ">") if inclusive else ("<", ">=")

    def q(template, low=None, ok=None, col=None, order_by=None, partition=PARTITION, later=LATER, limit_=limit):
        low = low or low_op
        ok = ok or ok_op
        text = template
        for name, value in (("COL4", col or COL4[col4]), ("ORDER", order_by or ORDER[order]), ("PARTITION", partition),
                            ("LATER", later)):
            text = text.replace("<<%s>>" % name, value)      # these hold placeholders themselves
        return H.fill(text, LOW="%s %d" % (low, limit_), OK="%s %d" % (ok, limit_), T=T, A=A, D=D, X=X)

    schema = H.fill(SCHEMA, T=T, A=A, D=D, X=X)
    ref = q(REF)
    fixtures = []

    def fixture(rows):
        setup = schema + H.sql_inserts(T, rows)
        want = oracle(rows, limit, inclusive, col4, order)
        got = H.sqlite_rows(ref, setup)
        assert got == want, (got, want)
        fixtures.append((setup, want))
        return setup, want

    names = sorted(rng.sample(ACCOUNTS, 9))
    late = names.pop(0)                      # the first name in the alphabet is overdrawn LAST: the two orders differ
    rng.shuffle(names)
    acc = names[:4] + [late] + names[4:]
    d0 = rng.randrange(100, 400)
    rows = []
    # dips below the limit inside a day but ends every day above it: never listed
    rows += account_rows(acc[0], f, u, d0, [(0, 3), (2, 2, [-5]), (5, 1)])
    # a dip inside an early day, the real overdraft later, back to EXACTLY the limit, higher still later
    rows += account_rows(acc[1], f, u, d0, [(0, 2), (1, 1, [-6]), (4, -3), (6, -2), (9, 0), (12, 7)])
    # overdrawn and never back; one of its days holds only a NULL row
    rows += account_rows(acc[2], f, u, d0, [(3, -1), (4, None), (8, -3), (20, -1)])
    # two separate overdrafts; the lowest balance is in the second
    rows += account_rows(acc[3], f, u, d0, [(0, 1), (1, -2), (2, 3), (7, -6), (9, 14)])
    # good days BEFORE the first overdraft must not be reported as the recovery; ends exactly at the limit
    rows += account_rows(acc[4], f, u, d0, [(0, 4), (3, 5), (5, -3), (30, 0)])
    # NULL rows; several rows of one day that only together go below the limit; a NULL-only overdrawn day
    rows += account_rows(acc[5], f, u, d0, [(0, None), (1, f + 1), (2, -1, [-(f + 1)], 1), (3, None), (6, 1)])
    # overdrawn from its very first day, lowest later, recovers above the limit
    rows += account_rows(acc[6], f, u, d0, [(1, -2), (2, -4), (4, 5)])
    # touches the limit exactly, twice, and never goes lower: listed under one boundary rule only
    rows += account_rows(acc[7], f, u, d0, [(0, 2), (1, 0), (2, 1), (4, 0)])
    # never moves away from its opening balance by more than one unit upwards
    rows += account_rows(acc[8], f, u, d0, [(0, f), (1, f + 1), (2, f)])
    # shuffled by (account, day); the rows of one day keep their order, so that the balance really
    # dips INSIDE the day for an answer that follows the rows one by one
    days = {}
    for r in rows:
        days.setdefault(r[:2], []).append(r)
    keys = sorted(days)
    rng.shuffle(keys)
    rows = [r for key in keys for r in days[key]]
    setup, expected = fixture(rows)
    assert len(expected) == (7 if inclusive else 6) and any(r[2] is None for r in expected)

    def random_rows(n_acc, n_rows):
        names_ = rng.sample(ACCOUNTS, n_acc)
        steps = [None, -3, -2, -1, -1, 0, 1, 1, 2, 4]
        out = []
        for _ in range(n_rows):
            step = rng.choice(steps)
            out.append((rng.choice(names_), rng.randrange(1, 15), None if step is None else step * u))
        for name in names_[:2]:                               # two accounts open near the limit
            out.append((name, 0, -(f - 1) * u if f else u))
        return out

    more = []
    for n_acc, n_rows in ((4, 40), (6, 70), (3, 25)):
        for _ in range(200):                                 # a random fixture has to list something
            rs = random_rows(n_acc, n_rows)
            if len(oracle(rs, limit, inclusive, col4, order)) >= 2:
                break
        else:
            raise AssertionError("no random fixture with two overdrawn accounts")
        s, w = fixture(rs)
        more.append({"setup": s, "expected": w})
    for rs in ([], [(acc[0], 5, None), (acc[0], 6, None)], [(acc[1], 9, limit - 1)], [(acc[2], 4, limit)],
               [(acc[3], 7, limit), (acc[3], 8, 1), (acc[3], 9, -2), (acc[6], 7, limit)]):
        s, w = fixture(rs)
        more.append({"setup": s, "expected": w})
    more.insert(0, more.pop(3))                              # the empty table first

    ex = (account_rows("a", f, u, 0, [(1, 1), (2, -1, [-3]), (5, 0), (6, None), (8, 2)])
          + account_rows("b", f, u, 0, [(1, f, [-(f + 1)])]) + account_rows("c", f, u, 0, [(3, -1)]))
    ex_rows = oracle(ex, limit, inclusive, col4, order)
    assert H.sqlite_rows(ref, schema + H.sql_inserts(T, ex)) == ex_rows and len(ex_rows) == 2
    if limit == 0:
        rule = "negative"
    elif inclusive:
        rule = "at or below the overdraft limit of %d" % limit
    else:
        rule = "below the overdraft limit of %d" % limit
    prompt = (
        "SQLite database with one table:\n\n```sql\n%s```\n\n"
        "Each row changes the balance of the account named in `%s` by `%s` on day number `%s`. An account can have "
        "several rows on the same day, and days without rows. `%s` may be NULL, which counts as 0. "
        "Every account starts at balance 0.\n\n"
        "The *end-of-day balance* of an account on one of its ledger days is the sum of all its `%s` values "
        "on that day and on all earlier days. Only end-of-day balances matter: what the balance was "
        "between two rows of the same day is irrelevant. Only days on which the account has at least "
        "one row (its *ledger days*) are considered.\n\n"
        "An account is *overdrawn* on a ledger day if its end-of-day balance on that day is %s, that is "
        "`balance %s %d`. A balance of exactly %d is %s.\n\n"
        "Write ONE query that returns one row for every account that is overdrawn on at least one of its "
        "ledger days, with four columns:\n"
        "1. the account;\n"
        "2. the first ledger day on which it is overdrawn;\n"
        "3. the recovery day: the first LATER ledger day on which it is not overdrawn (`balance %s %d`), or "
        "NULL if there is none;\n"
        "4. %s.\n\n"
        "%s The table may be empty.\n\n"
        "Example: rows (%s, %s, %s) %s give %s.\n\n"
        % (schema, A, X, D, X, X, rule, low_op, limit, limit, "overdrawn" if inclusive else "not overdrawn",
           ok_op, limit, COL4_TEXT[col4], ORDER_TEXT[order], A, D, X,
           ", ".join(repr(r) for r in ex).replace("None", "NULL"),
           ", ".join(repr(tuple(r)) for r in ex_rows).replace("None", "NULL"))
    ) + H.FOOTER_SQL

    other_low, other_ok = ("<", ">=") if inclusive else ("<=", ">")
    wrong = [
        {"label": "per_row_balance", "why": "running sum row by row: reacts to balances inside a day", "text": q(W_PER_ROW)},
        {"label": "recovery_any_day", "why": "recovery day not restricted to days after the first overdraft",
         "text": q(REF, later="")},
        {"label": "recovery_boundary", "why": "recovery tested with `balance %s %d` instead of `%s %d`: a balance of exactly "
         "the limit is put on the wrong side" % (other_ok, limit, ok_op, limit), "text": q(REF, ok=other_ok)},
        {"label": "overdraft_boundary", "why": "overdraft tested with `balance %s %d` instead of `%s %d`: a balance of exactly "
         "the limit is put on the wrong side" % (other_low, limit, low_op, limit), "text": q(REF, low=other_low)},
        {"label": "inner_join_recovery", "why": "inner join drops accounts that never recover (should be NULL)", "text": q(W_INNER)},
        {"label": "no_partition", "why": "one running balance across all accounts",
         "text": q(REF, partition="ORDER BY <<A>>, <<D>>")},
        {"label": "sort_order", "why": W_ORDER[order][1], "text": q(REF, order_by=W_ORDER[order][0])},
    ]
    if col4 == "days":
        wrong.append({"label": "counts_rows_not_days", "why": "column 4 counts the table rows of the overdrawn days, not the days",
                      "text": q(REF, col=W_COL4_ROWS)})
    else:
        wrong.append({"label": "fourth_column_at_first_overdraft",
                      "why": "column 4 is the balance of the first overdrawn day, not the %s balance" % col4,
                      "text": q(REF, col=W_COL4_FIRST)})
    if limit:
        wrong.append({"label": "limit_ignored", "why": "overdraft tested against 0 instead of the limit %d" % limit,
                      "text": q(REF, limit_=0)})

    def told_apart(query):
        for s, w in fixtures:
            try:
                if H.sqlite_rows(query, s) != w:
                    return True
            except Exception:                # noqa: BLE001 - a query that does not run is told apart as well
                return True
        return False
    for w in wrong:
        assert w["text"] != ref and told_apart(w["text"]), w["label"]
    return {"title": "SQL: first overdraft, recovery day and a balance figure per account", "group": "algorithmic",
            "category": "sql", "difficulty": 4,
            "measures": "window running sum at day granularity, correlated first-after lookup, NULL result for 'never', several rows per key, a stated boundary",
            "prompt": prompt, "verify_type": "sqlite",
            "data": {"setup": setup, "expected": expected, "more_cases": more},
            "ref": ref, "wrong": wrong, "_rules": {"at_or_below": inclusive, "limit": limit, "column_4": col4, "order": order}}
