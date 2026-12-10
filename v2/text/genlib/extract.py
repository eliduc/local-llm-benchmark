# -*- coding: utf-8 -*-
"""Structured extraction into a strict JSON schema from messy generated documents (x01-x03)."""
import copy
import datetime

from .common import Namer, ask_json, fmt_date, jdump, make, num_word

CAT = "extraction"
PARTS = ["coupling sleeves", "valve tappets", "gasket kits", "hinge plates", "filter cartridges",
         "bearing races", "cable glands", "drive belts", "seal rings", "mounting brackets"]


# ------------------------------------------------------------------------------------------ x01
def x01(rng):
    nm = Namer(rng)
    buyer, old_acct = nm.company(), nm.company()
    to_given, sender, site = nm.given(), nm.person(), nm.place()
    po_n = rng.randint(41000, 89999)
    po, old_po = "PO-%d" % po_n, "PO-%d" % (po_n - rng.randint(150, 900))
    sent = datetime.date(2031, rng.randint(2, 10), rng.randint(3, 24))
    deliver = sent + datetime.timedelta(days=rng.randint(9, 25))
    prev = sent - datetime.timedelta(days=rng.randint(3, 9))
    express = rng.random() < 0.5
    forms = ["dozen", "word", "digit", "digit"]
    rng.shuffle(forms)
    items, lines, said = [], [], None
    for form, part in zip(forms, rng.sample(PARTS, 4)):
        sku = "%s-%04d" % (nm.letters(2), rng.randint(1000, 9999))
        price = rng.randint(3, 59) + rng.choice((0.0, 0.25, 0.5, 0.75))
        if form == "dozen":
            q = rng.choice((6, 12, 24, 36))
            qt = {6: "half a dozen", 12: "a dozen", 24: "two dozen", 36: "three dozen"}[q]
            lines.append("  - %s of the %s %s, %.2f apiece" % (qt, sku, part, price))
        elif form == "word":
            q = rng.choice((7, 8, 9, 11, 13, 15, 18))
            lines.append("  - %s, part no. %s: %s units @ %.2f" % (part, sku, num_word(q), price))
        else:
            q = rng.choice((10, 14, 16, 25, 30, 40, 45, 60))
            lines.append("  - %d x %s (part %s) at %.2f each" % (q, part, sku, price))
            if said is None:
                said = (part, q + rng.choice((-4, -2, 5, 10)), q)
        items.append({"sku": sku, "quantity": q, "unit_price": price})
    ship = ("Please send it express; we will carry the surcharge." if express else
            "Standard freight is fine - there is no need to pay for express.")
    doc = "\n".join([
        "From: %s <%s@%s.example>" % (sender, sender.split()[0].lower(), buyer.split()[0].lower()),
        "To: %s" % to_given,
        "Sent: %s, %d:%02d" % (fmt_date(sent, "wk"), rng.randint(7, 11), rng.randint(0, 59)),
        "Subject: RE: RE: parts for the %s site" % site,
        "",
        "Hi %s," % to_given,
        "",
        "thanks for the call earlier - sorry about the noise, the forklift was running the whole time. "
        "As agreed, please book the following under purchase order %s for %s. (We are the buyer now; the old "
        "%s account is closed, so please do not bill it. Our earlier order %s is finished business, nothing "
        "to change there.)" % (po, buyer, old_acct, old_po),
        "",
    ] + lines + [
        "",
        "On the phone I said %d of the %s - the list above has the right figure, %d." % (said[1], said[0], said[2]),
        "%s We need everything on site no later than the %s; the crane is booked for the day after." % (
            ship, fmt_date(deliver, "ord")),
        "Prices are from your list of %s, tax not included." % fmt_date(prev, "dmy"),
        "",
        "Best regards,",
        sender,
        "",
        "> On %s, %s wrote:" % (fmt_date(prev, "dmy"), to_given),
        "> I can hold the list prices until the end of the week. The minimum order on %s is 5 units." % items[0]["sku"],
    ])
    exp = {"order_id": po, "customer": buyer, "order_date": sent.isoformat(), "deliver_by": deliver.isoformat(),
           "express": express, "items": items}
    schema = {"kind": "object", "fields": {
        "order_id": {"kind": "code"}, "customer": {"kind": "string"}, "order_date": {"kind": "date"},
        "deliver_by": {"kind": "date"}, "express": {"kind": "bool"},
        "items": {"kind": "list", "key": "sku", "item": {"kind": "object", "fields": {
            "sku": {"kind": "code"}, "quantity": {"kind": "int"}, "unit_price": {"kind": "number", "tol": 0.005}}}}}}
    prompt = (
        "Below is an e-mail that places an order. Extract the order into ONE JSON object with exactly these keys:\n\n"
        '  "order_id"    string   the purchase-order number this e-mail asks to book, as written (like "PO-12345")\n'
        '  "customer"    string   full name of the organisation that is buying\n'
        '  "order_date"  string   the date this e-mail was sent, written YYYY-MM-DD\n'
        '  "deliver_by"  string   the latest delivery date, written YYYY-MM-DD\n'
        '  "express"     boolean  true if express shipping is requested, otherwise false\n'
        '  "items"       array    one object per ordered item, each with exactly the keys\n'
        '                         "sku" (string, the part number as written, like "AB-1234"),\n'
        '                         "quantity" (integer), "unit_price" (number)\n\n'
        "Use only what the e-mail says. Quantities and prices must be JSON numbers, not strings. Write the order "
        "number and the part numbers exactly as the e-mail writes them. No other keys.\n\n"
        "--- E-MAIL ---\n%s\n--- END OF E-MAIL ---\n\n%s" % (doc, ask_json("object")))

    def mut(f):
        e = copy.deepcopy(exp)
        f(e)
        return jdump(e)

    wordy = next(i for i, f in enumerate(forms) if f == "dozen")
    digit = next(i for i, it in enumerate(items) if it["quantity"] == said[2] and forms[i] == "digit")
    wrong = [
        ("books the old, closed purchase order", mut(lambda e: e.update(order_id=old_po))),
        ("leaves the dates as written instead of YYYY-MM-DD",
         mut(lambda e: e.update(order_date=fmt_date(sent, "dmy"), deliver_by=fmt_date(deliver, "dmy")))),
        ("quantity given as a string", mut(lambda e: e["items"][wordy].update(quantity=str(items[wordy]["quantity"])))),
        ("takes the quantity said on the phone, which the e-mail supersedes",
         mut(lambda e: e["items"][digit].update(quantity=said[1]))),
        ("uses the date of the quoted older message as the order date", mut(lambda e: e.update(order_date=prev.isoformat()))),
        ("bills the closed account", mut(lambda e: e.update(customer=old_acct))),
        ("adds a key the schema does not have", mut(lambda e: e.update(site=site))),
    ]
    return make("x01_order_email", "Order e-mail to JSON", CAT, 2, prompt, "json", jdump(exp), wrong,
                schema=schema, strict=True, expected=exp,
                evidence=[po, buyer] + [it["sku"] for it in items])


