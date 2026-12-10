# -*- coding: utf-8 -*-
"""Number theory that rewards insight over enumeration: a power tower modulo a composite that
shares a factor with the base, a far term of an eventually periodic sequence, and the number of
roots of a polynomial congruence modulo a composite."""
from math import gcd

from .common import Reject, footer, traps, draw


def factorize(n):
    out, p = [], 2
    while p * p <= n:
        if n % p == 0:
            e = 0
            while n % p == 0:
                n //= p
                e += 1
            out.append((p, e))
        p += 1
    if n > 1:
        out.append((n, 1))
    return out


def phi(n):
    r = n
    for p, _ in factorize(n):
        r = r // p * (p - 1)
    return r


# ----------------------------------------------------------------------------------------------
# a^(b^c) mod m with gcd(a, m) > 1
# ----------------------------------------------------------------------------------------------

def _tower_once(rng, level):
    m = rng.randrange(300, 3000)
    fs = factorize(m)
    if len(fs) < 3 or max(e for _, e in fs) < 2 or max(p for p, _ in fs) > 13:
        raise Reject("modulus shape")
    a = rng.randrange(2, 60)
    g = gcd(a, m)
    if g == 1 or all(a % p == 0 for p, _ in fs):
        raise Reject("want a base that shares some but not all prime factors with the modulus")
    b, c = rng.randrange(3, 16), rng.randrange(5, 30)
    E = b ** c
    ans = pow(a, E, m)
    ph = phi(m)
    t_mod_m = pow(a, E % m, m)
    t_euler = pow(a, E % ph, m)
    t_assoc = pow(pow(a, b, m), c, m)
    if ans in (0, 1, a % m) or len({ans, t_mod_m, t_euler, t_assoc}) < 4:
        raise Reject("a standard slip happens to give the right remainder")
    cands = [(t_euler, "reduced the exponent modulo phi(%d) = %d although the base is not coprime to the modulus" % (m, ph)),
             (t_mod_m, "reduced the exponent modulo %d itself" % m),
             (t_assoc, "computed (a^b)^c instead of a^(b^c)")]
    tr = traps(ans, cands)
    prompt = ("Let N = %d^(%d^%d): the base %d raised to the power %d^%d. (The exponent is itself the power %d^%d; "
              "this is not (%d^%d)^%d.)\n\nWhat is the remainder when N is divided by %d?"
              % (a, b, c, a, b, c, b, c, a, b, c, m))
    parts = []
    for p, e in fs:
        q = p ** e
        parts.append("N = %d (mod %d)%s" % (pow(a, E, q), q, " because %d divides the base and the exponent is huge" % p
                                             if a % p == 0 else " via Euler: exponent reduced modulo phi(%d) = %d" % (q, phi(q))))
    return dict(
        verify_type="integer", expected=ans,
        prompt=prompt + footer("integer"),
        params=dict(a=a, b=b, c=c, m=m),
        traps=tr,
        estimate=dict(exponent_digits=len(str(E)), prime_powers=len(fs), gcd_base_modulus=g,
                      brute_force_cases="exponent has %d digits" % len(str(E))),
        solution=("%d = %s. Work modulo each prime power separately: %s. The Chinese remainder theorem combines "
                  "these to N = %d (mod %d). (Euler's theorem cannot be applied to the modulus %d directly, because "
                  "gcd(%d, %d) = %d.)"
                  % (m, " * ".join("%d^%d" % (p, e) if e > 1 else str(p) for p, e in fs), "; ".join(parts), ans, m, m,
                     a, m, g)),
    )


def tower(rng, level):
    return draw(rng, lambda r: _tower_once(r, level), tries=400000)


# ----------------------------------------------------------------------------------------------
# x_{n+1} = (x_n^2 + c) mod m: a far term (pre-period + cycle)
# ----------------------------------------------------------------------------------------------

def quad_orbit(s, c, m):
    """(tail_length, cycle_length, orbit list up to the first repeat)."""
    seen, orbit, x = {}, [], s
    while x not in seen:
        seen[x] = len(orbit)
        orbit.append(x)
        x = (x * x + c) % m
    t = seen[x]
    return t, len(orbit) - t, orbit


def _quadmap_once(rng, level):
    m = rng.randrange(60, 200)
    c = rng.randrange(1, m)
    s = rng.randrange(2, m)
    t, L, orbit = quad_orbit(s, c, m)
    if not (3 <= t <= 7 and 5 <= L <= 11 and len(set(orbit)) == len(orbit)):
        raise Reject("orbit shape")
    k = rng.randrange(9, 19)
    r = rng.randrange(3, 1000)
    N = 10 ** k + r
    if (N - t) % L == N % L or N % L == 0:
        raise Reject("index arithmetic degenerate")

    def at(i):
        return orbit[i] if i < t else orbit[t + (i - t) % L]
    ans = at(N)
    cands = [(orbit[N % L], "treated the sequence as periodic from x_0 on (ignored the %d-term pre-period)" % t),
             (at(N + 1), "index off by one (took x_(N+1))"),
             (at(N - 1), "index off by one (took x_(N-1))"),
             (orbit[N % (t + L)], "used pre-period + period as the period")]
    tr = traps(ans, cands)
    prompt = ("A sequence of integers is defined by x_0 = %d and, for every n >= 0,\n"
              "x_(n+1) = (x_n * x_n + %d) mod %d\n"
              "(the remainder on division by %d, a number from 0 to %d).\n\n"
              "Find x_N for N = 10^%d + %d." % (s, c, m, m, m - 1, k, r))
    return dict(
        verify_type="integer", expected=ans,
        prompt=prompt + footer("integer"),
        params=dict(x0=s, c=c, m=m, k=k, r=r),
        traps=tr,
        estimate=dict(pre_period=t, period=L, terms_to_compute=t + L, brute_force_cases="10^%d steps" % k),
        solution=("The sequence starts %s and then returns to %d: a pre-period of %d terms followed by a cycle of "
                  "length %d (x_%d = x_%d). For n >= %d, x_n = x_(%d + ((n - %d) mod %d)). "
                  "(N - %d) mod %d = %d, so x_N = x_%d = %d."
                  % (", ".join(map(str, orbit)), orbit[t], t, L, t + L, t, t, t, t, L, t, L, (N - t) % L,
                     t + (N - t) % L, ans)),
    )


