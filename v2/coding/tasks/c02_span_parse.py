"""c02 - parsing: a compact time-span notation with a seeded unit table and strict validation.

What the seed decides (all of it is stated in the prompt):
  the unit table    one or two extra units out of eight, week present or not, letters in lower or
                    in upper case;
  the unit order    largest unit first, or smallest unit first              (changes what is valid)
  the sign rule     only a leading "-", or a leading "-" or "+"             (changes what is valid)
  the white space   leading and trailing white space is removed first, or any white space is an
                    error                                                   (changes what is valid)
The numbers of the prompt's examples follow from these rules (not from the seed), so the prompt is
a function of the rule set: instances with the same prompt have the same rules, and instances with
other prompts have other rules. An answer written for another instance (for example the reference
of the public set) therefore rejects strings this instance accepts, or the other way round; three
of the wrong answers below are exactly that: the reference with ONE of the three rules of another
instance.
"""
import random
import re

from lib import harness as H

REF = '''\
UNITS = <<UNITS>>          # (letter, seconds), in the order the notation requires
RANK = {u: i for i, (u, _) in enumerate(UNITS)}
SECONDS = dict(UNITS)
SIGNS = <<SIGNS>>


def parse_span(text):
    if not isinstance(text, str):
        raise ValueError("not a string")
    s = <<TEXT>>
    negative = s.startswith("-")
    if s[:1] in SIGNS:
        s = s[1:]
    if not s:
        raise ValueError("empty span")
    total, last, i = 0, -1, 0
    while i < len(s):
        j = i
        while j < len(s) and s[j] <<IS_DIGIT>>:
            j += 1
        number = s[i:j]
        if not number or (len(number) > 1 and number[0] == "0"):
            raise ValueError("bad number at %d" % i)
        if j >= len(s) or s[j] not in RANK:
            raise ValueError("bad unit at %d" % j)
        if RANK[s[j]] <= last:
            raise ValueError("units out of order")
        last = RANK[s[j]]
        total += int(number) * SECONDS[s[j]]
        i = j + 1
    return -total if negative else total
'''

# sums the components in any order and allows repeats
W_ANY_ORDER = '''\
import re
UNITS = <<UNITS>>
SECONDS = dict(UNITS)
SIGNS = <<SIGNS>>
_COMP = re.compile(r"(0|[1-9][0-9]*)([<<LETTERS>>])")


def parse_span(text):
    s = <<TEXT>>
    negative = s.startswith("-")
    if s[:1] in SIGNS:
        s = s[1:]
    if not s or not re.fullmatch(r"(?:(?:0|[1-9][0-9]*)[<<LETTERS>>])+", s):
        raise ValueError("bad span")
    total = sum(int(n) * SECONDS[u] for n, u in _COMP.findall(s))
    return -total if negative else total
'''

# int() swallows leading zeros
W_LEADING_ZERO = '''\
import re
UNITS = <<UNITS>>
SECONDS = dict(UNITS)
ORDER = [u for u, _ in UNITS]
SIGNS = <<SIGNS>>


def parse_span(text):
    s = <<TEXT>>
    negative = s.startswith("-")
    if s[:1] in SIGNS:
        s = s[1:]
    if not s or not re.fullmatch(r"(?:[0-9]+[<<LETTERS>>])+", s):
        raise ValueError("bad span")
    parts = re.findall(r"([0-9]+)([<<LETTERS>>])", s)
    ranks = [ORDER.index(u) for _, u in parts]
    if ranks != sorted(set(ranks)):
        raise ValueError("order")
    total = sum(int(n) * SECONDS[u] for n, u in parts)
    return -total if negative else total
'''

# finds components and ignores whatever is between them
W_LENIENT = '''\
import re
UNITS = <<UNITS>>
SECONDS = dict(UNITS)
ORDER = [u for u, _ in UNITS]


def parse_span(text):
    s = <<TEXT>>
    negative = s.startswith("-")
    parts = re.findall(r"(0|[1-9][0-9]*)([<<LETTERS>>])", s)
    if not parts:
        raise ValueError("bad span")
    ranks = [ORDER.index(u) for _, u in parts]
    if ranks != sorted(set(ranks)):
        raise ValueError("order")
    total = sum(int(n) * SECONDS[u] for n, u in parts)
    return -total if negative else total
'''

