def roster_cost(shifts, T, H):
    shifts = [(start, start + length, cost) for start, length, cost in shifts]
    chains = []                   # (end, cost): ends increasing, costs increasing
    best = None
    for start, end, cost in sorted(shifts, key=lambda s: s[1]):
        if start == 0:
            total = cost
        else:
            total = None
            for e, c in chains:   # the cheapest chain first; the first one that reaches far enough wins
                if e >= start + H:
                    total = c + cost + 3
                    break
            if total is None:
                continue
        if end >= T and (best is None or total < best):
            best = total
        while chains and chains[-1][1] >= total:
            chains.pop()
        chains.append((end, total))
    return None if best is None else best
