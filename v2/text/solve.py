# -*- coding: utf-8 -*-
"""Independent reference solvers for the v2 text suite.

Each solver reads ONLY the prompt a model receives (test["prompt"]) and produces a reply the way a
model would. It shares no code and no data with the generator: the documents are parsed back from
their text. A solver that reproduces the hidden expected answer therefore shows that the task is
solvable from the prompt alone and that the prompt states one answer - the generator's own
reference files (<id>.ref.txt) could not show that, because they come from the same data
structure the prompt was rendered from.

    python solve.py [tests file] [--show-live]
                                   solve every task of the file and grade the result. The file
                                   defaults to tests.json when it is there (the live set), else to
                                   tests_public.json. For a live set only the task id and PASS / FAIL
                                   are printed; --show-live adds the checker's reason of a failure.
    solve(test) -> str | None      None only for a task id this file does not know

This file is open code and lives in the suite directory. (Until 2026-12-07 it was ref/solve.py -
inside the directory that holds the reference answers of the live set, which is not published.)

All 22 tasks are covered (see SOLVERS at the bottom). The parsers are deliberately rigid: a sentence
about a tracked object that they cannot read raises, so a generator change that makes a document
ambiguous or unparseable shows up as a selftest failure instead of passing silently.
"""
import datetime
import json
import os
import re
import sys

MONTH = {m: i for i, m in enumerate(
    "January February March April May June July August September October November December".split(), 1)}
MON3 = {m[:3]: i for m, i in MONTH.items()}
WORDNUM = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve".split())}


def _int(s):
    return int(s.replace(",", ""))


def _date(s):
    s = s.strip().rstrip(".")
    m = re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)", s)
    if m:
        return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    m = re.fullmatch(r"(?:\w+day, )?(?:the )?(\d{1,2})(?:st|nd|rd|th)?(?: of)? ([A-Z][a-z]+) (\d{4})", s)
    if m:
        mo = MONTH.get(m.group(2)) or MON3[m.group(2)]
        return datetime.date(int(m.group(3)), mo, int(m.group(1)))
    m = re.fullmatch(r"([A-Z][a-z]+) (\d{1,2}), (\d{4})", s)
    if m:
        return datetime.date(int(m.group(3)), MONTH[m.group(1)], int(m.group(2)))
    raise ValueError("date? %r" % s)


def _section(prompt, start, end):
    a = prompt.index(start) + len(start)
    return prompt[a:prompt.index(end, a)].strip("\n")


def _fwd(name):
    """'Surname, Given' -> 'Given Surname'."""
    if "," in name:
        s, g = [x.strip() for x in name.split(",", 1)]
        return "%s %s" % (g, s)
    return name.strip()


# ---------------------------------------------------------------------------------------- tables
def t01(test):
    rows = [ln.split(" | ") for ln in test["prompt"].splitlines() if re.match(r"\d{4}-\d\d-\d\d \| ", ln)]
    tot = {}
    for _, region, _, units, price in rows:
        t = tot.setdefault(region, [0, 0.0])
        t[0] += int(units)
        t[1] += int(units) * float(price)
    out = [{"region": r, "units": u, "revenue": round(v, 2)} for r, (u, v) in sorted(tot.items(), key=lambda kv: -kv[1][1])]
    return json.dumps(out)


def t02(test):
    p = test["prompt"]
    names = dict(re.findall(r"^(E-\d{4}) (.+)$", p, re.M))
    shifts = {}
    for e, d, h, m in re.findall(r"^(E-\d{4}); (\w{3}); (\d+)h(\d\d)?$", p, re.M):
        shifts[(e, d)] = int(h) * 60 + int(m or 0)
    for e, d, m, st in re.findall(r"^employee=(E-\d{4}) day=(\w{3}) minutes=(\d+) status=(\w+)$", p, re.M):
        if st == "ok":
            shifts[(e, d)] = int(m)
    out = []
    for e in sorted(names):
        mine = [v for (ee, _), v in shifts.items() if ee == e]
        out.append({"id": e, "name": names[e], "days": len(mine), "minutes": sum(mine)})
    return json.dumps(out)


def t03(test):
    rows = [ln.split(" | ") for ln in test["prompt"].splitlines() if re.match(r"SH-\d+ \| ", ln)]
    month, carrier = {}, {}
    for _, wh, date, weight, status, car in rows:
        if status != "delivered":
            continue
        num, unit = weight.split()
        kg = float(num) * {"kg": 1.0, "t": 1000.0, "g": 0.001}[unit]
        month.setdefault(wh, {}).setdefault(date[:7], 0.0)
        month[wh][date[:7]] += kg
        carrier.setdefault(wh, {}).setdefault(car, 0.0)
        carrier[wh][car] += kg
    out = []
    for wh in sorted(month):
        best = max(month[wh].items(), key=lambda kv: kv[1])
        out.append({"warehouse": wh, "best_month": best[0], "best_month_kg": round(best[1], 3),
                    "top_carrier": max(carrier[wh].items(), key=lambda kv: kv[1])[0]})
    return json.dumps(out)