# regex with an optional sign per component and case-insensitive units
W_SIGNS = '''\
import re
UNITS = <<UNITS>>
SECONDS = dict(UNITS)
ORDER = [u for u, _ in UNITS]


def parse_span(text):
    s = <<TEXT>>
    if not s or not re.fullmatch(r"(?:[+-]?(?:0|[1-9][0-9]*)[<<LETTERS>>])+", s, re.I):
        raise ValueError("bad span")
    negative = s.startswith("-")
    parts = re.findall(r"(0|[1-9][0-9]*)([<<LETTERS>>])", s, re.I)
    ranks = [ORDER.index(u if u in ORDER else u.swapcase()) for _, u in parts]
    if ranks != sorted(set(ranks)):
        raise ValueError("order")
    total = sum(int(n) * SECONDS[ORDER[r]] for (n, _), r in zip(parts, ranks))
    return -total if negative else total
'''

# (letter, seconds, name): the units a seed can add to week / day / hour / minute / second
EXTRA = [("f", 1209600, "fortnight"), ("x", 28800, "eight-hour shift"), ("q", 900, "quarter hour"),
         ("t", 600, "ten-minute tick"), ("p", 43200, "half day"), ("k", 1000, "kilosecond"),
         ("b", 300, "five-minute block"), ("y", 31536000, "year of 365 days")]
BASE = [("w", 604800, "week"), ("d", 86400, "day"), ("h", 3600, "hour"), ("m", 60, "minute"), ("s", 1, "second")]


