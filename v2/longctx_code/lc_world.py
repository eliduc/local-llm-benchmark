# -*- coding: utf-8 -*-
"""The CORE of a synthetic code base: the pricing rules every task of the suite is about.

One World = one invented company (a skin from lc_skins.py) + one seed. It consists of about two
dozen small modules in a fixed layering:

  policy / table modules   prose rules and data, no logic   (e.g. the service calendar)
  logic modules            functions that implement a rule and only POINT at its policy module
  quote modules            the three priced services A, B, C and the stored "sheets" built on them
  decoy modules            look-alikes with deliberately different rules (crew roster calendar,
                           payout rounding, sales territories, a second code format)

The split is what makes the tasks need distant information: whether `first <= n <= last` or
`first <= n < last` is right cannot be decided inside the logic module - the rule is written
down only in the policy module, somewhere else in the listing.

Every rule that matters exists in a correct form and in one or more WRONG ALTERNATES (`alts`):
the same function with one realistic mistake. They serve three purposes: the planted defect of a
bug-fix task, the "plausible wrong paths" of a trace question, and the wrong answers of the
self-test. Nothing here is copied from any existing code base; all numbers come from the seed.
"""
import datetime
import random
import re
import textwrap

PRELUDE = "import datetime\n"
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


# ---- small rendering helpers --------------------------------------------------------------
_ARTICLE = re.compile(r"\b([Aa]) (?=[aeiouAEIOU])(?!one\b|one-|uni|use|eu)")


def articles(text):
    """'a intake' -> 'an intake': the nouns come from the skin, the sentences from templates."""
    return _ARTICLE.sub(lambda m: m.group(1) + "n ", text)


def docstring_articles(src):
    """articles() applied to the docstring lines of generated source, never to code."""
    return "\n".join(articles(l) if l.lstrip().startswith('"""') else l for l in src.split("\n"))


def mdoc(title, *paras):
    """A module docstring: title line, then paragraphs wrapped at 96 columns.
    A paragraph that starts with two blanks is kept verbatim (tables, examples)."""
    out = ['"""' + title, ""]
    for p in paras:
        out.append(p if p.startswith("  ") else textwrap.fill(articles(p), 96))
        out.append("")
    out[-1] = '"""'
    return "\n".join(out)


def pyval(v):
    """Python literal with double-quoted strings (the listing is consistent about quotes)."""
    if isinstance(v, str):
        return '"' + v + '"'
    if isinstance(v, tuple):
        inner = ", ".join(pyval(x) for x in v)
        return "(" + inner + ("," if len(v) == 1 else "") + ")"
    if isinstance(v, list):
        return "[" + ", ".join(pyval(x) for x in v) + "]"
    if isinstance(v, dict):
        return "{" + ", ".join(pyval(k) + ": " + pyval(x) for k, x in v.items()) + "}"
    return repr(v)


def table(name, d, one_line=False):
    """`NAME = {...}`; one entry per line unless the dict is small."""
    if one_line:
        return name + " = " + pyval(d)
    rows = ["    " + pyval(k) + ": " + pyval(v) + "," for k, v in d.items()]
    return name + " = {\n" + "\n".join(rows) + "\n}"


def tuple_table(name, rows):
    return name + " = (\n" + "\n".join("    " + pyval(r) + "," for r in rows) + "\n)"


def banner(name):
    """The one comment line that opens a module of the listing.

    One short line on purpose. The first version drew a box of two 80-column rules around the
    name: 8 % of every prompt was "=" signs, which count towards a size measured in characters
    but carry nothing, and which no tokenizer charges like text."""
    return "# ===== module: %s =====" % name


class Module:
    """One section of the listing. parts: ("text", source) or ("func", key into World.funcs)."""
    __slots__ = ("name", "doc", "parts", "core", "role")

    def __init__(self, name, doc, parts, core=True, role=""):
        self.name, self.doc, self.parts, self.core, self.role = name, doc, parts, core, role

    def render(self, funcs):
        text = banner(self.name) + "\n" + self.doc + "\n"
        prev_plain = None
        for kind, val in self.parts:
            src = (funcs[val] if kind == "func" else val).strip("\n")
            plain = "def " not in src and "class " not in src        # constants and tables only
            # constants stand together; two blank lines around everything that holds a def (PEP 8)
            text += ("\n" if prev_plain is None else "" if (plain and prev_plain) else "\n\n") + src + "\n"
            prev_plain = plain
        return text

    def func_keys(self):
        return [v for k, v in self.parts if k == "func"]


def render_listing(modules, funcs):
    return PRELUDE + "\n\n" + "\n\n".join(m.render(funcs) for m in modules)


