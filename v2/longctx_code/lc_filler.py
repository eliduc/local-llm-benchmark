# -*- coding: utf-8 -*-
"""Filler modules: the bulk of a synthetic code base.

Each archetype below is a small, self-contained business feature (slab fees, late penalties,
cut-off times, reference numbers with a check character, ...). A filler module is one archetype
applied to one topic of the skin, with every number drawn from the seed, so no two modules state
the same rule. Their documentation always agrees with their code: the only place where code and
documentation may disagree in a listing is the single planted defect of a bug-fix task.

Many archetypes call the shared core helpers (charge rounding, service calendar, account class,
region lookup). That is deliberate: it gives the core helpers many callers, so the functions a
task is about cannot be recognised by being the only ones that are used.

An archetype returns (module suffix, docstring, source, smoke calls); smoke calls are executed
once by the generator to prove that every generated function runs.
"""
import random

from lc_world import Module, docstring_articles, mdoc, pyval, table


def _words(topic):
    return topic.replace("_", " ")


def _hhmm(minute):
    return "%02d:%02d" % divmod(minute, 60)


def arch_fees(rng, T, W):
    U, tw = T.upper(), _words(T)
    cp, ac = W.N["charge_pct"], W.N["account_class"]
    names = W.P["class_names"]
    n1 = rng.choice((5, 8, 10, 12, 20))
    n2 = n1 + rng.choice((10, 15, 20, 30))
    r1 = rng.randrange(40, 95) * 10
    r2 = r1 - rng.randrange(4, 12) * 10
    r3 = r2 - rng.randrange(4, 12) * 10
    setup = rng.randrange(5, 30) * 50
    free = rng.choice((0, 0, 1, 2))
    allow = {names[0]: rng.choice((10, 12, 15)), names[1]: rng.choice((4, 5, 8))}
    doc = mdoc(
        "%s fees." % tw.capitalize(),
        "The %s fee is built in slabs: the first %d units cost %d cents each, units %d to %d cost %d cents "
        "each and every unit after that costs %d cents. A setup fee of %d cents is added once whenever at "
        "least one unit is billed.%s" % (tw, n1, r1, n1 + 1, n2, r2, r3, setup,
                                       (" The first %d unit(s) of a request are free and do not count "
                                        "towards the slabs." % free) if free else ""),
        "Accounts of some classes get an allowance on the fee (%s_CLASS_ALLOWANCE_PCT percent off, a "
        "charge); all other classes pay the full fee." % U)
    src = '''
{U}_SLABS = (({n1}, {r1}), ({n2}, {r2}))        # (up to unit number, cents per unit)
{U}_TAIL_RATE = {r3}
{U}_SETUP_FEE = {setup}
{U}_FREE_UNITS = {free}
{U}_CLASS_ALLOWANCE_PCT = {allow}


def {T}_fee(units):
    """{Tw} fee in cents for a number of units."""
    units -= {U}_FREE_UNITS
    if units <= 0:
        return 0
    total = {U}_SETUP_FEE
    done = 0
    for upto, rate in {U}_SLABS:
        if units > done:
            take = min(units, upto) - done
            total += take * rate
            done += take
    if units > done:
        total += (units - done) * {U}_TAIL_RATE
    return total


def {T}_fee_for_account(units, account):
    """{Tw} fee in cents after the class allowance of the account."""
    fee = {T}_fee(units)
    return fee - {cp}(fee, {U}_CLASS_ALLOWANCE_PCT.get({ac}(account), 0))
'''.format(U=U, T=T, Tw=tw.capitalize(), n1=n1, n2=n2, r1=r1, r2=r2, r3=r3, setup=setup, free=free,
           allow=pyval(allow), cp=cp, ac=ac)
    return "fees", doc, src, [("%s_fee" % T, (n2 + 7,)), ("%s_fee_for_account" % T, (3, "ZZ-1000"))]


