# -*- coding: utf-8 -*-
"""Probability with exact rational answers: a two-stage Bayes urn, a 'which colour runs out
first' problem, an absorbing random walk and a race between two patterns."""
from fractions import Fraction
from functools import lru_cache
from math import comb

from .common import Reject, footer, fstr, fpair, join_and, traps, draw

# ----------------------------------------------------------------------------------------------
# Two-stage urn (transfer, then draw two) - posterior of the transferred ball
# ----------------------------------------------------------------------------------------------


def urn_posterior(a, b, c, d, evidence):
    """P(moved ball red | evidence). Urn A: a red, b blue. Urn B: c red, d blue. One ball moves
    A -> B, then two balls are drawn from B without replacement; evidence = number of reds drawn."""
    def like(red, blue):
        tot = comb(red + blue, 2)
        return Fraction(comb(red, evidence) * comb(blue, 2 - evidence), tot)
    pr = Fraction(a, a + b)
    lr, lb = like(c + 1, d), like(c, d + 1)
    pe = pr * lr + (1 - pr) * lb
    return pr * lr / pe, pr, lr, lb, pe


def _urn_once(rng, level):
    a, b = rng.randint(2, 7), rng.randint(2, 7)
    c, d = rng.randint(2, 6), rng.randint(2, 6)
    ev = rng.choice([0, 1, 2, 2])
    post, pr, lr, lb, pe = urn_posterior(a, b, c, d, ev)
    if a == b or post.denominator < 12 or post == pr:
        raise Reject("too round")
    evtxt = {2: "Both of them are red", 1: "Exactly one of them is red", 0: "Both of them are blue"}[ev]
    cands = [(fpair(pr), "the prior a/(a+b), evidence ignored"),
             (fpair(lr / (lr + lb)), "compared the two likelihoods without weighting by the prior"),
             (fpair(1 - post), "the posterior of the opposite event (moved ball blue)"),
             (fpair(lr), "P(evidence | moved ball red) instead of the posterior"),
             (fpair(pr * lr), "the joint probability, not divided by P(evidence)")]
    tr = traps(fpair(post), cands)
    prompt = ("Urn A contains %d red and %d blue balls. Urn B contains %d red and %d blue balls. One ball is drawn "
              "at random from urn A and put into urn B without anyone looking at it. Then two balls are drawn at "
              "random from urn B, without replacement. %s.\n\n"
              "What is the probability that the ball moved from urn A to urn B was red?" % (a, b, c, d, evtxt))
    return dict(
        verify_type="fraction", expected=fpair(post),
        prompt=prompt + footer("fraction"),
        params=dict(a=a, b=b, c=c, d=d, reds_drawn=ev),
        traps=tr,
        estimate=dict(stages=2, brute_force_cases=(a + b) * comb(c + d + 1, 2), denominator=post.denominator),
        solution=("P(moved red) = %s. P(evidence | moved red) = %s, P(evidence | moved blue) = %s. "
                  "P(evidence) = %s. Posterior = %s * %s / %s = %s."
                  % (fstr(pr), fstr(lr), fstr(lb), fstr(pe), fstr(pr), fstr(lr), fstr(pe), fstr(post))),
    )


def urn(rng, level):
    return draw(rng, lambda r: _urn_once(r, level))


# ----------------------------------------------------------------------------------------------
# Which colour runs out first
# ----------------------------------------------------------------------------------------------

def exhaust_first(counts, target):
    """P(colour `target` is the first to be completely drawn) when all marbles are drawn one by
    one without replacement. Exact DP over the remaining counts."""
    @lru_cache(maxsize=None)
    def f(state):
        tot = sum(state)
        p = Fraction(0)
        for i, c in enumerate(state):
            if not c:
                continue
            nxt = state[:i] + (c - 1,) + state[i + 1:]
            if c == 1:
                if i == target:
                    p += Fraction(c, tot)
            else:
                p += Fraction(c, tot) * f(nxt)
        return p
    return f(tuple(counts))


_MARBLE = ["red", "green", "blue", "yellow", "white", "black"]


