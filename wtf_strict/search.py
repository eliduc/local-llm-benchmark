"""Exhaustive searches: slow programs that follow the rules of the problems word by word, for very small inputs.
compare_with_search.py compares the solvers with them."""
import itertools

MOD = 998244353


# ---------------------------------------------------------------- task A
def capacities(n, edges):
    """c[i][j] = min edge weight on the tree path (c[i][i] = 0). One DFS per root."""
    adj = [[] for _ in range(n)]
    for a, b, w in edges:
        adj[a].append((b, w)); adj[b].append((a, w))
    c = [[0] * n for _ in range(n)]
    for r in range(n):
        row = c[r]
        seen = [False] * n
        seen[r] = True
        stack = [(r, None)]
        while stack:
            u, m = stack.pop()
            for v, w in adj[u]:
                if not seen[v]:
                    seen[v] = True
                    mv = w if m is None or w < m else m
                    row[v] = mv
                    stack.append((v, mv))
    return c


def bruteforce_pairs(n, edges):
    """{(i,j): f(i,j)} for i<j by enumerating EVERY bipartition. Exact, theory-free."""
    assert n <= 14, "2^N enumeration"
    c = capacities(n, edges)
    full = (1 << n) - 1
    best = [[None] * n for _ in range(n)]
    members = [[v for v in range(n) if s >> v & 1] for s in range(full + 1)]
    for s in range(1, full):               # proper non-empty subsets, both orientations
        ins = members[s]
        outs = members[full ^ s]
        cut = 0
        for x in ins:
            row = c[x]
            for y in outs:
                cut += row[y]
        for x in ins:
            bx = best[x]
            for y in outs:
                if bx[y] is None or cut < bx[y]:
                    bx[y] = cut
    return {(i, j): best[i][j] for i in range(n) for j in range(i + 1, n)}


# ---------------------------------------------------------------- task B
def x_of_permutation(p, n):
    """The literal definition for one permutation (any sequence of distinct values)."""
    x = []
    for i in range(n):
        best = None
        cnt = 0
        for j in range(i, i + n):
            if best is None or p[j] > best:
                best = p[j]
                cnt += 1
        x.append(cnt)
    return tuple(x)


def achievable_by_permutations(n):
    assert n <= 5, "(2N-1)! permutations"
    return {x_of_permutation(p, n) for p in itertools.permutations(range(2 * n - 1))}


# ---------------------------------------------------------------- task C
def descents(A):
    n = len(A); w = [0] * n
    for p in itertools.permutations(A):
        s = 1
        for k, x in enumerate(p): s = s * (k + 1 + x) % MOD
        w[sum(p[k] > p[k + 1] for k in range(n - 1))] += s
    return [x % MOD for x in w]


# ---------------------------------------------------------------- task D
def solve_orders(P, Q):
    P, Q = tuple(P), tuple(Q)
    n = len(P)
    pos0 = [0] * (n + 1)
    for i, v in enumerate(P):
        pos0[v] = i
    seen = {P}
    stack = [P]
    best = P
    while stack:
        cur = stack.pop()
        if cur > best:
            best = cur
        for i in range(n - 1):
            a, b = cur[i], cur[i + 1]
            if pos0[a] > pos0[b]:              # already in the opposite order: this pair is used up
                continue
            nxt = cur[:i] + (b, a) + cur[i + 2:]
            if nxt > Q or nxt in seen:
                continue
            seen.add(nxt)
            stack.append(nxt)
    return best


# ---------------------------------------------------------------- task E
def f_bfs_bitmask(rows):
    h, m = len(rows), len(rows[0])
    start = 0
    for r in range(h):
        for c in range(m):
            if rows[r][c] == "O":
                start |= 1 << (r * m + c)
    rowmask = [((1 << m) - 1) << (r * m) for r in range(h)]
    if bin(start).count("1") % 2:
        return 0                                            # an odd total can never be split evenly
    nbr = []
    for r in range(h):
        for c in range(m):
            nb = []
            if r > 0: nb.append(1 << ((r - 1) * m + c))
            if r + 1 < h: nb.append(1 << ((r + 1) * m + c))
            if c > 0: nb.append(1 << (r * m + c - 1))
            if c + 1 < m: nb.append(1 << (r * m + c + 1))
            nbr.append(nb)

    def good(s):
        for rm in rowmask:
            if bin(s & rm).count("1") & 1:
                return False
        return True

    seen = {start}
    level = [start]
    d = 0
    while level:
        nxt = []
        for s in level:
            if good(s):
                return d
            t = s
            while t:
                low = t & -t
                t ^= low
                base = s ^ low
                for nb in nbr[low.bit_length() - 1]:
                    if not s & nb:
                        ns = base | nb
                        if ns not in seen:
                            seen.add(ns)
                            nxt.append(ns)
        level = nxt
        d += 1
    return 0


def total(rows, f=f_bfs_bitmask):
    n = len(rows)
    return sum(f(rows[lo:hi + 1]) for lo in range(n) for hi in range(lo, n))
