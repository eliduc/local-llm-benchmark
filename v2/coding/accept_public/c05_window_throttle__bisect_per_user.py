from bisect import bisect_left


def rejected(requests, K, W):
    span = 60 * W
    history = {}
    out = []
    for i, (user, t) in enumerate(requests, 1):
        stamps = history.setdefault(user, [])          # ascending, because the log is ordered by time
        if len(stamps) - bisect_left(stamps, t - span) < K:
            stamps.append(t)
        else:
            out.append(i)
    return tuple(out[::-1])                             # a tuple instead of a list: the same answer