def _exhaust_once(rng, level):
    k = 3
    counts = rng.sample(range(2, 10), k)
    cols = rng.sample(_MARBLE, k)
    target = rng.randrange(k)
    p = exhaust_first(counts, target)
    r = counts[target]
    others = [c for i, c in enumerate(counts) if i != target]
    indep = Fraction(1)
    for c in others:
        indep *= Fraction(c, r + c)
    inv = Fraction(1, r) / sum(Fraction(1, c) for c in counts)
    tot = sum(counts)
    cands = [(fpair(indep), "multiplied P(last %s before last X) for the two other colours as if independent" % cols[target]),
             (fpair(inv), "weighted the colours inversely to their counts"),
             (fpair(Fraction(r, tot)), "the probability that the LAST marble drawn is %s" % cols[target]),
             (fpair(1 - Fraction(r, tot)), "1 minus the share of %s marbles" % cols[target]),
             (fpair(Fraction(1, k)), "assumed all colours equally likely")]
    tr = traps(fpair(p), cands)
    prompt = ("A bag contains %s marbles. Marbles are drawn at random one at a time, without replacement, until the "
              "bag is empty.\n\nWhat is the probability that %s is the first colour to run out - that is, the last "
              "%s marble is drawn before the last marble of each of the other two colours?"
              % (join_and(["%d %s" % (c, col) for c, col in zip(counts, cols)]), cols[target], cols[target]))
    o1, o2 = others
    return dict(
        verify_type="fraction", expected=fpair(p),
        prompt=prompt + footer("fraction"),
        params=dict(counts=counts, target=target),
        traps=tr,
        estimate=dict(marbles=tot, dp_states=(counts[0] + 1) * (counts[1] + 1) * (counts[2] + 1),
                      brute_force_cases="%d!/(%s)" % (tot, "*".join("%d!" % c for c in counts)),
                      denominator=p.denominator),
        solution=("Look at the draw order backwards. The last %s comes before the last marble of colour X exactly when "
                  "the very last marble among those two colours is of colour X: probability x/(r+x). By inclusion-"
                  "exclusion over the two other colours (r=%d, x=%d, y=%d): 1 - r/(r+x) - r/(r+y) + r/(r+x+y) = "
                  "1 - %s - %s + %s = %s."
                  % (cols[target], r, o1, o2, fstr(Fraction(r, r + o1)), fstr(Fraction(r, r + o2)),
                     fstr(Fraction(r, tot)), fstr(p))),
    )


def exhaust(rng, level):
    return draw(rng, lambda r: _exhaust_once(r, level))


# ----------------------------------------------------------------------------------------------
# Absorbing random walk on a small graph
# ----------------------------------------------------------------------------------------------

def solve_linear(A, b):
    """Solve A x = b exactly (Fractions, Gauss-Jordan)."""
    n = len(A)
    M = [[Fraction(v) for v in row] + [Fraction(bi)] for row, bi in zip(A, b)]
    for col in range(n):
        piv = next((r for r in range(col, n) if M[r][col] != 0), None)
        if piv is None:
            raise Reject("singular system")
        M[col], M[piv] = M[piv], M[col]
        pv = M[col][col]
        M[col] = [v / pv for v in M[col]]
        for r in range(n):
            if r != col and M[r][col] != 0:
                f = M[r][col]
                M[r] = [v - f * w for v, w in zip(M[r], M[col])]
    return [M[i][n] for i in range(n)]


def walk_hit(n, edges, start, goal, trap):
    """P(walk from start reaches goal before trap); each step to a uniformly random neighbour."""
    nb = [[] for _ in range(n)]
    for u, v in edges:
        nb[u].append(v)
        nb[v].append(u)
    trans = [v for v in range(n) if v not in (goal, trap)]
    idx = dict((v, i) for i, v in enumerate(trans))
    A = [[0] * len(trans) for _ in trans]
    b = [0] * len(trans)
    for v in trans:
        i = idx[v]
        A[i][i] = Fraction(1)
        for w in nb[v]:
            pr = Fraction(1, len(nb[v]))
            if w == goal:
                b[i] += pr
            elif w != trap:
                A[i][idx[w]] -= pr
    x = solve_linear(A, b)
    return x[idx[start]], nb


def _bfs_dist(nb, src):
    dist = {src: 0}
    q = [src]
    for u in q:
        for w in nb[u]:
            if w not in dist:
                dist[w] = dist[u] + 1
                q.append(w)
    return dist


