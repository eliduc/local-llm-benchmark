"""Compares the solvers with the exhaustive searches of search.py on small inputs: python compare_with_search.py (about a minute, needs numpy).
Exit code 0: no difference."""
import itertools
import random
import sys
import time

import search
import solve_a
import solve_b
import solve_c
import solve_d
import solve_e

g = random.Random("compare"); bad = 0


def check(name, items, solver, truth, seconds):
    """as many items as fit into the time"""
    global bad
    t = time.time(); n = wrong = 0
    for x in items:
        if time.time() - t > seconds: break
        n += 1; wrong += solver(*x) != truth(*x)
    bad += wrong + (n < 20); print("%s  %s: %d inputs, %d differ" % ("PASS" if not wrong and n >= 20 else "FAIL", name, n, wrong), flush=True)


def trees():
    while True:
        n = g.randint(2, 9); m = g.choice((2, 5, 10 ** 12)); yield n, [(g.randint(0, i - 1), i, g.randint(1, m)) for i in range(1, n)]


def lists():
    for n in (2, 3, 4, 5):
        for a in itertools.islice(itertools.product(range(1, n + 1), repeat=n), 200): yield n, list(a)


def values():
    while True: yield (sorted(g.sample(range(g.choice((12, search.MOD))), g.randint(2, 7))),)


def pairs(low, high):
    while True:
        n = g.randint(low, high); w = g.choice((1, 2, 5, 9)); f = lambda: [v for _, v in sorted((-v + g.random() * w, v) for v in range(1, n + 1))]
        p, q = f(), f()
        if g.random() < .4: g.shuffle(p); g.shuffle(q)
        yield (p, q) if p <= q else (q, p)


def boards(full):
    while True:
        m = g.choice((2, 3, 4, 5, 7)); n = g.randint(2, max(2, 18 // m)); r = []
        while len(r) < n:
            k = g.random()
            if k < full: r += ["O" * m] * g.randint(1, 3)
            elif k < full + .2: r.append("." * m)
            elif k < full + .5 and r: x = list(r[-1]); j = g.randrange(m); x[j] = ".O"[x[j] == "."]; r.append("".join(x))
            else: r.append("".join(g.choice(".O") for _ in range(m)))
        yield (r[:n],)


stack = {n: solve_b.achievable_by_stack(n) for n in (2, 3, 4, 5)}; literal = {n: search.achievable_by_permutations(n) for n in stack}
check("task A", trees(), solve_a.total_fast, lambda n, e: sum(search.bruteforce_pairs(n, e).values()), 8)
check("task B", lists(), lambda n, a: solve_b.count(a, stack[n]), lambda n, a: solve_b.count(a, literal[n]), 8)
check("task C", values(), solve_c.solve, search.descents, 8)
check("task D", pairs(2, 6), solve_d.fast, lambda p, q: list(search.solve_orders(p, q)), 6)
check("task D, larger", pairs(7, 8), solve_d.fast, lambda p, q: list(search.solve_orders(p, q)), 10)
check("task E, no full rows or even width", (b for b in boards(0) if len(b[0][0]) % 2 == 0 or "O" * len(b[0][0]) not in b[0]), solve_e.simple, lambda b: search.total(b) % search.MOD, 10)
check("task E, full rows", boards(.4), solve_e.wide, lambda b: search.total(b) % search.MOD, 12)
sys.exit(1 if bad else 0)
