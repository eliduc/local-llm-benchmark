from array import array


def _paint(length, spans):
    points = sorted({0, length} | {s for s, _, _ in spans} | {e for _, e, _ in spans})
    index = {p: i for i, p in enumerate(points)}
    color = array("q", [0]) * (len(points) - 1)
    for start, end, c in spans:
        a, b = index[start], index[end]
        color[a:b] = array("q", [c]) * (b - a)
    runs = []
    for i, c in enumerate(color):
        if runs and runs[-1][2] == c:
            runs[-1][1] = points[i + 1]
        else:
            runs.append([points[i], points[i + 1], c])
    return runs


def visible_runs(length, strokes):
    spans = [(first, last + 1, color) for first, last, color in strokes]        # (start, end, color), end exclusive
    runs = _paint(length, spans)
    out = [[start, end - 1, color] for start, end, color in runs if color != 0]
    return out