def build(rng):
    # ---- the seeded rules; every one of them is stated in the prompt -------------------------
    extras = rng.sample(EXTRA, rng.choice([1, 1, 2]))
    with_week = rng.random() < 0.5               # some instances have no week unit
    upper = rng.random() < 0.5                   # unit letters in upper case
    ascending = rng.random() < 0.5               # smallest unit first instead of largest first
    plus_ok = rng.random() < 0.5                 # a leading "+" is allowed next to "-"
    strip = rng.random() < 0.5                   # surrounding white space is removed / is an error
    # The numbers of the prompt's examples come from the RULES, not from the seed: the prompt is a
    # function of the rule set, so two instances with the same rules have the same prompt - and the
    # generator, which never lets an instance keep the public prompt, never lets one keep the public
    # rules either (its reference answer would be a correct answer to that instance).
    ex_rng = random.Random("c02 examples: %r" % ((sorted(e[0] for e in extras), with_week, upper, ascending, plus_ok, strip),))
    ex_a, ex_b, ex_c = ex_rng.randint(2, 9), ex_rng.choice([15, 20, 30, 45]), ex_rng.randint(2, 9)

    case = (lambda x: x.upper()) if upper else (lambda x: x)
    table = sorted([r for r in BASE if with_week or r[0] != "w"] + extras, key=lambda r: -r[1])
    table = [(case(u), v, name) for u, v, name in table]             # largest first: how the prompt lists it
    in_order = table[::-1] if ascending else table                   # the order the notation requires
    units = [(u, v) for u, v, _ in in_order]
    letters = "".join(u for u, _ in units)
    signs = ("-", "+") if plus_ok else ("-",)
    text_expr = "text.strip()" if strip else "text"
    sec = case("s")

    kw_ref = dict(UNITS=repr(units), TEXT=text_expr, SIGNS=repr(signs), IS_DIGIT='in "0123456789"')
    ref = H.fill(REF, **kw_ref)
    fn = H.exec_source(ref)["parse_span"]
    u = [x for x, _ in units]                    # the letters in the order a valid span uses them
    first, mid, last = u[0], u[len(u) // 2], u[-1]

    cases = []

    # parse_span written a second time and another way - ONE regular expression in which every
    # unit, in the order the notation requires, is an optional component - to check the reference
    whole = re.compile("([%s]?)" % "".join(signs).replace("-", r"\-")
                       + "".join("(?:(0|[1-9][0-9]*)%s)?" % x for x in u))

    def oracle(text):
        m = whole.fullmatch(text.strip() if strip else text)
        if not m or all(g is None for g in m.groups()[1:]):
            return "error"
        total = sum(int(g) * v for g, (_, v) in zip(m.groups()[1:], units) if g is not None)
        return -total if m.group(1) == "-" else total

    def ok(label, text):
        assert fn(text) == oracle(text) != "error", (label, text)
        cases.append({"label": label, "args": (text,), "want": fn(text)})

    def bad(label, text):
        assert oracle(text) == "error", (label, text)
        try:
            fn(text)
        except ValueError:
            cases.append({"label": label, "args": (text,), "raises": "ValueError"})
            return
        raise AssertionError("reference accepts %r" % text)

    ok("single unit", "7" + mid)
    ok("all units", "".join("%d%s" % (i + 1, x) for i, x in enumerate(u)))
    ok("zero component", "1%s0%s" % (first, last))
    ok("plain zero", "0" + sec)
    ok("negative span", "-2%s15%s" % (u[1], last))
    ok("minus zero", "-0" + sec)
    ok("large numbers", "1000%s86399%s" % (first, last))
    ok("skipping units is fine", "4%s9%s" % (first, last))
    for i in range(10):
        pick = sorted(rng.sample(range(len(u)), rng.randint(1, len(u))))
        txt = "".join("%d%s" % (rng.choice([0, 1, 2, 5, 10, 59, 120, 999]), u[k]) for k in pick)
        ok("random valid %d" % (i + 1), ("-" if rng.random() < 0.3 else "") + txt)
    # the sign rule of this instance
    by_sign = ok if plus_ok else bad
    by_sign("plus sign", "+1" + mid)
    by_sign("plus sign in front of several components", "+3%s4%s" % (first, last))
    by_sign("plus zero", "+0" + sec)
    # the white-space rule of this instance
    by_space = ok if strip else bad
    by_space("surrounding whitespace", "  \t3%s20%s \n" % (u[-3], u[-2]))
    by_space("leading space", " 5" + mid)
    by_space("trailing newline", "8%s\n" % mid)
    by_space("whitespace around a negative span", "\t-2%s " % mid)
    bad("empty string", "")
    bad("whitespace only", "   ")
    bad("sign only", "-")
    bad("plus only", "+")
    bad("number without unit", "15")
    bad("unit without number", mid)
    bad("trailing number", "1%s30" % first)
    bad("units out of order", "30%s1%s" % (last, first))
    bad("adjacent units swapped", "5%s5%s" % (u[2], u[1]))
    bad("unit repeated", "1%s2%s" % (mid, mid))
    bad("leading zero", "01" + mid)
    bad("leading zeros in a later component", "1%s007%s" % (first, last))
    bad("double zero", "00" + sec)
    bad("decimal point", "1.5" + mid)
    bad("space between number and unit", "1 " + mid)
    bad("space between components", "1%s 30%s" % (first, last))
    bad("comma between components", "1%s,30%s" % (first, last))
    bad("double minus", "--1" + mid)
    bad("plus and minus", "+-1" + mid)
    bad("minus and plus", "-+1" + mid)
    bad("minus inside", "1%s-30%s" % (first, last))
    bad("plus inside", "1%s+30%s" % (first, last))
    bad("space after the minus", "- 1" + mid)
    bad("minus at the end", "1%s-" % mid)
    bad("wrong letter case", "1" + mid.swapcase())
    bad("unknown unit", "1" + case("z"))
    bad("a unit that is not in this table", "1" + next(case(e[0]) for e in EXTRA if e not in extras))
    bad("trailing garbage", "1%s!" % mid)
    # "(ASCII digits 0-9 only)": str.isdigit(), int() and the regex class \\d all take these for digits
    bad("Arabic-Indic digit as the number", "\u0663" + mid)
    bad("Arabic-Indic zero inside a number", "1\u0660" + sec)
    bad("full-width digit", "\uff15" + mid)
    assert sum(1 for c in cases if "want" in c) >= 15

    # ---- the prompt ---------------------------------------------------------------------------
    lines = "\n".join("  %s = %d second%s (%s)" % (x, v, "" if v == 1 else "s", name) for x, v, name in table)
    big, second = table[0][0], table[1][0]                           # the two largest units
    good1 = ("%d%s%d%s" % ((ex_b, sec, ex_a, second) if ascending else (ex_a, second, ex_b, sec)))
    swapped = ("%d%s%d%s" % ((ex_a, second, ex_b, sec) if ascending else (ex_b, sec, ex_a, second)))
    good2 = "-1" + big
    plus_ex, space_ex = "+%d%s" % (ex_c, second), " %d%s " % (ex_c, sec)
    returns = [good1, good2] + ([plus_ex] if plus_ok else []) + ([space_ex] if strip else [])
    raises = [swapped, "0%d%s" % (ex_a, sec)] + ([] if plus_ok else [plus_ex]) + ([] if strip else [space_ex])
    for t in returns:
        assert fn(t) == oracle(t) != "error", t
    for t in raises:
        assert oracle(t) == "error", t
        try:
            fn(t)
        except ValueError:
            continue
        raise AssertionError("example %r should be an error" % t)
    examples = ("; ".join("`parse_span(%r)` returns `%d`" % (t, fn(t)) for t in returns) + "; "
                + ", ".join("`parse_span(%r)`" % t for t in raises[:-1]) + " and `parse_span(%r)` raise `ValueError`"
                % raises[-1])
    if strip:
        grammar_head = "Grammar, applied after removing leading and trailing whitespace from `text`:"
        rule1 = "1. Components follow each other with nothing in between: no spaces, commas or other characters."
    else:
        grammar_head = ("Grammar, applied to `text` exactly as it is given (whitespace is NOT removed first, so "
                        "whitespace anywhere in `text`, also at its start or its end, makes it invalid):")
        rule1 = ("1. Components follow each other with nothing in between: no spaces, commas or other characters. "
                 "The string as a whole has no leading or trailing whitespace either.")
    if ascending:
        rule2 = ("2. Units must appear in order of strictly INCREASING size (the smallest unit first: the table "
                 "above read from the bottom up), so each unit occurs at most once. Units may be skipped.")
    else:
        rule2 = ("2. Units must appear in order of strictly decreasing size (the largest unit first), so each "
                 "unit occurs at most once. Units may be skipped.")
    if plus_ok:
        span_rule = "[\"-\" | \"+\"] component+"
        rule4 = ("4. The span may start with ONE sign: `-` makes the whole span negative, `+` leaves it as it "
                 "is; `-0%s` and `+0%s` are valid and equal 0. A sign anywhere else is an error." % (sec, sec))
    else:
        span_rule = "[\"-\"] component+"
        rule4 = ("4. A single leading `-` makes the whole span negative; `-0%s` is valid and equals 0. No other "
                 "sign is allowed: a leading `+` is an error, and so is a sign anywhere else." % sec)
    prompt = (
        "Write a Python function `parse_span(text: str) -> int` that converts a compact time-span "
        "string into a whole number of seconds.\n\n"
        "Units, largest first:\n%s\n\n"
        "%s\n"
        "  span      := %s\n"
        "  component := number unit\n"
        "  number    := \"0\" | a nonzero digit followed by any digits   (ASCII digits 0-9 only)\n"
        "  unit      := one of the letters above, exactly as written (%s)\n\n"
        "Rules:\n"
        "%s\n"
        "%s\n"
        "3. A number has no sign, no decimal point and no leading zeros (`0` itself is allowed).\n"
        "%s\n"
        "5. Any string that does not match these rules - including the empty string - raises `ValueError`.\n\n"
        "Examples: %s.\n\n"
        % (lines, grammar_head, span_rule, "uppercase" if upper else "lowercase", rule1, rule2, rule4, examples)
    ) + H.footer_python("`parse_span`")

    asserts = H.py_prelude() + H.cases_block("parse_span", cases)
    kw = dict(UNITS=repr(units), LETTERS=letters, TEXT=text_expr, SIGNS=repr(signs))
    other_signs = ("-",) if plus_ok else ("-", "+")
    wrong = [
        {"label": "any_order", "why": "accepts units in any order and repeated units", "text": H.fill(W_ANY_ORDER, **kw)},
        {"label": "leading_zeros", "why": "int() accepts numbers with leading zeros", "text": H.fill(W_LEADING_ZERO, **kw)},
        {"label": "lenient_findall", "why": "regex findall ignores separators and trailing garbage",
         "text": H.fill(W_LENIENT, UNITS=repr(units), LETTERS=letters, TEXT=text_expr)},
        {"label": "signs_and_case", "why": "accepts a sign in front of every component and unit letters in the other case",
         "text": H.fill(W_SIGNS, UNITS=repr(units), LETTERS=letters, TEXT=text_expr)},
        {"label": "non_ascii_digits", "why": "str.isdigit() / int(): digits of other scripts are accepted as numbers",
         "text": H.fill(REF, **dict(kw_ref, IS_DIGIT=".isdigit()"))},
        # the reference with ONE rule of another instance of this task
        {"label": "unit_order_reversed",
         "why": "wants the units in the opposite order (%s first), the rule of other instances of this task"
                % ("largest" if ascending else "smallest"),
         "text": H.fill(REF, **dict(kw_ref, UNITS=repr(units[::-1])))},
        {"label": "other_sign_rule",
         "why": ("rejects a leading '+', which this instance allows" if plus_ok else
                 "accepts a leading '+', which this instance forbids"),
         "text": H.fill(REF, **dict(kw_ref, SIGNS=repr(other_signs)))},
        {"label": "other_whitespace_rule",
         "why": ("does not remove surrounding whitespace, which this instance asks for" if strip else
                 "removes surrounding whitespace, which this instance treats as an error"),
         "text": H.fill(REF, **dict(kw_ref, TEXT="text" if strip else "text.strip()"))},
    ]
    for w in wrong:                           # on every seed: at least two hidden cases catch each of them
        assert len(H.failed_cases(w["text"], "parse_span", cases)) >= 2, w["label"]
    return {"title": "Compact time-span parser with strict validation", "group": "algorithmic",
            "category": "parsing", "difficulty": 2,
            "measures": "small grammar with ordering, leading-zero and sign rules; rejecting malformed input",
            "prompt": prompt, "verify_type": "python", "data": {"asserts": asserts},
            "ref": ref, "wrong": wrong, "_rules": {"smallest_unit_first": ascending, "plus_sign_allowed": plus_ok, "white_space_stripped": strip}}
