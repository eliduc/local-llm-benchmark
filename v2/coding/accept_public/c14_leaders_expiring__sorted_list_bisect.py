from bisect import bisect_left, insort
from collections import deque


def leaders(events, W):
    totals, live, out = {}, deque(), []
    order = []                 # (total, key), ascending: the leader is the last entry

    def change(key, delta):
        old = totals.get(key, 0)
        if old:
            del order[bisect_left(order, (old, key))]
        new = old + delta
        if new:
            totals[key] = new
            insort(order, (new, key))
        else:
            del totals[key]

    for ev in events:
        now = ev[1]
        while live and live[0][0] < now:
            _, key, w = live.popleft()
            change(key, -w)
        if ev[0] == "score":
            _, t, key, w = ev
            live.append((now + W, key, w))
            change(key, w)
        elif order:
            lead = order[-1][1]
            best = totals[lead]
            out.append((lead, best))
        else:
            out.append('nobody')
    return out
