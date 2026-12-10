"""c01 - sanity: per-user running totals, first crossing of a limit.

What the seed changes in the RULES of the task (returned as `_rules`). Each of the four is stated
in the prompt, and each changes what a correct answer returns:
  breach_when      the comparison at the limit: `>` or `>=`
  first_position   positions counted from 0 or from 1
  order            what the result is ordered by, and which way: the position or the user name,
                   ascending or descending
  tuple            the form of a result tuple: (user, position) or (position, user)
That is 2 x 2 x 4 x 2 = 32 sets of rules (all_rules), all equally likely. Until 2026-12-09 the
family had the first two choices and no others: 4 sets, so that a season had one of only 3 besides
the public one, and a later season could draw the rules of an earlier one again.

The public instance keeps the set of rules it had before the family was widened: `>=`, positions
from 0, ordered by position ascending, (user, position) tuples. Its reference answer is, as a
text, the answer that lay in ref_public/ before 2026-12-09, so that answer is still the answer of
the PUBLIC set of rules and of no set a live seed can keep. This rests on the sequence of the
values in ORDER below: the public seed draws entry 22 of all_rules(), and "position_ascending" is
the last of the four orders for that reason. Do not change the sequence of COMPARE,
FIRST_POSITION, ORDER or TUPLE; selftest.py (check_c01_rule_sets) fails when the public instance
has other rules.

What tells two sets of rules apart: the FIXED hidden cases - the cases in front of the 22 random
ones. Their structure is the same in every instance; the seed gives them their names and the scale
of their amounts. One of them alone separates all 32 sets ("order of the result: three users"):
three users breach, in an order of positions that is neither the order of their names nor its
reverse; one of them reaches the limit exactly, one event before going above it; one of them goes
straight above it. So the four orders give four different lists; a tuple of the other form differs
in every tuple; another first position moves the user who goes straight above the limit; another
comparison moves the user who reaches the limit exactly. In the other fixed cases the users breach
in the order of their names, on purpose: those cases say nothing about what the result is ordered
by, the two cases named "order of the result" do (the self-test's control leaves these two out and
finds the pairs of rule sets that then pass each other).

Checked in build(), for every instance that is built (the build stops otherwise):
  - the reference answer of EACH of the other 31 sets of rules fails at least one fixed hidden case
    of the instance. The public instance has one of the 32 sets, and an instance of another seed
    that has the same set is thrown away and drawn again by the generator (gen.draw_task): so the
    reference answer of the public instance fails a fixed case of every instance of another seed,
    whatever the random cases hold;
  - each stored wrong answer fails at least one fixed hidden case.
selftest.py repeats the first check from outside, on the hidden cases as a tests file holds them,
for all 32 x 31 = 992 ordered pairs of sets of rules (check_c01_rule_sets).
"""
from lib import harness as H

COMPARE = (">", ">=")
FIRST_POSITION = (0, 1)
ORDER = ("position_descending", "user_ascending", "user_descending", "position_ascending")
TUPLE = ("user_position", "position_user")
# The rules of the public instance: those it had before 2026-12-09 (docstring). build() cannot know
# which seed it is given, so nothing here enforces it; selftest.py holds the public instance to it.
PUBLIC_RULES = {"breach_when": ">=", "first_position": 0, "order": "position_ascending", "tuple": "user_position"}


def all_rules():
    """Every set of rules build() can draw."""
    return [{"breach_when": op, "first_position": base, "order": order, "tuple": form}
            for op in COMPARE for base in FIRST_POSITION for order in ORDER for form in TUPLE]


REF = '''\
def first_breaches(events, limit):
    totals = {}
    breached = set()
    out = []
    for pos, (user, amount) in enumerate(events, <<BASE>>):
        totals[user] = totals.get(user, 0) + amount
        if user not in breached and totals[user] <<OP>> limit:
            breached.add(user)
            out.append(<<ITEM>>)
<<SORT>>    return out
'''

W_EVERY = '''\
def first_breaches(events, limit):
    totals = {}
    out = []
    for pos, (user, amount) in enumerate(events, <<BASE>>):
        totals[user] = totals.get(user, 0) + amount
        if totals[user] <<OP>> limit:
            out.append(<<ITEM>>)
<<SORT>>    return out
'''

W_GLOBAL = '''\
def first_breaches(events, limit):
    total = 0
    breached = set()
    out = []
    for pos, (user, amount) in enumerate(events, <<BASE>>):
        total += amount
        if user not in breached and total <<OP>> limit:
            breached.add(user)
            out.append(<<ITEM>>)
<<SORT>>    return out
'''

