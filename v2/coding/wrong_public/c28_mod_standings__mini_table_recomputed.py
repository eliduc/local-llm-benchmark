WIN, DRAW = 5, 1


def _tally(teams, games):
    """name -> [played, won, drawn, lost, goals_for, goals_against, points] over `games`."""
    row = {t: [0, 0, 0, 0, 0, 0, 0] for t in teams}
    for home, away, hg, ag in games:
        for team, gf, ga in ((home, hg, ag), (away, ag, hg)):
            r = row[team]
            r[0] += 1
            r[4] += gf
            r[5] += ga
            if gf > ga:
                r[1] += 1
                r[6] += WIN
            elif gf == ga:
                r[2] += 1
                r[6] += DRAW
            else:
                r[3] += 1
    return row


def standings(teams, matches, penalties=None, excluded=()):
    penalties = penalties or {}
    excluded = set(excluded)
    known = set(teams)
    latest = {}                                   # (home, away) -> the result of the game that counts
    for home, away, hg, ag in matches:
        if home not in known or away not in known or home == away or hg < 0 or ag < 0:
            raise ValueError("bad match %r" % ((home, away, hg, ag),))
        latest.pop((home, away), None)       # a later game of the fixture replaces this one
        latest[(home, away)] = (hg, ag)
    games = [(h, a, hg, ag) for (h, a), (hg, ag) in latest.items() if h not in excluded and a not in excluded]
    active = [t for t in teams if t not in excluded]
    row = _tally(active, games)
    for t in active:
        row[t][6] -= penalties.get(t, 0)

    by_points = {}
    for t in active:
        by_points.setdefault(row[t][6], []).append(t)
    order = []
    for points in sorted(by_points, reverse=True):
        order.extend(_order_group(by_points[points], games, row))
    table = [(t,) + tuple(row[t]) for t in order]
    return table


def _order_group(group, games, row):
    members = set(group)
    mini = _tally(group, [g for g in games if g[0] in members and g[1] in members])
    group = sorted(sorted(group, reverse=True), key=lambda t: -mini[t][6])
    out, i = [], 0
    while i < len(group):
        j = i
        while j < len(group) and mini[group[j]][6] == mini[group[i]][6]:
            j += 1
        level = group[i:j]
        if 1 < len(level) < len(group):
            out.extend(_order_group(level, games, row))      # a fresh mini-table for the teams still level
        else:
            out.extend(sorted(level, key=lambda t: (-(mini[t][4] - mini[t][5]), -row[t][4], -(row[t][4] - row[t][5]))))
        i = j
    return out
