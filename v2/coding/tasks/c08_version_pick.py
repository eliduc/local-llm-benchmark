"""c08 - parsing + ordering: pick the best version under a constraint, with a custom version order.

What the seed decides (all of it is stated in the prompt):
  the stages          three stage names out of eight sets; written directly after the numeric parts
                      or after a hyphen                                  (changes what is valid)
  the length          at most 3, 4 or 5 numeric parts                    (changes what is valid)
  the best version    the HIGHEST or the LOWEST one that qualifies; of equal versions the first or
                      the last one listed                                (changes the answer)
  the compatible      its operator sign (`~` or `^`) and its upper bound: the part before the last
  clause              one is increased ("minor": needs two parts), or the first part ("major")
                                                                         (changes the answer)
  the separator       clauses separated by `,`, `;` or `&`               (changes what is valid)
An answer written for another instance (for example the reference of the public set) rejects the
version strings and constraints of this one or picks another version; three of the wrong answers
below are the reference with ONE rule of another instance.
"""
from lib import harness as H

REF = '''\
import re

STAGES = <<STAGES>>                    # pre-release stages, earliest first
PARTS = <<PARTS>>                                    # the largest number of numeric parts
_VERSION = re.compile(r"(0|[1-9][0-9]*)((?:\\.(?:0|[1-9][0-9]*)){0,<<MORE>>})(?:<<JOIN>>(<<STAGE_RE>>)(<<STAGE_NUM>>))?")
_CLAUSE = re.compile(r"(>=|<=|==|!=|>|<|<<COMPAT_RE>>)\\s*(\\S+)")
FINAL = <<FINAL_DEF>>


def _parse(text):
    m = _VERSION.fullmatch(text) if isinstance(text, str) else None
    if not m:
        raise ValueError("bad version %r" % (text,))
    nums = [int(m.group(1))] + [int(x) for x in m.group(2).split(".")[1:]]
    stage = <<STAGE_KEY>>
    return nums, stage


def _key(nums, stage):
    return (<<PADDED>>, stage)


def _clauses(constraint):
    tests = []
    for part in constraint.split("<<SEP>>"):
        m = _CLAUSE.fullmatch(part.strip())
        if not m:
            raise ValueError("bad clause %r" % part)
        op, (nums, stage) = m.group(1), _parse(m.group(2))
        key = _key(nums, stage)
        if op == "<<COMPAT>>":
            if <<COMPAT_BAD>>:
                raise ValueError("bad compatible clause %r" % part)
            upper = _key(<<UPPER>>, <<FINAL_KEY>>)
            tests.append(lambda k, lo=key, hi=upper: lo <= k < hi)
        else:
            tests.append({">=": lambda k, v=key: k >= v, "<=": lambda k, v=key: k <= v,
                          "==": lambda k, v=key: k == v, "!=": lambda k, v=key: k != v,
                          ">": lambda k, v=key: k > v, "<": lambda k, v=key: k < v}[op])
    return tests


def best_version(available, constraint):
    tests = _clauses(constraint)
<<PARSE_ALL>>
    matching = [(text, key) for text, key in parsed if all(t(key) for t in tests)]
    finals = [(text, key) for text, key in matching if key[1][0] == FINAL]
    best = None
    for text, key in <<POOL>>:
        if best is None or key <<BETTER>> best[1]:
            best = (text, key)
    return best[0] if best else None
'''

PARSE_ALL = "    parsed = [(text, _key(*_parse(text))) for text in available]"
PARSE_SKIPPING = ("    parsed = []\n    for text in available:\n        try:\n"
                  "            parsed.append((text, _key(*_parse(text))))\n"
                  "        except ValueError:\n            pass")