def _walk_once(rng, level):
    n = 7
    names = "ABCDEFG"
    order = list(range(n))
    rng.shuffle(order)
    start, goal, trap = order[0], order[1], order[2]
    pairs = [(u, v) for u in range(n) for v in range(u + 1, n)]
    m = rng.randint(9, 11)
    edges = sorted(rng.sample(pairs, m))
    if (min(goal, trap), max(goal, trap)) in edges:
        raise Reject("goal and trap adjacent")
    nb = [[] for _ in range(n)]
    for u, v in edges:
        nb[u].append(v)
        nb[v].append(u)
    if any(len(x) < 2 for x in nb) or len(nb[start]) < 2:
        raise Reject("degree")
    if goal in nb[start] or trap in nb[start]:
        raise Reject("start next to an end node")
    d0 = _bfs_dist(nb, start)
    if len(d0) < n:
        raise Reject("disconnected")
    # every transient node must be able to reach an end without passing through the other end... (connected is enough)
    p, _ = walk_hit(n, edges, start, goal, trap)
    if p.denominator < 20 or p.denominator > 400 or p == Fraction(1, 2):
        raise Reject("too round or too ugly")
    dg, dt = d0[goal], d0[trap]
    first = Fraction(sum(1 for w in nb[start] if _bfs_dist(nb, w)[goal] < _bfs_dist(nb, w)[trap]), len(nb[start]))
    cands = [(fpair(1 - p), "the probability of stopping at the other end node"),
             (fpair(Fraction(dt, dg + dt)), "weighted the two ends by their distances from the start"),
             (fpair(Fraction(len(nb[goal]), len(nb[goal]) + len(nb[trap]))), "weighted the two ends by their numbers of neighbours"),
             (fpair(first), "looked one step ahead only: the share of first moves that lead closer to the goal"),
             (fpair(Fraction(1, 2)), "assumed the two ends are equally likely")]
    tr = traps(fpair(p), cands)
    prompt = ("A token moves on a network with seven nodes A, B, C, D, E, F, G. The connections (each usable in both "
              "directions) are:\n%s\n\nThe token starts at %s. At every step it moves to one of the nodes connected "
              "to its current node, each of them with equal probability (it may go back where it came from). It "
              "stops as soon as it reaches %s or %s.\n\nWhat is the probability that it stops at %s?"
              % (", ".join("%s-%s" % (names[u], names[v]) for u, v in edges), names[start], names[goal], names[trap],
                 names[goal]))
    return dict(
        verify_type="fraction", expected=fpair(p),
        prompt=prompt + footer("fraction"),
        params=dict(n=n, edges=[list(e) for e in edges], start=start, goal=goal, trap=trap),
        traps=tr,
        estimate=dict(nodes=n, edges=m, unknowns=n - 2, denominator=p.denominator,
                      brute_force_cases="infinite walk; a %d-unknown linear system" % (n - 2)),
        solution=("Let h(v) be the probability of stopping at %s when the token is at v: h(%s) = 1, h(%s) = 0, and for "
                  "every other node h(v) is the average of h over the neighbours of v. Solving these %d linear "
                  "equations exactly gives h(%s) = %s."
                  % (names[goal], names[goal], names[trap], n - 2, names[start], fstr(p))),
    )


def walk(rng, level):
    return draw(rng, lambda r: _walk_once(r, level), tries=200000)


# ----------------------------------------------------------------------------------------------
# Race between two patterns on a biased three-way spinner
# ----------------------------------------------------------------------------------------------

def race_probability(probs, pat_a, pat_b):
    """P(pattern A appears before pattern B) in i.i.d. draws; probs: {symbol: Fraction}.
    Automaton over the prefixes of both patterns, then an exact linear solve."""
    syms = sorted(probs)
    prefixes = sorted(set(p[:i] for p in (pat_a, pat_b) for i in range(len(p) + 1)), key=lambda s: (len(s), s))

    def step(state, ch):
        s = state + ch
        while s not in prefixes:
            s = s[1:]
        return s
    trans = [s for s in prefixes if s not in (pat_a, pat_b)]
    idx = dict((s, i) for i, s in enumerate(trans))
    A = [[Fraction(0)] * len(trans) for _ in trans]
    b = [Fraction(0)] * len(trans)
    for s in trans:
        i = idx[s]
        A[i][i] += 1
        for ch in syms:
            t = step(s, ch)
            if t == pat_a:
                b[i] += probs[ch]
            elif t != pat_b:
                A[i][idx[t]] -= probs[ch]
    x = solve_linear(A, b)
    return x[idx[""]], len(trans)


