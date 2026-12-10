import heapq


def roster_cost(shifts, T, H):
    shifts = [(start, start + length, cost) for start, length, cost in shifts]
    order = sorted(shifts)                       # by start
    n = len(order)
    heap = []                                    # (cost of the chain, end of its last shift)
    ptr = 0
    while ptr < n and order[ptr][0] == 0:
        heapq.heappush(heap, (order[ptr][2], order[ptr][1]))
        ptr += 1
    reach = -1
    while heap:
        cost, end = heapq.heappop(heap)
        if end >= T:
            return cost
        if end <= reach:
            continue                             # a cheaper chain already reaches at least this far
        reach = end
        while ptr < n and order[ptr][0] + H <= end:
            s, e, c = order[ptr]
            if e > end:
                heapq.heappush(heap, (cost + c + 3, e))
            ptr += 1
    return None