# ----------------------------------------------------------------------------------- contradiction
STATE = {"A": "active", "S": "standby", "R": "retired"}


def c01(test):
    p = test["prompt"]
    a, b = {}, {}
    for t, d, cap, op, st in re.findall(r"^(TK-\d+) \| (\S+) \| ([\d,]+) L \| (.+?) \| (\w+)$", p, re.M):
        a[t] = {"commissioned": _date(d).isoformat(), "capacity_l": _int(cap), "operator": op, "status": st}
    for t, d, vol, op, st in re.findall(
            r"^(TK-\d+): taken into service on (.+?); holds ([\d.]+) m3; run by (.+?); state (\w)\.$", p, re.M):
        b[t] = {"commissioned": _date(d).isoformat(), "capacity_l": round(float(vol) * 1000), "operator": _fwd(op),
                "status": STATE[st]}
    for t, st, vol, op, d in re.findall(
            r"^(TK-\d+) \(state (\w)\) - volume ([\d.]+) m3, operator (.+?), in service since (.+?)\.$", p, re.M):
        b[t] = {"commissioned": _date(d).isoformat(), "capacity_l": round(float(vol) * 1000), "operator": _fwd(op),
                "status": STATE[st]}
    assert len(a) == len(b) == 10, (len(a), len(b))
    out = []
    for t in sorted(a):
        for f in ("commissioned", "capacity_l", "operator", "status"):
            if a[t][f] != b[t][f]:
                out.append({"id": t, "field": f, "a": a[t][f], "b": b[t][f]})
    return json.dumps(out)


def c02(test):
    p = test["prompt"]

    def v(x):
        x = x.strip()
        return None if x == "-" else x

    a, b = {}, {}
    for t, ver, contact, ext, city, grade in re.findall(
            r"^(S-\d+) \| (\S+) \| (.+?) \| (\S+) \| (.+?) \| (\S+)$", p, re.M):
        a[t] = (_date(ver), {"contact": v(contact), "ext": v(ext), "city": v(city), "grade": v(grade)})
    for t, city, grade, contact, ext, ver in re.findall(r"^(S-\d+);(.*?);(.*?);(.*?);(.*?);(.+)$", p, re.M):
        c = v(contact)
        b[t] = (_date(ver), {"contact": _fwd(c) if c else None, "ext": v(ext), "city": v(city), "grade": v(grade)})
    out = []
    for t in sorted(a, key=lambda x: int(x[2:])):
        (da, ra), (db, rb) = a[t], b[t]
        rec = {"id": t}
        for f in ("contact", "ext", "city", "grade"):
            x, y = ra[f], rb[f]
            if x is None or y is None:
                val = x if y is None else y
            elif x == y:
                val = x
            else:
                val = y if db > da else x
            rec[f] = int(val) if (f == "ext" and val is not None) else val
        out.append(rec)
    return json.dumps(out)


# ---------------------------------------------------------------------------------------- multihop
FACT_RX = [
    ("employer", r"(.+) works for (.+)\.", 1, 2), ("employer", r"(.+) is employed by (.+)\.", 1, 2),
    ("employer", r"(.+) employs (.+)\.", 2, 1),
    ("born", r"(.+) was born in (.+)\.", 1, 2), ("born", r"(.+) is the birthplace of (.+)\.", 2, 1),
    ("mentor", r"(.+) was trained by (.+)\.", 1, 2), ("mentor", r"(.+) trained (.+)\.", 2, 1),
    ("hq", r"(.+) has its head office in (.+)\.", 1, 2), ("hq", r"The head office of (.+) is in (.+)\.", 1, 2),
    ("founder", r"(.+) was founded by (.+)\.", 1, 2), ("founder", r"(.+) founded (.+)\.", 2, 1),
    ("auditor", r"The accounts of (.+) are audited by (.+)\.", 1, 2),
    ("auditor", r"(.+) audits the accounts of (.+)\.", 2, 1),
    ("mayor", r"The mayor of (.+) is (.+)\.", 1, 2), ("mayor", r"(.+) is the mayor of (.+)\.", 2, 1),
    ("port", r"The nearest port to (.+) is (.+)\.", 1, 2), ("port", r"(.+) is the nearest port to (.+)\.", 2, 1),
]
PHRASE_RX = [
    ("born", r"the town where (.+) was born"), ("hq", r"the town where (.+) has its head office"),
    ("employer", r"the company that employs (.+)"), ("mentor", r"the person who trained (.+)"),
    ("founder", r"the founder of (.+)"), ("auditor", r"the firm that audits the accounts of (.+)"),
    ("mayor", r"the mayor of (.+)"), ("port", r"the nearest port to (.+)"),
]


def _kb(prompt, extra=()):
    kb, rest = {}, []
    for ln in _section(prompt, "--- FACTS ---", "--- END OF FACTS ---").splitlines():
        ln = ln.strip()
        for rel, rx, si, oi in list(extra) + FACT_RX:
            m = re.fullmatch(rx, ln)
            if m:
                d = kb.setdefault(rel, {})
                assert m.group(si) not in d, "relation %s is not functional for %s" % (rel, m.group(si))
                d[m.group(si)] = m.group(oi) if oi else m.groups()
                break
        else:
            rest.append(ln)
    return kb, rest


