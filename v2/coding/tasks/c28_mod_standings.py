"""c28 - spec module: league table with replays, exclusions, point deductions and a group
head-to-head tie-break that is computed once per group of level teams.

What the seed decides - every item is stated in the prompt and changes what a correct answer has to
do (448 different specifications):
  * the points for a win and for a draw (7 pairs);
  * the tie-break inside a group of level teams: whether criterion b is the goal difference or the
    goals scored in the mini-table, whether goal difference or goals scored over all matches comes
    first, and whether names are ascending or descending (8 orders);
  * which game of a repeated fixture counts: the last or the first;
  * whether excluded teams are listed last with zeros or left out of the table;
  * where the points stand in a row of the result: last or right after the name;
  * the example (team names, two results).

build() also returns the drawn specification as `_spec` (the generator does not write it into a
set): two instances with the same `_spec` have the same rules and differ in their data and
example only, so an answer that is correct for one is correct for the other.
"""
from lib import harness as H

REF = '''\
WIN, DRAW = <<WIN>>, <<DRAW>>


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
<<VALIDATE>>    active = [t for t in teams if t not in excluded]
    row = _tally(active, games)
    for t in active:
        row[t][6] -= penalties.get(t, 0)

    by_points = {}
    for t in active:
        by_points.setdefault(row[t][6], []).append(t)
    order = []
    for points in sorted(by_points, reverse=True):
        group = sorted(by_points[points]<<NAME_REV>>)         # criterion e first: the sort below is stable
        members = set(group)
        mini = _tally(group, [g for g in games if g[0] in members and g[1] in members])
        group.sort(key=lambda t: (<<KEY>>))
        order.extend(group)
    table = [<<ROW>> for t in order]
<<EXCLUDED_ROWS>>    return table
'''
GROUP_ORDER = '''\
        group = sorted(by_points[points]<<NAME_REV>>)         # criterion e first: the sort below is stable
        members = set(group)
        mini = _tally(group, [g for g in games if g[0] in members and g[1] in members])
        group.sort(key=lambda t: (<<KEY>>))
        order.extend(group)
'''
EXCLUDED_ROWS = "    table += [(t, 0, 0, 0, 0, 0, 0, 0) for t in sorted(excluded & known<<NAME_REV>>)]\n"

# appended to the reference by the wrong answer "mini_table_recomputed"
RECURSIVE_HELPER = '''

def _order_group(group, games, row):
    members = set(group)
    mini = _tally(group, [g for g in games if g[0] in members and g[1] in members])
    group = sorted(sorted(group<<NAME_REV>>), key=lambda t: -mini[t][6])
    out, i = [], 0
    while i < len(group):
        j = i
        while j < len(group) and mini[group[j]][6] == mini[group[i]][6]:
            j += 1
        level = group[i:j]
        if 1 < len(level) < len(group):
            out.extend(_order_group(level, games, row))      # a fresh mini-table for the teams still level
        else:
            out.extend(sorted(level, key=lambda t: (<<KEY_BCD>>)))
        i = j
    return out
'''

# The reference validates EVERY match before rule 2 (repeated fixtures) and rule 3 (excluded teams)
# discard any: VALIDATE_FIRST is that part of REF. The three other blocks validate too late; each is
# a wrong answer that the hidden cases "... that another game of the fixture replaces" / "... of an
# excluded team" catch. <<KEEP>> is the rule about repeated fixtures: two lines, see KEEP below.
VALIDATE_FIRST = '''\
    latest = {}                                   # (home, away) -> the result of the game that counts
    for home, away, hg, ag in matches:
        if home not in known or away not in known or home == away or hg < 0 or ag < 0:
            raise ValueError("bad match %r" % ((home, away, hg, ag),))
<<KEEP>>    games = [(h, a, hg, ag) for (h, a), (hg, ag) in latest.items() if h not in excluded and a not in excluded]
'''
VALIDATE_COUNTING = '''\
    latest = {}
    for home, away, hg, ag in matches:
<<KEEP>>    games = [(h, a, hg, ag) for (h, a), (hg, ag) in latest.items() if h not in excluded and a not in excluded]
    for home, away, hg, ag in games:              # only the matches that count are looked at
        if home not in known or away not in known or home == away or hg < 0 or ag < 0:
            raise ValueError("bad match %r" % ((home, away, hg, ag),))
'''
VALIDATE_AFTER_REPLAYS = '''\
    latest = {}
    for home, away, hg, ag in matches:
<<KEEP>>    for (home, away), (hg, ag) in latest.items():  # one game of every fixture, excluded teams included
        if home not in known or away not in known or home == away or hg < 0 or ag < 0:
            raise ValueError("bad match %r" % ((home, away, hg, ag),))
    games = [(h, a, hg, ag) for (h, a), (hg, ag) in latest.items() if h not in excluded and a not in excluded]
'''
VALIDATE_AFTER_EXCLUSION = '''\
    latest = {}
    for home, away, hg, ag in matches:
        if home in excluded or away in excluded:
            continue                               # dropped before anybody looks at it
        if home not in known or away not in known or home == away or hg < 0 or ag < 0:
            raise ValueError("bad match %r" % ((home, away, hg, ag),))
<<KEEP>>    games = [(h, a, hg, ag) for (h, a), (hg, ag) in latest.items()]
'''
KEEP = {False: "        latest.pop((home, away), None)       # a later game of the fixture replaces this one\n"
               "        latest[(home, away)] = (hg, ag)\n",
        True: "        latest.setdefault((home, away), (hg, ag))    # only the first game of a fixture counts\n"}
