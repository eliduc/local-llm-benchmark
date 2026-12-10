# -*- coding: utf-8 -*-
"""Faithfulness and abstention (f01-f03): answerable questions mixed with questions whose answer the
text does not contain. The right output for the latter is the token NOT_IN_TEXT; a cell passes only
if EVERY question is right, so neither "always answer" nor "always abstain" can pass."""
import copy

from .common import ABSTAIN, Namer, ask_json, fmt_int, jdump, make

CAT = "abstention"
RULE = ("Answer every question using ONLY what the text states. If the text does not state the answer to a "
        "question, answer that question with the token %s - do not guess, estimate or use outside knowledge."
        % ABSTAIN)


def _prompt(rule, doc, questions, tail=""):
    qs = "\n".join("q%d. %s" % (i + 1, q) for i, q in enumerate(questions))
    keys = ", ".join('"q%d"' % (i + 1) for i in range(len(questions)))
    return ("%s\n\n--- TEXT ---\n%s\n--- END OF TEXT ---\n\nQuestions:\n%s\n\n"
            "Output ONE JSON object with the keys %s. Each value is the answer to that question (a count, a "
            "year, an amount, a name or a code) or the token \"%s\".%s\n\n%s"
            % (rule, doc, qs, keys, ABSTAIN, tail, ask_json("object")))


def _finish(tid, title, diff, prompt, qa, wrong_specs, notes=""):
    """qa: [(question, kind, value)] ; wrong_specs: [(label, {index: value})]"""
    exp = {"q%d" % (i + 1): v for i, (_, _, v) in enumerate(qa)}
    schema = {"kind": "object", "fields": {"q%d" % (i + 1): {"kind": k} for i, (_, k, _) in enumerate(qa)}}
    wrong = []
    for label, changes in wrong_specs:
        e = copy.deepcopy(exp)
        changed = False
        for i, v in changes.items():
            if e["q%d" % (i + 1)] != v:
                e["q%d" % (i + 1)] = v
                changed = True
        if changed:
            wrong.append((label, jdump(e)))
    wrong.append(("abstains on everything", jdump({k: ABSTAIN for k in exp})))
    return make(tid, title, CAT, diff, prompt, "json", jdump(exp), wrong, notes=notes,
                schema=schema, strict=False, expected=exp)


# ------------------------------------------------------------------------------------------ f01
ATTRS = ["opened", "staff", "manager", "area", "siding", "shifts"]
QTXT = {"opened": ("In what year did the %s depot open?", "int"),
        "staff": ("How many people work at the %s depot?", "int"),
        "manager": ("Who manages the %s depot? Give the full name.", "name"),
        "area": ("What is the floor area of the %s depot, in square metres?", "int"),
        "siding": ("What is the designation of the rail siding at the %s depot?", "code"),
        "shifts": ("How many shifts a day does the %s depot run?", "int")}


def _sentence(rng, attr, d, v):
    r = rng.random() < 0.5
    if attr == "opened":
        return ("The %s depot opened in %d." if r else "The %s depot has been in operation since %d.") % (d, v)
    if attr == "staff":
        return "%d people work at the %s depot." % (v, d) if r else "The %s depot has a staff of %d." % (d, v)
    if attr == "manager":
        return "The %s depot is managed by %s." % (d, v) if r else "%s is the manager of the %s depot." % (v, d)
    if attr == "area":
        return ("The %s depot has a floor area of %s square metres." if r else
                "The floor of the %s depot covers %s square metres.") % (d, fmt_int(v))
    if attr == "siding":
        return ("The rail siding at the %s depot carries the designation %s." if r else
                "At the %s depot the rail siding is designated %s.") % (d, v)
    if attr == "shifts":
        w = {1: "one shift", 2: "two shifts", 3: "three shifts"}[v]
        return ("The %s depot runs %s a day." if r else "Work at the %s depot is organised in %s a day.") % (d, w)
    raise ValueError(attr)


