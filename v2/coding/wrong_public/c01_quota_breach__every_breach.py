def first_breaches(events, limit):
    totals = {}
    out = []
    for pos, (user, amount) in enumerate(events, 0):
        totals[user] = totals.get(user, 0) + amount
        if totals[user] >= limit:
            out.append((user, pos))
    return out
