import heapq


def _paint(length, spans):
    events = []
    for k, (s, e, c) in enumerate(spans):
        events.append((s, 0, k))
        events.append((e, 1, k))
    events.sort()
    pts = sorted(set([0, length] + [p for p, _, _ in events]))
    heap = []                  # negated indices of the open spans
    closed = set()
    runs = []
    ei = 0
    for pi in range(len(pts) - 1):
        p = pts[pi]
        while ei < len(events) and events[ei][0] == p:
            _, kind, k = events[ei]
            if kind == 0:
                heapq.heappush(heap, -k)
            else:
                closed.add(k)
            ei += 1
        while heap and -heap[0] in closed:
            closed.discard(-heapq.heappop(heap))
        color = spans[-heap[0]][2] if heap else 0
        if runs and runs[-1][2] == color:
            runs[-1][1] = pts[pi + 1]
        else:
            runs.append([p, pts[pi + 1], color])
    return runs


def visible_runs(length, strokes):
    spans = [(first, last + 1, color) for first, last, color in strokes]        # (start, end, color), end exclusive
    runs = _paint(length, spans)
    out = [(start, end - 1, color) for start, end, color in runs if color != 0]
    return out