def arch_penalties(rng, T, W):
    U, tw = T.upper(), _words(T)
    cp = W.N["charge_pct"]
    grace = rng.choice((3, 5, 7, 10, 14))
    weekly = rng.choice((1, 2, 3))
    cap = weekly * rng.choice((4, 5, 6, 8))
    esc = grace + rng.choice((21, 30, 45, 60))
    doc = mdoc(
        "%s penalties." % tw.capitalize(),
        "An overdue %s amount attracts a penalty. Nothing is charged for the first %d days. After that "
        "every started week costs %d percent of the amount, up to %d percent in total. The penalty is a "
        "charge." % (tw, grace, weekly, cap),
        "A case that is more than %d days late is escalated to the credit desk; exactly %d days is not yet "
        "escalated." % (esc, esc))
    src = '''
{U}_GRACE_DAYS = {grace}
{U}_WEEKLY_PCT = {weekly}
{U}_PENALTY_CAP_PCT = {cap}
{U}_ESCALATE_AFTER_DAYS = {esc}


def {T}_penalty(amount_cents, days_late):
    """Penalty in cents on an overdue {tw} amount."""
    if days_late <= {U}_GRACE_DAYS:
        return 0
    weeks = (days_late - {U}_GRACE_DAYS + 6) // 7
    return {cp}(amount_cents, min(weeks * {U}_WEEKLY_PCT, {U}_PENALTY_CAP_PCT))


def {T}_is_escalated(days_late):
    """True when an overdue {tw} case goes to the credit desk."""
    return days_late > {U}_ESCALATE_AFTER_DAYS
'''.format(U=U, T=T, tw=tw, grace=grace, weekly=weekly, cap=cap, esc=esc, cp=cp)
    return "penalties", doc, src, [("%s_penalty" % T, (123456, grace + 9)), ("%s_is_escalated" % T, (esc,))]


def arch_cutoffs(rng, T, W):
    U, tw = T.upper(), _words(T)
    dk = W.N["day_kind"]
    reg = rng.randrange(13 * 4, 18 * 4) * 15
    wend = rng.randrange(9 * 4, 12 * 4) * 15
    lead = rng.choice((30, 45, 60, 90))
    doc = mdoc(
        "%s cut-off times." % tw.capitalize(),
        "A %s request that arrives up to the cut-off time is handled the same day: %s on regular days and "
        "%s on weekend days. The cut-off minute itself is still in time. Nothing is handled on holidays. "
        "Day kinds are those of the service calendar." % (tw, _hhmm(reg), _hhmm(wend)),
        "Requests need %d minutes of preparation, so the latest possible start of work is the cut-off "
        "plus %d minutes." % (lead, lead))
    src = '''
{U}_CUTOFF_MINUTE = {{"regular": {reg}, "weekend": {wend}, "holiday": None}}        # minutes after midnight
{U}_PREPARATION_MINUTES = {lead}


def {T}_cutoff(day):
    """Cut-off minute for {tw} requests on an ISO date, or None when nothing is handled."""
    return {U}_CUTOFF_MINUTE[{dk}(day)]


def {T}_same_day(day, minute):
    """True when a {tw} request arriving at `minute` is still handled on `day`."""
    cutoff = {T}_cutoff(day)
    return cutoff is not None and minute <= cutoff


def {T}_latest_start(day):
    """Latest minute at which work on a same-day {tw} request starts, or None."""
    cutoff = {T}_cutoff(day)
    return None if cutoff is None else cutoff + {U}_PREPARATION_MINUTES
'''.format(U=U, T=T, tw=tw, reg=reg, wend=wend, lead=lead, dk=dk)
    day = "%d-04-17" % W.P["year"]
    return "cutoffs", doc, src, [("%s_same_day" % T, (day, 600)), ("%s_latest_start" % T, (day,))]


def arch_refs(rng, T, W):
    U, tw = T.upper(), _words(T)
    prefix = "".join(w[0] for w in T.split("_")).upper()[:2].ljust(2, "X")
    weights = tuple(rng.choice((1, 3, 7, 9)) for _ in range(6))
    mod = rng.choice((10, 11))
    doc = mdoc(
        "%s references." % tw.capitalize(),
        "A %s reference is the prefix %s, a six-digit serial number and one check character, 9 characters "
        "in all. The check character is the sum of the six serial digits, each multiplied by its weight "
        "%s, taken modulo %d%s." % (tw, prefix, weights, mod,
                                    "; the value 10 is written X" if mod == 11 else ""),
        "References are compared after trimming blanks and upper-casing.")
    src = '''
{U}_REF_PREFIX = "{prefix}"
{U}_REF_WEIGHTS = {weights}
{U}_REF_MODULUS = {mod}


def {T}_check_character(serial):
    """Check character of a {tw} serial number (0-999999)."""
    digits = "%06d" % serial
    total = sum(int(ch) * weight for ch, weight in zip(digits, {U}_REF_WEIGHTS))
    return "0123456789X"[total % {U}_REF_MODULUS]


def {T}_reference(serial):
    """Full {tw} reference for a serial number."""
    return "%s%06d%s" % ({U}_REF_PREFIX, serial, {T}_check_character(serial))


def {T}_reference_is_valid(reference):
    """True when a typed {tw} reference is well formed and its check character is right."""
    text = reference.strip().upper()
    if len(text) != len({U}_REF_PREFIX) + 7 or not text.startswith({U}_REF_PREFIX):
        return False
    serial = text[len({U}_REF_PREFIX):-1]
    return serial.isdigit() and {T}_check_character(int(serial)) == text[-1]
'''.format(U=U, T=T, tw=tw, prefix=prefix, weights=pyval(weights), mod=mod)
    return "refs", doc, src, [("%s_reference" % T, (40217,)), ("%s_reference_is_valid" % T, (prefix + "0402170",))]


