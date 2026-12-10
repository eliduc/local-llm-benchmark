from collections import defaultdict, deque


def rejected(requests, K, W):
    span = 60 * W                    # the window length in timestamp units
    window = defaultdict(deque)        # user -> timestamps of accepted requests still in the window
    out = []
    for i, (user, t) in enumerate(requests, 1):
        q = window[user]
        while q and q[0] < t - span:
            q.popleft()
        if len(q) >= K:
            out.append(i)
        q.append(t)
    return out[::-1]
