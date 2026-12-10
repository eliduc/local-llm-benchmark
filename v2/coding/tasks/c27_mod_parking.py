"""c27 - spec module: parking tariff with seven interacting rules (grace, blocks, day/night rate by
block start, weekend, per-calendar-day cap, lost ticket, member discount)."""
from lib import harness as H

REF = '''\
GRACE = <<GRACE>>             # minutes
BLOCK = <<BLOCK>>             # minutes
RATE_DAY = <<RATE_DAY>>          # cents per block
RATE_NIGHT = <<RATE_NIGHT>>
DAY_START = <<DAY_START>> * 60     # minute of the day
DAY_END = <<DAY_END>> * 60
DAILY_CAP = <<CAP>>
LOST_FEE = <<LOST>>
MEMBER_PERCENT = <<DISC>>
DAY = 24 * 60


def parking_fee(entry, exit, lost_ticket=False, member=False):
    if exit < entry:
        raise ValueError("exit before entry")
    if lost_ticket:
        return LOST_FEE
    if exit - entry <= GRACE:
        return 0
    per_day = {}
    start = entry
    while start < exit:                              # every started block is charged in full
        day, minute = divmod(start, DAY)
        weekday = day % 7                            # 0 = Monday
        rate = RATE_DAY if weekday < 5 and DAY_START <= minute < DAY_END else RATE_NIGHT
        per_day[day] = per_day.get(day, 0) + rate
        start += BLOCK
    total = sum(min(charge, DAILY_CAP) for charge in per_day.values())
    if member:
        total = total * (100 - MEMBER_PERCENT) // 100
    return total
'''


