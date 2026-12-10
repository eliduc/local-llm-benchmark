# -*- coding: utf-8 -*-
"""Ordering and scheduling: a ranking from relative clues, a critical-path project with one
speed-up, and an exact two-worker schedule."""
from functools import lru_cache
from itertools import permutations, combinations

from .common import PEOPLE, ORDINAL, NUMWORD, Reject, footer, cap, join_and, traps, draw

# ----------------------------------------------------------------------------------------------
# Ranking from relative clues
# ----------------------------------------------------------------------------------------------


def rank_ok(cl, place):
    kind = cl[0]
    if kind == "before":
        return place[cl[1]] < place[cl[2]]
    if kind == "gap":
        return place[cl[2]] - place[cl[1]] == cl[3]
    if kind == "apart":
        return abs(place[cl[1]] - place[cl[2]]) == cl[3] + 1
    if kind == "notplace":
        return place[cl[1]] != cl[2]
    if kind == "place":
        return place[cl[1]] == cl[2]
    if kind == "top":
        return place[cl[1]] <= cl[2]
    if kind == "bottom":
        return place[cl[1]] > cl[2]
    if kind == "between":
        lo, hi = sorted((place[cl[1]], place[cl[3]]))
        return lo < place[cl[2]] < hi
    if kind == "notadj":
        return abs(place[cl[1]] - place[cl[2]]) != 1
    raise ValueError(kind)


def _rank_text(cl, names, n):
    kind = cl[0]
    A = names[cl[1]]
    if kind == "before":
        return "%s finished ahead of %s." % (A, names[cl[2]])
    if kind == "gap":
        if cl[3] == 1:
            return "%s finished immediately ahead of %s." % (A, names[cl[2]])
        return "%s finished exactly %s places ahead of %s." % (A, NUMWORD[cl[3]], names[cl[2]])
    if kind == "apart":
        return "Exactly %s finished between %s and %s." % ("one runner" if cl[3] == 1 else NUMWORD[cl[3]] + " runners",
                                                           A, names[cl[2]])
    if kind == "notplace":
        return "%s did not finish %s." % (A, ORDINAL[cl[2]])
    if kind == "place":
        return "%s finished %s." % (A, ORDINAL[cl[2]])
    if kind == "top":
        return "%s finished in the top %s." % (A, NUMWORD[cl[2]])
    if kind == "bottom":
        return "%s finished in the bottom %s." % (A, NUMWORD[n - cl[2]])
    if kind == "between":
        return "%s finished somewhere between %s and %s." % (names[cl[2]], A, names[cl[3]])
    if kind == "notadj":
        return "%s and %s did not finish in consecutive places." % (A, names[cl[2]])
    raise ValueError(kind)


def _rank_true(n, place):
    out = {}

    def add(*cl):
        out.setdefault(cl[0], []).append(cl)
    half = n // 2
    for a in range(n):
        for p in range(1, n + 1):
            if p != place[a]:
                add("notplace", a, p)
        add("place", a, place[a])
        if place[a] <= half:
            add("top", a, half)
        else:
            add("bottom", a, half)
        for b in range(n):
            if a == b:
                continue
            d = place[b] - place[a]
            if d > 0:
                add("before", a, b)
                add("gap", a, b, d)
            if a < b:
                if abs(d) >= 2 and abs(d) - 1 <= 3:
                    add("apart", a, b, abs(d) - 1)
                if abs(d) != 1:
                    add("notadj", a, b)
            for c in range(a + 1, n):
                if c != b and min(place[a], place[c]) < place[b] < max(place[a], place[c]):
                    add("between", a, b, c)
    return out


RANK_LEVELS = {
    1: dict(n=6, digits=3, max_place=0,
            weights=dict(before=5, gap=2, apart=2, notplace=2, top=1, bottom=1, between=3, notadj=2)),
    2: dict(n=7, digits=3, max_place=0,
            weights=dict(before=5, gap=1, apart=2, notplace=2, top=1, bottom=1, between=3, notadj=3)),
}
_RANK_STRENGTH = {"place": 0, "gap": 1, "apart": 2, "between": 3, "top": 4, "bottom": 4, "before": 5,
                  "notadj": 6, "notplace": 7}


def rank_solutions(n, clues, limit=None):
    out = []
    for perm in permutations(range(1, n + 1)):
        if all(rank_ok(cl, perm) for cl in clues):
            out.append(perm)
            if limit and len(out) >= limit:
                break
    return out


