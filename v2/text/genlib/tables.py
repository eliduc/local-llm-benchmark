# -*- coding: utf-8 -*-
"""Table and record transformation (t01-t03): aggregate, merge, convert, rank - and deliver a JSON table."""
import datetime

from .common import Namer, ask_json, jdump, make

CAT = "table"


# ------------------------------------------------------------------------------------------ t01
def t01(rng):
    nm = Namer(rng)
    regions = [nm.place() for _ in range(3)]
    prods = [nm.word(5, 8) for _ in range(4)]
    price = {p: rng.randint(4, 48) + rng.choice((0.0, 0.25, 0.5, 0.75)) for p in prods}
    month = rng.randint(1, 12)
    while True:
        rows = sorted((datetime.date(2031, month, rng.randint(1, 27)), rng.choice(regions), rng.choice(prods),
                       rng.randint(2, 40)) for _ in range(12))

        def totals(rs, rev=lambda u, p: u * p):
            t = {r: [0, 0.0] for r in regions}
            for _, r, p, u in rs:
                t[r][0] += u
                t[r][1] += rev(u, price[p])
            return t

        tot = totals(rows)
        revs = sorted(v[1] for v in tot.values())
        by_rev = sorted(regions, key=lambda r: -tot[r][1])
        if (min(sum(1 for x in rows if x[1] == r) for r in regions) >= 2 and revs[0] > 0
                and all(b / a >= 1.05 for a, b in zip(revs, revs[1:])) and by_rev != sorted(regions)):
            break

    def table(t, order):
        return [{"region": r, "units": t[r][0], "revenue": round(t[r][1], 2)} for r in order]

    exp = table(tot, by_rev)
    doc = "date | region | product | units | unit_price\n" + "\n".join(
        "%s | %s | %s | %d | %.2f" % (d.isoformat(), r, p, u, price[p]) for d, r, p, u in rows)
    schema = {"kind": "list", "key": "region", "ordered": True, "item": {"kind": "object", "fields": {
        "region": {"kind": "string"}, "units": {"kind": "int"}, "revenue": {"kind": "number", "tol": 0.01}}}}
    prompt = (
        "The table lists sales. Work out, for each region, the total number of units sold and the total revenue "
        "(revenue of a row = units x unit_price).\n\n%s\n\n"
        "Output ONE JSON array with one object per region, sorted by revenue from highest to lowest. Each object has "
        "the keys \"region\", \"units\" and \"revenue\" (a revenue within 0.01 of the exact figure is accepted).\n\n%s"
        % (doc, ask_json("array")))
    t_prices = totals(rows, rev=lambda u, p: p)
    t_short = totals(rows[:-1])
    wrong = [
        ("sorts the regions alphabetically instead of by revenue", jdump(table(tot, sorted(regions)))),
        ("sorts by revenue from lowest to highest", jdump(table(tot, by_rev[::-1]))),
        ("adds up unit prices without multiplying by units",
         jdump(table(t_prices, sorted(regions, key=lambda r: -t_prices[r][1])))),
        ("loses the last row of the table", jdump(table(t_short, sorted(regions, key=lambda r: -t_short[r][1])))),
    ]
    return make("t01_region_totals", "Group, total and rank a sales table", CAT, 2, prompt, "json", jdump(exp), wrong,
                schema=schema, strict=False, expected=exp)


# ------------------------------------------------------------------------------------------ t02
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]


