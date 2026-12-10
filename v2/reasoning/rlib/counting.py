# -*- coding: utf-8 -*-
"""Combinatorial counting: transfer-matrix strings, colourings up to symmetry, and two families
whose answer hinges on an invariant (reachable states of a token machine, reachable orders of a
tile row)."""
from collections import deque
from math import gcd, factorial

from .common import NUMWORD, Reject, footer, cap, join_and, traps, draw

# ----------------------------------------------------------------------------------------------
# Strings with forbidden adjacent blocks and a letter that must occur
# ----------------------------------------------------------------------------------------------


def count_strings(letters, forbidden, n, must=None):
    """Number of strings of length n over `letters` with no forbidden 2-letter block and (if
    `must` is given) at least one occurrence of that letter. Transfer-matrix DP."""
    state = {}
    for ch in letters:
        state[(ch, ch == must)] = 1
    for _ in range(n - 1):
        nxt = {}
        for (last, seen), cnt in state.items():
            for ch in letters:
                if last + ch in forbidden:
                    continue
                key = (ch, seen or ch == must)
                nxt[key] = nxt.get(key, 0) + cnt
        state = nxt
    return sum(cnt for (last, seen), cnt in state.items() if seen or must is None)


def _strings_once(rng, level):
    letters = sorted(rng.sample("ABCDEGHKMPQRSTUVWXZ", 4))
    n = rng.choice([9, 10])
    pairs = [a + b for a in letters for b in letters]
    forb = sorted(rng.sample(pairs, 5))
    asym = [p for p in forb if p[0] != p[1] and p[1] + p[0] not in forb]
    if not asym or not any(p[0] == p[1] for p in forb):
        raise Reject("need one double letter and one one-directional block")
    allowed = [p for p in pairs if p not in forb]
    if any(sum(p[0] == ch for p in allowed) < 2 or sum(p[1] == ch for p in allowed) < 2 for ch in letters):
        raise Reject("a letter is almost isolated: the count degenerates")
    reach = dict((ch, {ch}) for ch in letters)
    for _ in letters:
        for p in allowed:
            reach[p[0]] |= reach[p[1]]
    if any(len(reach[ch]) < len(letters) for ch in letters):
        raise Reject("transition graph not strongly connected")
    must = rng.choice(letters)
    ans = count_strings(letters, forb, n, must)
    total = count_strings(letters, forb, n)
    without = total - ans
    if ans < 2000 or without < 20:
        raise Reject("degenerate transfer graph")
    sym = sorted(set(forb) | set(p[1] + p[0] for p in forb))
    cands = [(total, "ignored the condition that the letter %s must occur" % must),
             (count_strings(letters, sym, n, must), "treated the forbidden blocks as unordered (XY also forbids YX)"),
             (count_strings(letters, forb, n - 1, must), "iterated the recurrence one step too few (length %d)" % (n - 1)),
             (without, "counted the strings WITHOUT the letter %s" % must)]
    tr = traps(ans, cands)
    prompt = ("How many strings of length %d over the four letters %s satisfy both of the following conditions?\n\n"
              "(1) None of the two-letter blocks %s occurs anywhere in the string as two consecutive letters. "
              "The order inside a block matters: for example the block %s is forbidden, but %s is %s.\n"
              "(2) The letter %s occurs at least once."
              % (n, join_and(letters), join_and(forb), asym[0], asym[0][1] + asym[0][0],
                 "allowed", must))
    return dict(
        verify_type="integer", expected=ans,
        prompt=prompt + footer("integer"),
        params=dict(letters=letters, forbidden=forb, n=n, must=must),
        traps=tr,
        estimate=dict(length=n, brute_force_cases=4 ** n, dp_steps=(4 + 3) * (n - 1)),
        solution=("Let a_k(x) be the number of valid strings of length k ending in x (a 4-state recurrence from the "
                  "allowed transitions). All strings obeying (1): %d. Those without the letter %s (the same recurrence "
                  "on the other three letters): %d. Difference: %d." % (total, must, without, ans)),
    )


def strings(rng, level):
    return draw(rng, lambda r: _strings_once(r, level))


# ----------------------------------------------------------------------------------------------
# Colourings of a circle up to rotation (and reflection)
# ----------------------------------------------------------------------------------------------

def _multinomial(parts):
    out, tot = 1, 0
    for p in parts:
        for i in range(1, p + 1):
            tot += 1
            out = out * tot // i
    return out


def _phi(n):
    return sum(1 for i in range(1, n + 1) if gcd(i, n) == 1)