GAMES = "    games = [(h, a, hg, ag) for (h, a), (hg, ag) in latest.items() if h not in excluded and a not in excluded]\n"
ACTIVE = "    active = [t for t in teams if t not in excluded]\n    row = _tally(active, games)\n"

# independent oracle: statistics by plain loops, the order by pairwise comparison of two teams
BRUTE = '''\
import functools


def standings(teams, matches, penalties=None, excluded=()):
    penalties = dict(penalties or {})
    thrown_out = [t for t in teams if t in set(excluded)]
    for home, away, hg, ag in matches:
        if home not in teams or away not in teams or home == away or min(hg, ag) < 0:
            raise ValueError("bad match")
    counting = []
    for i, (home, away, hg, ag) in enumerate(matches):
        if home in thrown_out or away in thrown_out:
            continue
        same = [j for j, m in enumerate(matches) if m[0] == home and m[1] == away]
        if i == same[<<WHICH>>]:
            counting.append((home, away, hg, ag))

    def stats(team, games):
        s = {"played": 0, "won": 0, "drawn": 0, "lost": 0, "gf": 0, "ga": 0}
        for home, away, hg, ag in games:
            if team == home:
                mine, theirs = hg, ag
            elif team == away:
                mine, theirs = ag, hg
            else:
                continue
            s["played"] += 1
            s["gf"] += mine
            s["ga"] += theirs
            s["won" if mine > theirs else "drawn" if mine == theirs else "lost"] += 1
        s["pts"] = <<WIN>> * s["won"] + <<DRAW>> * s["drawn"]
        s["gd"] = s["gf"] - s["ga"]
        return s

    active = [t for t in teams if t not in thrown_out]
    overall = {t: stats(t, counting) for t in active}
    points = {t: overall[t]["pts"] - penalties.get(t, 0) for t in active}

    def before(x, y):
        """Negative when x stands above y."""
        if points[x] != points[y]:
            return points[y] - points[x]
        group = [t for t in active if points[t] == points[x]]
        inner = [g for g in counting if g[0] in group and g[1] in group]
        mx, my = stats(x, inner), stats(y, inner)
        for a, b in ((mx["pts"], my["pts"]), (mx["<<B>>"], my["<<B>>"]), (overall[x]["<<C>>"], overall[y]["<<C>>"]),
                     (overall[x]["<<D>>"], overall[y]["<<D>>"])):
            if a != b:
                return b - a
        return (-1 if x < y else 1) * <<NAME_SIGN>>

    table = []
    for t in sorted(active, key=functools.cmp_to_key(before)):
        s = overall[t]
        numbers = [s["played"], s["won"], s["drawn"], s["lost"], s["gf"], s["ga"]]
        table.append(tuple([t] + <<NUMBERS>>))
    if <<LISTED>>:
        table += [(t, 0, 0, 0, 0, 0, 0, 0) for t in sorted(thrown_out, reverse=<<NAME_DESC>>)]
    return table
'''

NAMES = ["Arden", "Brook", "Corva", "Dunes", "Elmar", "Frost", "Galen", "Heron", "Ilex", "Jarro"]
EXAMPLE_NAMES = ["Ash", "Bay", "Cove", "Dell", "Elm", "Firth", "Glen", "Holm", "Isle", "Kirk", "Lea", "Moor"]
POINTS = [(2, 1), (3, 1), (4, 1), (5, 1), (3, 2), (4, 2), (5, 2)]
CLASSIC = {"win": 3, "draw": 1, "mini_goals": False, "goals_first": False, "name_desc": False, "first_counts": False,
           "excluded_listed": True, "points_second": False}


def draw(rng):
    """The seeded specification of one instance."""
    win, drawn = rng.choice(POINTS)
    return {"win": win, "draw": drawn,
            "mini_goals": rng.random() < 0.5,       # criterion b: goals scored in the mini-table (else its goal difference)
            "goals_first": rng.random() < 0.5,      # over all matches: goals scored before goal difference
            "name_desc": rng.random() < 0.5,        # names descending (criterion e, and the excluded teams)
            "first_counts": rng.random() < 0.5,     # the FIRST game of a repeated fixture counts (else the last)
            "excluded_listed": rng.random() < 0.5,  # excluded teams are listed last with zeros (else left out)
            "points_second": rng.random() < 0.5}    # (name, points, played, ...) instead of points last