def _hm(m):
    return "%dh%02d" % divmod(m, 60) if m % 60 else "%dh" % (m // 60)


def t02(rng):
    nm = Namer(rng)
    ids = ["E-%04d" % v for v in sorted(rng.sample(range(1000, 9999), 5))]
    name = {e: nm.person() for e in ids}
    while True:
        s1, s2, void = {}, {}, []            # (emp, day) -> minutes ; void: (emp, day, minutes)
        free = []
        for e in ids:
            days = rng.sample(DAYS, rng.randint(3, 5))
            for d in DAYS:
                if d in days:
                    m = rng.randint(60, 108) * 5
                    where = rng.choices(("s1", "s2", "both"), weights=(4, 4, 3))[0]
                    if where in ("s1", "both"):
                        s1[(e, d)] = m
                    if where in ("s2", "both"):
                        s2[(e, d)] = m + (rng.choice((-45, -30, -15, 15, 30)) if where == "both" else 0)
                else:
                    free.append((e, d))
        both = [k for k in s1 if k in s2]
        only1 = [k for k in s1 if k not in s2]
        if len(both) >= 4 and len(only1) >= 4 and len(free) >= 2 \
                and sum(1 for k in both if s1[k] != s2[k]) >= 3 and any(s1[k] % 60 for k in only1):
            break
    k = rng.choice(only1)                                   # a cancelled entry on top of a Source-1 shift
    void.append((k[0], k[1], s1[k] + rng.choice((-60, 45, 75))))
    for e, d in rng.sample(free, 2):                        # cancelled entries for days not worked at all
        void.append((e, d, rng.randint(60, 108) * 5))

    def result(overlap="s2", count_void=False, s1_minutes=lambda m: m):
        tot = {e: {} for e in ids}
        for (e, d), m in s1.items():
            tot[e][d] = s1_minutes(m)
        for (e, d), m in s2.items():
            if (e, d) in s1:
                tot[e][d] = {"s2": m, "s1": tot[e][d], "sum": tot[e][d] + m}[overlap]
            else:
                tot[e][d] = m
        if count_void:
            for e, d, m in void:
                tot[e][d] = m
        return [{"id": e, "name": name[e], "days": len(tot[e]), "minutes": sum(tot[e].values())} for e in ids]

    exp = result()
    l1 = [("%s; %s; %s" % (e, d, _hm(m))) for (e, d), m in s1.items()]
    l2 = [("employee=%s day=%s minutes=%d status=ok" % (e, d, m)) for (e, d), m in s2.items()]
    l2 += ["employee=%s day=%s minutes=%d status=void" % v for v in void]
    rng.shuffle(l1)
    rng.shuffle(l2)
    doc = ("STAFF\n%s\n\nSOURCE 1 - paper timesheets (employee; day; time worked)\n%s\n\n"
           "SOURCE 2 - badge system export\n%s"
           % ("\n".join("%s %s" % (e, name[e]) for e in ids), "\n".join(l1), "\n".join(l2)))
    schema = {"kind": "list", "key": "id", "ordered": True, "item": {"kind": "object", "fields": {
        "id": {"kind": "code"}, "name": {"kind": "name"}, "days": {"kind": "int"}, "minutes": {"kind": "int"}}}}
    prompt = (
        "Two sources record the shifts worked in one week. A shift is one employee on one day. Combine them:\n"
        "  - Source 2 lines with status=void are cancelled entries: ignore them completely.\n"
        "  - If the same employee and day appear in Source 1 and in a non-void line of Source 2, that is ONE shift; "
        "use the minutes from Source 2.\n"
        "  - Otherwise a shift counts with the time given by the source that has it. \"7h30\" means 7 hours 30 "
        "minutes.\n\n%s\n\n"
        "Output ONE JSON array with one object per employee, sorted by \"id\" in ascending order. Each object has the "
        "keys \"id\", \"name\", \"days\" (number of days with a shift) and \"minutes\" "
        "(total minutes worked in the week).\n\n%s" % (doc, ask_json("array")))
    cands = [
        ("counts a shift twice when both sources have it", result(overlap="sum")),
        ("counts the cancelled (void) entries", result(count_void=True)),
        ("keeps the paper figure when both sources have the shift", result(overlap="s1")),
        ("reads 7h30 as 7.30 hours", result(s1_minutes=lambda m: int(round((m // 60 + (m % 60) / 100.0) * 60)))),
    ]
    wrong = [(label, jdump(v)) for label, v in cands if v != exp]
    return make("t02_timesheet_merge", "Merge two timesheet sources with override and void rules", CAT, 3, prompt,
                "json", jdump(exp), wrong, schema=schema, strict=False, expected=exp)


# ------------------------------------------------------------------------------------------ t03
def t03(rng):
    nm = Namer(rng)
    whs = sorted(nm.place() for _ in range(3))
    carriers = [nm.company() for _ in range(4)]
    m0 = rng.randint(2, 9)
    months = [m0, m0 + 1, m0 + 2]
    n = 36

    def compute(rows, use_status=True, convert=True, by_count=False):
        res = []
        for w in whs:
            mt, ct = {}, {}
            for r in rows:
                if r["wh"] != w or (use_status and r["status"] != "delivered"):
                    continue
                kg = r["kg"] if convert else r["shown"]
                mt[r["date"].month] = mt.get(r["date"].month, 0) + kg
                ct[r["carrier"]] = ct.get(r["carrier"], 0) + (1 if by_count else kg)
            ms = sorted(mt.items(), key=lambda kv: -kv[1])
            cs = sorted(ct.items(), key=lambda kv: -kv[1])
            res.append((w, ms, cs))
        return res

    def robust(res):
        for _, ms, cs in res:
            if len(ms) < 2 or len(cs) < 2 or ms[0][1] < 1.04 * ms[1][1] or cs[0][1] < 1.04 * cs[1][1]:
                return False
        return True

    def table(res, total=False):
        return [{"warehouse": w, "best_month": "2031-%02d" % ms[0][0],
                 "best_month_kg": round(sum(v for _, v in ms) if total else ms[0][1], 3),
                 "top_carrier": cs[0][0]} for w, ms, cs in res]

    while True:
        rows = []
        for sid in rng.sample(range(1000, 9999), n):
            kg = rng.randint(12, 240) * 10
            unit = rng.choice(("kg", "kg", "t", "g"))
            shown = {"kg": kg, "t": kg / 1000.0, "g": kg * 1000}[unit]
            rows.append({"id": "SH-%d" % sid, "wh": rng.choice(whs),
                         "date": datetime.date(2031, rng.choice(months), rng.randint(1, 27)),
                         "kg": kg, "shown": shown, "unit": unit,
                         "text": {"kg": "%d kg" % kg, "t": "%g t" % (kg / 1000.0), "g": "%d g" % (kg * 1000)}[unit],
                         "status": rng.choices(("delivered", "returned", "lost"), weights=(7, 2, 1))[0],
                         "carrier": rng.choice(carriers)})
        rows.sort(key=lambda r: (r["date"], r["id"]))
        good = compute(rows)
        if not robust(good):
            continue
        exp = table(good)
        nofilter = table(compute(rows, use_status=False))
        raw = table(compute(rows, convert=False))
        if (nofilter != exp and raw != exp and [e["best_month"] for e in nofilter] != [e["best_month"] for e in exp]
                and len({e["top_carrier"] for e in exp}) >= 2 and len({e["best_month"] for e in exp}) >= 2):
            break                              # no instance in which one carrier or one month answers every row
    doc = "shipment | warehouse | date | weight | status | carrier\n" + "\n".join(
        "%s | %s | %s | %s | %s | %s" % (r["id"], r["wh"], r["date"].isoformat(), r["text"], r["status"], r["carrier"])
        for r in rows)
    schema = {"kind": "list", "key": "warehouse", "ordered": True, "item": {"kind": "object", "fields": {
        "warehouse": {"kind": "string"}, "best_month": {"kind": "month"},
        "best_month_kg": {"kind": "number", "tol": 0.5}, "top_carrier": {"kind": "string"}}}}
    prompt = (
        "The table lists shipments. Weights are given in kilograms (kg), tonnes (t; 1 t = 1000 kg) or grams "
        "(g; 1000 g = 1 kg). Only shipments with status \"delivered\" count; ignore the others.\n\n"
        "For each warehouse work out:\n"
        "  - the calendar month in which the most weight was delivered, and that month's delivered weight in kg;\n"
        "  - the carrier that delivered the most weight for that warehouse over the whole table.\n\n%s\n\n"
        "Output ONE JSON array with one object per warehouse, sorted by warehouse name in alphabetical order. Each "
        "object has the keys \"warehouse\", \"best_month\" (year and month, for example 2031-04), \"best_month_kg\" "
        "(a weight within 0.5 kg of the exact figure is accepted) and \"top_carrier\" (the carrier's name).\n\n%s"
        % (doc, ask_json("array")))
    cands = [
        ("counts returned and lost shipments too", nofilter),
        ("adds the weight numbers without converting tonnes and grams", raw),
        ("picks the carrier with the most shipments instead of the most weight", table(compute(rows, by_count=True))),
        ("reports the warehouse's total over all months as the best month's weight", table(good, total=True)),
    ]
    wrong = [(label, jdump(v)) for label, v in cands if v != exp]
    return make("t03_shipment_rollup", "Filter, convert units, group twice and rank a shipment table", CAT, 5, prompt,
                "json", jdump(exp), wrong, schema=schema, strict=False, expected=exp)


BUILDERS = [t01, t02, t03]