NAMES = ["ana", "bo", "cy", "dee", "eli", "fay", "gus", "hal", "ivy", "jo", "kit", "lu", "mo", "ned"]

CMP_WORDS = {">": "strictly greater than", ">=": "greater than or equal to"}
TUPLE_WORDS = {"user_position": "`(user, position)` tuples (the user first, then the position)",
               "position_user": "`(position, user)` tuples (the position first, then the user)"}
ORDER_WORDS = {
    "position_ascending": "Order the list by `position`, ascending: the user who breached earliest comes first.",
    "position_descending": "Order the list by `position`, descending: the user who breached latest comes first.",
    "user_ascending": "Order the list by `user`, ascending (ordinary string order, as `sorted()` gives it), "
                      "whatever the positions are.",
    "user_descending": "Order the list by `user`, descending (ordinary string order reversed: the greatest "
                       "name comes first), whatever the positions are.",
}


def source(template, rules):
    """`template` filled in for one set of rules. source(REF, rules) is the reference answer of that
    set: its text depends on the rules and on nothing else."""
    user_at = 0 if rules["tuple"] == "user_position" else 1
    key, direction = rules["order"].split("_")
    if key == "position":                       # `out` is built in ascending order of position
        sort = "" if direction == "ascending" else "    out.reverse()\n"
    else:
        sort = ("    out.sort(key=lambda item: item[%d]%s)\n"
                % (user_at, "" if direction == "ascending" else ", reverse=True"))
    return H.fill(template, BASE=rules["first_position"], OP=rules["breach_when"],
                  ITEM="(user, pos)" if user_at == 0 else "(pos, user)", SORT=sort)


