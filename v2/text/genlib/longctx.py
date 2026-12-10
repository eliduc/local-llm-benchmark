# -*- coding: utf-8 -*-
"""Real long context (l01-l04): a generated site journal of about 30,000 or 60,000 tokens
(characters / 3.6) in which SEVERAL scattered entries must be found and combined.

The needles look exactly like hundreds of other entries about other tanks / crates / blocks /
gauges, several of which carry look-alike codes, so nothing can be found by style and a single
missed or mixed-up entry gives a wrong answer. The filler is ordinary prose with few digits and
few invented names on purpose: it keeps the real token count close to (not above) the nominal
characters / 3.6, which matters because prompt + 16,000 output tokens must fit in 81,920.
"""
from .common import ASK_LINE, Namer, WEEKDAYS, ask_json, fmt_int, jdump, make

CAT = "longcontext"
CHARS_30K = 30000 * 36 // 10          # 108,000 characters
CHARS_60K = 60000 * 36 // 10          # 216,000 characters

ROLES = ["the night foreman", "the gate clerk", "the yard supervisor", "the day foreman", "the relief driver",
         "the stores clerk", "the apprentice", "the fitter", "the crane driver", "the cleaner",
         "the duty electrician", "the weighbridge clerk", "the shift lead", "the first-aider", "a contractor",
         "the checker", "the safety officer", "the dispatcher"]
FIRMS = ["the haulier", "the supplier", "the customer", "the agency", "the council", "the insurer",
         "the cleaning firm", "the scrap dealer"]
ITEMS = ["pallets of roof tiles", "drums of resin", "coils of copper wire", "sacks of cement", "crates of bolts",
         "bundles of steel rod", "boxes of light fittings", "reels of cable", "bags of fertiliser",
         "cartons of filters", "barrels of lubricant", "packs of insulation board", "rolls of roofing felt",
         "cases of paint"]
AREAS = ["the east yard", "the north gate", "loading bay two", "the cold store", "the mezzanine", "the weighbridge",
         "the paint shed", "the old rail spur", "the canteen corridor", "the tool crib", "the south fence",
         "the battery room", "the upper car park", "the packing hall"]
