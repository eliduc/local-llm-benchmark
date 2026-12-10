# -*- coding: utf-8 -*-
"""Graph and game reasoning: optimal play on a small layered game graph, mutual reachability in
a directed graph, a subtraction game counted over a long range, a shortest route under a toll
limit, and a three-pile game with a different move set per pile."""
import heapq
from functools import lru_cache

from .common import NUMWORD, Reject, footer, cap, join_and, traps, draw

# ----------------------------------------------------------------------------------------------
# Optimal play on a layered game graph (alternating maximiser / minimiser)
# ----------------------------------------------------------------------------------------------


def game_value(children, payoff, node, maximiser=True, mode="minimax"):
    """Value of the token game from `node`. mode: minimax | maximax | minimin."""
    if not children[node]:
        return payoff[node]
    vals = [game_value(children, payoff, c, not maximiser, mode) for c in children[node]]
    if mode == "maximax":
        return max(vals)
    if mode == "minimin":
        return min(vals)
    return max(vals) if maximiser else min(vals)


def _minimax_once(rng, level):
    sizes = [1, rng.choice([2, 3]), rng.choice([4, 5]), rng.choice([6, 7])]
    names = ["S"] + [ch for ch in "ABCDEFGHJKLMNPQRTUVWXYZ"]
    layer_nodes, idx = [], 0
    for sz in sizes:
        layer_nodes.append(list(range(idx, idx + sz)))
        idx += sz
    n = idx
    children = [[] for _ in range(n)]
    for li in range(len(sizes) - 1):
        nxt = layer_nodes[li + 1]
        for u in layer_nodes[li]:
            children[u] = sorted(rng.sample(nxt, rng.choice([2, 2, 3]) if len(nxt) >= 3 else 2))
        for v in nxt:                                           # every node must be reachable
            if not any(v in children[u] for u in layer_nodes[li]):
                u = rng.choice(layer_nodes[li])
                children[u] = sorted(set(children[u]) | {v})
    leaves = layer_nodes[-1]
    pays = rng.sample(range(1, 40), len(leaves))
    payoff = dict(zip(leaves, pays))
    ans = game_value(children, payoff, 0, True)
    swapped = game_value(children, payoff, 0, False)
    mx = game_value(children, payoff, 0, True, "maximax")
    mn = game_value(children, payoff, 0, True, "minimin")
    # greedy: the mover always heads for the child whose best leaf is best for him, ignoring the opponent
    cands = [(swapped, "let Min make the first move (roles swapped)"),
             (mx, "took the largest payoff reachable, as if Min cooperated"),
             (mn, "took the smallest payoff reachable, as if Max cooperated")]
    tr = traps(ans, cands)
    lines = ["Two players, Max and Min, play a game with one token on the directed graph below. The token starts on "
             "node S. The players move alternately, Max first; a move pushes the token along one arrow leaving its "
             "current node. When the token reaches a node without outgoing arrows the game ends, and Min pays Max the "
             "number of points written on that node. Max wants this number to be as large as possible, Min as small "
             "as possible, and both play perfectly.", "", "Arrows:"]
    for u in range(n):
        if children[u]:
            lines.append("- %s -> %s" % (names[u], ", ".join(names[c] for c in children[u])))
    lines += ["", "Points on the end nodes: " + ", ".join("%s = %d" % (names[v], payoff[v]) for v in leaves) + ".", "",
              "How many points does Max receive?"]
    return dict(
        verify_type="integer", expected=ans,
        prompt="\n".join(lines) + footer("integer"),
        params=dict(children=children, payoff=[[v, payoff[v]] for v in leaves]),
        traps=tr,
        estimate=dict(nodes=n, depth=len(sizes) - 1, end_nodes=len(leaves), brute_force_cases=n),
        solution=("Backward induction: the last mover before an end node is Max (third move), so each node of the "
                  "third layer is worth the maximum of its end nodes; each node of the second layer (Min to move) is "
                  "worth the minimum of its successors; S (Max to move) is worth the maximum. Value of S: %d." % ans),
    )


def minimax(rng, level):
    return draw(rng, lambda r: _minimax_once(r, level))


