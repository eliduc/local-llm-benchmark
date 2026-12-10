# -*- coding: utf-8 -*-
"""Multi-step deduction: constraint grids, knights and knaves, statements about a hidden number.

Every family draws a hidden solution first, then draws clues / statements that are consistent
with it, and keeps the instance only if an exhaustive solver finds exactly ONE solution.
"""
from itertools import product, combinations

from .common import PEOPLE, NUMWORD, Reject, footer, cap, join_and, traps, draw

# ----------------------------------------------------------------------------------------------
# Constraint grid ("houses in a row")
# ----------------------------------------------------------------------------------------------

GRID_CATS = {
    "owner": ("Owners", None, lambda v: "%s's house" % v),
    "colour": ("House colours", ["red", "green", "blue", "white", "yellow", "black", "orange"],
               lambda v: "the %s house" % v),
    "pet": ("Pets (one per house)", ["cat", "dog", "parrot", "rabbit", "turtle", "hamster", "ferret"],
            lambda v: "the house with the %s" % v),
    "drink": ("Favourite drinks of the owners", ["tea", "coffee", "milk", "juice", "water", "cocoa", "cider"],
              lambda v: "the house whose owner drinks %s" % v),
    "job": ("Professions of the owners", ["baker", "doctor", "farmer", "painter", "tailor", "pilot", "judge"],
            lambda v: "the %s's house" % v),
    "tree": ("Trees in the front gardens (one per house)", ["oak", "pine", "birch", "maple", "willow", "cedar", "elm"],
             lambda v: "the house with the %s" % v),
}


def _grid_ok(kind, pa, pb, d):
    if kind == "same":
        return pa == pb
    if kind == "notsame":
        return pa != pb
    if kind == "immleft":
        return pa + 1 == pb
    if kind == "left":
        return pa < pb
    if kind == "adjacent":
        return abs(pa - pb) == 1
    if kind == "notadjacent":
        return abs(pa - pb) != 1
    if kind == "dist":
        return abs(pa - pb) == d
    raise ValueError(kind)


def grid_solve(n, k, clues, limit=2):
    """All assignments (up to `limit`) of n*k variables to positions 0..n-1 that satisfy the
    clues, every category being a permutation. Returns (solutions, search_nodes); search_nodes
    is the number of guesses the solver had to make beyond constraint propagation."""
    full = (1 << n) - 1
    ends = 1 | (1 << (n - 1))
    dom0 = [full] * (n * k)
    binc, cache = [], {}
    for kind, a, b, d in clues:
        if kind == "pos":
            dom0[a] &= 1 << d
        elif kind == "notpos":
            dom0[a] &= full & ~(1 << d)
        elif kind == "end":
            dom0[a] &= ends
        elif kind == "notend":
            dom0[a] &= full & ~ends
        else:
            key = (kind, d)
            if key not in cache:
                cache[key] = ([sum(1 << pb for pb in range(n) if _grid_ok(kind, pa, pb, d)) for pa in range(n)],
                              [sum(1 << pa for pa in range(n) if _grid_ok(kind, pa, pb, d)) for pb in range(n)])
            binc.append((a, b) + cache[key])
    sols, nodes = [], [0]

    def propagate(dom):
        changed = True
        while changed:
            changed = False
            for a, b, ab, ba in binc:
                da, db = dom[a], dom[b]
                na, m = 0, da
                while m:
                    low = m & -m
                    if ab[low.bit_length() - 1] & db:
                        na |= low
                    m ^= low
                if na != da:
                    if not na:
                        return False
                    dom[a] = na
                    changed = True
                nb, m = 0, db
                while m:
                    low = m & -m
                    if ba[low.bit_length() - 1] & na:
                        nb |= low
                    m ^= low
                if nb != db:
                    if not nb:
                        return False
                    dom[b] = nb
                    changed = True
            for c in range(k):
                base = c * n
                for i in range(base, base + n):
                    di = dom[i]
                    if di & (di - 1) == 0:
                        for j in range(base, base + n):
                            if j != i and dom[j] & di:
                                dom[j] &= ~di
                                if not dom[j]:
                                    return False
                                changed = True
                for p in range(n):
                    bit = 1 << p
                    holders = [i for i in range(base, base + n) if dom[i] & bit]
                    if not holders:
                        return False
                    if len(holders) == 1 and dom[holders[0]] != bit:
                        dom[holders[0]] = bit
                        changed = True
        return True

    def search(dom):
        if len(sols) >= limit or not propagate(dom):
            return
        best, bs = -1, n + 1
        for i, di in enumerate(dom):
            c = bin(di).count("1")
            if 1 < c < bs:
                best, bs = i, c
        if best < 0:
            sols.append([d.bit_length() - 1 for d in dom])
            return
        m = dom[best]
        while m:
            low = m & -m
            m ^= low
            nodes[0] += 1
            d2 = dom[:]
            d2[best] = low
            search(d2)
            if len(sols) >= limit:
                return

    search(dom0[:])
    return sols, nodes[0]


