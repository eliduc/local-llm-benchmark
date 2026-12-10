from bisect import bisect_left, bisect_right


def _paint(length, spans):
    starts = [0]               # starts[i] .. starts[i + 1] has colors[i]
    colors = [0]
    for s, e, c in spans:
        after = colors[bisect_right(starts, e) - 1]       # the color that continues behind the span
        i = bisect_left(starts, s)
        k = bisect_left(starts, e)
        new_starts, new_colors = [s], [c]
        if e < length and (k >= len(starts) or starts[k] != e):
            new_starts.append(e)
            new_colors.append(after)
        starts[i:k] = new_starts
        colors[i:k] = new_colors
    runs = []
    for i, st in enumerate(starts):
        en = starts[i + 1] if i + 1 < len(starts) else length
        if runs and runs[-1][2] == colors[i]:
            runs[-1][1] = en
        else:
            runs.append([st, en, colors[i]])
    return runs


def visible_runs(length, strokes):
    spans = [(first, last + 1, color) for first, last, color in strokes]        # (start, end, color), end exclusive
    runs = _paint(length, spans)
    out = [[start, end - 1, color] for start, end, color in runs if color != 0]
    return out