# ----------------------------------------------------------------------------------------------
# Mutual reachability in a directed graph
# ----------------------------------------------------------------------------------------------

def reach_from(n, edges, src):
    adj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
    seen = {src}
    stack = [src]
    while stack:
        u = stack.pop()
        for w in adj[u]:
            if w not in seen:
                seen.add(w)
                stack.append(w)
    return seen


def _scc_once(rng, level):
    n = rng.choice([11, 12, 13])
    m = rng.randint(n + 5, n + 9)
    pairs = [(u, v) for u in range(n) for v in range(n) if u != v]
    edges = rng.sample(pairs, m)
    if any((v, u) in edges for u, v in edges):
        raise Reject("two-way pair")
    k = rng.randrange(n)
    fwd = reach_from(n, edges, k)
    back = reach_from(n, [(v, u) for u, v in edges], k)
    both = (fwd & back) - {k}
    und = reach_from(n, edges + [(v, u) for u, v in edges], k)
    if not (3 <= len(both) <= 6 and len(fwd) - 1 >= len(both) + 2 and len(back) - 1 >= len(both) + 2
            and len(und) == n and len(fwd) != len(back)):
        raise Reject("shape")
    def total(nodes):
        return sum(v + 1 for v in nodes)
    ans = total(both)
    cands = [(total(fwd - {k}), "took every node reachable FROM node %d" % (k + 1)),
             (total(back - {k}), "took every node that can REACH node %d" % (k + 1)),
             (ans + k + 1, "included node %d itself" % (k + 1)),
             (len(both), "gave the number of such nodes instead of the sum of their numbers"),
             (total(und - {k}), "ignored the direction of the arrows")]
    tr = traps(ans, cands)
    rng.shuffle(edges)
    prompt = ("A directed graph has %d nodes, numbered 1 to %d, and the following %d arrows (u -> v means you can go "
              "from u to v, not back):\n%s\n\n"
              "Consider the nodes X other than node %d that have both properties: X can be reached from node %d by "
              "following arrows, and node %d can be reached from X by following arrows. Add up the numbers of all "
              "these nodes. What is the sum?"
              % (n, n, m, ", ".join("%d -> %d" % (u + 1, v + 1) for u, v in edges), k + 1, k + 1, k + 1))
    return dict(
        verify_type="integer", expected=ans,
        prompt=prompt + footer("integer"),
        params=dict(n=n, edges=[list(e) for e in edges], node=k),
        traps=tr,
        estimate=dict(nodes=n, arrows=m, reachable_from=len(fwd) - 1, can_reach=len(back) - 1,
                      mutually_reachable=len(both), brute_force_cases=2 * m),
        solution=("Reachable from node %d: {%s}. Nodes that can reach node %d: {%s}. In both sets (node %d excluded): "
                  "{%s}. Sum of their numbers: %d."
                  % (k + 1, ", ".join(str(v + 1) for v in sorted(fwd - {k})), k + 1,
                     ", ".join(str(v + 1) for v in sorted(back - {k})), k + 1,
                     ", ".join(str(v + 1) for v in sorted(both)), ans)),
    )


def scc(rng, level):
    return draw(rng, lambda r: _scc_once(r, level), tries=400000)


# ----------------------------------------------------------------------------------------------
# Subtraction game: number of winning pile sizes in a long range
# ----------------------------------------------------------------------------------------------

def subtraction_wins(moves, upto):
    """win[n] for 0 <= n <= upto: the player to move wins a pile of n (normal play: a player who
    cannot move loses)."""
    win = [False] * (upto + 1)
    for n in range(1, upto + 1):
        win[n] = any(s <= n and not win[n - s] for s in moves)
    return win


def _period(seq, maxp=60, settle=150):
    """(pre_period, period) of an eventually periodic list, or None."""
    n = len(seq)
    for p in range(1, maxp):
        if all(seq[i] == seq[i + p] for i in range(settle, n - p)):
            pre = settle
            while pre > 0 and seq[pre - 1] == seq[pre - 1 + p]:
                pre -= 1
            return pre, p
    return None


