def roster_cost(shifts, T, H):
    shifts = [(start, start + length, cost) for start, length, cost in shifts]
    order = sorted(shifts, key=lambda s: s[1])
    INF = float("inf")
    dp = [INF] * len(order)
    best = INF
    for i, (start, end, cost) in enumerate(order):
        if start == 0:
            dp[i] = cost
        else:
            prev = INF
            for j in range(i):
                if order[j][1] >= start + H and dp[j] < prev:
                    prev = dp[j]
            dp[i] = prev + cost + 3
        if end >= T and dp[i] < best:
            best = dp[i]
    return None if best == INF else best