def quadmap(rng, level):
    return draw(rng, lambda r: _quadmap_once(r, level), tries=400000)


# ----------------------------------------------------------------------------------------------
# Number of roots of a polynomial congruence modulo a composite
# ----------------------------------------------------------------------------------------------

POLYS = {
    "x^2=1": (lambda x, m: (x * x - 1) % m == 0, "x^2 = 1", 2),
    "x^3=x": (lambda x, m: (x * x * x - x) % m == 0, "x^3 = x", 3),
    "x^4=1": (lambda x, m: (pow(x, 4, m) - 1) % m == 0, "x^4 = 1", 4),
    "x^3=1": (lambda x, m: (pow(x, 3, m) - 1) % m == 0, "x^3 = 1", 3),
    "x^6=1": (lambda x, m: (pow(x, 6, m) - 1) % m == 0, "x^6 = 1", 6),
    "x^5=x": (lambda x, m: (pow(x, 5, m) - x) % m == 0, "x^5 = x", 5),
}


def roots_mod(poly, q):
    f = POLYS[poly][0]
    return sum(1 for x in range(q) if f(x, q))


def _congroots_once(rng, level):
    poly = rng.choice(sorted(POLYS))
    deg = POLYS[poly][2]
    e2 = rng.choice([2, 3, 4, 5]) if poly != "x^3=1" else rng.choice([0, 1, 2])
    odd = rng.sample([3, 5, 7, 11, 13, 17, 19, 23, 29, 31], rng.choice([2, 3, 3, 4]))
    fs = [(2, e2)] if e2 else []
    for p in sorted(odd):
        fs.append((p, 2 if p == 3 and rng.random() < 0.5 else 1))
    m = 1
    for p, e in fs:
        m *= p ** e
    if not 3000 <= m <= 150000:
        raise Reject("modulus size")
    if poly in ("x^4=1", "x^5=x") and len(set(p % 4 for p, _ in fs if p > 2)) < 2:
        raise Reject("want odd primes of both classes modulo 4")
    if poly in ("x^3=1", "x^6=1") and (len(set(p % 3 for p, _ in fs if p > 3)) < 2
                                       or not any(p == 3 for p, _ in fs)):
        raise Reject("want primes of both classes modulo 3, and the prime 3")
    per = [(p ** e, roots_mod(poly, p ** e)) for p, e in fs]
    ans = 1
    for _, cnt in per:
        ans *= cnt
    naive = deg ** len(fs)
    odd_like = 1
    for (p, e), (_, cnt) in zip(fs, per):
        odd_like *= (roots_mod(poly, 3 if poly != "x^3=1" else 7) if p == 2 else cnt)
    mod_p = 1
    for p, e in fs:
        mod_p *= roots_mod(poly, p)
    cands = [(naive, "assumed %d roots modulo every prime-power factor (%d^%d)" % (deg, deg, len(fs))),
             (odd_like, "treated the power of 2 like an odd prime"),
             (mod_p, "counted roots modulo each prime instead of each prime power"),
             (deg, "assumed a congruence of degree %d has %d roots" % (deg, deg)),
             (2 * ans, "doubled once too often"), ]
    tr = traps(ans, cands)
    # ASCII only (no congruence sign): a transport that is not UTF-8 clean cannot corrupt the task
    lhs, rhs = POLYS[poly][1].split(" = ")
    prompt = ("For how many integers x with 0 <= x < %d is %s - %s divisible by %d?\n"
              "(In other words: how many solutions x modulo %d does the congruence %s = %s (mod %d) have?)"
              % (m, lhs, rhs, m, m, lhs, rhs, m))
    return dict(
        verify_type="integer", expected=ans,
        prompt=prompt + footer("integer"),
        params=dict(poly=poly, m=m),
        traps=tr,
        estimate=dict(modulus=m, prime_powers=len(fs), brute_force_cases=m),
        solution=("%d = %s. By the Chinese remainder theorem the number of roots modulo %d is the product of the "
                  "numbers of roots modulo the prime-power factors: %s. Product: %d."
                  % (m, " * ".join("%d^%d" % (p, e) if e > 1 else str(p) for p, e in fs), m,
                     "; ".join("%d roots modulo %d" % (cnt, q) for q, cnt in per), ans)),
    )


def congroots(rng, level):
    return draw(rng, lambda r: _congroots_once(r, level), tries=400000)
