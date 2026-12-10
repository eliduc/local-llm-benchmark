# -*- coding: utf-8 -*-
"""Seeded building blocks shared by the task generators: invented names, dates, number renderings.

Everything a prompt mentions - people, places, firms, codes, figures - is produced here from the
seed, so no answer can be recalled from training data and a fresh seed gives a fresh instance set.
All generated text is plain ASCII (checked in gen.py), which keeps tests.json safe for every runner.
"""
import json
import re

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
BUDGET = 16000            # Benchmark v2.0: one uniform output budget for the text suite
ABSTAIN = "NOT_IN_TEXT"


def est_tokens(s):
    """The suite's nominal token estimate: characters / 3.6."""
    return int(len(s) / 3.6 + 0.5)


_PIECE = re.compile(r"[A-Za-z]+|\d|[^\sA-Za-z\d]|\n")


def est_tokens_hi(s):
    """A deliberately pessimistic token count, used only to size num_ctx (no tokenizer is available
    where the suite is generated): every digit, punctuation mark and line break is a token, a
    capitalised word longer than three letters - an invented name, or just the start of a sentence -
    costs one token per three letters, and a lower-case word of 9+ letters costs two or three."""
    n = 0
    for m in _PIECE.finditer(s):
        p = m.group(0)
        if p[0].isalpha():
            k = len(p)
            if p[0].isupper() and k > 3:
                n += -(-k // 3)
            else:
                n += 1 if k <= 8 else (2 if k <= 12 else 3)
        else:
            n += 1
    return n


def ordinal(n):
    if 10 <= n % 100 <= 20:
        return "%dth" % n
    return "%d%s" % (n, {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th"))


def fmt_date(d, style):
    """One date, many spellings. Styles: iso, dmy, mdy, ord, abbr, wk (weekday + dmy)."""
    if style == "iso":
        return d.isoformat()
    if style == "dmy":
        return "%d %s %d" % (d.day, MONTHS[d.month - 1], d.year)
    if style == "mdy":
        return "%s %d, %d" % (MONTHS[d.month - 1], d.day, d.year)
    if style == "ord":
        return "%s of %s %d" % (ordinal(d.day), MONTHS[d.month - 1], d.year)
    if style == "abbr":
        return "%02d %s %d" % (d.day, MONTHS[d.month - 1][:3], d.year)
    if style == "wk":
        return "%s, %d %s %d" % (WEEKDAYS[d.weekday()], d.day, MONTHS[d.month - 1], d.year)
    raise ValueError(style)


def fmt_int(n, sep=","):
    s = "{:,}".format(int(n))
    return s if sep == "," else s.replace(",", sep)


_ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
         "sixteen seventeen eighteen nineteen").split()
_TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()


def num_word(n):
    """1..99 in words."""
    if n < 20:
        return _ONES[n]
    t, o = divmod(n, 10)
    return _TENS[t - 2] + ("-" + _ONES[o] if o else "")


def jdump(v):
    return json.dumps(v, indent=1, ensure_ascii=True)


_ON = ("b br c d dr f g gr h j k kl l m n p pr qu r s sk st t th tr v w z bl fl gl sl").split()
_ON1 = "b c d f g h j k l m n p r s t v w z".split()
_VO = "a e i o u a e i o u ae ei ou y ia".split()
_CO = ["", "", "", "n", "r", "l", "s", "th", "nd", "rk", "m", "x", "ll", "rd", "st", "v"]
_BAD = ("fuc", "shit", "cunt", "dick", "cock", "piss", "nazi", "rape", "slut", "tit", "ass", "sex", "fag",
        "nig", "kkk", "cum", "anal", "porn", "damn", "hell", "crap", "turd", "kill", "dead", "wank", "puss")
# Words the prompts themselves use; an invented name must not collide with any of them.
_RESERVED = set("""stock tank dock crate shelf gauge block entry site depot annex store order total
answer begin end north south east west none null text source table list field value date name code
unit units step steps title owner due""".split())


class Namer:
    """Invented, mutually dissimilar names. No two names of one Namer share their first four letters,
    so a look-alike only ever appears where a generator builds one on purpose."""

    def __init__(self, rng):
        self.rng = rng
        self.stems = set()
        self.codes = set()

    def _raw(self, nsyl):
        r = self.rng
        s = r.choice(_ON) + r.choice(_VO)
        for i in range(1, nsyl):
            s += r.choice(_ON1) + r.choice(_VO)
        return s + r.choice(_CO)

    def word(self, lo=5, hi=9, suffix=""):
        r = self.rng
        for _ in range(5000):
            w = self._raw(r.choice((2, 2, 3))) + suffix
            if not (lo <= len(w) <= hi):
                continue
            if any(b in w for b in _BAD) or w in _RESERVED:
                continue
            if re.search(r"(.)\1\1|[aeiouy]{4}", w):
                continue
            if w[:4] in self.stems:
                continue
            self.stems.add(w[:4])
            return w.capitalize()
        raise RuntimeError("name space exhausted")

    def given(self):
        return self.word(4, 7)

    def surname(self):
        return self.word(6, 10, self.rng.choice(("", "", "ow", "ard", "el", "wick", "ane", "ey")))

    def person(self):
        return "%s %s" % (self.given(), self.surname())

    def place(self):
        return self.word(7, 12, self.rng.choice(("ford", "mere", "haven", "wick", "stead", "holm", "gate", "by",
                                                 "ton", "field")))

    def company(self):
        return "%s %s" % (self.word(5, 9), self.rng.choice(
            ("Works", "Freight", "Holdings", "Cooperative", "Labs", "Foundry", "Logistics", "Mills",
             "Shipping", "Instruments")))

    def code(self, prefix, lo, hi, fmt="%s-%d"):
        """A unique numeric code such as PO-48213."""
        for _ in range(5000):
            c = fmt % (prefix, self.rng.randint(lo, hi))
            if c not in self.codes:
                self.codes.add(c)
                return c
        raise RuntimeError("code space exhausted")

    def letters(self, k=2):
        return "".join(self.rng.choice("ABCDEFGHJKLMNPQRSTVWXZ") for _ in range(k))


def make(tid, title, category, difficulty, prompt, verify_type, ref, wrong, notes="", **verification):
    """Assemble one generated task: the tests.json entry plus its reference and wrong answers.

    ref    - the reference answer exactly as a model would deliver it
    wrong  - [(label, response)] : plausible mistakes; every one of them must FAIL the checker
    """
    assert len(wrong) >= 2, tid
    test = {"id": tid, "title": title, "category": category, "difficulty": difficulty,
            "prompt": prompt, "verify_type": verify_type}
    test.update(verification)
    test["budget_tokens"] = BUDGET
    return {"test": test, "ref": ref, "wrong": [{"mistake": a, "response": b} for a, b in wrong], "notes": notes}


def ask_json(kind):
    """Closing instruction shared by every JSON task: where the answer is taken from."""
    return ("You may reason first. The last JSON %s in your reply is taken as your answer, so finish with it "
            "and do not put another JSON %s after it." % (kind, kind))


# What the checker does (line_answer): the last line marked ANSWER: is the answer; a reply without
# such a line is graded on its last line. The prompt says exactly that. (Until 2026-12-06 it said
# "Only that line is graded", which the fallback to the last line did not honour.)
ASK_LINE = ("You may reason first. Finish your reply with one final line of the form\n"
            "ANSWER: <value>\n"
            "The last line of that form is graded; if your reply has none, its last line is graded.")