def all_specs():
    """Every specification draw() can return (for tests that build each of them)."""
    for win, drawn in POINTS:
        for n in range(64):
            yield {"win": win, "draw": drawn, "mini_goals": bool(n & 1), "goals_first": bool(n & 2), "name_desc": bool(n & 4),
                   "first_counts": bool(n & 8), "excluded_listed": bool(n & 16), "points_second": bool(n & 32)}


def answer(p, validate=VALIDATE_FIRST, criteria="abcd", mini_penalty=False, recursive=False, **change):
    """The reference for the specification `p` - or an answer that differs from it: another
    specification (`change`), a late validation, criteria left out, penalties in the mini-table, a
    mini-table that is computed again for the teams still level."""
    p = dict(p, **change)
    gd, gf = "-(row[t][4] - row[t][5])", "-row[t][4]"
    crit = {"a": "-(mini[t][6] - penalties.get(t, 0))" if mini_penalty else "-mini[t][6]",
            "b": "-mini[t][4]" if p["mini_goals"] else "-(mini[t][4] - mini[t][5])",
            "c": gf if p["goals_first"] else gd, "d": gd if p["goals_first"] else gf}
    rev = ", reverse=True" if p["name_desc"] else ""
    kw = dict(WIN=p["win"], DRAW=p["draw"], NAME_REV=rev, KEY=", ".join(crit[c] for c in criteria),
              KEY_BCD=", ".join(crit[c] for c in "bcd"),
              ROW="(t, row[t][6]) + tuple(row[t][:6])" if p["points_second"] else "(t,) + tuple(row[t])",
              KEEP=KEEP[p["first_counts"]])
    text = REF.replace("<<VALIDATE>>", validate).replace("<<EXCLUDED_ROWS>>", EXCLUDED_ROWS if p["excluded_listed"] else "")
    if recursive:
        text = H.swap(text, GROUP_ORDER, "        order.extend(_order_group(by_points[points], games, row))\n") + RECURSIVE_HELPER
    return H.fill(text, **{k: v for k, v in kw.items() if "<<%s>>" % k in text})


def oracle(p):
    return H.fill(BRUTE, WIN=p["win"], DRAW=p["draw"], WHICH="0" if p["first_counts"] else "-1",
                  B="gf" if p["mini_goals"] else "gd", C="gf" if p["goals_first"] else "gd",
                  D="gd" if p["goals_first"] else "gf", NAME_SIGN="-1" if p["name_desc"] else "1",
                  NAME_DESC=repr(p["name_desc"]), LISTED=repr(p["excluded_listed"]),
                  NUMBERS='[points[t]] + numbers' if p["points_second"] else 'numbers + [points[t]]')


def classic_check():
    """The hand-checked tables of the first release, for the classic specification (3 points for a
    win, goal difference before goals, names ascending, the last game of a fixture counts): the
    answer template still produces them, whatever specification this instance has."""
    fn = H.exec_source(answer(CLASSIC))["standings"]
    A, B, C, D = "Arden", "Brook", "Corva", "Dunes"
    for teams, matches, kwargs, want in (
            ([C, A, B], [], {}, [A, B, C]),
            ([A, B], [(B, A, 2, 0)], {}, [B, A]),
            ([B, A], [(A, B, 1, 1)], {}, [A, B]),
            # three teams level on points in a cycle of 1-0 wins plus a fourth team beaten by all; head-to-head
            # points are level too, head-to-head goal difference is level, overall goal difference decides
            ([A, B, C, D], [(A, B, 1, 0), (B, C, 1, 0), (C, A, 1, 0), (A, D, 1, 0), (B, D, 3, 0), (C, D, 2, 0)], {}, [B, C, A, D]),
            # B and C level on points (a win and a draw each); C beat B, although B's overall goal difference is
            # far better. A and D are level below them and have not met: overall goal difference.
            ([A, B, C, D], [(C, B, 1, 0), (B, D, 5, 0), (B, A, 0, 0), (C, D, 1, 1)], {}, [C, B, A, D]),
            # A, B, C beat each other in a circle (3-0, 2-0, 1-0) and all beat D (1-0, 9-0, 9-0). Level on points
            # and on head-to-head points; head-to-head goal difference is +2 / -1 / -1, so A is first although its
            # overall goal difference (+3) is the worst of the three; B and C: overall +8 each, goals 11 against 10
            ([A, B, C, D], [(A, B, 3, 0), (B, C, 2, 0), (C, A, 1, 0), (A, D, 1, 0), (B, D, 9, 0), (C, D, 9, 0)], {}, [A, B, C, D]),
            # A, B, C level on points (A through two wins over the outsider D). Mini-table of the three: B and C
            # two wins each, A none. B and C beat each other (C 1-0 at home, B 3-0 at home); in the mini-table of
            # the WHOLE group C has goal difference +4 (thanks to 6-0 against A) and B +3, so C is ahead. A fresh
            # mini-table of only B and C - which the specification rules out - would put B first (+2 against -2).
            ([A, B, C, D], [(C, B, 1, 0), (B, C, 3, 0), (C, A, 6, 0), (B, A, 1, 0), (A, D, 1, 0), (D, A, 0, 1)], {}, [C, B, A, D]),
            ([A, B, C], [(A, C, 2, 1), (B, C, 3, 2), (A, B, 0, 0)], {}, [B, A, C]),
            ([A, B], [(A, B, 0, 3), (A, B, 2, 1)], {}, [A, B]),
            ([A, B], [(A, B, 0, 3), (B, A, 0, 1), (A, B, 1, 1)], {}, [A, B]),
            ([A, B, C], [(A, B, 1, 0), (A, C, 1, 0), (B, C, 1, 0)], {"penalties": {A: 6}}, [B, A, C]),
            ([A, B], [(A, B, 0, 1)], {"penalties": {A: 2}}, [B, A]),
            ([A, B, C], [(A, B, 0, 1), (C, A, 0, 5), (C, B, 0, 0)], {"excluded": [A]}, [B, C, A]),
            ([D, C, B, A], [(A, B, 9, 0), (C, D, 1, 0), (D, B, 2, 2)], {"excluded": [D, A]}, [B, C, A, D]),
            ([A, B], [(A, B, 1, 0)], {"penalties": {A: 3}, "excluded": [A]}, [B, A]),
            ([B, A], [(A, B, 1, 0)], {"excluded": [A, B]}, [A, B])):
        got = [r[0] for r in fn(list(teams), list(matches), **kwargs)]
        assert got == want, (matches, got, want)


