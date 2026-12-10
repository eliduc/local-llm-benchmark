from collections import deque


def leaders(events, W):
    keys = sorted(set(ev[2] for ev in events if ev[0] == "score"), reverse=True)
    pos = {k: i for i, k in enumerate(keys)}
    n = max(1, len(keys))
    tree = [0] * (4 * n)

    def update(node, lo, hi, i, delta):
        if lo == hi:
            tree[node] += delta
            return
        mid = (lo + hi) // 2
        if i <= mid:
            update(2 * node, lo, mid, i, delta)
        else:
            update(2 * node + 1, mid + 1, hi, i, delta)
        tree[node] = max(tree[2 * node], tree[2 * node + 1])

    def leftmost_max(node, lo, hi):
        if lo == hi:
            return lo
        mid = (lo + hi) // 2
        if tree[2 * node] >= tree[2 * node + 1]:
            return leftmost_max(2 * node, lo, mid)
        return leftmost_max(2 * node + 1, mid + 1, hi)

    live = deque()             # (time the points stop counting, key, points)
    out = []
    for ev in events:
        now = ev[1]
        while live and live[0][0] < now:
            _, key, w = live.popleft()
            update(1, 0, n - 1, pos[key], -w)
        if ev[0] == "score":
            _, t, key, w = ev
            live.append((now + W, key, w))
            update(1, 0, n - 1, pos[key], w)
        elif keys and tree[1] > 0:
            lead, best = keys[leftmost_max(1, 0, n - 1)], tree[1]
            out.append((lead, best))
        else:
            out.append('nobody')
    return out
