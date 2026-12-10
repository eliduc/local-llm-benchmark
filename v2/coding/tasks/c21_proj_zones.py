"""c21 - bug-fix project: shipping quotes; one defect in a module the failing test never names.

What the seed changes in the RULES of the package (returned as `_rules`), all three of them in
shipcalc/zones.py - the file that carries the defect and that a repair has to return:
  no_match      a postcode that matches no prefix raises LookupError, raises ValueError, or belongs
                to DEFAULT_ZONE (the last lines of the defective function, which a repair has to
                write again)
  normalise     what a postcode loses before it is compared: whitespace only; whitespace and
                hyphens; everything that is not a letter or a digit; everything that is not a digit
  not_a_string  a postcode that is not a str is converted with str(), raises TypeError, or raises
                ValueError
3 x 4 x 3 = 36 sets of rules (all_rules); the docstrings of zones.py state them. The three choices
are drawn independently, so every set is as likely as any other. (Until 2026-12-09 the family had
6 sets: two no-match rules and three normalise rules.) The seed also draws the prefix table, the
rates and the surcharges, which the returned file and the shown test hold as data.

A repair written for one set of rules fails the hidden test of every other set, and that does not
rest on the random part of the hidden test. Every instance holds a FIXED group of eight hidden
cases (`FIXED` in the hidden test; fixed_cases below).

The first case (LOOKUP_CASE) is about the defect and about no rule: a postcode of digits that
begins with the deepest prefix of the table. Its zone is the same under all 36 sets of rules, so
it tells no two sets apart. It stands first so that an answer that still returns the zone of a
shorter prefix fails HERE and not at a case that is named for a rule: the reason the grader
gives then names the longest prefix and shows the postcode. (An answer with another wrong lookup
can pass this one postcode; the random part of the hidden test is there for it.)

Each of the seven other cases is there for one of the three choices:
  normalise     four postcodes with one character put inside - a blank, a hyphen, a dot, a letter:
                the zone says whether normalise() removed it;
  no_match      two postcodes that match no prefix under any of the four normalise rules: an error
                class, or the default zone;
  not_a_string  one postcode handed in as an int: its zone, or an error class.
A case of these seven that expects the zone of the DEEPEST prefix needs the longest prefix as well
as its rule: the blank case under every set, the hyphen, dot and letter cases under the rules
that remove that character, and the int case where an int is converted. (All four normalise rules
remove a blank, so the blank case tells no two sets apart either; it is there for a normalise()
that was written again and keeps blanks.) The first case stands before them, so their labels are
the first failure only of an answer that does find the longest prefix.

Two sets of rules differ in at least one choice, so their answers differ on at least one of the
seven cases. build() checks this for the instance it builds, before anything is written: it writes
the repaired zones.py of each of the 35 other sets of rules with the tables of this instance, runs
it on the eight cases and stops the build unless it passes the first case and fails one of the
seven; the instance's own repair must pass all eight. selftest.py repeats the comparison for all
36 x 35 ordered pairs of rule sets.

Stored for every instance. Wrong answers: the defective file and three repairs that do not find
the longest prefix (LOOKUP_WRONG); three repairs that do find it and carry one rule of another set
(the no-match rule, normalise(), the rule for a postcode that is not a str). build() runs each of
them on the fixed cases: each of the first four must fail the first case, each of the last three
must pass the first case and fail one of the seven. One other correct answer: a repair that tries
the longest slice of the postcode first; build() runs the whole hidden test on it, and it must
pass.
"""
from lib import harness as H

NO_MATCH = ("lookup_error", "value_error", "default_zone")
NORMALISE = ("whitespace", "whitespace_hyphens", "letters_digits", "digits")
NOT_A_STRING = ("converted", "type_error", "value_error")
RULE_CHOICES = (("no_match", NO_MATCH), ("normalise", NORMALISE), ("not_a_string", NOT_A_STRING))


def all_rules():
    """Every set of rules build() can draw: 3 x 4 x 3 = 36."""
    return [{"no_match": m, "normalise": n, "not_a_string": s} for m in NO_MATCH for n in NORMALISE for s in NOT_A_STRING]


