"""Task D, exact, O(N log N), a few seconds for N = 10^6: our own program after the idea of the contest's published explanation.
The problem itself: see README.md, "The problems".

A result R (R != P after the common prefix with Q is cut off) is reachable iff no index k becomes "bad". While R is built from
the left we keep the open candidates k as pairs (w, h): w = R[k+1], h = smallest start position among R[k..now]; a candidate is
closed by a later value v < w that starts before h. `top` is the strictest one; weaker ones are never stored.
The program goes place by place along Q, then chooses directly through a tree of the largest unused values.

python solve_d.py < input > output
"""
import sys


class State:
    __slots__ = ("P", "X", "pm", "last", "S", "z")

    def __init__(s, P):
        n = len(P); s.P = P; s.X = [0] * (n + 1)
        for i, v in enumerate(P): s.X[v] = i
        s.pm = [n + 1] * (n + 1)                       # pm[h] = smallest value among the first h places of P
        for i, v in enumerate(P): s.pm[i + 1] = min(s.pm[i], v)
        s.last = 0; s.S = []; s.z = False

    def ok(s, u):
        """may u be the next value?"""
        l = s.last
        if not l: return True
        xl, xu = s.X[l], s.X[u]
        if xl < xu:
            if l > u and not s.z: return s.pm[xl] < u  # a new candidate (w = u, h = xl) must still be closable
            return True
        if s.S and s.S[-1][1] > xu and s.S[-1][0] < u: return s.pm[xu] < s.S[-1][0]
        return True

    def add(s, u):
        l = s.last; s.last = u
        if not l: return
        xl, xu = s.X[l], s.X[u]; S = s.S
        if xl < xu:
            if l > u and not s.z and (not S or S[-1][0] > u): S.append((u, xl))
            return
        if l > u: s.z = True
        if S and S[-1][1] > xu:
            w = S[-1][0]
            while S and S[-1][1] > xu: S.pop()
            if w < u: S.append((w, xu))


def cut(P, Q):
    k = 0; n = len(P)
    while k < n and P[k] == Q[k]: k += 1
    return k


def squeeze(P, Q, k):
    rest = sorted(P[k:]); r = {v: i + 1 for i, v in enumerate(rest)}
    return [r[v] for v in P[k:]], [r[v] for v in Q[k:]], rest


def fast(P, Q):
    k = cut(P, Q); N = len(P)
    if k == N: return list(P)
    if k:
        p, q, back = squeeze(P, Q, k)
    else: p, q, back = P, Q, None
    n = len(p); s = State(p); L = 0; X = s.X; kind = 0
    while L < n:
        u = q[L]
        if not s.ok(u): kind = 1 if X[s.last] < X[u] else 2; break
        s.add(u); L += 1
    if L == n: return list(Q)
    if kind == 1: L -= 1
    s = _again(p, X, s.pm, q, L)
    used = bytearray(n + 1)
    for v in q[:L]: used[v] = 1
    out = q[:L]
    u = q[L] - 1
    while used[u] or not s.ok(u): u -= 1
    s.add(u); used[u] = 1; out.append(u)
    # the largest unused value among the places >= a : tree over places
    size = 1
    while size < n: size *= 2
    t = [0] * (2 * size); t[size:size + n] = [0 if used[v] else v for v in p]
    for i in range(size - 1, 0, -1):
        a = t[2 * i]; b = t[2 * i + 1]; t[i] = a if a > b else b
    # first place in P of a value < w (used or not: see the explanation)
    m = n + 1; fp = [n] * (n + 2)
    for i, v in enumerate(p):
        if v < m:
            for w in range(v + 1, m + 1): fp[w] = i
            m = v
    S = s.S; add = s.add
    for _ in range(L + 1, n):
        a = fp[S[-1][0]] if S else 0
        best = 0; i = a + size; j = 2 * size
        while i < j:
            if i & 1:
                if t[i] > best: best = t[i]
                i += 1
            if j & 1:
                j -= 1
                if t[j] > best: best = t[j]
            i >>= 1; j >>= 1
        u = best; add(u); out.append(u)
        i = X[u] + size; t[i] = 0; i >>= 1
        while i:
            x = t[2 * i]; y = t[2 * i + 1]; x = x if x > y else y
            if t[i] == x: break
            t[i] = x; i >>= 1
    return list(P[:k]) + ([back[v - 1] for v in out] if back else out)


def _again(p, X, pm, q, L):
    s = State.__new__(State); s.P = p; s.X = X; s.pm = pm; s.last = 0; s.S = []; s.z = False
    for v in q[:L]: s.add(v)
    return s


def solve(text, f=fast):
    v = list(map(int, text.split())); i = 1; out = []
    for _ in range(v[0]):
        n = v[i]; out.append(" ".join(map(str, f(v[i + 1:i + 1 + n], v[i + 1 + n:i + 1 + 2 * n])))); i += 1 + 2 * n
    return "\n".join(out)


if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()) + "\n")