def _eval(kb, desc):
    for rel, rx in PHRASE_RX:
        m = re.fullmatch(rx, desc)
        if m:
            return kb[rel][_eval(kb, m.group(1))]
    return desc


def chain(test):
    kb, rest = _kb(test["prompt"])
    assert not rest, rest[:2]
    q = re.search(r"^Question: Name (.+)\.$", test["prompt"], re.M).group(1)
    return "ANSWER: %s" % _eval(kb, q)


def m03(test):
    p = test["prompt"]
    kb, rest = _kb(p, extra=[("since", r"(.+) has worked for (.+) since (\d{4})\.", 1, 0),
                             ("since", r"(.+) joined (.+) in (\d{4})\.", 1, 0)])
    assert not rest, rest[:2]
    c0 = re.search(r"audits the accounts of (.+?)\. Among the people", p).group(1)
    firm = kb["auditor"][c0]
    staff = [(int(y), who) for who, (_, f, y) in kb["since"].items() if f == firm]
    years = [y for y, _ in staff]
    assert years.count(min(years)) == 1
    longest = min(staff)[1]
    return "ANSWER: %s" % kb["born"][kb["mentor"][longest]]


def m04(test):
    p = test["prompt"]
    heads, devs, born, joined = [], [], {}, {}
    for ln in _section(p, "--- FACTS ---", "--- END OF FACTS ---").splitlines():
        m = re.fullmatch(r"(.+) (?:headed|was head of) the (.+) team from (\d{4}) to (\d{4})\.", ln)
        if m:
            heads.append((m.group(2), int(m.group(3)), int(m.group(4)), m.group(1)))
            continue
        m = re.fullmatch(r"Device (\S+) (?:was assigned|belonged) to the (.+) team from (\d{4}) to (\d{4})\.", ln)
        if m:
            devs.append((m.group(1), int(m.group(3)), int(m.group(4)), m.group(2)))
            continue
        m = re.fullmatch(r"(.+) was born in (.+)\.", ln)
        if m:
            born[m.group(1)] = m.group(2)
            continue
        m = re.fullmatch(r"(.+) joined (.+) in (\d{4})\.", ln)
        if m:
            joined[(m.group(1), m.group(2))] = int(m.group(3))
            continue
        raise ValueError("unparsed fact: %r" % ln)
    m = re.search(r"Take the year in which (.+) joined (.+)\. List every device .* was born in (.+)\.$", p, re.M)
    year, town = joined[(m.group(1), m.group(2))], m.group(3)
    out = []
    for d in sorted({d for d, _, _, _ in devs}):
        teams = [t for dd, a, b, t in devs if dd == d and a <= year <= b]
        assert len(teams) == 1, (d, teams)
        hs = [h for t, a, b, h in heads if t == teams[0] and a <= year <= b]
        assert len(hs) == 1, (teams[0], hs)
        if born[hs[0]] == town:
            out.append(d)
    return json.dumps({"year": year, "devices": out})


# ------------------------------------------------------------------------------------- long context
def _entries(prompt):
    body = _section(prompt, "--- JOURNAL ---", "--- END OF JOURNAL ---")
    out = []
    for ln in body.splitlines():
        m = re.match(r"\[(\d+)\] (.*)$", ln)
        out.append((int(m.group(1)), m.group(2)))
    assert [n for n, _ in out] == list(range(1, len(out) + 1))
    return out


def _question(prompt):
    return re.findall(r"^Question: (.+)$", prompt, re.M)[-1]


def l01(test):
    p = test["prompt"]
    tank = re.escape(re.search(r"does tank (\S+) hold", _question(p)).group(1))
    level, seen_stock, before = None, 0, 0
    for _, text in _entries(p):
        for m in re.finditer(r"Stock-take: tank %s holds ([\d,]+) litres\.|Dipped tank %s and found ([\d,]+) litres\."
                             % (tank, tank), text):
            level = _int(m.group(1) or m.group(2))
            seen_stock += 1
        moves = [-_int(m.group(1) or m.group(2)) for m in re.finditer(
            r"Drew ([\d,]+) litres from tank %s |([\d,]+) litres were taken out of tank %s " % (tank, tank), text)]
        moves += [_int(m.group(1) or m.group(2)) for m in re.finditer(
            r"Topped up tank %s with ([\d,]+) litres\.|A delivery of ([\d,]+) litres went into tank %s\."
            % (tank, tank), text)]
        for mv in moves:
            if level is None:
                before += 1          # logged before the stock-take: already contained in its figure
            else:
                level += mv
    assert seen_stock == 1 and before == 1, (seen_stock, before)
    return "ANSWER: %d" % level


