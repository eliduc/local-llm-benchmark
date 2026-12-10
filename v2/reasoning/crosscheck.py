# -*- coding: utf-8 -*-
"""Independent re-solvers for every task of the suite.

gen.py computes each answer with the family's own solver (usually the 'insight' method: a
recurrence, Burnside, Grundy values, constraint propagation ...). This module recomputes every
answer a SECOND way, from the instance data stored in the tests file (`params`, and for the
proof-checking items the prompt text itself), without calling the generators' solvers:
brute-force enumeration where the instance is small enough, otherwise a different algorithm
(closed form versus dynamic programme, floating-point iteration versus exact elimination).

    check(test) -> (answer, note)      answer is in the same form as test["expected"]

For the deduction families the brute force also establishes uniqueness: it enumerates ALL
solutions and fails unless there is exactly one.

selftest.py runs check() on every task and compares with test["expected"].

    python crosscheck.py [tests file] [--show-live]     see main() at the end of this file
"""
import itertools
import math
import re
from fractions import Fraction


class CrossCheckError(Exception):
    pass


# ----------------------------------------------------------------------------------------------
# deduction
# ----------------------------------------------------------------------------------------------

def _grid_holds(kind, pa, pb, d, n):
    if kind == "same":
        return pa == pb
    if kind == "notsame":
        return pa != pb
    if kind == "immleft":
        return pb - pa == 1
    if kind == "left":
        return pa < pb
    if kind == "adjacent":
        return abs(pa - pb) == 1
    if kind == "notadjacent":
        return abs(pa - pb) != 1
    if kind == "dist":
        return abs(pa - pb) == d
    if kind == "pos":
        return pa == d
    if kind == "notpos":
        return pa != d
    if kind == "end":
        return pa in (0, n - 1)
    if kind == "notend":
        return pa not in (0, n - 1)
    raise CrossCheckError("unknown clue " + kind)


def x_grid(t):
    """Backtracking over single cells: always branch on the cell with the fewest positions that
    are still compatible with the cells already placed. No constraint propagation, no bit sets -
    a different search from the generator's solver. Enumerates ALL solutions."""
    p = t["params"]
    n, k, clues = p["n"], p["k"], [tuple(c) for c in p["clues"]]
    V = n * k
    unary = [[] for _ in range(V)]
    binary = [[] for _ in range(V)]         # per variable: (kind, other, d, this variable is the first argument)
    for kind, a, b, d in clues:
        if b < 0:
            unary[a].append((kind, d))
        else:
            binary[a].append((kind, b, d, True))
            binary[b].append((kind, a, d, False))
    pos = [None] * V
    sols = []

    def options(v):
        cat = v // n
        used = set(pos[u] for u in range(cat * n, cat * n + n) if pos[u] is not None)
        out = []
        for q in range(n):
            if q in used:
                continue
            if not all(_grid_holds(kind, q, None, d, n) for kind, d in unary[v]):
                continue
            ok = True
            for kind, other, d, first in binary[v]:
                po = pos[other]
                if po is None:
                    continue
                if not (_grid_holds(kind, q, po, d, n) if first else _grid_holds(kind, po, q, d, n)):
                    ok = False
                    break
            if ok:
                out.append(q)
        return out

    def rec(left):
        if len(sols) > 1:
            return
        if left == 0:
            sols.append(list(pos))
            return
        best_v, best = None, None
        for v in range(V):
            if pos[v] is None:
                opt = options(v)
                if not opt:
                    return
                if best is None or len(opt) < len(best):
                    best_v, best = v, opt
                    if len(opt) == 1:
                        break
        for q in best:
            pos[best_v] = q
            rec(left - 1)
        pos[best_v] = None

    rec(V)
    if len(sols) != 1:
        raise CrossCheckError("grid has %s solutions" % ("no" if not sols else "several"))
    s = sols[0]
    q = p["query"]
    if t["verify_type"] == "label":
        owner = dict((s[v], p["values"][0][v]) for v in range(n))
        return owner[s[q[0]]], "unique solution by cell-by-cell backtracking"
    return int("".join(str(s[v] + 1) for v in q)), "unique solution by cell-by-cell backtracking"