STAGE_KEY = "(STAGES.index(m.group(3)), int(m.group(4))) if m.group(3) else (FINAL, 0)"
UPPER = {"minor": "nums[:-2] + [nums[-2] + 1]", "major": "[nums[0] + 1]"}
COMPAT_BAD = {"minor": "stage[0] != FINAL or len(nums) < 2", "major": "stage[0] != FINAL"}
STAGE_SETS = [["a", "b", "rc"], ["dev", "pre", "rc"], ["alpha", "beta", "rc"], ["x", "y", "z"],
              ["m", "n", "rc"], ["snap", "beta", "pre"], ["exp", "test", "cand"], ["p", "q", "r"]]
SEP_WORD = {",": "commas", ";": "semicolons", "&": "ampersands (`&`)"}
DIGITS = "0123456789"


def source(P, **mistake):
    """The reference of the instance `P`; every keyword plants ONE mistake."""
    f = dict(STAGES=repr(P["stages"]), PARTS=P["parts"], MORE=P["parts"] - 1, JOIN=P["join"],
             STAGE_RE="|".join(P["stages"]), STAGE_NUM="0|[1-9][0-9]*",
             COMPAT_RE={"~": "~", "^": "\\^"}[P["compat"]], COMPAT=P["compat"], FINAL_DEF="len(STAGES)",
             STAGE_KEY=STAGE_KEY, PADDED="tuple(nums + [0] * (PARTS - len(nums)))", SEP=P["sep"],
             COMPAT_BAD=COMPAT_BAD[P["scheme"]], UPPER=UPPER[P["scheme"]], FINAL_KEY="(FINAL, 0)",
             PARSE_ALL=PARSE_ALL, POOL="finals or matching",
             BETTER={(False, False): ">", (False, True): ">=", (True, False): "<", (True, True): "<="}[(P["lowest"], P["last"])])
    assert set(mistake) <= set(f), mistake
    f.update(mistake)
    return H.fill(REF, **f)


def oracle(P, available, constraint):
    """What `best_version` has to return, written a second time and another way (no regular
    expressions, the candidates sorted instead of scanned): the answer, or "error"."""
    stages, parts, final = P["stages"], P["parts"], len(P["stages"])

    def number(s):
        if not s or any(ch not in DIGITS for ch in s) or (len(s) > 1 and s[0] == "0"):
            raise ValueError(s)
        return int(s)

    def version(v):
        if not isinstance(v, str):
            raise ValueError(v)
        cut = next((k for k, ch in enumerate(v) if ch not in DIGITS and ch != "."), len(v))
        nums, tail = [number(x) for x in v[:cut].split(".")], v[cut:]
        if len(nums) > parts:
            raise ValueError(v)
        stage = (final, 0)
        if tail:
            if not tail.startswith(P["join"]):
                raise ValueError(v)
            tail = tail[len(P["join"]):]
            name = tail.rstrip(DIGITS)
            if name not in stages:
                raise ValueError(v)
            stage = (stages.index(name), number(tail[len(name):]))
        return nums, (tuple(nums + [0] * (parts - len(nums))), stage)

    try:
        tests = []
        for part in constraint.split(P["sep"]):
            part = part.strip()
            op = next((o for o in (">=", "<=", "==", "!=", ">", "<", P["compat"]) if part.startswith(o)), None)
            if op is None:
                raise ValueError(part)
            rest = part[len(op):].lstrip()
            if not rest or any(ch.isspace() for ch in rest):
                raise ValueError(part)
            nums, key = version(rest)
            if op == P["compat"]:
                if key[1][0] != final or (P["scheme"] == "minor" and len(nums) < 2):
                    raise ValueError(part)
                up = nums[:-2] + [nums[-2] + 1] if P["scheme"] == "minor" else [nums[0] + 1]
                tests.append((key, (tuple(up + [0] * (parts - len(up))), (final, 0))))
            else:
                tests.append((op, key))
        keys = [version(v)[1] for v in available]
    except ValueError:
        return "error"

    def holds(t, k):
        if isinstance(t[0], tuple):
            return t[0] <= k < t[1]
        return {">=": k >= t[1], "<=": k <= t[1], "==": k == t[1], "!=": k != t[1], ">": k > t[1], "<": k < t[1]}[t[0]]

    ok = [(k, v) for k, v in zip(keys, available) if all(holds(t, k) for t in tests)]
    pool = [x for x in ok if x[0][1][0] == final] or ok
    if not pool:
        return None
    target = (min if P["lowest"] else max)(k for k, _ in pool)
    same = [v for k, v in pool if k == target]
    return same[-1] if P["last"] else same[0]