def arch_eligibility(rng, T, W):
    U, tw = T.upper(), _words(T)
    ac = W.N["account_class"]
    names = W.P["class_names"]
    maxq = W.P["step"] * rng.choice((3, 5, 8, 10))
    excluded = tuple(sorted(rng.sample(W.P["regions"], 2)))
    notice = rng.choice((1, 2, 3, 5))
    barred = (names[2],) if rng.random() < 0.6 else (names[2], names[3])
    doc = mdoc(
        "%s eligibility." % tw.capitalize(),
        "A request qualifies for %s only if all of the following hold: the quantity is at most %d %s; the "
        "%s is not in one of the regions %s; the request was made at least %d day(s) ahead; and the "
        "account is not of a barred class (%s)." % (tw, maxq, W.skin["qty_unit"], W.skin["site"],
                                                    ", ".join(excluded), notice, ", ".join(barred)),
        "A request is a dict with the keys quantity, region, notice_days and account. Every broken rule "
        "yields one reason code, in the order QTY, REGION, NOTICE, CLASS.")
    src = '''
{U}_MAX_QUANTITY = {maxq}
{U}_EXCLUDED_REGIONS = {excluded}
{U}_MIN_NOTICE_DAYS = {notice}
{U}_BARRED_CLASSES = {barred}


def {T}_refusal_reasons(request):
    """Reason codes why a request does not qualify for {tw}; empty when it qualifies."""
    reasons = []
    if request["quantity"] > {U}_MAX_QUANTITY:
        reasons.append("QTY")
    if request["region"] in {U}_EXCLUDED_REGIONS:
        reasons.append("REGION")
    if request["notice_days"] < {U}_MIN_NOTICE_DAYS:
        reasons.append("NOTICE")
    if {ac}(request["account"]) in {U}_BARRED_CLASSES:
        reasons.append("CLASS")
    return reasons


def {T}_qualifies(request):
    """True when a request qualifies for {tw}."""
    return not {T}_refusal_reasons(request)
'''.format(U=U, T=T, tw=tw, maxq=maxq, excluded=pyval(excluded), notice=notice, barred=pyval(barred), ac=ac)
    req = {"quantity": maxq + 1, "region": excluded[0], "notice_days": 0, "account": "ZZ-1000"}
    return "eligibility", doc, src, [("%s_refusal_reasons" % T, (req,)), ("%s_qualifies" % T, (req,))]


def arch_cost_split(rng, T, W):
    U, tw = T.upper(), _words(T)
    small = rng.randrange(2, 12) * 100
    doc = mdoc(
        "%s cost split." % tw.capitalize(),
        "The cost of %s is split over cost centres in proportion to their integer weights. Every centre "
        "first gets its share rounded down; the cents that are then left over go, one cent each, to the "
        "centres with the largest weights (on equal weights: the centre listed first)." % tw,
        "Amounts below %d cents are not worth splitting: they are booked entirely to the first centre."
        % small)
    src = '''
{U}_MIN_SPLIT_CENTS = {small}


def {T}_split(total_cents, weights):
    """Shares in cents of a {tw} cost, one per cost centre, in the order of `weights`."""
    if total_cents < {U}_MIN_SPLIT_CENTS:
        return [total_cents] + [0] * (len(weights) - 1)
    weight_sum = sum(weights)
    shares = [total_cents * weight // weight_sum for weight in weights]
    left_over = total_cents - sum(shares)
    by_weight = sorted(range(len(weights)), key=lambda index: (-weights[index], index))
    for index in by_weight[:left_over]:
        shares[index] += 1
    return shares


def {T}_largest_share(total_cents, weights):
    """The biggest single share of a {tw} cost split."""
    return max({T}_split(total_cents, weights))
'''.format(U=U, T=T, tw=tw, small=small)
    return "cost_split", doc, src, [("%s_split" % T, (100003, [3, 2, 2])), ("%s_largest_share" % T, (50, [1, 1]))]