# ------------------------------------------------------------------------------------------ x02
DEPTS = ["Finance", "Logistics", "Quality", "Maintenance", "Planning"]
FTES = [(1.0, "full time"), (0.8, "80% of full time"), (0.6, "three days out of five"), (0.5, "half time"),
        (0.4, "two days out of five"), (0.9, "90% of full time")]


def x02(rng):
    nm = Namer(rng)
    site, compiler, agency = nm.place(), nm.person(), nm.person()
    n = 6
    ids = ["E-%04d" % v for v in rng.sample(range(1000, 9999), n)]
    people = []
    for i in range(n):
        mgr = None if i == 0 else (0 if i <= 2 else rng.choice((0, 1, 2)))
        fte, ftxt = FTES[0] if i == 0 else rng.choice(FTES)
        people.append({"id": ids[i], "name": nm.person(), "department": rng.choice(DEPTS),
                       "start": datetime.date(2031, rng.randint(1, 11), rng.randint(2, 27)),
                       "fte": fte, "ftxt": ftxt, "mgr": mgr})
    desk_modes = ["code", "code", "code", "code", "none", "silent"]
    rng.shuffle(desk_modes)
    for p, mode in zip(people, desk_modes):
        p["desk"] = "D-%d" % rng.randint(101, 499) if mode == "code" else None
        p["dtxt"] = {"code": " Desk %s." % p["desk"], "none": " No desk has been assigned yet.", "silent": ""}[mode]
    # two corrections: the body carries the OLD value, the closing paragraph the right one
    a, b = rng.sample(range(1, n), 2)
    old_start = people[a]["start"] + datetime.timedelta(days=rng.choice((-10, -7, 7, 10, 14)))
    old_dept = rng.choice([d for d in DEPTS if d != people[b]["department"]])
    order = list(range(n))
    while True:
        rng.shuffle(order)
        if [people[i]["id"] for i in order] != sorted(ids):
            break
    paras = []
    for k, i in enumerate(order):
        p = people[i]
        start = old_start if i == a else p["start"]
        dept = old_dept if i == b else p["department"]
        mgr = ("Reports to nobody on site - %s heads the office." % p["name"].split()[0] if p["mgr"] is None
               else rng.choice(("Reports to %s.", "Line manager: %s.", "Will answer to %s.")) % people[p["mgr"]]["name"])
        v = k % 3
        if v == 0:
            paras.append("%s (%s) joins %s on %s. Working time: %s. %s%s" % (
                p["name"], p["id"], dept, fmt_date(start, "dmy"), p["ftxt"], mgr, p["dtxt"]))
        elif v == 1:
            paras.append("Starting %s: %s, staff number %s, for the %s team. Working time: %s. %s%s" % (
                fmt_date(start, "mdy"), p["name"], p["id"], dept, p["ftxt"], mgr, p["dtxt"]))
        else:
            paras.append("%s - %s. %s. First day: the %s; working time: %s. %s%s" % (
                p["id"], p["name"], dept, fmt_date(start, "ord"), p["ftxt"], mgr, p["dtxt"]))
    paras.insert(rng.randint(2, 4), "%s from the temping agency covers reception until the new people have settled in; "
                 "agency staff are not on our payroll and do not go on the roster." % agency)
    doc = ("Onboarding notes - %s office (compiled by %s)\n\n" % (site, compiler) + "\n\n".join(paras) + "\n\n"
           "Corrections received after these notes were typed up: %s starts on %s, not on %s. %s belongs to %s, not %s."
           % (people[a]["name"], fmt_date(people[a]["start"], "dmy"), fmt_date(old_start, "dmy"),
              people[b]["name"], people[b]["department"], old_dept))

    def rec(p):
        return {"id": p["id"], "name": p["name"], "department": p["department"], "start_date": p["start"].isoformat(),
                "fte": p["fte"], "desk": p["desk"], "manager_id": None if p["mgr"] is None else people[p["mgr"]]["id"]}

    exp = sorted((rec(p) for p in people), key=lambda r: r["id"])
    schema = {"kind": "list", "key": "id", "ordered": True, "item": {"kind": "object", "fields": {
        "id": {"kind": "code"}, "name": {"kind": "name"}, "department": {"kind": "enum"},
        "start_date": {"kind": "date"}, "fte": {"kind": "number", "tol": 0.001},
        "desk": {"kind": "code"}, "manager_id": {"kind": "code"}}}}
    prompt = (
        "Below are onboarding notes. Build the staff roster as ONE JSON array with one object per member of staff, "
        "sorted by \"id\" in ascending order. Each object has exactly these keys:\n\n"
        '  "id"          string  staff number as written, e.g. "E-1234"\n'
        '  "name"        string  given name then surname\n'
        '  "department"  string  exactly one of: %s\n'
        '  "start_date"  string  first working day, written YYYY-MM-DD\n'
        '  "fte"         number  working time as a fraction of full time (full time = 1, half time = 0.5)\n'
        '  "desk"        string or null  the desk code as written; null if no desk is assigned or none is mentioned\n'
        '  "manager_id"  string or null  staff number of the person they report to, as written; null for the head of the office\n\n'
        "Apply every correction the notes contain. Use JSON null (not a string) where a value is null. No other keys.\n\n"
        "--- NOTES ---\n%s\n--- END OF NOTES ---\n\n%s" % (", ".join(DEPTS), doc, ask_json("array")))

    def mut(f):
        e = copy.deepcopy(exp)
        f(e)
        return jdump(e)

    def by(e, pid):
        return next(r for r in e if r["id"] == pid)

    someone = next(p for p in people if p["mgr"] is not None)
    nodesk = next(p for p in people if p["desk"] is None)
    wrong = [
        ("ignores the corrections paragraph", mut(lambda e: (
            by(e, people[a]["id"]).update(start_date=old_start.isoformat()),
            by(e, people[b]["id"]).update(department=old_dept)))),
        ("gives the manager's name instead of the staff number",
         mut(lambda e: by(e, someone["id"]).update(manager_id=people[someone["mgr"]]["name"]))),
        ("writes an empty string where the desk is null", mut(lambda e: by(e, nodesk["id"]).update(desk=""))),
        ("puts the agency temp on the roster", mut(lambda e: e.append(
            {"id": "E-0000", "name": agency, "department": "Planning", "start_date": exp[0]["start_date"],
             "fte": 1, "desk": None, "manager_id": None}))),
        ("keeps the order of the notes instead of sorting by id",
         jdump([rec(people[i]) for i in order])),
        ("fte written as a percentage", mut(lambda e: [r.update(fte=r["fte"] * 100) for r in e])),
    ]
    return make("x02_roster_notes", "Onboarding notes to roster", CAT, 3, prompt, "json", jdump(exp), wrong,
                schema=schema, strict=True, expected=exp, evidence=[p["id"] for p in people])


