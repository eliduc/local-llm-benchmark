"""c19 - algorithm (hard): cheapest chain of shifts covering [0, T) with a mandatory handover overlap.

A DP over shifts sorted by end time whose inner minimum must come from a data structure
(monotonic stack + binary search, a heap swept by start time, or a segment tree). The O(n^2) DP
is correct and is what most first attempts look like; the scale case stops it. That part is the
same in every instance.

What the seed decides - every item reaches the prompt, and all but the first two change what a
correct function has to do:
  name       the function
  place      what is being staffed (a control room, a help desk, ...)
  tuple      a shift is (start, end, cost), (cost, start, end) or (start, length, cost)
  handover   the next shift starts at least H before the previous one ends (next.start + H <=
             previous.end), or MORE than H before it (next.start + H < previous.end)
  fee        nothing, or a fixed fee for every handover of a roster
  no roster  the function returns -1, or None
  example    five seeded shifts whose answer differs between H = 1 and H = 2 and needs a handover

The hidden cases are designed as (start, end, cost) triples and written in the instance's own
tuple form. Every designed case with H >= 1 is asked a second time with H one smaller, so that the
"more than H" instances see the same chains at their boundary as the "at least H" ones. build()
asserts for every seed that the reference agrees with an exhaustive search (small cases) and with
the quadratic DP, that two other algorithms give the same two scale answers, that each wrong answer
that is not merely slow gets a small case wrong, and that the slow ones get all of them right.
"""
from lib import harness as H

REF = '''\
from bisect import <<BISECT>>


def <<FN>>(shifts, T, H):
<<NORM>>    ends, costs = [], []          # chains by last end time; costs strictly increase with the end
    best = None
    for start, end, cost in sorted(shifts, key=lambda s: s[1]):
        if start == 0:
            total = cost<<FEE0>>
        else:
            k = <<BISECT>>(ends, start<<PLUS_H>>)       # cheapest chain that ends late enough for the handover
            if k == len(ends):
                continue
            total = costs[k] + cost<<FEE>>
        if end >= T and (best is None or total < best):
            best = total
        while costs and costs[-1] >= total:        # a later end at no higher cost dominates
            ends.pop()
            costs.pop()
        ends.append(end)
        costs.append(total)
    return <<FAIL>> if best is None else best
'''

# the textbook DP, quadratic
QUADRATIC = '''\
def <<FN>>(shifts, T, H):
<<NORM>>    order = sorted(shifts, key=lambda s: s[1])
    INF = float("inf")
    dp = [INF] * len(order)
    best = INF
    for i, (start, end, cost) in enumerate(order):
        if start == 0:
            dp[i] = cost
        else:
            prev = INF
            for j in range(i):
                if order[j][1] <<CMP>> start + H and dp[j] < prev:
                    prev = dp[j]
            dp[i] = prev + cost<<FEE>>
        if end <<ENDCMP>> T and dp[i] < best:
            best = dp[i]
    return <<FAIL>> if best == INF else best
'''

# classic greedy for interval covering: always extend as far as possible, ignore the costs
GREEDY = '''\
def <<FN>>(shifts, T, H):
<<NORM>>    first = [s for s in shifts if s[0] == 0]
    if not first:
        return <<FAIL>>
    cur = max(first, key=lambda s: (s[1], -s[2]))
    total, reach = cur[2], cur[1]
    while reach < T:
        nxt = [s for s in shifts if s[0] + H <<LE>> reach and s[1] > reach]
        if not nxt:
            return <<FAIL>>
        cur = max(nxt, key=lambda s: (s[1], -s[2]))
        total += cur[2]<<FEE>>
        reach = cur[1]
    return total
'''

# The right idea half done: only chains that no other chain makes useless are kept (ends and costs
# both increasing) - but the list is SEARCHED step by step from its cheap end. On random shifts
# that list stays tiny (0.34 s on the first release's scale input); on a staircase it does not.
PRUNED_LINEAR = '''\
def <<FN>>(shifts, T, H):
<<NORM>>    chains = []                   # (end, cost): ends increasing, costs increasing
    best = None
    for start, end, cost in sorted(shifts, key=lambda s: s[1]):
        if start == 0:
            total = cost
        else:
            total = None
            for e, c in chains:   # the cheapest chain first; the first one that reaches far enough wins
                if e <<CMP>> start + H:
                    total = c + cost<<FEE>>
                    break
            if total is None:
                continue
        if end >= T and (best is None or total < best):
            best = total
        while chains and chains[-1][1] >= total:
            chains.pop()
        chains.append((end, total))
    return <<FAIL>> if best is None else best
'''

