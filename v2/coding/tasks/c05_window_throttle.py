"""c05 - data structure: per-user sliding-window limiter where only ACCEPTED requests count.

What the seed decides (all of it is stated in the prompt):
  the window        closed `[t - span, t]` or half-open `(t - span, t]`     (changes the verdicts)
  the window unit   `W` in the unit of the timestamps, or timestamps in seconds and `W` in minutes
                    (span = 60 * W), or timestamps in milliseconds and `W` in seconds
                    (span = 1000 * W)                                       (changes the verdicts)
  what is reported  the rejected or the accepted requests - the function is called `rejected` or
                    `accepted` -, as 0-based or as 1-based positions, in ascending or in
                    descending order                                        (changes the result)
  the input format  `(t, user)` or `(user, t)` tuples; the arguments `(requests, K, W)` or
                    `(requests, W, K)`
  the user names    compared exactly, or without regard to their letter case   (changes the verdicts)
The numbers of the prompt's example follow from these rules (not from the seed), so the prompt is a
function of the rule set: instances with the same prompt have the same rules, and instances with
other prompts have other rules. An answer written for another instance (for example the reference
of the public set) reads the log the wrong way round, uses another window or reports other
positions; the last wrong answers below are the reference with ONE rule of another instance.
"""
import random

from lib import harness as H

# The reference and every variant of it: one template, filled by impl() below.
BODY = '''\
from collections import defaultdict, deque


def <<FN>>(requests, <<ARGS>>):
    span = <<SPAN>>                    # the window length in timestamp units
    window = defaultdict(deque)        # user -> timestamps of accepted requests still in the window
    out = []
    for i, (<<FIELDS>>) in enumerate(requests<<FIRST>>):
        q = window[<<KEY>>]
        while q and q[0] <<EXPIRED>> t - span:
            q.popleft()
<<VERDICT>>
    return <<RESULT>>
'''
V_REJECTED = "        if len(q) < K:\n            q.append(t)\n        else:\n            out.append(i)"
V_ACCEPTED = "        if len(q) < K:\n            q.append(t)\n            out.append(i)"
# counts every request in the window, including rejected ones
V_ALL_REJECTED = "        if len(q) >= K:\n            out.append(i)\n        q.append(t)"
V_ALL_ACCEPTED = "        if len(q) < K:\n            out.append(i)\n        q.append(t)"

# correct, but rescans the user's whole accepted history for every request
SLOW = '''\
def <<FN>>(requests, <<ARGS>>):
    span = <<SPAN>>
    history = {}
    out = []
    for i, (<<FIELDS>>) in enumerate(requests<<FIRST>>):
        hist = history.setdefault(<<KEY>>, [])
        inside = sum(1 for ts in hist if ts <<INSIDE>> t - span)
        if inside < K:
            hist.append(t)
<<REPORT>>
    return <<RESULT>>
'''

# fixed buckets of length `span` instead of a sliding window
W_BUCKETS = '''\
def <<FN>>(requests, <<ARGS>>):
    span = <<SPAN>>
    count = {}
    out = []
    for i, (<<FIELDS>>) in enumerate(requests<<FIRST>>):
        key = (<<KEY>>, t // span)
        if count.get(key, 0) < K:
            count[key] = count.get(key, 0) + 1
<<REPORT>>
    return <<RESULT>>
'''

# another CORRECT answer (accept/): accepted timestamps kept in a sorted list per user, binary search
ALT_BISECT = '''\
from bisect import <<BISECT>>


def <<FN>>(requests, <<ARGS>>):
    span = <<SPAN>>
    history = {}
    out = []
    for i, (<<FIELDS>>) in enumerate(requests<<FIRST>>):
        stamps = history.setdefault(<<KEY>>, [])          # ascending, because the log is ordered by time
        if len(stamps) - <<BISECT>>(stamps, t - span) < K:
            stamps.append(t)
<<REPORT>>
    return tuple(<<RESULT>>)                             # a tuple instead of a list: the same answer
'''
R_REJECTED = "        else:\n            out.append(i)"
R_ACCEPTED = "            out.append(i)"

SCALE = '''\
def _T_scale_requests():
    nxt = _T_lcg(<<SEED>>).__next__
    return [<<TUPLE>> for i in range(<<N>>)]
_T_reqs = _T_scale_requests()
'''

# (factor, unit of the timestamps, unit of W): span = factor * W timestamp units
UNITS = [(1, None, None), (60, "seconds", "minutes"), (1000, "milliseconds", "seconds")]