def arch_workflow(rng, T, W):
    U, tw = T.upper(), _words(T)
    pool = [("logged", "checked", "approved", "closed"), ("raised", "assessed", "agreed", "settled"),
            ("requested", "planned", "done", "invoiced"), ("draft", "confirmed", "running", "finished")]
    s = rng.choice(pool)
    dead = rng.choice(("cancelled", "rejected", "withdrawn"))
    back = rng.random() < 0.5
    trans = {s[0]: (s[1], dead), s[1]: (s[2], dead) + ((s[0],) if back else ()), s[2]: (s[3],), s[3]: (), dead: ()}
    doc = mdoc(
        "%s workflow." % tw.capitalize(),
        "A %s case moves through the states %s. It can be %s from %s or %s, never later.%s The states %s "
        "and %s are final." % (tw, " -> ".join(s), dead, s[0], s[1],
                               (" A %s case may be sent back to %s once more information is needed."
                                % (s[1], s[0])) if back else "", s[3], dead))
    src = '''
{U}_TRANSITIONS = {trans}


def {T}_can_move(current, target):
    """True when a {tw} case may go from state `current` to state `target`."""
    return target in {U}_TRANSITIONS.get(current, ())


def {T}_is_final(state):
    """True when a {tw} case in this state cannot move any more."""
    return not {U}_TRANSITIONS.get(state)


def {T}_history_is_valid(states):
    """True when a list of states is a possible history of a {tw} case, starting at "{first}"."""
    if not states or states[0] != "{first}":
        return False
    return all({T}_can_move(a, b) for a, b in zip(states, states[1:]))
'''.format(U=U, T=T, tw=tw, trans=table("X", trans)[4:], first=s[0])
    return "workflow", doc, src, [("%s_history_is_valid" % T, ([s[0], s[1], s[2], s[3]],)), ("%s_is_final" % T, (dead,))]


def arch_capacity(rng, T, W):
    U, tw = T.upper(), _words(T)
    dk = W.N["day_kind"]
    cap = {r: rng.randrange(6, 40) for r in W.P["regions"]}
    factor = rng.choice((25, 40, 50, 60))
    reserve = rng.choice((1, 2, 3))
    doc = mdoc(
        "%s capacity." % tw.capitalize(),
        "Every region can take a fixed number of %s jobs per regular day (%s_DAILY_CAPACITY). On weekend "
        "days only %d percent of that number is available, rounded down; on holidays there is no capacity "
        "at all. Day kinds are those of the service calendar." % (tw, U, factor),
        "%d slot(s) per day are always held back for emergencies and cannot be booked." % reserve)
    src = '''
{cap}
{U}_WEEKEND_FACTOR_PCT = {factor}
{U}_RESERVED_SLOTS = {reserve}


def {T}_capacity(region, day):
    """Number of {tw} jobs a region can take on an ISO date."""
    kind = {dk}(day)
    if kind == "holiday":
        return 0
    capacity = {U}_DAILY_CAPACITY[region]
    if kind == "weekend":
        capacity = capacity * {U}_WEEKEND_FACTOR_PCT // 100
    return capacity


def {T}_bookable(region, day, booked):
    """Slots that can still be booked for {tw} in a region on an ISO date."""
    return max({T}_capacity(region, day) - {U}_RESERVED_SLOTS - booked, 0)
'''.format(U=U, T=T, tw=tw, cap=table("%s_DAILY_CAPACITY" % U, cap, one_line=True), factor=factor,
           reserve=reserve, dk=dk)
    return "capacity", doc, src, [("%s_bookable" % T, (W.P["regions"][0], "%d-08-19" % W.P["year"], 2))]


def arch_time(rng, T, W):
    U, tw = T.upper(), _words(T)
    block = rng.choice((10, 15, 20, 30))
    free = rng.choice((10, 15, 20, 30, 45))
    price = rng.randrange(8, 40) * 50
    cap_blocks = rng.choice((8, 12, 16))
    doc = mdoc(
        "%s time." % tw.capitalize(),
        "Time spent on %s is billed in blocks of %d minutes at %d cents per block. The first %d minutes "
        "are free. A started block counts in full; a duration that ends exactly on a block boundary does "
        "not start a new block. No more than %d blocks are billed for one visit." % (tw, block, price, free, cap_blocks))
    src = '''
{U}_BLOCK_MINUTES = {block}
{U}_FREE_MINUTES = {free}
{U}_BLOCK_PRICE = {price}
{U}_MAX_BLOCKS = {cap_blocks}


def {T}_blocks(minutes):
    """Billable blocks for a {tw} duration in minutes."""
    billable = minutes - {U}_FREE_MINUTES
    if billable <= 0:
        return 0
    return min((billable + {U}_BLOCK_MINUTES - 1) // {U}_BLOCK_MINUTES, {U}_MAX_BLOCKS)


def {T}_time_charge(minutes):
    """Charge in cents for a {tw} duration in minutes."""
    return {T}_blocks(minutes) * {U}_BLOCK_PRICE
'''.format(U=U, T=T, tw=tw, block=block, free=free, price=price, cap_blocks=cap_blocks)
    return "time", doc, src, [("%s_time_charge" % T, (free + block * 2 + 1,))]


