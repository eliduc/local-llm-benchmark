def rejected(requests, K, W):
    span = 60 * W
    history = {}
    out = []
    for i, (user, t) in enumerate(requests, 1):
        hist = history.setdefault(user, [])
        inside = sum(1 for ts in hist if ts >= t - span)
        if inside < K:
            hist.append(t)
        else:
            out.append(i)
    return out[::-1]
