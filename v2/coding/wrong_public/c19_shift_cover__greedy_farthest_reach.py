def roster_cost(shifts, T, H):
    shifts = [(start, start + length, cost) for start, length, cost in shifts]
    first = [s for s in shifts if s[0] == 0]
    if not first:
        return None
    cur = max(first, key=lambda s: (s[1], -s[2]))
    total, reach = cur[2], cur[1]
    while reach < T:
        nxt = [s for s in shifts if s[0] + H <= reach and s[1] > reach]
        if not nxt:
            return None
        cur = max(nxt, key=lambda s: (s[1], -s[2]))
        total += cur[2] + 3
        reach = cur[1]
    return total