NORM_DOC = {
    "whitespace": "Upper-case and remove all whitespace, nothing else: ' 90 21ab ' -> '9021AB'.",
    "whitespace_hyphens": "Upper-case and remove all whitespace and all hyphens, nothing else: ' 90-21 ab ' -> '9021AB'.",
    "letters_digits": "Upper-case and keep only letters and digits: ' 90-21.ab ' -> '9021AB'.",
    "digits": "Keep only the digits 0 to 9, nothing else: ' 90-21.ab ' -> '9021'.",
}
# %s: the postcode as a str (TYPE_TEXT)
NORM_CODE = {
    "whitespace": '"".join(%s.split()).upper()',
    "whitespace_hyphens": '"".join(%s.split()).replace("-", "").upper()',
    "letters_digits": '"".join(ch for ch in %s if ch.isalnum()).upper()',
    "digits": '"".join(ch for ch in %s if ch in "0123456789")',
}
# the same four rules, written another way, for the model of the hidden test
NORM_MODEL = {
    "whitespace": '"".join(code.upper().split())',
    "whitespace_hyphens": '"".join(code.upper().replace("-", " ").split())',
    "letters_digits": '"".join(c for c in code.upper() if c.isalnum())',
    "digits": 're.sub("[^0-9]", "", code)',
}
TYPE_DOC = {
    "converted": "A postcode that is not a str is converted with str() first: 9021 -> '9021'.",
    "type_error": "A postcode that is not a str raises TypeError: 9021 is refused, '9021' is a postcode.",
    "value_error": "A postcode that is not a str raises ValueError: 9021 is refused, '9021' is a postcode.",
}
TYPE_LINES = {
    "converted": "",
    "type_error": '    if not isinstance(postcode, str):\n'
                  '        raise TypeError("a postcode must be a str, not %s" % type(postcode).__name__)\n',
    "value_error": '    if not isinstance(postcode, str):\n'
                   '        raise ValueError("a postcode must be a str, not %s" % type(postcode).__name__)\n',
}
TYPE_TEXT = {"converted": "str(postcode)", "type_error": "postcode", "value_error": "postcode"}
# the error class of a rule that raises (a no-match rule, or the rule for a postcode that is not a str)
ERROR = {"lookup_error": "LookupError", "value_error": "ValueError", "type_error": "TypeError"}
MISS_DOC = {"lookup_error": "Raises LookupError if no prefix matches.",
            "value_error": "Raises ValueError if no prefix matches.",
            "default_zone": "A postcode that matches no prefix belongs to DEFAULT_ZONE: no error is raised for it."}
MISS_LINE = {"lookup_error": '    raise LookupError("no delivery zone for %r" % code)\n',
             "value_error": '    raise ValueError("no delivery zone for %r" % code)\n',
             "default_zone": "    return DEFAULT_ZONE\n"}
# what a wrong answer with one rule of another set does, in words (the manifest of the wrong answers)
RULE_SAID = {"lookup_error": "raises LookupError", "value_error": "raises ValueError", "default_zone": "returns DEFAULT_ZONE",
             "whitespace": "removes whitespace only", "whitespace_hyphens": "removes whitespace and hyphens",
             "letters_digits": "keeps letters and digits", "digits": "keeps digits only",
             "converted": "converts it with str()", "type_error": "raises TypeError"}
# the label of the first fixed hidden case: the longest prefix, and no rule of zones.py
LOOKUP_CASE = "fixed, longest prefix: a postcode of digits"
# the stored wrong answers that leave the lookup wrong: each must fail the first fixed case
LOOKUP_WRONG = ("unchanged", "special_case_shown_postcode", "tries_three_two_one", "sorted_by_length_ascending")

INIT = '''\
"""shipcalc - shipping quotes for parcels.

Public API:

    quote(postcode, grams, longest_side_cm=0) -> dict
        {"zone": str, "base": int, "surcharges": [(name, cents), ...], "total": int}   (all money in cents)

A quote is built in three steps: the postcode decides the delivery zone (zones.py), zone and
weight decide the base rate (rates.py), and surcharges are added on top (surcharges.py).
"""
from .quote import quote

__all__ = ["quote"]
'''

ZONES = '''\
"""Postcode prefixes -> delivery zones."""

# prefix -> zone. Prefixes nest: a longer prefix refines a shorter one.
ZONE_PREFIXES = <<PREFIXES>>

REMOTE_ZONES = <<REMOTE>>
<<DEFAULT_CONST>>
def normalise(postcode):
    """<<NORM_DOC>>

    <<TYPE_DOC>>
    """
<<TYPE_LINES>>    return <<NORM_CODE>>


def zone_for(postcode):
    """Return the zone of the LONGEST prefix in ZONE_PREFIXES that the postcode starts with.

    <<MISS_DOC>>
    """
    code = normalise(postcode)
<<BODY>>'''

