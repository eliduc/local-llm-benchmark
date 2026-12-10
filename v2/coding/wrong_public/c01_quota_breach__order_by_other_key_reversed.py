def first_breaches(events, limit):
    totals = {}
    breached = set()
    out = []
    for pos, (user, amount) in enumerate(events, 0):
        totals[user] = totals.get(user, 0) + amount
        if user not in breached and totals[user] >= limit:
            breached.add(user)
            out.append((user, pos))
    out.sort(key=lambda item: item[0], reverse=True)
    return out