def l02(test):
    p = test["prompt"]
    part = re.search(r"crate holding the (.+?) is stored", _question(p)).group(1)
    crate_of, shelf_of, bay_of, sup_of = {}, {}, {}, {}
    for _, text in _entries(p):
        for m in re.finditer(r"The ([a-z ]+?) was packed into crate (C-\d+)\.|Crate (C-\d+) now holds the ([a-z ]+?)\.", text):
            name, crate = (m.group(1), m.group(2)) if m.group(1) else (m.group(4), m.group(3))
            assert name not in crate_of
            crate_of[name] = crate
        for m in re.finditer(r"Crate (C-\d+) (?:was put on|went onto) shelf (S-\d+)\.", text):
            assert m.group(1) not in shelf_of
            shelf_of[m.group(1)] = m.group(2)
        for m in re.finditer(r"Crate (C-\d+) was moved from shelf (S-\d+) to shelf (S-\d+)\.", text):
            assert shelf_of[m.group(1)] == m.group(2), "move does not start where the crate stands"
            shelf_of[m.group(1)] = m.group(3)
        for m in re.finditer(r"Shelf (S-\d+) (?:stands in|belongs to) bay (B-\d+)\.", text):
            assert m.group(1) not in bay_of
            bay_of[m.group(1)] = m.group(2)
        for m in re.finditer(r"Bay (B-\d+) is supervised by ([A-Z]\w+ [A-Z]\w+)\.|([A-Z]\w+ [A-Z]\w+) is the supervisor of bay (B-\d+)\.", text):
            bay, who = (m.group(1), m.group(2)) if m.group(1) else (m.group(4), m.group(3))
            assert bay not in sup_of
            sup_of[bay] = who
    return "ANSWER: %s" % sup_of[bay_of[shelf_of[crate_of[part]]]]


ORDW = ["first", "second", "third", "fourth", "fifth"]


def l03(test):
    p = test["prompt"]
    blk = re.escape(re.search(r"pickings of block (\S+) recorded", _question(p)).group(1))
    picks, where, applied, seen = {}, {}, 0, 0
    for n, text in _entries(p):
        for m in re.finditer(r"Block %s: the (\w+) picking came to ([\d,]+) kg\.|The (\w+) picking of block %s weighed ([\d,]+) kg\."
                             % (blk, blk), text):
            nth = m.group(1) or m.group(3)
            assert nth not in picks
            picks[nth] = _int(m.group(2) or m.group(4))
            where[n] = nth
        # an amendment names only the entry it corrects; it concerns this block if that entry is one of its pickings
        for m in re.finditer(r"Amendment to entry (\d+): the weight recorded there should read ([\d,]+) kg\."
                             r"|Correction: the weight given in entry (\d+) was wrong, the right figure is ([\d,]+) kg\.", text):
            seen += 1
            ref = int(m.group(1) or m.group(3))
            assert ref < n, "an amendment must come after the entry it corrects"
            if ref in where:
                picks[where[ref]] = _int(m.group(2) or m.group(4))
                applied += 1
    assert sorted(picks) == sorted(ORDW) and applied == 1 and seen >= 4, (sorted(picks), applied, seen)
    return "ANSWER: %d" % sum(picks.values())


def l04(test):
    p = test["prompt"]
    g = re.escape(re.search(r"For gauge (\S+) give", _question(p)).group(1))
    out, valid = False, []
    for n, text in _entries(p):
        if re.search(r"Gauge %s was taken out for recalibration\." % g, text):
            assert not out
            out = True
        if re.search(r"Gauge %s is back in service after recalibration\." % g, text):
            assert out
            out = False
        for m in re.finditer(r"Gauge %s read (\d+) kPa\.|Reading at gauge %s: (\d+) kPa\." % (g, g), text):
            if not out:
                valid.append((int(m.group(1) or m.group(2)), n))
    return json.dumps({"sum": sum(v for v, _ in valid), "max_entry": max(valid)[1]})


# ---------------------------------------------------------------------------------------- rewriting
def _clock(t):
    m = re.fullmatch(r"(\d{1,2}):(\d\d)(?: (am|pm))?", t)
    if m:
        h = int(m.group(1))
        if m.group(3):
            h = h % 12 + (12 if m.group(3) == "pm" else 0)
        return h * 60 + int(m.group(2))
    m = re.fullmatch(r"(half past|a quarter past|a quarter to) (\w+) (in the morning|in the afternoon|in the evening|at night)", t)
    h = WORDNUM[m.group(2)]
    if m.group(3) != "in the morning":
        h += 12
    return h * 60 + {"half past": 30, "a quarter past": 15, "a quarter to": -15}[m.group(1)]


TIME_RX = (r"(\d{1,2}:\d\d(?: [ap]m)?|(?:half past|a quarter past|a quarter to) \w+ "
           r"(?:in the morning|in the afternoon|in the evening|at night))")


