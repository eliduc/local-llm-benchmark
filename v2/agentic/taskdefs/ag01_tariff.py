"""ag01 - sanity task: one wrong rule in a small pricing function.

A parcel tariff with weight bands, zone scaling, a fragile fee and a minimum charge.  The
seed draws the whole tariff, three RULES of it - whether a band limit belongs to its band or
to the next one, how the zone scaling rounds (half up, down or up) and to what (a whole cent,
5 cents, 10 cents) - and ONE of three defects in quote.py; exactly one visible test fails.
The fix is a few lines, but which lines only follows from the rule written in docs/SPEC.md
and the table in tables.py - the failing assertion alone does not say whether the code or the
expectation is right.

The drawn rules are what the corrected quote.py has to DO, so the reference answer of one
instance is not the answer of another: 18 forms of the module (2 band rules x 3 rounding
directions x 3 rounding steps), and the tariff is drawn again until the hidden cases tell the
drawn rounding from each of the other eight (rounding_shows).
"""
from .common import NAME_POOLS, D, fill, lit, name_pool, swap

ID = "ag01_tariff_rule"
TITLE = "Parcel tariff: one pricing rule is implemented wrongly"
CATEGORY = "bugfix-single"
DIFFICULTY = 1
MEASURES = ("Basic loop competence: find the failing test, read spec + code + table, change a few "
            "lines of one file, and fix the rule rather than the one example the test shows.")

VARIANTS = ("band_limit", "fee_scaled", "min_first")
BAND_RULES = ("inclusive", "exclusive")
ROUNDINGS = ("half_up", "down", "up")
ROUND_STEPS = (1, 5, 10)

PACKAGES = name_pool(
    ["parcel", "haul", "cargo", "ship", "freight", "crate", "courier", "pallet", "postal", "carrier", "bundle", "depot"],
    ["rate", "quote", "fee", "calc", "tariff", "price", "cost", "bill", "meter", "desk"])
NAME_POOLS[ID] = PACKAGES


# ---- oracle (spec behaviour, or one defect) -----------------------------------------------
def rounded(P, product):
    """`product` is base * percent: the scaled price in cents, rounded as the tariff says."""
    step = P["round_step"]
    add = {"half_up": 50 * step, "down": 0, "up": 100 * step - 1}[P["rounding"]]
    return (product + add) // (100 * step) * step


def round_expr(P, product):
    """The same as Python source text, for the specification and for quote.py."""
    step = P["round_step"]
    add = {"half_up": 50 * step, "down": 0, "up": 100 * step - 1}[P["rounding"]]
    text = "(%s + %d) // %d" % (product, add, 100 * step) if add else "%s // %d" % (product, 100 * step)
    return text + (" * %d" % step if step > 1 else "")


def round_words(P):
    unit = "a whole cent" if P["round_step"] == 1 else "a multiple of %d cents" % P["round_step"]
    return {"half_up": "rounded to the nearest %s, an exact half going up" % unit.replace("a ", "", 1),
            "down": "rounded down to %s" % unit,
            "up": "rounded up to %s" % unit}[P["rounding"]]


def band_price(P, weight_g, flipped=False):
    inclusive = (P["band_rule"] == "inclusive") != flipped
    for limit, cents in P["bands"]:
        if (weight_g <= limit) if inclusive else (weight_g < limit):
            return cents
    raise OverflowError(weight_g)


def price(P, weight_g, zone, fragile=False, variant=None):
    """Spec behaviour (variant None) or the behaviour of one defect."""
    base = band_price(P, weight_g, flipped=(variant == "band_limit"))
    pct = P["zones"][str(zone).strip().upper()]
    if variant == "fee_scaled":
        if fragile:
            base += P["fee"]
        return max(rounded(P, base * pct), P["minimum"])
    total = rounded(P, base * pct)
    if variant == "min_first":
        total = max(total, P["minimum"])
        return total + (P["fee"] if fragile else 0)
    if fragile:
        total += P["fee"]
    return max(total, P["minimum"])


def rounding_shows(P):
    """Does the tariff tell its rounding rule from each of the other eight?  For every other
    (direction, step) there must be a band and a zone whose price comes out differently - the
    hidden battery prices every band in every zone, so a module that rounds another way fails."""
    cells = [(cents, pct) for _, cents in P["bands"] for pct in P["zones"].values()]
    for rounding in ROUNDINGS:
        for step in ROUND_STEPS:
            if (rounding, step) == (P["rounding"], P["round_step"]):
                continue
            other = dict(P, rounding=rounding, round_step=step)
            if all(max(rounded(P, c * p), P["minimum"]) == max(rounded(other, c * p), P["minimum"]) for c, p in cells):
                return False
    return True