def build(rng):
    # ---- the seeded rules; every one of them is stated in the prompt -------------------------
    P = {"stages": rng.choice(STAGE_SETS),
         "join": rng.choice(["", "-"]),                 # 2.0rc1 or 2.0-rc1
         "parts": rng.choice([3, 4, 5]),                # the largest number of numeric parts
         "lowest": rng.random() < 0.5,                  # the best version is the lowest / the highest
         "last": rng.random() < 0.5,                    # of equal versions: the last / the first listed
         "compat": rng.choice(["~", "^"]),
         "scheme": rng.choice(["minor", "major"]),      # the upper bound of the compatible clause
         "sep": rng.choice([",", ";", "&"])}
    stages, parts, join, sep, T = P["stages"], P["parts"], P["join"], P["sep"], P["compat"]
    minor = P["scheme"] == "minor"
    ref = source(P)
    fn = H.exec_source(ref)["best_version"]
    s0, s1, s2 = stages

    def V(nums, stage=None, n=None):                    # V("2.0", s2, 1) -> "2.0rc1" / "2.0-rc1"
        return nums if stage is None else "%s%s%s%d" % (nums, join, stage, n)

    def full(nums):                                     # "1.2" -> "1.2.0.0" (as many parts as allowed)
        return nums + ".0" * (parts - nums.count(".") - 1)

    def C(*clauses):                                    # clauses joined the way this instance writes them
        return (" & " if sep == "&" else sep + " ").join(clauses)

    cases = []
    ANY = object()

    def add(label, available, constraint, want=ANY):
        """One hidden case. `want` is the hand-checked expectation: a value for every instance, or
        {"hi": .., "lo": ..} by the direction, or {"first": .., "last": ..} by the rule for equal
        versions. The reference and the independent oracle must both give it."""
        try:
            got = fn(list(available), constraint)
        except ValueError:
            got = "error"
        assert got == oracle(P, list(available), constraint), (label, got)
        if isinstance(want, dict):
            want = want["lo" if P["lowest"] else "hi"] if "hi" in want else want["last" if P["last"] else "first"]
        assert want is ANY or got == want, (label, got, want)
        if got == "error":
            cases.append({"label": label, "args": (available, constraint), "raises": "ValueError"})
        else:
            cases.append({"label": label, "args": (available, constraint), "want": got})
        return got

    add("numeric, not text, comparison", ["1.0", "1.2", "1.10", "1.9"], ">=1.0", {"hi": "1.10", "lo": "1.0"})
    add("numeric comparison of the third part", ["2.9.1", "2.10.0", "2.9.12"], "<2.10", {"hi": "2.9.12", "lo": "2.9.1"})
    add("missing parts are zero: == matches", [full("1.2"), "1.3"], "==1.2", full("1.2"))
    add("equal versions: which one is returned", ["3.1.0", "3.1", full("3.1")], ">=3", {"first": "3.1.0", "last": full("3.1")})
    add("equal versions, other order", ["3.1", "3.1.0"], "<=" + full("3.1"), {"first": "3.1", "last": "3.1.0"})
    add("a final is preferred to a pre-release", ["1.4", V("2.0", s2, 1), V("0.9", s1, 3), "1.6"], ">=0.5",
        {"hi": "1.6", "lo": "1.4"})
    add("pre-release only when no final matches", ["0.9", V("2.0", s0, 2), V("2.0", s1, 1), V("2.0", s0, 1)], ">1.0",
        {"hi": V("2.0", s1, 1), "lo": V("2.0", s0, 1)})
    add("stage numbers compare numerically", [V("1.0", s2, 9), V("1.0", s2, 10), V("1.0", s2, 20), V("1.0", s2, 2)], "<1.0",
        {"hi": V("1.0", s2, 20), "lo": V("1.0", s2, 2)})
    add("stage order", [V("1.0", s0, 5), V("1.0", s2, 1), V("1.0", s1, 3)], "<1.0", {"hi": V("1.0", s2, 1), "lo": V("1.0", s0, 5)})
    add("a pre-release is below its final", [V("1.0", s2, 1), "0.9.9"], "<1.0", "0.9.9")
    add("a pre-release does not reach its final", [V("1.0", s2, 1)], ">=1.0", None)
    add("a pre-release alone is returned", [V("1.0", s2, 1)], "<1.0", V("1.0", s2, 1))
    # the compatible clause of this instance
    if minor:
        add("compatible clause, three parts", ["1.4.1", "1.4.2", "1.4.9", "1.5.0", "2.0"], T + "1.4.2", {"hi": "1.4.9", "lo": "1.4.2"})
        add("compatible clause, two parts", ["2.2", "2.3", "2.99.1", "3.0", "3.0.1"], T + "2.3", {"hi": "2.99.1", "lo": "2.3"})
        add("compatible clause: nothing below the next minor", ["1.4.1", "1.5.0", "1.9"], T + "1.4.2", None)
        add("compatible upper bound is a plain <", [V("1.5", s0, 1), "1.3"], T + "1.4.0", V("1.5", s0, 1))
        add("compatible clause needs two parts", ["7.1"], T + "7", "error")
    else:
        add("compatible clause, three parts", ["1.4.1", "1.4.2", "1.9.9", "2.0", "2.0.1"], T + "1.4.2", {"hi": "1.9.9", "lo": "1.4.2"})
        add("compatible clause, two parts", ["2.2", "2.3", "2.99.1", "3.0", "3.0.1"], T + "2.3", {"hi": "2.99.1", "lo": "2.3"})
        add("compatible clause: above the next minor", ["1.4.1", "1.5.0", "1.9"], T + "1.4.2", {"hi": "1.9", "lo": "1.5.0"})
        add("compatible upper bound is a plain <", [V("2.0", s0, 1), "1.3"], T + "1.4.0", V("2.0", s0, 1))
        add("compatible clause with one part", ["6.9", "7", "7.5.1", "8.0"], T + "7", {"hi": "7.5.1", "lo": "7"})
    add("compatible clause: the bound itself is not listed", ["1.4.1", "1.4.9", "2.0"], T + "1.4.2", "1.4.9")
    lead = [1, 2, 3, 4, 5][:parts]
    dotted = lambda xs: ".".join(map(str, xs))
    bound = [dotted(lead[:-2] + [lead[-2] + 1]), dotted(lead[:-2] + [lead[-2] + 1, 0])] if minor else ["2", full("2")]
    add("compatible clause with every part given",
        [dotted(lead[:-1] + [lead[-1] - 1]), dotted(lead[:-1] + [lead[-1] + 5])] + bound + ["2.0.1"],
        T + dotted(lead), dotted(lead[:-1] + [lead[-1] + 5]))
    add("compatible clause rejects a pre-release", ["7.1"], T + V("7.1", s0, 1), "error")
    add("the other compatible sign is no operator", ["1.5"], ("^" if T == "~" else "~") + "1.4", "error")
    add("all clauses must hold", ["1.0", "1.5", "1.7", "2.0", "2.5"], C(">=1.2", "<2.5", "!=2.0"), {"hi": "1.7", "lo": "1.5"})
    add("spaces around clauses and after operators", ["1.0", "1.5"], "  >= 1.2 %s<2 " % sep, "1.5")
    add("another separator between clauses", ["1.0", "1.5"], ">=1.2%s <2" % ("," if sep != "," else ";"), "error")
    add("!= compares versions, not strings", ["1.5.0", "1.4"], "!=1.5", "1.4")
    add("nothing matches", ["1.0", "2.0"], ">2.0", None)
    add("empty list", [], ">=1.0", None)
    add("empty list still validates the constraint", [], ">=1..0", "error")
    add("malformed version in the list, even if irrelevant", ["1.0", "1.x", "9.0"], ">=1.0", "error")
    add("leading zero in a version", ["1.02"], ">=1.0", "error")
    add("as many numeric parts as allowed", [full("2.0"), "1.9"], ">=1", {"hi": full("2.0"), "lo": "1.9"})
    add("one numeric part too many", [full("1.2") + ".5"], ">=1.0", "error")
    add("one numeric part too many in the constraint", ["1.0"], "<=" + full("1.2") + ".5", "error")
    add("unknown stage", [V("1.0", "gamma", 1)], ">=0", "error")
    add("stage without number", ["1.0%s%s" % (join, s0)], ">=0", "error")
    add("stage written %s" % ("without its hyphen" if join else "with a hyphen"),
        ["0.9", "1.0%s%s1" % ("" if join else "-", s2)], ">=0", "error")
    add("leading zero in a stage number", ["0.9", "1.0%s%s01" % (join, s2)], ">=0", "error")
    add("double zero as a stage number", ["2.1%s%s00" % (join, s1)], ">=0", "error")
    add("leading zero in a stage number of the constraint", ["1.0"], "<=2.0%s%s007" % (join, s0), "error")
    add("stage number zero is fine", [V("1.0", s0, 0), V("1.0", s0, 1)], "<1.0", {"hi": V("1.0", s0, 1), "lo": V("1.0", s0, 0)})
    add("empty clause", ["1.0"], ">=1.0" + sep, "error")
    add("unknown operator", ["1.0"], "=>1.0", "error")
    add("clause without operator", ["1.0"], "1.0", "error")
    add("empty constraint", ["1.0"], "", "error")

    def rv():
        nums = [rng.randint(0, 2), rng.randint(0, 3), rng.randint(0, 2), rng.randint(0, 1), rng.randint(0, 1)][:rng.randint(1, parts)]
        s = ".".join(map(str, nums))
        if rng.random() < 0.3:
            s = V(s, rng.choice(stages), rng.choice([1, 2, 3, 10]))
        return s

    def rc():
        op = rng.choice([">=", "<=", "==", "!=", ">", "<", T, ">=", "<"])
        if op == T:
            nums = [rng.randint(0, 2), rng.randint(0, 3), rng.randint(0, 2)][:rng.randint(2 if minor else 1, 3)]
            return op + ".".join(map(str, nums))
        return op + rv()

    # At least 40 random cases, and more until 20 of them have a version as the answer (some seeds
    # draw many constraints that nothing satisfies; a fixed count used to abort the generator there).
    n_some = n_rand = 0
    while n_rand < 40 or n_some < 20:
        assert n_rand < 200, (n_rand, n_some)
        available = [rv() for _ in range(rng.randint(2, 9))]
        constraint = C(*[rc() for _ in range(rng.randint(1, 2))])
        n_rand += 1
        r = add("random %d" % n_rand, available, constraint)
        n_some += r not in (None, "error")

    # ---- the prompt ---------------------------------------------------------------------------
    best, eq = ("lowest", "LOWEST") if P["lowest"] else ("highest", "HIGHEST")
    longest = {3: "1.2.5", 4: "1.2.0.5", 5: "1.2.0.5.1"}[parts]
    if join:
        stage_text = ("optionally followed by a hyphen, a pre-release stage and its number (the hyphen is required "
                      "there, and nothing else may stand between the parts)")
    else:
        stage_text = "optionally followed directly, with nothing in between, by a pre-release stage and its number"
    equal_forms = ["`1.2`", "`1.2.0`"] + (["`%s`" % full("1.2")] if parts > 3 else [])
    equal_forms = ", ".join(equal_forms[:-1]) + " and " + equal_forms[-1]
    if minor:
        compat_text = (
            "`%sV` (compatible) requires V to be a final version with at least two numeric parts; it "
            "means exactly `>=V` and `<U`, where U is V with its last numeric part removed and the new last "
            "part increased by one: `%s1.4.2` is `%s` and `%s2.3` is `%s`. There are no "
            "special cases: `<1.5` is satisfied by `%s`, so `%s1.4.2` accepts `%s`."
            % (T, T, C(">=1.4.2", "<1.5"), T, C(">=2.3", "<3"), V("1.5", s0, 1), T, V("1.5", s0, 1)))
        compat_err = "a `%s` clause whose version is not final or has only one numeric part" % T
    else:
        compat_text = (
            "`%sV` (compatible) requires V to be a final version, with any number of numeric parts; it "
            "means exactly `>=V` and `<U`, where U is the one-part version whose number is the FIRST "
            "numeric part of V increased by one: `%s1.4.2` is `%s` and `%s7` is `%s`. There are no "
            "special cases: `<2` is satisfied by `%s`, so `%s1.4.2` accepts `%s`."
            % (T, T, C(">=1.4.2", "<2"), T, C(">=7", "<8"), V("2.0", s0, 1), T, V("2.0", s0, 1)))
        compat_err = "a `%s` clause whose version is not final" % T
    examples = [(["1.4", V("2.0", s2, 1), "1.10"], ">=1.0"), (["0.9", V("2.0", s0, 2), V("2.0", s1, 1)], ">1.0"),
                (["1.4.9", "1.5.0", "2.1"], T + "1.4.2"), (["3.1.0", "3.1"], C(">=3", "!=3.2"))]
    prompt = (
        "Write a Python function `best_version(available, constraint)` that returns the best version from "
        "a list that satisfies a constraint. The versioning scheme is specific to this task; follow these "
        "rules, not the conventions of an existing packaging tool.\n\n"
        "VERSION STRINGS. A version is 1 to %d numeric parts separated by dots, %s: `7`, `1.2`, `%s`, `%s`, "
        "`%s`. Numeric parts and the stage number are decimal integers without leading zeros (`0` itself is "
        "fine). The stages are `%s`, `%s` and `%s`. A version without a stage is a *final* version. No other "
        "characters or spaces are allowed inside a version.\n\n"
        "ORDER. Compare the numeric parts left to right as integers, treating missing parts as 0 (so "
        "%s are EQUAL versions). If all numeric parts are equal, the stage "
        "decides: `%s` < `%s` < `%s` < final; for the same stage the stage number decides (as an integer). "
        "So `%s < %s < %s < 1.0 < %s`.\n\n"
        "CONSTRAINT. One or more clauses separated by %s; ALL clauses must hold. Whitespace around a "
        "clause and between its operator and its version is ignored. A clause is an operator followed by "
        "a version: `>=V`, `>V`, `<=V`, `<V`, `==V`, `!=V` compare with the order above (`==1.2` matches "
        "`1.2.0`). %s\n\n"
        "RESULT. In this task the best version is the %s one that qualifies, and a final version is "
        "preferred to a pre-release. Among the versions in `available` that satisfy the constraint: if at "
        "least one of them is final, return the %s final one; otherwise return the %s pre-release; if "
        "nothing satisfies the constraint return `None`. Return the string exactly as it appears in "
        "`available`; if several equal versions are %s, return the one that comes %s in `available`.\n\n"
        "ERRORS. Raise `ValueError` if `constraint` is malformed (an empty constraint, an empty clause, an "
        "unknown operator, an invalid version, or %s) - even when "
        "`available` is empty. Also raise `ValueError` if ANY string in `available` is not a valid "
        "version, even one that would not have been chosen.\n\n"
        "Examples: %s.\n\n"
        % (parts, stage_text, longest, V("2.0", s2, 1), V("1.4.2", s1, 10), s0, s1, s2, equal_forms, s0, s1, s2,
           V("1.0", s0, 2), V("1.0", s0, 10), V("1.0", s2, 1), V("1.0.1", s0, 1), SEP_WORD[sep], compat_text,
           eq, best, best, best, "last" if P["last"] else "first", compat_err,
           "; ".join("`best_version(%r, %r)` returns `%r`" % (a, c, fn(a, c)) for a, c in examples))
    ) + H.footer_python("`best_version`")
    for a, c in examples:
        assert fn(a, c) == oracle(P, a, c) and isinstance(fn(a, c), str)

    asserts = H.py_prelude() + H.cases_block("best_version", cases)
    other = "major" if minor else "minor"
    wrong = [
        {"label": "no_padding", "why": "numeric parts compared without padding: 1.2 != 1.2.0",
         "text": source(P, PADDED="tuple(nums)")},
        {"label": "no_final_preference", "why": "returns the %s match even if it is a pre-release and a final matches" % best,
         "text": source(P, POOL="matching")},
        {"label": "stage_number_as_text", "why": "stage number compared as a string (rc10 < rc9)",
         "text": source(P, STAGE_KEY="(STAGES.index(m.group(3)), m.group(4)) if m.group(3) else (FINAL, '')",
                        FINAL_KEY="(FINAL, '')")},
        {"label": "prerelease_above_final", "why": "pre-releases sorted after the final version of the same number",
         "text": source(P, STAGE_KEY="(STAGES.index(m.group(3)) + 1, int(m.group(4))) if m.group(3) else (0, 0)",
                        FINAL_DEF="0")},
        {"label": "compatible_bumps_last", "why": "the upper bound of the compatible clause increases the LAST numeric part",
         "text": source(P, UPPER="nums[:-1] + [nums[-1] + 1]")},
        {"label": "equal_versions_other_end",
         "why": "among equal versions returns the %s listed, not the %s" % (("first", "last") if P["last"] else ("last", "first")),
         "text": source(dict(P, last=not P["last"]))},
        {"label": "stage_number_leading_zeros", "why": "the stage number is matched with [0-9]+: 1.0rc01 is accepted",
         "text": source(P, STAGE_NUM="[0-9]+")},
        {"label": "skips_bad_versions", "why": "silently ignores malformed versions in the list instead of raising",
         "text": source(P, PARSE_ALL=PARSE_SKIPPING)},
        # the reference with ONE rule of another instance of this task
        {"label": "other_direction", "why": "returns the %s version that qualifies, this instance asks for the %s"
                                            % (("highest", "lowest") if P["lowest"] else ("lowest", "highest")),
         "text": source(dict(P, lowest=not P["lowest"]))},
        {"label": "compatible_other_scheme",
         "why": "the compatible clause of other instances: the upper bound increases the %s part"
                % ("first" if minor else "one before the last"),
         "text": source(dict(P, scheme=other))},
        {"label": "one_part_too_many", "why": "accepts versions with %d numeric parts, one more than this instance allows" % (parts + 1),
         "text": source(P, MORE=parts, PARTS=parts + 1)},
    ]
    assert wrong[6]["text"].count("([0-9]+))?") == 1
    for w in wrong:                           # on every seed: the hidden cases catch each of them
        assert H.failed_cases(w["text"], "best_version", cases), w["label"]
    return {"title": "Best version under a constraint (custom version order)", "group": "algorithmic",
            "category": "parsing", "difficulty": 3,
            "measures": "multi-part ordering with padding and stages, constraint clauses, final-over-pre-release rule, strict validation",
            "prompt": prompt, "verify_type": "python", "data": {"asserts": asserts},
            "ref": ref, "wrong": wrong, "_rules": {k: P[k] for k in ("parts", "lowest", "last", "scheme")}}
