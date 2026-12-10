# -*- coding: utf-8 -*-
"""Contradiction handling between two generated sources (c01-c02).

c01: find the cells on which the sources really disagree - they also differ in FORMAT everywhere
     (date spelling, litres vs cubic metres, name order, status codes), which is not a disagreement.
c02: reconcile the two sources into one table under a stated precedence rule."""
import copy
import datetime

from .common import Namer, ask_json, fmt_date, fmt_int, jdump, make

CAT = "contradiction"
STATUS = ["active", "standby", "retired"]


def _m3(litres):
    return ("%.3f" % (litres / 1000.0)).rstrip("0").rstrip(".")


def _rev(name):
    g, s = name.split()
    return "%s, %s" % (s, g)


# ------------------------------------------------------------------------------------------ c01
def c01(rng):
    nm = Namer(rng)
    site = nm.place()
    n = 10
    ids = ["TK-%d" % v for v in sorted(rng.sample(range(101, 989), n))]
    ops = [nm.person() for _ in range(5)]
    twin = "%s %s" % (nm.given(), ops[0].split()[1])          # same surname as ops[0], other given name
    A = {}
    for t in ids:
        A[t] = {"commissioned": datetime.date(rng.randint(2019, 2029), rng.randint(1, 12), rng.randint(1, 27)),
                "capacity_l": rng.randint(16, 190) * 50, "operator": rng.choice(ops), "status": rng.choice(STATUS)}
    B = copy.deepcopy(A)
    cells = []
    fields = ["commissioned", "capacity_l", "operator", "status", rng.choice(["commissioned", "capacity_l", "operator"])]
    tanks = rng.sample(ids, 5)
    a_with_op0 = [t for t in ids if A[t]["operator"] == ops[0]]
    for t, f in zip(tanks, fields):
        if f == "commissioned":
            d = A[t][f]
            B[t][f] = rng.choice((d + datetime.timedelta(days=1), d.replace(month=d.month % 12 + 1),
                                  d.replace(year=d.year + 1)))
        elif f == "capacity_l":
            B[t][f] = A[t][f] + rng.choice((-100, -50, 50, 100, 500))
        elif f == "operator":
            if A[t][f] == ops[0]:
                B[t][f] = twin
            else:
                B[t][f] = rng.choice([o for o in ops if o != A[t][f]])
        else:
            B[t][f] = rng.choice([s for s in STATUS if s != A[t][f]])
        cells.append((t, f))
    # make sure the same-surname trap is in play at least once when possible
    if a_with_op0 and not any(B[t]["operator"] == twin for t in ids):
        cand = [t for t in a_with_op0 if (t, "operator") not in cells and t not in tanks]
        if cand:
            t = cand[0]
            B[t]["operator"] = twin
            cells.append((t, "operator"))
    rows_a = ["id | commissioned | capacity | operator | status"]
    for t in ids:
        r = A[t]
        rows_a.append("%s | %s | %s L | %s | %s" % (t, r["commissioned"].isoformat(), fmt_int(r["capacity_l"]),
                                                   r["operator"], r["status"]))
    order_b = ids[:]
    rng.shuffle(order_b)
    rows_b = []
    for i, t in enumerate(order_b):
        r = B[t]
        date = fmt_date(r["commissioned"], ("dmy", "ord", "mdy")[i % 3])
        v = i % 2
        if v == 0:
            rows_b.append("%s: taken into service on %s; holds %s m3; run by %s; state %s." % (
                t, date, _m3(r["capacity_l"]), _rev(r["operator"]), r["status"][0].upper()))
        else:
            rows_b.append("%s (state %s) - volume %s m3, operator %s, in service since %s." % (
                t, r["status"][0].upper(), _m3(r["capacity_l"]), _rev(r["operator"]), date))
    doc = ("SOURCE A - asset register of the %s tank farm\n%s\n\n"
           "SOURCE B - inspector's notes (volumes in cubic metres, 1 m3 = 1,000 litres; operators as "
           "\"Surname, Given name\"; state codes: A = active, S = standby, R = retired)\n%s"
           % (site, "\n".join(rows_a), "\n".join(rows_b)))

    def norm(f, v):
        return v.isoformat() if f == "commissioned" else v

    exp = []
    for t, f in sorted(cells):
        e = {"id": t, "field": f, "a": norm(f, A[t][f]), "b": norm(f, B[t][f])}
        if f == "capacity_l":
            e["a_accept"], e["b_accept"] = [A[t][f] / 1000.0], [B[t][f] / 1000.0]
        if f == "status":
            e["a_accept"], e["b_accept"] = [A[t][f][0]], [B[t][f][0]]
        exp.append(e)
    prompt = (
        "Two sources describe the same ten storage tanks. They are written in different formats: dates are spelled "
        "differently, Source A gives capacities in litres and Source B in cubic metres, names are in a different "
        "order, and Source B uses state codes. A difference in format is NOT a disagreement.\n\n"
        "Find every cell on which the two sources really disagree, i.e. where they give different facts for the "
        "same tank and field. The fields are: commissioned, capacity_l, operator, status.\n\n"
        "%s\n\n"
        "Output ONE JSON array with one object per real disagreement, in any order. Each object has the keys\n"
        '  "id"     the tank id\n'
        '  "field"  one of "commissioned", "capacity_l", "operator", "status"\n'
        '  "a"      the value according to Source A\n'
        '  "b"      the value according to Source B\n'
        "Give each value in normalised form (a date as YYYY-MM-DD, a capacity as a number of litres, an operator as "
        "\"Given name Surname\", a status as active, standby or retired) or as its source writes it; both are "
        "accepted. If the sources agree on a cell, do not list it.\n\n%s"
        % (doc, ask_json("array")))

    def out(lst):
        return jdump([{k: e[k] for k in ("id", "field", "a", "b")} for e in lst])

    # plausible mistakes
    fmt_only = next(t for t in ids if (t, "capacity_l") not in cells)
    false_pos = exp + [{"id": fmt_only, "field": "capacity_l", "a": A[fmt_only]["capacity_l"],
                        "b": A[fmt_only]["capacity_l"] / 1000.0}]
    date_fp = next(t for t in ids if (t, "commissioned") not in cells)
    false_pos2 = exp + [{"id": date_fp, "field": "commissioned", "a": A[date_fp]["commissioned"].isoformat(),
                         "b": fmt_date(B[date_fp]["commissioned"], "dmy")}]
    swapped = copy.deepcopy(exp)
    swapped[0]["a"], swapped[0]["b"] = swapped[0]["b"], swapped[0]["a"]
    wrong = [
        ("reports a litres / cubic-metres format difference as a disagreement", out(false_pos)),
        ("reports a date-spelling difference as a disagreement", out(false_pos2)),
        ("misses one real disagreement", out(exp[:-1])),
        ("lists every tank's operator because the name order differs",
         out(exp + [{"id": t, "field": "operator", "a": A[t]["operator"], "b": _rev(B[t]["operator"])}
                    for t in ids if (t, "operator") not in cells])),
        ("swaps which source said what", out(swapped)),
    ]
    return make("c01_conflict_list", "Real disagreements between two differently formatted sources", CAT, 3, prompt,
                "conflicts", out(exp), wrong, expected=exp,
                field_kinds={"commissioned": "date", "capacity_l": "number", "operator": "name", "status": "enum"})