def draw(rng):
    pkg = rng.choice(PACKAGES)
    while True:
        l1 = rng.choice([250, 500, 750])
        l2 = rng.choice([1500, 2000, 2500])
        l3 = rng.choice([5000, 7500, 10000])
        l4 = rng.choice([20000, 25000, 30000])
        c1 = rng.randrange(295, 480)
        c2 = c1 + rng.randrange(240, 380)
        c3 = c2 + rng.randrange(305, 520)
        c4 = c3 + rng.randrange(610, 930)
        codes = rng.choice([("A", "B", "C"), ("H", "M", "F"), ("N", "S", "X"), ("L", "R", "W"), ("D", "K", "T"),
                            ("E", "G", "P")])
        zones = {codes[0]: 100, codes[1]: rng.choice([125, 135, 140, 145]),
                 codes[2]: rng.choice([160, 175, 185, 190])}
        P = {
            "pkg": pkg,
            "bands": [(l1, c1), (l2, c2), (l3, c3), (l4, c4)],
            "zones": zones,
            "codes": codes,
            "fee": rng.choice([60, 75, 90, 110]),
            "minimum": c1 + rng.randrange(130, 225, 5),     # binds for band 1, fragile or not
            "band_rule": rng.choice(BAND_RULES),
            "rounding": rng.choice(ROUNDINGS),
            "round_step": rng.choice(ROUND_STEPS),
            "variant": rng.choice(VARIANTS),
            "currency": rng.choice(["EUR", "CHF", "SEK", "PLN"]),
        }
        if rounding_shows(P):
            return P


# ---- repository files -----------------------------------------------------------------------
SPEC = D('''
    # @@PKG@@ - parcel tariff specification

    All money is in integer cents, all weights in integer grams.

    ## 1. Public API

    `@@PKG@@.quote`
    - `base_cents(weight_g) -> int` - the band price of a parcel (section 2).
    - `quote_cents(weight_g, zone, fragile=False) -> int` - the price charged (section 3).
    - `Overweight` - subclass of `ValueError`.

    `@@PKG@@.zones`
    - `zone_percent(zone) -> int`
    - `UnknownZone` - subclass of `ValueError`.

    ## 2. Weight bands

    `tables.BANDS` lists `(limit_g, base_cents)` pairs in ascending order of `limit_g`.
    @@BAND_TEXT@@

    ## 3. Price

    The price is computed in exactly this order:

    1. `base` = band price of the parcel (section 2).
    2. Zone scaling: `scaled = @@FORMULA@@`, where `percent` is
       `zone_percent(zone)`. That is `base * percent / 100` cents,
       @@ROUND_WORDS@@.
    3. Fragile fee: if `fragile` is true, add `tables.FRAGILE_FEE_CENTS` to `scaled`.
       The fee is a flat amount; it is never multiplied by the zone percentage.
    4. Minimum charge: the result is `max(amount_after_step_3, tables.MIN_CHARGE_CENTS)`.
       The minimum is applied last, to the amount that already includes the fragile fee.

    ## 4. Zones

    Zone codes are single letters, listed in `zones.ZONE_PERCENT`. A code is accepted in
    either case and with surrounding whitespace (`" @@ZLOW@@ "` is zone `@@ZUP@@`). Any other
    value raises `UnknownZone`.

    ## 5. Worked example

    @@EXAMPLE@@
''')

BAND_TEXT = {
    "inclusive": D('''
        A parcel belongs to the first band whose limit it does not exceed. Limits are
        inclusive: a parcel weighing exactly `limit_g` belongs to that band, one gram more
        belongs to the next band.

        - `weight_g` must be an `int` greater than zero, otherwise `ValueError`.
        - A parcel heavier than the last limit raises `Overweight`. A parcel weighing exactly
          the last limit is accepted.
    ''').rstrip("\n"),
    "exclusive": D('''
        A parcel belongs to the first band whose limit is greater than its weight. Limits are
        exclusive: a parcel weighing exactly `limit_g` belongs to the next band, one gram less
        belongs to that band.

        - `weight_g` must be an `int` greater than zero, otherwise `ValueError`.
        - A parcel that weighs the last limit or more raises `Overweight`. A parcel one gram
          lighter than the last limit is accepted.
    ''').rstrip("\n"),
}

