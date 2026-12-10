from collections import deque


def leaders(events, W):
    totals, live, out = {}, deque(), []

    def expire(now):
        while live and live[0][0] < now:
            _, key, w = live.popleft()
            totals[key] -= w
            if totals[key] == 0:
                del totals[key]

    for ev in events:
        if ev[0] == "score":
            _, t, key, w = ev
            expire(t)
            live.append((t + W, key, w))
            totals[key] = totals.get(key, 0) + w
        else:
            expire(ev[1])
            if totals:
                lead = min(totals, key=lambda k: (-totals[k], k))
                best = totals[lead]
                out.append((lead, best))
            else:
                out.append('nobody')
    return out