# ---- the world ----------------------------------------------------------------------------
class World:
    """Core modules + their wrong alternates + input samplers for hidden tests."""

    def __init__(self, skin, seed, weekend=None, rounding=None, cons_min=None, odd_discount=False):
        self.skin = skin
        self.seed = seed
        rng = self.rng = random.Random("world:%s" % (seed,))
        self.funcs = {}            # key -> correct source
        self.alts = {}             # key -> {alt name: dict(src, level, policy, what)}
        self.fname = {}            # key -> python name of the function
        self.rewrites = {}         # key -> a second correct implementation, written differently
        self.modules = []
        self.N = {}                # role -> identifier
        self.P = {}                # parameters (tables, thresholds ...)
        self._params(rng, weekend, rounding, odd_discount)
        if cons_min:
            self.P["consMin"] = cons_min
        self._build()

    # ..................................................................... parameters
    def _params(self, rng, weekend, rounding, odd_discount=False):
        S, P, N = self.skin, self.P, self.N
        site = S["site"]
        P["year"] = rng.choice((2029, 2030, 2031, 2033, 2034))
        P["prefix"] = S["site_prefix"]

        # names that vary with the seed
        N["charge_pct"] = rng.choice(("charge_pct", "billed_pct", "pct_of_charge"))
        N["commission_pct"] = rng.choice(("payout_pct", "commission_pct", "remit_pct"))
        N["day_kind"] = rng.choice(("day_kind", "kind_of_day", "calendar_kind"))
        N["account_class"] = rng.choice(("account_class", "class_of_account", "account_tier"))
        N["settle"] = rng.choice(("settle_for_account", "apply_account_terms", "finalise_for_account"))
        N["norm"] = "normalise_%s_code" % site
        N["number"] = "%s_number" % site
        N["region"] = "region_for_%s" % site
        N["units"] = "chargeable_%ss" % S["unit"]
        U = S["unit"].upper()
        N["UNIT_SIZE"] = "%s_SIZE" % U
        N["MIN_UNITS"] = "MIN_%sS" % U
        N["RANGES"] = "%s_RANGES" % site.upper()
        N["EXC"] = "REGION_EXCEPTIONS"
        N["WEEKEND"] = "WEEKEND_DAYS"
        N["HOLIDAYS"] = "FIXED_HOLIDAYS"
        N["CLOSURES"] = "ONE_OFF_CLOSURES"
        N["PREFIXES"] = "CLASS_PREFIXES"
        N["DEFAULT_CLASS"] = "DEFAULT_CLASS"
        N["DISCOUNT"] = "CLASS_DISCOUNT_PCT"
        N["MINIMUM"] = "CLASS_MINIMUM"
        pkg = S["pkg"]
        N["Base"] = pkg.capitalize() + "Error"
        N["SiteCodeError"] = site.capitalize() + "CodeError"
        N["UnknownSiteError"] = "Unknown" + site.capitalize() + "Error"
        N["Rejected"] = "RequestRejected"
        N["Unavailable"] = "ServiceUnavailable"
        for f in "ABCD":
            N[f] = S["flows"][f]["key"]
            N[f + "U"] = S["flows"][f]["key"].upper()
        sheet = S["sheet"]
        N["sheet"] = sheet
        N["SHEETS"] = "STORED_%sS" % sheet.upper()

        # module names
        M = self.M = {}
        M["errors"] = "errors"
        M["codes"] = "%s_codes" % site
        M["register"] = "%s_register" % site
        M["exceptions"] = "regional_exceptions"
        M["region_logic"] = "region_lookup"
        M["calendar"] = rng.choice(("service_calendar", "calendar_tables", "trading_calendar"))
        M["day_logic"] = rng.choice(("day_kinds", "day_classifier", "calendar_logic"))
        M["unit_policy"] = "%s_policy" % S["unit"]
        M["bands"] = rng.choice(("band_tables", "quantity_bands"))
        M["qty_logic"] = rng.choice(("quantity_rules", "quantity_logic"))
        M["money"] = rng.choice(("money_policy", "amount_policy"))
        M["pct_logic"] = rng.choice(("percent_math", "percentages"))
        M["classes"] = "account_classes"
        M["terms"] = rng.choice(("class_terms", "commercial_terms"))
        M["account_logic"] = rng.choice(("account_rules", "account_settlement"))
        for f in "ABC":
            M["tariff" + f] = "%s_tariff" % N[f]
            M["quotes" + f] = "%s_quotes" % N[f]
        M["period_logic"] = rng.choice(("billing_periods", "period_rules"))
        M["sheets"] = "stored_%ss" % sheet
        M["sheet_logic"] = "%s_totals" % sheet
        M["consolidation"] = "consolidation_terms"
        M["roster"] = "%s_roster" % S["crew"]
        M["payouts"] = "%s_payouts" % S["partner"]
        M["other_codes"] = "%s_codes" % S["other"]
        M["territories"] = "sales_territories"

        # ---- sites and regions
        regions = list(S["regions"])
        rng.shuffle(regions)
        P["regions"] = regions
        ranged, extra = regions[:5], regions[5]
        ranges, n = [], rng.randrange(1, 12)
        gap_after = rng.randrange(1, 4)
        for i, reg in enumerate(ranged):
            length = rng.randrange(95, 185)
            ranges.append((n, n + length - 1, reg))
            n += length
            if i == gap_after:
                P["gap"] = (n, n + rng.randrange(18, 40) - 1)
                n = P["gap"][1] + 1
        P["ranges"] = ranges
        P["max_site"] = ranges[-1][1]
        exc = {}
        picks = rng.sample(range(len(ranges)), 4)
        for j, idx in enumerate(picks):
            first, last, reg = ranges[idx]
            num = rng.randrange(first + 3, last - 3)
            other = extra if j == 0 else rng.choice([r for r in regions if r != reg])
            exc[self.canon(num)] = other
        gnum = rng.randrange(P["gap"][0], P["gap"][1] + 1)
        exc[self.canon(gnum)] = rng.choice(ranged)
        items = sorted(exc.items())
        rng.shuffle(items)
        P["exceptions"] = dict(items)

        # ---- calendar
        year = P["year"]
        P["weekend"] = weekend or rng.choice(((5, 6), (4, 5), (6,), (6, 0)))
        days = [datetime.date(year, 1, 1) + datetime.timedelta(d) for d in range(365)]
        is_we = lambda d: d.weekday() in P["weekend"]
        fixed = {(1, 1)}
        pool_we = [d for d in days if is_we(d) and d.month > 1]
        pool_wd = [d for d in days if not is_we(d) and d.month > 1]
        for d in rng.sample(pool_we, 2) + rng.sample(pool_wd, 4):
            fixed.add((d.month, d.day))
        P["fixed"] = tuple(sorted(fixed))
        free = [d for d in pool_wd if (d.month, d.day) not in fixed]
        closures = rng.sample(free, 3) + rng.sample([d for d in pool_we if (d.month, d.day) not in fixed], 1)
        P["closures"] = tuple(sorted(d.isoformat() for d in closures))

        # ---- quantities
        step = P["step"] = rng.choice(S["step_choices"])
        P["min_units"] = rng.choice((1, 1, 2))
        P["max_qty"] = step * 14
        b = S["bands"]
        a1 = rng.choice((step * 2, step * 3, step * 5 // 2))
        a2 = rng.choice((step * 6, step * 7, step * 8))
        c1 = rng.choice([x for x in (step * 3 // 2, step * 4, step * 7 // 2) if x != a1])
        c2 = rng.choice([x for x in (step * 5, step * 9, step * 10) if x != a2])
        P["bandsA"] = ((b[2], a2), (b[1], a1), (b[0], 0))
        P["bandsC"] = ((b[2], c2), (b[1], c1), (b[0], 0))

        # ---- rounding of charges
        P["rounding"] = rounding or rng.choice(("half_up", "ceil"))

        # ---- tariffs
        ratesA = {}
        for reg in regions:
            r = rng.randrange(90, 260) * 10
            row = {}
            for j, band in enumerate(b):
                v = int(r * (1.0, 0.86, 0.71)[j] / 10) * 10
                if rng.random() < 0.5:
                    v += 10 if (v // 10) % 2 == 0 else 0      # favour odd multiples of 10
                row[band] = v
            ratesA[reg] = row
        P["ratesA"] = ratesA
        P["upliftA"] = {"regular": 0, "weekend": rng.choice((15, 25, 35)), "holiday": rng.choice((45, 55, 65, 75))}
        P["rateB"] = {reg: rng.randrange(7, 30) * 10 for reg in regions}
        P["upliftB"] = {"regular": 0,
                        "weekend": rng.choice([x for x in (15, 25) if x != P["upliftA"]["weekend"]]),
                        "holiday": rng.choice([x for x in (35, 45, 55) if x != P["upliftA"]["holiday"]])}
        P["maxB"] = rng.choice((14, 21, 28))
        f0 = rng.randrange(14, 26) * 100
        P["flatC"] = {b[0]: f0, b[1]: f0 + rng.randrange(9, 19) * 100, b[2]: f0 + rng.randrange(24, 40) * 100}
        P["coverPct"] = rng.choice((2, 3, 4))
        P["coverCap"] = rng.randrange(60, 160) * 100
        P["remote"] = tuple(sorted(rng.sample(regions, 2)))
        P["remoteFee"] = rng.randrange(8, 30) * 50
        P["weekendFeeC"] = rng.randrange(6, 24) * 50

        # ---- account classes
        names = rng.choice((("key", "contract", "trial", "standard"),
                            ("partner", "framework", "starter", "regular"),
                            ("anchor", "volume", "pilot", "walk_in")))
        x = rng.choice("KMNPQW")
        y = rng.choice("ABEX")
        z = rng.choice([c for c in "DGHJLT" if c != x])
        P["class_names"] = names
        P["prefixes"] = ((x, names[1]), (x + y, names[0]), (z, names[2]))      # short BEFORE long, on purpose
        P["default_class"] = names[3]
        P["discount"] = {names[0]: rng.choice((11, 12, 13, 15, 17)), names[1]: rng.choice((5, 6, 7, 9)),
                         names[2]: 0, names[3]: 0}
        if odd_discount and P["discount"][names[0]] % 2 == 0 and P["discount"][names[1]] % 2 == 0:
            # Implement tasks: with an even percentage a discount never ends on exactly half a cent,
            # so round() (halves to the even neighbour) and "half a cent up" could not be told apart
            # in the discount step. One class with an odd percentage keeps that mistake observable.
            P["discount"][names[0]] += 1
        P["minimum"] = {names[0]: rng.choice((0, 600, 900)), names[1]: rng.randrange(12, 21) * 100,
                        names[2]: rng.randrange(35, 51) * 100, names[3]: rng.randrange(20, 31) * 100}
        P["default_letters"] = [c for c in "ABCEFRSUVXYZ" if c not in (x, z)]

        # ---- consolidation and stored sheets
        P["consMin"] = rng.choice((2, 3))
        P["consPct"] = rng.choice((3, 4, 6, 7))
        P["sheet_prefix"] = "".join(w[0] for w in S["sheet"].split("_")).upper()[:2].ljust(2, "S")

    # ..................................................................... small helpers
    def canon(self, number):
        return "%s-%03d" % (self.P["prefix"], number)

    def kind_of(self, iso):
        d = datetime.date.fromisoformat(iso)
        if (d.month, d.day) in self.P["fixed"] or iso in self.P["closures"]:
            return "holiday"
        return "weekend" if d.weekday() in self.P["weekend"] else "regular"

    def add_func(self, key, name, src, alts=None):
        self.funcs[key] = docstring_articles(src.strip("\n"))
        self.fname[key] = name
        if alts:
            self.alts[key] = {a: dict(d, src=docstring_articles(d["src"].strip("\n"))) for a, d in alts.items()}

    # ..................................................................... the modules
    def _build(self):
        S, P, N, M = self.skin, self.P, self.N, self.M
        site, Site, sites = S["site"], S["site"].capitalize(), S["site"] + "s"
        px, q, unit, uph = P["prefix"], S["qty_var"], S["unit"], S["unit_phrase"]
        step = P["step"]
        a, b, c = N["A"], N["B"], N["C"]
        AU, BU, CU = N["AU"], N["BU"], N["CU"]
        cp, pp, dk, ac, st = N["charge_pct"], N["commission_pct"], N["day_kind"], N["account_class"], N["settle"]
        norm, numf, regf, unitsf = N["norm"], N["number"], N["region"], N["units"]
        mods = []

        # ---- errors
        mods.append(Module(M["errors"], mdoc(
            "Errors raised on purpose.",
            "Callers catch %s to tell a refused request from a programming error." % N["Base"]),
            [("text", textwrap.dedent('''\
                class {Base}(Exception):
                    """Root of every error this project raises on purpose."""


                class {SiteCodeError}({Base}):
                    """A {site} code that cannot be brought to canonical form."""


                class {UnknownSiteError}({Base}):
                    """A well-formed {site} code that no register entry covers."""


                class {Rejected}({Base}):
                    """A request that breaks a documented limit."""


                class {Unavailable}({Base}):
                    """The service is not offered under the requested circumstances."""''').format(site=site, **N))],
            role="errors"))

        # ---- site codes (logic + its own rule; not a defect target)
        ex_num = self.rng.randrange(11, 99)
        self.add_func("norm", norm, '''
def {norm}(raw):
    """Canonical form of a {site} code as typed by a clerk; raises {SiteCodeError}."""
    text = str(raw).strip().upper()
    if not text.startswith({SITE}_PREFIX):
        raise {SiteCodeError}(raw)
    text = text[len({SITE}_PREFIX):]
    if text.startswith("-"):
        text = text[1:]
    if not text.isdigit() or len(text) > 3 or int(text) == 0:
        raise {SiteCodeError}(raw)
    return "%s-%03d" % ({SITE}_PREFIX, int(text))
'''.format(norm=norm, site=site, SITE=site.upper(), **{k: N[k] for k in ("SiteCodeError",)}))
        self.add_func("number", numf, '''
def {numf}(code):
    """The number part of a canonical {site} code."""
    return int(code.split("-")[1])
'''.format(numf=numf, site=site))
        mods.append(Module(M["codes"], mdoc(
            "%s codes." % Site,
            "The canonical form of a %s code is the prefix %s, a dash and exactly three digits, for example "
            "%s. Clerks type codes in many ways: %s accepts lower case, surrounding blanks, a missing dash "
            "and missing leading zeros, so ' %s%d ' and '%s-%d' both become '%s'. Anything else - another "
            "prefix, more than three digits, other characters, the number 000 - is refused with %s."
            % (site, px, self.canon(ex_num), norm, px.lower(), ex_num, px, ex_num, self.canon(ex_num),
               N["SiteCodeError"]),
            "Every other function of the project that takes a %s expects the canonical code." % site),
            [("text", '%s_PREFIX = "%s"' % (site.upper(), px)), ("func", "norm"), ("func", "number")],
            role="codes"))

        # ---- register (policy) / exceptions (policy) / region lookup (logic)
        r0 = P["ranges"][0]
        mods.append(Module(M["register"], mdoc(
            "%s register." % Site,
            "Each %s number belongs to the region whose range contains it. A range is written (first, last, "
            "region) and includes both its first and its last number: with (%d, %d, \"%s\") the %ss %s and %s "
            "are both in region %s." % (site, r0[0], r0[1], r0[2], site, self.canon(r0[0]), self.canon(r0[1]), r0[2]),
            "Numbers that no range covers are not in service; looking one up raises %s. A few %s are run by "
            "another region than their number suggests - those are listed in the module %s."
            % (N["UnknownSiteError"], sites, M["exceptions"])),
            [("text", tuple_table(N["RANGES"], P["ranges"]))], role="register"))
        e0 = next(iter(P["exceptions"]))
        mods.append(Module(M["exceptions"], mdoc(
            "Regional exceptions.",
            "A %s listed here is run by the region stated here. The exception always wins over the range "
            "table of the %s register, and it also covers %ss whose number lies in no range at all."
            % (site, site, site)),
            [("text", table(N["EXC"], P["exceptions"]))], role="exceptions"))
        body_ok = '''
def {regf}(code):
    """Region of a canonical {site} code (rules: {reg_mod} and {exc_mod})."""
    if code in {EXC}:
        return {EXC}[code]
    number = {numf}(code)
    for first, last, region in {RANGES}:
        if first <= number <= last:
            return region
    raise {UnknownSiteError}(code)
'''
        body_ranges_first = '''
def {regf}(code):
    """Region of a canonical {site} code (rules: {reg_mod} and {exc_mod})."""
    number = {numf}(code)
    for first, last, region in {RANGES}:
        if first <= number <= last:
            return region
    if code in {EXC}:
        return {EXC}[code]
    raise {UnknownSiteError}(code)
'''
        fmt = dict(regf=regf, site=site, numf=numf, reg_mod=M["register"], exc_mod=M["exceptions"], **N)
        self.add_func("region", regf, body_ok.format(**fmt), {
            "ranges_first": dict(src=body_ranges_first.format(**fmt), level="medium", policy=M["exceptions"],
                                 what="the range table is consulted before the exceptions, so an exception "
                                      "never overrides a range"),
            "upper_exclusive": dict(src=body_ok.replace("first <= number <= last", "first <= number < last").format(**fmt),
                                    level="clean", policy=M["register"],
                                    what="the last number of every range is treated as outside the range"),
        })
        mods.append(Module(M["region_logic"], mdoc(
            "Region lookup.", "Finds the region that runs a %s." % site), [("func", "region")], role="logic"))

        # ---- calendar (policy) and day kinds (logic)
        we = P["weekend"]
        we_words = " and ".join(WEEKDAYS[d] for d in we)
        mods.append(Module(M["calendar"], mdoc(
            "Service calendar.",
            "Every calendar day has exactly one kind, and prices depend on it:",
            "  holiday   a fixed public holiday (%s, written (month, day)) or a one-off closure\n"
            "            (%s, ISO dates)\n"
            "  weekend   a day whose weekday number is in %s, unless it is a holiday\n"
            "  regular   every other day" % (N["HOLIDAYS"], N["CLOSURES"], N["WEEKEND"]),
            "Weekday numbers are those of datetime.date.weekday(): Monday is 0 and Sunday is 6. A holiday that "
            "falls on a weekend day is a holiday, not a weekend day."),
            [("text", "%s = %s        # %s" % (N["WEEKEND"], pyval(tuple(we)), we_words)),
             ("text", "%s = %s" % (N["HOLIDAYS"], pyval(P["fixed"]))),
             ("text", "%s = %s" % (N["CLOSURES"], pyval(P["closures"])))], role="calendar"))
        dk_ok = '''
def {dk}(day):
    """Kind of an ISO date string: "holiday", "weekend" or "regular" (rules: {cal})."""
    date = datetime.date.fromisoformat(day)
    if (date.month, date.day) in {HOLIDAYS} or day in {CLOSURES}:
        return "holiday"
    if date.weekday() in {WEEKEND}:
        return "weekend"
    return "regular"
'''
        dk_weekend_first = '''
def {dk}(day):
    """Kind of an ISO date string: "holiday", "weekend" or "regular" (rules: {cal})."""
    date = datetime.date.fromisoformat(day)
    if date.weekday() in {WEEKEND}:
        return "weekend"
    if (date.month, date.day) in {HOLIDAYS} or day in {CLOSURES}:
        return "holiday"
    return "regular"
'''
        fmt = dict(dk=dk, cal=M["calendar"], **N)
        self.add_func("day_kind", dk, dk_ok.format(**fmt), {
            "weekend_first": dict(src=dk_weekend_first.format(**fmt), level="subtle", policy=M["calendar"],
                                  what="the weekend test runs before the holiday test, so a holiday on a "
                                       "weekend day is reported as a weekend day"),
            "no_closures": dict(src=dk_ok.replace(" or day in {CLOSURES}", "").format(**fmt), level="clean",
                                policy=M["calendar"], what="one-off closures are not treated as holidays"),
            "isoweekday": dict(src=dk_ok.replace("date.weekday()", "date.isoweekday()").format(**fmt),
                               level="subtle", policy=M["calendar"],
                               what="isoweekday() numbers Monday as 1, so every weekend test is one day late"),
        })
        mods.append(Module(M["day_logic"], mdoc(
            "Day classification.", "Turns a date into the day kind that the tariffs use."),
            [("func", "day_kind")], role="logic"))

        # ---- chargeable units (policy), bands (policy), quantity logic
        mu = P["min_units"]
        mods.append(Module(M["unit_policy"], mdoc(
            "Chargeable %ss." % uph,
            "Quantities are charged per %s of %d %s. A started %s counts in full, so %d %s are %d %ss, while "
            "exactly %d %s are %d: an exact multiple is never rounded up. For any quantity at least %s "
            "charged."
            % (uph, step, S["qty_unit"], uph, step * 2 + 1, S["qty_unit"], 3, unit.replace("_", " "),
               step * 2, S["qty_unit"], 2,
               ("%d %ss are" % (mu, uph)) if mu > 1 else ("one %s is" % uph))),
            [("text", "%s = %d" % (N["UNIT_SIZE"], step)), ("text", "%s = %d" % (N["MIN_UNITS"], mu))],
            role="unit_policy"))
        hi = P["bandsA"][0]
        mods.append(Module(M["bands"], mdoc(
            "Quantity bands.",
            "A tariff may price by band. Each table lists (band, lower bound) from the highest band down. A "
            "band applies from its lower bound upwards - the bound itself included - until the next band "
            "starts: with (\"%s\", %d) a quantity of exactly %d %s is in band %s and %d is not."
            % (hi[0], hi[1], hi[1], S["qty_unit"], hi[0], hi[1] - 1),
            "The bands of the %s tariff and of the %s tariff use the same names but different bounds; they "
            "have nothing to do with each other." % (a, c)),
            [("text", "%s_BANDS = %s" % (AU, pyval(P["bandsA"]))),
             ("text", "%s_BANDS = %s" % (CU, pyval(P["bandsC"])))], role="bands"))
        units_ok = '''
def {unitsf}({q}):
    """Number of chargeable {uph}s for a quantity (rules: {pol})."""
    units = ({q} + {UNIT_SIZE} - 1) // {UNIT_SIZE}
    return max(units, {MIN_UNITS})
'''
        fmt = dict(unitsf=unitsf, q=q, uph=uph, pol=M["unit_policy"], **N)
        self.add_func("units", unitsf, units_ok.format(**fmt), {
            "always_plus_one": dict(
                src=units_ok.replace("({q} + {UNIT_SIZE} - 1) // {UNIT_SIZE}", "{q} // {UNIT_SIZE} + 1").format(**fmt),
                level="clean", policy=M["unit_policy"],
                what="an exact multiple of the unit size is charged one unit too many"),
            "floor": dict(
                src=units_ok.replace("({q} + {UNIT_SIZE} - 1) // {UNIT_SIZE}", "{q} // {UNIT_SIZE}").format(**fmt),
                level="clean", policy=M["unit_policy"], what="a started unit is dropped instead of counted in full"),
        })
        band_ok = '''
def {f}_band({q}):
    """Band of a quantity under the {f} tariff (rules: {pol})."""
    for band, lower in {F}_BANDS:
        if {q} >= lower:
            return band
    return {F}_BANDS[-1][0]
'''
        for key, f, F in (("bandA", a, AU), ("bandC", c, CU)):
            fmt = dict(f=f, F=F, q=q, pol=M["bands"])
            self.add_func(key, "%s_band" % f, band_ok.format(**fmt), {
                "exclusive": dict(src=band_ok.replace(">= lower", "> lower").format(**fmt), level="clean",
                                  policy=M["bands"],
                                  what="a quantity exactly on a lower bound falls into the band below"),
            })
        mods.append(Module(M["qty_logic"], mdoc(
            "Quantity rules.", "Chargeable %ss and tariff bands of a quantity given in %s." % (uph, S["qty_unit"])),
            [("func", "units"), ("func", "bandA"), ("func", "bandC")], role="logic"))

        # ---- money (policy) and percent logic
        if P["rounding"] == "half_up":
            rule = ("the result is rounded to the nearest cent and exactly half a cent is rounded UP "
                    "(12.5 cents become 13 cents, 13.5 cents become 14 cents)")
            cp_body = "return (amount_cents * pct + 50) // 100"
            wrong = {
                "banker": ("return round(amount_cents * pct / 100)", "subtle",
                           "round() rounds exact halves to the even neighbour instead of up"),
                "floor": ("return amount_cents * pct // 100", "subtle",
                          "fractions of a cent are dropped, which is the payout rule"),
            }
        else:
            rule = ("any fraction of a cent is rounded UP to the next whole cent (12.01 cents become 13 cents); "
                    "whole-cent results are left alone")
            cp_body = "return (amount_cents * pct + 99) // 100"
            wrong = {
                "half_up": ("return (amount_cents * pct + 50) // 100", "subtle",
                            "fractions below half a cent are rounded down instead of up"),
                "floor": ("return amount_cents * pct // 100", "subtle",
                          "fractions of a cent are dropped, which is the payout rule"),
            }
        mods.append(Module(M["money"], mdoc(
            "Money.",
            "All amounts are whole cents (int). No function returns a fraction of a cent.",
            "Two percentage rules exist and they must not be mixed up.",
            "Charges - everything billed to an account: uplifts, discounts, cover, rebates - are computed "
            "with %s: %s." % (cp, rule),
            "Payouts - what the company remits to %ss - are computed with %s: fractions of a cent are "
            "dropped." % (S["partner"], pp)),
            [("text", 'CURRENCY = "EUR"'), ("text", "CENTS_PER_UNIT = 100")], role="money"))
        cp_tpl = '''
def {cp}(amount_cents, pct):
    """pct percent of an amount, as a charge (rounding: {money})."""
    {body}
'''
        self.add_func("charge_pct", cp, cp_tpl.format(cp=cp, money=M["money"], body=cp_body), {
            k: dict(src=cp_tpl.format(cp=cp, money=M["money"], body=v[0]), level=v[1], policy=M["money"], what=v[2])
            for k, v in wrong.items()})
        self.add_func("commission_pct", pp, '''
def {pp}(amount_cents, pct):
    """pct percent of an amount, as a payout (rounding: {money})."""
    return amount_cents * pct // 100
'''.format(pp=pp, money=M["money"]))
        mods.append(Module(M["pct_logic"], mdoc(
            "Percentages of money amounts.", "Helpers that take a percentage of an amount in cents."),
            [("func", "charge_pct"), ("func", "commission_pct")], role="logic"))

        # ---- account classes (policy), terms (policy), account logic
        pf = P["prefixes"]
        mods.append(Module(M["classes"], mdoc(
            "Account classes.",
            "The class of an account is read off its account code. The code is trimmed and upper-cased; among "
            "the prefixes in %s that the code starts with, the LONGEST one decides. The order of the table "
            "means nothing. A code that starts with none of the prefixes has the class %s."
            % (N["PREFIXES"], N["DEFAULT_CLASS"]),
            "Example: \"%s-2207\" is %s, \"%s-2207\" is %s." % (pf[1][0].lower(), pf[1][1], pf[0][0] + "Z", pf[0][1])),
            [("text", "%s = %s" % (N["PREFIXES"], pyval(pf))),
             ("text", '%s = "%s"' % (N["DEFAULT_CLASS"], P["default_class"]))], role="classes"))
        mods.append(Module(M["terms"], mdoc(
            "Commercial terms by account class.",
            "Two terms apply to every quote, in this order. First the class discount: %s percent are taken off "
            "the amount; the discount is a charge and is rounded as one. Then the class minimum: if what is "
            "left is below %s of the class, the minimum is charged instead. The minimum is always enforced "
            "last." % (N["DISCOUNT"], N["MINIMUM"])),
            [("text", table(N["DISCOUNT"], P["discount"], one_line=True)),
             ("text", table(N["MINIMUM"], P["minimum"], one_line=True))], role="terms"))
        ac_ok = '''
def {ac}(account):
    """Class of an account code (rules: {classes})."""
    code = account.strip().upper()
    best_prefix, best_class = "", {DEFAULT_CLASS}
    for prefix, name in {PREFIXES}:
        if code.startswith(prefix) and len(prefix) > len(best_prefix):
            best_prefix, best_class = prefix, name
    return best_class
'''
        ac_first = '''
def {ac}(account):
    """Class of an account code (rules: {classes})."""
    code = account.strip().upper()
    for prefix, name in {PREFIXES}:
        if code.startswith(prefix):
            return name
    return {DEFAULT_CLASS}
'''
        fmt = dict(ac=ac, classes=M["classes"], **N)
        self.add_func("account_class", ac, ac_ok.format(**fmt), {
            "first_match": dict(src=ac_first.format(**fmt), level="medium", policy=M["classes"],
                                what="the first matching prefix in table order wins instead of the longest"),
        })
        st_ok = '''
def {st}(amount_cents, account):
    """Apply the commercial terms of the account's class to an amount (rules: {terms})."""
    name = {ac}(account)
    amount_cents -= {cp}(amount_cents, {DISCOUNT}[name])
    return max(amount_cents, {MINIMUM}[name])
'''
        st_min_first = '''
def {st}(amount_cents, account):
    """Apply the commercial terms of the account's class to an amount (rules: {terms})."""
    name = {ac}(account)
    amount_cents = max(amount_cents, {MINIMUM}[name])
    return amount_cents - {cp}(amount_cents, {DISCOUNT}[name])
'''
        fmt = dict(st=st, ac=ac, cp=cp, terms=M["terms"], **N)
        self.add_func("settle", st, st_ok.format(**fmt), {
            "min_first": dict(src=st_min_first.format(**fmt), level="subtle", policy=M["terms"],
                              what="the minimum is enforced before the discount instead of last"),
            "payout_rounding": dict(src=st_ok.replace("{cp}(", "{pp}(").format(pp=pp, **fmt), level="subtle",
                                    policy=M["money"],
                                    what="the discount is computed with the payout helper, i.e. the wrong rounding"),
        })
        mods.append(Module(M["account_logic"], mdoc(
            "Account rules.", "Class lookup and the settlement step that every quote ends with."),
            [("func", "account_class"), ("func", "settle")], role="logic"))

        # ---- tariff A + quotes A
        mods.append(Module(M["tariffA"], mdoc(
            "%s tariff." % a.capitalize(),
            "%s_RATES[region][band] is the price in cents per chargeable %s; the band is the %s band of the "
            "quantity. The base price is that rate times the chargeable %ss." % (AU, uph, a, uph),
            "A day-kind uplift is added to the base price: %s_UPLIFT_PCT percent of it, by the kind of the "
            "day of service. The uplift is a charge." % AU),
            [("text", table("%s_RATES" % AU, P["ratesA"])),
             ("text", table("%s_UPLIFT_PCT" % AU, P["upliftA"], one_line=True))], role="tariff"))
        self.add_func("baseA", "%s_base" % a, '''
def {a}_base({site}, {q}):
    """Base price in cents of a {a} for a canonical {site} code, before uplifts."""
    region = {regf}({site})
    return {AU}_RATES[region][{a}_band({q})] * {unitsf}({q})
'''.format(a=a, AU=AU, site=site, q=q, regf=regf, unitsf=unitsf))
        self.add_func("quoteA", "quote_%s" % a, '''
def quote_{a}({site}_code, {q}, day, account):
    """Price in cents for {doc}."""
    {site} = {norm}({site}_code)
    base = {a}_base({site}, {q})
    uplifted = base + {cp}(base, {AU}_UPLIFT_PCT[{dk}(day)])
    return {st}(uplifted, account)
'''.format(a=a, AU=AU, site=site, q=q, norm=norm, cp=cp, dk=dk, st=st, doc=S["flows"]["A"]["doc"]))
        mods.append(Module(M["quotesA"], mdoc(
            "%s quotes." % a.capitalize(), "Price of %s." % S["flows"]["A"]["doc"]),
            [("func", "baseA"), ("func", "quoteA")], role="quotes"))

        # ---- tariff B + quotes B
        mods.append(Module(M["tariffB"], mdoc(
            "%s tariff." % b.capitalize().replace("_", " "),
            "%s_DAY_RATE[region] is the price in cents per chargeable %s and calendar day." % (BU, uph),
            "The billable period runs from the first day to the last day and BOTH of them count: a period "
            "that starts and ends on the same day is one day, Monday to Wednesday is three days. Periods of "
            "more than %s_MAX_DAYS days are refused (%s), and so are periods that end before they start."
            % (BU, N["Rejected"]),
            "Each day is priced on its own: the day rate times the chargeable %ss, plus that day's uplift of "
            "%s_UPLIFT_PCT percent by day kind. The uplift is a charge." % (uph, BU)),
            [("text", table("%s_DAY_RATE" % BU, P["rateB"])),
             ("text", table("%s_UPLIFT_PCT" % BU, P["upliftB"], one_line=True)),
             ("text", "%s_MAX_DAYS = %d" % (BU, P["maxB"]))], role="tariff"))
        days_ok = '''
def {b}_days(first_day, last_day):
    """Number of billable days of a period given as two ISO dates (rules: {tar})."""
    first = datetime.date.fromisoformat(first_day)
    last = datetime.date.fromisoformat(last_day)
    if last < first:
        raise {Rejected}("period ends before it starts")
    days = (last - first).days + 1
    if days > {BU}_MAX_DAYS:
        raise {Rejected}("period too long")
    return days
'''
        fmt = dict(b=b, tar=M["tariffB"], **N)
        self.add_func("daysB", "%s_days" % b, days_ok.format(**fmt), {
            "exclusive_end": dict(
                src=days_ok.replace("days = (last - first).days + 1", "days = max((last - first).days, 1)").format(**fmt),
                level="clean", policy=M["tariffB"],
                what="the last day of a period is not counted (except for one-day periods)"),
        })
        self.add_func("quoteB", "quote_%s" % b, '''
def quote_{b}({site}_code, {q}, first_day, last_day, account):
    """Price in cents for {doc}."""
    {site} = {norm}({site}_code)
    per_day = {BU}_DAY_RATE[{regf}({site})] * {unitsf}({q})
    start = datetime.date.fromisoformat(first_day)
    total = 0
    for offset in range({b}_days(first_day, last_day)):
        day = (start + datetime.timedelta(days=offset)).isoformat()
        total += per_day + {cp}(per_day, {BU}_UPLIFT_PCT[{dk}(day)])
    return {st}(total, account)
'''.format(b=b, BU=BU, site=site, q=q, norm=norm, regf=regf, unitsf=unitsf, cp=cp, dk=dk, st=st,
           doc=S["flows"]["B"]["doc"]))
        mods.append(Module(M["period_logic"], mdoc(
            "Billing periods.", "Counts the billable days of a period for the %s tariff." % b.replace("_", " ")),
            [("func", "daysB")], role="logic"))
        mods.append(Module(M["quotesB"], mdoc(
            "%s quotes." % b.capitalize().replace("_", " "), "Price of %s." % S["flows"]["B"]["doc"]),
            [("func", "quoteB")], role="quotes"))

        # ---- tariff C + quotes C
        mods.append(Module(M["tariffC"], mdoc(
            "%s tariff." % c.capitalize().replace("_", " "),
            "A flat fee by %s band of the quantity (%s_FLAT_FEE), plus cover: %s_COVER_PCT percent of the "
            "declared value - a charge - but never more than %s_COVER_CAP cents." % (c, CU, CU, CU),
            "A %s in one of the regions %s_REMOTE_REGIONS pays %s_REMOTE_FEE cents extra. On weekend days "
            "%s_WEEKEND_FEE cents are added. The service is not offered on holidays (%s)."
            % (site, CU, CU, CU, N["Unavailable"])),
            [("text", table("%s_FLAT_FEE" % CU, P["flatC"], one_line=True)),
             ("text", "%s_COVER_PCT = %d" % (CU, P["coverPct"])),
             ("text", "%s_COVER_CAP = %d" % (CU, P["coverCap"])),
             ("text", "%s_REMOTE_REGIONS = %s" % (CU, pyval(P["remote"]))),
             ("text", "%s_REMOTE_FEE = %d" % (CU, P["remoteFee"])),
             ("text", "%s_WEEKEND_FEE = %d" % (CU, P["weekendFeeC"]))], role="tariff"))
        self.add_func("quoteC", "quote_%s" % c, '''
def quote_{c}({site}_code, {q}, day, account, declared_value):
    """Price in cents for {doc}; declared_value is in cents."""
    kind = {dk}(day)
    if kind == "holiday":
        raise {Unavailable}("no {c} on holidays")
    {site} = {norm}({site}_code)
    amount = {CU}_FLAT_FEE[{c}_band({q})]
    amount += min({cp}(declared_value, {CU}_COVER_PCT), {CU}_COVER_CAP)
    if {regf}({site}) in {CU}_REMOTE_REGIONS:
        amount += {CU}_REMOTE_FEE
    if kind == "weekend":
        amount += {CU}_WEEKEND_FEE
    return {st}(amount, account)
'''.format(c=c, CU=CU, site=site, q=q, norm=norm, regf=regf, cp=cp, dk=dk, st=st,
           doc=S["flows"]["C"]["doc"], Unavailable=N["Unavailable"]))
        mods.append(Module(M["quotesC"], mdoc(
            "%s quotes." % c.capitalize().replace("_", " "), "Price of %s." % S["flows"]["C"]["doc"]),
            [("func", "quoteC")], role="quotes"))

        # ---- consolidation (policy), stored sheets (data), sheet totals (logic)
        sh, SH = N["sheet"], N["SHEETS"]
        shw = sh.replace("_", " ")
        mods.append(Module(M["consolidation"], mdoc(
            "Consolidation terms.",
            "A %s that has at least CONSOLIDATION_MIN_LINES lines earns a rebate of CONSOLIDATION_REBATE_PCT "
            "percent on the sum of its line prices. The rebate is a charge adjustment and is rounded as a "
            "charge. Each line is priced as a normal quote for the account of the %s first." % (shw, shw)),
            [("text", "CONSOLIDATION_MIN_LINES = %d" % P["consMin"]),
             ("text", "CONSOLIDATION_REBATE_PCT = %d" % P["consPct"])], role="consolidation"))
        self._make_sheets()
        self._sheets_module = Module(M["sheets"], mdoc(
            "Stored %ss." % shw,
            "A %s belongs to one account and has lines. A line is a tuple that starts with the service name:"
            % shw,
            '  ("%s", %s code, quantity, day)\n'
            '  ("%s", %s code, quantity, first day, last day)\n'
            '  ("%s", %s code, quantity, day, declared value in cents)' % (a, site, b, site, c, site),
            "Codes are stored as they were typed."),
            [("text", self._sheets_source())], role="sheets")
        mods.append(self._sheets_module)
        self.add_func("line_price", "%s_line_price" % sh, '''
def {sh}_line_price(line, account):
    """Price in cents of one {shw} line for the given account."""
    service = line[0]
    if service == "{a}":
        return quote_{a}(line[1], line[2], line[3], account)
    if service == "{b}":
        return quote_{b}(line[1], line[2], line[3], line[4], account)
    if service == "{c}":
        return quote_{c}(line[1], line[2], line[3], account, line[4])
    raise {Rejected}("unknown service %r" % (service,))
'''.format(sh=sh, shw=shw, a=a, b=b, c=c, Rejected=N["Rejected"]))
        total_ok = '''
def {sh}_total({sh}_id):
    """Total in cents of a stored {shw}: its line prices less the consolidation rebate."""
    sheet = {SH}[{sh}_id]
    total = sum({sh}_line_price(line, sheet["account"]) for line in sheet["lines"])
    if len(sheet["lines"]) >= CONSOLIDATION_MIN_LINES:
        total -= {cp}(total, CONSOLIDATION_REBATE_PCT)
    return total
'''
        fmt = dict(sh=sh, shw=shw, SH=SH, cp=cp)
        self.add_func("sheet_total", "%s_total" % sh, total_ok.format(**fmt), {
            "strictly_more": dict(src=total_ok.replace(">= CONSOLIDATION_MIN_LINES", "> CONSOLIDATION_MIN_LINES").format(**fmt),
                                  level="clean", policy=M["consolidation"],
                                  what="the rebate needs one line more than documented"),
        })
        mods.append(Module(M["sheet_logic"], mdoc(
            "%s totals." % shw.capitalize(), "Prices the lines of a stored %s and totals them." % shw),
            [("func", "line_price"), ("func", "sheet_total")], role="quotes"))

        # ---- decoys: look-alikes with different rules ------------------------------------
        rng = self.rng
        crew, CREW = S["crew"], S["crew"].upper()
        rest = rng.choice([d for d in ((5, 6), (4, 5), (6,), (0, 6), (2, 6)) if tuple(d) != tuple(we)])
        allowance = rng.randrange(18, 45) * 10
        long_shift = rng.choice((9, 10, 11))
        self.add_func("crew_kind", "%s_day_kind" % crew, '''
def {crew}_day_kind(day):
    """Roster kind of an ISO date string for {crew}s: "rest" or "duty"."""
    date = datetime.date.fromisoformat(day)
    return "rest" if date.weekday() in {CREW}_REST_DAYS else "duty"
'''.format(crew=crew, CREW=CREW))
        self.add_func("crew_allow", "%s_shift_allowance" % crew, '''
def {crew}_shift_allowance(day, hours):
    """Allowance in cents for one {crew} shift."""
    cents = 0
    if {crew}_day_kind(day) == "rest":
        cents += {CREW}_REST_DAY_ALLOWANCE
    if hours > {CREW}_LONG_SHIFT_HOURS:
        cents += (hours - {CREW}_LONG_SHIFT_HOURS) * {CREW}_OVERTIME_PER_HOUR
    return cents
'''.format(crew=crew, CREW=CREW))
        mods.append(Module(M["roster"], mdoc(
            "%s roster." % crew.capitalize(),
            "The roster of the %ss has its own rest days (%s_REST_DAYS, weekday numbers with Monday as 0). "
            "It is a staffing matter and has nothing to do with the service calendar: public holidays and "
            "closures are ordinary duty days here, and prices never depend on the roster." % (crew, CREW),
            "A shift on a rest day earns %s_REST_DAY_ALLOWANCE cents; every full hour beyond "
            "%s_LONG_SHIFT_HOURS hours earns %s_OVERTIME_PER_HOUR cents." % (CREW, CREW, CREW)),
            [("text", "%s_REST_DAYS = %s        # %s" % (CREW, pyval(tuple(rest)), " and ".join(WEEKDAYS[d] for d in rest))),
             ("text", "%s_REST_DAY_ALLOWANCE = %d" % (CREW, allowance)),
             ("text", "%s_LONG_SHIFT_HOURS = %d" % (CREW, long_shift)),
             ("text", "%s_OVERTIME_PER_HOUR = %d" % (CREW, rng.randrange(12, 30) * 50)),
             ("func", "crew_kind"), ("func", "crew_allow")], role="decoy"))

        partner, PARTNER = S["partner"], S["partner"].upper()
        tiers = {"bronze": rng.choice((3, 4)), "silver": rng.choice((5, 6)), "gold": rng.choice((8, 9))}
        floor_c = rng.randrange(4, 12) * 100
        self.add_func("payout", "%s_payout" % partner, '''
def {partner}_payout(amount_cents, tier):
    """Payout in cents to a {partner} of the given tier on an invoiced amount."""
    if amount_cents < {PARTNER}_PAYOUT_FLOOR:
        return 0
    return {pp}(amount_cents, {PARTNER}_PAYOUT_PCT[tier])
'''.format(partner=partner, PARTNER=PARTNER, pp=pp))
        self.add_func("payout_split", "%s_payout_split" % partner, '''
def {partner}_payout_split(amount_cents, tier, shares):
    """Split a {partner} payout over several payees; the first payee receives the remainder."""
    total = {partner}_payout(amount_cents, tier)
    each = total // shares
    return [total - each * (shares - 1)] + [each] * (shares - 1)
'''.format(partner=partner))
        mods.append(Module(M["payouts"], mdoc(
            "%s payouts." % partner.capitalize(),
            "A %s who brings in business receives a payout: %s_PAYOUT_PCT percent of the invoiced amount by "
            "tier. A payout is not a charge - it is computed with the payout rounding. Invoices below "
            "%s_PAYOUT_FLOOR cents earn nothing." % (partner, PARTNER, PARTNER),
            "When a payout is split, every payee gets the same whole number of cents and the first payee "
            "also gets what is left over."),
            [("text", table("%s_PAYOUT_PCT" % PARTNER, tiers, one_line=True)),
             ("text", "%s_PAYOUT_FLOOR = %d" % (PARTNER, floor_c)),
             ("func", "payout"), ("func", "payout_split")], role="decoy"))

        other, OTHER, opx = S["other"], S["other"].upper(), S["other_prefix"]
        self.add_func("other_norm", "normalise_%s_code" % other, '''
def normalise_{other}_code(raw):
    """Canonical form of a {other} code; raises {Rejected}."""
    text = "".join(str(raw).split()).upper().replace("-", "")
    if not text.startswith({OTHER}_PREFIX) or not text[len({OTHER}_PREFIX):].isdigit():
        raise {Rejected}("bad {other} code %r" % (raw,))
    digits = text[len({OTHER}_PREFIX):]
    if len(digits) != {OTHER}_DIGITS:
        raise {Rejected}("bad {other} code %r" % (raw,))
    return {OTHER}_PREFIX + digits
'''.format(other=other, OTHER=OTHER, Rejected=N["Rejected"]))
        mods.append(Module(M["other_codes"], mdoc(
            "%s codes." % other.capitalize(),
            "A %s code is the prefix %s followed by exactly %d digits, written without a dash, for example "
            "%s%s. Blanks and dashes typed by a clerk are removed; leading zeros are NOT added - a code with "
            "too few digits is refused (%s). These codes are unrelated to %s codes."
            % (other, opx, 4, opx, "0412", N["Rejected"], site)),
            [("text", '%s_PREFIX = "%s"' % (OTHER, opx)), ("text", "%s_DIGITS = 4" % OTHER),
             ("func", "other_norm")], role="decoy"))

        terr, n = [], 1
        for name in ("north", "centre", "south", "export"):
            length = rng.randrange(120, 260)
            terr.append((n, n + length, name))
            n += length
        self.add_func("territory", "territory_for_%s" % site, '''
def territory_for_{site}(code):
    """Sales territory of a canonical {site} code, or None."""
    number = {numf}(code)
    for first, last, territory in TERRITORY_RANGES:
        if first <= number < last:
            return territory
    return None
'''.format(site=site, numf=numf))
        mods.append(Module(M["territories"], mdoc(
            "Sales territories.",
            "Sales staff are organised in territories. A territory range is written (first, last, territory) "
            "and is half-open: the first number belongs to it, the last number does NOT - it is the first "
            "number of the next territory. Territories are a sales matter; they are not regions and no price "
            "depends on them. A %s outside every territory has none." % site),
            [("text", tuple_table("TERRITORY_RANGES", terr)), ("func", "territory")], role="decoy"))

        self.modules = mods
        self._make_rewrites()

    # ..................................................................... second renderings
    def _make_rewrites(self):
        """For every function that can carry the planted defect: a second CORRECT implementation
        that is written differently from the one in the listing.

        A bug-fix answer is judged on behaviour. A model that rewrites the function its own way
        instead of repairing the faulty line must pass exactly like one that restores the original
        text; these rewrites are that answer. The generator runs each one against the hidden cases
        of its task, and the self-test repeats it through the real grader (ref/<id>.alt.py).
        """
        S, P, N, F, R = self.skin, self.P, self.N, self.fname, self.rewrites
        q = S["qty_var"]
        R["region"] = '''
def {regf}(code):
    override = {EXC}.get(code)
    if override is not None:
        return override
    wanted = int(code[code.index("-") + 1:])
    matches = [region for first, last, region in {RANGES} if wanted in range(first, last + 1)]
    if not matches:
        raise {UnknownSiteError}(code)
    return matches[0]
'''.format(regf=F["region"], **N)
        R["day_kind"] = '''
def {dk}(day):
    year, month, day_of_month = (int(part) for part in day.split("-"))
    if day in {CLOSURES} or (month, day_of_month) in {HOLIDAYS}:
        return "holiday"
    weekday = datetime.date(year, month, day_of_month).weekday()
    return "weekend" if weekday in {WEEKEND} else "regular"
'''.format(dk=F["day_kind"], **N)
        R["units"] = '''
def {unitsf}({q}):
    units, rest = divmod({q}, {UNIT_SIZE})
    if rest:
        units += 1
    return units if units > {MIN_UNITS} else {MIN_UNITS}
'''.format(unitsf=F["units"], q=q, **N)
        for key, f, FU in (("bandA", N["A"], N["AU"]), ("bandC", N["C"], N["CU"])):
            R[key] = '''
def {f}_band({q}):
    reached = [(lower, band) for band, lower in {FU}_BANDS if lower <= {q}]
    if not reached:
        return min((lower, band) for band, lower in {FU}_BANDS)[1]
    return max(reached)[1]
'''.format(f=f, FU=FU, q=q)
        R["charge_pct"] = '''
def {cp}(amount_cents, pct):
    whole, rest = divmod(amount_cents * pct, 100)
    return whole + 1 if {test} else whole
'''.format(cp=F["charge_pct"], test="rest >= 50" if P["rounding"] == "half_up" else "rest")
        R["account_class"] = '''
def {ac}(account):
    code = account.upper().strip()
    hits = [(len(prefix), name) for prefix, name in {PREFIXES} if code[:len(prefix)] == prefix]
    return max(hits)[1] if hits else {DEFAULT_CLASS}
'''.format(ac=F["account_class"], **N)
        R["settle"] = '''
def {st}(amount_cents, account):
    name = {ac}(account)
    after_discount = amount_cents - {cp}(amount_cents, {DISCOUNT}[name])
    minimum = {MINIMUM}[name]
    return minimum if after_discount < minimum else after_discount
'''.format(st=F["settle"], ac=F["account_class"], cp=F["charge_pct"], **N)
        R["daysB"] = '''
def {b}_days(first_day, last_day):
    span = datetime.date.fromisoformat(last_day).toordinal() - datetime.date.fromisoformat(first_day).toordinal()
    if span < 0 or span + 1 > {BU}_MAX_DAYS:
        raise {Rejected}("period cannot be billed")
    return span + 1
'''.format(b=N["B"], BU=N["BU"], Rejected=N["Rejected"])
        for key in R:
            R[key] = R[key].strip("\n")

    # ..................................................................... stored sheets
    def _sheets_source(self):
        rows = []
        for sid, sheet in self.P["sheets"].items():
            lines = ",\n".join("            " + pyval(l) for l in sheet["lines"])
            rows.append('    "%s": {\n        "account": "%s",\n        "lines": (\n%s,\n        ),\n    },'
                        % (sid, sheet["account"], lines))
        return self.N["SHEETS"] + " = {\n" + "\n".join(rows) + "\n}"

    def replace_sheet(self, position, sheet_id, account, lines):
        """Put an engineered sheet in place of the stored sheet at `position` (trace questions)."""
        items = list(self.P["sheets"].items())
        items[position] = (sheet_id, {"account": account, "lines": tuple(lines)})
        self.P["sheets"] = dict(items)
        self._sheets_module.parts = [("text", self._sheets_source())]

    def _make_sheets(self):
        """Four stored sheets with 1-3 valid lines each (no line may raise)."""
        P, N = self.P, self.N
        rng = random.Random("sheets:%s" % (self.seed,))
        sheets = {}
        shapes = [("A", "B"), ("A", "C", "B"), ("C",), ("B", "A", "C")]
        rng.shuffle(shapes)
        for i, shape in enumerate(shapes):
            sid = "%s-%04d" % (P["sheet_prefix"], rng.randrange(100, 9900))
            while sid in sheets:
                sid = "%s-%04d" % (P["sheet_prefix"], rng.randrange(100, 9900))
            lines = []
            for f in shape:
                code = self.render_site(rng, self.rand_site(rng, valid=True), messy=rng.random() < 0.6)
                qty = self.rand_qty(rng)
                if f == "A":
                    lines.append((N["A"], code, qty, self.rand_day(rng)))
                elif f == "B":
                    first = self.rand_day(rng)
                    span = rng.randrange(1, 4)
                    last = (datetime.date.fromisoformat(first) + datetime.timedelta(span - 1)).isoformat()
                    if last[:4] != str(P["year"]):
                        first, last = "%d-06-10" % P["year"], "%d-06-11" % P["year"]
                    lines.append((N["B"], code, qty, first, last))
                else:
                    day = self.rand_day(rng)
                    while self.kind_of(day) == "holiday":
                        day = self.rand_day(rng)
                    lines.append((N["C"], code, qty, day, rng.randrange(40, 900) * 1000 + rng.randrange(0, 1000)))
            sheets[sid] = {"account": self.rand_account(rng, messy=False), "lines": tuple(lines)}
        P["sheets"] = sheets

    # ..................................................................... samplers
    def rand_site(self, rng, valid=True, kind=None):
        """A site NUMBER. kinds: plain, edge, exception, gap_exception, unknown."""
        P = self.P
        kind = kind or rng.choice(("plain", "plain", "plain", "edge", "exception", "exception", "gap_exception")
                                  if valid else ("unknown",))
        exc_nums = sorted(int(k.split("-")[1]) for k in P["exceptions"])
        in_gap = [n for n in exc_nums if P["gap"][0] <= n <= P["gap"][1]]
        if kind == "edge":
            first, last, _ = rng.choice(P["ranges"])
            return rng.choice((first, last))
        if kind == "exception":
            return rng.choice([n for n in exc_nums if n not in in_gap])
        if kind == "gap_exception":
            return in_gap[0]
        if kind == "unknown":
            cands = [n for n in range(P["gap"][0], P["gap"][1] + 1) if n not in in_gap]
            cands += list(range(P["max_site"] + 1, min(P["max_site"] + 40, 999) + 1))
            return rng.choice(cands)
        first, last, _ = rng.choice(P["ranges"])
        return rng.randrange(first, last + 1)

    def render_site(self, rng, number, messy=False):
        px = self.P["prefix"]
        if not messy:
            return self.canon(number)
        style = rng.randrange(5)
        if style == 0:
            return "%s%d" % (px.lower(), number)
        if style == 1:
            return " %s-%d" % (px, number)
        if style == 2:
            return "%s%03d " % (px.lower(), number)
        if style == 3:
            return "%s-%03d" % (px.lower(), number)
        return "%s %s-%d" % ("", px, number)

    def bad_site(self, rng):
        px = self.P["prefix"]
        other = "Q" if px != "Q" else "Z"
        return rng.choice(("%s-%d" % (other, rng.randrange(1, 900)), "%s-%d" % (px, rng.randrange(1000, 9999)),
                           "%s-12A" % px, "%s-000" % px, "%d" % rng.randrange(1, 900), px, "%s--14" % px,
                           self.padded_site(rng.randrange(1, 900))))

    def padded_site(self, number, style=0):
        """A code with four or five digits whose number has at most three: "T-0038". The
        documentation refuses more than three digits; a normaliser written from memory (strip the
        zeros, check the range) accepts it."""
        px = self.P["prefix"]
        return ("%s-0%03d" % (px, number), "%s0%03d " % (px.lower(), number), " %s-00%03d" % (px, number))[style % 3]

    def rand_qty(self, rng):
        P = self.P
        step = P["step"]
        r = rng.random()
        if r < 0.25:
            return step * rng.randrange(1, 13)
        if r < 0.5:
            bound = rng.choice([x for _, x in P["bandsA"] + P["bandsC"] if x > 0])
            return bound + rng.choice((-1, 0, 0, 1))
        if r < 0.6:
            return step * rng.randrange(1, 13) + rng.choice((-1, 1))
        return rng.randrange(1, P["max_qty"] + 1)

    def rand_day(self, rng, kind=None):
        P = self.P
        year = P["year"]
        kind = kind or rng.choice(("any", "any", "any", "fixed", "closure", "weekend", "weekend"))
        if kind == "fixed":
            m, d = rng.choice(P["fixed"])
            return "%d-%02d-%02d" % (year, m, d)
        if kind == "closure":
            return rng.choice(P["closures"])
        day = datetime.date(year, 1, 1) + datetime.timedelta(rng.randrange(365))
        if kind == "weekend":
            while day.weekday() not in P["weekend"]:
                day += datetime.timedelta(1)
                if day.year != year:
                    day = datetime.date(year, 1, 1)
        return day.isoformat()

    def rand_account(self, rng, messy=False, cls=None):
        P = self.P
        choices = [p for p, _ in P["prefixes"]] + [None, None]
        pre = rng.choice(choices) if cls is None else cls
        if pre is None:
            pre = rng.choice(P["default_letters"]) + rng.choice(P["default_letters"])
        elif len(pre) == 1 and rng.random() < 0.7:
            # second letter that does NOT complete the longer prefix
            longer = [p for p, _ in P["prefixes"] if len(p) == 2 and p[0] == pre]
            pre += rng.choice([c for c in "CFSUVZ" if not longer or c != longer[0][1]])
        code = "%s-%04d" % (pre, rng.randrange(1000, 9999))
        if messy:
            code = rng.choice((code.lower(), " " + code, code.lower() + " "))
        return code

    # ..................................................................... rendering and execution
    def sources(self, overrides=None):
        funcs = dict(self.funcs)
        for key, alt in (overrides or {}).items():
            funcs[key] = self.alts[key][alt]["src"]
        return funcs

    def core_code(self, overrides=None):
        return render_listing(self.modules, self.sources(overrides))

    def namespace(self, overrides=None, extra=""):
        ns = {"__name__": "lc_world_ns"}
        exec(compile(self.core_code(overrides) + "\n" + extra, "<world>", "exec"), ns)
        return ns

    def variants(self, levels=None):
        """[(key, alt)] of all wrong alternates, optionally only those of the given levels."""
        out = []
        for key in self.alts:
            for alt, d in self.alts[key].items():
                if levels is None or d["level"] in levels:
                    out.append((key, alt))
        return out

    def module_of(self, key):
        for m in self.modules:
            if key in m.func_keys():
                return m.name
        raise KeyError(key)

    # ..................................................................... hidden-test inputs
    def flow_args(self, rng, flow, messy=True, valid=True):
        """Arguments for quote_A / quote_B / quote_C."""
        num = self.rand_site(rng, valid=True)
        code = self.render_site(rng, num, messy=messy and rng.random() < 0.5)
        qty = self.rand_qty(rng)
        acct = self.rand_account(rng, messy=messy and rng.random() < 0.3)
        if flow == "A":
            return (code, qty, self.rand_day(rng), acct)
        if flow == "B":
            first = self.rand_day(rng)
            span = rng.choice((1, 1, 2, 2, 3, 4, 5, 7))
            last = (datetime.date.fromisoformat(first) + datetime.timedelta(span - 1)).isoformat()
            return (code, qty, first, last, acct)
        day = self.rand_day(rng)
        if valid:
            while self.kind_of(day) == "holiday":
                day = self.rand_day(rng)
        return (code, qty, day, acct, rng.randrange(20, 900) * 1000 + rng.randrange(0, 1000))

    def regression_calls(self, rng, n_flow=40):
        """[(function name, args)] covering every core function, valid and refused inputs."""
        P, F = self.P, self.fname
        calls = []
        add = lambda key, *args: calls.append((F[key], tuple(args)))
        # codes and regions
        for _ in range(14):
            add("norm", self.render_site(rng, self.rand_site(rng), messy=True))
        for _ in range(6):
            add("norm", self.bad_site(rng))
        for style in range(3):          # four or five digits, zero-padded: refused like any other long code
            add("norm", self.padded_site(self.rand_site(rng), style))
        for first, last, _ in P["ranges"]:
            add("region", self.canon(first))
            add("region", self.canon(last))
            add("region", self.canon((first + last) // 2))
        for code in P["exceptions"]:
            add("region", code)
        for _ in range(5):
            add("region", self.canon(self.rand_site(rng, kind="unknown")))
        # calendar
        year = P["year"]
        for m, d in P["fixed"]:
            add("day_kind", "%d-%02d-%02d" % (year, m, d))
        for iso in P["closures"]:
            add("day_kind", iso)
        start = datetime.date(year, 1, 1) + datetime.timedelta(rng.randrange(300))
        for off in range(14):
            add("day_kind", (start + datetime.timedelta(off)).isoformat())
        # quantities
        step = P["step"]
        qs = sorted(set([1, 2, step - 1, step, step + 1, 2 * step, 2 * step + 1, 5 * step, P["max_qty"]]
                        + [x + dlt for _, x in P["bandsA"] + P["bandsC"] if x > 0 for dlt in (-1, 0, 1)]
                        + [self.rand_qty(rng) for _ in range(8)]))
        add("units", 0)            # "for ANY quantity at least ..." - a rewrite that drops the minimum shows here
        for qv in qs:
            add("units", qv)
            add("bandA", qv)
            add("bandC", qv)
        # money
        for _ in range(16):
            add("charge_pct", rng.randrange(1, 90000), rng.choice((2, 3, 5, 7, 12, 15, 25, 35, 45, 55)))
        for amt, pct in ((250, 5), (350, 5), (1710, 15), (1890, 15), (10, 25), (30, 25), (1001, 1), (200, 50), (0, 15)):
            add("charge_pct", amt, pct)
        for _ in range(6):
            add("commission_pct", rng.randrange(1, 90000), rng.choice((3, 4, 5, 6, 8, 9)))
        # accounts
        for _ in range(12):
            add("account_class", self.rand_account(rng, messy=rng.random() < 0.4))
        for pre, _ in P["prefixes"]:
            add("account_class", "%s-%04d" % (pre, rng.randrange(1000, 9999)))
        for _ in range(16):
            add("settle", rng.choice((rng.randrange(100, 6000), rng.randrange(100, 60000))),
                self.rand_account(rng))
        for pre, name in P["prefixes"]:
            if P["discount"][name] and P["minimum"][name]:
                low = P["minimum"][name]
                for amount in (low - 1, low, low + rng.randrange(2, 60), low * 2 - rng.randrange(1, 9)):
                    add("settle", amount, self.rand_account(rng, cls=pre))
        # periods
        for _ in range(8):
            first = self.rand_day(rng)
            span = rng.choice((1, 2, 3, 5, 8, P["maxB"], P["maxB"] + 1, 0, -2))
            add("daysB", first, (datetime.date.fromisoformat(first) + datetime.timedelta(span - 1)).isoformat())
        # the three services
        for _ in range(n_flow):
            code, qty, day, acct = self.flow_args(rng, "A")
            add("quoteA", code, qty, day, acct)
        for _ in range(n_flow // 4):
            code, qty, day, acct = self.flow_args(rng, "A")
            add("baseA", self.canon(self.rand_site(rng)), qty)
        for _ in range(n_flow * 3 // 4):
            add("quoteB", *self.flow_args(rng, "B"))
        for _ in range(n_flow * 3 // 4):
            add("quoteC", *self.flow_args(rng, "C", valid=rng.random() < 0.9))
        # refused requests reach every service
        add("quoteA", self.bad_site(rng), step, self.rand_day(rng), self.rand_account(rng))
        add("quoteA", self.canon(self.rand_site(rng, kind="unknown")), step, self.rand_day(rng), self.rand_account(rng))
        add("quoteB", self.bad_site(rng), step, "%d-03-02" % year, "%d-03-04" % year, self.rand_account(rng))
        # stored sheets
        for sid, sheet in P["sheets"].items():
            add("sheet_total", sid)
            for line in sheet["lines"]:
                add("line_price", line, sheet["account"])
        return calls


def run_call(ns, name, args):
    """("ok", value) or ("raises", exception class name) - the form hidden cases are stored in."""
    try:
        return ("ok", ns[name](*args))
    except Exception as e:            # noqa: BLE001 - any exception is a result here
        return ("raises", type(e).__name__)