def arch_queue(rng, T, W):
    U, tw = T.upper(), _words(T)
    levels = rng.choice((("urgent", "booked", "standard", "filler"), ("red", "amber", "green"),
                         ("critical", "priority", "normal", "low")))
    prio = {name: i for i, name in enumerate(levels)}
    big_first = rng.random() < 0.5
    doc = mdoc(
        "%s queue." % tw.capitalize(),
        "Open %s jobs are worked in this order: by priority (%s), then by due date (earliest first), then "
        "by quantity (%s first), and finally by job id so that the order is always the same."
        % (tw, ", then ".join(levels), "largest" if big_first else "smallest"),
        "A job is a dict with the keys id, priority, due (ISO date) and quantity.")
    src = '''
{U}_PRIORITY_RANK = {prio}


def {T}_sort_key(job):
    """Sort key that puts {tw} jobs into working order."""
    return ({U}_PRIORITY_RANK[job["priority"]], job["due"], {sign}job["quantity"], job["id"])


def {T}_queue(jobs):
    """Ids of {tw} jobs in working order."""
    return [job["id"] for job in sorted(jobs, key={T}_sort_key)]


def {T}_next_job(jobs):
    """Id of the {tw} job to work on next, or None when there is none."""
    order = {T}_queue(jobs)
    return order[0] if order else None
'''.format(U=U, T=T, tw=tw, prio=pyval(prio), sign="-" if big_first else "")
    jobs = [{"id": "J2", "priority": levels[1], "due": "2031-01-05", "quantity": 4},
            {"id": "J1", "priority": levels[1], "due": "2031-01-05", "quantity": 9}]
    return "queue", doc, src, [("%s_queue" % T, (jobs,)), ("%s_next_job" % T, ([],))]


def arch_commissions(rng, T, W):
    U, tw = T.upper(), _words(T)
    pp = W.N["commission_pct"]
    partner = W.skin["partner"]
    pct = {"bronze": rng.choice((2, 3)), "silver": rng.choice((4, 5)), "gold": rng.choice((6, 7, 8))}
    thresh = rng.randrange(20, 90) * 1000
    bonus = rng.choice((1, 2))
    doc = mdoc(
        "%s commissions." % tw.capitalize(),
        "A %s who sells %s earns a commission on the invoiced amount: %s_COMMISSION_PCT percent by tier. "
        "The part of the amount above %d cents earns %d percentage point(s) more. Commissions are payouts "
        "and use the payout rounding; the two parts are rounded separately." % (partner, tw, U, thresh, bonus))
    src = '''
{pct}
{U}_BONUS_ABOVE_CENTS = {thresh}
{U}_BONUS_POINTS = {bonus}


def {T}_commission(amount_cents, tier):
    """Commission in cents for a {partner} of the given tier on a {tw} invoice."""
    pct = {U}_COMMISSION_PCT[tier]
    lower = min(amount_cents, {U}_BONUS_ABOVE_CENTS)
    upper = amount_cents - lower
    return {pp}(lower, pct) + {pp}(upper, pct + {U}_BONUS_POINTS)
'''.format(U=U, T=T, tw=tw, pct=table("%s_COMMISSION_PCT" % U, pct, one_line=True), thresh=thresh,
           bonus=bonus, pp=pp, partner=partner)
    return "commissions", doc, src, [("%s_commission" % T, (thresh + 12345, "silver"))]