# The O(n^2) DP with its inner loop moved into C: min() over a slice of the DP table.
SLICE_MIN = '''\
from bisect import <<BISECT>>


def <<FN>>(shifts, T, H):
<<NORM>>    order = sorted(shifts, key=lambda s: s[1])
    ends = [s[1] for s in order]
    INF = float("inf")
    dp = [INF] * len(order)
    best = INF
    for i, (start, end, cost) in enumerate(order):
        if start == 0:
            dp[i] = cost
        else:
            lo = <<BISECT>>(ends, start + H)
            if lo < i:
                dp[i] = min(dp[lo:i]) + cost<<FEE>>
        if end >= T and dp[i] < best:
            best = dp[i]
    return <<FAIL>> if best == INF else best
'''

# ---- other CORRECT answers (accept/): different O(n log n) algorithms that must pass as well ----
# Shortest-path view: shifts sorted by start, a heap of chains by cost; every shift is pushed once.
ALT_HEAP_SWEEP = '''\
import heapq


def <<FN>>(shifts, T, H):
<<NORM>>    order = sorted(shifts)                       # by start
    n = len(order)
    heap = []                                    # (cost of the chain, end of its last shift)
    ptr = 0
    while ptr < n and order[ptr][0] == 0:
        heapq.heappush(heap, (order[ptr][2], order[ptr][1]))
        ptr += 1
    reach = -1
    while heap:
        cost, end = heapq.heappop(heap)
        if end >= T:
            return cost
        if end <= reach:
            continue                             # a cheaper chain already reaches at least this far
        reach = end
        while ptr < n and order[ptr][0] + H <<LE>> end:
            s, e, c = order[ptr]
            if e > end:
                heapq.heappush(heap, (cost + c<<FEE>>, e))
            ptr += 1
    return <<FAIL>>
'''

# The DP with its range minimum taken from an iterative segment tree over the distinct end times.
ALT_SEGMENT_TREE = '''\
from bisect import <<BISECT>>


def <<FN>>(shifts, T, H):
<<NORM>>    INF = float("inf")
    ends = sorted(set(e for _, e, _ in shifts))
    pos = {e: i for i, e in enumerate(ends)}
    n = len(ends)
    size = 1
    while size < max(n, 1):
        size *= 2
    tree = [INF] * (2 * size)

    def update(i, v):
        i += size
        if v < tree[i]:
            tree[i] = v
            i //= 2
            while i:
                tree[i] = min(tree[2 * i], tree[2 * i + 1])
                i //= 2

    def query(l, r):                             # minimum over positions l .. r-1
        res = INF
        l += size
        r += size
        while l < r:
            if l & 1:
                res = min(res, tree[l])
                l += 1
            if r & 1:
                r -= 1
                res = min(res, tree[r])
            l //= 2
            r //= 2
        return res

    best = INF
    for s, e, c in sorted(shifts, key=lambda x: (x[1], x[0])):
        total = c if s == 0 else query(<<BISECT>>(ends, s + H), n) + c<<FEE>>
        if total < INF:
            update(pos[e], total)
            if e >= T:
                best = min(best, total)
    return <<FAIL>> if best == INF else int(best)
'''

SCALE = '''\
def _T_shift(start, end, cost):                          # this instance's form of a shift
    return <<TUPLE>>

def _T_scale_shifts():
    nxt = _T_lcg(<<SEED>>).__next__
    T = 10 ** 9
    out = []
    for i in range(<<N>>):
        long_shift = nxt() % 2 == 0
        length = 1 + nxt() % (T // 3 if long_shift else T // 200)
        start = 0 if i % 3000 == 0 else nxt() % T
        out.append(_T_shift(start, start + length, 1 + length // 400000 + nxt() % 3000))
    return out, T
_T_shifts, _T_T = _T_scale_shifts()

def _T_stair_shifts():
    # A staircase: half of the shifts start at 0 and end one after the other, each a little dearer
    # than the one before, so none of them makes another one useless. The other half start somewhere
    # in the middle of the staircase and run to the end of the period. An answer that looks for the
    # best earlier chain step by step - from either end of the staircase - walks over thousands of
    # steps for every one of them.
    nxt = _T_lcg(<<SEED2>>).__next__
    half = <<N2>> // 2
    out, end, cost = [], 0, 0
    for _ in range(half):
        end += 1 + nxt() % 3
        cost += 1 + nxt() % 3
        out.append(_T_shift(0, end, cost))
    T = end + 1000000
    for _ in range(half):
        start = end * 3 // 10 + nxt() % (end * 4 // 10)
        out.append(_T_shift(start, T + nxt() % 1000, 10000000 + nxt() % 1000))
    for i in range(len(out) - 1, 0, -1):                 # no particular order in the list
        j = nxt() % (i + 1)
        out[i], out[j] = out[j], out[i]
    return out, T
_T_stair, _T_stair_T = _T_stair_shifts()
'''