ZONES_GOOD_T = '''\
    best = None
    for prefix in ZONE_PREFIXES:
        if code.startswith(prefix) and (best is None or len(prefix) > len(best)):
            best = prefix
    if best is None:
    <<MISS_LINE>>    return ZONE_PREFIXES[best]
'''
ZONES_BAD_T = '''\
    for prefix in sorted(ZONE_PREFIXES):
        if code.startswith(prefix):
            return ZONE_PREFIXES[prefix]
<<MISS_LINE>>'''
# another correct repair (stored as an accepted answer): the longest slice of the postcode first
ZONES_ALT_T = '''\
    for size in range(len(code), 0, -1):
        if code[:size] in ZONE_PREFIXES:
            return ZONE_PREFIXES[code[:size]]
<<MISS_LINE>>'''

RATES = '''\
"""Base rates by zone and weight."""

# zone -> [(weight limit in grams, price in cents), ...] in ascending order of the limit
BRACKETS = <<BRACKETS>>

# zone -> price in cents for every STARTED kilogram above the last bracket
EXTRA_PER_KG = <<EXTRA>>


def base_rate(zone, grams):
    """Price of the first bracket whose limit is >= grams.

    A parcel heavier than the last bracket pays that bracket's price plus EXTRA_PER_KG for
    every started kilogram above its limit. Raises ValueError for a weight that is not positive.
    """
    if grams <= 0:
        raise ValueError("weight must be positive")
    table = BRACKETS[zone]
    for limit, cents in table:
        if grams <= limit:
            return cents
    limit, cents = table[-1]
    started_kg = (grams - limit + 999) // 1000
    return cents + EXTRA_PER_KG[zone] * started_kg
'''

SURCHARGES = '''\
"""Surcharges added on top of the base rate."""
from .zones import REMOTE_ZONES

OVERSIZE_CM = <<OVERSIZE_CM>>        # longest side above this is oversize
OVERSIZE_FEE = <<OVERSIZE_FEE>>
REMOTE_FEE = <<REMOTE_FEE>>
FUEL_PERCENT = <<FUEL>>


def surcharges(zone, base, longest_side_cm):
    """List of (name, cents) in this order: 'oversize', 'remote', 'fuel' (only those that apply).

    The fuel surcharge is FUEL_PERCENT percent of the base rate plus the other surcharges,
    rounded half up to a whole cent; it always applies.
    """
    out = []
    if longest_side_cm > OVERSIZE_CM:
        out.append(("oversize", OVERSIZE_FEE))
    if zone in REMOTE_ZONES:
        out.append(("remote", REMOTE_FEE))
    subtotal = base + sum(cents for _, cents in out)
    out.append(("fuel", (subtotal * FUEL_PERCENT + 50) // 100))
    return out
'''

QUOTE = '''\
"""Putting a quote together."""
from .rates import base_rate
from .surcharges import surcharges
from .zones import zone_for


def quote(postcode, grams, longest_side_cm=0):
    zone = zone_for(postcode)
    base = base_rate(zone, grams)
    extra = surcharges(zone, base, longest_side_cm)
    return {"zone": zone, "base": base, "surcharges": extra,
            "total": base + sum(cents for _, cents in extra)}
'''

VISIBLE = '''\
"""Run with: python test_shipcalc.py"""
from shipcalc import quote


def test_plain_quote():
    q = quote(<<PLAIN_CODE>>, <<PLAIN_G>>)
    assert q["zone"] == <<PLAIN_ZONE>>, "zone %r" % q["zone"]
    assert q["total"] == <<PLAIN_TOTAL>>, "total %r" % q["total"]


def test_refined_prefix():
    q = quote(<<NEST_CODE>>, <<NEST_G>>)
    assert q["zone"] == <<NEST_ZONE>>, "zone for <<NEST_RAW>>: got %r, want %r" % (q["zone"], <<NEST_ZONE>>)
    assert q["total"] == <<NEST_TOTAL>>, "total %r" % q["total"]


<<UNKNOWN_TEST>>''' + H.VISIBLE_RUNNER

UNKNOWN_RAISES = '''\
def test_unknown_postcode():
    try:
        quote(<<BAD_CODE>>, 500)
    except <<ERROR>>:
        return
    raise AssertionError("<<ERROR>> expected")
'''
UNKNOWN_DEFAULT = '''\
def test_unknown_postcode():
    q = quote(<<BAD_CODE>>, 500)
    assert q["zone"] == <<DEFAULT>>, "zone %r" % q["zone"]
    assert q["total"] == <<BAD_TOTAL>>, "total %r" % q["total"]
'''

