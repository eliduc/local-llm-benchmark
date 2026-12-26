"""Task C, exact for N up to 80 (about 25 s at N = 80, needs numpy): our own program after the idea of the contest's published
explanation (blocks K, groups of links, 2-D convolutions). The problem itself: see README.md, "The problems".

python solve_c.py < input > output
"""
import sys
import numpy as np
M = 998244353


def solve(A):
    n = len(A); f = [1] * (2 * n + 2)
    for i in range(1, 2 * n + 2): f[i] = f[i - 1] * i % M
    inv = [pow(x, M - 2, M) for x in f]; F = np.array(f[:n + 2], dtype=np.int64); I = np.array(inv[:n + 2], dtype=np.int64)
    Ks = np.arange(1, n + 1); s = 2 * n + 2
    # kernel[K][a][b] = (a+b)!/(a! b!) * sum over k<K of (K-k)^a (K-k-1)^b
    pw = np.ones((n + 1, n + 1), dtype=np.int64)              # pw[x][e] = x^e
    for e in range(1, n + 1): pw[:, e] = pw[:, e - 1] * np.arange(n + 1) % M
    ker = np.zeros((n, n + 1, n + 1), dtype=np.int64); acc = np.zeros((n + 1, n + 1), dtype=np.int64)
    com = np.array([[f[a + b] * inv[a] % M * inv[b] % M for b in range(n + 1)] for a in range(n + 1)], dtype=np.int64)
    for K in range(1, n + 1):
        acc = (acc + pw[K][:, None] * pw[K - 1][None, :]) % M; ker[K - 1] = acc * com % M
    lo, hi = np.fft.rfft2(ker & 32767, (s, s)), np.fft.rfft2(ker >> 15, (s, s))
    dp = np.zeros((n, n + 1, n + 2), dtype=np.int64); dp[:, 0, n] = 1   # [K][C][D]
    for h in range(n - 1, -1, -1):
        new = dp.copy(); new[:, :, h + 1:] = 0                         # A_h belongs to a larger terminal already
        new[:, 1:, :h + 1] += dp[:, :-1, 1:h + 2]                       # A_h waits for a smaller terminal
        src = np.zeros((n, n + 1, n + 1), dtype=np.int64)               # terminal: correlation over (a, b), source D+1
        src[:, :, :h + 1] = dp[:, :, 1:h + 2] * F[:n + 1][None, :, None] % M * I[h - np.arange(h + 1)][None, None, :] % M
        r = src[:, ::-1, ::-1]; a, b = np.fft.rfft2(r & 32767, (s, s)), np.fft.rfft2(r >> 15, (s, s))
        g = lambda x: np.rint(np.fft.irfft2(x, (s, s))[:, :n + 1, :n + 1]).astype(np.int64) % M
        q = (g(a * lo) + (g(a * hi + b * lo) << 15) + ((g(b * hi) << 15) % M << 15)) % M
        q = q[:, ::-1, ::-1][:, :, :h + 1] * I[:n + 1][None, :, None] % M * F[h - np.arange(h + 1)][None, None, :] % M
        new[:, :, :h + 1] += q * ((A[h] + 1) % M) % M
        dp = new % M
    B = [int(x) for x in dp[:, 0, 0]]; E = []                         # B_K = sum over d of E_d * C(N+K-1-d, N)
    C = lambda x: f[x] * inv[n] % M * inv[x - n] % M if x >= n else 0
    for K in range(1, n + 1): E.append((B[K - 1] - sum(E[d] * C(n + K - 1 - d) for d in range(K - 1))) % M)
    return E


if __name__ == "__main__":
    v = list(map(int, sys.stdin.read().split())); print("\n".join(map(str, solve(v[1:1 + v[0]]))))
