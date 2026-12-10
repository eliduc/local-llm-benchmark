"""c22 - bug-fix project: double-entry ledger; two independent defects in the money module, both
visible through failing tests that only talk about the journal and the report.

What the seed changes in the RULES of the package (returned as `_rules`), all of them inside
bookkeep/money.py - the file that carries both defects and that a repair has to return:
  negative       how a negative amount is written, read and printed: with a "-" in front, in
                 parentheses without a sign, or with the "-" at the end
  group, point   the thousands separator and the decimal mark: "1,234.50", "1.234,50", "1'234.50"
3 x 3 = 9 sets of rules; the docstrings of money.py state them. A repair written for one set of
rules reads and prints the amounts of every other set wrongly. The seed also draws the accounts
and the amounts of the shown test.
"""
from lib import harness as H

NEGATIVE = ("minus", "parens", "trailing")
SEPARATORS = ((",", "."), (".", ","), ("'", "."))          # (thousands separator, decimal mark)
GROUP_WORD = {",": "commas", ".": "full stops", "'": "apostrophes"}
POINT_WORD = {".": "a decimal point", ",": "a decimal comma"}
NEG_DOC = {"minus": 'A negative amount has a "-" in front.',
           "parens": 'A negative amount is written in parentheses, without a "-".',
           "trailing": 'A negative amount has its "-" at the END, not in front.'}


def neg_text(style, body):
    """`body` (an amount without sign) written as a negative amount."""
    return {"minus": "-" + body, "parens": "(" + body + ")", "trailing": body + "-"}[style]