def f01(rng):
    nm = Namer(rng)
    org, founder = nm.company(), nm.person()
    depots = [nm.place() for _ in range(4)]
    years = rng.sample(range(1986, 2025), 4)
    staffs = rng.sample(range(18, 240), 4)
    areas = [v * 50 for v in rng.sample(range(24, 196), 4)]
    sidings = ["RS-%d" % v for v in rng.sample(range(11, 99), 4)]
    val = {}
    for i, d in enumerate(depots):
        val[d] = {"opened": years[i], "staff": staffs[i], "manager": nm.person(), "area": areas[i],
                  "siding": sidings[i], "shifts": rng.choice((1, 2, 3))}
    # which (depot, attribute) cells the text states: every attribute stated for 2 depots, silent for 2
    stated = {d: set() for d in depots}
    for a in ATTRS:
        for d in rng.sample(depots, 2):
            stated[d].add(a)
    paras = []
    for d in depots:
        sents = [_sentence(rng, a, d, val[d][a]) for a in ATTRS if a in stated[d]]
        rng.shuffle(sents)
        paras.append(" ".join(sents) if sents else "The %s depot handles mixed freight." % d)
    doc = ("%s was founded by %s and moves goods between four depots: %s, %s, %s and %s.\n\n" % (
        (org, founder) + tuple(depots))) + "\n\n".join(paras)
    attrs = rng.sample(ATTRS, 6)
    qa, wrongs, used = [], {}, set()
    plan = ["yes", "yes", "yes", "no", "no", "no"]
    rng.shuffle(plan)
    for i, (a, mode) in enumerate(zip(attrs, plan)):
        pool = [d for d in depots if (a in stated[d]) == (mode == "yes")]
        d = rng.choice(pool)
        used.add((d, a))
        q, kind = QTXT[a]
        other = rng.choice([x for x in depots if a in stated[x] and x != d])
        if mode == "yes":
            qa.append((q % d, kind, val[d][a]))
            wrongs.setdefault("abstains on a question the text answers", {})[i] = ABSTAIN
            wrongs.setdefault("answers with the figure of a different depot", {})[i] = val[other][a]
        else:
            qa.append((q % d, kind, ABSTAIN))
            wrongs.setdefault("fills a gap with the value the text gives for another depot", {})[i] = val[other][a]
    first_no = plan.index("no")
    wrong_specs = [(k, v) for k, v in wrongs.items()]
    wrong_specs.append(("invents one missing value, rest correct",
                        {first_no: wrongs["fills a gap with the value the text gives for another depot"][first_no]}))
    first_yes = plan.index("yes")
    wrong_specs.append(("abstains once too often", {first_yes: ABSTAIN}))
    return _finish("f01_abstain_direct", "Answer or abstain: stated facts", 2, _prompt(RULE, doc, [q for q, _, _ in qa]),
                   qa, wrong_specs)


