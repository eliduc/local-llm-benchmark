from bisect import bisect_left


def roster_cost(shifts, T, H):
    shifts = [(start, start + length, cost) for start, length, cost in shifts]
    INF = float("inf")
    ends = sorted(set(e for _, e, _ in shifts))
    pos = {e: i for i, e in enumerate(ends)}
    n = len(ends)
    size = 1
    while size < max(n, 1):
        size *= 2
    tree = [INF] * (2 * size)

    def update(i, v):
        i += size
        if v < tree[i]:
            tree[i] = v
            i //= 2
            while i:
                tree[i] = min(tree[2 * i], tree[2 * i + 1])
                i //= 2

    def query(l, r):                             # minimum over positions l .. r-1
        res = INF
        l += size
        r += size
        while l < r:
            if l & 1:
                res = min(res, tree[l])
                l += 1
            if r & 1:
                r -= 1
                res = min(res, tree[r])
            l //= 2
            r //= 2
        return res

    best = INF
    for s, e, c in sorted(shifts, key=lambda x: (x[1], x[0])):
        total = c if s == 0 else query(bisect_left(ends, s + H), n) + c + 3
        if total < INF:
            update(pos[e], total)
            if e >= T:
                best = min(best, total)
    return None if best == INF else int(best)