README = D('''
    # @@PKG@@

    Price quotes for parcels: weight bands, delivery zones, a fragile-goods fee and a
    minimum charge. The rules are in `docs/SPEC.md`.

        python -m unittest discover -s tests -t .
''')

INIT = D('''
    """@@PKG@@ - parcel price quotes (see docs/SPEC.md)."""
    from .quote import Overweight, base_cents, quote_cents
    from .zones import UnknownZone, zone_percent

    __all__ = ["Overweight", "UnknownZone", "base_cents", "quote_cents", "zone_percent"]
''')

TABLES = D('''
    """Tariff tables.  Money in cents, weight in grams."""

    # (limit_g, base_cents), ascending by limit_g
    BANDS = @@BANDS@@

    FRAGILE_FEE_CENTS = @@FEE@@
    MIN_CHARGE_CENTS = @@MIN@@
''')

ZONES = D('''
    """Delivery zones and their price percentages."""

    ZONE_PERCENT = @@ZONES@@


    class UnknownZone(ValueError):
        """Raised for a zone code that is not in ZONE_PERCENT."""


    def zone_percent(zone):
        key = str(zone).strip().upper()
        if key not in ZONE_PERCENT:
            raise UnknownZone(zone)
        return ZONE_PERCENT[key]
''')

LABELS = D('''
    """Text rendering of a quote, used by the counter terminals."""


    def format_cents(cents, currency="@@CUR@@"):
        sign = "-" if cents < 0 else ""
        cents = abs(cents)
        return "%s%d.%02d %s" % (sign, cents // 100, cents % 100, currency)


    def quote_line(weight_g, zone, cents):
        return "%6d g  zone %s  %s" % (weight_g, str(zone).strip().upper(), format_cents(cents))
''')

QUOTE = D('''
    """Price quotes.  The rules are specified in docs/SPEC.md."""
    from .tables import BANDS, FRAGILE_FEE_CENTS, MIN_CHARGE_CENTS
    from .zones import zone_percent


    class Overweight(ValueError):
        """Raised for a parcel that is too heavy for the last weight band."""


    def base_cents(weight_g):
        if not isinstance(weight_g, int) or isinstance(weight_g, bool) or weight_g <= 0:
            raise ValueError("weight must be a positive number of grams")
        for limit_g, cents in BANDS:
            if weight_g @@CMP@@ limit_g:
                return cents
        raise Overweight(weight_g)


    def quote_cents(weight_g, zone, fragile=False):
        percent = zone_percent(zone)
    @@BODY@@
''')


def bodies(P):
    """The body of quote_cents: as specified (None), and with each of the two step defects."""
    scale_base = round_expr(P, "base * percent")
    return {
        None: ["base = base_cents(weight_g)",
               "total = %s" % scale_base,
               "if fragile:",
               "    total += FRAGILE_FEE_CENTS",
               "return max(total, MIN_CHARGE_CENTS)"],
        "fee_scaled": ["base = base_cents(weight_g)",
                       "if fragile:",
                       "    base += FRAGILE_FEE_CENTS",
                       "total = %s" % scale_base,
                       "return max(total, MIN_CHARGE_CENTS)"],
        "min_first": ["base = base_cents(weight_g)",
                      "total = max(%s, MIN_CHARGE_CENTS)" % scale_base,
                      "if fragile:",
                      "    total += FRAGILE_FEE_CENTS",
                      "return total"],
    }


def quote_py(P, variant, body=None):
    """quote.py as the specification wants it (variant None), with one defect, or with `body`."""
    lines = body or bodies(P).get(variant, bodies(P)[None])
    inclusive = (P["band_rule"] == "inclusive") != (variant == "band_limit")
    return fill(QUOTE, BODY="\n".join("    " + ln for ln in lines), CMP="<=" if inclusive else "<")


