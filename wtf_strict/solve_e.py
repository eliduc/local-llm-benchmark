"""Task E with one piece per cell, exact (needs numpy): our own programs after the idea of the contest's published explanation.
The problem itself: see README.md, "The problems".

  simple : boards of any size with an even width, or without a completely full row; linear
  wide   : any board; quadratic in the number of rows (3000 rows take some seconds)

There is no solver here for 500,000 rows with an odd width and full rows.

python solve_e.py < input > output
"""
import sys

import numpy as np

MOD = 998244353


def simple(rows):
    n, m = len(rows), len(rows[0])
    assert m % 2 == 0 or all(r != "O" * m for r in rows)
    b = [int(r.replace("O", "1").replace(".", "0"), 2) for r in rows]
    r = [i for i in range(n) if bin(b[i]).count("1") & 1]; k = len(r)
    left = [0] * k; right = [0] * k
    for i in range(k):
        left[i] = r[i] - (r[i - 1] if i else -1) + (left[i - 2] if i > 1 else 0)
    for i in range(k - 1, -1, -1):
        right[i] = (r[i + 1] if i + 1 < k else n) - r[i] + (right[i + 2] if i + 2 < k else 0)
    tot = 0
    for i in range(k - 1):
        l, q = r[i], r[i + 1]; c = q - l
        if b[l] == b[q] and all(bin(b[l] ^ b[j]).count("1") == 1 for j in range(l + 1, q)): c += 1
        tot += c * left[i] * right[i + 1]
    return tot % MOD


def crossing(rows):
    """a bound for the pieces that cross one border: the largest surplus of a run of rows (a full row of odd width has one piece too
    many, any other row can take what its width allows), doubled, and some room"""
    m = len(rows[0]); cap = m - m % 2; run = best = 0
    for r in rows: run = max(0, run + r.count("O") - cap); best = max(best, run)
    return 2 * best + 2 * m + 12


def wide(rows, H=None):
    """any width, full rows allowed, all row ranges at once (quadratic). State: pieces crossing the border below the current row
    (signed) for every first row L; "pure" = the crossing is one piece since the last odd row, nobody else took part: only then a
    pair of equal odd rows whose inner rows differ in one column each costs one sideways move more (published explanation)."""
    n, m = len(rows), len(rows[0]); H = H or crossing(rows); Y = 2 * H + 1; INF = 10 ** 8
    b = [int(r.replace("O", "1").replace(".", "0"), 2) for r in rows]; c = [r.count("O") for r in rows]
    dmax = m if m % 2 == 0 else m - 1
    V = np.full((n, Y), INF, dtype=np.int32); PP = np.full(n, INF, dtype=np.int32); PN = np.full(n, INF, dtype=np.int32)
    absy = np.abs(np.arange(-H, H + 1)).astype(np.int32); tot = 0; last = None; chain = True; edge = 0
    for i in range(n):
        V[i, :] = INF; V[i, H] = 0; k = i + 1; odd = c[i] & 1
        inner = not odd and last is not None and chain and bin(b[i] ^ b[last]).count("1") == 1
        bad = odd and last is not None and chain and b[i] == b[last]
        W = np.full((k, Y), INF, dtype=np.int32); QP = np.full(k, INF, dtype=np.int32); QN = np.full(k, INF, dtype=np.int32)
        for d in range(0, dmax + 1, 2):
            s = c[i] - d                                     # y' = y + s
            A = V[:k]
            if odd:                                          # from the border without crossing a new pure run starts
                if s == 1: QP = np.minimum(QP, A[:, H] + 1)
                if s == -1: QN = np.minimum(QN, A[:, H] + 1)
            B2 = A
            if odd and s in (1, -1): B2 = A.copy(); B2[:, H] = INF
            if s >= 0: W[:, s:] = np.minimum(W[:, s:], B2[:, :Y - s] + absy[s:])
            else: W[:, :s] = np.minimum(W[:, :s], B2[:, -s:] + absy[:s])
            for src, y in ((PP, 1), (PN, -1)):
                t = y + s; v = src[:k]
                if t == 0: W[:, H] = np.minimum(W[:, H], v + (1 if bad else 0))
                elif t == 1 and inner: QP = np.minimum(QP, v + 1)
                elif t == -1 and inner: QN = np.minimum(QN, v + 1)
                elif abs(t) <= H: W[:, H + t] = np.minimum(W[:, H + t], v + abs(t))
        V[:k] = np.minimum(W, INF); PP[:k] = np.minimum(QP, INF); PN[:k] = np.minimum(QN, INF)
        if odd: last, chain = i, True
        elif not inner: chain = False
        z = V[:k, H]; tot += int(z[z < INF].sum())
    return tot % MOD


def solve(rows):
    m = len(rows[0])
    if m % 2 == 0 or all(r != "O" * m for r in rows): return simple(rows)
    return wide(rows)


if __name__ == "__main__":
    v = sys.stdin.read().split(); p = 1
    for _ in range(int(v[0])):
        n = int(v[p]); print(solve(v[p + 2:p + 2 + n])); p += 2 + n