def arch_season(rng, T, W):
    U, tw = T.upper(), _words(T)
    cp = W.N["charge_pct"]
    wrap = rng.random() < 0.5
    if wrap:
        start, end = (rng.choice((10, 11)), rng.choice((1, 15))), (rng.choice((2, 3)), rng.choice((15, 28)))
    else:
        start, end = (rng.choice((4, 5, 6)), rng.choice((1, 15))), (rng.choice((8, 9)), rng.choice((15, 30)))
    pct = rng.choice((8, 12, 15, 18, 22))
    doc = mdoc(
        "%s season." % tw.capitalize(),
        "%s has a high season from %02d-%02d to %02d-%02d (month-day), both days included%s. In the high "
        "season the amount is increased by %d percent, a charge. Outside the season nothing is added."
        % (tw.capitalize(), start[0], start[1], end[0], end[1],
           "; the season runs across the turn of the year" if wrap else "", pct))
    src = '''
{U}_SEASON_START = {start}        # (month, day)
{U}_SEASON_END = {end}
{U}_SEASON_PCT = {pct}


def {T}_in_season(day):
    """True when an ISO date lies in the {tw} high season."""
    date = datetime.date.fromisoformat(day)
    key = (date.month, date.day)
    if {U}_SEASON_START <= {U}_SEASON_END:
        return {U}_SEASON_START <= key <= {U}_SEASON_END
    return key >= {U}_SEASON_START or key <= {U}_SEASON_END


def {T}_seasonal_amount(amount_cents, day):
    """A {tw} amount in cents with the seasonal increase applied."""
    if {T}_in_season(day):
        return amount_cents + {cp}(amount_cents, {U}_SEASON_PCT)
    return amount_cents
'''.format(U=U, T=T, tw=tw, start=pyval(start), end=pyval(end), pct=pct, cp=cp)
    return "season", doc, src, [("%s_seasonal_amount" % T, (12345, "%d-01-10" % W.P["year"])),
                                ("%s_in_season" % T, ("%d-07-01" % W.P["year"],))]


def arch_price_points(rng, T, W):
    U, tw = T.upper(), _words(T)
    step = rng.choice((25, 50, 100, 250))
    floor = step * rng.randrange(4, 20)
    mode = rng.choice(("up", "down"))
    expr = ("(amount_cents + {U}_PRICE_STEP - 1) // {U}_PRICE_STEP * {U}_PRICE_STEP" if mode == "up"
            else "amount_cents // {U}_PRICE_STEP * {U}_PRICE_STEP").format(U=U)
    doc = mdoc(
        "%s price points." % tw.capitalize(),
        "Published %s prices are multiples of %d cents. A calculated amount is rounded %s to the next "
        "multiple (an amount that already is a multiple stays as it is) and is never published below %d "
        "cents." % (tw, step, "UP" if mode == "up" else "DOWN", floor),
        "This is price presentation only; it is not the rounding rule for charges.")
    src = '''
{U}_PRICE_STEP = {step}
{U}_PRICE_FLOOR = {floor}


def {T}_price_point(amount_cents):
    """Published {tw} price in cents for a calculated amount."""
    return max({expr}, {U}_PRICE_FLOOR)


def {T}_is_price_point(amount_cents):
    """True when an amount is a publishable {tw} price."""
    return amount_cents >= {U}_PRICE_FLOOR and amount_cents % {U}_PRICE_STEP == 0
'''.format(U=U, T=T, tw=tw, step=step, floor=floor, expr=expr)
    return "price_points", doc, src, [("%s_price_point" % T, (floor + step + 1,)), ("%s_is_price_point" % T, (floor,))]


def arch_records(rng, T, W):
    U, tw = T.upper(), _words(T)
    keep = {"invoice": rng.choice((2555, 3650)), "worksheet": rng.choice((365, 730, 1095)),
            "photo": rng.choice((90, 180)), "message": rng.choice((30, 60))}
    doc = mdoc(
        "%s records." % tw.capitalize(),
        "Documents about %s are kept for a fixed number of days by kind (%s_KEEP_DAYS), counted from the "
        "day after they were created. A document may be purged on the first day after its keeping period; "
        "on the last day of the period it must still be there. Kinds that are not listed are kept for "
        "%s_DEFAULT_KEEP_DAYS days." % (tw, U, U))
    src = '''
{keep}
{U}_DEFAULT_KEEP_DAYS = {dflt}


def {T}_purge_day(kind, created):
    """First ISO date on which a {tw} document created on `created` may be purged."""
    keep = {U}_KEEP_DAYS.get(kind, {U}_DEFAULT_KEEP_DAYS)
    return (datetime.date.fromisoformat(created) + datetime.timedelta(days=keep + 1)).isoformat()


def {T}_may_purge(kind, created, today):
    """True when a {tw} document may be purged on the ISO date `today`."""
    return today >= {T}_purge_day(kind, created)
'''.format(U=U, T=T, tw=tw, keep=table("%s_KEEP_DAYS" % U, keep, one_line=True), dflt=rng.choice((365, 400, 500)))
    return "records", doc, src, [("%s_may_purge" % T, ("photo", "2031-02-01", "2031-09-01"))]


