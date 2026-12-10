# -*- coding: utf-8 -*-
"""'Which statement is wrong' items.

Two of the families are worked derivations with exactly one wrong step. They share one engine:
a derivation is a list of steps, each step computes its values from the values STATED in the
earlier steps; one step is replaced by a named mistake and the later steps are recomputed from
the wrong value (so the error is carried forward, not repeated). The solver re-derives every
step from what is stated before it and requires that exactly the planted step disagrees.

The third family is a list of claims about a generated graph, exactly one of them false.
"""
from math import gcd

from .common import Reject, footer, join_and, traps, draw
from .numtheory import factorize


class Step(object):
    def __init__(self, compute, render, mistakes=()):
        self.compute = compute          # env -> dict of the values this step states
        self.render = render            # (env_after, variant) -> text; variant None or the mistake name
        self.mistakes = list(mistakes)  # [(name, env -> dict, description)]


def run_derivation(steps, wrong=None):
    """State all steps. wrong = (index, mistake_name) or None. Returns (env_states, texts)."""
    env, texts, stated = {}, [], []
    for i, st in enumerate(steps):
        variant = None
        if wrong is not None and wrong[0] == i:
            name, fn, _ = [m for m in st.mistakes if m[0] == wrong[1]][0]
            vals, variant = fn(env), name
        else:
            vals = st.compute(env)
        env = dict(env)
        env.update(vals)
        stated.append(vals)
        texts.append(st.render(env, variant))
    return stated, texts


def wrong_steps(steps, stated):
    """Indices of the steps whose stated values do not follow from the earlier stated values."""
    env, bad = {}, []
    for i, st in enumerate(steps):
        if st.compute(env) != stated[i]:
            bad.append(i)
        env = dict(env)
        env.update(stated[i])
    return bad


def _plant(rng, steps, eligible=None):
    """Choose a mistake, state the derivation, check that exactly that step is wrong."""
    # The STEP is drawn first, uniformly among the steps that have a mistake model, and the
    # mistake second: a step with six ways to go wrong is then no likelier to be the answer than
    # a step with one, so the position of the answer carries no prior worth guessing from.
    where = [i for i, st in enumerate(steps) if st.mistakes and (eligible is None or i in eligible)]
    rng.shuffle(where)
    options = []
    for i in where:
        ms = [(i, m[0], m[2]) for m in steps[i].mistakes]
        rng.shuffle(ms)
        options += ms
    for i, name, desc in options:
        try:
            stated, texts = run_derivation(steps, (i, name))
        except (ZeroDivisionError, ValueError, Reject):
            continue
        if wrong_steps(steps, stated) != [i]:
            continue
        # a value of 0 or below ("0 perfect squares", "-2 divisors") would give the slip away at a glance
        if any(isinstance(v, int) and v < 1 for vals in stated for v in vals.values()):
            continue
        return i, name, desc, stated, texts
    raise Reject("no mistake yields exactly one wrong step")


def _derivation_item(rng, intro, steps, family_note, eligible=None, question=None):
    j, name, desc, stated, texts = _plant(rng, steps, eligible)
    n = len(steps)
    labels = ["S%d" % (i + 1) for i in range(n)]
    lines = [intro, ""]
    for lab, t in zip(labels, texts):
        lines.append("%s. %s" % (lab, t))
    lines += ["", question or
              "Exactly one of the numbered steps is wrong: it states a wrong value or applies an invalid rule. Every "
              "other step is correct given what is stated in the steps before it (a mistake is carried forward, it is "
              "not counted again). Which step is wrong?"]
    others = [i for i in range(n) if i != j]
    order = sorted(others, key=lambda i: (abs(i - j), -i))          # the neighbours first, then the last step
    cands = [(labels[i], "the step next to the wrong one (the error only becomes visible there)") for i in order[:2]]
    cands.append((labels[n - 1], "the final result (it is wrong only because the error was carried forward)"))
    cands.append((labels[0], "the first step"))
    tr = traps(labels[j], cands)
    return dict(
        verify_type="label", expected=labels[j], labels=labels,
        prompt="\n".join(lines) + footer("label", labels),
        traps=tr,
        estimate=dict(steps=n, wrong_step=j + 1, mistake=name, brute_force_cases=n),
        solution=("Re-deriving every step from the values stated before it: all steps agree except %s (%s). %s"
                  % (labels[j], desc, family_note)),
    ), j, name, stated