# the head of the hidden test: the tables and an independent model of the package. build() runs
# this part by itself (without the two imports of the package) as its oracle for the shown test.
HIDDEN_MODEL = '''\
import random
import re
from shipcalc import quote
from shipcalc.zones import zone_for

PREFIXES = <<PREFIXES>>
REMOTE = <<REMOTE>>
BRACKETS = <<BRACKETS>>
EXTRA = <<EXTRA>>
OVERSIZE_CM, OVERSIZE_FEE, REMOTE_FEE, FUEL = <<OVERSIZE_CM>>, <<OVERSIZE_FEE>>, <<REMOTE_FEE>>, <<FUEL>>


def want_zone(code):
    code = <<NORM_MODEL>>
    hits = [p for p in PREFIXES if code.startswith(p)]
    return PREFIXES[max(hits, key=len)] if hits else <<DEFAULT>>


def want_quote(code, grams, side):
    zone = want_zone(code)
    base = None
    for limit, cents in BRACKETS[zone]:
        if grams <= limit:
            base = cents
            break
    if base is None:
        limit, cents = BRACKETS[zone][-1]
        base = cents + EXTRA[zone] * -(-(grams - limit) // 1000)
    extra = []
    if side > OVERSIZE_CM:
        extra.append(("oversize", OVERSIZE_FEE))
    if zone in REMOTE:
        extra.append(("remote", REMOTE_FEE))
    sub = base + sum(c for _, c in extra)
    extra.append(("fuel", (sub * FUEL + 50) // 100))
    return {"zone": zone, "base": base, "surcharges": extra, "total": base + sum(c for _, c in extra)}


def norm(q):
    return {"zone": q["zone"], "base": q["base"], "surcharges": [tuple(x) for x in q["surcharges"]], "total": q["total"]}


'''
HIDDEN_CHECKS = '''\
# The fixed cases: (label, argument of zone_for, "zone" or "raises", the zone or the name of the error class).
# The first asks for the longest prefix and for no rule of zones.py: an answer with a wrong lookup fails here.
# Each of the others is there for one rule - what normalise() removes, what a postcode without a prefix gets, what
# a postcode that is not a str gets -; where such a case expects the zone of the deepest prefix it needs the longest
# prefix as well. None of them depends on the random part below. A failure names the case and shows the call.
FIXED = <<FIXED>>
ERRORS = {"LookupError": LookupError, "ValueError": ValueError, "TypeError": TypeError}
for label, arg, kind, want in FIXED:
    what = "%s: zone_for(%r)" % (label, arg)
    if kind == "raises":
        check_raises(ERRORS[want], lambda: zone_for(arg), what)
        continue
    try:
        got = zone_for(arg)
    except Exception as e:
        raise AssertionError("%s: expected the zone %r, got %s" % (what, want, type(e).__name__)) from None
    check_eq(got, want, what)

rng = random.Random(<<SEED>>)
tails = ["", "7", "42", "AB", "9ZX", "001", "5 KL", "x1"]
# every prefix of the table, with every kind of tail: the zone must be the one of the longest prefix
for prefix in sorted(PREFIXES):
    for tail in tails:
        code = prefix + tail
        check_eq(zone_for(code), want_zone(code), "zone_for(%r)" % code)
        check_eq(zone_for(" " + code.lower() + " "), want_zone(code), "zone_for with spaces and lower case (%r)" % code)
# other characters inside a postcode: normalise() removes what its docstring names, and nothing else
for prefix in sorted(PREFIXES):
    for mark in ("-", ".", "/", " - ", "x"):
        code = prefix[:1] + mark + prefix[1:] + "7"
        check_eq(zone_for(code), want_zone(code), "zone_for(%r)" % code)
        check_eq(norm(quote(code, 800, 0)), want_quote(code, 800, 0), "quote(%r, 800, 0)" % code)
# a postcode that is not a str: what the docstring of normalise() says of it
for prefix in sorted(PREFIXES):
    number = int(prefix + "42")
    <<NUMBER_CHECK>>
weights = [1, 250, 500, 501, 999, 1000, 1001, 2000, 4999, 5000, 5001, 9999, 12000, 30000, 30001, 31000, 31001, 45500]
for _ in range(400):
    code = rng.choice(sorted(PREFIXES)) + rng.choice(tails)
    grams = rng.choice(weights + [rng.randint(1, 60000)])
    side = rng.choice([0, 30, OVERSIZE_CM - 1, OVERSIZE_CM, OVERSIZE_CM + 1, 300])
    check_eq(norm(quote(code, grams, side)), want_quote(code, grams, side), "quote(%r, %d, %d)" % (code, grams, side))
check_eq(norm(quote("  %s  " % sorted(PREFIXES)[0].lower(), 700)), want_quote(sorted(PREFIXES)[0], 700, 0), "quote with default side")
for bad in <<BAD_CODES>>:
    <<BAD_CHECK>>
check_raises(ValueError, lambda: quote(sorted(PREFIXES)[0], 0), "zero weight")
'''
HIDDEN = HIDDEN_MODEL + HIDDEN_CHECKS
NUMBER_CHECK = {
    "converted": 'check_eq(norm(quote(number, 800)), want_quote(str(number), 800, 0), '
                 '"quote(%r, 800): a postcode that is not a str is converted with str()" % number)',
    "type_error": 'check_raises(TypeError, lambda: quote(number, 800), "quote(%r, 800): a postcode that is not a str" % number)',
    "value_error": 'check_raises(ValueError, lambda: quote(number, 800), "quote(%r, 800): a postcode that is not a str" % number)',
}