# ------------------------------------------------------------------------------------------ c02
FIELDS = ["contact", "ext", "city", "grade"]


def c02(rng):
    nm = Namer(rng)
    n = 8
    ids = ["S-%d" % v for v in sorted(rng.sample(range(201, 979), n))]
    cities = [nm.place() for _ in range(5)]
    people = [nm.person() for _ in range(12)]

    def val(f):
        if f == "contact":
            return rng.choice(people)
        if f == "ext":
            return rng.randint(201, 899)
        if f == "city":
            return rng.choice(cities)
        return rng.choice("ABCDE")

    def other(f, v):
        while True:
            w = val(f)
            if w != v:
                return w

    # which source's row is fresher, per record
    fresher = ["A", "A", "A", "B", "B", "B", "tie", "tie"]
    rng.shuffle(fresher)
    ver = {}
    for t, fr in zip(ids, fresher):
        base = datetime.date(2031, rng.randint(2, 10), rng.randint(3, 25))
        gap = datetime.timedelta(days=rng.randint(2, 40))
        ver[t] = {"A": (base + gap, base), "B": (base, base + gap), "tie": (base, base)}[fr]
    cells = [(t, f) for t in ids for f in FIELDS]
    rng.shuffle(cells)
    plan = {}
    # guarantee each kind of situation, then fill the rest with plain agreement
    need = [("conflict", "A"), ("conflict", "A"), ("conflict", "B"), ("conflict", "B"), ("conflict", "tie"),
            ("conflict", "tie"), ("onlyA", None), ("onlyA", None), ("onlyB", None), ("onlyB", None), ("none", None)]
    by_fresh = dict(zip(ids, fresher))
    for kind, fr in need:
        for c in cells:
            if c not in plan and (fr is None or by_fresh[c[0]] == fr):
                plan[c] = kind
                break
    A, B, R = {}, {}, {}
    for t in ids:
        A[t], B[t], R[t] = {}, {}, {}
        for f in FIELDS:
            kind = plan.get((t, f), "same")
            v = val(f)
            if kind == "same":
                A[t][f] = B[t][f] = R[t][f] = v
            elif kind == "conflict":
                A[t][f], B[t][f] = v, other(f, v)
                R[t][f] = B[t][f] if by_fresh[t] == "B" else A[t][f]
            elif kind == "onlyA":
                A[t][f], B[t][f], R[t][f] = v, None, v
            elif kind == "onlyB":
                A[t][f], B[t][f], R[t][f] = None, v, v
            else:
                A[t][f] = B[t][f] = R[t][f] = None

    def cell(v, rev=False):
        if v is None:
            return "-"
        return _rev(v) if rev and isinstance(v, str) and " " in v else str(v)

    rows_a = ["id | verified | contact | ext | city | grade"]
    for t in ids:
        rows_a.append("%s | %s | %s | %s | %s | %s" % (t, ver[t][0].isoformat(), cell(A[t]["contact"]),
                                                      cell(A[t]["ext"]), cell(A[t]["city"]), cell(A[t]["grade"])))
    order_b = ids[:]
    rng.shuffle(order_b)
    rows_b = ["id;city;grade;contact;ext;verified"]
    for t in order_b:
        rows_b.append("%s;%s;%s;%s;%s;%s" % (t, cell(B[t]["city"]), cell(B[t]["grade"]),
                                             cell(B[t]["contact"], True), cell(B[t]["ext"]), fmt_date(ver[t][1], "abbr")))
    doc = ("SOURCE A - purchasing database\n%s\n\nSOURCE B - export from the old supplier file (contacts as "
           "\"Surname, Given name\"; a dash means no value)\n%s" % ("\n".join(rows_a), "\n".join(rows_b)))
    exp = [dict(id=t, **R[t]) for t in ids]
    schema = {"kind": "list", "key": "id", "ordered": True, "item": {"kind": "object", "fields": {
        "id": {"kind": "code"}, "contact": {"kind": "name"}, "ext": {"kind": "int"}, "city": {"kind": "string"},
        "grade": {"kind": "enum"}}}}
    prompt = (
        "Two sources hold records about the same eight suppliers. Merge them into one table using these rules, "
        "applied to each field of each supplier separately:\n"
        "  1. If only one source has a value, use it.\n"
        "  2. If both sources have a value and the values agree, use it.\n"
        "  3. If the values disagree, use the value from the source whose row for that supplier has the later "
        "\"verified\" date.\n"
        "  4. If the values disagree and both rows were verified on the same date, use Source A's value.\n"
        "  5. If neither source has a value, the field is null.\n"
        "A dash means the source has no value. The same name written in a different order is the same value.\n\n"
        "%s\n\n"
        "Output ONE JSON array with one object per supplier, sorted by \"id\" in ascending order, each with the keys "
        "\"id\", \"contact\", \"ext\", \"city\", \"grade\". Give null for a field that has no value.\n\n%s"
        % (doc, ask_json("array")))

    def variant(pick):
        res = []
        for t in ids:
            r = {"id": t}
            for f in FIELDS:
                r[f] = pick(t, f)
            res.append(r)
        return res

    def always(src):
        def pick(t, f):
            a, b = A[t][f], B[t][f]
            if a is None or b is None:
                return a if b is None else b
            return a if src == "A" else b
        return pick

    def tie_b(t, f):
        a, b = A[t][f], B[t][f]
        if a is None or b is None:
            return a if b is None else b
        return a if by_fresh[t] == "A" else b

    def no_fill(t, f):
        return R[t][f] if A[t][f] is not None else None

    cands = [("always trusts Source A when the sources disagree", variant(always("A"))),
             ("always trusts Source B when the sources disagree", variant(always("B"))),
             ("on equal verified dates takes Source B instead of Source A", variant(tie_b)),
             ("leaves a field empty when Source A has no value, although Source B has one", variant(no_fill)),
             ("rows in the order of Source B instead of sorted by id", [dict(id=t, **R[t]) for t in order_b])]
    wrong = [(label, jdump(v)) for label, v in cands if v != exp]
    return make("c02_conflict_resolve", "Merge two sources under a precedence rule", CAT, 4, prompt, "json",
                jdump(exp), wrong, schema=schema, strict=False, expected=exp)


BUILDERS = [c01, c02]