# ----------------------------------------------------------------------------------------------
# Family 1: a modular exponentiation by repeated squaring with one arithmetic slip
# ----------------------------------------------------------------------------------------------

def chain_steps(a, e, m):
    bits = [i for i in range(e.bit_length()) if (e >> i) & 1]
    top = e.bit_length() - 1
    steps = []

    def s_decomp(env):
        return {"parts": tuple(sorted((1 << i for i in bits), reverse=True))}

    def bad_decomp(env):
        parts = sorted((1 << i for i in bits), reverse=True)
        k = len(parts) // 2
        alt = parts[k] * 2 if parts[k] * 2 not in parts else parts[k] // 2
        if alt < 1 or alt in parts:
            raise Reject("no alternative power")
        parts[k] = alt
        return {"parts": tuple(sorted(parts, reverse=True))}

    steps.append(Step(s_decomp,
                      lambda env, v: "Write the exponent as a sum of powers of 2: %d = %s." % (e, " + ".join(map(str, env["parts"]))),
                      [("decomposition", bad_decomp, "the powers of 2 listed do not add up to %d" % e)]))

    def sq(i):
        def comp(env):
            prev = a % m if i == 1 else env["p%d" % (1 << (i - 1))]
            return {"p%d" % (1 << i): prev * prev % m}

        def bad(delta):
            def f(env):
                prev = a % m if i == 1 else env["p%d" % (1 << (i - 1))]
                return {"p%d" % (1 << i): (prev * prev + delta) % m}
            return f

        def rend(env, v):
            prev = a % m if i == 1 else env["p%d" % (1 << (i - 1))]
            return "%d^%d = (%d^%d)^2 = %d^2 = %d (mod %d)." % (a, 1 << i, a, 1 << (i - 1), prev, env["p%d" % (1 << i)], m)
        return Step(comp, rend, [("square%+d" % d, bad(d), "the square is reduced incorrectly modulo %d" % m)
                                 for d in (1, -1, 10, -10, 2, -3)])
    for i in range(1, top + 1):
        steps.append(sq(i))

    def val(env, p):
        return a % m if p == 1 else env["p%d" % p]

    def mul(k):
        # k-th multiplication: combine the first k+1 parts of the stated decomposition
        def comp(env):
            parts = env["parts"]
            if k >= len(parts):
                return {"acc%d" % k: env.get("acc%d" % (k - 1), 0)}
            left = val(env, parts[0]) if k == 1 else env["acc%d" % (k - 1)]
            return {"acc%d" % k: left * val(env, parts[k]) % m}

        def bad(delta):
            def f(env):
                parts = env["parts"]
                left = val(env, parts[0]) if k == 1 else env["acc%d" % (k - 1)]
                return {"acc%d" % k: (left * val(env, parts[k]) + delta) % m}
            return f

        def rend(env, v):
            parts = env["parts"]
            left = val(env, parts[0]) if k == 1 else env["acc%d" % (k - 1)]
            return ("%d^%d = %d^%d * %d^%d = %d * %d = %d (mod %d)."
                    % (a, sum(parts[:k + 1]), a, sum(parts[:k]), a, parts[k], left, val(env, parts[k]),
                       env["acc%d" % k], m))
        return Step(comp, rend, [("product%+d" % d, bad(d), "the product is reduced incorrectly modulo %d" % m)
                                 for d in (1, -1, 10, -10, 2, -3)])
    for k in range(1, len(bits)):
        steps.append(mul(k))
    return steps


def _chain_once(rng, level):
    m = rng.randrange(60, 200)
    a = rng.randrange(3, 30)
    if gcd(a, m) != 1 or a % m in (0, 1):
        raise Reject("base")
    e = rng.randrange(37, 120)
    if bin(e).count("1") not in (3, 4) or e.bit_length() not in (6, 7):
        raise Reject("exponent shape")
    steps = chain_steps(a, e, m)
    intro = ("Below is a step-by-step computation of %d^%d modulo %d by repeated squaring. Every line of the form "
             "\"a = b (mod %d)\" is a congruence: a and b leave the same remainder on division by %d."
             % (a, e, m, m, m))
    inst, j, name, stated = _derivation_item(
        rng, intro, steps,
        "The correct value is %d^%d = %d (mod %d)." % (a, e, pow(a, e, m), m))
    inst["params"] = dict(kind="chain", a=a, e=e, m=m, wrong=[j, name])
    return inst