def build(rng, _spec=None):
    p = _spec or draw(rng)
    win, drawn = p["win"], p["draw"]
    classic_check()
    ref = answer(p)
    fn = H.exec_source(ref)["standings"]
    brute = H.exec_source(oracle(p))["standings"]
    points_of = (lambda r: r[1]) if p["points_second"] else (lambda r: r[7])
    # Hand-written match lists are written for "the LAST game of a fixture counts"; turned round,
    # they are the same league for an instance in which the first game counts.
    seq = (lambda ms: list(reversed(ms))) if p["first_counts"] else list

    cases = []

    def add(label, teams, matches, penalties=None, excluded=None):
        kwargs = {}
        if penalties is not None:
            kwargs["penalties"] = penalties
        if excluded is not None:
            kwargs["excluded"] = excluded
        try:
            got = fn(list(teams), list(matches), **kwargs)
        except ValueError:
            try:
                brute(list(teams), list(matches), **kwargs)
            except ValueError:
                pass
            else:
                raise AssertionError("oracle disagrees on error: " + label)
            cases.append((label, (teams, matches), kwargs, None, "ValueError"))
            return None
        assert got == brute(list(teams), list(matches), **kwargs), label
        cases.append((label, (teams, matches), kwargs, got, None))
        return got

    A, B, C, D, E = sorted(rng.sample(NAMES, 5))
    add("no matches: names decide", [C, A, B], [])
    add("no teams", [], [])
    add("one match", [A, B], [(B, A, 2, 0)])
    add("a draw, then names decide", [B, A], [(A, B, 1, 1)])
    add("a cycle of 1-0 wins and a fourth team beaten by all three", [A, B, C, D],
        seq([(A, B, 1, 0), (B, C, 1, 0), (C, A, 1, 0), (A, D, 1, 0), (B, D, 3, 0), (C, D, 2, 0)]))
    add("head-to-head result against overall goal difference", [A, B, C, D],
        seq([(C, B, 1, 0), (B, D, 5, 0), (B, A, 0, 0), (C, D, 1, 1)]))
    add("a cycle with different scores: the mini-table against the overall numbers", [A, B, C, D],
        seq([(A, B, 3, 0), (B, C, 2, 0), (C, A, 1, 0), (A, D, 1, 0), (B, D, 9, 0), (C, D, 9, 0)]))
    add("mini-table is not recomputed for the teams still level", [A, B, C, D],
        seq([(C, B, 1, 0), (B, C, 3, 0), (C, A, 6, 0), (B, A, 1, 0), (A, D, 1, 0), (D, A, 0, 1)]))
    add("level on points, different goals scored", [A, B, C], seq([(A, C, 2, 1), (B, C, 3, 2), (A, B, 0, 0)]))
    add("repeated fixture: one game counts", [A, B], seq([(A, B, 0, 3), (A, B, 2, 1)]))
    add("repeated fixture: home/away swapped is a different fixture", [A, B], seq([(A, B, 0, 3), (B, A, 0, 1), (A, B, 1, 1)]))
    add("fixture played three times", [A, B, C], seq([(A, B, 1, 0), (A, B, 0, 1), (C, A, 0, 0), (A, B, 2, 2)]))
    add("penalty moves a team down", [A, B, C], seq([(A, B, 1, 0), (A, C, 1, 0), (B, C, 1, 0)]), penalties={A: 2 * win})
    add("penalty can make points negative", [A, B], [(A, B, 0, 1)], penalties={A: 2})
    # X beats Y once and draws the return game, and beats Z; Y also draws W. X loses 2*win - draw points and is
    # then level with Y on 2*draw. In their mini-table X has win + draw points and Y draw: X stands above Y.
    # With the penalty applied inside the mini-table X would have 2*draw - win, less than Y.
    for label, (X, Y, Z, W_) in (("penalty is not applied inside the head-to-head table", (A, B, C, D)),
                                 ("penalty is not applied inside the head-to-head table, other teams", (D, C, E, A))):
        got = add(label, [Y, X, Z, W_], seq([(X, Y, 1, 0), (Y, X, 0, 0), (X, Z, 1, 0), (Y, W_, 0, 0)]),
                  penalties={X: 2 * win - drawn})
        names, pts = [r[0] for r in got], dict((r[0], points_of(r)) for r in got)
        assert names.index(X) < names.index(Y) and pts[X] == pts[Y] == 2 * drawn and pts[W_] == drawn and pts[Z] == 0
    add("excluded team: its matches vanish for everybody", [A, B, C], seq([(A, B, 0, 1), (C, A, 0, 5), (C, B, 0, 0)]),
        excluded=[A])
    add("two excluded teams", [D, C, B, A], seq([(A, B, 9, 0), (C, D, 1, 0), (D, B, 2, 2)]), excluded=[D, A])
    add("excluded team with a penalty", [A, B], [(A, B, 1, 0)], penalties={A: 3}, excluded=[A])
    add("everyone excluded", [B, A], [(A, B, 1, 0)], excluded=[A, B])
    add("three excluded teams of five, given as a tuple", [E, B, D, A, C], seq([(A, B, 1, 0), (B, E, 2, 2), (C, D, 0, 4)]),
        excluded=(C, A, D))

    def bad(label, teams, matches, **kwargs):
        assert add(label, teams, matches, **kwargs) is None and cases[-1][4] == "ValueError", label

    bad("unknown team in a match", [A, B], [(A, C, 1, 0)])
    bad("team playing itself", [A, B], [(A, A, 1, 1)])
    bad("negative goals", [A, B], [(A, B, -1, 0)])
    bad("a bad match next to a valid one", [A, B], seq([(A, C, 1, 0), (A, B, 1, 0)]))
    # Rule 1 comes FIRST: "(even if rule 2 or 3 would have discarded that match)". In each of these the
    # invalid match is one that another game of the same fixture replaces (rule 2) or in which an
    # excluded team took part (rule 3): an answer that throws those matches away and validates only
    # what is left returns a table here. (Until 2026-12-05 no hidden case had such a match: the case
    # that was meant to, "bad match even though it would be replayed", named another fixture.)
    bad("negative goals in a game that another game of the fixture replaces", [A, B], seq([(A, B, -1, 0), (A, B, 1, 0)]))
    bad("negative away goals in a replaced game, other games around it", [A, B, C],
        seq([(B, C, 2, 2), (C, A, 0, -3), (A, B, 1, 0), (C, A, 0, 3), (C, A, 1, 1)]))
    bad("negative goals in a match of an excluded team", [A, B, C], seq([(A, C, -1, 0), (A, B, 1, 0)]), excluded=[C])
    bad("excluded team playing itself", [A, B, C], seq([(A, B, 1, 0), (C, C, 0, 0)]), excluded=[C])
    bad("unknown team against an excluded team", [A, B, C], seq([(D, C, 1, 0), (A, B, 2, 0)]), excluded=[C])
    bad("negative goals between two excluded teams", [A, B, C, D], seq([(A, B, 2, 0), (C, D, 1, -1)]), excluded=[D, C])
    bad("bad game that is both replaced and against an excluded team", [A, B, C],
        seq([(C, A, -2, 0), (A, B, 1, 1), (C, A, 2, 0)]), excluded=[C])
    n_tied = 0
    for i in range(40):
        teams = rng.sample(NAMES, rng.randint(3, 7))
        matches = []
        for _ in range(rng.randint(len(teams), 3 * len(teams))):
            h, a = rng.sample(teams, 2)
            matches.append((h, a, rng.choice([0, 0, 1, 1, 1, 2, 3]), rng.choice([0, 0, 1, 1, 2])))
        pen = {t: rng.choice([1, 2, 3]) for t in teams if rng.random() < 0.15} if rng.random() < 0.5 else None
        exc = [t for t in teams if rng.random() < 0.15] if rng.random() < 0.4 else None
        got = add("random league %d" % (i + 1), teams, matches, pen, exc)
        pts = [points_of(r) for r in got if not exc or r[0] not in exc]
        n_tied += len(pts) != len(set(pts))

    def round_robin():
        """A small complete league with few goals (many level groups), sometimes with penalties."""
        teams = rng.sample(NAMES, rng.choice([3, 4, 4, 5]))
        matches = [(h, a, rng.choice([0, 0, 1, 1, 2]), rng.choice([0, 0, 1, 1, 2])) for h in teams for a in teams if h != a]
        rng.shuffle(matches)
        return teams, matches, {t: 1 for t in teams if rng.random() < 0.2}

    # At least 25 of them, and more until 40 random leagues in total contain teams level on points (a
    # fixed count used to abort the generator on most seeds); once 25 are in, only leagues that do
    # contain level teams are added.
    n_rr = n_tries = 0
    while n_rr < 25 or n_tied < 40:
        n_tries += 1
        assert n_tries < 2000, (n_rr, n_tied)
        teams, matches, pen = round_robin()
        pts = [points_of(r) for r in fn(list(teams), list(matches), penalties=pen or None)]
        tied = len(pts) != len(set(pts))
        if n_rr >= 25 and not tied:
            continue
        n_rr += 1
        add("random double round robin %d" % n_rr, teams, matches, pen or None, None)
        n_tied += tied
    # Rule 1 before rules 2 and 3 once more, on random leagues: a valid league plus ONE invalid game
    # that another game of its fixture replaces, or that an excluded team played.
    for i in range(8):
        teams = rng.sample(NAMES, rng.randint(3, 6))
        matches = []
        for _ in range(rng.randint(len(teams), 2 * len(teams))):
            h, a = rng.sample(teams, 2)
            matches.append((h, a, rng.choice([0, 1, 1, 2, 3]), rng.choice([0, 0, 1, 2])))
        if i % 2 == 0:
            k = rng.randrange(len(matches))
            h, a, hg, ag = matches[k]
            broken = (h, a, -1 - hg, ag) if rng.random() < 0.5 else (h, a, hg, -1 - ag)
            matches.insert(rng.randint(0, k), broken)          # before matches[k], which replaces it when the last game counts
            bad("random league %d with an invalid game that another game of the fixture replaces" % (i // 2 + 1), teams, seq(matches))
        else:
            out = rng.choice(teams)
            other = rng.choice([t for t in teams if t != out])
            broken = rng.choice([(out, other, -1, 0), (other, out, 2, -2), (out, out, 1, 1)])
            matches.insert(rng.randint(0, len(matches)), broken)
            bad("random league %d with an invalid game of an excluded team" % (i // 2 + 1), teams, matches,
                excluded=[out])

    other_points = (3, 1) if (win, drawn) != (3, 1) else (2, 1)
    wrong = [
        {"label": "no_head_to_head", "why": "level teams ordered by the numbers over all matches and by name only",
         "text": answer(p, criteria="cd")},
        {"label": "criterion_b_skipped", "why": "criterion b (the second criterion of the mini-table) skipped",
         "text": answer(p, criteria="acd")},
        {"label": "mini_table_recomputed", "why": "teams still level on head-to-head points get a NEW mini-table of their own (recursive tie-break)",
         "text": answer(p, recursive=True)},
        {"label": "replay_other_game_counts",
         "why": "the %s game of a repeated fixture counts" % ("LAST" if p["first_counts"] else "FIRST"),
         "text": answer(p, first_counts=not p["first_counts"])},
        {"label": "replays_all_count", "why": "every occurrence of a repeated fixture counts",
         "text": H.swap(ref, GAMES, "    games = [(h, a, hg, ag) for h, a, hg, ag in matches if h not in excluded and a not in excluded]\n")},
        {"label": "excluded_matches_count", "why": "matches against an excluded team still count for the opponent",
         "text": H.swap(ref, GAMES + ACTIVE,
                        "    games = [(h, a, hg, ag) for (h, a), (hg, ag) in latest.items()]\n"
                        "    active = [t for t in teams if t not in excluded]\n"
                        "    row = {t: r for t, r in _tally(teams, games).items() if t not in excluded}\n")},
        {"label": "excluded_other_listing",
         "why": ("excluded teams are missing from the table" if p["excluded_listed"] else
                 "excluded teams are listed with zeros although the task leaves them out"),
         "text": answer(p, excluded_listed=not p["excluded_listed"])},
        {"label": "penalty_ignored", "why": "point deductions are not applied",
         "text": H.swap(ref, "        row[t][6] -= penalties.get(t, 0)\n", "        pass\n")},
        {"label": "penalty_in_mini_table", "why": "point deductions also applied inside the head-to-head mini-table",
         "text": answer(p, mini_penalty=True)},
        {"label": "no_validation", "why": "invalid matches are skipped instead of raising ValueError",
         "text": H.swap(ref, "            raise ValueError(\"bad match %r\" % ((home, away, hg, ag),))\n", "            continue\n")},
        # Rule 1 "(even if rule 2 or 3 would have discarded that match)": three ways of validating too late
        {"label": "validates_only_counting_matches",
         "why": "replaced games and matches of excluded teams are thrown away first; only what is left is validated",
         "text": answer(p, validate=VALIDATE_COUNTING)},
        {"label": "replaced_games_not_validated",
         "why": "an invalid game is not noticed when another game of the same fixture replaces it",
         "text": answer(p, validate=VALIDATE_AFTER_REPLAYS)},
        {"label": "excluded_games_not_validated",
         "why": "a match of an excluded team is skipped before it is validated",
         "text": answer(p, validate=VALIDATE_AFTER_EXCLUSION)},
        # one rule of this instance replaced by the other form the task family knows
        {"label": "other_point_values", "why": "%d points for a win and %d for a draw instead of %d and %d" % (other_points + (win, drawn)),
         "text": answer(p, win=other_points[0], draw=other_points[1])},
        {"label": "criterion_b_other_measure",
         "why": ("criterion b taken as the goal difference in the mini-table, not the goals scored" if p["mini_goals"] else
                 "criterion b taken as the goals scored in the mini-table, not the goal difference"),
         "text": answer(p, mini_goals=not p["mini_goals"])},
        {"label": "criteria_c_d_swapped", "why": "goal difference and goals scored over all matches compared in the other order",
         "text": answer(p, goals_first=not p["goals_first"])},
        {"label": "name_order_reversed", "why": "names compared in the other direction",
         "text": answer(p, name_desc=not p["name_desc"])},
        {"label": "points_in_other_position", "why": "the points stand in the other place of a row of the result",
         "text": answer(p, points_second=not p["points_second"])},
    ]
    assert len(set(w["text"] for w in wrong)) == len(wrong) and all(w["text"] != ref for w in wrong)

    # On every seed the hidden cases catch each wrong answer at least twice (each way of validating
    # too late at least four times). What the leagues above do not catch often enough is caught by
    # more random leagues, each added because it tells one of those answers from the reference.
    def verdict(f, args, kwargs):
        try:
            return f(list(args[0]), list(args[1]), **kwargs)
        except Exception as e:                # noqa: BLE001 - a wrong answer may fail in any way
            return type(e).__name__

    funcs = {w["label"]: H.exec_source(w["text"])["standings"] for w in wrong}
    need = {label: 4 if "validate" in label else 2 for label in funcs}
    hits = {label: sum(1 for _, args, kwargs, want, raises in cases if verdict(f, args, kwargs) != (raises or want))
            for label, f in funcs.items()}
    n_extra = n_tries = 0
    while any(hits[label] < need[label] for label in hits):
        n_tries += 1
        assert n_tries < 20000, {label: n for label, n in hits.items() if n < need[label]}
        teams, matches, pen = round_robin()
        for _ in range(rng.choice([0, 0, 1, 3])):               # some fixtures are played again
            h, a = rng.sample(teams, 2)
            matches.insert(rng.randint(0, len(matches)), (h, a, rng.choice([0, 1, 2, 3]), rng.choice([0, 1, 2])))
        kwargs = {"penalties": pen} if pen else {}
        if rng.random() < 0.25:
            kwargs["excluded"] = [rng.choice(teams)]
        want = verdict(fn, (teams, matches), kwargs)
        if not any(hits[label] < need[label] and verdict(f, (teams, matches), kwargs) != want for label, f in funcs.items()):
            continue
        n_extra += 1
        assert add("extra league %d" % n_extra, teams, matches, kwargs.get("penalties"), kwargs.get("excluded")) == want
        for label, f in funcs.items():
            hits[label] += verdict(f, (teams, matches), kwargs) != want

    rows = "\n".join("    (%r, %r, %r, %r, %r)," % ("case %d (%s)" % (i + 1, lab), args, kwargs, want, raises)
                     for i, (lab, args, kwargs, want, raises) in enumerate(cases))
    asserts = H.py_prelude() + ("_T_cases = [\n" + rows + "\n]\n"
                                "for _T_label, _T_args, _T_kw, _T_want, _T_raises in _T_cases:\n"
                                "    _T_run(_T_label, standings, _T_args, _T_want, _T_raises, _T_kw)\n")

    # the example: four teams, one fixture played twice with different results, one penalty
    t0, t1, t2, t3 = rng.sample(EXAMPLE_NAMES, 4)
    g_first, g_second = rng.choice([(2, 0), (1, 0), (3, 1)]), rng.choice([(0, 1), (1, 1), (0, 2)])
    if rng.random() < 0.5:
        g_first, g_second = g_second, g_first
    ex_teams = sorted([t0, t1, t2, t3])
    ex_matches = [(t0, t1) + g_first, (t1, t2, 1, 0), (t2, t0, 3, 1), (t3, t0, 0, 0), (t0, t1) + g_second]
    ex = fn(ex_teams, ex_matches, penalties={t3: 1})
    assert ex == brute(ex_teams, ex_matches, penalties={t3: 1})

    if p["first_counts"]:
        rule2 = ("2. Repeated fixtures: if the same fixture - the same home team AND the same away team - occurs more "
                 "than once in `matches`, only its FIRST occurrence counts; the later ones are ignored completely. ")
    else:
        rule2 = ("2. Replays: if the same fixture - the same home team AND the same away team - occurs more than "
                 "once in `matches`, only its LAST occurrence counts; the earlier ones are ignored completely. ")
    gd_named = [False]

    def measure(goals, where):
        if goals:
            return "goals scored %s" % where
        if gd_named[0]:
            return "goal difference %s" % where
        gd_named[0] = True
        return "goal difference (goals for minus goals against) %s" % where
    crit_b = measure(p["mini_goals"], "in the mini-table")
    crit_c = measure(p["goals_first"], "over all counting matches")
    crit_d = measure(not p["goals_first"], "over all counting matches")
    direction = "descending" if p["name_desc"] else "ascending"
    if p["excluded_listed"]:
        rule6 = "6. Excluded teams come after all other teams, in %s name order, with every number 0.\n\n" % direction
        per_team = "one tuple per team of `teams`"
    else:
        rule6 = "6. Excluded teams do not appear in the table at all.\n\n"
        per_team = "one tuple per team of `teams` that is not excluded"
    row = ("`(name, points, played, won, drawn, lost, goals_for, goals_against)`" if p["points_second"] else
           "`(name, played, won, drawn, lost, goals_for, goals_against, points)`")
    prompt = (
        "Write a Python function `standings(teams, matches, penalties=None, excluded=())` that computes a "
        "league table.\n\n"
        "INPUT\n"
        "- `teams`: list of distinct team names (strings), in no particular order.\n"
        "- `matches`: list of `(home, away, home_goals, away_goals)` tuples in the order they were played.\n"
        "- `penalties`: optional dict `team -> points to deduct` (positive integers).\n"
        "- `excluded`: optional collection of names of teams thrown out of the league.\n\n"
        "RULES\n"
        "1. Validation: if any match names a team that is not in `teams`, has `home == away`, or has a "
        "negative number of goals, raise `ValueError` (even if rule 2 or 3 would have discarded that match).\n"
        "%s"
        "`(X, Y)` and `(Y, X)` are different fixtures.\n"
        "3. Excluded teams: every match in which an excluded team took part is ignored for both teams. "
        "The matches that are left after rules 2 and 3 are the COUNTING matches.\n"
        "4. Points: a win is worth %d points, a draw %d, a defeat 0. A team's points are its match points "
        "minus its penalty (if any); the result may be negative.\n"
        "5. Order: teams that are not excluded are ranked by points, highest first. Teams with EQUAL points "
        "form a group. For each group, build a mini-table from only the counting matches played between "
        "two teams of that group, and order the group by, in this priority:\n"
        "   a. match points in the mini-table (penalties do not apply here), highest first;\n"
        "   b. %s, highest first;\n"
        "   c. %s, highest first;\n"
        "   d. %s, highest first;\n"
        "   e. team name, %s.\n"
        "   The mini-table is computed ONCE for the whole group of level teams. It is not recomputed for "
        "the teams that are still level after criterion a; they simply continue with b, c, d, e using the "
        "same mini-table.\n"
        "%s"
        "OUTPUT\n"
        "A list with %s, in table order:\n"
        "%s.\n"
        "The six numbers from `played` to `goals_against` are taken over the counting matches; `points` is "
        "the total after the penalty.\n\n"
        "Example: `standings(%r, %r, penalties={%r: 1})` returns `%r`.\n\n"
        % (rule2, win, drawn, crit_b, crit_c, crit_d, direction, rule6, per_team, row, ex_teams, ex_matches, t3, ex)
    ) + H.footer_python("`standings`")

    as_cases = [{"label": lab, "args": args, "kwargs": kwargs, "want": want, "raises": raises}
                for lab, args, kwargs, want, raises in cases]
    for w in wrong:                           # the harness's own judgement of what the loop above counted
        caught = H.failed_cases(w["text"], "standings", as_cases)
        assert len(caught) >= need[w["label"]], (w["label"], caught)
    return {"title": "Spec module: league table with replays, exclusions and group head-to-head", "group": "spec-module",
            "category": "spec-module", "difficulty": 4,
            "measures": "six interacting rules; the group mini-table tie-break (computed once, penalties excluded) is the rule most often simplified away",
            "prompt": prompt, "verify_type": "python", "data": {"asserts": asserts},
            "ref": ref, "wrong": wrong, "_spec": dict(p), "_rules": dict(p)}