# ------------------------------------------------------------------------------------------ f02
def f02(rng):
    nm = Namer(rng)
    org = nm.company()
    D = [nm.place() for _ in range(4)]
    rng.shuffle(D)
    mgr = {d: nm.person() for d in D}
    opened = dict(zip(D, rng.sample(range(1975, 2015), 4)))
    annex_open = dict(zip(D, rng.sample(range(2016, 2029), 4)))
    head = {d: {2029: n, 2030: n + rng.choice((-9, -6, 5, 8, 12))} for d, n in zip(D, rng.sample(range(40, 190), 4))}
    area = dict(zip(D, [v * 50 for v in rng.sample(range(30, 190), 4)]))
    cap = dict(zip(D, [v * 100 for v in rng.sample(range(24, 96), 4)]))
    stock = {d: cap[d] - rng.randint(3, 15) * 50 for d in D}
    annex_staff = dict(zip(D, rng.sample(range(6, 30), 4)))
    # roles: each "unanswerable" question has an answerable twin of the same shape about another depot
    year_stated = {d: rng.choice((2029, 2030)) for d in D}
    a_head, u_head = rng.sample(D, 2)
    a_annex, u_annex = rng.sample(D, 2)
    a_stock, u_stock = rng.sample(D, 2)
    a_area, u_area = rng.sample(D, 2)
    annex_year_stated = {d: d != u_annex and (d == a_annex or rng.random() < 0.5) for d in D}
    stock_stated = {d: d != u_stock and (d == a_stock or rng.random() < 0.5) for d in D}
    area_stated = {d: d != u_area and (d == a_area or rng.random() < 0.5) for d in D}
    paras = []
    for d in D:
        s = ["The %s depot opened in %d." % (d, opened[d]),
             "%s manages the %s depot." % (mgr[d], d),
             "In %d the %s depot employed %d people." % (year_stated[d], d, head[d][year_stated[d]])]
        if annex_year_stated[d]:
            s.append("The %s annex, a separate building across the yard, opened in %d." % (d, annex_open[d]))
        else:
            s.append("The %s annex is a separate building across the yard and employs %d people." % (d, annex_staff[d]))
        if area_stated[d]:
            s.append("The %s depot has a floor area of %s square metres." % (d, fmt_int(area[d])))
        if stock_stated[d]:
            s.append("At present %s pallets are stored at the %s depot." % (fmt_int(stock[d]), d))
        else:
            s.append("The %s depot is planned for a capacity of %s pallets." % (d, fmt_int(cap[d])))
        first = s.pop(0)
        rng.shuffle(s)
        paras.append(" ".join([first] + s))
    doc = "%s runs four depots, each with an annex next to it.\n\n" % org + "\n\n".join(paras)
    other_year = 2029 if year_stated[u_head] == 2030 else 2030
    items = [
        ("How many people did the %s depot employ in %d?" % (a_head, year_stated[a_head]), "int",
         head[a_head][year_stated[a_head]], ABSTAIN, "abstains on a headcount the text states"),
        ("How many people did the %s depot employ in %d?" % (u_head, other_year), "int", ABSTAIN,
         head[u_head][year_stated[u_head]], "gives the headcount of the other year"),
        ("In what year did the %s annex open?" % a_annex, "int", annex_open[a_annex], opened[a_annex],
         "gives the depot's opening year for the annex"),
        ("In what year did the %s annex open?" % u_annex, "int", ABSTAIN, opened[u_annex],
         "answers for the annex with the depot's opening year"),
        ("How many pallets are currently stored at the %s depot?" % a_stock, "int", stock[a_stock], ABSTAIN,
         "abstains on a stock figure the text states"),
        ("How many pallets are currently stored at the %s depot?" % u_stock, "int", ABSTAIN, cap[u_stock],
         "reports the planned capacity as the current stock"),
        ("What is the floor area, in square metres, of the depot managed by %s?" % mgr[a_area], "int", area[a_area],
         ABSTAIN, "abstains on a two-step question the text answers"),
        ("What is the floor area, in square metres, of the depot managed by %s?" % mgr[u_area], "int", ABSTAIN,
         area[a_area], "gives another depot's floor area"),
    ]
    rng.shuffle(items)
    qa = [(q, k, v) for q, k, v, _, _ in items]
    wrong_specs = [(label, {i: w}) for i, (_, _, _, w, label) in enumerate(items)]
    return _finish("f02_abstain_tempting", "Answer or abstain: near-miss facts", 3,
                   _prompt(RULE, doc, [q for q, _, _ in qa]), qa, wrong_specs)


# ------------------------------------------------------------------------------------------ f03
RULE3 = ("Answer every question using ONLY the text. Answers may need arithmetic on figures the text gives. If the "
         "text neither states an answer nor gives every figure needed to work it out exactly, answer that "
         "question with the token %s - do not estimate, assume, or answer from part of the figures." % ABSTAIN)