def chain(rng, level):
    return draw(rng, lambda r: _chain_once(r, level), tries=100000)


# ----------------------------------------------------------------------------------------------
# Family 2: a worked solution with one conceptually wrong step
# ----------------------------------------------------------------------------------------------

def _lcm(*xs):
    out = 1
    for x in xs:
        out = out * x // gcd(out, x)
    return out


def incl_excl_steps(N, a, b, c):
    def single(x, key):
        return Step(lambda env: {key: N // x},
                    lambda env, v: "The multiples of %d among 1..%d number floor(%d/%d) = %d." % (x, N, N, x, env[key]),
                    [])

    def pair(x, y, key):
        def comp(env):
            return {key + "_m": _lcm(x, y), key: N // _lcm(x, y)}

        def prod(env):
            return {key + "_m": x * y, key: N // (x * y)}

        def rend(env, v):
            # one wording for the correct and the mistaken version: the step cannot be spotted by its phrasing
            return ("A number is divisible by both %d and %d exactly when it is divisible by their least common "
                    "multiple, which is %d: floor(%d/%d) = %d number%s."
                    % (x, y, env[key + "_m"], N, env[key + "_m"], env[key], "" if env[key] == 1 else "s"))
        ms = [("product", prod, "the least common multiple of %d and %d is %d, not their product %d (they are not "
               "coprime)" % (x, y, _lcm(x, y), x * y))] if gcd(x, y) > 1 else []
        return Step(comp, rend, ms)

    def triple():
        def comp(env):
            return {"abc_m": _lcm(a, b, c), "abc": N // _lcm(a, b, c)}

        def prod(env):
            return {"abc_m": a * b * c, "abc": N // (a * b * c)}

        def two(env):
            return {"abc_m": _lcm(a, b), "abc": N // _lcm(a, b)}

        def rend(env, v):
            return ("A number is divisible by all three exactly when it is divisible by the least common multiple "
                    "of %d, %d and %d, which is %d: floor(%d/%d) = %d number%s."
                    % (a, b, c, env["abc_m"], N, env["abc_m"], env["abc"], "" if env["abc"] == 1 else "s"))
        return Step(comp, rend, [("product3", prod, "the least common multiple of the three numbers is %d, not "
                                  "their product" % _lcm(a, b, c)),
                                 ("pairlcm", two, "the least common multiple of all three numbers is %d; %d is only "
                                  "the least common multiple of the first two" % (_lcm(a, b, c), _lcm(a, b)))])

    def combine():
        def comp(env):
            return {"union": env["a"] + env["b"] + env["c"] - env["ab"] - env["ac"] - env["bc"] + env["abc"]}

        def minus(env):
            return {"union": env["a"] + env["b"] + env["c"] - env["ab"] - env["ac"] - env["bc"] - env["abc"]}

        def drop(env):
            return {"union": env["a"] + env["b"] + env["c"] - env["ab"] - env["ac"] - env["bc"]}

        def rend(env, v):
            tail = {"sign": " - %d" % env["abc"], "omit": "", None: " + %d" % env["abc"]}[v]
            rule = {"sign": "add the single counts, subtract the pair counts and subtract the triple count",
                    "omit": "add the single counts and subtract the pair counts",
                    None: "add the single counts, subtract the pair counts and add the triple count back"}[v]
            return ("By inclusion-exclusion (%s), the number of integers in 1..%d divisible by at least one of the "
                    "three is %d + %d + %d - %d - %d - %d%s = %d."
                    % (rule, N, env["a"], env["b"], env["c"], env["ab"], env["ac"], env["bc"], tail, env["union"]))
        return Step(comp, rend, [("sign", minus, "inclusion-exclusion adds the triple intersection back, it does not subtract it"),
                                 ("omit", drop, "inclusion-exclusion needs the triple intersection added back")])

    def final():
        return Step(lambda env: {"none": N - env["union"]},
                    lambda env, v: ("Hence the number of integers in 1..%d divisible by none of %d, %d, %d is "
                                    "%d - %d = %d." % (N, a, b, c, N, env["union"], env["none"])), [])
    return [single(a, "a"), single(b, "b"), single(c, "c"), pair(a, b, "ab"), pair(a, c, "ac"), pair(b, c, "bc"),
            triple(), combine(), final()]


def congruence_steps(a, b, m):
    g = gcd(a, m)
    a1, b1, m1 = a // g, b // g, m // g

    def s1():
        return Step(lambda env: {"g": g},
                    lambda env, v: ("gcd(%d, %d) = %d, and %d divides %d, so the congruence %dx = %d (mod %d) has "
                                    "solutions." % (a, m, env["g"], env["g"], b, a, b, m)), [])

    def s2():
        def comp(env):
            return {"a1": a // env["g"], "b1": b // env["g"], "m2": m // env["g"]}

        def keep(env):
            return {"a1": a // env["g"], "b1": b // env["g"], "m2": m}

        def rend(env, v):
            if v == "modulus":
                return ("Dividing both sides by %d gives the equivalent congruence %dx = %d (mod %d)."
                        % (env["g"], env["a1"], env["b1"], env["m2"]))
            return ("Dividing both sides and the modulus by %d gives the equivalent congruence %dx = %d (mod %d)."
                    % (env["g"], env["a1"], env["b1"], env["m2"]))
        return Step(comp, rend, [("modulus", keep, "when a congruence is divided by a common factor of both sides "
                                  "and the modulus, the modulus must be divided too: the correct modulus is %d" % m1)])

    def s3():
        def comp(env):
            return {"inv": pow(env["a1"], -1, env["m2"])}

        def rend(env, v):
            return ("%d is an inverse of %d modulo %d, because %d * %d = %d = %d * %d + 1."
                    % (env["inv"], env["a1"], env["m2"], env["a1"], env["inv"], env["a1"] * env["inv"],
                       (env["a1"] * env["inv"]) // env["m2"], env["m2"]))
        return Step(comp, rend, [])

    def s4():
        def comp(env):
            return {"x0": env["b1"] * env["inv"] % env["m2"]}

        def nomul(env):
            return {"x0": env["b1"] * env["a1"] % env["m2"]}

        def rend(env, v):
            if v == "noinverse":
                return ("Multiplying both sides of the congruence from S2 by %d isolates x: x = %d * %d = %d (mod %d)."
                        % (env["a1"], env["b1"], env["a1"], env["x0"], env["m2"]))
            return ("Multiplying both sides of the congruence from S2 by %d isolates x: x = %d * %d = %d (mod %d)."
                    % (env["inv"], env["b1"], env["inv"], env["x0"], env["m2"]))
        return Step(comp, rend, [("noinverse", nomul, "the congruence must be multiplied by the inverse found in the "
                                  "previous step, not by the coefficient itself")])

    def s5():
        def comp(env):
            return {"count": m // env["m2"]}

        def one(env):
            return {"count": 1}

        def rend(env, v):
            if v == "unique":
                return ("A linear congruence has exactly one solution modulo its original modulus, so among "
                        "0, 1, ..., %d there is exactly %d solution." % (m - 1, env["count"]))
            return ("The residues modulo %d that are congruent to %d modulo %d are %d, %d + %d, %d + 2*%d, ...: "
                    "among 0, 1, ..., %d there %s %d / %d = %d solution%s."
                    % (m, env["x0"], env["m2"], env["x0"], env["x0"], env["m2"], env["x0"], env["m2"], m - 1,
                       "is" if env["count"] == 1 else "are", m, env["m2"], env["count"],
                       "" if env["count"] == 1 else "s"))
        return Step(comp, rend, [("unique", one, "a class modulo %d splits into %d classes modulo %d, so there are %d "
                                  "solutions, not one" % (m1, g, m, g))])

    def s6():
        def comp(env):
            return {"largest": env["x0"] + (env["count"] - 1) * env["m2"]}

        def rend(env, v):
            return ("The largest of them is %d + %d * %d = %d."
                    % (env["x0"], env["count"] - 1, env["m2"], env["largest"]))
        return Step(comp, rend, [])
    return [s1(), s2(), s3(), s4(), s5(), s6()]


def divisor_steps(exps):
    """exps: [(prime, exponent)] with prime 2 first."""
    (p2, e2) = exps[0]
    rest = exps[1:]
    N = 1
    for p, e in exps:
        N *= p ** e
    fact = " * ".join("%d^%d" % (p, e) if e > 1 else str(p) for p, e in exps)

    def prod(xs):
        out = 1
        for x in xs:
            out *= x
        return out

    def s1():
        def rend(env, v):
            if v == "noplus":
                return ("%d = %s. A divisor is fixed by choosing each exponent, so the number of positive divisors "
                        "is %s = %d." % (N, fact, " * ".join(str(e) for _, e in exps), env["D"]))
            return ("%d = %s. A divisor is fixed by choosing each exponent between 0 and its maximum, so the number "
                    "of positive divisors is %s = %d." % (N, fact, " * ".join("(%d+1)" % e for _, e in exps), env["D"]))
        return Step(lambda env: {"D": prod(e + 1 for _, e in exps)}, rend,
                    [("noplus", lambda env: {"D": prod(e for _, e in exps)},
                      "each exponent can take e+1 values (0..e), not e")])

    def s2():
        def rend(env, v):
            return ("A divisor is odd exactly when its exponent of 2 is 0, so there are %s = %d odd divisors."
                    % (" * ".join("(%d+1)" % e for _, e in rest), env["O"]))
        return Step(lambda env: {"O": prod(e + 1 for _, e in rest)}, rend, [])

    def s3():
        return Step(lambda env: {"E": env["D"] - env["O"]},
                    lambda env, v: "So the number of even divisors is %d - %d = %d." % (env["D"], env["O"], env["E"]), [])

    def s4():
        def rend(env, v):
            if v == "halves":
                return ("A divisor is a perfect square exactly when every exponent is even; an exponent with maximum "
                        "e has floor(e/2) even values, so there are %s = %d perfect-square divisors."
                        % (" * ".join(str(e // 2) for _, e in exps), env["Q"]))
            return ("A divisor is a perfect square exactly when every exponent is even; an exponent with maximum e "
                    "has floor(e/2)+1 even values (0, 2, ...), so there are %s = %d perfect-square divisors."
                    % (" * ".join(str(e // 2 + 1) for _, e in exps), env["Q"]))
        return Step(lambda env: {"Q": prod(e // 2 + 1 for _, e in exps)}, rend,
                    [("halves", lambda env: {"Q": prod(e // 2 for _, e in exps)},
                      "the even exponents are 0, 2, ..., so there are floor(e/2)+1 of them (0 was forgotten)")])

    def s5():
        def rend(env, v):
            return ("A perfect-square divisor is odd exactly when its exponent of 2 is 0, so there are %s = %d odd "
                    "perfect-square divisors." % (" * ".join(str(e // 2 + 1) for _, e in rest), env["OQ"]))
        return Step(lambda env: {"OQ": prod(e // 2 + 1 for _, e in rest)}, rend, [])

    def s6():
        def rend(env, v):
            if v == "all":
                return ("Since %d is even, every one of its perfect-square divisors is even, so there are %d even "
                        "perfect-square divisors." % (N, env["EQ"]))
            return ("So the number of even perfect-square divisors is %d - %d = %d." % (env["Q"], env["OQ"], env["EQ"]))
        return Step(lambda env: {"EQ": env["Q"] - env["OQ"]}, rend,
                    [("all", lambda env: {"EQ": env["Q"]},
                      "perfect-square divisors with exponent of 2 equal to 0 are odd; they are not even")])

    def s7():
        def rend(env, v):
            sub = env["Q"] if v == "allsquares" else env["EQ"]
            return ("Removing the perfect squares from the even divisors, the number of even divisors that are not "
                    "perfect squares is %d - %d = %d." % (env["E"], sub, env["F"]))
        return Step(lambda env: {"F": env["E"] - env["EQ"]}, rend,
                    [("allsquares", lambda env: {"F": env["E"] - env["Q"]},
                      "only the EVEN perfect squares are among the even divisors; subtracting all perfect squares "
                      "removes too much")])
    return [s1(), s2(), s3(), s4(), s5(), s6(), s7()], N


def _flawed_once(rng, level):
    kind = rng.choice(["incl_excl", "congruence", "divisors"])
    if kind == "incl_excl":
        a, b, c = sorted(rng.sample([4, 6, 8, 9, 10, 12, 14, 15, 18, 20, 21], 3))
        if sum(gcd(x, y) > 1 for x, y in ((a, b), (a, c), (b, c))) < 2 or _lcm(a, b, c) > 700:
            raise Reject("want at least two non-coprime pairs")
        N = rng.randrange(600, 2000)
        steps = incl_excl_steps(N, a, b, c)
        intro = ("Problem: how many integers from 1 to %d are divisible by none of %d, %d and %d?\n\n"
                 "A proposed solution:" % (N, a, b, c))
        params = dict(kind=kind, N=N, a=a, b=b, c=c)
        true = N - sum(1 for x in range(1, N + 1) if x % a == 0 or x % b == 0 or x % c == 0)
        note = "The correct final answer is %d." % true
    elif kind == "congruence":
        g = rng.choice([2, 3, 4, 5, 6])
        m1 = rng.randrange(11, 40)
        a1 = rng.randrange(2, m1)
        m = g * m1
        if gcd(a1, m) != 1 or gcd(a1, m1) != 1:
            raise Reject("need a coefficient invertible both ways")
        b1 = rng.randrange(1, m1)
        a, b = a1 * g, b1 * g
        if pow(a1, -1, m1) in (1, m1 - 1) or pow(a1, -1, m) == pow(a1, -1, m1):
            raise Reject("trivial inverse")
        steps = congruence_steps(a, b, m)
        intro = ("Problem: find all solutions x in {0, 1, ..., %d} of the congruence %dx = %d (mod %d), and state "
                 "the largest one. (Here \"u = v (mod n)\" means that u - v is divisible by n.)\n\n"
                 "A proposed solution:" % (m - 1, a, b, m))
        params = dict(kind=kind, a=a, b=b, m=m)
        sols = [x for x in range(m) if (a * x - b) % m == 0]
        note = "The correct solutions are %s." % ", ".join(map(str, sols))
    else:
        e2 = rng.choice([2, 3, 4, 5, 6])
        primes = rng.sample([3, 5, 7, 11], 2)
        exps = [(2, e2)] + [(p, rng.choice([1, 2, 3, 4])) for p in sorted(primes)]
        steps, N = divisor_steps(exps)
        if N > 10 ** 7:
            raise Reject("too big")
        intro = ("Problem: how many even positive divisors of %d are not perfect squares?\n\nA proposed solution:" % N)
        params = dict(kind=kind, exps=[list(x) for x in exps])
        divs = [d for d in range(1, int(N ** 0.5) + 1) if N % d == 0]
        divs = set(divs) | set(N // d for d in divs)
        true = sum(1 for d in divs if d % 2 == 0 and int(round(d ** 0.5)) ** 2 != d)
        note = "The correct final answer is %d." % true
    inst, j, name, stated = _derivation_item(rng, intro, steps, note)
    params["wrong"] = [j, name]
    inst["params"] = params
    return inst


def flawed(rng, level):
    return draw(rng, lambda r: _flawed_once(r, level), tries=100000)


# ----------------------------------------------------------------------------------------------
# Family 3: claims about a graph, exactly one false
# ----------------------------------------------------------------------------------------------

def graph_facts(n, edges):
    adj = [set() for _ in range(n)]
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)

    def bfs(src, removed_node=None, removed_edge=None):
        dist = {src: 0}
        q = [src]
        for u in q:
            for w in adj[u]:
                if w == removed_node or w in dist:
                    continue
                if removed_edge and {u, w} == set(removed_edge):
                    continue
                dist[w] = dist[u] + 1
                q.append(w)
        return dist
    dist = [bfs(s) for s in range(n)]
    tri = sum(1 for a in range(n) for b in adj[a] if b > a for c in adj[b] if c > b and c in adj[a])
    colour, bip = {}, True
    for s in range(n):
        if s in colour:
            continue
        colour[s] = 0
        q = [s]
        for u in q:
            for w in adj[u]:
                if w not in colour:
                    colour[w] = 1 - colour[u]
                    q.append(w)
                elif colour[w] == colour[u]:
                    bip = False
    return dict(adj=adj, dist=dist, triangles=tri, bipartite=bip, bfs=bfs)


def claim_truth(claim, n, edges, facts=None):
    f = facts or graph_facts(n, edges)
    kind = claim[0]
    if kind == "degree":
        return len(f["adj"][claim[1]]) == claim[2]
    if kind == "dist":
        return f["dist"][claim[1]].get(claim[2]) == claim[3]
    if kind == "triangles":
        return f["triangles"] == claim[1]
    if kind == "oddcycle":
        return (not f["bipartite"]) == claim[1]
    if kind == "cut":
        rest = [v for v in range(n) if v != claim[1]]
        connected = len(f["bfs"](rest[0], removed_node=claim[1])) == n - 1
        return (not connected) == claim[2]
    if kind == "bridge":
        connected = len(f["bfs"](claim[1], removed_edge=(claim[1], claim[2]))) == n
        return (not connected) == claim[3]
    if kind == "odddeg":
        return sum(1 for v in range(n) if len(f["adj"][v]) % 2) == claim[1]
    if kind == "common":
        return len(f["adj"][claim[1]] & f["adj"][claim[2]]) == claim[3]
    if kind == "diameter":
        return max(max(d.values()) for d in f["dist"]) == claim[1]
    if kind == "atdist2":
        return sum(1 for v, d in f["dist"][claim[1]].items() if d == 2) == claim[2]
    raise ValueError(kind)


def _claim_text(claim, names):
    kind = claim[0]
    if kind == "degree":
        return "Node %s has exactly %d neighbour%s." % (names[claim[1]], claim[2], "" if claim[2] == 1 else "s")
    if kind == "dist":
        return ("The shortest path between %s and %s uses exactly %d connection%s."
                % (names[claim[1]], names[claim[2]], claim[3], "" if claim[3] == 1 else "s"))
    if kind == "triangles":
        return ("The graph contains exactly %d triangle%s (sets of three nodes that are pairwise connected)."
                % (claim[1], "" if claim[1] == 1 else "s"))
    if kind == "oddcycle":
        if claim[1]:
            return "The graph contains a cycle with an odd number of nodes."
        return "The graph contains no cycle with an odd number of nodes."
    if kind == "cut":
        return ("If node %s and its connections are removed, the remaining nodes %s."
                % (names[claim[1]], "are no longer all connected to one another" if claim[2]
                   else "are still all connected to one another"))
    if kind == "bridge":
        return ("If the connection %s-%s is removed, the graph %s."
                % (names[claim[1]], names[claim[2]], "falls into two separate pieces" if claim[3]
                   else "stays in one piece"))
    if kind == "odddeg":
        return ("Exactly %d node%s an odd number of neighbours."
                % (claim[1], " has" if claim[1] == 1 else "s have"))
    if kind == "common":
        return ("Nodes %s and %s have exactly %d common neighbour%s."
                % (names[claim[1]], names[claim[2]], claim[3], "" if claim[3] == 1 else "s"))
    if kind == "diameter":
        return ("The two nodes that are farthest apart are %d connection%s apart (counting along a shortest path)."
                % (claim[1], "" if claim[1] == 1 else "s"))
    if kind == "atdist2":
        return ("Exactly %d node%s at distance exactly 2 from node %s."
                % (claim[2], " is" if claim[2] == 1 else "s are", names[claim[1]]))
    raise ValueError(kind)


def _true_claim(rng, kind, n, edges, f):
    adj, dist = f["adj"], f["dist"]
    if kind == "degree":
        v = rng.randrange(n)
        return ("degree", v, len(adj[v]))
    if kind == "dist":
        pairs = [(u, v) for u in range(n) for v in range(u + 1, n) if dist[u][v] >= 3]
        if not pairs:
            raise Reject("no far pair")
        u, v = rng.choice(pairs)
        return ("dist", u, v, dist[u][v])
    if kind == "triangles":
        return ("triangles", f["triangles"])
    if kind == "oddcycle":
        return ("oddcycle", not f["bipartite"])
    if kind == "cut":
        v = rng.randrange(n)
        rest = [x for x in range(n) if x != v]
        return ("cut", v, len(f["bfs"](rest[0], removed_node=v)) != n - 1)
    if kind == "bridge":
        u, v = rng.choice(sorted(edges))
        return ("bridge", u, v, len(f["bfs"](u, removed_edge=(u, v))) != n)
    if kind == "odddeg":
        return ("odddeg", sum(1 for v in range(n) if len(adj[v]) % 2))
    if kind == "common":
        pairs = [(u, v) for u in range(n) for v in range(u + 1, n) if len(adj[u] & adj[v]) >= 1]
        u, v = rng.choice(pairs)
        return ("common", u, v, len(adj[u] & adj[v]))
    if kind == "diameter":
        return ("diameter", max(max(d.values()) for d in dist))
    if kind == "atdist2":
        v = rng.randrange(n)
        return ("atdist2", v, sum(1 for d in dist[v].values() if d == 2))
    raise ValueError(kind)


def _falsify(rng, claim):
    kind = claim[0]
    if kind in ("oddcycle",):
        return (kind, not claim[1])
    if kind == "cut":
        return (kind, claim[1], not claim[2])
    if kind == "bridge":
        return (kind, claim[1], claim[2], not claim[3])
    c = list(claim)
    delta = rng.choice([-1, 1])
    if c[-1] + delta < (1 if kind in ("dist", "diameter", "degree") else 0):
        delta = 1
    if kind == "odddeg":
        delta *= 2                                  # the number of odd-degree nodes is always even
        if c[-1] + delta < 0:
            delta = 2
    c[-1] += delta
    return tuple(c)


_HARD_KINDS = ["dist", "triangles", "cut", "diameter", "atdist2", "bridge", "common", "oddcycle"]


def _graphclaims_once(rng, level):
    n = 9
    names = "ABCDEFGHJ"
    pairs = [(u, v) for u in range(n) for v in range(u + 1, n)]
    m = rng.randint(11, 13)
    edges = sorted(rng.sample(pairs, m))
    f = graph_facts(n, edges)
    if any(len(d) < n for d in f["dist"]) or min(len(a) for a in f["adj"]) < 1:
        raise Reject("disconnected")
    kinds = ["degree", "odddeg"] + rng.sample(_HARD_KINDS, 5)
    rng.shuffle(kinds)
    claims = [_true_claim(rng, kd, n, edges, f) for kd in kinds]
    hard = [i for i, kd in enumerate(kinds) if kd in _HARD_KINDS]
    j = rng.choice(hard)
    claims[j] = _falsify(rng, claims[j])
    truth = [claim_truth(c, n, edges, f) for c in claims]
    if truth.count(False) != 1 or truth[j]:
        raise Reject("not exactly one false claim")
    labels = ["S%d" % (i + 1) for i in range(len(claims))]
    order = [i for i in hard if i != j]
    rng.shuffle(order)
    cands = [(labels[i], "a true claim that takes real work to verify (%s)" % kinds[i]) for i in order[:3]]
    tr = traps(labels[j], cands)
    lines = ["An undirected graph has nine nodes A, B, C, D, E, F, G, H, J and the following %d connections:" % m,
             ", ".join("%s-%s" % (names[u], names[v]) for u, v in edges), "",
             "Seven statements about this graph follow. Exactly one of them is false.", ""]
    for lab, c in zip(labels, claims):
        lines.append("%s. %s" % (lab, _claim_text(c, names)))
    lines += ["", "Which statement is false?"]
    return dict(
        verify_type="label", expected=labels[j], labels=labels,
        prompt="\n".join(lines) + footer("label", labels),
        params=dict(kind="graphclaims", n=n, edges=[list(e) for e in edges], claims=[list(c) for c in claims]),
        traps=tr,
        estimate=dict(nodes=n, connections=m, statements=len(claims), false_kind=kinds[j],
                      brute_force_cases=len(claims)),
        solution=("Evaluating each statement on the graph: %s. Only %s is false."
                  % ("; ".join("%s %s" % (lab, "true" if t else "FALSE") for lab, t in zip(labels, truth)), labels[j])),
    )


def graphclaims(rng, level):
    return draw(rng, lambda r: _graphclaims_once(r, level), tries=100000)