FUNCTIONS = ["min_cover_cost", "cheapest_roster", "min_roster_cost", "roster_cost"]
PLACES = ["a control room", "a help desk", "a guard post", "a reception desk"]
# tuple form -> (how the prompt shows it, the line that turns it into (start, end, cost), the scale generator's tuple)
LAYOUTS = {
    "start_end_cost": ("(start, end, cost)", "", "(start, end, cost)"),
    "cost_start_end": ("(cost, start, end)", "    shifts = [(start, end, cost) for cost, start, end in shifts]\n", "(cost, start, end)"),
    "start_length_cost": ("(start, length, cost)", "    shifts = [(start, start + length, cost) for start, length, cost in shifts]\n",
                          "(start, end - start, cost)"),
}


def brute(shifts, T, H, strict, fee):
    """Every chain allowed by the definition (no shift used twice), cheapest first-principles answer;
    None when there is none. `shifts` are (start, end, cost)."""
    best = None
    n = len(shifts)

    def extend(last, used, cost):
        nonlocal best
        if best is not None and cost >= best:
            return
        if shifts[last][1] >= T:
            best = cost
            return
        for j in range(n):
            gap = shifts[last][1] - shifts[j][0] - H            # how much longer than H the overlap is
            if j not in used and (gap > 0 if strict else gap >= 0):
                extend(j, used | {j}, cost + shifts[j][2] + fee)
    for i in range(n):
        if shifts[i][0] == 0:
            extend(i, {i}, shifts[i][2])
    return best