def build(rng, rules=None):
    """`rules`: one of all_rules(). The generator leaves it out and the seed draws the set; the
    self-test hands in each of the 32 sets in turn. The draw is made either way, so that everything
    after it comes from the same place of the stream."""
    drawn = rng.choice(all_rules())
    rules = dict(drawn if rules is None else rules)
    assert rules in all_rules(), rules
    op, base = rules["breach_when"], rules["first_position"]
    key, direction = rules["order"].split("_")
    ref = source(REF, rules)
    fn = H.exec_source(ref)["first_breaches"]
    u = rng.sample(NAMES, 4)
    a, b, c, d = sorted(u)                      # a < b < c < d: the fixed cases below rely on it
    k = rng.choice([5, 10, 20, 25])
    lim = 10 * k

    cases = []

    def add(label, events, limit):
        cases.append({"label": label, "args": (events, limit), "want": fn(list(events), limit)})

    # The fixed cases. Outside the two "order of the result" cases the users breach in the order of
    # their names (a, then b, then c), so that those cases hold nothing about the key of the order.
    add("no events", [], lim)
    add("nobody reaches the limit", [(a, k), (b, 2 * k), (a, k)], lim)
    add("total exactly equal to the limit", [(a, 4 * k), (b, 9 * k), (a, 6 * k), (b, k)], lim)
    add("refund keeps a user below, later breach", [(a, 8 * k), (a, -3 * k), (a, 4 * k), (a, 2 * k)], lim)
    add("breach, fall back, breach again: reported once",
        [(a, 12 * k), (b, 3 * k), (a, -9 * k), (a, 9 * k), (b, 9 * k)], lim)
    add("limit 0 and an event of amount 0", [(a, 0), (b, -1), (b, 1), (c, 1)], 0)
    add("negative limit", [(b, -3 * k), (a, -k), (b, 2 * k), (c, 0)], -2 * k)
    add("single event far above", [(d, 100 * k)], lim)
    add("other users' amounts do not count", [(a, 6 * k), (b, 6 * k), (c, 6 * k)], lim)
    # b reaches the limit exactly at the first event and goes above it at the second; a goes straight
    # above it; then c. Positions in the order b, a, c under both comparisons: not a, b, c and not c, b, a.
    add("order of the result: three users, their positions neither in the order of their names nor in its reverse",
        [(b, 10 * k), (b, k), (a, 12 * k), (c, 4 * k), (c, 9 * k)], lim)
    # a reaches the limit exactly, between c and d, and goes above it after d: the comparison decides
    # whether a comes before d or after d in the order of positions (c, a, d, b or c, d, a, b).
    add("order of the result: four users, the comparison at the limit changes the order of the positions",
        [(c, 11 * k), (a, 10 * k), (d, 30 * k), (a, 2 * k), (b, 12 * k)], lim)
    fixed = list(cases)
    # The fixed cases decide the set of rules by themselves, whatever the random cases below hold:
    # the reference answer of every other set fails one of them. Checked for every instance built.
    for other in all_rules():
        if other != rules:
            assert H.failed_cases(source(REF, other), "first_breaches", fixed), \
                "c01: no fixed hidden case tells the rules %r from %r" % (rules, other)
    for i in range(22):
        users = rng.sample(NAMES, rng.randint(1, 6))
        n = rng.randint(3, 40)
        limit = rng.choice([0, k, 3 * k, 6 * k, 10 * k, -2 * k])
        ev = [(rng.choice(users), rng.choice([-3, -2, -1, 0, 1, 1, 2, 2, 3, 4, 5]) * k) for _ in range(n)]
        add("random %d" % (i + 1), ev, limit)
    assert sum(1 for c in cases if c["want"]) >= 20

    ex = [(u[0], 4 * k), (u[1], 13 * k), (u[0], 6 * k), (u[1], -3 * k), (u[0], k), (u[1], 2 * k)]
    prompt = (
        "Write a Python function `first_breaches(events, limit)`.\n\n"
        "`events` is a list of `(user, amount)` tuples in chronological order. `user` is a string and "
        "`amount` is an integer that may be negative (a refund) or zero. Every user has a running total "
        "that starts at 0 and changes by `amount` on each of that user's own events. A user *breaches* "
        "the first time their running total is %s `limit` immediately after one of their events. "
        "`limit` is an integer and may be zero or negative.\n\n"
        "Return a list of %s, one for every user who ever breaches, where "
        "`position` is the %d-based position in `events` of the event that caused that user's FIRST "
        "breach. %s A user appears at most once, even if their "
        "total later drops and crosses the limit again. Return `[]` if nobody breaches.\n\n"
        "Example: `first_breaches(%r, %d)` returns `%r`.\n\n"
        % (CMP_WORDS[op], TUPLE_WORDS[rules["tuple"]], base, ORDER_WORDS[rules["order"]], ex, lim, fn(ex, lim))
    ) + H.footer_python("`first_breaches`")

    asserts = H.py_prelude() + H.cases_block("first_breaches", cases)
    other_op = ">=" if op == ">" else ">"
    other_key = "user" if key == "position" else "position"
    other_dir = "descending" if direction == "ascending" else "ascending"
    other_form = "position_user" if rules["tuple"] == "user_position" else "user_position"
    said = lambda order: order.replace("_", ", ")

    def with_rule(**changed):                   # the reference answer of a set with one rule changed
        return source(REF, dict(rules, **changed))

    wrong = [
        {"label": "boundary", "why": "wrong comparison at the limit (%s instead of %s)" % (other_op, op),
         "text": with_rule(breach_when=other_op)},
        {"label": "index_base", "why": "position counted from %d instead of %d" % (1 - base, base),
         "text": with_rule(first_position=1 - base)},
        {"label": "every_breach", "why": "reports every event above the limit, not the first per user",
         "text": source(W_EVERY, rules)},
        {"label": "global_total", "why": "one running total shared by all users",
         "text": source(W_GLOBAL, rules)},
        {"label": "order_reversed", "why": "result ordered by %s instead of %s"
         % (said("%s_%s" % (key, other_dir)), said(rules["order"])),
         "text": with_rule(order="%s_%s" % (key, other_dir))},
        {"label": "order_by_other_key", "why": "result ordered by %s instead of %s"
         % (said("%s_%s" % (other_key, direction)), said(rules["order"])),
         "text": with_rule(order="%s_%s" % (other_key, direction))},
        {"label": "order_by_other_key_reversed", "why": "result ordered by %s instead of %s"
         % (said("%s_%s" % (other_key, other_dir)), said(rules["order"])),
         "text": with_rule(order="%s_%s" % (other_key, other_dir))},
        {"label": "tuple_swapped", "why": "result tuples as %s instead of %s"
         % (TUPLE_WORDS[other_form].split(" tuples")[0], TUPLE_WORDS[rules["tuple"]].split(" tuples")[0]),
         "text": with_rule(tuple=other_form)},
    ]
    assert all(w["text"] != ref for w in wrong)
    for w in wrong:                             # caught by the fixed cases, not by the draw of the random ones
        assert H.failed_cases(w["text"], "first_breaches", fixed), \
            "c01: no fixed hidden case fails the wrong answer %s" % w["label"]
    return {"title": "Quota ledger: first breach per user", "group": "algorithmic", "category": "simulation",
            "difficulty": 1,
            "measures": "sanity: per-key running state, boundary comparison, index base, output order and tuple form",
            "prompt": prompt, "verify_type": "python", "data": {"asserts": asserts},
            "ref": ref, "wrong": wrong, "_rules": dict(rules)}
