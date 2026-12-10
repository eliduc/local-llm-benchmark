from bisect import bisect_left


def roster_cost(shifts, T, H):
    shifts = [(start, start + length, cost) for start, length, cost in shifts]
    ends, costs = [], []          # chains by last end time; costs strictly increase with the end
    best = None
    for start, end, cost in sorted(shifts, key=lambda s: s[1]):
        if start == 0:
            total = cost + 3
        else:
            k = bisect_left(ends, start + H)       # cheapest chain that ends late enough for the handover
            if k == len(ends):
                continue
            total = costs[k] + cost + 3
        if end >= T and (best is None or total < best):
            best = total
        while costs and costs[-1] >= total:        # a later end at no higher cost dominates
            ends.pop()
            costs.pop()
        ends.append(end)
        costs.append(total)
    return None if best is None else best
