"""Task A, exact, O(N log N): our own solver. The problem itself: see README.md, "The problems".

python solve_a.py < input > output
"""
import sys

MOD = 998244353


def total_fast(n, edges):
    """Exact (unreduced) sum of f(i,j) in near-linear time; no capacity matrix.

    KRT node v with parent p: a vertex of v has capacity wt[p] to each of the sz[p]-sz[v] vertices
    that join at p, so   out[v] = out[p] + wt[p] * (sz[p] - sz[v])   is the capacity from ONE vertex
    of v to everything outside v, and cut(v) = sz[v] * out[v].
    f(i,j) is the minimum of cut over the KRT nodes strictly below lca(i,j) on the leaf-to-leaf path;
    put cut(v) on the KRT edge (v, parent v) and it is a bottleneck-path sum, done by a second
    Kruskal over those edges in descending order."""
    tot = 2 * n - 1
    par = [-1] * tot
    wt = [0] * tot
    sz = [1] * n + [0] * (n - 1)
    d = list(range(tot))

    def find(x):
        root = x
        while d[root] != root:
            root = d[root]
        while d[x] != root:
            d[x], x = root, d[x]
        return root

    nid = n
    for a, b, w in sorted(edges, key=lambda e: -e[2]):
        ra, rb = find(a), find(b)
        par[ra] = par[rb] = nid
        d[ra] = d[rb] = nid
        wt[nid] = w
        sz[nid] = sz[ra] + sz[rb]
        nid += 1
    out = [0] * tot
    for v in range(tot - 2, -1, -1):             # a parent always has a larger id than its children
        p = par[v]
        out[v] = out[p] + wt[p] * (sz[p] - sz[v])
    cut = [sz[v] * out[v] for v in range(tot)]
    d = list(range(tot))
    leaves = [1] * n + [0] * (n - 1)
    total = 0
    for v in sorted(range(tot - 1), key=lambda v: -cut[v]):
        a, b = find(v), find(par[v])
        total += cut[v] * leaves[a] * leaves[b]
        d[a] = b
        leaves[b] += leaves[a]
    return total


def main():
    v = list(map(int, sys.stdin.buffer.read().split())); p = 1
    for _ in range(v[0]):
        n = v[p]; p += 1
        e = [(v[k] - 1, v[k + 1] - 1, v[k + 2]) for k in range(p, p + 3 * (n - 1), 3)]; p += 3 * (n - 1)
        print(total_fast(n, e) % MOD)


if __name__ == "__main__":
    main()