def _ranking_once(rng, level):
    cfg = RANK_LEVELS[level]
    n = cfg["n"]
    names = sorted(rng.sample(PEOPLE, n))
    place = list(range(1, n + 1))
    rng.shuffle(place)
    pools = _rank_true(n, place)
    weights = cfg["weights"]
    for kind in sorted(pools):
        rng.shuffle(pools[kind])
    alive = list(permutations(range(1, n + 1)))
    clues = []
    while len(alive) > 1:
        kinds = sorted(kd for kd in weights if pools.get(kd))
        if not kinds:
            raise Reject("pool exhausted")
        kind = rng.choices(kinds, [weights[kd] for kd in kinds])[0]
        cl = pools[kind].pop()
        nxt = [p for p in alive if rank_ok(cl, p)]
        if len(nxt) < len(alive):                      # only clues that add information
            clues.append(cl)
            alive = nxt
    order = list(clues)
    rng.shuffle(order)
    order.sort(key=lambda c: _RANK_STRENGTH[c[0]])
    for c in order:
        rest = [x for x in clues if x is not c]
        if len(rank_solutions(n, rest, limit=2)) == 1:
            clues = rest
    assert rank_solutions(n, clues) == [tuple(place)]
    if sum(c[0] == "gap" for c in clues) > 2 or len(clues) < n:
        raise Reject("too direct")
    rng.shuffle(clues)
    qs = sorted(rng.sample(range(n), cfg["digits"]))

    def answer(pl):
        return int("".join(str(pl[i]) for i in qs))
    expected = answer(place)
    ex = expected
    while ex == expected:
        ex = int("".join(str(x) for x in rng.sample(range(1, n + 1), len(qs))))
    cands = []
    for i in rng.sample(range(len(clues)), len(clues)):
        for s in rank_solutions(n, clues[:i] + clues[i + 1:], limit=8):
            if answer(s) != expected:
                cands.append((answer(s), "an order that satisfies every clue except clue %d" % (i + 1)))
                break
        if len(cands) >= 2:
            break
    cands.insert(1, (answer([n + 1 - p for p in place]), "places counted from the back (last = 1st)"))
    swapped = [(c[0], c[2], c[1]) + tuple(c[3:]) if c[0] in ("before", "gap") else c for c in clues]
    for s in rank_solutions(n, swapped, limit=4):
        if answer(s) != expected:
            cands.insert(2, (answer(s), "'ahead of' read as 'behind'"))
            break
    tr = traps(expected, cands)
    lines = ["%s runners - %s - finished a race; there were no ties." % (cap(NUMWORD[n]), join_and(names)), "",
             "Clues:"]
    for i, c in enumerate(clues):
        lines.append("%d. %s" % (i + 1, _rank_text(c, names, n)))
    lines += ["", "\"Ahead of\" means a better (smaller) finishing place.", "",
              "Question: write down the finishing places of %s, in this order, as one %d-digit number "
              "(for example, places %s would be written %d)."
              % (join_and([names[i] for i in qs]), len(qs), join_and([ORDINAL[int(ch)] for ch in str(ex)]), ex)]
    order_txt = ", ".join("%s %s" % (ORDINAL[p], names[place.index(p)]) for p in range(1, n + 1))
    kinds_used = {}
    for c in clues:
        kinds_used[c[0]] = kinds_used.get(c[0], 0) + 1
    fact = 1
    for i in range(2, n + 1):
        fact *= i
    return dict(
        verify_type="integer", expected=expected, code_digits=len(qs),
        prompt="\n".join(lines) + footer("integer"),
        params=dict(n=n, names=names, clues=[list(c) for c in clues], query=qs),
        traps=tr,
        estimate=dict(runners=n, clues=len(clues), clue_kinds=dict(sorted(kinds_used.items())),
                      brute_force_cases=fact),
        solution=("Of the %d possible finishing orders exactly one satisfies all clues (and every clue is needed):\n  %s"
                  % (fact, order_txt)),
    )


def ranking(rng, level):
    return draw(rng, lambda r: _ranking_once(r, level))


# ----------------------------------------------------------------------------------------------
# Critical path with one speed-up
# ----------------------------------------------------------------------------------------------

def cpm_length(dur, preds):
    """Project duration with unlimited parallelism; tasks are indexed in topological order."""
    fin = []
    for i, d in enumerate(dur):
        fin.append(d + max([fin[p] for p in preds[i]] or [0]))
    return max(fin)


def _cpm_paths(dur, preds):
    n = len(dur)
    succ = [[j for j in range(n) if i in preds[j]] for i in range(n)]
    out = []

    def walk(i, total):
        total += dur[i]
        if not succ[i]:
            out.append(total)
        for j in succ[i]:
            walk(j, total)
    for i in range(n):
        if not preds[i]:
            walk(i, 0)
    return sorted(out, reverse=True)