def circle_count(counts, dihedral):
    """Burnside count of arrangements of sum(counts) beads on a circle with the given colour
    counts, up to rotation (and reflection if `dihedral`)."""
    n = sum(counts)
    rot = 0
    for d in range(1, n + 1):
        if n % d == 0 and all(c % d == 0 for c in counts):
            rot += _phi(d) * _multinomial([c // d for c in counts])
    if not dihedral:
        assert rot % n == 0
        return rot // n

    def fixed(nfixed):
        # arrangements fixed by a reflection with `nfixed` beads on its axis: colour the axis
        # beads (k[i] of colour i), the remaining beads must split into mirror pairs
        tot = [0]

        def rec(i, left, axis, rem):
            if i == len(counts):
                if left == 0 and all(r % 2 == 0 for r in rem):
                    tot[0] += _multinomial(axis) * _multinomial([r // 2 for r in rem])
                return
            for k in range(0, min(left, counts[i]) + 1):
                rec(i + 1, left - k, axis + [k], rem + [counts[i] - k])
        rec(0, nfixed, [], [])
        return tot[0]

    if n % 2:
        refl = n * fixed(1)
    else:
        refl = (n // 2) * fixed(2) + (n // 2) * fixed(0)
    assert (rot + refl) % (2 * n) == 0
    return (rot + refl) // (2 * n)


_COLOURS = ["red", "green", "blue", "white", "amber"]


def _circle_once(rng, level):
    n = rng.choice([8, 9, 10, 12, 14, 15])
    ncol = rng.choice([2, 3, 3])
    for _ in range(50):
        cuts = sorted(rng.sample(range(1, n), ncol - 1))
        counts = [b - a for a, b in zip([0] + cuts, cuts + [n])]
        g = 0
        for c in counts:
            g = gcd(g, c)
        if g > 1 and min(counts) >= 2:
            break
    else:
        raise Reject("no colour counts")
    counts.sort(reverse=True)
    dihedral = rng.random() < 0.5
    cols = rng.sample(_COLOURS, ncol)
    ans = circle_count(counts, dihedral)
    other = circle_count(counts, not dihedral)
    M = _multinomial(counts)
    sym = 2 * n if dihedral else n
    if not 20 <= ans <= 30000 or M % sym == 0:
        raise Reject("size / naive division happens to be exact")
    cands = [(M // sym, "divided the %d linear arrangements by the %d symmetries (rounded down), ignoring "
              "arrangements that a symmetry maps to themselves" % (M, sym)),
             (other, "counted up to %s" % ("rotations only" if dihedral else "rotations and reflections")),
             (-(-M // sym), "divided the %d linear arrangements by %d and rounded up" % (M, sym)),
             (M, "the number of arrangements in a row, symmetry ignored")]
    tr = traps(ans, cands)
    what = join_and(["%d %s" % (c, col) for c, col in zip(counts, cols)])
    if dihedral:
        prompt = ("%d beads are threaded on a closed loop, equally spaced: %s. Beads of the same colour are "
                  "indistinguishable. Two bracelets count as the same exactly when one can be made to look like the "
                  "other by rotating the loop and/or turning it over.\n\nHow many different bracelets are there?"
                  % (n, what))
    else:
        prompt = ("%d lamps are mounted at equal spacing around the rim of a round ceiling fixture: %s. Lamps of the "
                  "same colour are indistinguishable. Two arrangements count as the same exactly when one is a "
                  "rotation of the other; the fixture cannot be turned over, so a mirror image counts as a different "
                  "arrangement unless it is also a rotation.\n\nHow many different arrangements are there?"
                  % (n, what))
    return dict(
        verify_type="integer", expected=ans,
        prompt=prompt + footer("integer"),
        params=dict(counts=counts, dihedral=dihedral),
        traps=tr,
        estimate=dict(positions=n, colours=ncol, symmetries=sym, brute_force_cases=M),
        solution=("Burnside / orbit counting over the %d symmetries of the circle (%s): the %d arrangements in a row "
                  "fall into %d classes. (Plain division %d/%d is not an integer: some arrangements are fixed by a "
                  "non-trivial symmetry.)"
                  % (sym, "rotations and reflections" if dihedral else "rotations", M, ans, M, sym)),
    )


def circle(rng, level):
    return draw(rng, lambda r: _circle_once(r, level))


# ----------------------------------------------------------------------------------------------
# Token machine: count the reachable states (invariant modulo 3)
# ----------------------------------------------------------------------------------------------

def bead_reachable(start):
    """All states reachable when two beads of different kinds are replaced by two of the third."""
    seen = {tuple(start)}
    dq = deque(seen)
    while dq:
        s = dq.popleft()
        for i, j, k in ((0, 1, 2), (0, 2, 1), (1, 2, 0)):
            if s[i] and s[j]:
                t = list(s)
                t[i] -= 1
                t[j] -= 1
                t[k] += 2
                t = tuple(t)
                if t not in seen:
                    seen.add(t)
                    dq.append(t)
    return seen


def bead_pred(pred, s):
    kind = pred[0]
    if kind == "atmost":
        return s[pred[1]] <= pred[2]
    if kind == "exactly":
        return s[pred[1]] == pred[2]
    if kind == "more":
        return s[pred[1]] > s[pred[2]]
    raise ValueError(kind)


_BEADS = ["amber", "jade", "coral", "onyx", "pearl", "opal", "garnet"]


def _beads_once(rng, level):
    T = rng.randint(17, 26)
    a = rng.randint(3, T - 6)
    b = rng.randint(3, T - a - 3)
    start = (a, b, T - a - b)
    if min(start) < 3:
        raise Reject("start")
    kinds = rng.sample(_BEADS, 3)
    c = rng.randrange(3)
    which = rng.choice(["atmost", "atmost", "more", "exactly"])
    if which == "atmost":
        pred = ("atmost", c, rng.randint(2, T // 3))
        ptxt = "at most %d %s beads" % (pred[2], kinds[c])
    elif which == "exactly":
        pred = ("exactly", c, rng.randint(0, 3))
        ptxt = ("no %s bead at all" % kinds[c]) if pred[2] == 0 else "exactly %d %s bead%s" % (
            pred[2], kinds[c], "" if pred[2] == 1 else "s")
    else:
        c2 = rng.choice([x for x in range(3) if x != c])
        pred = ("more", c, c2)
        ptxt = "more %s beads than %s beads" % (kinds[c], kinds[c2])
    reach = bead_reachable(start)
    allst = [(x, y, T - x - y) for x in range(T + 1) for y in range(T + 1 - x)]
    cls = set(s for s in allst if (s[0] - s[1]) % 3 == (start[0] - start[1]) % 3
              and (s[1] - s[2]) % 3 == (start[1] - start[2]) % 3)
    if reach != cls:
        raise Reject("the invariant class is not fully reachable from this start")
    ans = sum(1 for s in reach if bead_pred(pred, s))
    if not 6 <= ans <= 90:
        raise Reject("size")
    fixed_res = sum(1 for s in allst if all((s[i] - start[i]) % 3 == 0 for i in range(3)) and bead_pred(pred, s))
    cands = [(sum(1 for s in allst if bead_pred(pred, s)), "counted every state with %d beads, ignoring the invariant" % T),
             (fixed_res, "kept each count fixed modulo 3 (only the DIFFERENCES are invariant; all three residues shift together)"),
             (len(reach), "counted all reachable states, ignoring the condition"),
             (ans - (1 if bead_pred(pred, start) else -1), "miscounted the starting state")]
    tr = traps(ans, cands)
    prompt = ("A jar holds %d %s, %d %s and %d %s beads. One move: take out two beads of two different kinds and put "
              "in two beads of the third kind (so the jar always holds %d beads). You may make as many moves as you "
              "like, including none. The state of the jar is the triple (number of %s, number of %s, number of %s).\n\n"
              "How many different states with %s can be reached? (Count the starting state too if it qualifies.)"
              % (start[0], kinds[0], start[1], kinds[1], start[2], kinds[2], T, kinds[0], kinds[1], kinds[2], ptxt))
    return dict(
        verify_type="integer", expected=ans,
        prompt=prompt + footer("integer"),
        params=dict(start=list(start), pred=list(pred)),
        traps=tr,
        estimate=dict(total_beads=T, all_states=len(allst), reachable_states=len(reach),
                      brute_force_cases=len(reach) * 3, invariant="pairwise differences modulo 3"),
        solution=("Each move changes the three counts by (-1, -1, +2) in some order, i.e. by +2 modulo 3 each, so the "
                  "pairwise differences modulo 3 never change. Breadth-first search confirms that from %s every one "
                  "of the %d states with %d beads and the same differences modulo 3 is reachable. Of these, %d have %s."
                  % (start, len(reach), T, ans, ptxt)),
    )


def beads(rng, level):
    return draw(rng, lambda r: _beads_once(r, level))


# ----------------------------------------------------------------------------------------------
# Tile row: which target orders are reachable (parity / position-class invariant)
# ----------------------------------------------------------------------------------------------

def tiles_reachable(start, rule):
    n = len(start)
    seen = {tuple(start)}
    dq = deque(seen)
    while dq:
        s = dq.popleft()
        for i in range(n - 2):
            x, y, z = s[i], s[i + 1], s[i + 2]
            blocks = [(y, z, x), (z, x, y)] if rule == "cycle3" else [(z, y, x)]
            for blk in blocks:
                t = s[:i] + blk + s[i + 3:]
                if t not in seen:
                    seen.add(t)
                    dq.append(t)
    return seen


def _inversions(p):
    return sum(1 for i in range(len(p)) for j in range(i + 1, len(p)) if p[i] > p[j])


def _tiles_once(rng, level):
    n = 7
    rule = rng.choice(["cycle3", "cycle3", "flip3"])
    start = list(range(1, n + 1))
    rng.shuffle(start)
    start = tuple(start)
    if rule == "cycle3" and _inversions(start) % 2 == 0:
        raise Reject("want an odd starting order, so that 'parity of the target alone' is a wrong method")
    reach = tiles_reachable(start, rule)
    ident = tuple(range(1, n + 1))
    k = rng.choice([2, 3, 3, 4])
    targets = []

    def near(p, swaps):
        p = list(p)
        for _ in range(swaps):
            i = rng.randrange(n - 1)
            p[i], p[i + 1] = p[i + 1], p[i]
        return tuple(p)

    pool = [ident, tuple(reversed(start)), near(start, 1), near(start, 2), near(start, 3), near(ident, 1),
            near(ident, 2)]
    for _ in range(40):
        p = list(range(1, n + 1))
        rng.shuffle(p)
        pool.append(tuple(p))
    pool += rng.sample(sorted(reach), 6)
    rng.shuffle(pool)
    yes = [p for p in pool if p in reach and p != start]
    no = [p for p in pool if p not in reach]
    for p in yes:
        if len(targets) < k and p not in targets:
            targets.append(p)
    for p in no:
        if len(targets) < 6 and p not in targets:
            targets.append(p)
    if len(targets) != 6 or sum(p in reach for p in targets) != k:
        raise Reject("targets")
    rng.shuffle(targets)
    points = [1, 2, 4, 8, 16, 32]
    ans = sum(pt for pt, p in zip(points, targets) if p in reach)
    if rule == "cycle3":
        absolute = sum(pt for pt, p in zip(points, targets) if _inversions(p) % 2 == 0)
        m1 = (absolute, "took the targets that are even permutations of 1..%d, forgetting that the starting order is odd" % n)
    else:
        absolute = sum(pt for pt, p in zip(points, targets)
                       if _inversions(p) % 2 == _inversions(start) % 2)
        m1 = (absolute, "used permutation parity, which this move does not preserve (the invariant is which tiles sit on odd positions)")
    cands = [m1, (63, "assumed every order can be reached"), (63 - ans, "the complementary set of targets"),
             (0, "assumed no target can be reached")]
    tr = traps(ans, cands)
    if rule == "cycle3":
        move = ("A move picks any three tiles that lie next to each other and cycles them: the block x y z becomes "
                "y z x or z x y.")
        why = ("A cyclic shift of three tiles is an even permutation, so the parity of the order (relative to the "
               "starting order) never changes; cycling adjacent triples generates every even permutation.")
    else:
        move = ("A move picks any three tiles that lie next to each other and reverses that block: x y z becomes "
                "z y x.")
        why = ("Reversing a block of three swaps two tiles whose positions differ by 2, so every tile stays on "
               "positions of the same parity: the set of tiles on odd positions never changes, and within the odd "
               "and within the even positions every rearrangement is possible.")
    lines = ["%s tiles numbered 1 to %d lie in a row in this order:  %s" % (cap(NUMWORD[n]), n, " ".join(map(str, start))),
             "", move, "",
             "Six target orders are listed below, each with a point value. Add up the point values of all target "
             "orders that can be reached from the starting order by some sequence of moves (the sum is 0 if none can "
             "be reached).", ""]
    for i, (pt, p) in enumerate(zip(points, targets)):
        lines.append("- target %d (%d point%s):  %s" % (i + 1, pt, "" if pt == 1 else "s", " ".join(map(str, p))))
    return dict(
        verify_type="integer", expected=ans,
        prompt="\n".join(lines) + footer("integer"),
        params=dict(start=list(start), rule=rule, targets=[list(p) for p in targets], points=points),
        traps=tr,
        estimate=dict(tiles=n, orders=factorial(n), reachable_orders=len(reach), targets=6, reachable_targets=k,
                      brute_force_cases=factorial(n), invariant="permutation parity" if rule == "cycle3"
                      else "set of tiles on odd positions"),
        solution=("%s Breadth-first search over all %d orders confirms: %d orders are reachable. Reachable targets: %s. "
                  "Points: %d." % (why, factorial(n), len(reach),
                                   ", ".join("target %d" % (i + 1) for i, p in enumerate(targets) if p in reach), ans)),
    )


def tiles(rng, level):
    return draw(rng, lambda r: _tiles_once(r, level))