def _subgame_once(rng, level):
    moves = sorted(rng.sample(range(1, 10), 3))
    win = subtraction_wins(moves, 600)
    pp = _period(win)
    if pp is None:
        raise Reject("no period found")
    pre, p = pp
    if pre > 6:
        raise Reject("long pre-period")
    if not 7 <= p <= 16 or p == moves[0] + moves[-1]:
        raise Reject("period too short, too long, or the textbook min+max")
    N = rng.randrange(400, 3000)
    if (N - pre) % p in (0, p - 1) or N % p == 0:
        raise Reject("range ends on a period boundary")
    full = subtraction_wins(moves, N)
    ans = sum(full[1:N + 1])
    per_period = sum(win[pre + 1:pre + p + 1])
    guess_p = moves[0] + moves[-1]
    textbook = sum(1 for n in range(1, N + 1) if n % guess_p >= moves[0])
    cands = [(N - ans, "counted the pile sizes that are LOSSES for the first player"),
             (textbook, "assumed the losing sizes are exactly n mod %d < %d (period min+max)" % (guess_p, moves[0])),
             ((N // p) * per_period, "counted complete periods only and dropped the last %d sizes" % (N % p)),
             (ans + 1, "counted the empty pile as a win"),
             (-(-N * per_period // p), "scaled the density of one period and rounded up")]
    tr = traps(ans, cands)
    prompt = ("Two players take turns removing stones from a single pile. On each turn the player must remove exactly "
              "%d, %d or %d stones (never more stones than the pile holds). A player who has no legal move on his turn "
              "loses.\n\nFor how many starting pile sizes n with 1 <= n <= %d does the player who moves first win, "
              "assuming perfect play by both?" % (moves[0], moves[1], moves[2], N))
    losing = [n for n in range(0, pre + p) if not win[n]]
    return dict(
        verify_type="integer", expected=ans,
        prompt=prompt + footer("integer"),
        params=dict(moves=moves, N=N),
        traps=tr,
        estimate=dict(period=p, pre_period=pre, wins_per_period=per_period, range=N, brute_force_cases=N),
        solution=("Mark each size L (loss for the mover) or W: n is W exactly when some n - s (s in {%s}) is L. "
                  "The pattern is periodic with period %d%s; the losing sizes below %d are %s. Each full period holds "
                  "%d winning sizes; counting the %d full periods and the remainder gives %d winning sizes in 1..%d."
                  % (", ".join(map(str, moves)), p, "" if pre == 0 else " after a pre-period of %d" % pre, pre + p,
                     ", ".join(map(str, losing)), per_period, (N - pre) // p, ans, N)),
    )


def subgame(rng, level):
    return draw(rng, lambda r: _subgame_once(r, level), tries=400000)


# ----------------------------------------------------------------------------------------------
# Shortest route with at most one toll road
# ----------------------------------------------------------------------------------------------

def toll_shortest(n, edges, src, dst, max_toll):
    """Dijkstra on (node, tolls used). edges: (u, v, w, is_toll), undirected."""
    adj = [[] for _ in range(n)]
    for u, v, w, t in edges:
        adj[u].append((v, w, t))
        adj[v].append((u, w, t))
    best = {}
    pq = [(0, src, 0)]
    while pq:
        d, u, k = heapq.heappop(pq)
        if (u, k) in best:
            continue
        best[(u, k)] = d
        for v, w, t in adj[u]:
            k2 = k + (1 if t else 0)
            if k2 <= max_toll and (v, k2) not in best:
                heapq.heappush(pq, (d + w, v, k2))
    ds = [best[(dst, k)] for k in range(max_toll + 1) if (dst, k) in best]
    return min(ds) if ds else None


def _fewest_roads(n, edges, src, dst, max_toll):
    """Fastest among the routes with the fewest roads (at most max_toll toll roads)."""
    adj = [[] for _ in range(n)]
    for u, v, w, t in edges:
        adj[u].append((v, w, t))
        adj[v].append((u, w, t))
    frontier = {(src, 0): 0}
    seen = set(frontier)
    while frontier:
        hits = [d for (u, k), d in frontier.items() if u == dst]
        if hits:
            return min(hits)
        nxt = {}
        for (u, k), d in frontier.items():
            for v, w, t in adj[u]:
                k2 = k + (1 if t else 0)
                if k2 <= max_toll and (v, k2) not in seen:
                    nxt[(v, k2)] = min(nxt.get((v, k2), 10 ** 9), d + w)
        seen |= set(nxt)
        frontier = nxt
    return None


_TOWNS = ["Arden", "Brill", "Corby", "Dunmore", "Elton", "Farley", "Galton", "Harwick", "Ilsley", "Kelby"]


def _tollpath_once(rng, level):
    n = rng.choice([8, 9])
    towns = sorted(rng.sample(_TOWNS, n))
    pairs = [(u, v) for u in range(n) for v in range(u + 1, n)]
    m = rng.randint(n + 6, n + 9)
    chosen = sorted(rng.sample(pairs, m))
    edges = []
    for u, v in chosen:
        toll = rng.random() < 0.4
        edges.append((u, v, rng.randint(2, 6) if toll else rng.randint(5, 14), toll))
    src, dst = rng.sample(range(n), 2)
    if any({u, v} == {src, dst} for u, v, _, _ in edges):
        raise Reject("direct road")
    free = toll_shortest(n, edges, src, dst, 0)
    one = toll_shortest(n, edges, src, dst, 1)
    two = toll_shortest(n, edges, src, dst, 2)
    anyt = toll_shortest(n, edges, src, dst, n)
    if None in (free, one, two, anyt) or not (anyt <= two < one < free):
        raise Reject("the toll limit does not bind")
    ntoll = sum(1 for e in edges if e[3])
    if not 4 <= ntoll <= 7:
        raise Reject("toll count")
    cands = [(anyt, "ignored the limit on toll roads"),
             (free, "used no toll road at all"),
             (two, "allowed two toll roads"),
             (_fewest_roads(n, edges, src, dst, 1), "took the route with the fewest roads instead of the fastest one")]
    tr = traps(one, cands)
    lines = ["%s towns are connected by the roads listed below. Every road can be driven in both directions and takes "
             "the stated number of minutes; roads marked (toll) are toll roads." % cap(NUMWORD[n]), ""]
    for u, v, w, t in edges:
        lines.append("- %s - %s: %d min%s" % (towns[u], towns[v], w, " (toll)" if t else ""))
    lines += ["", "You want to drive from %s to %s and you are willing to use at most ONE toll road on the whole trip. "
              "What is the smallest possible total driving time in minutes?" % (towns[src], towns[dst])]
    return dict(
        verify_type="integer", expected=one,
        prompt="\n".join(lines) + footer("integer"),
        params=dict(n=n, edges=[[u, v, w, bool(t)] for u, v, w, t in edges], src=src, dst=dst, max_toll=1),
        traps=tr,
        estimate=dict(towns=n, roads=m, toll_roads=ntoll, unrestricted=anyt, toll_free=free,
                      brute_force_cases="simple paths between two of %d towns" % n),
        solution=("Shortest-path search on the states (town, toll roads used so far): with no toll road the best "
                  "route takes %d min, with at most one toll road %d min, with unlimited toll roads %d min. "
                  "Answer: %d." % (free, one, anyt, one)),
    )


def tollpath(rng, level):
    return draw(rng, lambda r: _tollpath_once(r, level), tries=400000)


# ----------------------------------------------------------------------------------------------
# Three piles, a different move set per pile: for how many sizes of pile 1 does the mover win
# ----------------------------------------------------------------------------------------------

def grundy_seq(moves, upto):
    g = [0] * (upto + 1)
    for n in range(1, upto + 1):
        s = set(g[n - x] for x in moves if x <= n)
        v = 0
        while v in s:
            v += 1
        g[n] = v
    return g


def piles_count(movesets, b, c, X):
    """Number of x in 1..X for which the position (x, b, c) is a win for the player to move.
    Sprague-Grundy: the mover wins exactly when the XOR of the three pile values is non-zero."""
    g1 = grundy_seq(movesets[0], X)
    t = grundy_seq(movesets[1], b)[b] ^ grundy_seq(movesets[2], c)[c]
    return sum(1 for x in range(1, X + 1) if g1[x] != t), t, g1


def _piles_once(rng, level):
    movesets = [sorted(rng.sample(range(1, 8), 3)) for _ in range(3)]
    if len(set(map(tuple, movesets))) < 3:
        raise Reject("want three different move sets")
    b, c = rng.randint(17, 40), rng.randint(17, 40)
    X = rng.randrange(60, 121)
    ans, t, g1 = piles_count(movesets, b, c, X)
    g2, g3 = grundy_seq(movesets[1], b)[b], grundy_seq(movesets[2], c)[c]
    pp = _period(g1 + grundy_seq(movesets[0], 400)[X + 1:], settle=120)
    if pp is None or pp[1] < 6 or X % pp[1] == 0:
        raise Reject("pile 1 sequence: short period or range on a period boundary")
    if t == 0 or g2 == 0 or g3 == 0 or max(g1) < 3:
        raise Reject("want non-trivial pile values")
    losses = X - ans
    if not 8 <= losses <= X // 2:
        raise Reject("the target value is too rare or too common in pile 1's sequence")
    nim = sum(1 for x in range(1, X + 1) if x != (b ^ c))
    heur = [lambda n, ms=ms: n % (max(ms) + 1) for ms in movesets]
    ht = heur[1](b) ^ heur[2](c)
    heur_cnt = sum(1 for x in range(1, X + 1) if heur[0](x) != ht)
    same, _, _ = piles_count([movesets[0]] * 3, b, c, X)
    zero = sum(1 for x in range(1, X + 1) if g1[x] != 0)
    plus = sum(1 for x in range(1, X + 1) if g1[x] != g2 + g3)
    cands = [(losses, "counted the sizes for which the player to move LOSES"),
             (zero, "ignored piles 2 and 3: counted the sizes where pile 1 alone is a win"),
             (heur_cnt, "took each pile's value as size mod (largest move + 1)"),
             (nim, "used plain Nim: XOR of the pile sizes instead of their Grundy values"),
             (same, "used pile 1's move set for all three piles"),
             (plus, "added the values of piles 2 and 3 instead of XOR-ing them")]
    tr = traps(ans, cands)

    def mv(ms):
        return "%s or %d" % (", ".join(map(str, ms[:-1])), ms[-1])
    lines = ["Two players play with three piles of stones and move alternately. A move consists of choosing one pile "
             "and removing stones from it; the number of stones removed must be one of the amounts allowed for that "
             "pile (and cannot exceed what the pile holds):", "",
             "- pile 1: remove %s stones" % mv(movesets[0]),
             "- pile 2: remove %s stones" % mv(movesets[1]),
             "- pile 3: remove %s stones" % mv(movesets[2]), "",
             "A player who has no legal move on his turn loses. Pile 2 holds %d stones and pile 3 holds %d stones."
             % (b, c), "",
             "For how many sizes x of pile 1, with 1 <= x <= %d, can the player who moves first force a win from the "
             "position (x, %d, %d)?" % (X, b, c)]
    return dict(
        verify_type="integer", expected=ans,
        prompt="\n".join(lines) + footer("integer"),
        params=dict(movesets=movesets, b=b, c=c, X=X),
        traps=tr,
        estimate=dict(range=X, pile1_period=pp[1], pile1_pre_period=pp[0], value_pile2=g2, value_pile3=g3,
                      brute_force_cases=(X + 1) * (b + 1) * (c + 1)),
        solution=("Each pile is an independent game whose Grundy value is the mex of the values reachable with that "
                  "pile's own move set. Pile 2 (%d stones) has value %d and pile 3 (%d stones) has value %d, XOR = %d. "
                  "The mover wins exactly when pile 1's value differs from %d. Pile 1's values are periodic with "
                  "period %d%s; among x = 1..%d the value %d occurs %d times, so the mover wins for %d sizes."
                  % (b, g2, c, g3, t, t, pp[1], "" if pp[0] == 0 else " after a pre-period of %d" % pp[0], X, t,
                     losses, ans)),
    )


def piles(rng, level):
    return draw(rng, lambda r: _piles_once(r, level), tries=400000)