def _cpm_once(rng, level):
    n = rng.choice([9, 10])
    names = "ABCDEFGHIJ"[:n]
    sizes = [rng.choice([2, 3]), 3, rng.choice([2, 3])]
    sizes.append(n - sum(sizes))
    if sizes[-1] < 1 or sizes[-1] > 3:
        raise Reject("layers")
    layer, preds = [], []
    for li, sz in enumerate(sizes):
        for _ in range(sz):
            i = len(layer)
            if li == 0:
                preds.append([])
            else:
                prev = [j for j in range(i) if layer[j] == li - 1]
                older = [j for j in range(i) if layer[j] < li - 1]
                k = rng.choice([1, 2, 2])
                ps = set(rng.sample(prev, min(k, len(prev))))
                if older and rng.random() < 0.25:
                    ps.add(rng.choice(older))
                preds.append(sorted(ps))
            layer.append(li)
    succ_count = [sum(i in p for p in preds) for i in range(n)]
    if any(succ_count[i] == 0 and layer[i] < len(sizes) - 1 for i in range(n)):
        raise Reject("dangling task")
    dur = [rng.choice([4, 6, 8, 10, 12, 14]) for _ in range(n)]
    L = cpm_length(dur, preds)
    after = []
    for t in range(n):
        d2 = list(dur)
        d2[t] //= 2
        after.append(cpm_length(d2, preds))
    best = min(after)
    # tasks with zero slack
    fin = []
    for i, d in enumerate(dur):
        fin.append(d + max([fin[p] for p in preds[i]] or [0]))
    tail = [0] * n
    for i in reversed(range(n)):
        tail[i] = dur[i] + max([tail[j] for j in range(n) if i in preds[j]] or [0])
    crit = [i for i in range(n) if fin[i] - dur[i] + tail[i] == L]
    naive = L - max(dur[i] for i in crit) // 2
    paths = _cpm_paths(dur, preds)
    if not (naive < best < L):
        raise Reject("the obvious choice is optimal")
    if after.count(best) != 1:
        raise Reject("several best tasks")
    bt = after.index(best)
    if dur[bt] == max(dur[i] for i in crit):
        raise Reject("the longest critical task is the best choice")
    cands = [(naive, "halved the longest task on the critical path and assumed the whole saving is realised"),
             (L, "the project time without any speed-up"),
             (after[max(range(n), key=lambda i: (dur[i], -i))], "halved the longest task of the whole project"),
             (L - dur[bt], "removed the chosen task entirely instead of halving it")]
    tr = traps(best, cands)
    lines = ["A project consists of %s tasks. Each task takes the stated number of days and can start only when all "
             "of its prerequisites are finished; any number of tasks may run at the same time." % NUMWORD[n], ""]
    for i in range(n):
        lines.append("- %s: %d days, %s" % (names[i], dur[i],
                                           "no prerequisites" if not preds[i]
                                           else "after " + join_and([names[p] for p in preds[i]])))
    lines += ["", "Before the project starts you may choose exactly one task and halve its duration. "
              "What is the shortest possible time, in days, in which the whole project can then be finished?"]
    return dict(
        verify_type="integer", expected=best,
        prompt="\n".join(lines) + footer("integer"),
        params=dict(names=names, dur=dur, preds=preds),
        traps=tr,
        estimate=dict(tasks=n, paths=len(paths), longest_paths=paths[:3], unsped=L,
                      brute_force_cases=n * len(paths)),
        solution=("Without a speed-up the project takes %d days (longest chain). Project time after halving each "
                  "task in turn: %s. The best choice is task %s, giving %d days. Halving the longest task of the "
                  "critical chain looks as if it gave %d days, but another chain then becomes the longest, so that "
                  "saving is not realised."
                  % (L, ", ".join("%s:%d" % (names[i], after[i]) for i in range(n)), names[bt], best, naive)),
    )


def critpath(rng, level):
    return draw(rng, lambda r: _cpm_once(r, level), tries=200000)


# ----------------------------------------------------------------------------------------------
# Two workers, precedence constraints, minimum makespan (exact)
# ----------------------------------------------------------------------------------------------

def two_worker_opt(dur, preds, m=2):
    """Exact minimum makespan for non-preemptive jobs with precedence on m identical workers.
    Decisions are taken at time 0 and at completion times (every active schedule has that
    form), and a worker may deliberately wait."""
    n = len(dur)
    full = (1 << n) - 1
    pm = [sum(1 << p for p in ps) for ps in preds]

    @lru_cache(maxsize=None)
    def f(done, running):
        if done == full:
            return 0
        busy = 0
        for _, t in running:
            busy |= 1 << t
        avail = [i for i in range(n) if not ((done | busy) >> i) & 1 and pm[i] & ~done == 0]
        free = m - len(running)
        best = 10 ** 9
        opts = [()]
        for r in range(1, free + 1):
            opts += list(combinations(avail, r))
        for S in opts:
            run = list(running) + [(dur[i], i) for i in S]
            if not run:
                continue
            dt = min(r for r, _ in run)
            d2, nr = done, []
            for r, t in run:
                if r == dt:
                    d2 |= 1 << t
                else:
                    nr.append((r - dt, t))
            best = min(best, dt + f(d2, tuple(sorted(nr))))
        return best

    return f(0, ())