# ------------------------------------------------------------------------------------------ x03
CHATTER = ["The coffee machine on the third floor is broken again.", "Reminder: fire drill on Thursday.",
           "Parking permits are up for renewal, see the notice board.", "The scanner in room 4 jams on thick paper.",
           "Whoever borrowed the stapler from my desk, please return it.", "Canteen is closed on Friday afternoon."]


def _money(cents):
    return "{:,.2f}".format(cents / 100.0)


def x03(rng):
    nm = Namer(rng)
    agents = [nm.given() for _ in range(3)]
    X, Y, Z = agents
    tids = ["T-%d" % v for v in sorted(rng.sample(range(101, 990), 5))]
    rng.shuffle(tids)
    T1, T2, T3, T4, T5 = tids
    docs = ["DOC-%d" % v for v in rng.sample(range(100, 999), 6)]
    d1, d2, d3, d4, d5, d6 = docs
    amt = {t: rng.randint(120, 4900) * 100 + rng.choice((0, 25, 50, 75, 90)) for t in tids}
    month = rng.randint(2, 11)
    days = sorted(rng.sample(range(2, 27), 5))
    dates = [datetime.date(2031, month, d) for d in days]
    reopen = rng.random() < 0.6
    t4_unassign = rng.random() < 0.5
    t3_end = rng.choice(("rejected", "paid"))
    # Which claim plays which part differs from seed to seed, so a fresh instance set is not the old
    # story with new numbers: the claim whose amount is mistyped, the claim the late one duplicates,
    # and the claims between which a scan is re-filed.
    typo_t = rng.choice((T1, T2, T3))
    a3_typo = amt[typo_t] + rng.choice((-9000, 9000, 1800, -1800, 27000))
    dup_of = rng.choice((T1, T2, T3))
    mv_src = rng.choice((T1, T2, T3))
    mv_dst = rng.choice([t for t in (T1, T2, T3, T4) if t != mv_src])
    # the event script, in chronological order: (day index, kind, args)
    ev = [
        (0, "open", (T1, X)), (0, "open", (T2, None)), (0, "attach", (d1, T1)), (0, "open", (T3, Y)),
        (0, "attach", (d2, T3)),
        (1, "open", (T4, Z)), (1, "assign", (T2, Y)), (1, "pending", (T1,)), (1, "attach", (d3, T2)),
        (1, "attach", (d4, mv_src)),
        (2, "fix", (typo_t,)), (2, "paid", (T2,)), (2, "open", (T5, X)), (2, "move", (d4, mv_src, mv_dst)),
        (3, "dup", (T5, dup_of)), (3, "pending", (T4,)), (3, "assign", (T3, Z)),
        (4, t3_end, (T3,)), (4, "attach", (d5, T4)), (4, "attach", (d6, T1)),
    ]
    if reopen:
        ev.insert(15, (3, "reopen", (T1,)))
    if t4_unassign:
        ev.append((4, "unassign", (T4, Z)))
    state = {}
    shown_amt = dict(amt)
    shown_amt[typo_t] = a3_typo

    def apply(day, kind, a, st):
        if kind == "open":
            st[a[0]] = {"id": a[0], "opened": dates[day].isoformat(), "status": "open",
                        "amount_cents": shown_amt[a[0]], "handler": a[1], "attachments": [], "duplicate_of": None}
        elif kind == "attach":
            st[a[1]]["attachments"].append(a[0])
        elif kind == "assign":
            st[a[0]]["handler"] = a[1]
        elif kind == "unassign":
            st[a[0]]["handler"] = None
        elif kind == "pending":
            st[a[0]]["status"] = "pending"
        elif kind == "reopen":
            st[a[0]]["status"] = "open"
        elif kind in ("paid", "rejected"):
            st[a[0]]["status"] = "closed"
        elif kind == "fix":
            st[a[0]]["amount_cents"] = amt[a[0]]
        elif kind == "move":
            st[a[1]]["attachments"].remove(a[0])
            st[a[2]]["attachments"].append(a[0])
        elif kind == "dup":
            st[a[0]]["status"] = "closed"
            st[a[0]]["duplicate_of"] = a[1]

    for day, kind, a in ev:
        apply(day, kind, a, state)
    for t in state.values():
        t["attachments"].sort()
    exp = sorted(state.values(), key=lambda r: int(r["id"][2:]))

    def say(kind, a):
        r = rng.random() < 0.5
        if kind == "open":
            who = (", assigned to %s" % a[1]) if a[1] else " - nobody has picked it up yet"
            return "Logged a new claim today, %s, for %s crowns%s." % (a[0], _money(shown_amt[a[0]]), who)
        if kind == "attach":
            return ("Scan %s is now attached to %s." if r else "Attached %s to %s.") % a
        if kind == "assign":
            return ("%s takes %s." if r else "%s is the handler for %s from now on.") % (a[1], a[0])
        if kind == "unassign":
            return "%s has handed %s back, so that claim has no handler for the time being." % (a[1], a[0])
        if kind == "pending":
            return ("%s is waiting on the customer." if r else "We are waiting to hear back from the customer on %s.") % a
        if kind == "reopen":
            return "The customer on %s has replied, so it is being worked on again." % a
        if kind == "paid":
            return "%s has been paid out and is finished." % a
        if kind == "rejected":
            return "%s was rejected and is finished." % a
        if kind == "fix":
            return "The amount on %s should read %s, not %s - my typo." % (a[0], _money(amt[a[0]]), _money(a3_typo))
        if kind == "move":
            return "%s was filed against the wrong claim: it belongs to %s, not %s. I have moved it." % (a[0], a[2], a[1])
        if kind == "dup":
            return "%s turns out to be the same case as %s; I closed %s as a duplicate." % (a[0], a[1], a[0])
        raise ValueError(kind)

    senders = [rng.choice(agents) for _ in range(5)]
    chatter = rng.sample(CHATTER, 5)
    msgs = []
    for day in range(5):
        body = [say(k, a) for dd, k, a in ev if dd == day]
        body.insert(rng.randint(1, len(body)), chatter[day])
        msgs.append("----- %s, %s wrote: -----\n%s\n-- %s" % (fmt_date(dates[day], "wk"), senders[day],
                                                              " ".join(body), senders[day]))
    doc = "\n\n".join(reversed(msgs))
    schema = {"kind": "list", "key": "id", "ordered": True, "item": {"kind": "object", "fields": {
        "id": {"kind": "code"}, "opened": {"kind": "date"}, "status": {"kind": "enum"},
        "amount_cents": {"kind": "int"}, "handler": {"kind": "string"},
        "attachments": {"kind": "list", "ordered": True, "item": {"kind": "code"}},
        "duplicate_of": {"kind": "code"}}}}
    prompt = (
        "Below is a thread from a claims desk. As in most mail threads, the NEWEST message comes first and the "
        "oldest is at the bottom. Work out the state of every claim after the last message and output ONE JSON array "
        "with one object per claim, sorted by the number in \"id\" in ascending order. Each object has exactly these keys:\n\n"
        '  "id"            string   the claim number as written, e.g. "T-123"\n'
        '  "opened"        string   date of the message that logged the claim, written YYYY-MM-DD\n'
        '  "status"        string   exactly one of these three words:\n'
        '                           "open" (being worked on, including newly logged and reopened claims),\n'
        '                           "pending" (waiting on the customer) or\n'
        '                           "closed" (paid out, rejected, or closed as a duplicate)\n'
        '  "amount_cents"  integer  the claim amount in cents (1 crown = 100 cents)\n'
        '  "handler"       string or null   given name of the current handler; null if the claim has none\n'
        '  "attachments"   array of strings  codes of the scans currently attached, as written, in ascending order\n'
        '  "duplicate_of"  string or null   the claim number it duplicates, as written; null if it is not a duplicate\n\n'
        "Later messages override earlier ones. Use JSON null where a value is null. No other keys.\n\n"
        "--- THREAD ---\n%s\n--- END OF THREAD ---\n\n%s" % (doc, ask_json("array")))

    def mut(f):
        e = copy.deepcopy(exp)
        f(e)
        return jdump(e)

    def by(e, tid):
        return next(r for r in e if r["id"] == tid)

    def stale_move(e):
        by(e, mv_dst)["attachments"].remove(d4)
        by(e, mv_src)["attachments"] = sorted(by(e, mv_src)["attachments"] + [d4])

    wrong = [
        ("keeps the mistyped amount", mut(lambda e: by(e, typo_t).update(amount_cents=a3_typo))),
        ("leaves the re-filed scan on the wrong claim", mut(stale_move)),
        ("misses that a claim was closed as a duplicate", mut(lambda e: by(e, T5).update(status="open", duplicate_of=None))),
        ("amount in crowns instead of cents", mut(lambda e: [r.update(amount_cents=r["amount_cents"] / 100.0) for r in e])),
        ("reads the thread top-down, so the oldest status wins",
         mut(lambda e: by(e, T4).update(status="open", handler=Z))),
        ("writes the string \"null\" instead of JSON null",
         mut(lambda e: [r.update(duplicate_of="null") for r in e if r["duplicate_of"] is None])),
    ]
    return make("x03_claims_thread", "Newest-first claims thread to final state", CAT, 4, prompt, "json", jdump(exp),
                wrong, schema=schema, strict=True, expected=exp, evidence=tids + docs)


BUILDERS = [x01, x02, x03]