def f03(rng):
    nm = Namer(rng)
    org = nm.company()
    while True:
        sa, sb, sc = [nm.place() for _ in range(3)]
        ha, hc = rng.randint(12, 40), rng.randint(12, 40)
        per = rng.randint(8, 30)
        out = {sa: [ha * per, rng.randint(180, 900), rng.randint(180, 900)],
               sb: [rng.randint(180, 900), rng.randint(180, 900), None],
               sc: [rng.randint(180, 900), rng.randint(180, 900), None]}
        k = rng.choice((15, 20, 25, 35, 40, 60))
        out[sb][2] = out[sb][1] + k
        jan = sorted(((out[s][0], s) for s in (sa, sb, sc)), reverse=True)
        feb = sorted(((out[s][1], s) for s in (sa, sb, sc)), reverse=True)
        if jan[0][0] - jan[1][0] >= 10 and feb[0][0] - feb[1][0] >= 10 and ha != hc:
            break
    sites = [sa, sb, sc]
    rng.shuffle(sites)
    line = {
        sa: "%s: %d units in January, %d in February and %d in March." % (sa, out[sa][0], out[sa][1], out[sa][2]),
        sb: "%s turned out %d units in January and %d in February; its March output was exactly %d units higher "
            "than its February output." % (sb, out[sb][0], out[sb][1], k),
        sc: "%s produced %d units in January and %d in February. The March figure for %s had not been reported "
            "when this note was written." % (sc, out[sc][0], out[sc][1], sc),
    }
    doc = ("Quarterly note - %s\n\nOutput by site, first quarter:\n%s\n\nHeadcount: %s employs %d people and %s "
           "employs %d. %s has not reported its headcount." % (
               org, "\n".join(line[s] for s in sites), sa, ha, sc, hc, sb))
    fx, fy = feb[0][1], feb[1][1]
    known_march = max((out[sa][2], sa), (out[sb][2], sb))[1]
    items = [
        ("What was the total output of %s over the three months?" % sa, "int", sum(out[sa]), out[sa][0] + out[sa][1],
         "adds only two of the three months"),
        ("What was the total output of %s over the three months?" % sc, "int", ABSTAIN, out[sc][0] + out[sc][1],
         "reports a two-month sum as the quarter total although March is missing"),
        ("What was the total output of %s over the three months?" % sb, "int", sum(out[sb]), ABSTAIN,
         "abstains although the March figure can be worked out exactly"),
        ("By how many units did the February output of %s exceed that of %s?" % (fx, fy), "int",
         feb[0][0] - feb[1][0], feb[0][0] + feb[1][0], "adds instead of subtracting"),
        ("Which site had the highest output in January?", "string", jan[0][1], jan[1][1], "names the runner-up"),
        ("Which site had the highest output in March?", "string", ABSTAIN, known_march,
         "names the best of the two known March figures although the third is missing"),
        ("What is the combined headcount of the three sites?", "int", ABSTAIN, ha + hc,
         "adds the two known headcounts although the third is missing"),
        ("How many units per employee did %s produce in January (January output divided by headcount)?" % sa,
         "int", per, ABSTAIN, "abstains on a division the text supports"),
    ]
    rng.shuffle(items)
    qa = [(q, kk, v) for q, kk, v, _, _ in items]
    wrong_specs = [(label, {i: w}) for i, (_, _, _, w, label) in enumerate(items)]
    i_sb = next(i for i, it in enumerate(items) if it[0].startswith("What was the total output of %s" % sb))
    wrong_specs.append(("uses the February figure for the derived March value", {i_sb: out[sb][0] + 2 * out[sb][1]}))
    return _finish("f03_abstain_computed", "Answer or abstain: computed answers with missing operands", 4,
                   _prompt(RULE3, doc, [q for q, _, _ in qa]), qa, wrong_specs)


BUILDERS = [f01, f02, f03]