def build(rng):
    # ---- the seeded rules; every one of them is stated in the prompt -------------------------
    closed = rng.random() < 0.5              # window [t - span, t] instead of (t - span, t]
    factor, t_unit, w_unit = rng.choice(UNITS)
    report_accepted = rng.random() < 0.5     # the accepted requests are reported, not the rejected ones
    base = rng.choice([0, 1])                # positions count from 0 or from 1
    user_first = rng.random() < 0.5          # (user, t) tuples instead of (t, user)
    w_first = rng.random() < 0.5             # arguments (requests, W, K) instead of (requests, K, W)
    fold = rng.random() < 0.5                # user names are case-insensitive / compared exactly
    latest_first = rng.random() < 0.5        # the positions are returned descending / ascending
    # The numbers of the prompt's example come from the RULES, not from the seed: the prompt is a
    # function of the rule set, so two instances with the same rules have the same prompt - and the
    # generator, which never lets an instance keep the public prompt, never lets one keep the public
    # rules either (its reference answer would be a correct answer to that instance).
    ex_rng = random.Random("c05 example: %r" % ((closed, factor, report_accepted, base, user_first, w_first, fold, latest_first),))
    ex_w = ex_rng.choice([5, 10, 20])
    ex_a = ex_rng.randint(1, ex_w // 2 - 1)
    ex_b = ex_rng.randint(ex_a + 2, ex_w - 1)
    ex_c = ex_rng.randint(1, ex_w - 2)

    fn_name = "accepted" if report_accepted else "rejected"
    args = "W, K" if w_first else "K, W"
    fields = "user, t" if user_first else "t, user"
    span_expr = "W" if factor == 1 else "%d * W" % factor
    expired, inside = ("<", ">=") if closed else ("<=", ">")

    def common(span=span_expr, first=base, args=args, fn=fn_name, fold=fold, latest_first=latest_first, fields=fields):
        return dict(FN=fn, ARGS=args, SPAN=span, FIELDS=fields, FIRST=", 1" if first else "",
                    KEY="user.lower()" if fold else "user", RESULT="out[::-1]" if latest_first else "out")

    def impl(expired=expired, verdict=None, **kw):
        if verdict is None:
            verdict = V_ACCEPTED if report_accepted else V_REJECTED
        return H.fill(BODY, EXPIRED=expired, VERDICT=verdict, **common(**kw))

    report = R_ACCEPTED if report_accepted else R_REJECTED
    ref = impl()
    slow = H.fill(SLOW, INSIDE=inside, REPORT=report, **common())
    fn = H.exec_source(ref)[fn_name]
    brute = H.exec_source(slow)[fn_name]

    def log(reqs):                               # [(t, user)] in timestamp units -> the instance's tuples
        return [(u, t) if user_first else (t, u) for t, u in reqs]

    def call_args(reqs, K, W):
        return (reqs, W, K) if w_first else (reqs, K, W)

    cases = []

    def add_raw(label, reqs, K, W):
        """One hidden case; `reqs` holds (t, user) with t in timestamp units."""
        a = call_args(log(reqs), K, W)
        want = fn(*a)
        assert want == brute(*a), label
        cases.append({"label": label, "args": a, "want": want})

    def add(label, reqs, K, W):
        """One hidden case written in window units: every timestamp is multiplied by the factor."""
        add_raw(label, [(t * factor, u) for t, u in reqs], K, W)

    add("no requests", [], 2, 10)
    add("under the limit", [(1, "a"), (2, "a"), (30, "a")], 2, 10)
    add("K=1, same instant", [(5, "a"), (5, "a"), (5, "b"), (5, "a")], 1, 3)
    add("request exactly one window length after an accepted one", [(0, "a"), (10, "a"), (10, "a"), (11, "a")], 1, 10)
    add("request just inside the window", [(0, "a"), (9, "a"), (10, "a")], 1, 10)
    add("rejected requests do not occupy the window",
        [(0, "a"), (1, "a"), (2, "a"), (3, "a"), (9, "a"), (10, "a"), (11, "a"), (12, "a")], 2, 10)
    add("rejections never delay a later acceptance",
        [(0, "a")] + [(k, "a") for k in range(1, 9)] + [(10, "a"), (11, "a"), (19, "a"), (20, "a"), (21, "a")], 1, 10)
    add("users are independent", [(0, "a"), (0, "b"), (1, "a"), (1, "b"), (2, "c"), (2, "a"), (3, "b")], 2, 5)
    add("W=1", [(0, "a"), (0, "a"), (1, "a"), (1, "a"), (2, "a")], 1, 1)
    add("window boundary with K=2", [(0, "a"), (4, "a"), (10, "a"), (10, "a"), (14, "a"), (14, "a")], 2, 10)
    add("K larger than W", [(k // 2, "a") for k in range(14)], 5, 3)
    add("one name in several letter cases", [(0, "Bob"), (1, "bob"), (2, "BOB"), (3, "Bob"), (20, "bob"), (21, "Bob")], 1, 10)
    add("letter case of the names, K=2", [(0, "al"), (0, "Al"), (1, "AL"), (1, "al"), (2, "Al"), (4, "aL"), (9, "al")], 2, 5)
    # the same boundary to the single timestamp unit (it matters when W is given in a larger unit)
    f = factor
    add_raw("one timestamp unit before the window length has passed", [(0, "a"), (7 * f - 1, "a"), (7 * f, "a")], 1, 7)
    add_raw("one timestamp unit after the window length has passed", [(3, "a"), (3 + 4 * f, "a"), (4 + 4 * f, "a"), (5 + 4 * f, "a")], 1, 4)
    add_raw("the window length in timestamp units, K=2",
            [(1, "a"), (2, "a"), (2 * f, "a"), (2 * f + 1, "a"), (2 * f + 2, "a"), (2 * f + 3, "a"), (4 * f + 2, "a")], 2, 2)
    for i in range(24):
        n = rng.randint(5, 60)
        users = ["u%d" % k for k in range(rng.randint(1, 4))]
        if i % 3 == 2:                           # names that differ in their letter case only
            users = rng.sample(["ann", "Ann", "ANN", "bo", "Bo"], rng.randint(2, 4))
        t, reqs = 0, []
        for _ in range(n):
            t += rng.choice([0, 0, 1, 1, 2, 3, 7]) * (f if rng.random() < 0.7 else 1)
            reqs.append((t, rng.choice(users)))
        add_raw("random %d" % (i + 1), reqs, rng.randint(1, 4), rng.choice([1, 2, 3, 5, 8, 10]))
    assert sum(1 for c in cases if c["want"]) >= 20

    N, K, W = 210000, 30000, 50000
    stamp = "i // 3" if factor == 1 else "i // 3 * %d" % factor
    user = '"u%d" % (nxt() % 3)'
    setup = H.fill(SCALE, SEED=rng.randrange(1, 10 ** 9), N=N,
                   TUPLE="(%s, %s)" % ((user, stamp) if user_first else (stamp, user)))
    reqs = H.run_scale_setup(setup)["_T_reqs"]
    big = fn(*call_args(reqs, K, W))
    assert 20000 < len(big) < N - 20000
    scale = H.scale_block("scale case (n=%d, K=%d: needs near-linear time)" % (N, K), setup,
                          "%s(_T_reqs, %s)" % (fn_name, "%d, %d" % ((W, K) if w_first else (K, W))),
                          "_T_digest(_T_got) == %d" % H.digest(big))

    # ---- the prompt ---------------------------------------------------------------------------
    span_text = "`W`" if factor == 1 else "`%d * W`" % factor
    lower = "`t - W" if factor == 1 else "`t - %d * W" % factor
    ago = "exactly %s%s earlier" % (span_text, "" if factor == 1 else " " + t_unit)
    if closed:
        window = "%s <= ts <= t` (the closed window: an accepted request made %s still counts)" % (lower, ago)
    else:
        window = "%s < ts <= t` (the half-open window: an accepted request made %s no longer counts)" % (lower, ago)
    k_text, w_text = "`K >= 1` (the limit)", "`W >= 1` (the length of the window)"
    kw_text = "%s and %s are integers." % ((w_text, k_text) if w_first else (k_text, w_text))
    if factor == 1:
        t_text = "`t` is an integer timestamp"
    else:
        t_text = "`t` is an integer timestamp in %s" % t_unit
        kw_text += (" `W` is given in %s, while the timestamps are in %s: the window spans %s %s."
                    % (w_unit.upper(), t_unit, span_text, t_unit))
    if fold:
        names = "User names are case-insensitive: `'Bob'` and `'bob'` are the same user."
    else:
        names = "User names are compared exactly as they are written: `'Bob'` and `'bob'` are two different users."
    ex = [(0, "a"), (ex_a, "a"), (ex_a + 1, "b"), (ex_b, "a"), (ex_w, "a"), (ex_w, "a"), (ex_w + ex_c, "a")]
    ex_args = call_args(log([(t * factor, u) for t, u in ex]), 2, ex_w)
    ex_out = fn(*ex_args)
    assert ex_out == brute(*ex_args) and 0 < len(ex_out) < len(ex)
    what = "accepted" if report_accepted else "rejected"
    order_text = ("in DESCENDING order (the position of the last such request comes first)" if latest_first else
                  "in ascending order")
    prompt = (
        "Write a Python function `%s(requests, %s)` that replays a request log through a "
        "per-user rate limiter and reports which requests were %s.\n\n"
        "`requests` is a list of `(%s)` tuples: %s, `user` a string. The "
        "list is ordered by `t` (non-decreasing; equal timestamps are processed in list order). %s\n\n"
        "Requests are processed one by one. A request at time `t` by `user` is ACCEPTED if fewer than `K` "
        "of that user's previously ACCEPTED requests have a timestamp `ts` with %s. Otherwise it is "
        "REJECTED. Rejected requests leave no trace: they never count against later requests. Users are "
        "independent of each other. %s\n\n"
        "Return the list of the positions in `requests` of all %s requests, %s. Positions are "
        "%d-based: the first request of the list has position %d.\n\n"
        "Example: `%s(%r, %d, %d)` returns `%r`.\n\n"
        "Performance: `requests` can hold 300,000 entries and a window can contain tens of thousands of "
        "accepted requests of one user. The function must run in O(n log n) time or better overall, "
        "independent of `K` and `W`; re-scanning a user's history for every request is too slow and is "
        "tested.\n\n"
        % (fn_name, args, "let through" if report_accepted else "refused", fields, t_text, kw_text, window,
           names, what, order_text, base, base, fn_name, ex_args[0], ex_args[1], ex_args[2], ex_out)
    ) + H.footer_python("`%s`" % fn_name)

    asserts = H.py_prelude() + H.cases_block(fn_name, cases) + scale
    wrong = [
        {"label": "boundary", "why": "wrong window boundary at exactly t - span",
         "text": impl(expired="<=" if closed else "<")},
        {"label": "count_all", "why": "rejected requests also count against the limit",
         "text": impl(verdict=V_ALL_ACCEPTED if report_accepted else V_ALL_REJECTED)},
        {"label": "fixed_buckets", "why": "fixed time buckets of the window length instead of a sliding window",
         "text": H.fill(W_BUCKETS, REPORT=report, **common())},
        {"label": "rescan_history", "why": "correct but O(n * history): rescans all accepted requests per request",
         "text": slow, "expect": "TimeLimit"},
        # the reference with ONE rule of another instance of this task
        {"label": "other_index_base", "why": "positions counted from %d, this instance counts from %d" % (1 - base, base),
         "text": impl(first=1 - base)},
        {"label": "reports_other_side", "why": "returns the %s requests, this instance asks for the %s ones"
                                               % (("rejected", "accepted") if report_accepted else ("accepted", "rejected")),
         "text": impl(verdict=V_REJECTED if report_accepted else V_ACCEPTED)},
        {"label": "arguments_swapped", "why": "takes the limit and the window length in the other order",
         "text": impl(args="K, W" if w_first else "W, K")},
        {"label": "tuple_fields_swapped",
         "why": "reads every tuple as (%s), this instance gives (%s)" % ("t, user" if user_first else "user, t", fields),
         "text": impl(fields="t, user" if user_first else "user, t")},
        {"label": "other_result_order",
         "why": "positions returned in %s order, this instance asks for %s order"
                % (("ascending", "descending") if latest_first else ("descending", "ascending")),
         "text": impl(latest_first=not latest_first)},
        {"label": "other_user_name_rule",
         "why": ("user names compared exactly, this instance ignores their letter case" if fold else
                 "user names compared without their letter case, this instance compares them exactly"),
         "text": impl(fold=not fold)},
    ]
    if factor != 1:
        wrong.append({"label": "window_unit_ignored",
                      "why": "uses W as a number of timestamp units (%s) although it is given in %s" % (t_unit, w_unit),
                      "text": impl(span="W")})
    for w in wrong:                           # on every seed: the hidden cases catch each quick one of them
        if w.get("expect") != "TimeLimit":
            assert len(H.failed_cases(w["text"], fn_name, cases)) >= 2, w["label"]
    alt = H.fill(ALT_BISECT, BISECT="bisect_left" if closed else "bisect_right", REPORT=report, **common())
    assert not H.failed_cases(alt, fn_name, cases) and not H.failed_cases(slow, fn_name, cases)
    return {"title": "Sliding-window limiter where only accepted requests count", "group": "algorithmic",
            "category": "data-structure", "difficulty": 3,
            "measures": "queue-per-key sliding window, exact window boundary, state that depends on earlier verdicts, near-linear time",
            "prompt": prompt, "verify_type": "python", "data": {"asserts": asserts},
            "ref": ref, "wrong": wrong, "_rules": {"closed_window": closed, "span_factor": factor, "report_accepted": report_accepted, "first_position": base, "user_first": user_first, "w_first": w_first, "fold_case": fold, "latest_first": latest_first},
            "accept": [
                {"label": "bisect_per_user", "why": "sorted list of accepted timestamps per user with binary search (O(n log n)); returns a tuple",
                 "text": alt},
            ]}
