# -*- coding: utf-8 -*-
"""Multi-hop question answering over generated facts (m01-m04).

The facts are one sentence per line, shuffled. Every relation used in a question is functional
(one object per subject), so each question has exactly one answer; ref/solve.py re-derives it from
the prompt text alone."""
from .common import ASK_LINE, Namer, ask_json, jdump, make

CAT = "multihop"

# name: (subject type, object type, fact templates, phrase used in questions)
REL = {
    "employer": ("P", "C", ["%(s)s works for %(o)s.", "%(s)s is employed by %(o)s.", "%(o)s employs %(s)s."],
                 "the company that employs %s"),
    "born": ("P", "T", ["%(s)s was born in %(o)s.", "%(o)s is the birthplace of %(s)s."],
             "the town where %s was born"),
    "mentor": ("P", "P", ["%(s)s was trained by %(o)s.", "%(o)s trained %(s)s."], "the person who trained %s"),
    "hq": ("C", "T", ["%(s)s has its head office in %(o)s.", "The head office of %(s)s is in %(o)s."],
           "the town where %s has its head office"),
    "founder": ("C", "P", ["%(s)s was founded by %(o)s.", "%(o)s founded %(s)s."], "the founder of %s"),
    "auditor": ("C", "C", ["The accounts of %(s)s are audited by %(o)s.", "%(o)s audits the accounts of %(s)s."],
                "the firm that audits the accounts of %s"),
    "mayor": ("T", "P", ["The mayor of %(s)s is %(o)s.", "%(o)s is the mayor of %(s)s."], "the mayor of %s"),
    "port": ("T", "T", ["The nearest port to %(s)s is %(o)s.", "%(o)s is the nearest port to %(s)s."],
             "the nearest port to %s"),
}
KIND = {"P": "name", "C": "string", "T": "string"}


def build_kb(rng, nm, n_p, n_c, n_t, rels, namesakes=0):
    """Entities and a total functional assignment for every relation in `rels`."""
    people = []
    for i in range(n_p):
        if i < 2 * namesakes and i % 2 == 1:
            people.append("%s %s" % (nm.given(), people[-1].split()[1]))      # shares the previous surname
        else:
            people.append(nm.person())
    ent = {"P": people, "C": [nm.company() for _ in range(n_c)], "T": [nm.place() for _ in range(n_t)]}
    kb = {}
    for r in rels:
        st, ot = REL[r][0], REL[r][1]
        kb[r] = {}
        pool = ent[ot][:]
        rng.shuffle(pool)
        for i, s in enumerate(ent[st]):
            if r == "mayor":                      # one mayor per town, nobody mayor of two towns
                kb[r][s] = pool[i]
            else:
                kb[r][s] = rng.choice([o for o in ent[ot] if o != s])
    return ent, kb


def facts_of(rng, kb):
    out = []
    for r, m in kb.items():
        for s, o in m.items():
            out.append(rng.choice(REL[r][2]) % {"s": s, "o": o})
    rng.shuffle(out)
    return out


def walk(kb, start, path):
    cur = start
    for r in path:
        cur = kb[r][cur]
    return cur


def find_chain(rng, ent, kb, length, starts):
    """A start entity and a relation path of `length` hops that never visits an entity twice."""
    for _ in range(20000):
        e = rng.choice(starts)
        cur, typ, seen, path = e, "P", {e}, []
        for _ in range(length):
            opts = [r for r in kb if REL[r][0] == typ and kb[r][cur] not in seen]
            if not opts:
                break
            r = rng.choice(opts)
            cur = kb[r][cur]
            typ = REL[r][1]
            seen.add(cur)
            path.append(r)
        if len(path) == length:
            return e, path, cur, typ
    raise RuntimeError("no chain found")


def describe(start, path):
    d = start
    for r in path:
        d = REL[r][3] % d
    return d


def _line_prompt(intro, facts, question, form):
    return ("%s\n\n--- FACTS ---\n%s\n--- END OF FACTS ---\n\nQuestion: %s\n\n%s\n%s"
            % (intro, "\n".join(facts), question, form, ASK_LINE))


INTRO = "The facts below are about invented people, companies and towns. Use only these facts."


def _entities(ent):
    """Every person, company and town of the fact base. The checker accepts an ANSWER line written as
    a sentence only if it names exactly one of these - the expected one (see checker.g_line)."""
    return ent["P"] + ent["C"] + ent["T"]