def oracle(c, entry, exit, lost=False, member=False):
    """Second implementation, block index arithmetic instead of a running clock."""
    if exit < entry:
        raise ValueError
    if lost:
        return c["LOST"]
    dur = exit - entry
    if dur <= c["GRACE"]:
        return 0
    n = -(-dur // c["BLOCK"])
    starts = [entry + k * c["BLOCK"] for k in range(n)]
    days = sorted({s // 1440 for s in starts})
    total = 0
    for d in days:
        charge = 0
        for s in starts:
            if s // 1440 != d:
                continue
            is_day = (d % 7) in (0, 1, 2, 3, 4) and c["DAY_START"] * 60 <= s % 1440 < c["DAY_END"] * 60
            charge += c["RATE_DAY"] if is_day else c["RATE_NIGHT"]
        total += min(charge, c["CAP"])
    return total * (100 - c["DISC"]) // 100 if member else total


def build(rng):
    while True:
        block = rng.choice([20, 30, 40, 60])
        rate_day = rng.choice([70, 90, 110, 130, 150, 170])
        c = dict(GRACE=rng.choice([10, 12, 15, 20]), BLOCK=block, RATE_DAY=rate_day,
                 RATE_NIGHT=rng.choice([30, 35, 45, 55]), DAY_START=rng.choice([6, 7, 8]), DAY_END=rng.choice([18, 19, 20]),
                 LOST=rng.randrange(2500, 6000, 500), DISC=rng.choice([10, 15, 20, 25]))
        day_blocks = (c["DAY_END"] - c["DAY_START"]) * 60 // block
        c["CAP"] = rate_day * rng.randrange(max(2, day_blocks // 4), max(3, day_blocks // 2))
        totals = [c["RATE_NIGHT"], rate_day, 2 * c["RATE_NIGHT"], 3 * rate_day, rate_day + c["RATE_NIGHT"]]
        if any(t * (100 - c["DISC"]) % 100 >= 50 for t in totals):       # rounding down must be observable
            break
    ref = H.fill(REF, **c)
    fn = H.exec_source(ref)["parking_fee"]

    cases = []
    D, Hh = 1440, 60

    def add(label, entry, exit, lost=False, member=False):
        kwargs = {}
        if lost:
            kwargs["lost_ticket"] = True
        if member:
            kwargs["member"] = True
        try:
            want = fn(entry, exit, lost_ticket=lost, member=member)
        except ValueError:
            try:
                oracle(c, entry, exit, lost, member)
            except ValueError:
                cases.append((label, (entry, exit), kwargs, None, "ValueError"))
                return None
            raise AssertionError(label)
        assert want == oracle(c, entry, exit, lost, member), (label, want)
        cases.append((label, (entry, exit), kwargs, want, None))
        return want

    noon_tue = 1 * D + 12 * Hh
    G, B = c["GRACE"], block
    add("zero-length stay", noon_tue, noon_tue)
    add("exactly the grace period", noon_tue, noon_tue + G)
    add("one minute over the grace period: a whole block, grace not deducted", noon_tue, noon_tue + G + 1)
    add("exactly one block", noon_tue, noon_tue + max(B, G + 1))
    add("one minute into the next block", noon_tue, noon_tue + B + max(1, G + 1 - B))
    add("exactly three blocks", noon_tue, noon_tue + 3 * B)
    add("three blocks and a minute", noon_tue, noon_tue + 3 * B + 1)
    ds, de = c["DAY_START"] * Hh, c["DAY_END"] * Hh
    add("block starting one minute before the day rate begins", D + ds - 1, D + ds - 1 + B)
    add("block starting exactly when the day rate begins", D + ds, D + ds + B)
    add("block starting exactly when the day rate ends", D + de, D + de + B)
    add("block starting just before the day rate ends is a day block", D + de - 1, D + de - 1 + B)
    add("evening into night", D + de - 2 * B, D + de + 3 * B)
    add("whole working day: daily cap", D + ds, D + de)
    add("cap is per calendar day: two days", D + ds, 2 * D + de)
    add("overnight stay belongs to two days", D + 22 * Hh, 2 * D + 9 * Hh)
    add("block that starts before midnight counts for the old day", D + 23 * Hh + 50, 2 * D + 20)
    add("Saturday at noon is night rate", 5 * D + 12 * Hh, 5 * D + 15 * Hh)
    add("Sunday whole day", 6 * D + ds, 6 * D + de)
    add("Friday evening to Monday morning", 4 * D + 17 * Hh, 7 * D + 9 * Hh)
    add("second week: Monday of week 1", 7 * D + 10 * Hh, 7 * D + 13 * Hh)
    add("second week: Saturday of week 1", 12 * D + 10 * Hh, 12 * D + 13 * Hh)
    add("five full days", 0, 5 * D)
    add("member discount", noon_tue, noon_tue + 3 * B + 1, member=True)
    add("member discount is rounded down: one night block", D + 2 * Hh, D + 2 * Hh + B, member=True)
    add("member discount: two night blocks", D + 2 * Hh, D + 2 * Hh + 2 * B, member=True)
    add("member discount: one day block", noon_tue, noon_tue + B, member=True)
    add("member discount: three day blocks", noon_tue, noon_tue + 3 * B, member=True)
    add("member discount: a night block and a day block", D + ds - B, D + ds + B, member=True)
    add("member discount after the cap", D + ds, D + de, member=True)
    add("member within the grace period", noon_tue, noon_tue + G, member=True)
    add("lost ticket", noon_tue, noon_tue + 5 * B, lost=True)
    add("lost ticket within the grace period", noon_tue, noon_tue + 1, lost=True)
    add("lost ticket: no member discount", noon_tue, noon_tue + 5 * B, lost=True, member=True)
    add("lost ticket after a week", 0, 7 * D, lost=True)
    add("exit before entry", noon_tue, noon_tue - 1)
    add("exit before entry with a lost ticket", noon_tue, noon_tue - 1, lost=True)
    for i in range(45):
        entry = rng.randrange(0, 14 * D)
        dur = rng.choice([rng.randrange(0, 3 * Hh), rng.randrange(0, 30 * Hh), rng.randrange(0, 5 * D), G, G + 1, B, 2 * B, 24 * Hh])
        add("random stay %d" % (i + 1), entry, entry + dur, lost=rng.random() < 0.05, member=rng.random() < 0.3)

    rows = "\n".join("    (%r, %r, %r, %r, %r)," % ("case %d (%s)" % (i + 1, lab), args, kw, want, raises)
                     for i, (lab, args, kw, want, raises) in enumerate(cases))
    asserts = H.py_prelude() + ("_T_cases = [\n" + rows + "\n]\n"
                                "for _T_label, _T_args, _T_kw, _T_want, _T_raises in _T_cases:\n"
                                "    _T_run(_T_label, parking_fee, _T_args, _T_want, _T_raises, _T_kw)\n")

    e1 = (noon_tue, noon_tue + 3 * B + 1)
    e2 = (D + de - 2 * B, D + de + 3 * B)
    e3 = (4 * D + 17 * Hh, 7 * D + 9 * Hh)
    prompt = (
        "Write a Python function `parking_fee(entry, exit, lost_ticket=False, member=False)` that returns the "
        "fee of a car park in whole cents (an `int`).\n\n"
        "TIME. `entry` and `exit` are integers: minutes counted from Monday 00:00 of the first week. So minute "
        "0 is Monday 00:00, minute 1440 is Tuesday 00:00, minute 5 * 1440 is Saturday 00:00, minute 7 * 1440 is "
        "Monday of the next week, and so on without end. A calendar day runs from 00:00 to 24:00.\n\n"
        "RULES\n"
        "1. If `exit < entry`, raise `ValueError` - whatever the other arguments are.\n"
        "2. Lost ticket: if `lost_ticket` is true the fee is exactly %d; none of the rules below applies.\n"
        "3. Grace: a stay of at most %d minutes (`exit - entry <= %d`) is free.\n"
        "4. Blocks: any longer stay is divided into consecutive blocks of %d minutes, the first one starting "
        "at `entry`. Every started block is charged in full, including the last, partial one. The grace "
        "minutes are NOT deducted.\n"
        "5. Rate: a block costs %d (day rate) if it STARTS on Monday to Friday at or after %02d:00 and before "
        "%02d:00; otherwise it costs %d (night rate). Only the block's starting minute matters.\n"
        "6. Weekend: every block that starts on a Saturday or Sunday costs the night rate (this follows from "
        "rule 5).\n"
        "7. Daily cap: the blocks that START on the same calendar day never cost more than %d together. The "
        "cap is applied to each calendar day separately.\n"
        "8. Member discount: if `member` is true, the total after rule 7 is reduced by %d percent; a "
        "fraction of a cent in the result is dropped (rounded down).\n\n"
        "Examples: `parking_fee(%d, %d)` returns `%d`; `parking_fee(%d, %d)` returns `%d`; "
        "`parking_fee(%d, %d, member=True)` returns `%d`.\n\n"
        % (c["LOST"], G, G, B, c["RATE_DAY"], c["DAY_START"], c["DAY_END"], c["RATE_NIGHT"], c["CAP"], c["DISC"],
           e1[0], e1[1], fn(*e1), e2[0], e2[1], fn(*e2), e3[0], e3[1], fn(*e3, member=True))
    ) + H.footer_python("`parking_fee`")

    def variant(old, new, count=1):
        assert ref.count(old) == count, (old, ref.count(old))
        return ref.replace(old, new)
    wrong = [
        {"label": "grace_deducted", "why": "the grace minutes are subtracted from the stay before charging",
         "text": variant("    start = entry\n", "    start = entry + GRACE\n")},
        {"label": "cap_on_whole_stay", "why": "one cap for the whole stay instead of one per calendar day",
         "text": variant("    total = sum(min(charge, DAILY_CAP) for charge in per_day.values())\n",
                         "    total = min(sum(per_day.values()), DAILY_CAP)\n")},
        {"label": "cap_per_24h_from_entry", "why": "cap applied to 24-hour periods counted from the entry time",
         "text": variant("        per_day[day] = per_day.get(day, 0) + rate\n",
                         "        period = (start - entry) // DAY\n        per_day[period] = per_day.get(period, 0) + rate\n")},
        {"label": "weekend_ignored", "why": "day rate also on Saturday and Sunday",
         "text": variant("rate = RATE_DAY if weekday < 5 and DAY_START <= minute < DAY_END else RATE_NIGHT",
                         "rate = RATE_DAY if DAY_START <= minute < DAY_END else RATE_NIGHT")},
        {"label": "partial_block_free", "why": "only complete blocks are charged",
         "text": variant("    while start < exit:                              # every started block is charged in full\n",
                         "    while start + BLOCK <= exit:\n")},
        {"label": "rate_at_entry", "why": "the rate of the entry moment is used for every block",
         "text": variant("        rate = RATE_DAY if weekday < 5 and DAY_START <= minute < DAY_END else RATE_NIGHT\n",
                         "        e_day, e_minute = divmod(entry, DAY)\n"
                         "        rate = RATE_DAY if e_day % 7 < 5 and DAY_START <= e_minute < DAY_END else RATE_NIGHT\n")},
        {"label": "grace_boundary", "why": "a stay of exactly the grace period is charged",
         "text": variant("    if exit - entry <= GRACE:\n", "    if exit - entry < GRACE:\n")},
        {"label": "lost_ticket_discounted", "why": "member discount applied to the lost-ticket fee",
         "text": variant("    if lost_ticket:\n        return LOST_FEE\n",
                         "    if lost_ticket:\n        return LOST_FEE * (100 - MEMBER_PERCENT) // 100 if member else LOST_FEE\n")},
        {"label": "discount_rounds_to_nearest", "why": "member discount rounded to the nearest cent instead of down",
         "text": variant("        total = total * (100 - MEMBER_PERCENT) // 100\n",
                         "        total = int(round(total * (100 - MEMBER_PERCENT) / 100 + 0.0000001))\n")},
        {"label": "day_rate_end_inclusive", "why": "a block starting exactly at the end of the day period still gets the day rate",
         "text": variant("DAY_START <= minute < DAY_END", "DAY_START <= minute <= DAY_END")},
    ]
    return {"title": "Spec module: car-park tariff with eight rules", "group": "spec-module", "category": "spec-module",
            "difficulty": 3,
            "measures": "implementing a written tariff completely: grace without deduction, started blocks, rate by block start, weekend, per-calendar-day cap, override and discount order",
            "prompt": prompt, "verify_type": "python", "data": {"asserts": asserts},
            "ref": ref, "wrong": wrong, "_rules": dict(c), "_consts": c}