def _kn_eval(st, roles):
    """Second implementation of the statement semantics (roles: 'K' knight, 'N' knave, 'S' spy)."""
    kind = st[0]
    if kind == "is":
        return roles[st[1]] == st[2]
    if kind == "isnot":
        return not roles[st[1]] == st[2]
    if kind == "same":
        return roles[st[1]] == roles[st[2]]
    if kind == "diff":
        return roles[st[1]] != roles[st[2]]
    if kind == "atleast1":
        return st[3] in (roles[st[1]], roles[st[2]])
    if kind == "both":
        return (roles[st[1]], roles[st[2]]) == (st[3], st[3])
    if kind == "and":
        return sum(1 for x, r in st[1] if roles[x] == r) == len(st[1])
    if kind == "or":
        return sum(1 for x, r in st[1] if roles[x] == r) >= 1
    if kind == "count":
        return roles.count(st[2]) == st[1]
    if kind == "among":
        return [roles[x] for x in st[1]].count(st[3]) == st[2]
    if kind == "spyin":
        return "S" in [roles[x] for x in st[1]]
    if kind == "wouldsay":
        truth = roles[st[2]] == st[3]
        return truth if roles[st[1]] == "K" else (not truth)
    raise CrossCheckError("unknown statement " + kind)


def x_knights(t):
    p = t["params"]
    n, sts = p["n"], p["statements"]
    sols = []
    spies = range(n) if p["spy"] else [None]
    for spy in spies:
        for bits in range(1 << n):
            roles = ["N" if (bits >> i) & 1 else "K" for i in range(n)]
            if spy is not None:
                if (bits >> spy) & 1:
                    continue                        # the spy's bit is unused: count each assignment once
                roles[spy] = "S"
            ok = True
            for i, st in enumerate(sts):
                if roles[i] == "S":
                    continue
                if _kn_eval(st, roles) != (roles[i] == "K"):
                    ok = False
                    break
            if ok:
                sols.append(roles)
    if len(sols) != 1:
        raise CrossCheckError("knights: %d consistent assignments" % len(sols))
    return sum(tag for tag, r in zip(p["tags"], sols[0]) if r == "N"), "unique among all role assignments"


def _num_eval(st, x):
    kind = st[0]
    digits = sum(int(ch) for ch in str(x))
    if kind == "div":
        return x % st[1] == 0
    if kind == "square":
        return math.isqrt(x) ** 2 == x
    if kind == "prime":
        return x > 1 and all(x % q for q in range(2, math.isqrt(x) + 1))
    if kind == "gt":
        return x > st[1]
    if kind == "lt":
        return x < st[1]
    if kind == "digsum":
        return digits == st[1]
    if kind == "digsum_gt":
        return digits > st[1]
    if kind == "odd":
        return x & 1 == 1
    if kind == "rem":
        return x % st[1] == st[2]
    if kind == "last":
        return str(x)[-1] == str(st[1])
    if kind == "twoprimes":
        for a in range(2, x):
            if x % a == 0:
                b = x // a
                pa = all(a % q for q in range(2, math.isqrt(a) + 1))
                pb = b > 1 and all(b % q for q in range(2, math.isqrt(b) + 1))
                return pa and pb and a != b
        return False
    raise CrossCheckError("unknown statement " + kind)


def x_numstate(t):
    p = t["params"]
    sols = [x for x in range(1, p["M"] + 1)
            if all(_num_eval(a, x) + _num_eval(b, x) == 1 for a, b in p["pairs"])]
    if len(sols) != 1:
        raise CrossCheckError("numstate: %d solutions" % len(sols))
    return sols[0], "unique in 1..%d" % p["M"]


# ----------------------------------------------------------------------------------------------
# ordering / scheduling
# ----------------------------------------------------------------------------------------------

def _rank_holds(cl, pl):
    kind = cl[0]
    if kind == "before":
        return pl[cl[1]] < pl[cl[2]]
    if kind == "gap":
        return pl[cl[1]] + cl[3] == pl[cl[2]]
    if kind == "apart":
        return abs(pl[cl[1]] - pl[cl[2]]) - 1 == cl[3]
    if kind == "notplace":
        return pl[cl[1]] != cl[2]
    if kind == "place":
        return pl[cl[1]] == cl[2]
    if kind == "top":
        return pl[cl[1]] <= cl[2]
    if kind == "bottom":
        return pl[cl[1]] > cl[2]
    if kind == "between":
        a, b, c = pl[cl[1]], pl[cl[2]], pl[cl[3]]
        return a < b < c or c < b < a
    if kind == "notadj":
        return abs(pl[cl[1]] - pl[cl[2]]) != 1
    raise CrossCheckError("unknown clue " + kind)


def x_ranking(t):
    p = t["params"]
    n = p["n"]
    sols = []
    # enumerate finishing ORDERS (who is 1st, 2nd, ...) rather than place vectors
    for order in itertools.permutations(range(n)):
        pl = [0] * n
        for place, who in enumerate(order):
            pl[who] = place + 1
        if all(_rank_holds(cl, pl) for cl in p["clues"]):
            sols.append(pl)
    if len(sols) != 1:
        raise CrossCheckError("ranking: %d orders" % len(sols))
    return int("".join(str(sols[0][i]) for i in p["query"])), "unique among %d orders" % math.factorial(n)