def zones_file(data, rules, body_t=ZONES_GOOD_T):
    """The text of shipcalc/zones.py for the tables `data` under the set of rules `rules`. `body_t` is the body of
    zone_for after its first line: the repaired one, the defective one, or the one of a stored answer."""
    default = rules["no_match"] == "default_zone"
    return H.fill(
        ZONES, PREFIXES=repr(data["prefixes"]), REMOTE=data["remote"],
        DEFAULT_CONST="\n# the zone of every postcode that matches no prefix\nDEFAULT_ZONE = %r\n" % data["default_zone"]
        if default else "\n",
        NORM_DOC=NORM_DOC[rules["normalise"]], TYPE_DOC=TYPE_DOC[rules["not_a_string"]],
        TYPE_LINES=TYPE_LINES[rules["not_a_string"]],
        NORM_CODE=NORM_CODE[rules["normalise"]] % TYPE_TEXT[rules["not_a_string"]],
        MISS_DOC=MISS_DOC[rules["no_match"]], BODY=H.fill(body_t, MISS_LINE=MISS_LINE[rules["no_match"]]))


def normalised(rule, text):
    """The generator's own model of normalise(): the str `text` as the rule `rule` leaves it. Written a third way -
    neither the code of the package (NORM_CODE) nor the model of the hidden test (NORM_MODEL)."""
    if rule == "digits":
        return "".join(c for c in text if c in "0123456789")
    kept = {"whitespace": lambda c: not c.isspace(), "whitespace_hyphens": lambda c: not c.isspace() and c != "-",
            "letters_digits": lambda c: c.isalnum()}[rule]
    return "".join(c for c in text.upper() if kept(c))


def expected(rules, data, arg):
    """What zone_for(arg) has to do under the set of rules `rules` with the tables `data`, by the generator's own
    model: ("zone", its name) or ("raises", the name of the error class)."""
    if not isinstance(arg, str):
        if rules["not_a_string"] != "converted":
            return ("raises", ERROR[rules["not_a_string"]])
        arg = str(arg)
    code = normalised(rules["normalise"], arg)
    hits = [p for p in data["prefixes"] if code.startswith(p)]
    if hits:
        return ("zone", data["prefixes"][max(hits, key=len)])
    if rules["no_match"] == "default_zone":
        return ("zone", data["default_zone"])
    return ("raises", ERROR[rules["no_match"]])


def fixed_cases(rules, data):
    """The fixed group of hidden cases of an instance: [(label, argument of zone_for, "zone" or "raises", the zone
    or the name of the error class)], eight cases.

    The arguments follow from the tables alone: they are the same for every set of rules. `fixed_target` is a
    postcode of digits whose zone is not the zone of its first character alone (the deepest prefix of the
    four-level chain and one more digit); `fixed_free` is a digit that begins no prefix.

    The first case (LOOKUP_CASE) is `fixed_target` itself. Every normalise rule leaves a str of digits as it is,
    so its zone is that of the deepest prefix under all 36 sets of rules: the case is about the lookup alone, and
    an answer that returns the zone of a shorter prefix fails it before any other case.

    Each of the seven others is there for ONE of the three choices: a normalise case is a str that matches a
    prefix whatever is removed; a no-match case is a str that matches no prefix under any of the four normalise
    rules; the last case is an int whose digits match under all of them. So the reference answers of two
    different sets of rules differ on at least one of the seven (build() runs them; selftest.py does it for
    every pair). Where one of the seven expects the zone of the deepest prefix - the character is removed, the
    int is converted - it needs the longest prefix too; that is why the first case stands before them."""
    target, free = data["fixed_target"], data["fixed_free"]
    head, rest = target[:1], target[1:]
    cases = [(LOOKUP_CASE, target),
             ("fixed, normalise: a blank inside the postcode", head + " " + rest),
             ("fixed, normalise: a hyphen inside the postcode", head + "-" + rest),
             ("fixed, normalise: a dot inside the postcode", head + "." + rest),
             ("fixed, normalise: a letter inside the postcode", head + "x" + rest),
             ("fixed, no match: no prefix begins with the first character", free + "123"),
             ("fixed, no match: the empty postcode", ""),
             ("fixed, not a string: the postcode as an int", int(target))]
    return [(label, arg) + expected(rules, data, arg) for label, arg in cases]


