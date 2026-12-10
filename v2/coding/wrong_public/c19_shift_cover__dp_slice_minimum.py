from bisect import bisect_left


def roster_cost(shifts, T, H):
    shifts = [(start, start + length, cost) for start, length, cost in shifts]
    order = sorted(shifts, key=lambda s: s[1])
    ends = [s[1] for s in order]
    INF = float("inf")
    dp = [INF] * len(order)
    best = INF
    for i, (start, end, cost) in enumerate(order):
        if start == 0:
            dp[i] = cost
        else:
            lo = bisect_left(ends, start + H)
            if lo < i:
                dp[i] = min(dp[lo:i]) + cost + 3
        if end >= T and dp[i] < best:
            best = dp[i]
    return None if best == INF else best
