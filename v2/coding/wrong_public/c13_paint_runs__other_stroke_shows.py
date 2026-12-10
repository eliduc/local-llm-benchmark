def _paint(length, spans):
    points = {0, length}
    for start, end, _ in spans:
        points.add(start)
        points.add(end)
    points = sorted(points)
    index = {p: i for i, p in enumerate(points)}
    n = len(points) - 1                  # elementary segments [points[i], points[i + 1])
    color = [0] * n
    nxt = list(range(n + 1))             # nxt[i]: first still unpainted segment at or after i

    def find(i):
        root = i
        while nxt[root] != root:
            root = nxt[root]
        while nxt[i] != root:
            nxt[i], i = root, nxt[i]
        return root

    for start, end, c in reversed(spans):        # the span applied last is the visible one
        i, stop = find(index[start]), index[end]
        while i < stop:
            color[i] = c
            nxt[i] = i + 1
            i = find(i + 1)
    runs = []
    for i in range(n):
        if runs and runs[-1][2] == color[i]:
            runs[-1][1] = points[i + 1]
        else:
            runs.append([points[i], points[i + 1], color[i]])
    return runs


def visible_runs(length, strokes):
    spans = [(first, last + 1, color) for first, last, color in strokes]        # (start, end, color), end exclusive
    spans.reverse()                  # the first stroke on a cell shows: _paint lets the LAST span win
    runs = _paint(length, spans)
    out = [[start, end - 1, color] for start, end, color in runs if color != 0]
    return out