def _chain_task(rng, tid, title, diff, n_p, n_c, n_t, rels, length, namesakes):
    nm = Namer(rng)
    while True:
        ent, kb = build_kb(rng, nm, n_p, n_c, n_t, rels, namesakes)
        starts = ent["P"][:2 * namesakes] if namesakes else ent["P"]
        start, path, ans, typ = find_chain(rng, ent, kb, length, starts)
        wrongs = []
        mid = walk(kb, start, path[:-1])
        wrongs.append(("stops one hop early", mid))
        if namesakes:
            i = ent["P"].index(start)
            twin = ent["P"][i + 1 if i % 2 == 0 else i - 1]
            wrongs.append(("follows the chain from the namesake %s" % twin, walk(kb, twin, path)))
        else:
            other = rng.choice([p for p in ent["P"] if p != start])
            wrongs.append(("follows the chain from a different person", walk(kb, other, path)))
        if all(w != ans for _, w in wrongs):
            break
    facts = facts_of(rng, kb)
    question = "Name %s." % describe(start, path)
    form = ("Give the full name." if typ == "P" else "Give the full name of the company or town.")
    wrong = [(label, "Working through the facts step by step.\nANSWER: %s" % w) for label, w in wrongs]
    wrong.append(("hedges between two candidates", "ANSWER: %s or %s" % (ans, wrongs[0][1])))
    wrong.append(("explains but never states an answer line",
                  "The chain leads through %s, but the facts do not let me finish it." % wrongs[0][1]))
    ref = "ANSWER: %s" % ans
    return make(tid, title, CAT, diff, _line_prompt(INTRO, facts, question, form), "line", ref, wrong,
                answer={"kind": KIND[typ], "value": ans, "candidates": _entities(ent)})


def m01(rng):
    return _chain_task(rng, "m01_two_hop", "Two-hop lookup over 20 facts", 1, 6, 4, 4,
                       ["employer", "hq", "mayor", "born"], 2, 0)


def m02(rng):
    return _chain_task(rng, "m02_four_hop", "Four-hop chain with namesakes over 80 facts", 3, 12, 8, 8,
                       list(REL), 4, 3)


# ------------------------------------------------------------------------------------------ m03
def m03(rng):
    nm = Namer(rng)
    rels = ["born", "mentor", "hq", "founder", "auditor", "mayor", "port"]
    while True:
        ent, kb = build_kb(rng, nm, 16, 5, 8, rels, 0)
        people, comps = ent["P"], ent["C"]
        emp = {p: comps[i % len(comps)] if i < 10 else rng.choice(comps) for i, p in enumerate(people)}
        since = dict(zip(people, rng.sample(range(1994, 2031), len(people))))
        c0 = rng.choice(comps)
        ct = kb["auditor"][c0]

        def pick(company, oldest=True, hop=True):
            staff = [p for p in people if emp[p] == company]
            if not staff:
                return None
            p = (min if oldest else max)(staff, key=lambda x: since[x])
            return kb["born"][kb["mentor"][p]] if hop else kb["born"][p]

        staff = [p for p in people if emp[p] == ct]
        ans = pick(ct)
        cands = [("takes the staff of the audited company instead of its auditor", pick(c0)),
                 ("takes the newest employee instead of the longest-serving one", pick(ct, oldest=False)),
                 ("gives the employee's own birthplace instead of the trainer's", pick(ct, hop=False))]
        cands = [(a, b) for a, b in cands if b is not None and b != ans]
        longest = min(staff, key=lambda x: since[x]) if staff else None
        if len(staff) >= 4 and len(cands) >= 2 and kb["mentor"][longest] not in staff:
            break
    facts = facts_of(rng, kb)
    for p in people:
        facts.append(rng.choice(["%s has worked for %s since %d.", "%s joined %s in %d."]) % (p, emp[p], since[p]))
    rng.shuffle(facts)
    question = ("Consider the firm that audits the accounts of %s. Among the people who work for that firm, take the "
                "one who has been with it the longest. Name the town where the person who trained that employee "
                "was born." % c0)
    wrong = [(label, "ANSWER: %s" % w) for label, w in cands]
    wrong.append(("answers with a person instead of the town", "ANSWER: %s" % kb["mentor"][longest]))
    return make("m03_set_argmin", "Hop to a set, pick its extreme member, hop twice more", CAT, 4,
                _line_prompt(INTRO, facts, question, "Give the town's name."),
                "line", "ANSWER: %s" % ans, wrong,
                answer={"kind": "string", "value": ans, "candidates": _entities(ent)})


# ------------------------------------------------------------------------------------------ m04
Y0, Y1 = 2018, 2029