def text_of(cents, style, group, point):
    body = "{:,}".format(abs(cents) // 100).replace(",", group) + point + "%02d" % (abs(cents) % 100)
    return neg_text(style, body) if cents < 0 else body


def all_rules():
    """Every set of rules build() can draw."""
    return [{"negative": style, "thousands_separator": group, "decimal_mark": point}
            for style in NEGATIVE for group, point in SEPARATORS]


INIT = '''\
"""bookkeep - a tiny double-entry ledger.

Public API:

    Journal()                       collects entries
    Journal.post(date, lines)       lines: [(account, debit_text, credit_text), ...]
    balances(journal)               {account: balance in cents}
    trial_balance(journal)          [(account, formatted balance), ...] sorted by account
    parse_amount(text)              <<EX_IN>> -> 123450
    format_amount(cents)            -5 -> <<EX_OUT>>

Amounts enter and leave the package as text; inside it everything is an integer number of cents.
"""
from .journal import Journal, UnbalancedEntry
from .money import format_amount, parse_amount
from .reports import balances, trial_balance

__all__ = ["Journal", "UnbalancedEntry", "balances", "trial_balance", "parse_amount", "format_amount"]
'''

MONEY = '''\
"""Text <-> integer cents."""


def parse_amount(text):
    """Convert an amount written as text to integer cents, exactly.

    Accepted: digits (<<GROUP_WORD>> between them are thousands separators and are ignored),
    optionally followed by <<POINT_WORD>> and one or two digits.
    <<NEG_DOC>>
    <<EX_PARSE>>
    Surrounding whitespace is ignored. Anything else raises ValueError.
    """
    s = text.strip().replace(<<GQ>>, "")
<<HEAD>>    whole, mark, frac = s.partition(<<PQ>>)
    if not whole.isdigit() or (mark and not frac.isdigit()) or len(frac) > 2:
        raise ValueError("not an amount: %r" % (text,))
    cents = int(whole) * 100 + int((frac + "00")[:2])
    return -cents if negative else cents


def format_amount(cents):
    """Integer cents -> text with exactly two decimals and thousands separators, written the
    way parse_amount() reads it.

    <<EX_FORMAT>>
    """
<<FORMAT>>'''

PARSE_GOOD = '''    cents = int(whole) * 100 + int((frac + "00")[:2])
'''
PARSE_BAD = '''    cents = int(float(whole + "." + (frac or "0")) * 100)
'''
HEAD = {
    "minus": '''    negative = s.startswith("-")
    if negative:
        s = s[1:]
''',
    "parens": '''    negative = s.startswith("(") and s.endswith(")")
    if negative:
        s = s[1:-1]
''',
    "trailing": '''    negative = s.endswith("-")
    if negative:
        s = s[:-1]
''',
}
NEG_EXPR = {"minus": '"-" + text', "parens": '"(" + text + ")"', "trailing": 'text + "-"'}

ACCOUNTS = '''\
"""Chart of accounts."""

# account -> type
ACCOUNT_TYPES = <<ACCOUNTS>>

DEBIT_NORMAL = {"asset", "expense"}        # these grow on the debit side; the others on the credit side


def normal_side(account):
    """"debit" or "credit". Raises KeyError for an unknown account."""
    return "debit" if ACCOUNT_TYPES[account] in DEBIT_NORMAL else "credit"
'''

JOURNAL = '''\
"""The journal: a list of balanced entries."""
from .accounts import ACCOUNT_TYPES
from .money import parse_amount


class UnbalancedEntry(ValueError):
    """Total debits and total credits of an entry differ."""


class Journal:
    def __init__(self):
        self.entries = []          # (date, [(account, debit_cents, credit_cents), ...])

    def post(self, date, lines):
        """Record one entry and return its number (1 for the first entry).

        `lines` is a list of (account, debit_text, credit_text) where exactly one of the two
        texts is non-empty. Raises KeyError for an unknown account, ValueError for a line with
        both or neither amount or a malformed amount, and UnbalancedEntry when the debits do
        not add up to the credits. A rejected entry is not recorded.
        """
        parsed = []
        for account, debit, credit in lines:
            if account not in ACCOUNT_TYPES:
                raise KeyError(account)
            if bool(debit) == bool(credit):
                raise ValueError("a line needs exactly one of debit and credit")
            parsed.append((account, parse_amount(debit) if debit else 0, parse_amount(credit) if credit else 0))
        debits = sum(d for _, d, _ in parsed)
        credits = sum(c for _, _, c in parsed)
        if debits != credits:
            raise UnbalancedEntry("debits %d != credits %d" % (debits, credits))
        self.entries.append((date, parsed))
        return len(self.entries)
'''

REPORTS = '''\
"""Reports over a journal."""
from .accounts import normal_side
from .money import format_amount


def balances(journal):
    """{account: balance in cents} for every account used in the journal.

    A balance is positive on the account's normal side (debit for assets and expenses,
    credit for liabilities and income) and negative on the other side.
    """
    out = {}
    for _date, lines in journal.entries:
        for account, debit, credit in lines:
            delta = debit - credit if normal_side(account) == "debit" else credit - debit
            out[account] = out.get(account, 0) + delta
    return out


def trial_balance(journal):
    """[(account, text), ...] sorted by account name; text is format_amount(balance)."""
    return [(account, format_amount(cents)) for account, cents in sorted(balances(journal).items())]
'''

VISIBLE = '''\
"""Run with: python test_bookkeep.py"""
from bookkeep import Journal, trial_balance


def test_entry_with_cents_is_balanced():
    j = Journal()
    number = j.post("2026-03-01", [(<<A1>>, <<T1>>, ""), (<<A2>>, <<T2>>, ""), (<<INC>>, "", <<T3>>)])
    assert number == 1, "entry number %r" % number


def test_small_overdraft_is_shown_as_negative():
    j = Journal()
    j.post("2026-03-02", [(<<EXP>>, <<T4>>, ""), (<<A1>>, "", <<T4>>)])
    shown = dict(trial_balance(j))[<<A1>>]
    assert shown == <<T4NEG>>, "balance of <<A1RAW>> shown as %r, want %r" % (shown, <<T4NEG>>)


def test_thousands_separator():
    j = Journal()
    j.post("2026-03-03", [(<<A2>>, <<BIG_IN>>, ""), (<<INC>>, "", <<BIG_PLAIN>>)])
    assert dict(trial_balance(j)) == {<<A2>>: <<BIG_IN>>, <<INC>>: <<BIG_IN>>}, dict(trial_balance(j))
''' + H.VISIBLE_RUNNER

HIDDEN = '''\
import random
from bookkeep import Journal, UnbalancedEntry, balances, trial_balance, parse_amount, format_amount

ACCOUNTS = <<ACCOUNTS>>
GROUP, POINT = <<GQ>>, <<PQ>>
ONE = "1" + POINT + "00"


def neg(body):
    return <<NEG_BODY>>


def text_of(cents):
    body = "{:,}".format(abs(cents) // 100).replace(",", GROUP) + POINT + "%02d" % (abs(cents) % 100)
    return neg(body) if cents < 0 else body


# exact conversion in both directions for every amount up to 300.00, and both signs
for cents in range(0, 30001):
    plain = "%d%s%02d" % (cents // 100, POINT, cents % 100)
    check_eq(parse_amount(plain), cents, "parse_amount(%r)" % plain)
    check_eq(parse_amount(neg(plain)), -cents, "parse_amount(%r)" % neg(plain))
    check_eq(format_amount(cents), text_of(cents), "format_amount(%d)" % cents)
    check_eq(format_amount(-cents), text_of(-cents), "format_amount(%d)" % -cents)
rng = random.Random(<<SEED>>)
for _ in range(3000):
    cents = rng.choice([rng.randrange(0, 10 ** 5), rng.randrange(0, 10 ** 7), rng.randrange(0, 10 ** 10)])
    check_eq(parse_amount(text_of(cents)), cents, "parse_amount(%r)" % text_of(cents))
    check_eq(parse_amount(text_of(-cents)), -cents, "parse_amount(%r)" % text_of(-cents))
    check_eq(format_amount(cents), text_of(cents), "format_amount(%d)" % cents)
    check_eq(format_amount(-cents), text_of(-cents), "format_amount(%d)" % -cents)
for text, want in <<EXAMPLES>>:
    check_eq(parse_amount(text), want, "parse_amount(%r)" % text)
for bad in <<BAD>>:
    check_raises(ValueError, lambda: parse_amount(bad), "parse_amount(%r)" % bad)

# journals: random balanced entries must be accepted; balances must match an independent tally
names = sorted(ACCOUNTS)
debit_normal = lambda a: ACCOUNTS[a] in ("asset", "expense")
for trial in range(60):
    j = Journal()
    tally = {}
    for n in range(1, rng.randint(2, 7)):
        k = rng.randint(1, 4)
        parts = [rng.choice([rng.randrange(1, 200), rng.randrange(1, 100000)]) for _ in range(k)]
        total = sum(parts)
        lines = [(rng.choice(names), text_of(p).replace(GROUP, "") if rng.random() < 0.5 else text_of(p), "") for p in parts]
        credit_to = rng.choice(names)
        lines.append((credit_to, "", text_of(total)))
        check_eq(j.post("d%d" % n, lines), n, "post() number, trial %d" % trial)
        for (acc, _, _), p in zip(lines, parts):
            tally[acc] = tally.get(acc, 0) + (p if debit_normal(acc) else -p)
        tally[credit_to] = tally.get(credit_to, 0) + (-total if debit_normal(credit_to) else total)
    check_eq(balances(j), tally, "balances, trial %d" % trial)
    check_eq(trial_balance(j), [(a, text_of(c)) for a, c in sorted(tally.items())], "trial_balance, trial %d" % trial)
    before = len(j.entries)
    check_raises(UnbalancedEntry, lambda: j.post("x", [(names[0], "0" + POINT + "10", ""), (names[1], "", "0" + POINT + "11")]),
                 "unbalanced entry")
    check_eq(len(j.entries), before, "a rejected entry must not be recorded")
j = Journal()
check_raises(KeyError, lambda: j.post("x", [("no_such_account", ONE, ""), (names[0], "", ONE)]), "unknown account")
check_raises(ValueError, lambda: j.post("x", [(names[0], ONE, ONE)]), "line with both amounts")
'''

ASSETS = ["cash", "bank", "till", "stock"]
OTHERS = [("sales", "income"), ("fees", "expense"), ("rent", "expense"), ("loan", "liability"), ("interest", "income"),
          ("wages", "expense"), ("deposits", "liability")]


def q(text):
    """A double-quoted Python literal (none of the characters used here needs escaping)."""
    return '"%s"' % text


def build(rng):
    style = rng.choice(NEGATIVE)
    group, point = rng.choice(SEPARATORS)
    assets = rng.sample(ASSETS, 2)
    others = rng.sample(OTHERS, 4)
    if not any(k == "income" for _, k in others):
        others[0] = ("sales", "income")
    if not any(k == "expense" for _, k in others):
        others[1] = ("fees", "expense")
    accounts = {a: "asset" for a in assets}
    accounts.update(dict(others))
    income = next(a for a, k in accounts.items() if k == "income")
    expense = next(a for a, k in accounts.items() if k == "expense")

    def buggy_parse(t):
        return int(float(t) * 100)
    bad = [c for c in range(1, 100) if buggy_parse("0.%02d" % c) != c]
    good = [c for c in range(1, 100) if buggy_parse("0.%02d" % c) == c]
    while True:                                   # a + b = 100 cents, the float version loses a cent
        a = rng.choice(bad)
        b = 100 - a
        if buggy_parse("0.%02d" % a) + buggy_parse("0.%02d" % b) != 100:
            break
    small = rng.choice([c for c in good if c < 50])

    def shown(cents):
        return text_of(cents, style, group, point)

    def grouped(expr):
        return 'format(%s, ",")' % expr if group == "," else 'format(%s, ",").replace(",", %s)' % (expr, q(group))

    neg_expr = NEG_EXPR[style]
    format_good = ('    negative = cents < 0\n'
                   '    cents = abs(cents)\n'
                   '    text = "%%s%s%%02d" %% (%s, cents %% 100)\n'
                   '    return %s if negative else text\n' % (point, grouped("cents // 100"), neg_expr))
    format_bad = ('    whole, frac = divmod(cents, 100)\n'
                  '    text = "%%s%s%%02d" %% (%s, frac)\n'
                  '    return %s if whole < 0 else text\n' % (point, grouped("abs(whole)"), neg_expr))
    money = H.fill(
        MONEY, GROUP_WORD=GROUP_WORD[group], POINT_WORD=POINT_WORD[point], NEG_DOC=NEG_DOC[style],
        EX_PARSE='"12" -> 1200, %s -> 1250, %s -> 29, %s -> -7, %s -> 123450.'
                 % (q("12%s5" % point), q("0%s29" % point), q(shown(-7)), q(shown(123450))),
        EX_FORMAT='0 -> %s, 5 -> %s, -5 -> %s, 123456 -> %s, -123456 -> %s.'
                  % tuple(q(shown(c)) for c in (0, 5, -5, 123456, -123456)),
        GQ=q(group), PQ=q(point), HEAD=HEAD[style], FORMAT=format_good)
    t4 = shown(small)
    big = 1234550
    fixed = {
        "bookkeep/__init__.py": H.fill(INIT, EX_IN=q(shown(123450)), EX_OUT=q(shown(-5))),
        "bookkeep/money.py": money,
        "bookkeep/accounts.py": H.fill(ACCOUNTS, ACCOUNTS=repr(accounts)),
        "bookkeep/journal.py": JOURNAL,
        "bookkeep/reports.py": REPORTS,
        "test_bookkeep.py": H.fill(VISIBLE, A1=repr(assets[0]), A2=repr(assets[1]), INC=repr(income), EXP=repr(expense),
                                   T1=q(shown(a)), T2=q(shown(b)), T3=q(shown(100)), T4=q(t4),
                                   T4NEG=q(shown(-small)), A1RAW=assets[0], BIG_IN=q(shown(big)),
                                   BIG_PLAIN=q("12345%s5" % point)),
    }
    examples = [("12", 1200), ("12%s5" % point, 1250), (" 7%s05 " % point, 705), (neg_text(style, "0%s5" % point), -50),
                ("1%s000" % group, 100000), ("0", 0), (neg_text(style, "3"), -300)]
    bad_texts = ["", "abc", "12%s345" % point, "1%s%s2" % (point, point), neg_text(style, neg_text(style, "1")),
                 "1" + point, "1%sx" % point, "12 3", point, "1;5"]
    bad_texts += [neg_text(other, "1") for other in NEGATIVE if other != style]   # the other notations of a negative
    hidden = H.fill(HIDDEN, ACCOUNTS=repr(accounts), SEED=rng.randrange(1, 10 ** 9), GQ=q(group), PQ=q(point),
                    NEG_BODY=NEG_EXPR[style].replace("text", "body"), EXAMPLES=repr(examples), BAD=repr(bad_texts))

    buggy_money = H.swap(H.swap(money, PARSE_GOOD, PARSE_BAD), format_good, format_bad)
    parse_only = H.swap(buggy_money, PARSE_BAD, PARSE_GOOD)
    format_only = H.swap(buggy_money, format_bad, format_good)
    special = H.swap(H.swap(buggy_money, PARSE_BAD, '''    if s in (%s, %s):
        return int(s[-2:])
%s''' % (q("0%s%02d" % (point, a)), q("0%s%02d" % (point, b)), PARSE_BAD)), format_bad, '''    if -100 < cents < 0:
        text = "0%s%%02d" %% -cents
        return %s
%s''' % (point, neg_expr, format_bad))
    sign_lost = H.swap(parse_only, format_bad,
                       '    whole = int(cents / 100)\n'
                       '    text = "%%s%s%%02d" %% (%s, abs(cents) %% 100)\n'
                       '    return %s if whole < 0 else text\n' % (point, grouped("abs(whole)"), neg_expr))
    task = H.project_task(
        package="bookkeep", test_file="test_bookkeep.py", fixed=fixed,
        bugs=[("bookkeep/money.py", PARSE_GOOD, PARSE_BAD), ("bookkeep/money.py", format_good, format_bad)],
        hidden_body=hidden,
        intro="Two tests fail (the journal rejects a balanced entry; a small negative balance is displayed wrongly); "
              "`test_thousands_separator` passes.",
        order=["bookkeep/__init__.py", "bookkeep/accounts.py", "bookkeep/journal.py", "bookkeep/money.py",
               "bookkeep/reports.py", "test_bookkeep.py"],
        expect_fail=["test_entry_with_cents_is_balanced", "test_small_overdraft_is_shown_as_negative"],
        expect_pass=["test_thousands_separator"],
        wrong_fixes=[
            ("parse_fixed_only", "repairs the text-to-cents conversion but not the formatting of negatives", {"bookkeep/money.py": parse_only}),
            ("format_fixed_only", "repairs the formatting of negatives but keeps the float conversion", {"bookkeep/money.py": format_only}),
            ("special_cases_shown_amounts", "hard-codes the amounts of the shown tests", {"bookkeep/money.py": special}),
            ("sign_lost_below_one", "exact parsing, but negative amounts smaller than one unit are printed as positive ones",
             {"bookkeep/money.py": sign_lost}),
        ],
        title="Bug-fix: ledger rejects balanced entries and misprints small negatives", difficulty=3,
        measures="two independent defects reached through other modules: float truncation in money parsing, floor division "
                 "when formatting negatives; the notation of amounts (sign, separators) is the instance's own")
    task["_rules"] = {"negative": style, "thousands_separator": group, "decimal_mark": point}
    return task