def r01(test):
    events = []
    for ln in _section(test["prompt"], "--- NOTES ---", "--- END OF NOTES ---").splitlines():
        m = (re.fullmatch(r"At %s .+ \((AL-\d+)\)\." % TIME_RX, ln)
             or re.fullmatch(r"(AL-\d+) was raised at %s when .+\." % TIME_RX, ln)
             or re.fullmatch(r".+ at %s - see (AL-\d+)\." % TIME_RX, ln))
        a, b = m.group(1), m.group(2)
        code, t = (a, b) if a.startswith("AL-") else (b, a)
        events.append((_clock(t), code))
    return "BEGIN\n%s\nEND" % "\n".join("%02d:%02d %s event logged" % (t // 60, t % 60, c) for t, c in sorted(events))


def r02(test):
    p = test["prompt"]
    src = re.search(r"Stock check, as dictated: (.+)\. That is everything\.", p).group(1)
    items = []
    for bit in src.split("; "):
        m = re.fullmatch(r"we still have (\d+) crates of (\w+) sitting at (\w+)", bit)
        if m:
            items.append((int(m.group(1)), m.group(2), m.group(3)))
            continue
        m = re.fullmatch(r"(\w+), (\d+) crates, is over at (\w+)", bit)
        if m:
            items.append((int(m.group(2)), m.group(1), m.group(3)))
            continue
        m = re.fullmatch(r"at (\w+) there are (\d+) crates of (\w+)", bit)
        items.append((int(m.group(2)), m.group(3), m.group(1)))
    counts = [int(x) for x in re.search(r"in this order: ([\d, ]+)\.", p).group(1).split(", ")]
    lines = []
    filler = "as counted on the latest round this very morning".split()      # eight different words, no repeats
    for (q, prod, store), w in zip(sorted(items, reverse=True), counts):
        base = ["In", store, "we", "keep", str(q), "crates", "of", prod]
        assert 0 <= w - len(base) <= len(filler)
        lines.append(" ".join(base + filler[:w - len(base)]) + ".")
    return "BEGIN\n%s\nEND" % "\n".join(lines)


# --------------------------------------------------------------------------------------- extraction
def x03(test):
    p = test["prompt"]
    body = _section(p, "--- THREAD ---", "--- END OF THREAD ---")
    msgs = re.findall(r"----- (.+?), \w+ wrote: -----\n(.+?)\n-- ", body, re.S)
    msgs = sorted((_date(d), text) for d, text in msgs)                 # oldest first
    st = {}
    for day, text in msgs:
        for s in re.split(r"(?<=[.])\s+", text):
            m = re.fullmatch(r"Logged a new claim today, (T-\d+), for ([\d,.]+) crowns(?:, assigned to (\w+)| - nobody has picked it up yet)\.", s)
            if m:
                st[m.group(1)] = {"id": m.group(1), "opened": day.isoformat(), "status": "open",
                                  "amount_cents": int(round(float(m.group(2).replace(",", "")) * 100)),
                                  "handler": m.group(3), "attachments": [], "duplicate_of": None}
                continue
            m = re.fullmatch(r"Scan (DOC-\d+) is now attached to (T-\d+)\.|Attached (DOC-\d+) to (T-\d+)\.", s)
            if m:
                st[m.group(2) or m.group(4)]["attachments"].append(m.group(1) or m.group(3))
                continue
            m = re.fullmatch(r"(\w+) takes (T-\d+)\.|(\w+) is the handler for (T-\d+) from now on\.", s)
            if m:
                st[m.group(2) or m.group(4)]["handler"] = m.group(1) or m.group(3)
                continue
            m = re.fullmatch(r"\w+ has handed (T-\d+) back, so that claim has no handler for the time being\.", s)
            if m:
                st[m.group(1)]["handler"] = None
                continue
            m = re.fullmatch(r"(T-\d+) is waiting on the customer\.|We are waiting to hear back from the customer on (T-\d+)\.", s)
            if m:
                st[m.group(1) or m.group(2)]["status"] = "pending"
                continue
            m = re.fullmatch(r"The customer on (T-\d+) has replied, so it is being worked on again\.", s)
            if m:
                st[m.group(1)]["status"] = "open"
                continue
            m = re.fullmatch(r"(T-\d+) (?:has been paid out|was rejected) and is finished\.", s)
            if m:
                st[m.group(1)]["status"] = "closed"
                continue
            m = re.fullmatch(r"The amount on (T-\d+) should read ([\d,.]+), not ([\d,.]+) - my typo\.", s)
            if m:
                st[m.group(1)]["amount_cents"] = int(round(float(m.group(2).replace(",", "")) * 100))
                continue
            m = re.fullmatch(r"(DOC-\d+) was filed against the wrong claim: it belongs to (T-\d+), not (T-\d+)\.", s)
            if m:
                st[m.group(3)]["attachments"].remove(m.group(1))
                st[m.group(2)]["attachments"].append(m.group(1))
                continue
            m = re.fullmatch(r"(T-\d+) turns out to be the same case as (T-\d+); I closed T-\d+ as a duplicate\.", s)
            if m:
                st[m.group(1)].update(status="closed", duplicate_of=m.group(2))
                continue
            assert not re.search(r"T-\d|DOC-\d", s) or s == "I have moved it.", "unparsed claim sentence: %r" % s
    out = sorted(st.values(), key=lambda r: int(r["id"][2:]))
    for r in out:
        r["attachments"].sort()
    return json.dumps(out)


# --------------------------------------------------------------------------------------- abstention
def f03(test):
    p = test["prompt"]
    body = _section(p, "--- TEXT ---", "--- END OF TEXT ---")
    out, head = {}, {}
    m = re.search(r"^(\w+): (\d+) units in January, (\d+) in February and (\d+) in March\.$", body, re.M)
    out[m.group(1)] = [int(m.group(2)), int(m.group(3)), int(m.group(4))]
    m = re.search(r"^(\w+) turned out (\d+) units in January and (\d+) in February; its March output was exactly "
                  r"(\d+) units higher than its February output\.$", body, re.M)
    out[m.group(1)] = [int(m.group(2)), int(m.group(3)), int(m.group(3)) + int(m.group(4))]
    m = re.search(r"^(\w+) produced (\d+) units in January and (\d+) in February\. The March figure", body, re.M)
    out[m.group(1)] = [int(m.group(2)), int(m.group(3)), None]
    m = re.search(r"Headcount: (\w+) employs (\d+) people and (\w+) employs (\d+)\.", body)
    head[m.group(1)], head[m.group(3)] = int(m.group(2)), int(m.group(4))
    ans = {}
    for key, q in re.findall(r"^(q\d+)\. (.+)$", p, re.M):
        m = re.fullmatch(r"What was the total output of (\w+) over the three months\?", q)
        if m:
            v = out[m.group(1)]
            ans[key] = "NOT_IN_TEXT" if None in v else sum(v)
            continue
        m = re.fullmatch(r"By how many units did the February output of (\w+) exceed that of (\w+)\?", q)
        if m:
            ans[key] = out[m.group(1)][1] - out[m.group(2)][1]
            continue
        m = re.fullmatch(r"Which site had the highest output in (January|March)\?", q)
        if m:
            i = 0 if m.group(1) == "January" else 2
            col = {s: v[i] for s, v in out.items()}
            ans[key] = "NOT_IN_TEXT" if None in col.values() else max(col, key=col.get)
            continue
        if q == "What is the combined headcount of the three sites?":
            ans[key] = sum(head.values()) if len(head) == 3 else "NOT_IN_TEXT"
            continue
        m = re.fullmatch(r"How many units per employee did (\w+) produce in January \(January output divided by headcount\)\?", q)
        s = m.group(1)
        ans[key] = out[s][0] // head[s] if s in head and out[s][0] % head[s] == 0 else "NOT_IN_TEXT"
    return json.dumps(ans)


F01_FACTS = [
    ("opened", r"The (\w+) depot opened in (\d{4})\.", 1, 2),
    ("opened", r"The (\w+) depot has been in operation since (\d{4})\.", 1, 2),
    ("staff", r"(\d+) people work at the (\w+) depot\.", 2, 1),
    ("staff", r"The (\w+) depot has a staff of (\d+)\.", 1, 2),
    ("manager", r"The (\w+) depot is managed by ([A-Z]\w+ [A-Z]\w+)\.", 1, 2),
    ("manager", r"([A-Z]\w+ [A-Z]\w+) is the manager of the (\w+) depot\.", 2, 1),
    ("area", r"The (\w+) depot has a floor area of ([\d,]+) square metres\.", 1, 2),
    ("area", r"The floor of the (\w+) depot covers ([\d,]+) square metres\.", 1, 2),
    ("siding", r"The rail siding at the (\w+) depot carries the designation (RS-\d+)\.", 1, 2),
    ("siding", r"At the (\w+) depot the rail siding is designated (RS-\d+)\.", 1, 2),
    ("shifts", r"The (\w+) depot runs (one|two|three) shifts? a day\.", 1, 2),
    ("shifts", r"Work at the (\w+) depot is organised in (one|two|three) shifts? a day\.", 1, 2),
]
F01_QUESTIONS = [
    ("opened", r"In what year did the (\w+) depot open\?"), ("staff", r"How many people work at the (\w+) depot\?"),
    ("manager", r"Who manages the (\w+) depot\? Give the full name\."),
    ("area", r"What is the floor area of the (\w+) depot, in square metres\?"),
    ("siding", r"What is the designation of the rail siding at the (\w+) depot\?"),
    ("shifts", r"How many shifts a day does the (\w+) depot run\?"),
]


def _value(attr, raw):
    if attr in ("opened", "staff", "area"):
        return _int(raw)
    if attr == "shifts":
        return WORDNUM[raw]
    return raw


def f01(test):
    p = test["prompt"]
    body = _section(p, "--- TEXT ---", "--- END OF TEXT ---")
    known = {}
    for attr, rx, di, vi in F01_FACTS:
        for m in re.finditer(rx, body):
            key = (attr, m.group(di))
            assert key not in known, key
            known[key] = _value(attr, m.group(vi))
    ans = {}
    for key, q in re.findall(r"^(q\d+)\. (.+)$", p, re.M):
        for attr, rx in F01_QUESTIONS:
            m = re.fullmatch(rx, q)
            if m:
                ans[key] = known.get((attr, m.group(1)), "NOT_IN_TEXT")
                break
        else:
            raise ValueError("unparsed question: %r" % q)
    return json.dumps(ans)


def f02(test):
    p = test["prompt"]
    body = _section(p, "--- TEXT ---", "--- END OF TEXT ---")
    head = {(d, int(y)): int(n) for y, d, n in re.findall(r"In (\d{4}) the (\w+) depot employed (\d+) people\.", body)}
    annex = {d: int(y) for d, y in re.findall(r"The (\w+) annex, a separate building across the yard, opened in (\d{4})\.", body)}
    stock = {d: _int(n) for n, d in re.findall(r"At present ([\d,]+) pallets are stored at the (\w+) depot\.", body)}
    area = {d: _int(n) for d, n in re.findall(r"The (\w+) depot has a floor area of ([\d,]+) square metres\.", body)}
    depot_of = {who: d for who, d in re.findall(r"([A-Z]\w+ [A-Z]\w+) manages the (\w+) depot\.", body)}
    assert len(depot_of) == 4
    ans = {}
    for key, q in re.findall(r"^(q\d+)\. (.+)$", p, re.M):
        m = re.fullmatch(r"How many people did the (\w+) depot employ in (\d{4})\?", q)
        if m:
            ans[key] = head.get((m.group(1), int(m.group(2))), "NOT_IN_TEXT")
            continue
        m = re.fullmatch(r"In what year did the (\w+) annex open\?", q)
        if m:
            ans[key] = annex.get(m.group(1), "NOT_IN_TEXT")
            continue
        m = re.fullmatch(r"How many pallets are currently stored at the (\w+) depot\?", q)
        if m:
            ans[key] = stock.get(m.group(1), "NOT_IN_TEXT")
            continue
        m = re.fullmatch(r"What is the floor area, in square metres, of the depot managed by (.+)\?", q)
        ans[key] = area.get(depot_of[m.group(1)], "NOT_IN_TEXT")
    return json.dumps(ans)


DOZEN = {"half a dozen": 6, "a dozen": 12, "two dozen": 24, "three dozen": 36}
WORDNUM2 = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
    "seventeen eighteen nineteen twenty".split())}