def _periods(rng, k):
    """Split Y0..Y1 into k consecutive inclusive periods of at least two years each."""
    while True:
        cuts = sorted(rng.sample(range(Y0 + 2, Y1), k - 1))
        edges = [Y0] + cuts + [Y1 + 1]
        if all(b - a >= 2 for a, b in zip(edges, edges[1:])):
            return [(a, b - 1) for a, b in zip(edges, edges[1:])]


def m04(rng):
    nm = Namer(rng)
    while True:
        teams = [nm.word(5, 8) for _ in range(5)]
        towns = [nm.place() for _ in range(4)]
        heads, born = {}, {}
        for t in teams:
            heads[t] = []
            for a, b in _periods(rng, 3):
                p = nm.person()
                born[p] = rng.choice(towns)
                heads[t].append((a, b, p))
        devs = {}
        for v in sorted(rng.sample(range(101, 989), 9)):
            d, prev, lst = "D-%d" % v, None, []
            for a, b in _periods(rng, rng.choice((2, 3))):
                t = rng.choice([x for x in teams if x != prev])
                lst.append((a, b, t))
                prev = t
            devs[d] = lst
        anchors = [(nm.person(), nm.company(), y) for y in rng.sample(range(Y0 + 1, Y1), 5)]

        def head_in(t, y):
            return next(p for a, b, p in heads[t] if a <= y <= b)

        def team_in(d, y):
            return next(t for a, b, t in devs[d] if a <= y <= b)

        def answer(y, town, ever=False, now=False):
            res = []
            for d in devs:
                ts = {t for _, _, t in devs[d]} if ever else {team_in(d, y)}
                if any(born[head_in(t, Y1 if now else y)] == town for t in ts):
                    res.append(d)
            return res

        choice = None
        opts = [(a, town) for a in anchors for town in towns]
        rng.shuffle(opts)
        for (who, firm, y), town in opts:
            ans = answer(y, town)
            alts = [("uses today's team heads instead of the heads in that year", y, answer(y, town, now=True)),
                    ("counts every team the device was ever assigned to", y, answer(y, town, ever=True)),
                    ("is one year off at a period boundary", y + 1, answer(y + 1, town)),
                    ("is one year off at a period boundary (earlier)", y - 1, answer(y - 1, town))]
            alts = [x for x in alts if x[2] != ans]
            if 2 <= len(ans) <= 5 and len(alts) >= 3:
                choice = (who, firm, y, town, ans, alts)
                break
        if choice:
            break
    who, firm, y, town, ans, alts = choice
    facts = []
    for t in teams:
        for a, b, p in heads[t]:
            facts.append(rng.choice(["%s headed the %s team from %d to %d.",
                                     "%s was head of the %s team from %d to %d."]) % (p, t, a, b))
    for d, lst in devs.items():
        for a, b, t in lst:
            facts.append(rng.choice(["Device %s was assigned to the %s team from %d to %d.",
                                     "Device %s belonged to the %s team from %d to %d."]) % (d, t, a, b))
    for p, tw in born.items():
        facts.append("%s was born in %s." % (p, tw))
    for p, f, yy in anchors:
        facts.append("%s joined %s in %d." % (p, f, yy))
    rng.shuffle(facts)
    exp = {"year": y, "devices": ans}
    schema = {"kind": "object", "fields": {"year": {"kind": "int"},
                                           "devices": {"kind": "list", "ordered": False, "item": {"kind": "code"}}}}
    question = ("Take the year in which %s joined %s. List every device that, in that year, was assigned to a team "
                "whose head in that same year was born in %s." % (who, firm, town))
    prompt = ("The facts below are about invented people, teams and devices. Use only these facts. All year ranges "
              "are inclusive: \"from 2019 to 2022\" covers 2019, 2020, 2021 and 2022.\n\n"
              "--- FACTS ---\n%s\n--- END OF FACTS ---\n\nQuestion: %s\n\n"
              "Output ONE JSON object with the keys \"year\" (the year in question) and \"devices\" "
              "(an array of the device codes, in any order; an empty array if there are none).\n\n%s"
              % ("\n".join(facts), question, ask_json("object")))
    wrong = [(label, jdump({"year": yy, "devices": lst})) for label, yy, lst in alts]
    wrong.append(("misses one device", jdump({"year": y, "devices": ans[:-1]})))
    return make("m04_temporal_join", "Temporal join: who headed which team when, and which devices it held", CAT, 5,
                prompt, "json", jdump(exp), wrong, schema=schema, strict=False, expected=exp)


BUILDERS = [m01, m02, m03, m04]