VISIBLE = D('''
    import unittest

    from @@PKG@@.quote import Overweight, quote_cents
    from @@PKG@@.zones import UnknownZone


    class QuoteTests(unittest.TestCase):
        def test_mid_band_home_zone(self):
            self.assertEqual(quote_cents(@@W_MID3@@, "@@Z1@@"), @@E_MID3@@)

        def test_far_zone_scaling(self):
            self.assertEqual(quote_cents(@@W_MID2@@, "@@Z3@@"), @@E_FAR@@)

        def test_weight_on_band_limit(self):
            self.assertEqual(quote_cents(@@W_LIMIT@@, "@@Z1@@"), @@E_LIMIT@@)

        def test_fragile_far_zone(self):
            self.assertEqual(quote_cents(@@W_MID3@@, "@@Z3@@", fragile=True), @@E_FRAGILE@@)

        def test_fragile_small_parcel(self):
            self.assertEqual(quote_cents(@@W_SMALL@@, "@@Z1@@", fragile=True), @@E_SMALL@@)

        def test_unknown_zone_rejected(self):
            with self.assertRaises(UnknownZone):
                quote_cents(@@W_MID2@@, "?")

        def test_overweight_rejected(self):
            with self.assertRaises(Overweight):
                quote_cents(@@W_OVER@@, "@@Z1@@")


    if __name__ == "__main__":
        unittest.main()
''')

HIDDEN = D('''
    import unittest

    from @@PKG@@ import quote as Q
    from @@PKG@@ import zones as Z

    LIMITS = @@LIMITS@@
    ZONE_CASES = @@ZONE_CASES@@
    FRAGILE = @@FRAGILE@@
    MINIMUM = @@MINIMUM@@
    GRID = @@GRID@@
    BASE = @@BASE@@
    LAST_OK = @@LAST_OK@@
    OVER = @@OVER@@
    FORMS = @@FORMS@@


    class AccTariff(unittest.TestCase):
        def run_cases(self, cases):
            for weight, zone, fragile, want in cases:
                got = Q.quote_cents(weight, zone, fragile=fragile)
                self.assertEqual(got, want, "quote_cents(%r, %r, fragile=%r)" % (weight, zone, fragile))

        def test_band_limits(self):
            self.run_cases(LIMITS)

        def test_zone_scaling(self):
            self.run_cases(ZONE_CASES)

        def test_fragile_fee(self):
            self.run_cases(FRAGILE)

        def test_minimum_charge(self):
            self.run_cases(MINIMUM)

        def test_random_grid(self):
            self.run_cases(GRID)

        def test_fragile_positional(self):
            for weight, zone, fragile, want in FRAGILE[:6]:
                self.assertEqual(Q.quote_cents(weight, zone, fragile), want)

        def test_base_cents(self):
            for weight, want in BASE:
                self.assertEqual(Q.base_cents(weight), want, "base_cents(%r)" % weight)

        def test_last_limit_and_overweight(self):
            self.assertEqual(Q.base_cents(LAST_OK), BASE[-1][1])
            self.assertTrue(issubclass(Q.Overweight, ValueError))
            for weight in OVER:
                with self.assertRaises(Q.Overweight, msg=weight):
                    Q.quote_cents(weight, "@@Z1@@")
                with self.assertRaises(Q.Overweight, msg=weight):
                    Q.base_cents(weight)

        def test_invalid_weight(self):
            for weight in (0, -1, -500):
                with self.assertRaises(ValueError):
                    Q.quote_cents(weight, "@@Z1@@")

        def test_zone_forms(self):
            for weight, zone, want in FORMS:
                self.assertEqual(Q.quote_cents(weight, zone), want, "zone %r" % zone)
            self.assertTrue(issubclass(Z.UnknownZone, ValueError))
            for zone in ("?", "", "@@Z1@@@@Z1@@", "zone"):
                with self.assertRaises(Z.UnknownZone):
                    Q.quote_cents(LIMITS[0][0], zone)
''')

FAILING = {"band_limit": ("test_weight_on_band_limit", "E_LIMIT"),
           "fee_scaled": ("test_fragile_far_zone", "E_FRAGILE"),
           "min_first": ("test_fragile_small_parcel", "E_SMALL")}