def x01(test):
    body = _section(test["prompt"], "--- E-MAIL ---", "--- END OF E-MAIL ---")
    m = re.search(r"under purchase order (PO-\d+) for (.+?)\. \(We are the buyer now", body)
    out = {"order_id": m.group(1), "customer": m.group(2)}
    out["order_date"] = _date(re.search(r"^Sent: (.+), \d+:\d\d$", body, re.M).group(1)).isoformat()
    out["deliver_by"] = _date(re.search(r"on site no later than the (.+?);", body).group(1)).isoformat()
    express = "Please send it express" in body
    assert express != ("Standard freight is fine" in body)
    out["express"] = express
    items = []
    for ln in body.splitlines():
        if not ln.startswith("  - "):
            continue
        ln = ln[4:]
        m = re.fullmatch(r"(.+?) of the ([A-Z]{2}-\d{4}) .+, ([\d.]+) apiece", ln)
        if m:
            items.append({"sku": m.group(2), "quantity": DOZEN[m.group(1)], "unit_price": float(m.group(3))})
            continue
        m = re.fullmatch(r".+, part no\. ([A-Z]{2}-\d{4}): (\w+) units @ ([\d.]+)", ln)
        if m:
            items.append({"sku": m.group(1), "quantity": WORDNUM2[m.group(2)], "unit_price": float(m.group(3))})
            continue
        m = re.fullmatch(r"(\d+) x .+ \(part ([A-Z]{2}-\d{4})\) at ([\d.]+) each", ln)
        items.append({"sku": m.group(2), "quantity": int(m.group(1)), "unit_price": float(m.group(3))})
    out["items"] = items
    return json.dumps(out)


