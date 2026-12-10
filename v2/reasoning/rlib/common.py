# -*- coding: utf-8 -*-
"""Shared helpers for the task families."""
from fractions import Fraction

BUDGET_TOKENS = 48000          # Benchmark v2.0: one uniform output budget for the reasoning suite
NUM_CTX = 53248                # prompt + budget, one value for the whole suite (no model reloads)

# First names used for people. All distinct in their first letter, none is an English word that
# would turn up in a final line by accident, none contains another.
PEOPLE = ["Ada", "Ben", "Cora", "Dan", "Eve", "Finn", "Gia", "Hugo", "Ines", "Jack", "Kira", "Leo",
          "Mona", "Nils", "Olga", "Pavel", "Rosa", "Sven", "Tara", "Ugo", "Vera", "Walt", "Yuri", "Zara"]

ORDINAL = {1: "1st", 2: "2nd", 3: "3rd", 4: "4th", 5: "5th", 6: "6th", 7: "7th", 8: "8th", 9: "9th"}
NUMWORD = {0: "zero", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven",
           8: "eight", 9: "nine", 10: "ten", 11: "eleven", 12: "twelve"}


class Reject(Exception):
    """The instance drawn does not meet the family's requirements - draw another one."""


def footer(kind, labels=None):
    """The uniform closing instruction: the exact output format the checker reads."""
    if kind == "integer":
        what = "a single integer written in digits"
    elif kind == "fraction":
        # The checker compares exact rational values: 18/38 is 9/19. So the prompt does not ask for
        # lowest terms (it did until 2026-12-06, and the checker never enforced it), and it says what
        # else is read as the exact value and what is not.
        what = ("the exact value, written as a single fraction a/b (it does not have to be in lowest terms) or as a "
                "whole number. A terminating decimal that is exactly equal is also accepted; a rounded value is not")
    elif kind == "label":
        what = "exactly one of: " + ", ".join(labels)
    else:
        raise ValueError(kind)
    return ("\n\nReason step by step, then finish with a single line of the form\n"
            "Final answer: <value>\n"
            "where <value> is " + what + ".")


def fstr(x):
    """Fraction -> 'a/b' (or 'a' when whole)."""
    x = Fraction(x)
    return str(x.numerator) if x.denominator == 1 else "%d/%d" % (x.numerator, x.denominator)


def fpair(x):
    x = Fraction(x)
    return [x.numerator, x.denominator]


def cap(s):
    return s[:1].upper() + s[1:]


def join_and(items):
    items = list(items)
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def traps(expected, cands, need=2, limit=3):
    """Distinct wrong answers from concrete mistake models: [{'answer', 'mistake'}].

    cands: iterable of (answer, mistake_description); answers equal to the expected value or to
    an earlier trap are dropped. Fewer than `need` survivors -> Reject (the instance does not
    separate the correct method from the mistakes, so it is not worth asking)."""
    out, seen = [], [expected]
    for ans, why in cands:
        if ans is None or ans in seen:
            continue
        seen.append(ans)
        out.append({"answer": ans, "mistake": why})
        if len(out) >= limit:
            break
    if len(out) < need:
        raise Reject("fewer than %d distinct plausible wrong answers" % need)
    return out


def draw(rng, make, tries=4000):
    """Call make(rng) until it returns an instance instead of raising Reject."""
    last = None
    for _ in range(tries):
        try:
            return make(rng)
        except Reject as e:
            last = e
    raise RuntimeError("no acceptable instance in %d draws (last reject: %s)" % (tries, last))