def _grid_true_clues(n, k, pos, kinds):
    V = n * k
    out = dict((kind, []) for kind in kinds)
    ends = (0, n - 1)

    def add(kind, a, b, d):
        if kind in out:
            out[kind].append((kind, a, b, d))

    for a in range(V):
        pa = pos[a]
        add("pos", a, -1, pa)
        for p in range(n):
            if p != pa:
                add("notpos", a, -1, p)
        add("end" if pa in ends else "notend", a, -1, 0)
        for b in range(V):
            if a == b:
                continue
            pb = pos[b]
            same_cat = a // n == b // n
            if a < b:
                if not same_cat:
                    add("same" if pa == pb else "notsame", a, b, 0)
                if abs(pa - pb) == 1:
                    add("adjacent", a, b, 0)
                elif same_cat:
                    add("notadjacent", a, b, 0)
                if abs(pa - pb) in (2, 3):
                    add("dist", a, b, abs(pa - pb))
            if pa + 1 == pb:
                add("immleft", a, b, 0)
            if pa < pb:
                add("left", a, b, 0)
    return out


def _grid_text(clue, np_):
    kind, a, b, d = clue
    A = np_(a)
    B = np_(b) if b >= 0 else ""
    if kind == "same":
        s = "%s is %s." % (A, B)
    elif kind == "notsame":
        s = "%s is not %s." % (A, B)
    elif kind == "pos":
        s = "%s is house %d." % (A, d + 1)
    elif kind == "notpos":
        s = "%s is not house %d." % (A, d + 1)
    elif kind == "end":
        s = "%s is at one of the two ends of the row." % A
    elif kind == "notend":
        s = "%s is not at either end of the row." % A
    elif kind == "immleft":
        s = "%s is immediately to the left of %s." % (A, B)
    elif kind == "left":
        s = "%s is somewhere to the left of %s." % (A, B)
    elif kind == "adjacent":
        s = "%s and %s are next to each other." % (A, B)
    elif kind == "notadjacent":
        s = "%s and %s are not next to each other." % (A, B)
    elif kind == "dist":
        s = ("There is exactly one house between %s and %s." if d == 2
             else "There are exactly two houses between %s and %s.") % (A, B)
    else:
        raise ValueError(kind)
    return cap(s)


GRID_LEVELS = {
    # weights: how often a clue kind is drawn; strong_first: which clues minimisation tries to
    # delete first (deleting the direct clues first leaves the indirect ones, i.e. a harder puzzle)
    1: dict(n=4, k=3, digits=0, min_nodes=0, max_nodes=0, max_pos=2, strong_first=False,
            weights=dict(same=5, pos=3, immleft=2, adjacent=1, left=1, notsame=1)),
    2: dict(n=5, k=4, digits=2, min_nodes=2, max_nodes=12, max_pos=1, strong_first=True,
            weights=dict(same=3, notsame=2, immleft=2, left=2, adjacent=2, dist=1, notpos=1, end=1,
                         pos=1, notadjacent=1)),
    3: dict(n=6, k=4, digits=3, min_nodes=15, max_nodes=10 ** 9, max_pos=0, strong_first=True,
            weights=dict(same=2, notsame=3, immleft=2, left=3, adjacent=3, dist=2, notpos=2, end=1,
                         notend=1, notadjacent=2)),
}
_STRENGTH = {"pos": 0, "same": 1, "immleft": 2, "dist": 3, "end": 4, "adjacent": 5, "left": 6,
             "notadjacent": 7, "notend": 8, "notpos": 9, "notsame": 10}