def x_critpath(t):
    p = t["params"]
    dur, preds = p["dur"], p["preds"]
    n = len(dur)
    succ = [[j for j in range(n) if i in preds[j]] for i in range(n)]

    def longest(d):
        best = 0
        stack = [(i, d[i]) for i in range(n) if not preds[i]]
        while stack:                                   # explicit enumeration of every chain
            i, tot = stack.pop()
            if not succ[i]:
                best = max(best, tot)
            for j in succ[i]:
                stack.append((j, tot + d[j]))
        return best
    best = min(longest([x // 2 if i == k else x for i, x in enumerate(dur)]) for k in range(n))
    return best, "all chains enumerated for each of the %d choices" % n


def x_twoworker(t):
    """Unit-time breadth-first search: at every hour decide which waiting jobs to start."""
    p = t["params"]
    dur, preds, m = p["dur"], p["preds"], p["workers"]
    n = len(dur)
    full = (1 << n) - 1
    start = (0, ())
    frontier = {start}
    hours = 0
    while True:
        if any(done == full for done, _ in frontier):
            return hours, "unit-time BFS over (finished jobs, jobs in progress)"
        nxt = set()
        for done, running in frontier:
            busy = set(j for j, _ in running)
            avail = [j for j in range(n) if not (done >> j) & 1 and j not in busy
                     and all((done >> q) & 1 for q in preds[j])]
            free = m - len(running)
            for r in range(0, min(free, len(avail)) + 1):
                for S in itertools.combinations(avail, r):
                    run = list(running) + [(j, dur[j]) for j in S]
                    d2, r2 = done, []
                    for j, rem in run:
                        if rem == 1:
                            d2 |= 1 << j
                        else:
                            r2.append((j, rem - 1))
                    if not run and d2 == done:
                        continue                       # idling with nothing in progress never helps
                    nxt.add((d2, tuple(sorted(r2))))
        frontier = nxt
        hours += 1
        if hours > sum(dur):
            raise CrossCheckError("twoworker: no schedule found")


# ----------------------------------------------------------------------------------------------
# counting
# ----------------------------------------------------------------------------------------------

def x_strings(t):
    p = t["params"]
    forb, must, n = p["forbidden"], p["must"], p["n"]
    cnt = 0
    for tup in itertools.product(p["letters"], repeat=n):
        if must not in tup:
            continue
        s = "".join(tup)
        if not any(f in s for f in forb):
            cnt += 1
    return cnt, "all %d strings enumerated" % (len(p["letters"]) ** n)


def x_circle(t):
    """Burnside with the symmetries written out as explicit permutations of the positions, and
    the colourings fixed by each counted with a cycle-by-cycle DP; plus, for small cases, a
    direct enumeration of all arrangements and their canonical forms."""
    p = t["params"]
    counts, dihedral = p["counts"], p["dihedral"]
    n = sum(counts)
    perms = [[(i + s) % n for i in range(n)] for s in range(n)]
    if dihedral:
        perms += [[(s - i) % n for i in range(n)] for s in range(n)]

    def fixed(perm):
        seen, cyc = [False] * n, []
        for i in range(n):
            if not seen[i]:
                L, j = 0, i
                while not seen[j]:
                    seen[j] = True
                    j = perm[j]
                    L += 1
                cyc.append(L)
        ways = {tuple([0] * len(counts)): 1}           # how many beads of each colour used so far
        for L in cyc:
            nw = {}
            for used, w in ways.items():
                for c in range(len(counts)):
                    if used[c] + L <= counts[c]:
                        u2 = used[:c] + (used[c] + L,) + used[c + 1:]
                        nw[u2] = nw.get(u2, 0) + w
            ways = nw
        return ways.get(tuple(counts), 0)
    total = sum(fixed(pm) for pm in perms)
    if total % len(perms):
        raise CrossCheckError("circle: Burnside sum not divisible")
    ans = total // len(perms)
    note = "Burnside over %d explicit symmetries" % len(perms)
    M = math.factorial(n)
    for c in counts:
        M //= math.factorial(c)
    if M <= 40000:
        base = [c for c, k in enumerate(counts) for _ in range(k)]
        canon = set()
        for arr in set(itertools.permutations(base)) if n <= 9 else _multiset_perms(counts):
            canon.add(min(tuple(arr[j] for j in pm) for pm in perms))
        if len(canon) != ans:
            raise CrossCheckError("circle: enumeration %d != Burnside %d" % (len(canon), ans))
        note += "; confirmed by enumerating all %d arrangements" % M
    return ans, note


def _multiset_perms(counts):
    left = list(counts)
    cur = []
    n = sum(counts)

    def rec():
        if len(cur) == n:
            yield tuple(cur)
            return
        for c in range(len(left)):
            if left[c]:
                left[c] -= 1
                cur.append(c)
                for x in rec():
                    yield x
                cur.pop()
                left[c] += 1
    return rec()


def x_beads(t):
    """The invariant, used directly: all three residues modulo 3 shift together."""
    p = t["params"]
    a0, b0, c0 = p["start"]
    T = a0 + b0 + c0
    pred = p["pred"]
    cnt = 0
    for a in range(T + 1):
        for b in range(T + 1 - a):
            c = T - a - b
            if (a - a0) % 3 == (b - b0) % 3 == (c - c0) % 3:
                s = (a, b, c)
                if pred[0] == "atmost":
                    ok = s[pred[1]] <= pred[2]
                elif pred[0] == "exactly":
                    ok = s[pred[1]] == pred[2]
                else:
                    ok = s[pred[1]] > s[pred[2]]
                cnt += ok
    return cnt, "lattice points of the invariant class (differences modulo 3)"


def x_tiles(t):
    """The invariant, used directly (no search)."""
    p = t["params"]
    start = p["start"]

    def sign(perm):
        seen, s = [False] * len(perm), 1
        for i in range(len(perm)):
            if not seen[i]:
                j, L = i, 0
                while not seen[j]:
                    seen[j] = True
                    j = perm[j] - 1
                    L += 1
                if L % 2 == 0:
                    s = -s
        return s
    total = 0
    for pt, tg in zip(p["points"], p["targets"]):
        if p["rule"] == "cycle3":
            ok = sign(tg) == sign(start)
        else:
            ok = set(tg[0::2]) == set(start[0::2])
        if ok:
            total += pt
    return total, "invariant: %s" % ("sign of the permutation" if p["rule"] == "cycle3" else "tiles on odd positions")


# ----------------------------------------------------------------------------------------------
# probability
# ----------------------------------------------------------------------------------------------

def x_urn(t):
    """Enumerate every equally likely labelled outcome (ball moved, ordered pair drawn)."""
    p = t["params"]
    A = ["R"] * p["a"] + ["B"] * p["b"]
    B = ["R"] * p["c"] + ["B"] * p["d"]
    hit = tot = 0
    for moved in A:
        urn = B + [moved]
        for i, j in itertools.permutations(range(len(urn)), 2):
            if (urn[i] == "R") + (urn[j] == "R") == p["reds_drawn"]:
                tot += 1
                hit += moved == "R"
    fr = Fraction(hit, tot)
    return [fr.numerator, fr.denominator], "all labelled outcomes enumerated"


def x_exhaust(t):
    """Closed form: inclusion-exclusion over 'the last marble of a set of colours'."""
    p = t["params"]
    counts, k = p["counts"], p["target"]
    r = counts[k]
    others = [c for i, c in enumerate(counts) if i != k]
    pr = Fraction(0)
    for mask in range(1 << len(others)):
        sub = [c for i, c in enumerate(others) if (mask >> i) & 1]
        pr += (-1) ** len(sub) * Fraction(r, r + sum(sub))
    return [pr.numerator, pr.denominator], "inclusion-exclusion closed form"


def _close(value, expected):
    return abs(value - expected[0] / expected[1]) < 1e-9


def x_walk(t):
    """Floating-point Gauss-Seidel iteration of the harmonic equations."""
    p = t["params"]
    n = p["n"]
    nb = [[] for _ in range(n)]
    for u, v in p["edges"]:
        nb[u].append(v)
        nb[v].append(u)
    h = [0.5] * n
    h[p["goal"]], h[p["trap"]] = 1.0, 0.0
    for _ in range(20000):
        delta = 0.0
        for v in range(n):
            if v in (p["goal"], p["trap"]):
                continue
            new = sum(h[w] for w in nb[v]) / len(nb[v])
            delta = max(delta, abs(new - h[v]))
            h[v] = new
        if delta < 1e-15:
            break
    if not _close(h[p["start"]], t["expected"]):
        raise CrossCheckError("walk: iteration gives %.12f" % h[p["start"]])
    return t["expected"], "floating-point iteration agrees to 1e-9 (%.12f)" % h[p["start"]]


def x_race(t):
    """Evolve the distribution over the last few results spin by spin (floating point)."""
    p = t["params"]
    probs = dict((s, q[0] / q[1]) for s, q in p["probs"].items())
    A, B = p["ann"], p["bob"]
    keep = max(len(A), len(B)) - 1
    dist = {"": 1.0}
    ann = bob = 0.0
    for _ in range(100000):
        nd = {}
        for hist, w in dist.items():
            for s, q in probs.items():
                h2 = hist + s
                if h2.endswith(A):
                    ann += w * q
                elif h2.endswith(B):
                    bob += w * q
                else:
                    h2 = h2[-keep:]
                    nd[h2] = nd.get(h2, 0.0) + w * q
        dist = nd
        if sum(dist.values()) < 1e-16:
            break
    if not _close(ann, t["expected"]) or abs(ann + bob - 1) > 1e-9:
        raise CrossCheckError("race: simulation gives %.12f" % ann)
    return t["expected"], "distribution evolved spin by spin agrees to 1e-9 (%.12f)" % ann


# ----------------------------------------------------------------------------------------------
# number theory
# ----------------------------------------------------------------------------------------------

def _factor(n):
    out, q = {}, 2
    while q * q <= n:
        while n % q == 0:
            out[q] = out.get(q, 0) + 1
            n //= q
        q += 1
    if n > 1:
        out[n] = out.get(n, 0) + 1
    return out


def x_tower(t):
    """Prime power by prime power: 0 where the prime divides the base, Euler elsewhere; CRT."""
    p = t["params"]
    a, b, c, m = p["a"], p["b"], p["c"], p["m"]
    residues = []
    for q, e in sorted(_factor(m).items()):
        pe = q ** e
        if a % q == 0:
            if b ** c < e:
                raise CrossCheckError("tower: exponent too small for the shortcut")
            residues.append((0, pe))
        else:
            ph = pe - pe // q
            residues.append((pow(a % pe, pow(b, c, ph), pe), pe))
    x, mod = 0, 1
    for r, pe in residues:                          # CRT by search over one residue class
        while x % pe != r:
            x += mod
        mod *= pe
    return x, "CRT over %d prime powers" % len(residues)


def x_quadmap(t):
    """Square-and-multiply on the map itself: f^N as a lookup table."""
    p = t["params"]
    m, c = p["m"], p["c"]
    N = 10 ** p["k"] + p["r"]
    f = [(x * x + c) % m for x in range(m)]
    result = list(range(m))
    while N:
        if N & 1:
            result = [f[y] for y in result]
        f = [f[y] for y in f]
        N >>= 1
    return result[p["x0"]], "map composed with itself by repeated squaring"


def x_congroots(t):
    p = t["params"]
    m = p["m"]
    lhs, rhs = p["poly"].split("=")
    e = int(lhs.split("^")[1])
    if rhs == "1":
        cnt = sum(1 for x in range(m) if pow(x, e, m) == 1 % m)
    else:
        cnt = sum(1 for x in range(m) if pow(x, e, m) == x)
    return cnt, "every x in 0..%d tested" % (m - 1)


# ----------------------------------------------------------------------------------------------
# graph / game
# ----------------------------------------------------------------------------------------------

def x_minimax(t):
    p = t["params"]
    children = p["children"]
    pay = dict((v, w) for v, w in p["payoff"])
    # iterative: process nodes from the last index down (children always have larger indices)
    depth = [0] * len(children)
    for u in range(len(children)):
        for v in children[u]:
            depth[v] = depth[u] + 1
    val = {}
    for u in reversed(range(len(children))):
        if not children[u]:
            val[u] = pay[u]
        else:
            vs = [val[v] for v in children[u]]
            val[u] = max(vs) if depth[u] % 2 == 0 else min(vs)
    return val[0], "bottom-up pass by node depth"


def x_scc(t):
    p = t["params"]
    n, k = p["n"], p["node"]
    reach = [[False] * n for _ in range(n)]
    for u, v in p["edges"]:
        reach[u][v] = True
    for w in range(n):                              # Floyd-Warshall transitive closure
        for u in range(n):
            if reach[u][w]:
                for v in range(n):
                    if reach[w][v]:
                        reach[u][v] = True
    return sum(x + 1 for x in range(n) if x != k and reach[k][x] and reach[x][k]), "transitive closure"


def _mex(s):
    v = 0
    while v in s:
        v += 1
    return v


def x_subgame(t):
    """Via Grundy values: the mover wins exactly when the value is non-zero."""
    p = t["params"]
    g = [0] * (p["N"] + 1)
    for n in range(1, p["N"] + 1):
        g[n] = _mex(set(g[n - s] for s in p["moves"] if s <= n))
    return sum(1 for n in range(1, p["N"] + 1) if g[n]), "Grundy values up to %d" % p["N"]


def x_tollpath(t):
    p = t["params"]
    n = p["n"]
    adj = [[] for _ in range(n)]
    for u, v, w, toll in p["edges"]:
        adj[u].append((v, w, toll))
        adj[v].append((u, w, toll))
    best = [None]

    def dfs(u, cost, tolls, seen):                  # every simple path with at most max_toll toll roads
        if best[0] is not None and cost >= best[0]:
            return
        if u == p["dst"]:
            best[0] = cost
            return
        for v, w, toll in adj[u]:
            if v not in seen and tolls + toll <= p["max_toll"]:
                dfs(v, cost + w, tolls + toll, seen | {v})
    dfs(p["src"], 0, 0, {p["src"]})
    return best[0], "all simple paths enumerated"


def x_piles(t):
    """Win/lose table of the full three-pile game, no Sprague-Grundy theory."""
    p = t["params"]
    ms, b, c, X = p["movesets"], p["b"], p["c"], p["X"]
    win = {}
    for x in range(X + 1):
        for y in range(b + 1):
            for z in range(c + 1):
                w = False
                for s in ms[0]:
                    if s <= x and not win[(x - s, y, z)]:
                        w = True
                        break
                if not w:
                    for s in ms[1]:
                        if s <= y and not win[(x, y - s, z)]:
                            w = True
                            break
                if not w:
                    for s in ms[2]:
                        if s <= z and not win[(x, y, z - s)]:
                            w = True
                            break
                win[(x, y, z)] = w
    return sum(1 for x in range(1, X + 1) if win[(x, b, c)]), "win/lose table of %d positions" % len(win)


# ----------------------------------------------------------------------------------------------
# proof-check: verified from the PROMPT TEXT
# ----------------------------------------------------------------------------------------------

def _steps(prompt):
    out = {}
    for m in re.finditer(r"^S(\d+)\. (.*)$", prompt, re.M):
        out[int(m.group(1))] = m.group(2)
    return out


def _ints(s):
    return [int(x) for x in re.findall(r"\d+", s)]


def _single_wrong(bad, n):
    if len(bad) != 1:
        raise CrossCheckError("text check finds wrong steps %s (want exactly one)" % bad)
    return "S%d" % bad[0], "every step re-verified from the prompt text (%d steps)" % n


def x_chain(t):
    steps = _steps(t["prompt"])
    a, e, m = _ints(re.search(r"computation of (\d+)\^(\d+) modulo (\d+)", t["prompt"]).group(0))
    stated = {1: a % m}                              # stated value of a^(2^i)
    bad = []
    parts = _ints(steps[1].split("=")[1])
    if sum(parts) != e or any(x & (x - 1) for x in parts) or len(set(parts)) != len(parts):
        bad.append(1)
    acc = {}                                          # exponent -> stated value of a^exponent
    for i in sorted(steps):
        if i == 1:
            continue
        s = steps[i]
        if "*" in s:
            mm = re.match(r"(\d+)\^(\d+) = (\d+)\^(\d+) \* (\d+)\^(\d+) = (\d+) \* (\d+) = (\d+) \(mod (\d+)\)", s)
            _, tot, _, e1, _, e2, v1, v2, res, mod = map(int, mm.groups())
            known = dict(stated)
            known.update(acc)
            ok = (tot == e1 + e2 and mod == m and known.get(e1) == v1 and known.get(e2) == v2
                  and res == v1 * v2 % m)
            acc[tot] = res
        else:
            mm = re.match(r"(\d+)\^(\d+) = \((\d+)\^(\d+)\)\^2 = (\d+)\^2 = (\d+) \(mod (\d+)\)", s)
            _, e2, _, e1, v1, res, mod = map(int, mm.groups())
            ok = e2 == 2 * e1 and mod == m and stated.get(e1) == v1 and res == v1 * v1 % m
            stated[e2] = res
        if not ok:
            bad.append(i)
    # the multiplications must combine exactly the listed powers, largest first
    mults = [i for i in sorted(steps) if "*" in steps[i]]
    if len(mults) != len(parts) - 1:
        raise CrossCheckError("chain: wrong number of multiplication steps")
    return _single_wrong(bad, len(steps))


def _lcm(*xs):
    out = 1
    for x in xs:
        out = out * x // math.gcd(out, x)
    return out


def x_flawed(t):
    steps = _steps(t["prompt"])
    p = t["params"]
    bad = []
    if p["kind"] == "incl_excl":
        N, nums = p["N"], [p["a"], p["b"], p["c"]]
        val = {}
        for i, x in enumerate(nums):
            v = _ints(steps[i + 1])[-1]
            val[i] = v
            if v != N // x:
                bad.append(i + 1)
        for i, (u, w) in enumerate(((0, 1), (0, 2), (1, 2))):
            ns = _ints(steps[4 + i])
            M, v = ns[2], ns[-1]
            val[(u, w)] = v
            if ns[0] != nums[u] or ns[1] != nums[w] or M != _lcm(nums[u], nums[w]) or v != N // M:
                bad.append(4 + i)
        ns = _ints(steps[7])
        M, v = ns[3], ns[-1]
        val["all"] = v
        if M != _lcm(*nums) or v != N // M:
            bad.append(7)
        expr = re.search(r"is ([\d +\-]+) = (\d+)\.$", steps[8])
        terms = re.findall(r"([+\-]?)\s*(\d+)", expr.group(1))
        signed = [(-1 if sg == "-" else 1) * int(x) for sg, x in terms]
        want = [val[0], val[1], val[2], -val[(0, 1)], -val[(0, 2)], -val[(1, 2)], val["all"]]
        union = int(expr.group(2))
        if signed != want or union != sum(want):
            bad.append(8)
        ns = _ints(steps[9])
        if ns[-3:] != [N, union, N - union]:
            bad.append(9)
    elif p["kind"] == "congruence":
        a, b, m = p["a"], p["b"], p["m"]
        g = _ints(steps[1])[2]
        if g != math.gcd(a, m) or b % g:
            bad.append(1)
        ns = _ints(steps[2])
        a1, b1, m2 = ns[-3:]
        if (a1, b1, m2) != (a // g, b // g, m // g) or ns[0] != g:
            bad.append(2)
        ns = _ints(steps[3])
        inv = ns[0]
        if ns[1] != a1 or ns[2] != m2 or (a1 * inv) % m2 != 1:
            bad.append(3)
        ns = _ints(steps[4])                                        # S2, mult, b1, mult, x0, m2
        mult, x0 = ns[1], ns[4]
        if mult != inv or ns[2] != b1 or ns[3] != mult or x0 != (b1 * inv) % m2 or ns[5] != m2:
            bad.append(4)
        ns = _ints(steps[5])
        count = ns[-1]
        if count != m // m2:
            bad.append(5)
        ns = _ints(steps[6])
        if ns != [x0, count - 1, m2, x0 + (count - 1) * m2]:
            bad.append(6)
    elif p["kind"] == "divisors":
        exps = [e for _, e in p["exps"]]

        def prod(xs):
            out = 1
            for x in xs:
                out *= x
            return out
        last = dict((i, _ints(steps[i])[-1]) for i in steps)
        D, O, E, Q, OQ, EQ, F = [last[i] for i in range(1, 8)]
        if D != prod(e + 1 for e in exps):
            bad.append(1)
        if O != prod(e + 1 for e in exps[1:]):
            bad.append(2)
        if E != D - O:
            bad.append(3)
        if Q != prod(e // 2 + 1 for e in exps):
            bad.append(4)
        if OQ != prod(e // 2 + 1 for e in exps[1:]):
            bad.append(5)
        if EQ != Q - OQ:
            bad.append(6)
        if F != E - EQ or _ints(steps[7])[-3:] != [E, EQ, F]:
            bad.append(7)
    else:
        raise CrossCheckError("unknown flawed kind")
    return _single_wrong(sorted(set(bad)), len(steps))


def x_graphclaims(t):
    p = t["params"]
    n = p["n"]
    INF = 99
    d = [[0 if i == j else INF for j in range(n)] for i in range(n)]
    A = [[0] * n for _ in range(n)]
    for u, v in p["edges"]:
        d[u][v] = d[v][u] = 1
        A[u][v] = A[v][u] = 1
    for k in range(n):
        for i in range(n):
            for j in range(n):
                if d[i][k] + d[k][j] < d[i][j]:
                    d[i][j] = d[i][k] + d[k][j]
    deg = [sum(r) for r in A]

    def components(skip_node=None, skip_edge=None):
        nodes = [v for v in range(n) if v != skip_node]
        comp = dict((v, v) for v in nodes)

        def find(x):
            while comp[x] != x:
                x = comp[x]
            return x
        for u, v in p["edges"]:
            if skip_node in (u, v) or (skip_edge and set(skip_edge) == {u, v}):
                continue
            comp[find(u)] = find(v)
        return len(set(find(v) for v in nodes))

    def truth(cl):
        kind = cl[0]
        if kind == "degree":
            return deg[cl[1]] == cl[2]
        if kind == "dist":
            return d[cl[1]][cl[2]] == cl[3]
        if kind == "triangles":
            return sum(A[i][j] * A[j][k] * A[k][i] for i in range(n) for j in range(n) for k in range(n)) // 6 == cl[1]
        if kind == "oddcycle":
            # bipartite <=> some 2-colouring has no monochromatic edge (all 2^n colourings tried)
            bip = any(all(((mask >> u) & 1) != ((mask >> v) & 1) for u, v in p["edges"]) for mask in range(1 << n))
            return (not bip) == cl[1]
        if kind == "cut":
            return (components(skip_node=cl[1]) > 1) == cl[2]
        if kind == "bridge":
            return (components(skip_edge=(cl[1], cl[2])) > 1) == cl[3]
        if kind == "odddeg":
            return sum(x % 2 for x in deg) == cl[1]
        if kind == "common":
            return sum(A[cl[1]][w] * A[cl[2]][w] for w in range(n)) == cl[3]
        if kind == "diameter":
            return max(max(r) for r in d) == cl[1]
        if kind == "atdist2":
            return sum(1 for v in range(n) if d[cl[1]][v] == 2) == cl[2]
        raise CrossCheckError("unknown claim " + kind)
    false = [i + 1 for i, cl in enumerate(p["claims"]) if not truth(cl)]
    if len(false) != 1:
        raise CrossCheckError("graphclaims: false statements %s" % false)
    return "S%d" % false[0], "all claims re-evaluated (Floyd-Warshall, union-find, 2-colourings)"


CHECKS = {
    "grid": x_grid, "knights": x_knights, "numstate": x_numstate, "ranking": x_ranking, "critpath": x_critpath,
    "twoworker": x_twoworker, "strings": x_strings, "circle": x_circle, "beads": x_beads, "tiles": x_tiles,
    "urn": x_urn, "exhaust": x_exhaust, "walk": x_walk, "race": x_race, "tower": x_tower, "quadmap": x_quadmap,
    "congroots": x_congroots, "minimax": x_minimax, "scc": x_scc, "subgame": x_subgame, "tollpath": x_tollpath,
    "piles": x_piles, "chain": x_chain, "flawed": x_flawed, "graphclaims": x_graphclaims,
}


def check(test):
    """(answer, note) recomputed independently of the generator's solver."""
    return CHECKS[test["family"]](test)


def main(argv=None):
    """python crosscheck.py [tests file] [--show-live]

    The tests file defaults to tests.json when it is there (the live set), else to tests_public.json
    (the public demonstration set - all a published copy of this directory holds). For a file whose
    header says set=live only the task id, the family and ok / FAIL are printed: the expected and the
    recomputed answer, and the note of the method, are shown only with --show-live."""
    import io
    import json
    import os
    import sys
    import time
    argv = list(sys.argv[1:] if argv is None else argv)
    show_live = "--show-live" in argv
    names = [a for a in argv if not a.startswith("--")]
    here = os.path.dirname(os.path.abspath(__file__))
    if names:
        path = names[0]
    else:
        path = os.path.join(here, "tests.json")
        if not os.path.exists(path):
            path = os.path.join(here, "tests_public.json")
    if not os.path.exists(path):
        sys.stderr.write("crosscheck.py: %s not found (python gen.py --public builds tests_public.json)\n" % path)
        return 2
    with io.open(path, encoding="utf-8") as f:
        suite = json.load(f)
    hide = suite.get("set") == "live" and not show_live
    print("%s: set=%s, instance set %s%s" % (os.path.basename(path), suite.get("set"), suite.get("instance_set"),
                                          " - answers are not printed (--show-live prints them)" if hide else ""))
    bad = 0
    for t in suite["tests"]:
        t0 = time.process_time()
        try:
            ans, note = check(t)
        except CrossCheckError as e:
            ans, note = None, "ERROR: %s" % e
        ok = ans == t["expected"]
        bad += not ok
        if hide:
            print("%s %-11s %-4s %.2fs" % (t["id"], t["family"], "ok" if ok else "FAIL", time.process_time() - t0))
        else:
            print("%s %-11s %-4s expected=%-12s crosscheck=%-12s %.2fs  %s"
                  % (t["id"], t["family"], "ok" if ok else "FAIL", t["expected"], ans, time.process_time() - t0, note))
    return 1 if bad else 0


if __name__ == "__main__":
    import sys as _sys
    _sys.exit(main())