def arch_sla(rng, T, W):
    U, tw = T.upper(), _words(T)
    ac = W.N["account_class"]
    names = W.P["class_names"]
    hours = {"critical": rng.choice((2, 4)), "high": rng.choice((8, 12)), "normal": rng.choice((24, 36, 48))}
    speed = {names[0]: rng.choice((25, 40, 50)), names[1]: rng.choice((10, 20))}
    floor = rng.choice((1, 2))
    doc = mdoc(
        "%s service levels." % tw.capitalize(),
        "A %s issue must be answered within a number of hours that depends on its priority "
        "(%s_SLA_HOURS). Accounts of some classes are answered faster: the hours are cut by "
        "%s_CLASS_SPEEDUP_PCT percent of the hours, the cut being rounded down to whole hours. The answer "
        "time never drops below %d hour(s)." % (tw, U, U, floor))
    src = '''
{hours}
{speed}
{U}_SLA_FLOOR_HOURS = {floor}


def {T}_sla_hours(priority, account):
    """Hours within which a {tw} issue of an account must be answered."""
    hours = {U}_SLA_HOURS[priority]
    cut_pct = {U}_CLASS_SPEEDUP_PCT.get({ac}(account), 0)
    return max(hours - hours * cut_pct // 100, {U}_SLA_FLOOR_HOURS)


def {T}_sla_breached(priority, account, hours_waited):
    """True when a {tw} issue has waited longer than its answer time."""
    return hours_waited > {T}_sla_hours(priority, account)
'''.format(U=U, T=T, tw=tw, hours=table("%s_SLA_HOURS" % U, hours, one_line=True),
           speed=table("%s_CLASS_SPEEDUP_PCT" % U, speed, one_line=True), floor=floor, ac=ac)
    return "sla", doc, src, [("%s_sla_breached" % T, ("high", "ZZ-1000", 9))]


def arch_deposits(rng, T, W):
    U, tw = T.upper(), _words(T)
    cp, ac = W.N["charge_pct"], W.N["account_class"]
    names = W.P["class_names"]
    pct = rng.choice((10, 15, 20, 25, 30))
    lo = rng.randrange(10, 40) * 100
    hi = lo + rng.randrange(40, 200) * 100
    doc = mdoc(
        "%s deposits." % tw.capitalize(),
        "Before %s is booked the account pays a deposit of %d percent of the quoted amount (a charge), "
        "but not less than %d cents and not more than %d cents. Accounts of the class %s pay no deposit."
        % (tw, pct, lo, hi, names[0]))
    src = '''
{U}_DEPOSIT_PCT = {pct}
{U}_DEPOSIT_MIN = {lo}
{U}_DEPOSIT_MAX = {hi}
{U}_DEPOSIT_WAIVED_CLASSES = ("{waived}",)


def {T}_deposit(quote_cents, account):
    """Deposit in cents that an account pays on a {tw} quote."""
    if {ac}(account) in {U}_DEPOSIT_WAIVED_CLASSES:
        return 0
    deposit = {cp}(quote_cents, {U}_DEPOSIT_PCT)
    return min(max(deposit, {U}_DEPOSIT_MIN), {U}_DEPOSIT_MAX)


def {T}_balance_due(quote_cents, account):
    """What is still to pay on a {tw} quote once the deposit is in."""
    return quote_cents - {T}_deposit(quote_cents, account)
'''.format(U=U, T=T, tw=tw, pct=pct, lo=lo, hi=hi, waived=names[0], cp=cp, ac=ac)
    return "deposits", doc, src, [("%s_balance_due" % T, (98765, "ZZ-1000"))]


def arch_surcharge(rng, T, W):
    U, tw = T.upper(), _words(T)
    cp, norm, regf = W.N["charge_pct"], W.N["norm"], W.N["region"]
    site, q = W.skin["site"], W.skin["qty_var"]
    flow = rng.choice(("A", "C"))
    f = W.N[flow]
    bands = [bname for bname, _ in (W.P["bandsA"] if flow == "A" else W.P["bandsC"])][::-1]
    base = {r: rng.randrange(4, 30) * 50 for r in W.P["regions"]}
    factor = dict(zip(bands, (100, rng.choice((135, 150, 165)), rng.choice((185, 210, 240)))))
    doc = mdoc(
        "%s surcharge." % tw.capitalize(),
        "The %s surcharge is a fixed amount by region of the %s (%s_SURCHARGE), scaled by the %s band of "
        "the quantity: %s_BAND_FACTOR_PCT percent of the fixed amount, computed as a charge. It is shown "
        "as a separate line and is not part of any quote." % (tw, site, U, f, U))
    src = '''
{base}
{factor}


def {T}_surcharge({site}_code, {q}):
    """{Tw} surcharge in cents for a {site} code as typed and a quantity."""
    region = {regf}({norm}({site}_code))
    return {cp}({U}_SURCHARGE[region], {U}_BAND_FACTOR_PCT[{f}_band({q})])
'''.format(U=U, T=T, tw=tw, Tw=tw.capitalize(), base=table("%s_SURCHARGE" % U, base),
           factor=table("%s_BAND_FACTOR_PCT" % U, factor, one_line=True), site=site, q=q, regf=regf,
           norm=norm, cp=cp, f=f)
    return "surcharge", doc, src, [("%s_surcharge" % T, (W.canon(W.P["ranges"][0][0]), W.P["step"]))]


