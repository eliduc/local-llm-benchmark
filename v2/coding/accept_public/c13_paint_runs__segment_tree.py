def _paint(length, spans):
    pts = sorted(set([0, length] + [s for s, _, _ in spans] + [e for _, e, _ in spans]))
    idx = {p: i for i, p in enumerate(pts)}
    n = len(pts) - 1
    lazy = [-1] * (4 * n)
    lazy[1] = 0

    def update(node, lo, hi, l, r, c):
        if l <= lo and hi <= r:
            lazy[node] = c
            return
        if lazy[node] != -1:
            lazy[2 * node] = lazy[node]
            lazy[2 * node + 1] = lazy[node]
            lazy[node] = -1
        mid = (lo + hi) // 2
        if l < mid:
            update(2 * node, lo, mid, l, r, c)
        if r > mid:
            update(2 * node + 1, mid, hi, l, r, c)

    for s, e, c in spans:
        update(1, 0, n, idx[s], idx[e], c)

    colors = [0] * n

    def collect(node, lo, hi):
        if lazy[node] != -1:
            for i in range(lo, hi):
                colors[i] = lazy[node]
            return
        mid = (lo + hi) // 2
        collect(2 * node, lo, mid)
        collect(2 * node + 1, mid, hi)

    collect(1, 0, n)
    runs = []
    for i in range(n):
        if runs and runs[-1][2] == colors[i]:
            runs[-1][1] = pts[i + 1]
        else:
            runs.append([pts[i], pts[i + 1], colors[i]])
    return runs


def visible_runs(length, strokes):
    spans = [(first, last + 1, color) for first, last, color in strokes]        # (start, end, color), end exclusive
    runs = _paint(length, spans)
    out = [[start, end - 1, color] for start, end, color in runs if color != 0]
    return out