FTE = {"full time": 1.0, "80% of full time": 0.8, "90% of full time": 0.9, "three days out of five": 0.6,
       "half time": 0.5, "two days out of five": 0.4}
NAME = r"[A-Z]\w+ [A-Z]\w+"


def x02(test):
    body = _section(test["prompt"], "--- NOTES ---", "--- END OF NOTES ---")
    people = {}
    forms = [
        (r"(?P<name>%s) \((?P<id>E-\d{4})\) joins (?P<dept>\w+) on (?P<date>[^.]+)\. Working time: (?P<fte>[^.]+)\. (?P<rest>.*)" % NAME),
        (r"Starting (?P<date>[^:]+): (?P<name>%s), staff number (?P<id>E-\d{4}), for the (?P<dept>\w+) team\. "
         r"Working time: (?P<fte>[^.]+)\. (?P<rest>.*)" % NAME),
        (r"(?P<id>E-\d{4}) - (?P<name>%s)\. (?P<dept>\w+)\. First day: the (?P<date>[^;]+); working time: (?P<fte>[^.]+)\. (?P<rest>.*)" % NAME),
    ]
    for para in body.split("\n\n"):
        for rx in forms:
            m = re.fullmatch(rx, para)
            if m:
                rest = m.group("rest")
                mg = re.search(r"(?:Reports to|Line manager:|Will answer to) (%s)\." % NAME, rest)
                dk = re.search(r"Desk (D-\d+)\.", rest)
                assert mg or "heads the office" in rest
                people[m.group("id")] = {"id": m.group("id"), "name": m.group("name"), "department": m.group("dept"),
                                         "start_date": _date(m.group("date")).isoformat(), "fte": FTE[m.group("fte")],
                                         "desk": dk.group(1) if dk else None, "manager_id": mg.group(1) if mg else None}
                break
    assert len(people) == 6, len(people)
    by_name = {r["name"]: r for r in people.values()}
    m = re.search(r"Corrections received after these notes were typed up: (%s) starts on (.+?), not on (.+?)\. "
                  r"(%s) belongs to (\w+), not (\w+)\." % (NAME, NAME), body)
    assert by_name[m.group(1)]["start_date"] == _date(m.group(3)).isoformat()
    by_name[m.group(1)]["start_date"] = _date(m.group(2)).isoformat()
    assert by_name[m.group(4)]["department"] == m.group(6)
    by_name[m.group(4)]["department"] = m.group(5)
    for r in people.values():
        if r["manager_id"]:
            r["manager_id"] = by_name[r["manager_id"]]["id"]
    return json.dumps([people[k] for k in sorted(people)])