def arch_notice(rng, T, W):
    U, tw = T.upper(), _words(T)
    dk = W.N["day_kind"]
    notice = rng.choice((1, 2, 3, 4))
    horizon = rng.choice((30, 45, 60, 90))
    doc = mdoc(
        "%s notice period." % tw.capitalize(),
        "%s needs %d regular day(s) of notice: the earliest possible day is found by counting %d regular "
        "days forward from the day after the request; weekend days and holidays of the service calendar "
        "are skipped and do not count. Bookings more than %d calendar days ahead are not accepted."
        % (tw.capitalize(), notice, notice, horizon))
    src = '''
{U}_NOTICE_REGULAR_DAYS = {notice}
{U}_BOOKING_HORIZON_DAYS = {horizon}


def {T}_earliest_day(request_day):
    """First ISO date on which {tw} can take place for a request made on `request_day`."""
    date = datetime.date.fromisoformat(request_day)
    left = {U}_NOTICE_REGULAR_DAYS
    while left > 0:
        date += datetime.timedelta(days=1)
        if {dk}(date.isoformat()) == "regular":
            left -= 1
    return date.isoformat()


def {T}_can_book(request_day, wanted_day):
    """True when {tw} can be booked for `wanted_day` by a request made on `request_day`."""
    ahead = (datetime.date.fromisoformat(wanted_day) - datetime.date.fromisoformat(request_day)).days
    return wanted_day >= {T}_earliest_day(request_day) and ahead <= {U}_BOOKING_HORIZON_DAYS
'''.format(U=U, T=T, tw=tw, notice=notice, horizon=horizon, dk=dk)
    y = W.P["year"]
    return "notice", doc, src, [("%s_can_book" % T, ("%d-05-02" % y, "%d-05-09" % y))]


PRICING = (arch_fees, arch_penalties, arch_deposits, arch_surcharge, arch_season, arch_price_points,
           arch_commissions, arch_time, arch_cost_split)
OPERATIONS = (arch_cutoffs, arch_refs, arch_eligibility, arch_workflow, arch_capacity, arch_queue,
              arch_records, arch_sla, arch_notice)
ARCHETYPES = PRICING + OPERATIONS
GROUPS = (("pricing", PRICING, ("charges", "pricing", "billing")),
          ("operations", OPERATIONS, ("handling", "desk", "process")))




def _doc_body(doc):
    """The paragraphs of an archetype docstring, without its title line and quotes."""
    return doc.split("\n\n", 1)[1].rsplit('\n"""', 1)[0]


def filler_stream(world, seed, dense=False):
    """Generator of (Module, smoke calls).

    A filler module is one topic of the skin seen from one side - its pricing or its operations -
    and holds two or three archetypes of that side. A topic therefore yields at most two modules
    and never uses an archetype twice, which keeps every generated name unique. Archetypes are
    drawn least-used first so that a listing shows all of them before it repeats one.
    """
    rng = random.Random("filler:%s" % (seed,))
    slots = [(t, g) for t in world.skin["topics"] for g in range(len(GROUPS))]
    rng.shuffle(slots)
    used = {a.__name__: 0 for a in ARCHETYPES}
    taken = set(m.name for m in world.modules)
    for topic, g in slots:
        label, group, suffixes = GROUPS[g]
        k = rng.choice((3, 3, 4) if dense else (2, 3, 3))
        ranked = sorted(group, key=lambda a: (used[a.__name__], rng.random()))
        chosen = [a for a in group if a in ranked[:k]]          # keep the group's own order
        name = "%s_%s" % (topic, rng.choice(suffixes))
        if name in taken:
            continue
        taken.add(name)
        bodies, sources, smoke = [], [], []
        for arch in chosen:
            used[arch.__name__] += 1
            _, doc, src, calls = arch(random.Random("%s:%s:%s" % (seed, topic, arch.__name__)), topic, world)
            bodies.append(_doc_body(doc))
            sources.append(("text", docstring_articles(src.strip("\n"))))
            smoke += calls
        doc = '"""%s: %s.\n\n%s\n"""' % (_words(topic).capitalize(), label, "\n\n".join(bodies))
        yield Module(name, doc, sources, core=False, role="filler"), smoke