SMALL = ["two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "a dozen", "twenty", "thirty"]
FILL = [
    "{who} signed for {num} {item} from {firm}.",
    "The night round was quiet; {who} checked the lock at {area}.",
    "{firm} rang to move their collection to {day}.",
    "A split bag was found near {area} and {who} swept it up.",
    "{who} swapped shifts with {who2} for {day}.",
    "Rain got into {area} again, so {who} put down mats.",
    "The forklift at {area} needs a new battery; {firm} will bring one on {day}.",
    "{num} {item} left on the afternoon lorry.",
    "The count at {area} came to {num} {item}, as expected.",
    "{who} showed two newcomers how to use the hand scanners.",
    "{firm} sent the wrong paperwork and {who} sent it back.",
    "The lights over {area} flickered until {who} changed the starter.",
    "{who} reported a loose handrail near {area}.",
    "A driver waited an hour because the gate pass was missing.",
    "{who} found the missing trolley behind {area}.",
    "The morning delivery was short by {num} {item}; {firm} has been told.",
    "{who} cleared the drain beside {area} before the rain came.",
    "Nothing to report from {area}.",
    "{who} asked for the heater in {area} to be looked at.",
    "The weekly safety walk was led by {who}; there were no findings.",
    "{firm} collected {num} {item} and left the empty pallets behind.",
    "{who} put new labels on the racks along {area}.",
    "The scale was checked by {who} and found true.",
    "{who} stayed late to finish the paperwork for {firm}.",
    "A visitor was shown round by {who}.",
    "The roller door at {area} stuck halfway and was freed by {who}.",
    "{who} noted that the first-aid box at {area} needs restocking.",
    "{num} {item} were moved from {area} to {area2} to make room.",
    "{firm} confirmed the order for {day}.",
    "The canteen ran out of bread before noon.",
    "{who} and {who2} repainted the floor markings at {area}.",
    "A pigeon got into {area}; {who} let it out through the top window.",
    "The post arrived late again.",
    "{who} tested the alarm at {area}; it works.",
    "Two empty pallets were returned to {firm}.",
    "{who} tidied the key cabinet and threw out the dead batteries.",
    "The wind blew a sheet of cladding loose at {area}; {who} tied it down.",
    "{who} wrote up the near miss with the reversing lorry.",
    "The stock sheets for {day} were filed by {who}.",
    "{firm} asked for a copy of the delivery note, which {who} sent.",
    "The floor at {area} was swept and the bins were emptied.",
    "{who} could not find the spare keys for {area}.",
    "A pallet truck with a flat wheel was parked at {area} for repair.",
    "{who} took the meter readings a day early.",
]


class Journal:
    """Filler prose plus the machinery that lays needles and distractors out among it."""

    def __init__(self, rng, nm):
        self.rng = rng
        self.people = [nm.person() for _ in range(10)]
        self.firms = [nm.company() for _ in range(6)]

    def sentence(self):
        r = self.rng

        def who():
            return r.choice(self.people) if r.random() < 0.15 else r.choice(ROLES)

        a1, a2 = r.sample(AREAS, 2)
        w1 = who()
        w2 = who()
        while w2 == w1:
            w2 = who()
        s = r.choice(FILL).format(
            who=w1, who2=w2, firm=r.choice(self.firms) if r.random() < 0.2 else r.choice(FIRMS),
            item=r.choice(ITEMS), area=a1, area2=a2, num=r.choice(SMALL), day=r.choice(WEEKDAYS))
        return s[0].upper() + s[1:]

    def filler_entry(self):
        return " ".join(self.sentence() for _ in range(self.rng.randint(3, 5)))

    def special_entry(self, statement):
        r = self.rng
        before = [self.sentence() for _ in range(r.randint(0, 2))]
        after = [self.sentence() for _ in range(r.randint(0, 2))]
        return " ".join(before + [statement] + after)

    def build(self, specials, target_chars):
        """specials: [(position 0..1, key, statement)]; a statement may contain '{ref:KEY}', which becomes
        the entry number of the special with that key. Returns (journal text, {key: entry number})."""
        sp = sorted(specials, key=lambda x: x[0])
        sp_entries = [self.special_entry(s) for _, _, s in sp]
        room = target_chars - sum(len(e) + 7 for e in sp_entries)
        fill, tot = [], 0
        while True:
            e = self.filler_entry()
            if tot + len(e) + 7 > room:
                break
            fill.append(e)
            tot += len(e) + 7
        n = len(fill)
        at = {}
        for (pos, key, _), e in zip(sp, sp_entries):
            at.setdefault(min(n, max(0, int(pos * n))), []).append((key, e))
        entries, number = [], {}
        for i in range(n + 1):
            for key, e in at.get(i, []):
                entries.append(e)
                number[key] = len(entries)
            if i < n:
                entries.append(fill[i])
        text = "\n".join("[%d] %s" % (i + 1, e) for i, e in enumerate(entries))
        for key, num in number.items():
            text = text.replace("{ref:%s}" % key, str(num))
        assert "{ref:" not in text
        return text, number, len(entries)


def _spread(rng, k, lo, hi):
    """k positions, one in each of k equal slices of [lo, hi] - needles spread over the whole document."""
    w = (hi - lo) / k
    return [lo + w * i + rng.uniform(0.15, 0.85) * w for i in range(k)]


def _codes(rng, letters="BDFGHKMNPRTVW"):
    """A target code such as V-31 and four look-alikes: digits swapped, other letter, extra digit, near number."""
    a, b = rng.sample("123456789", 2)
    L, L2 = rng.sample(letters, 2)
    target = "%s-%s%s" % (L, a, b)
    c = rng.choice([d for d in "123456789" if d not in (a, b)])
    looks = ["%s-%s%s" % (L, b, a), "%s-%s%s" % (L2, a, b), "%s-%s%s%s" % (L, a, b, c), "%s-%s%s" % (L, a, c)]
    others = set()
    while len(others) < 9:
        x = "%s-%s%s" % (rng.choice(letters), rng.choice("123456789"), rng.choice("0123456789"))
        if x != target and x not in looks:
            others.add(x)
    return target, looks, sorted(others)


def _wrap(site, n_entries, journal, question, form):
    return ("Below is the daily journal of the %s depot: %d entries, numbered in square brackets, oldest first. "
            "Read all of it, then answer the question. The question is stated before and after the journal.\n\n"
            "Question: %s\n\n--- JOURNAL ---\n%s\n--- END OF JOURNAL ---\n\nQuestion: %s\n\n%s"
            % (site, n_entries, question, journal, question, form))


# ------------------------------------------------------------------------------------------ l01
USES = ["for the boiler house", "for the wash bay", "for the generator", "for the paint line",
        "for the yard sweeper", "for the test rig"]


def l01(rng, target_chars=CHARS_30K):
    nm = Namer(rng)
    J, site = Journal(rng, nm), nm.place()
    target, looks, others = _codes(rng)
    specials, script = [], {}
    def movement(tank, kind, amt):
        if kind == "draw":
            return rng.choice(["Drew %s litres from tank %s %s." % (fmt_int(amt), tank, rng.choice(USES)),
                               "%s litres were taken out of tank %s %s." % (fmt_int(amt), tank, rng.choice(USES))])
        return rng.choice(["Topped up tank %s with %s litres." % (tank, fmt_int(amt)),
                           "A delivery of %s litres went into tank %s." % (fmt_int(amt), tank)])

    for tank in [target] + looks + others:
        is_t = tank == target
        level = start = rng.randint(30, 90) * 100
        p0 = rng.uniform(0.10, 0.18) if is_t else rng.uniform(0.05, 0.3)
        k = 3 if is_t else rng.randint(2, 4)
        pos = _spread(rng, k, 0.24, 0.97) if is_t else sorted(rng.uniform(p0 + 0.03, 0.98) for _ in range(k))
        # A movement logged BEFORE the stock-take is already contained in the stock-take figure and must
        # not be applied again: the target tank always has one, so do about half of the other tanks.
        early = None
        if is_t or rng.random() < 0.5:
            early = (rng.choice(("draw", "add")), rng.randint(6, 30) * 50)
            specials.append((rng.uniform(0.01, p0 - 0.03), None, movement(tank, *early)))
        specials.append((p0, None, rng.choice(["Stock-take: tank %s holds %s litres.",
                                               "Dipped tank %s and found %s litres."]) % (tank, fmt_int(start))))
        ops = []
        kinds = rng.sample(["draw", "add", "draw"], 3) if is_t else [rng.choice(("draw", "add")) for _ in range(k)]
        for p, kind in zip(pos, kinds):
            if kind == "draw" and level < 600 and not is_t:
                kind = "add"                                  # never draw a tank below empty
            if kind == "draw":
                amt = rng.randint(4, min(28, (level - 200) // 50)) * 50
                level -= amt
            else:
                amt = rng.randint(6, 36) * 50
                level += amt
            ops.append((kind, amt))
            specials.append((p, None, movement(tank, kind, amt)))
        script[tank] = (start, ops, level, early)
    journal, _, n_entries = J.build(specials, target_chars)
    start, ops, final, early = script[target]
    question = ("How many litres does tank %s hold after the last entry of the journal? A stock-take states the "
                "level at that moment, so anything logged for the tank before its stock-take is already contained "
                "in that figure; every later draw from that tank or top-up of it changes the level." % target)
    form = "Give the number of litres in digits.\n" + ASK_LINE
    last_kind, last_amt = ops[-1]
    twin_kind, twin_amt = script[looks[0]][1][0]
    cands = [("misses the last movement of the tank", final + (last_amt if last_kind == "draw" else -last_amt)),
             ("also applies the movement logged before the stock-take",
              final + (-early[1] if early[0] == "draw" else early[1])),
             ("reports the stock-take figure and ignores the movements", start),
             ("also applies a movement of the look-alike tank %s" % looks[0],
              final + (-twin_amt if twin_kind == "draw" else twin_amt)),
             ("adds every figure instead of subtracting the draws", start + sum(a for _, a in ops))]
    wrong = [(label, "ANSWER: %d" % v) for label, v in cands if v != final]
    wrong.append(("gives a range instead of a figure", "ANSWER: between %d and %d" % (final - 50, final + 50)))
    return make("l01_tank_balance_30k", "30k-token journal: running balance from a stock-take and what follows it", CAT, 3,
                _wrap(site, n_entries, journal, question, form), "line", "ANSWER: %d" % final, wrong,
                answer={"kind": "int", "value": final})


# ------------------------------------------------------------------------------------------ l02
ADJ = ["spare", "replacement", "refurbished", "backup", "prototype", "loaned", "reconditioned", "surplus"]
NOUN = ["rotor", "gearbox", "controller", "impeller", "manifold", "actuator", "condenser", "spindle",
        "coupling", "regulator"]


def l02(rng, target_chars=CHARS_30K):
    nm = Namer(rng)
    J, site = Journal(rng, nm), nm.place()
    n_parts = 26
    while True:
        combos = [(a, b) for a in ADJ for b in NOUN]
        rng.shuffle(combos)
        tp = combos[0]
        same_noun = next(c for c in combos[1:] if c[1] == tp[1])
        same_adj = next(c for c in combos[1:] if c[0] == tp[0])
        parts = [tp, same_noun, same_adj] + [c for c in combos[1:] if c not in (same_noun, same_adj)][:n_parts - 3]
        nums = rng.sample(range(1000, 9999), n_parts)
        s = str(nums[0])
        nums[1] = int(s[0] + s[1] + s[3] + s[2])                 # look-alike crate: last two digits swapped
        if len(set(nums)) < n_parts or s[2] == s[3]:
            continue
        crates = ["C-%d" % v for v in nums]
        shelves = ["S-%d" % v for v in rng.sample(range(11, 99), 24)]
        bays = ["B-%d" % v for v in rng.sample(range(2, 40), 8)]
        bay_of = {sh: bays[i % 8] for i, sh in enumerate(shelves)}
        sup_of = {b: nm.person() for b in bays}
        route = {}
        for i, c in enumerate(crates):
            hops = 3 if i == 0 else rng.choice((1, 1, 2, 3))
            route[c] = rng.sample(shelves, hops)
        tb = [bay_of[x] for x in route[crates[0]]]
        if len(set(tb)) == 3 and bay_of[route[crates[1]][-1]] not in tb and bay_of[route[crates[2]][-1]] not in tb:
            break
    specials = []
    for sh in shelves:
        specials.append((rng.uniform(0.01, 0.99), None,
                         rng.choice(["Shelf %s stands in bay %s.", "Shelf %s belongs to bay %s."]) % (sh, bay_of[sh])))
    for b in bays:
        specials.append((rng.uniform(0.01, 0.99), None,
                         rng.choice(["Bay %s is supervised by %s." % (b, sup_of[b]),
                                     "%s is the supervisor of bay %s." % (sup_of[b], b)])))
    for i, (c, part) in enumerate(zip(crates, parts)):
        r = route[c]
        if i == 0:
            pos = _spread(rng, 4, 0.04, 0.95)
        else:
            p = rng.uniform(0.02, 0.6)
            pos = [p]
            for _ in r:
                pos.append(min(0.99, pos[-1] + rng.uniform(0.02, 0.12)))
        pname = "%s %s" % part
        specials.append((pos[0], None, rng.choice(["The %s was packed into crate %s." % (pname, c),
                                                  "Crate %s now holds the %s." % (c, pname)])))
        specials.append((pos[1], None, rng.choice(["Crate %s was put on shelf %s.", "Crate %s went onto shelf %s."])
                         % (c, r[0])))
        for j in range(1, len(r)):
            specials.append((pos[j + 1], None, "Crate %s was moved from shelf %s to shelf %s." % (c, r[j - 1], r[j])))
    journal, _, n_entries = J.build(specials, target_chars)
    tname = "%s %s" % tp
    tr = route[crates[0]]
    ans = sup_of[bay_of[tr[-1]]]
    question = ("At the end of the journal, who supervises the bay in which the crate holding the %s is stored? "
                "A crate is stored on the shelf it was last put on or moved to." % tname)
    form = "Give the supervisor's full name.\n" + ASK_LINE
    cands = [("stops at the shelf the crate was first put on", sup_of[bay_of[tr[0]]]),
             ("misses the crate's last move", sup_of[bay_of[tr[1]]]),
             ("follows the %s %s instead" % same_noun, sup_of[bay_of[route[crates[1]][-1]]]),
             ("follows the look-alike part %s %s" % same_adj, sup_of[bay_of[route[crates[2]][-1]]])]
    wrong = [(label, "ANSWER: %s" % v) for label, v in cands if v != ans]
    wrong.append(("answers with the bay instead of its supervisor", "ANSWER: %s" % bay_of[tr[-1]]))
    return make("l02_crate_chain_30k", "30k-token journal: follow a five-link chain with two moves", CAT, 4,
                _wrap(site, n_entries, journal, question, form), "line", "ANSWER: %s" % ans, wrong,
                answer={"kind": "name", "value": ans,
                        "candidates": [sup_of[b] for b in bays] + J.people + J.firms})


# ------------------------------------------------------------------------------------------ l03
ORD = ["first", "second", "third", "fourth", "fifth"]


def l03(rng, target_chars=CHARS_60K):
    nm = Namer(rng)
    J, site = Journal(rng, nm), nm.place()
    target, looks, others = _codes(rng)
    specials, picks = [], {}
    amended = {target: rng.randrange(0, 3), looks[0]: 1, looks[1]: rng.randrange(0, 3), others[0]: 0, others[1]: 2,
               others[2]: 1}
    for blk in [target] + looks + others:
        is_t = blk == target
        k = 5 if is_t else rng.randint(3, 5)
        pos = _spread(rng, k, 0.03, 0.9) if is_t else sorted(rng.uniform(0.02, 0.93) for _ in range(k))
        w = [rng.randint(64, 238) * 10 for _ in range(k)]
        picks[blk] = list(w)
        for j in range(k):
            specials.append((pos[j], "%s:%d" % (blk, j), rng.choice(
                ["Block %s: the %s picking came to %s kg." % (blk, ORD[j], fmt_int(w[j])),
                 "The %s picking of block %s weighed %s kg." % (ORD[j], blk, fmt_int(w[j]))])))
        if blk in amended:
            j = amended[blk]
            new = w[j] + rng.choice((-360, -180, -90, 90, 270, 450))
            p = min(0.985, pos[j] + rng.uniform(0.2, 0.35)) if is_t else min(0.99, pos[j] + rng.uniform(0.03, 0.3))
            # The amendment names only the entry it corrects - not the block, not the old figure - so it
            # can be tied to the block in question through the entry number alone.
            specials.append((p, None, rng.choice(
                ["Amendment to entry {ref:%s:%d}: the weight recorded there should read %s kg.",
                 "Correction: the weight given in entry {ref:%s:%d} was wrong, the right figure is %s kg."])
                % (blk, j, fmt_int(new))))
            picks[blk] = (list(w), j, new)
    journal, _, n_entries = J.build(specials, target_chars)
    w, j, new = picks[target]
    total = sum(w) - w[j] + new
    question = ("What is the total weight, in kg, of all pickings of block %s recorded in the journal? Where an "
                "entry was later amended, the amended figure counts." % target)
    form = "Give the total in digits.\n" + ASK_LINE
    lw = picks[looks[0]][0]
    cands = [("adds the original figure and ignores the amendment", sum(w)),
             ("counts both the original and the amended figure", sum(w) + new),
             ("misses the fifth picking", total - w[4]),
             ("adds a picking of the look-alike block %s" % looks[0], total + lw[0]),
             ("uses the look-alike block's amendment", total - w[1] + picks[looks[0]][2])]
    wrong = [(label, "ANSWER: %d" % v) for label, v in cands if v != total]
    return make("l03_amended_total_60k", "60k-token journal: total of five figures, one amended later", CAT, 4,
                _wrap(site, n_entries, journal, question, form), "line", "ANSWER: %d" % total, wrong,
                answer={"kind": "int", "value": total})


# ------------------------------------------------------------------------------------------ l04
def l04(rng, target_chars=CHARS_60K):
    nm = Namer(rng)
    J, site = Journal(rng, nm), nm.place()
    target, looks, others = _codes(rng)
    boss = nm.person()
    specials = [(rng.uniform(0.004, 0.02), None,
                 "Standing instruction from %s: a reading logged for a gauge while that gauge is out for "
                 "recalibration is void and must be left out of every total and every comparison." % boss)]

    def reading(g, v):
        return rng.choice(["Gauge %s read %d kPa." % (g, v), "Reading at gauge %s: %d kPa." % (g, v)])

    # target: seven readings; the two logged between "taken out" and "back in service" are void,
    # and the highest reading of all is one of those two
    pos = _spread(rng, 7, 0.05, 0.97)
    i0 = rng.randint(1, 4)                           # readings i0 and i0+1 (0-based) fall inside the outage
    while True:
        vals = rng.sample(range(210, 780), 7)
        valid = [v for k, v in enumerate(vals) if k not in (i0, i0 + 1)]
        top = sorted(valid)[-2:]
        if max(vals) in (vals[i0], vals[i0 + 1]) and top[1] - top[0] >= 5:
            break
    for k in range(7):
        specials.append((pos[k], "t:%d" % k, reading(target, vals[k])))
    out_p = (pos[i0 - 1] + pos[i0]) / 2
    back_p = (pos[i0 + 1] + pos[i0 + 2]) / 2
    specials.append((out_p, None, "Gauge %s was taken out for recalibration." % target))
    specials.append((back_p, None, "Gauge %s is back in service after recalibration." % target))
    # look-alike gauge whose outage covers exactly one VALID reading of the target
    cover = rng.choice([k for k in range(7) if k not in (i0 - 1, i0, i0 + 1, i0 + 2) and 0 < k < 6] or [0])
    if cover == 0 and i0 == 1:
        cover = 4
    lo = (pos[cover - 1] + pos[cover]) / 2 if cover > 0 else pos[0] / 2
    hi = (pos[cover] + pos[cover + 1]) / 2 if cover < 6 else (pos[6] + 1) / 2
    twin = looks[0]
    specials.append((lo + (pos[cover] - lo) * 0.5, None, "Gauge %s was taken out for recalibration." % twin))
    specials.append((pos[cover] + (hi - pos[cover]) * 0.5, None, "Gauge %s is back in service after recalibration." % twin))
    for g in looks + others:
        k = rng.randint(4, 6)
        ps = sorted(rng.uniform(0.02, 0.98) for _ in range(k))
        for p in ps:
            specials.append((p, None, reading(g, rng.randint(210, 780))))
        if g != twin and rng.random() < 0.35:
            a = rng.uniform(0.05, 0.8)
            specials.append((a, None, "Gauge %s was taken out for recalibration." % g))
            specials.append((a + rng.uniform(0.03, 0.15), None, "Gauge %s is back in service after recalibration." % g))
    journal, number, n_entries = J.build(specials, target_chars)
    ok = [k for k in range(7) if k not in (i0, i0 + 1)]
    best = max(ok, key=lambda k: vals[k])
    exp = {"sum": sum(vals[k] for k in ok), "max_entry": number["t:%d" % best]}
    question = ("For gauge %s give (a) the sum, in kPa, of all its valid readings and (b) the number of the entry "
                "that holds its highest valid reading. Readings that the standing instruction makes void do not "
                "count for either." % target)
    form = ("Output ONE JSON object with the keys \"sum\" and \"max_entry\" (the entry number)."
            "\n\n" + ask_json("object"))
    all_best = max(range(7), key=lambda k: vals[k])
    twin_ok = [k for k in range(7) if k != cover]
    cands = [
        ("ignores the standing instruction and counts every reading",
         {"sum": sum(vals), "max_entry": number["t:%d" % all_best]}),
        ("right sum, but names the voided highest reading", {"sum": exp["sum"], "max_entry": number["t:%d" % all_best]}),
        ("applies the outage of the look-alike gauge %s" % twin,
         {"sum": sum(vals[k] for k in twin_ok), "max_entry": number["t:%d" % max(twin_ok, key=lambda k: vals[k])]}),
        ("misses the last reading", {"sum": exp["sum"] - vals[ok[-1]], "max_entry": exp["max_entry"]}),
        ("gives the reading value instead of the entry number", {"sum": exp["sum"], "max_entry": vals[best]}),
    ]
    wrong = [(label, jdump(v)) for label, v in cands if v != exp]
    schema = {"kind": "object", "fields": {"sum": {"kind": "int"}, "max_entry": {"kind": "int"}}}
    return make("l04_void_rule_60k", "60k-token journal: rule + outage window + seven readings", CAT, 5,
                _wrap(site, n_entries, journal, question, form), "json", jdump(exp), wrong,
                schema=schema, strict=False, expected=exp)


BUILDERS = [l01, l02, l03, l04]
SIZE_CLASS = {"l01": 30, "l02": 30, "l03": 60, "l04": 60}     # which nominal size gen.py passes in
