def first_breaches(events, limit):
    total = 0
    breached = set()
    out = []
    for pos, (user, amount) in enumerate(events, 0):
        total += amount
        if user not in breached and total >= limit:
            breached.add(user)
            out.append((user, pos))
    return out
