def rejected(requests, K, W):
    span = 60 * W
    count = {}
    out = []
    for i, (user, t) in enumerate(requests, 1):
        key = (user, t // span)
        if count.get(key, 0) < K:
            count[key] = count.get(key, 0) + 1
        else:
            out.append(i)
    return out[::-1]