def build(rng):
    name = rng.choice(FUNCTIONS)
    place = rng.choice(PLACES)
    layout = rng.choice(sorted(LAYOUTS))
    strict = rng.random() < 0.5
    fee = rng.choice([0, 0, 2, 3, 5, 7])
    fail = rng.choice(["-1", "None"])
    shown, norm, scale_tuple = LAYOUTS[layout]
    fail_value = {"-1": -1, "None": None}[fail]

    def program(template, strict_=strict, fee_=fee, fee0=0, fail_=fail, norm_=norm, plus_h=" + H", endcmp=">="):
        return H.fill(template, FN=name, NORM=norm_, BISECT="bisect_right" if strict_ else "bisect_left",
                      CMP=">" if strict_ else ">=", LE="<" if strict_ else "<=", ENDCMP=endcmp, PLUS_H=plus_h,
                      FEE=" + %d" % fee_ if fee_ else "", FEE0=" + %d" % fee0 if fee0 else "", FAIL=fail_)

    def written(shifts):
        """(start, end, cost) triples in this instance's tuple form."""
        return [{"start_end_cost": (s, e, c), "cost_start_end": (c, s, e), "start_length_cost": (s, e - s, c)}[layout]
                for s, e, c in shifts]

    ref = program(REF)
    fn = H.exec_source(ref)[name]
    quad = H.exec_source(program(QUADRATIC))[name]

    cases = []

    def add(label, shifts, T, Hh, exhaustive=True):
        want = fn(written(shifts), T, Hh)
        assert want == quad(written(shifts), T, Hh), label
        if exhaustive:
            found = brute(list(shifts), T, Hh, strict, fee)
            assert want == (fail_value if found is None else found), label
        cases.append({"label": label, "args": (written(shifts), T, Hh), "want": want})
        return want != fail_value

    designed = [
        ("no shifts", [], 10, 0),
        ("one shift covers everything", [(0, 10, 7)], 10, 3),
        ("one shift ends too early", [(0, 9, 7)], 10, 0),
        ("no shift starts at 0", [(1, 10, 1), (2, 20, 1)], 10, 0),
        ("touching shifts, H = 0", [(0, 5, 2), (5, 10, 3)], 10, 0),
        ("one time unit of overlap, H = 0", [(0, 6, 2), (5, 10, 3)], 10, 0),
        ("touching shifts, H = 1", [(0, 5, 2), (5, 10, 3)], 10, 1),
        ("overlap exactly H", [(0, 6, 2), (4, 10, 3)], 10, 2),
        ("overlap one short of H", [(0, 6, 2), (5, 10, 3)], 10, 2),
        ("overlap one more than H", [(0, 6, 2), (3, 10, 3)], 10, 2),
        ("cheap chain beats one expensive shift", [(0, 10, 100), (0, 4, 1), (3, 8, 1), (7, 10, 1)], 10, 1),
        ("expensive shift beats a long cheap-looking chain", [(0, 10, 5), (0, 4, 2), (3, 8, 2), (7, 10, 2)], 10, 1),
        ("greedy by reach is wrong", [(0, 6, 10), (0, 5, 1), (4, 10, 1), (5, 10, 1)], 10, 1),
        ("the handover can force a detour", [(0, 5, 1), (4, 10, 1), (2, 7, 1), (4, 9, 50), (6, 10, 1)], 10, 2),
        ("zero-cost shifts", [(0, 3, 0), (2, 6, 0), (5, 10, 4), (0, 10, 9)], 10, 1),
        ("shift ending exactly at T", [(0, 4, 3), (2, 10, 3), (2, 11, 9)], 10, 2),
        ("gap in coverage", [(0, 4, 1), (5, 10, 1), (6, 12, 1)], 10, 0),
        ("duplicates and nested shifts", [(0, 8, 4), (0, 8, 4), (2, 5, 1), (6, 10, 4), (7, 10, 2), (1, 9, 1)], 10, 1),
        ("H larger than every shift", [(0, 4, 1), (3, 8, 1), (7, 12, 1)], 10, 9),
        ("a chain of four against two dearer shifts", [(0, 4, 1), (2, 7, 1), (5, 10, 1), (8, 13, 1), (0, 8, 9), (6, 13, 9)], 13, 2),
    ]
    for label, shifts, T, Hh in designed:
        add(label, shifts, T, Hh)
        if Hh >= 1:                            # the same chains at the boundary of the other handover rule
            add(label + " - asked again with H one smaller", shifts, T, Hh - 1)
    n_feasible = n_infeasible = 0
    while n_feasible + n_infeasible < 34:
        T = rng.randint(6, 20)
        shifts = []
        for _ in range(rng.randint(3, 8)):
            s = 0 if rng.random() < 0.35 else rng.randrange(0, T)
            shifts.append((s, s + rng.randint(max(1, T // 4), T // 2 + 3), rng.randint(0, 9)))
        Hh = rng.choice([0, 0, 1, 2, 3])
        feasible = fn(written(shifts), T, Hh) != fail_value
        if not feasible and n_infeasible >= 8:
            continue                       # keep at most 8 infeasible random cases
        add("random %d" % (n_feasible + n_infeasible + 1), shifts, T, Hh)
        n_feasible += feasible
        n_infeasible += not feasible
    n_mid = lost = 0
    while n_mid < 6:                           # mid-size, checked against the quadratic DP only
        T = 300
        shifts = []
        for _ in range(60):
            s = 0 if rng.random() < 0.1 else rng.randrange(0, T)
            shifts.append((s, s + rng.randint(5, 90), rng.randint(1, 50)))
        Hh = rng.choice([0, 3, 10])
        if fn(written(shifts), T, Hh) == fail_value and lost >= 1:
            continue                       # at most one mid-size case without a roster
        n_mid += 1
        ok = add("random mid-size %d" % n_mid, shifts, T, Hh, exhaustive=False)
        n_feasible += ok
        lost += not ok
    assert n_feasible >= 31, n_feasible

    # Two scale inputs under one time limit: random shifts, and a staircase (see SCALE). CPU seconds
    # on the grading host (2026-12-05, limit 10 s): reference 0.3, heap sweep 0.5, segment tree 1.9;
    # O(n^2) double loop: hundreds; min() over a slice of the DP table: 19 on the random input alone
    # (1.9x - too close to call) and 108 with the staircase; pruned list searched step by step: 0.3
    # on the random input (it PASSED the first release) and 79 with the staircase.
    N, Hs = 150000, 250000
    N2, Hs2 = 150000, 2
    setup = H.fill(SCALE, SEED=rng.randrange(1, 10 ** 9), N=N, SEED2=rng.randrange(1, 10 ** 9), N2=N2, TUPLE=scale_tuple)
    ns = H.run_scale_setup(setup)
    big = fn(ns["_T_shifts"], ns["_T_T"], Hs)
    stair = fn(ns["_T_stair"], ns["_T_stair_T"], Hs2)
    assert big != fail_value and big > 0 and stair != fail_value and stair > 10000000
    heap_sweep, segment_tree = program(ALT_HEAP_SWEEP), program(ALT_SEGMENT_TREE)
    for alt in (heap_sweep, segment_tree):                    # two independent algorithms agree on both inputs
        other = H.exec_source(alt)[name]
        assert (other(ns["_T_shifts"], ns["_T_T"], Hs), other(ns["_T_stair"], ns["_T_stair_T"], Hs2)) == (big, stair)
        assert not H.failed_cases(alt, name, cases)
    scale = H.scale_block("scale case (%d random shifts, then a staircase of %d shifts)" % (N, N2), setup,
                          "(%s(_T_shifts, _T_T, %d), %s(_T_stair, _T_stair_T, %d))" % (name, Hs, name, Hs2),
                          "tuple(_T_got) == (%d, %d)" % (big, stair))

    # the example: five shifts whose cheapest roster differs between H = 1 and H = 2, needs a handover
    # with H = 1 and exists with H = 2
    for _ in range(20000):
        ex = [(0, rng.randint(3, 7), rng.randint(1, 6)), (0, 12, rng.randint(8, 30))]
        for _ in range(3):
            s = rng.randint(1, 9)
            ex.append((s, min(12, s + rng.randint(3, 8)), rng.randint(1, 7)))
        rng.shuffle(ex)
        one, two = brute(ex, 12, 1, strict, fee), brute(ex, 12, 2, strict, fee)
        single = min(c for s, e, c in ex if s == 0 and e >= 12)
        if one is not None and two is not None and one != two and one < single:
            break
    else:
        raise AssertionError("no example found")
    ex = written(ex)
    assert (fn(ex, 12, 1), fn(ex, 12, 2)) == (one, two)

    fields = {
        "start_end_cost": "`shifts` is a list of `(start, end, cost)` tuples of integers with `0 <= start < end` and "
                          "`cost >= 0`; a shift covers the half-open interval `[start, end)`.",
        "cost_start_end": "`shifts` is a list of `(cost, start, end)` tuples of integers with `cost >= 0` and "
                          "`0 <= start < end`; a shift covers the half-open interval `[start, end)`.",
        "start_length_cost": "`shifts` is a list of `(start, length, cost)` tuples of integers with `start >= 0`, "
                             "`length >= 1` and `cost >= 0`; a shift covers the half-open interval `[start, end)` "
                             "with `end = start + length`.",
    }[layout]
    if strict:
        handover = ("- every following shift starts MORE than `H` time units before the shift before it ends, so that "
                    "the two overlap for longer than `H`: `next.start + H < previous.end`;\n")
        zero_note = "(Even with `H = 0` a shift may not start exactly when the previous one ends: the two must overlap.)"
    else:
        handover = ("- every following shift starts at least `H` time units before the shift before it ends, so that "
                    "a handover of length `H` is possible: `next.start + H <= previous.end`;\n")
        zero_note = "(With `H = 0` a shift may start exactly when the previous one ends.)"
    if fee:
        cost_rule = ("The cost of a roster is the sum of the costs of its shifts plus a handover fee of %d for every "
                     "handover: a roster of k shifts has k - 1 handovers and pays the fee k - 1 times." % fee)
    else:
        cost_rule = "The cost of a roster is the sum of the costs of its shifts."
    # The sentence "The shifts of a roster need not be in order of start ..." (added 2026-12-09 after the
    # audit of the pilot: two models spent their budget on this question). It is true under every set of
    # rules: if a shift of a roster starts before the shift in front of it, the shift in front of it can be
    # left out - the next one starts early enough for the handover with the shift before that one
    # (next.start < front.start and front.start + H <= before.end), the first shift is never the one left
    # out (no shift starts before 0), and costs and the fee are not negative. brute() above takes every
    # chain the definition allows, in any order of start, and build() holds the reference against it.
    prompt = (
        "Write a Python function `%s(shifts, T, H)` that finds the cheapest way to staff %s "
        "for the whole period `[0, T)`.\n\n"
        "%s The same shift may be listed "
        "more than once. `T >= 1` and `H >= 0` are integers.\n\n"
        "A *roster* is a sequence of shifts `s1, s2, ..., sk` (k >= 1) from the list such that\n"
        "- the first shift starts at time 0;\n"
        "%s"
        "- the last shift ends at or after `T`.\n\n"
        "%s Return the minimum cost over all "
        "rosters, or `%s` if no roster exists. %s "
        "The shifts of a roster need not be in order of start, but a later shift never needs to start "
        "before an earlier one: among the cheapest rosters there is always one whose shifts are in "
        "order of start.\n\n"
        "Example: `%s(%r, 12, 1)` returns `%d`; with `H = 2` instead of 1 it returns `%d`.\n\n"
        "Performance: there can be 150,000 shifts with end times up to 10**9, many of them overlapping "
        "thousands of others. A dynamic programme that looks at every earlier shift for each shift is "
        "too slow; the running time must be about O(n log n). This is tested.\n\n"
        % (name, place, fields, handover, cost_rule, fail, zero_note, name, ex, one, two)
    ) + H.footer_python("`%s`" % name)

    asserts = H.py_prelude() + H.cases_block(name, cases) + scale
    other_fail = "None" if fail == "-1" else "-1"
    wrong = [
        {"label": "greedy_farthest_reach", "why": "interval-cover greedy (extend as far as possible), ignoring costs",
         "text": program(GREEDY)},
        {"label": "no_handover", "why": "ignores H: a shift may start any time %s the previous end" % ("before" if strict else "up to"),
         "text": program(REF, plus_h="")},
        {"label": "handover_boundary",
         "why": ("accepts next.start + H <= previous.end (an overlap of exactly H), the prompt asks for more than H" if strict
                 else "requires next.start + H < previous.end (an overlap of exactly H refused)"),
         "text": program(QUADRATIC, strict_=not strict)},
        {"label": "must_pass_T", "why": "last shift must end strictly after T", "text": program(QUADRATIC, endcmp=">")},
        {"label": "no_roster_value", "why": "returns %s instead of %s when no roster exists" % (other_fail, fail),
         "text": program(REF, fail_=other_fail)},
    ]
    if fee:
        wrong += [
            {"label": "no_handover_fee", "why": "the handover fee of %d is not charged" % fee, "text": program(REF, fee_=0)},
            {"label": "fee_per_shift", "why": "the fee is charged for every shift, the first one included (k times instead of k - 1)",
             "text": program(REF, fee0=fee)},
        ]
    if norm:
        wrong.append({"label": "shift_fields_misread", "why": "reads every shift as (start, end, cost) although the prompt gives %s" % shown,
                      "text": program(REF, norm_="")})
    wrong += [
        {"label": "quadratic_dp", "why": "correct DP, but O(n^2): scans all earlier shifts for each shift",
         "text": program(QUADRATIC), "expect": "TimeLimit"},
        {"label": "dp_slice_minimum", "why": "correct DP, O(n^2) at C speed: min() over a slice of the DP table for each shift",
         "text": program(SLICE_MIN), "expect": "TimeLimit"},
        {"label": "pruned_list_linear_search", "why": "correct, keeps only the useful chains but searches them step by step: quadratic on a staircase of chains",
         "text": program(PRUNED_LINEAR), "expect": "TimeLimit"},
    ]
    for w in wrong:                 # the three slow answers are CORRECT on every small case: only the time limit stops them
        caught = H.failed_cases(w["text"], name, cases)
        assert bool(caught) == (w.get("expect") != "TimeLimit"), (w["label"], caught)
    assert all(w["text"] != ref for w in wrong)
    return {"title": "Cheapest roster with handover overlap", "group": "algorithmic", "category": "algorithm",
            "difficulty": 5,
            "measures": "DP over intervals with a range-minimum that needs a data structure, the stated handover boundary and cost rule, infeasibility, O(n log n)",
            "prompt": prompt, "verify_type": "python", "data": {"asserts": asserts},
            "ref": ref, "wrong": wrong, "_rules": {"tuple": layout, "more_than_h": strict, "handover_fee": fee, "no_roster": fail},
            "accept": [
                {"label": "heap_sweep", "why": "shortest-path formulation: shifts sorted by start, a heap of chains by cost",
                 "text": heap_sweep},
                {"label": "segment_tree", "why": "the DP with a segment tree over the end times for the range minimum",
                 "text": segment_tree},
            ]}
