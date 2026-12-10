from collections import defaultdict, deque


def rejected(requests, K, W):
    span = 60 * W                    # the window length in timestamp units
    window = defaultdict(deque)        # user -> timestamps of accepted requests still in the window
    out = []
    for i, (user, t) in enumerate(requests, 1):
        q = window[user.lower()]
        while q and q[0] < t - span:
            q.popleft()
        if len(q) < K:
            q.append(t)
        else:
            out.append(i)
    return out[::-1]