def greedy_makespan(dur, preds, key, m=2):
    """List scheduling without deliberate waiting: whenever a worker is free, the available job
    with the smallest key starts."""
    n = len(dur)
    done, started, running, t = set(), set(), [], 0
    while len(done) < n:
        avail = sorted((i for i in range(n) if i not in started and all(p in done for p in preds[i])), key=key)
        while len(running) < m and avail:
            i = avail.pop(0)
            started.add(i)
            running.append((t + dur[i], i))
        running.sort()
        t, i = running.pop(0)
        done.add(i)
        while running and running[0][0] == t:
            done.add(running.pop(0)[1])
    return t


def _twoworker_once(rng, level):
    n = 9
    names = "ABCDEFGHI"[:n]
    dur = [rng.randint(2, 9) for _ in range(n)]
    preds = []
    for i in range(n):
        if i < 2:
            preds.append([])
            continue
        k = rng.choice([0, 1, 1, 1, 2])
        preds.append(sorted(rng.sample(range(i), min(k, i))))
    nedges = sum(len(p) for p in preds)
    if not 6 <= nedges <= 9:
        raise Reject("edges")
    # drop transitively implied prerequisites so the listing is clean
    anc = []
    for i in range(n):
        s = set()
        for p in preds[i]:
            s |= {p} | anc[p]
        anc.append(s)
    for i in range(n):
        if any(p in anc[q] for p in preds[i] for q in preds[i] if q != p):
            raise Reject("redundant prerequisite")
    total = sum(dur)
    cp = cpm_length(dur, preds)
    lb = max(cp, -(-total // 2))
    opt = two_worker_opt(dur, preds)
    tail = [0] * n
    for i in reversed(range(n)):
        tail[i] = dur[i] + max([tail[j] for j in range(n) if i in preds[j]] or [0])
    g_lpt = greedy_makespan(dur, preds, key=lambda i: (-dur[i], i))
    g_abc = greedy_makespan(dur, preds, key=lambda i: i)
    g_tail = greedy_makespan(dur, preds, key=lambda i: (-tail[i], i))
    if not (lb < opt < min(g_lpt, g_abc, g_tail)):
        raise Reject("a simple bound or a simple greedy rule already gives the optimum")
    cands = [(lb, "the lower bound max(longest chain, half the total work), which no schedule attains"),
             (g_lpt, "greedy: whenever a worker is free, start the longest available job"),
             (g_abc, "greedy: whenever a worker is free, start the next available job in listed order"),
             (g_tail, "greedy: start the job heading the longest remaining chain")]
    tr = traps(opt, cands)
    lines = ["A workshop has exactly two workers and %s jobs to do. Each job needs one worker for the stated number "
             "of hours without interruption, a worker does one job at a time, and either worker can do any job. "
             "Some jobs cannot start before certain other jobs are completely finished:" % NUMWORD[n], ""]
    for i in range(n):
        lines.append("- %s: %d hours%s" % (names[i], dur[i],
                                           "" if not preds[i] else ", after " + join_and([names[p] for p in preds[i]])))
    lines += ["", "What is the smallest number of hours after which all %s jobs can be finished?" % NUMWORD[n]]
    return dict(
        verify_type="integer", expected=opt,
        prompt="\n".join(lines) + footer("integer"),
        params=dict(names=names, dur=dur, preds=preds, workers=2),
        traps=tr,
        estimate=dict(jobs=n, precedence_edges=nedges, total_work=total, longest_chain=cp, simple_lower_bound=lb,
                      greedy_longest_first=g_lpt, greedy_listed_order=g_abc, greedy_longest_chain=g_tail,
                      optimum=opt, brute_force_cases="all active schedules (exact DP over job sets)"),
        solution=("Exact search over all schedules (state = set of finished jobs + jobs in progress) gives a minimum "
                  "of %d hours. The simple lower bound max(longest chain %d, half of total work %d -> %d) = %d is not "
                  "attainable, and the obvious greedy rules need %d (longest job first) and %d (listed order) hours."
                  % (opt, cp, total, -(-total // 2), lb, g_lpt, g_abc)),
    )


def twoworker(rng, level):
    return draw(rng, lambda r: _twoworker_once(r, level), tries=400000)
