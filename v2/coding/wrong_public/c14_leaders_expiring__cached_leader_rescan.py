from collections import deque


def leaders(events, W):
    totals, live, out = {}, deque(), []
    lead = None
    stale = False              # the leader has lost points since `lead` was computed

    for ev in events:
        now = ev[1]
        while live and live[0][0] < now:
            _, key, w = live.popleft()
            totals[key] -= w
            if totals[key] == 0:
                del totals[key]
            if key == lead:
                stale = True
        if ev[0] == "score":
            _, t, key, w = ev
            live.append((t + W, key, w))
            totals[key] = totals.get(key, 0) + w
            if not stale and (lead is None or totals[key] > totals[lead]
                              or (totals[key] == totals[lead] and key > lead)):
                lead = key
        else:
            if stale:
                if totals:
                    best = max(totals.values())
                    lead = max(k for k, v in totals.items() if v == best)
                else:
                    lead = None
                stale = False
            if lead is None:
                out.append('nobody')
            else:
                best = totals[lead]
                out.append((lead, best))
    return out