def failed_fixed(zones_source, cases):
    """The labels of the fixed cases that the zones.py text `zones_source` fails, run in this process the way the
    hidden test runs them: a zone is compared with ==, an error is matched by its class (a subclass passes)."""
    ns = {"__name__": "shipcalc.zones"}
    exec(compile(zones_source, "<shipcalc/zones.py>", "exec"), ns)
    errors = {"LookupError": LookupError, "ValueError": ValueError, "TypeError": TypeError}
    failed = []
    for label, arg, kind, want in cases:
        try:
            got = ns["zone_for"](arg)
            ok = kind == "zone" and got == want
        except Exception as e:                  # noqa: BLE001 - what the answer raised is the result
            ok = kind == "raises" and isinstance(e, errors[want])
        if not ok:
            failed.append(label)
    return failed


def build(rng, rules=None):
    """The instance of the stream `rng`. gen.py calls build(rng).

    `rules` - one of all_rules() - puts that set of rules in the place of the drawn one. Every draw is made all the
    same, so the tables, the postcodes of the shown test and the seed of the hidden test are those of the stream,
    whatever the rules: selftest.py builds the 36 sets of rules from one stream this way and holds them against
    one another."""
    digits = "0123456789"
    zones = ["A", "B", "C", "D"]
    while True:
        roots = rng.sample(digits[1:], 4)                   # four top-level prefixes
        prefixes = {}
        chains = []
        for i, r in enumerate(roots):
            depth = [3, 4, 2, 1][i]                         # chains of nested prefixes of different depth
            p, chain = r, [r]
            for _ in range(depth - 1):
                p += rng.choice(digits)
                chain.append(p)
            sib = r + rng.choice([d for d in digits if not chain[1:] or d != chain[1][1]])
            for q in chain + ([sib] if depth > 1 else []):
                prefixes[q] = rng.choice(zones)
            chains.append(chain)
        # along every chain the zone must change at every level, otherwise a wrong lookup would not show
        ok = all(prefixes[c[k]] != prefixes[c[k + 1]] for c in chains for k in range(len(c) - 1))
        ok = ok and all(prefixes[c[0]] != prefixes[c[-1]] for c in chains if len(c) > 1)
        if ok and len(set(prefixes.values())) == 4:
            break
    prefixes = dict(sorted(prefixes.items(), key=lambda kv: (kv[0][0], rng.random())))   # no helpful ordering
    remote = sorted(rng.sample(zones, 1))
    brackets, extra = {}, {}
    for z in zones:
        base = rng.randrange(390, 900, 10)
        brackets[z] = [(500, base), (1000, base + rng.randrange(100, 300, 10)), (5000, base + rng.randrange(400, 900, 10)),
                       (30000, base + rng.randrange(1200, 2500, 10))]
        extra[z] = rng.randrange(60, 200, 5)
    consts = dict(OVERSIZE_CM=rng.choice([100, 120, 150]), OVERSIZE_FEE=rng.randrange(600, 1500, 50),
                  REMOTE_FEE=rng.randrange(300, 800, 50), FUEL=rng.choice([4, 6, 7, 9]))
    fill = dict(PREFIXES=repr(prefixes), REMOTE="{%s}" % ", ".join(repr(z) for z in remote),
                BRACKETS=repr(brackets), EXTRA=repr(extra), **consts)
    drawn = {name: rng.choice(values) for name, values in RULE_CHOICES}      # three independent draws: 36 sets, equally likely
    default_zone = rng.choice(zones)
    if rules is None:
        rules = drawn
    assert rules in all_rules(), "c21: not a set of rules of this family: %r" % (rules,)
    rules = dict(rules)
    no_match, raises = rules["no_match"], rules["no_match"] != "default_zone"
    default = "None" if raises else repr(default_zone)       # what the model of the hidden test answers for no match
    model = dict(NORM_MODEL=NORM_MODEL[rules["normalise"]], DEFAULT=default)
    free = [d for d in digits if d not in roots]
    # chains[1] is the chain of four levels: its deepest prefix and its first character alone lie in different zones
    data = {"prefixes": prefixes, "remote": fill["REMOTE"], "default_zone": default_zone,
            "fixed_target": chains[1][-1] + "7", "fixed_free": free[-1]}
    assert prefixes[chains[1][-1]] != prefixes[chains[1][0]] and len(chains[1][-1]) == 4, chains
    ZONES_GOOD = H.fill(ZONES_GOOD_T, MISS_LINE=MISS_LINE[no_match])
    ZONES_BAD = H.fill(ZONES_BAD_T, MISS_LINE=MISS_LINE[no_match])

    fixed = {
        "shipcalc/__init__.py": INIT,
        "shipcalc/zones.py": zones_file(data, rules),
        "shipcalc/rates.py": H.fill(RATES, BRACKETS=fill["BRACKETS"], EXTRA=fill["EXTRA"]),
        "shipcalc/surcharges.py": H.fill(SURCHARGES, **consts),
        "shipcalc/quote.py": QUOTE,
    }
    # The fixed hidden cases, and what they are there for: the repaired file of this instance passes them, and the
    # repaired file of EVERY other set of rules - with the tables of this instance, so that only the rules differ -
    # passes the first of them (it finds the longest prefix) and fails at least one of the seven others.
    cases = fixed_cases(rules, data)
    assert cases[0][0] == LOOKUP_CASE and cases[0][2:] == ("zone", prefixes[chains[1][-1]]), cases[0]
    own = failed_fixed(fixed["shipcalc/zones.py"], cases)
    assert not own, "c21: the repaired zones.py of %r fails its own fixed cases: %s" % (rules, own)
    for other in all_rules():
        if other != rules:
            failed = failed_fixed(zones_file(data, other), cases)
            assert failed and LOOKUP_CASE not in failed, \
                "c21: the fixed hidden cases of %r do not tell it from %r by a rule: %s" % (rules, other, failed)
    # the generator's own oracle for the numbers shown in the visible test
    ns = {}
    exec(H.fill(HIDDEN_MODEL.replace("from shipcalc import quote\n", "").replace("from shipcalc.zones import zone_for\n", ""),
                **model, **fill), ns)
    plain = chains[3][0] + "55"
    nest_chain = chains[0]                                   # depth 3: the visible test uses its deepest prefix
    nest_raw = nest_chain[-1] + "1"
    nest_code = nest_raw[:2] + " " + nest_raw[2:].lower() + "a"
    # postcodes without a prefix: those of the three that match none under the normalise rule of this instance
    # (when only digits are kept, "X" and a first digit is a postcode of that digit)
    bad_codes = [c for c in (free[0] + "123", "X" + roots[0], "")
                 if not any(normalised(rules["normalise"], c).startswith(p) for p in prefixes)]
    assert bad_codes[0] == free[0] + "123" and "" in bad_codes, bad_codes
    pg, ng = 750, 1200
    if raises:
        unknown = H.fill(UNKNOWN_RAISES, BAD_CODE=repr(bad_codes[0]), ERROR=ERROR[no_match])
    else:
        unknown = H.fill(UNKNOWN_DEFAULT, BAD_CODE=repr(bad_codes[0]), DEFAULT=default,
                         BAD_TOTAL=ns["want_quote"](bad_codes[0], 500, 0)["total"])
    fixed["test_shipcalc.py"] = H.fill(
        VISIBLE, UNKNOWN_TEST=unknown, PLAIN_CODE=repr(plain), PLAIN_G=pg, PLAIN_ZONE=repr(ns["want_zone"](plain)),
        PLAIN_TOTAL=ns["want_quote"](plain, pg, 0)["total"], NEST_CODE=repr(nest_code), NEST_G=ng, NEST_RAW=nest_code,
        NEST_ZONE=repr(ns["want_zone"](nest_code)), NEST_TOTAL=ns["want_quote"](nest_code, ng, 0)["total"])
    bad_check = ('check_raises(%s, lambda: quote(bad, 500), "unknown postcode %%r" %% bad)' % ERROR[no_match] if raises else
                 'check_eq(norm(quote(bad, 500)), want_quote(bad, 500, 0), "postcode without a prefix %r" % bad)')
    hidden = H.fill(HIDDEN, SEED=rng.randrange(1, 10 ** 9), BAD_CODES=repr(bad_codes), BAD_CHECK=bad_check,
                    NUMBER_CHECK=NUMBER_CHECK[rules["not_a_string"]],
                    FIXED="[\n%s]" % "".join("    %r,\n" % (case,) for case in cases), **model, **fill)

    buggy_zones = H.swap(fixed["shipcalc/zones.py"], ZONES_GOOD, ZONES_BAD)
    special = H.swap(buggy_zones, "    for prefix in sorted(ZONE_PREFIXES):\n",
                     "    if code.startswith(%r):\n        return %r\n    for prefix in sorted(ZONE_PREFIXES):\n"
                     % (nest_chain[-1], prefixes[nest_chain[-1]]))
    three = H.swap(buggy_zones, ZONES_BAD, '''\
    for size in (3, 2, 1):
        if code[:size] in ZONE_PREFIXES:
            return ZONE_PREFIXES[code[:size]]
''' + MISS_LINE[no_match])
    exact = H.swap(buggy_zones, ZONES_BAD, '''\
    for prefix in sorted(ZONE_PREFIXES, key=len):
        if code.startswith(prefix):
            return ZONE_PREFIXES[prefix]
''' + MISS_LINE[no_match])
    wrong_fixes = [
        ("special_case_shown_postcode", "hard-codes the prefix used by the shown test", {"shipcalc/zones.py": special}),
        ("tries_three_two_one", "looks up the first 3, 2, 1 characters only: misses longer prefixes", {"shipcalc/zones.py": three}),
        ("sorted_by_length_ascending", "sorts by length but still returns the SHORTEST match", {"shipcalc/zones.py": exact}),
    ]
    # the repair with one rule of another set: the next value of that choice, the two other choices as they are
    for name, values, label, what in (
            ("no_match", NO_MATCH, "longest_prefix_other_no_match_rule", "for a postcode without a prefix it"),
            ("normalise", NORMALISE, "longest_prefix_other_normalise_rule", "its normalise()"),
            ("not_a_string", NOT_A_STRING, "longest_prefix_other_string_rule", "for a postcode that is not a str it")):
        other = dict(rules, **{name: values[(values.index(rules[name]) + 1) % len(values)]})
        wrong_fixes.append((label, "finds the longest prefix, but carries one rule of another set of rules: %s %s, where this "
                            "package %s" % (what, RULE_SAID[other[name]], RULE_SAID[rules[name]]),
                            {"shipcalc/zones.py": zones_file(data, other)}))
    # every stored wrong answer fails a fixed case. One that leaves the lookup wrong fails the FIRST case, so that the
    # grader's reason names the longest prefix; one that carries a rule of another set passes the first and fails later
    for label, _, files in [("unchanged", "", {"shipcalc/zones.py": buggy_zones})] + wrong_fixes:
        failed = failed_fixed(files["shipcalc/zones.py"], cases)
        assert failed, "c21: the wrong answer %s passes the fixed hidden cases" % label
        assert (failed[0] == LOOKUP_CASE) == (label in LOOKUP_WRONG), \
            "c21: the wrong answer %s: the first fixed case it fails is %r" % (label, failed[0])
    task = H.project_task(
        package="shipcalc", test_file="test_shipcalc.py", fixed=fixed,
        bugs=[("shipcalc/zones.py", ZONES_GOOD, ZONES_BAD)], hidden_body=hidden,
        intro="`test_refined_prefix` fails; the other two tests pass.",
        order=["shipcalc/__init__.py", "shipcalc/quote.py", "shipcalc/rates.py", "shipcalc/surcharges.py",
               "shipcalc/zones.py", "test_shipcalc.py"],
        expect_fail=["test_refined_prefix"], expect_pass=["test_plain_quote", "test_unknown_postcode"],
        wrong_fixes=wrong_fixes,
        title="Bug-fix: shipping quote picks the wrong delivery zone", difficulty=2,
        measures="tracing a wrong total through four modules to a lookup that returns the shortest instead of the longest "
                 "prefix; fix must generalise; what a postcode without a prefix gets, what normalise() removes and what a "
                 "postcode that is not a str gets are the instance's own")
    # another correct repair: it must pass the whole hidden test, not only the fixed cases
    alt = zones_file(data, rules, ZONES_ALT_T)
    assert alt != fixed["shipcalc/zones.py"] and not failed_fixed(alt, cases), "c21: the other correct repair fails a fixed case"
    rc, out, err = H.run_project_files(dict(fixed, **{"shipcalc/zones.py": alt}), "_runtest.py", task["data"]["test_code"])
    assert rc == 0 and "OK_VERIFIED" in out, ("c21: the other correct repair fails the hidden test", out, err[-2000:])
    task["accept"] = [{"label": "longest_slice_first", "why": "another correct repair: tries the longest slice of the postcode "
                       "first and returns at the first one that is a prefix", "text": H.project_response({"shipcalc/zones.py": alt})}]
    task["_rules"] = rules
    return task