def _grid_once(rng, level):
    cfg = GRID_LEVELS[level]
    n, k = cfg["n"], cfg["k"]
    cats = ["owner"] + rng.sample(sorted(c for c in GRID_CATS if c != "owner"), k - 1)
    values = []
    for c in cats:
        pool = sorted(rng.sample(PEOPLE[:12], n)) if c == "owner" else rng.sample(GRID_CATS[c][1], n)
        values.append(pool)
    pos = []
    for c in range(k):
        perm = list(range(n))
        rng.shuffle(perm)
        pos.extend(perm)

    def np_(v):
        return GRID_CATS[cats[v // n]][2](values[v // n][v % n])

    weights = cfg["weights"]
    pools = _grid_true_clues(n, k, pos, set(weights))
    for kind in sorted(pools):
        rng.shuffle(pools[kind])
    clues, npos = [], 0
    while True:
        kinds = sorted(kd for kd in pools if pools[kd] and not (kd == "pos" and npos >= cfg["max_pos"]))
        if not kinds:
            raise Reject("clue pool exhausted")
        kind = rng.choices(kinds, [weights[kd] for kd in kinds])[0]
        clues.append(pools[kind].pop())
        npos += kind == "pos"
        if len(clues) >= n * k // 2 and len(clues) % 2 == 0:
            if len(grid_solve(n, k, clues)[0]) == 1:
                break
        if len(clues) > 6 * n * k:
            raise Reject("no unique clue set")
    # minimise: every remaining clue is necessary
    order = list(clues)
    rng.shuffle(order)
    order.sort(key=lambda c: _STRENGTH[c[0]] if cfg["strong_first"] else -_STRENGTH[c[0]])
    for c in order:
        rest = [x for x in clues if x is not c]
        if len(grid_solve(n, k, rest)[0]) == 1:
            clues = rest
    sols, nodes = grid_solve(n, k, clues)
    assert len(sols) == 1 and sols[0] == pos
    if not cfg["min_nodes"] <= nodes <= cfg["max_nodes"]:
        raise Reject("search effort %d outside the level's band" % nodes)
    rng.shuffle(clues)

    # question
    if cfg["digits"] == 0:
        q = rng.choice(list(range(n, n * k)))
        qs = [q]

        def answer(sol):
            return dict((sol[v], values[0][v]) for v in range(n))[sol[q]]
        expected = answer(pos)
        question = "Question: which owner lives in %s?" % np_(q)
        # the question answered as a sentence - "Cora lives in the tailor's house", "Cora's house",
        # "Cora's house is the tailor's house" - is the label Cora for the checker (no other
        # sentence about a label is read as naming it)
        restates = ["lives in %s" % np_(q), "'s house", "'s house is %s" % np_(q)]
        labels = list(values[0])
        vt = "label"
    else:
        unary = set(c[1] for c in clues if c[0] == "pos")
        cands = [v for v in range(n * k) if v not in unary]
        qs = []
        for v in rng.sample(cands, len(cands)):
            if all(v // n != u // n for u in qs):
                qs.append(v)
            if len(qs) == cfg["digits"]:
                break

        def answer(sol):
            return int("".join(str(sol[v] + 1) for v in qs))
        expected = answer(pos)
        ex = expected
        while ex == expected:
            ex = int("".join(str(rng.randint(1, n)) for _ in qs))
        question = ("Question: write down the house numbers of %s, in this order. Give them as one %d-digit number "
                    "(for example, houses %s would be written %d)."
                    % (join_and([np_(v) for v in qs]), len(qs), join_and(list(str(ex))), ex))
        labels = None
        restates = None
        vt = "integer"

    # plausible wrong answers: overlook one clue; read "left" as "right"
    cands = []
    for i in rng.sample(range(len(clues)), len(clues)):
        alt, _ = grid_solve(n, k, clues[:i] + clues[i + 1:], limit=6)
        for s in alt:
            if answer(s) != expected:
                cands.append((answer(s), "a consistent solution when clue %d is overlooked" % (i + 1)))
                break
    mirror = [(kd, b, a, d) if kd in ("immleft", "left") else (kd, a, b, d) for kd, a, b, d in clues]
    if mirror != clues:
        alt, _ = grid_solve(n, k, mirror, limit=4)
        for s in alt:
            if answer(s) != expected:
                cands.insert(1, (answer(s), "'to the left of' read as 'to the right of'"))
                break
    tr = traps(expected, cands)

    lines = ["%d houses stand in a row, numbered 1 to %d from left to right. Each house has exactly one value "
             "from each of the following lists, and no value is used for two houses." % (n, n)]
    for c, vals in zip(cats, values):
        lines.append("- %s: %s" % (GRID_CATS[c][0], ", ".join(vals)))
    lines.append("")
    lines.append("Clues:")
    for i, c in enumerate(clues):
        lines.append("%d. %s" % (i + 1, _grid_text(c, np_)))
    lines.append("")
    lines.append("\"To the left of\" means a smaller house number. \"Next to each other\" means the house numbers "
                 "differ by exactly 1.")
    lines.append("")
    lines.append(question)
    table = []
    for p in range(n):
        row = []
        for c in range(k):
            row.append(values[c][[v % n for v in range(c * n, c * n + n) if pos[v] == p][0]])
        table.append("house %d: %s" % (p + 1, ", ".join(row)))
    kinds_used = {}
    for c in clues:
        kinds_used[c[0]] = kinds_used.get(c[0], 0) + 1
    return dict(
        verify_type=vt, expected=expected, labels=labels, code_digits=cfg["digits"] or None, restates=restates,
        prompt="\n".join(lines) + footer(vt, labels),
        params=dict(n=n, k=k, cats=cats, values=values, clues=[list(c) for c in clues], query=qs),
        traps=tr,
        estimate=dict(cells=n * k, clues=len(clues), search_nodes=nodes,
                      clue_kinds=dict(sorted(kinds_used.items())),
                      brute_force_cases="(%d!)^%d" % (n, k)),
        solution=("The clue set has exactly one solution (exhaustive constraint search; every clue is "
                  "necessary - removing any one of them admits a second solution):\n  " + "\n  ".join(table)),
    )


def grid(rng, level):
    return draw(rng, lambda r: _grid_once(r, level))


# ----------------------------------------------------------------------------------------------
# Knights, knaves (and a spy)
# ----------------------------------------------------------------------------------------------

def kn_truth(st, roles):
    kind = st[0]
    if kind == "is":
        return roles[st[1]] == st[2]
    if kind == "isnot":
        return roles[st[1]] != st[2]
    if kind == "same":
        return roles[st[1]] == roles[st[2]]
    if kind == "diff":
        return roles[st[1]] != roles[st[2]]
    if kind == "atleast1":
        return roles[st[1]] == st[3] or roles[st[2]] == st[3]
    if kind == "both":
        return roles[st[1]] == st[3] and roles[st[2]] == st[3]
    if kind == "and":
        return all(roles[x] == r for x, r in st[1])
    if kind == "or":
        return any(roles[x] == r for x, r in st[1])
    if kind == "count":
        return sum(1 for r in roles if r == st[2]) == st[1]
    if kind == "among":
        return sum(1 for x in st[1] if roles[x] == st[3]) == st[2]
    if kind == "spyin":
        return any(roles[x] == "S" for x in st[1])
    if kind == "wouldsay":
        base = roles[st[2]] == st[3]
        return base if roles[st[1]] == "K" else not base
    raise ValueError(kind)


_ROLE = {"K": "a knight", "N": "a knave", "S": "the spy"}
_ROLES = {"K": "knights", "N": "knaves"}


def _kn_text(st, names, speaker, n):
    kind = st[0]
    if kind == "is":
        return "%s is %s." % (names[st[1]], _ROLE[st[2]])
    if kind == "isnot":
        return "%s is not %s." % (names[st[1]], _ROLE[st[2]])
    if kind in ("same", "diff"):
        what = "of the same type" if kind == "same" else "of different types"
        if st[1] == speaker:
            return "%s and I are %s." % (names[st[2]], what)
        return "%s and %s are %s." % (names[st[1]], names[st[2]], what)
    if kind == "atleast1":
        return "At least one of %s and %s is %s." % (names[st[1]], names[st[2]], _ROLE[st[3]])
    if kind == "both":
        return "%s and %s are both %s." % (names[st[1]], names[st[2]], _ROLES[st[3]])
    if kind == "and":
        return "%s." % " and ".join("%s is %s" % (names[x], _ROLE[r]) for x, r in st[1])
    if kind == "or":
        return "At least one of these is true: %s." % "; ".join("%s is %s" % (names[x], _ROLE[r]) for x, r in st[1])
    if kind == "count":
        one = st[1] == 1
        return "Exactly %s of the %s of us %s %s." % (NUMWORD[st[1]], NUMWORD[n], "is" if one else "are",
                                                     _ROLE[st[2]] if one else _ROLES[st[2]])
    if kind == "among":
        one = st[2] == 1
        return "Exactly %s of %s %s %s." % (NUMWORD[st[2]], join_and([names[x] for x in st[1]]),
                                            "is" if one else "are", _ROLE[st[3]] if one else _ROLES[st[3]])
    if kind == "spyin":
        return "The spy is %s or %s." % (names[st[1][0]], names[st[1][1]])
    if kind == "wouldsay":
        return "%s would say that %s is %s." % (names[st[1]], names[st[2]], _ROLE[st[3]])
    raise ValueError(kind)


def _kn_random(rng, kind, s, n, spy):
    others = [i for i in range(n) if i != s]
    x, y, z = rng.sample(others, 3)
    two = "KN"
    if kind == "is":
        return ("is", x, rng.choice("KNS" if spy else "KN"))
    if kind == "isnot":
        return ("isnot", x, rng.choice("SK"))
    if kind in ("same", "diff"):
        return (kind, s, x) if rng.random() < 0.35 else (kind,) + tuple(sorted((x, y)))
    if kind == "atleast1":
        return ("atleast1",) + tuple(sorted((x, y))) + ("N",)
    if kind == "both":
        return ("both",) + tuple(sorted((x, y))) + (rng.choice("KKN"),)
    if kind in ("and", "or"):
        return (kind, ((x, rng.choice(two)), (y, rng.choice(two))))
    if kind == "count":
        return ("count", rng.randint(1, n - 2), "N")
    if kind == "among":
        return ("among", tuple(sorted((x, y, z))), rng.randint(0, 2), rng.choice("KN"))
    if kind == "spyin":
        return ("spyin", tuple(sorted((x, y))))
    if kind == "wouldsay":
        return ("wouldsay", x, y, rng.choice(two))
    raise ValueError(kind)


def kn_all_roles(n, spy):
    if not spy:
        return [list(r) for r in product("KN", repeat=n)]
    out = []
    for s in range(n):
        for r in product("KN", repeat=n - 1):
            r = list(r)
            out.append(r[:s] + ["S"] + r[s:])
    return out


_KN_ROLES = {}


def _kn_roles_cached(n, spy):
    if (n, spy) not in _KN_ROLES:
        _KN_ROLES[(n, spy)] = kn_all_roles(n, spy)
    return _KN_ROLES[(n, spy)]


def kn_violations(sts, roles, and_fallacy=False):
    bad = 0
    for i, st in enumerate(sts):
        if roles[i] == "S":
            continue
        if and_fallacy and roles[i] == "N" and st[0] == "and":
            ok = all(roles[x] != r for x, r in st[1])        # mistake: "every part of a knave's sentence is false"
        else:
            ok = kn_truth(st, roles) == (roles[i] == "K")
        bad += not ok
    return bad


KN_LEVELS = {
    1: dict(n=5, spy=False, min_near=2, max_direct=1, min_kinds=4,
            weights=dict([("is", 2), ("same", 2), ("diff", 2), ("atleast1", 2), ("both", 1), ("and", 2), ("or", 2),
                          ("wouldsay", 2), ("count", 1)])),
    2: dict(n=7, spy=True, min_near=6, max_direct=2, min_kinds=5,
            weights=dict([("is", 2), ("isnot", 1), ("atleast1", 2), ("both", 1), ("and", 2), ("or", 2), ("count", 2),
                          ("among", 3), ("spyin", 2)])),
}


def _knights_once(rng, level):
    cfg = KN_LEVELS[level]
    n, spy = cfg["n"], cfg["spy"]
    names = sorted(rng.sample(PEOPLE, n))
    tags = [1 << i for i in range(n)]
    nk = rng.randint(2, n - 2 - (1 if spy else 0))             # number of knaves
    roles = ["N"] * nk + ["K"] * (n - nk - (1 if spy else 0)) + (["S"] if spy else [])
    rng.shuffle(roles)
    kinds = sorted(cfg["weights"])
    sts = []
    for s in range(n):
        want = rng.random() < 0.5 if roles[s] == "S" else roles[s] == "K"
        for _ in range(200):
            st = _kn_random(rng, rng.choices(kinds, [cfg["weights"][kd] for kd in kinds])[0], s, n, spy)
            if kn_truth(st, roles) == want and st not in sts:
                break
        else:
            raise Reject("no statement")
        sts.append(st)
    used = sorted(set(st[0] for st in sts))
    if len(used) < cfg["min_kinds"] or sum(st[0] == "count" for st in sts) > 1:
        raise Reject("statement mix too uniform")
    if sum(st[0] in ("is", "isnot") for st in sts) > cfg["max_direct"]:
        raise Reject("too many direct statements")
    allr = _kn_roles_cached(n, spy)
    # cheap first pass: stop at the second consistent assignment (most draws are not unique)
    found = 0
    for r in allr:
        ok = True
        for i, st in enumerate(sts):
            if r[i] != "S" and kn_truth(st, r) != (r[i] == "K"):
                ok = False
                break
        if ok:
            found += 1
            if found > 1:
                raise Reject("not unique")
    viol = [(kn_violations(sts, r), r) for r in allr]
    sols = [r for v, r in viol if v == 0]
    if len(sols) != 1:
        raise Reject("not unique")
    assert sols[0] == roles
    near = [r for v, r in viol if v == 1]
    if len(near) < cfg["min_near"]:
        raise Reject("too few near-solutions: the puzzle falls to one observation")

    def code(r):
        return sum(t for t, x in zip(tags, r) if x == "N")
    expected = code(roles)
    near.sort(key=lambda r: (sum(a != b for a, b in zip(r, roles)), r))
    cands = [(sum(t for t, x in zip(tags, roles) if x == "K"), "added up the knights' numbers instead of the knaves'")]
    fall = [r for r in allr if kn_violations(sts, r, and_fallacy=True) == 0]
    if any(st[0] == "and" for st in sts) and fall:
        cands.append((code(fall[0]), "treated a knave's 'P and Q' as 'P is false and Q is false'"))
    for r in near[:4]:
        cands.append((code(r), "an assignment that contradicts exactly one statement (%s)"
                      % ", ".join("%s=%s" % (nm[0], x) for nm, x in zip(names, r))))
    cands.append((nk, "gave the number of knaves instead of the sum of their numbers"))
    tr = traps(expected, cands)

    who = "; ".join("%s %d" % (nm, t) for nm, t in zip(names, tags))
    if spy:
        intro = ("%s islanders are questioned. Exactly one of them is a spy, whose statement may be true or false. "
                 "Every other islander is either a knight, whose statement is true, or a knave, whose statement "
                 "is false (a knave's statement is false as a whole). The spy is neither a knight nor a knave."
                 % cap(NUMWORD[n]))
    else:
        intro = ("%s islanders are questioned. Each of them is either a knight, whose statement is true, or a "
                 "knave, whose statement is false (a knave's statement is false as a whole)." % cap(NUMWORD[n]))
    lines = [intro, "", "Each makes one statement:"]
    for i, st in enumerate(sts):
        lines.append("- %s: \"%s\"" % (names[i], _kn_text(st, names, i, n)))
    lines.append("")
    if any(st[0] == "wouldsay" for st in sts):
        lines.append("\"X would say that P\" means: asked about P, X would assert it - a knight exactly when P is "
                     "true, a knave exactly when P is false.")
    lines.append("The statements fix everyone's role uniquely. Each islander carries a number: %s. "
                 "Add up the numbers of all the knaves." % who)
    full = ", ".join("%s = %s" % (nm, {"K": "knight", "N": "knave", "S": "spy"}[x]) for nm, x in zip(names, roles))
    return dict(
        verify_type="integer", expected=expected,
        prompt="\n".join(lines) + footer("integer"),
        params=dict(n=n, spy=spy, names=names, tags=tags, statements=[kn_to_json(st) for st in sts]),
        traps=tr,
        estimate=dict(islanders=n, role_assignments=len(allr), near_solutions=len(near),
                      statement_kinds=used, brute_force_cases=len(allr)),
        solution=("Checking all %d role assignments against the %d statements leaves exactly one: %s.\n"
                  "Knaves' numbers: %s = %d."
                  % (len(allr), n, full, " + ".join(str(t) for t, x in zip(tags, roles) if x == "N"), expected)),
    )


def kn_to_json(st):
    def conv(x):
        return [conv(y) for y in x] if isinstance(x, tuple) else x
    return conv(st)


def kn_from_json(st):
    """Inverse of kn_to_json: the statement tuple kn_truth expects."""
    def conv(x):
        return tuple(conv(y) for y in x) if isinstance(x, list) else x
    return conv(st)


def knights(rng, level):
    return draw(rng, lambda r: _knights_once(r, level), tries=200000)


# ----------------------------------------------------------------------------------------------
# Four friends, two statements each about a hidden number: exactly one of each pair is true
# ----------------------------------------------------------------------------------------------

def _is_prime(x):
    if x < 2:
        return False
    i = 2
    while i * i <= x:
        if x % i == 0:
            return False
        i += 1
    return True


def _digsum(x):
    return sum(int(c) for c in str(x))


def num_truth(st, x):
    kind = st[0]
    if kind == "div":
        return x % st[1] == 0
    if kind == "square":
        return int(round(x ** 0.5)) ** 2 == x
    if kind == "prime":
        return _is_prime(x)
    if kind == "gt":
        return x > st[1]
    if kind == "lt":
        return x < st[1]
    if kind == "digsum":
        return _digsum(x) == st[1]
    if kind == "digsum_gt":
        return _digsum(x) > st[1]
    if kind == "odd":
        return x % 2 == 1
    if kind == "rem":
        return x % st[1] == st[2]
    if kind == "last":
        return x % 10 == st[1]
    if kind == "twoprimes":
        fs = [p for p in range(2, x) if x % p == 0 and _is_prime(p)]
        return len(fs) == 2 and fs[0] * fs[1] == x
    raise ValueError(kind)


def _num_text(st):
    kind = st[0]
    if kind == "div":
        return "N is divisible by %d." % st[1]
    if kind == "square":
        return "N is a perfect square."
    if kind == "prime":
        return "N is a prime number."
    if kind == "gt":
        return "N is greater than %d." % st[1]
    if kind == "lt":
        return "N is less than %d." % st[1]
    if kind == "digsum":
        return "The digits of N add up to %d." % st[1]
    if kind == "digsum_gt":
        return "The digits of N add up to more than %d." % st[1]
    if kind == "odd":
        return "N is odd."
    if kind == "rem":
        return "N leaves remainder %d when divided by %d." % (st[2], st[1])
    if kind == "last":
        return "The last digit of N is %d." % st[1]
    if kind == "twoprimes":
        return "N is the product of two different prime numbers."
    raise ValueError(kind)


def _num_random(rng, M):
    kind = rng.choice(["div", "div", "square", "prime", "gt", "lt", "digsum", "digsum_gt", "odd", "rem", "rem",
                       "last", "twoprimes"])
    if kind == "div":
        return ("div", rng.choice([3, 4, 6, 7, 8, 9, 11, 12, 13]))
    if kind in ("gt", "lt"):
        return (kind, rng.randrange(M // 5, 4 * M // 5))
    if kind == "digsum":
        return ("digsum", rng.randint(5, 14))
    if kind == "digsum_gt":
        return ("digsum_gt", rng.randint(6, 12))
    if kind == "rem":
        m = rng.choice([5, 6, 7, 8, 9, 11])
        return ("rem", m, rng.randint(1, m - 1))
    if kind == "last":
        return ("last", rng.randint(0, 9))
    return (kind,)


def _numstate_once(rng, level):
    M = 200
    nf = 4
    names = sorted(rng.sample(PEOPLE, nf))
    N = rng.randint(30, M)
    pairs, seen_kinds = [], []
    for _ in range(nf):
        got = {}
        for _ in range(400):
            st = _num_random(rng, M)
            tv = num_truth(st, N)
            if tv not in got and seen_kinds.count(st[0]) < 2 and (not got or list(got.values())[0][0] != st[0]):
                got[tv] = st
            if len(got) == 2:
                break
        else:
            raise Reject("no statement pair")
        pr = [got[True], got[False]]
        rng.shuffle(pr)
        pairs.append(pr)
        seen_kinds += [pr[0][0], pr[1][0]]

    def ok(i, x):
        return num_truth(pairs[i][0], x) != num_truth(pairs[i][1], x)
    rng_all = range(1, M + 1)
    sols = [x for x in rng_all if all(ok(i, x) for i in range(nf))]
    if sols != [N]:
        raise Reject("not unique")
    single = min(sum(ok(i, x) for x in rng_all) for i in range(nf))
    pair_min = min(sum(ok(i, x) and ok(j, x) for x in rng_all) for i, j in combinations(range(nf), 2))
    triple_min = min(sum(all(ok(i, x) for i in tr) for x in rng_all) for tr in combinations(range(nf), 3))
    if single < 40 or pair_min < 12 or triple_min < 3:
        raise Reject("one or two friends already pin the number down")
    near = [x for x in rng_all if sum(ok(i, x) for i in range(nf)) == nf - 1]
    near.sort(key=lambda x: (abs(x - N), x))
    both = [x for x in rng_all if all(num_truth(pairs[i][0], x) or num_truth(pairs[i][1], x) for i in range(nf))
            and x != N]
    both.sort(key=lambda x: (abs(x - N), x))
    cands = [(x, "satisfies the one-true-one-false rule for only %d of the %d friends" % (nf - 1, nf)) for x in near[:2]]
    cands += [(x, "every friend has at least one true statement, but someone has two") for x in both[:1]]
    tr = traps(N, cands)
    lines = ["%s friends each make two statements about a secret whole number N with 1 <= N <= %d. "
             "Each friend makes exactly one true statement and exactly one false statement." % (cap(NUMWORD[nf]), M), ""]
    for nm, pr in zip(names, pairs):
        lines.append("- %s: \"%s\" and \"%s\"" % (nm, _num_text(pr[0]), _num_text(pr[1])))
    lines += ["", "What is N?"]
    return dict(
        verify_type="integer", expected=N,
        prompt="\n".join(lines) + footer("integer"),
        params=dict(M=M, names=names, pairs=[[list(a), list(b)] for a, b in pairs]),
        traps=tr,
        estimate=dict(range=M, candidates_after_one_friend=single, candidates_after_best_two=pair_min,
                      candidates_after_best_three=triple_min, near_solutions=len(near), brute_force_cases=M * 2 * nf),
        solution=("Testing every N from 1 to %d: N = %d is the only number for which each friend has exactly one "
                  "true statement.\n%s"
                  % (M, N, "\n".join("  %s: \"%s\" is %s; \"%s\" is %s"
                                     % (nm, _num_text(pr[0]), str(num_truth(pr[0], N)).lower(),
                                        _num_text(pr[1]), str(num_truth(pr[1], N)).lower())
                                     for nm, pr in zip(names, pairs)))),
    )


def numstate(rng, level):
    return draw(rng, lambda r: _numstate_once(r, level), tries=200000)