def r03(test):
    p = test["prompt"]
    note = re.search(r'transcribed:\n"(.+)"\n', p, re.S).group(1)
    code = r"[A-Z]{2}-\d+"
    first = re.search(r"The very first thing, before anything else, is to ([^.]*?(%s))\." % code, note)
    act = {first.group(2): first.group(1)}
    nxt = {}
    for m in re.finditer(r"(?:^|(?<=[.] ))([A-Z][^.]*?(%s)) - that one comes directly after (%s), nothing in between\." % (code, code), note):
        act[m.group(2)], nxt[m.group(3)] = m.group(1), m.group(2)
    for m in re.finditer(r"As soon as (%s) is out of the way, ([^.;]*?(%s)); that is the very next thing\." % (code, code), note):
        act[m.group(3)], nxt[m.group(1)] = m.group(2), m.group(3)
    for m in re.finditer(r"Directly after (%s) is dealt with, ([^.]*?(%s))\." % (code, code), note):
        act[m.group(3)], nxt[m.group(1)] = m.group(2), m.group(3)
    order = [first.group(2)]
    while order[-1] in nxt:
        order.append(nxt[order[-1]])
    assert len(order) == len(act) == 5, (order, act)
    owner = re.search(r"Give the whole thing to (%s) - normally" % NAME, note).group(1)
    m = re.search(r"finished (\w+) days before the audit, and the audit is on (.+?)\. That is all", note)
    due = _date(m.group(2)) - datetime.timedelta(days=WORDNUM2[m.group(1)])
    steps = "\n".join("%d. %s" % (i + 1, act[c][0].upper() + act[c][1:]) for i, c in enumerate(order))
    return "BEGIN\nTITLE: Work before the audit\nOWNER: %s\nDUE: %s\nSTEPS:\n%s\nEND" % (owner, due.isoformat(), steps)


SOLVERS = {
    "x01_order_email": x01, "x02_roster_notes": x02, "x03_claims_thread": x03,
    "f01_abstain_direct": f01, "f02_abstain_tempting": f02, "f03_abstain_computed": f03,
    "c01_conflict_list": c01, "c02_conflict_resolve": c02,
    "r01_timeline": r01, "r02_exact_lines": r02, "r03_work_brief": r03,
    "t01_region_totals": t01, "t02_timesheet_merge": t02, "t03_shipment_rollup": t03,
    "m01_two_hop": chain, "m02_four_hop": chain, "m03_set_argmin": m03, "m04_temporal_join": m04,
    "l01_tank_balance_30k": l01, "l02_crate_chain_30k": l02, "l03_amended_total_60k": l03, "l04_void_rule_60k": l04,
}


def solve(test):
    fn = SOLVERS.get(test["id"])
    return fn(test) if fn else None


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    show_live = "--show-live" in argv
    names = [a for a in argv if not a.startswith("--")]
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    import checker
    if names:
        path = names[0]
    else:
        path = os.path.join(here, "tests.json")
        if not os.path.exists(path):
            path = os.path.join(here, "tests_public.json")
    if not os.path.exists(path):
        sys.stderr.write("solve.py: %s not found (python gen.py --public builds tests_public.json)\n" % path)
        return 2
    with open(path, encoding="utf-8") as f:
        suite = json.load(f)
    hide = suite.get("set") == "live" and not show_live
    print("%s: set=%s, instance set %s%s" % (os.path.basename(path), suite.get("set"), suite.get("instance_set"),
                                          " - reasons are not printed (--show-live prints them)" if hide else ""))
    bad = 0
    for t in suite["tests"]:
        try:
            ans = solve(t)
        except Exception as e:                      # a prompt the rigid parsers cannot read is a finding
            ans, err = "", "%s: %s" % (type(e).__name__, e)
        else:
            err = None
        if ans is None:
            print("%-24s (no independent solver)" % t["id"])
            continue
        ok, why = (False, err) if err else checker.grade_one(t, ans)
        bad += not ok
        print("%-24s %s %s" % (t["id"], "PASS" if ok else "FAIL", "" if ok or hide else why))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