_SPIN = [("red", "R"), ("green", "G"), ("blue", "B")]
_SPIN_PROBS = [(Fraction(1, 2), Fraction(1, 3), Fraction(1, 6)), (Fraction(1, 2), Fraction(1, 4), Fraction(1, 4)),
               (Fraction(2, 5), Fraction(2, 5), Fraction(1, 5)), (Fraction(1, 2), Fraction(3, 10), Fraction(1, 5)),
               (Fraction(3, 5), Fraction(1, 5), Fraction(1, 5)), (Fraction(1, 3), Fraction(1, 2), Fraction(1, 6)),
               (Fraction(2, 3), Fraction(1, 6), Fraction(1, 6)), (Fraction(3, 8), Fraction(3, 8), Fraction(1, 4))]


def _race_once(rng, level):
    pv = list(rng.choice(_SPIN_PROBS))
    rng.shuffle(pv)
    probs = dict((s, p) for (_, s), p in zip(_SPIN, pv))
    la, lb = rng.choice([(3, 4), (4, 3), (4, 4)])
    pa = "".join(rng.choice("RGB") for _ in range(la))
    pb = "".join(rng.choice("RGB") for _ in range(lb))
    if pa in pb or pb in pa:
        raise Reject("one pattern contains the other")
    if len(set(pa)) < 2 or len(set(pb)) < 2:
        raise Reject("constant pattern")
    # the patterns must interact: a proper suffix of one is a prefix of the other
    def overlap(x, y):
        return any(x[-i:] == y[:i] for i in range(1, min(len(x), len(y))))
    if not (overlap(pa, pb) and overlap(pb, pa)):
        raise Reject("patterns do not overlap both ways")
    p, nstates = race_probability(probs, pa, pb)

    def pp(pat):
        out = Fraction(1)
        for ch in pat:
            out *= probs[ch]
        return out
    naive = pp(pa) / (pp(pa) + pp(pb))
    if p == naive or p.denominator > 3000 or p.denominator < 20 or abs(p - naive) < Fraction(1, 25):
        raise Reject("naive ratio too close / ugly numbers")
    word = dict((s, w) for w, s in _SPIN)
    cands = [(fpair(naive), "compared the probabilities of the two blocks: P(A)/(P(A)+P(B))"),
             (fpair(1 - p), "the probability that the other player wins"),
             (fpair(Fraction(1, 2)), "assumed a fair race"),
             (fpair(pp(pa)), "the probability that the first %d spins already spell Ann's block" % la)]
    tr = traps(fpair(p), cands)
    prompt = ("A spinner lands on red with probability %s, on green with probability %s and on blue with probability "
              "%s; the spins are independent. It is spun again and again and the results are written down in a row.\n\n"
              "Ann wins as soon as the most recent %d results are, in this order: %s.\n"
              "Bob wins as soon as the most recent %d results are, in this order: %s.\n"
              "The spinning stops the moment one of them has won.\n\n"
              "What is the probability that Ann wins?"
              % (fstr(probs["R"]), fstr(probs["G"]), fstr(probs["B"]),
                 la, ", ".join(word[c] for c in pa), lb, ", ".join(word[c] for c in pb)))
    return dict(
        verify_type="fraction", expected=fpair(p),
        prompt=prompt + footer("fraction"),
        params=dict(probs=dict((s, fpair(q)) for s, q in sorted(probs.items())), ann=pa, bob=pb),
        traps=tr,
        estimate=dict(pattern_lengths=[la, lb], unknowns=nstates, denominator=p.denominator,
                      brute_force_cases="infinite; a %d-state Markov chain" % nstates),
        solution=("States = how much of each block the recent results already match (the %d proper prefixes of the "
                  "two blocks, including 'nothing'). Writing the first-step equation for every state and solving the "
                  "%d linear equations exactly gives P(Ann wins) = %s. (Comparing the block probabilities alone would "
                  "give %s, which is wrong because the blocks overlap.)" % (nstates, nstates, fstr(p), fstr(naive))),
    )


def race(rng, level):
    return draw(rng, lambda r: _race_once(r, level), tries=200000)