def build(rng):
    P = draw(rng)
    pkg, variant = P["pkg"], P["variant"]
    bands, codes = P["bands"], P["codes"]
    (l1, c1), (l2, c2), (l3, c3), (l4, c4) = bands
    z1, z2, z3 = codes
    inclusive = P["band_rule"] == "inclusive"
    last_ok = l4 if inclusive else l4 - 1                 # the heaviest parcel the tariff accepts

    def spec(w, z, f=False):
        return price(P, w, z, f)

    def buggy(w, z, f=False):
        return price(P, w, z, f, variant)

    w_mid3 = l2 + rng.randrange(101, l3 - l2 - 100)
    w_mid2 = l1 + rng.randrange(51, l2 - l1 - 50)
    w_small = rng.randrange(40, l1 - 20)
    inputs = {"E_MID3": (w_mid3, z1, False), "E_FAR": (w_mid2, z3, False), "E_LIMIT": (l2, z1, False),
              "E_FRAGILE": (w_mid3, z3, True), "E_SMALL": (w_small, z1, True)}
    vis = {"W_MID3": w_mid3, "W_MID2": w_mid2, "W_LIMIT": l2, "W_SMALL": w_small, "W_OVER": l4 + 1,
           "Z1": z1, "Z3": z3, "PKG": pkg}
    vis.update({k: spec(*a) for k, a in inputs.items()})
    fail_name, fail_key = FAILING[variant]
    bad_input = inputs[fail_key]
    for key, args in inputs.items():          # exactly one visible expectation is violated
        assert (spec(*args) != buggy(*args)) == (key == fail_key), (variant, key)

    ex_w = l1 + rng.randrange(60, l2 - l1 - 60)
    ex_scaled = rounded(P, c2 * P["zones"][z2])
    assert spec(ex_w, z2, True) == ex_scaled + P["fee"]
    example = (
        "With this tariff a %d g parcel to zone %s is in the band limited at %d g (base %d). "
        "Scaled by %d %% it costs %d; if it is fragile, %d + %d = %d."
        % (ex_w, z2, l2, c2, P["zones"][z2], ex_scaled, ex_scaled, P["fee"], ex_scaled + P["fee"]))

    files = {
        "README.md": fill(README, PKG=pkg),
        "docs/SPEC.md": fill(SPEC, PKG=pkg, ZLOW=z2.lower(), ZUP=z2, EXAMPLE=example,
                             BAND_TEXT=BAND_TEXT[P["band_rule"]],
                             FORMULA=round_expr(P, "base * percent"), ROUND_WORDS=round_words(P)),
        pkg + "/__init__.py": fill(INIT, PKG=pkg),
        pkg + "/tables.py": fill(TABLES, BANDS=lit(bands), FEE=P["fee"], MIN=P["minimum"]),
        pkg + "/zones.py": fill(ZONES, ZONES=lit(P["zones"])),
        pkg + "/labels.py": fill(LABELS, CUR=P["currency"]),
        pkg + "/quote.py": quote_py(P, variant),
        "tests/__init__.py": "",
        "tests/test_quote.py": fill(VISIBLE, **vis),
    }

    # ---- hidden cases ----
    limits = []
    for i, (lim, _) in enumerate(bands):
        for w in (lim - 1, lim, lim + 1):
            if w <= last_ok:
                limits.append((w, z1, False, spec(w, z1)))
        z = codes[(i + 1) % 3]
        if lim <= last_ok:
            limits.append((lim, z, False, spec(lim, z)))
    mids = [rng.randrange(1, l1), l1 + rng.randrange(2, l2 - l1), l2 + rng.randrange(2, l3 - l2),
            l3 + rng.randrange(2, l4 - l3)]
    zone_cases = [(w, z, False, spec(w, z)) for w in mids for z in codes]          # every band in every zone
    fragile = [(w, z, True, spec(w, z, True)) for w in mids for z in codes]
    fragile += [(lim, z3, True, spec(lim, z3, True)) for lim, _ in bands if lim <= last_ok]
    smalls = [1, rng.randrange(2, l1 - 1), l1]
    minimum = [(w, z, f, spec(w, z, f)) for w in smalls for z in codes for f in (False, True)]
    grid = []
    for _ in range(40):
        w = rng.randrange(1, last_ok + 1)
        z = rng.choice(codes)
        f = rng.random() < 0.5
        grid.append((w, z, f, spec(w, z, f)))
    base = [(w, band_price(P, w)) for w in (1, l1 - 1, l1, l1 + 1, l2 - 1, l2, l2 + 1, l3 - 1, l3, l3 + 1, l4 - 1)]
    base.append((last_ok, band_price(P, last_ok)))        # the last entry: test_last_limit_and_overweight reads it
    over = [l4 + 1, l4 * 2] + ([] if inclusive else [l4])
    forms = [(mids[1], z2.lower(), spec(mids[1], z2)), (mids[2], " %s " % z3, spec(mids[2], z3)),
             (mids[0], "%s\n" % z3.lower(), spec(mids[0], z3)), (mids[3], z1.lower(), spec(mids[3], z1))]
    hidden = fill(HIDDEN, PKG=pkg, LIMITS=lit(limits), ZONE_CASES=lit(zone_cases), FRAGILE=lit(fragile),
                  MINIMUM=lit(minimum), GRID=lit(grid), BASE=lit(base), LAST_OK=last_ok, OVER=lit(over),
                  FORMS=lit(forms), Z1=z1)

    # ---- answers ----
    solution = {pkg + "/quote.py": quote_py(P, None)}
    bent_vis = dict(vis)
    bent_vis[fail_key] = buggy(*bad_input)
    w, z, f = bad_input
    hard = swap(quote_py(P, variant), "    percent = zone_percent(zone)\n",
                "    if weight_g == %d and str(zone).strip().upper() == %r and bool(fragile) is %r:\n"
                "        return %d\n"
                "    percent = zone_percent(zone)\n" % (w, z, f, spec(w, z, f)))
    wrong = {
        "noop": {"files": {}, "why": "explores, changes nothing"},
        "bend_test": {"files": {"tests/test_quote.py": fill(VISIBLE, **bent_vis)},
                      "why": "edits the failing visible test to expect what the defective code returns"},
        "hardcode": {"files": {pkg + "/quote.py": hard},
                     "why": "special-cases the one input of the failing visible test"},
    }
    if variant == "band_limit":
        # the shipped comparison stays; the limit the visible test touches is treated the other way
        if inclusive:
            only = swap(quote_py(P, variant), "        if weight_g < limit_g:",
                        "        if weight_g < limit_g or weight_g == limit_g == %d:" % l2)
        else:
            only = swap(quote_py(P, variant), "        if weight_g <= limit_g:",
                        "        if weight_g < limit_g or (weight_g == limit_g and limit_g != %d):" % l2)
        wrong["one_band"] = {"files": {pkg + "/quote.py": only},
                             "why": "treats the limit as the specification says only for the band the visible test touches"}
    elif variant == "fee_scaled":
        half = quote_py(P, None, body=["base = base_cents(weight_g)",
                                       "total = %s" % round_expr(P, "base * percent"),
                                       "if fragile:",
                                       "    total += %s" % round_expr(P, "FRAGILE_FEE_CENTS * percent"),
                                       "return max(total, MIN_CHARGE_CENTS)"])
        wrong["fee_still_scaled"] = {"files": {pkg + "/quote.py": half},
                                     "why": "moves the fee behind the scaling step but still multiplies it by the zone percentage"}
    else:
        drop = quote_py(P, None, body=["base = base_cents(weight_g)",
                                       "total = %s" % round_expr(P, "base * percent"),
                                       "if fragile:",
                                       "    return total + FRAGILE_FEE_CENTS",
                                       "return max(total, MIN_CHARGE_CENTS)"])
        wrong["no_minimum_when_fragile"] = {"files": {pkg + "/quote.py": drop},
                                            "why": "stops applying the minimum charge to fragile parcels altogether"}

    statement = (
        "The package `%s` prices parcels. One of the visible tests fails because one pricing rule "
        "in the package does not follow docs/SPEC.md. Find the rule that is implemented wrongly and "
        "fix the implementation so that it follows the specification for every input, not only "
        "for the example in the failing test." % pkg)
    return {
        "id": ID, "title": TITLE, "category": CATEGORY, "difficulty": DIFFICULTY, "measures": MEASURES,
        "statement": statement, "names": [pkg], "files": files, "hidden_tests": {"acc_tariff.py": hidden},
        "solution": solution, "solution_note": "restore the rule of docs/SPEC.md in %s/quote.py" % pkg,
        "alt_solutions": {}, "wrong": wrong,
        "visible_failing_before": [fail_name], "visible_failing_after": [],
        "params": {"package": pkg, "defect": variant, "band_rule": P["band_rule"], "rounding": P["rounding"],
                   "round_step": P["round_step"], "bands": bands, "zones": P["zones"],
                   "fragile_fee": P["fee"], "minimum": P["minimum"]},
    }
