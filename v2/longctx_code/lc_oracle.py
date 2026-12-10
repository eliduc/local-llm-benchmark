# -*- coding: utf-8 -*-
"""A second implementation of the core rules, written from the DOCUMENTATION, not from the code.

The listing a model sees consists of generated source text (lc_world.py). This module never
executes that text and shares no line with it: it computes the same prices from the world's
parameters, following the prose rules of the policy modules, with different means (regular
expressions, exact fractions, sorting instead of loops).

The generator runs every hidden case of every task through both implementations and aborts on
the first disagreement. That is the suite's evidence for two statements the prompts make:
"all documentation is correct" (so the single planted defect is the only place where code and
documentation differ) and "the business rules follow" (the rules of an implement task, read on
their own, determine every expected value).
"""
import datetime
import re
from fractions import Fraction
from math import ceil, floor


class Refused(Exception):
    """kind: 'code' (malformed site code), 'unknown' (site not in service), 'rejected', 'unavailable'."""

    def __init__(self, kind):
        Exception.__init__(self, kind)
        self.kind = kind


class Oracle:
    def __init__(self, W):
        self.P, self.N, self.F = W.P, W.N, W.fname

    # ---- conventions ------------------------------------------------------------------------
    def canon(self, raw):
        m = re.fullmatch(re.escape(self.P["prefix"]) + r"-?([0-9]{1,3})", str(raw).strip().upper())
        if not m or int(m.group(1)) == 0:
            raise Refused("code")
        return "%s-%s" % (self.P["prefix"], m.group(1).zfill(3))

    def region(self, code):
        if code in self.P["exceptions"]:
            return self.P["exceptions"][code]
        number = int(code[-3:])
        hits = [reg for first, last, reg in self.P["ranges"] if number in range(first, last + 1)]
        if not hits:
            raise Refused("unknown")
        return hits[0]

    def kind(self, iso):
        d = datetime.date.fromisoformat(iso)
        if (d.month, d.day) in set(self.P["fixed"]) or iso in set(self.P["closures"]):
            return "holiday"
        names = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
        weekend = {names[i] for i in self.P["weekend"]}
        return "weekend" if d.strftime("%a").lower() in weekend else "regular"

    def units(self, qty):
        return max(ceil(Fraction(qty, self.P["step"])), self.P["min_units"])

    @staticmethod
    def band(table, qty):
        return max((lower, name) for name, lower in table if lower <= qty)[1]

    def charge(self, amount, pct):
        exact = Fraction(amount * pct, 100)
        return floor(exact + Fraction(1, 2)) if self.P["rounding"] == "half_up" else ceil(exact)

    @staticmethod
    def payout(amount, pct):
        return floor(Fraction(amount * pct, 100))

    def cls(self, account):
        code = account.strip().upper()
        matching = sorted((len(p), name) for p, name in self.P["prefixes"] if code[:len(p)] == p)
        return matching[-1][1] if matching else self.P["default_class"]

    def settle(self, amount, account):
        c = self.cls(account)
        return max(amount - self.charge(amount, self.P["discount"][c]), self.P["minimum"][c])

    # ---- the three services -----------------------------------------------------------------
    def base_a(self, site, qty):
        return self.P["ratesA"][self.region(site)][self.band(self.P["bandsA"], qty)] * self.units(qty)

    def quote_a(self, code, qty, day, account):
        base = self.base_a(self.canon(code), qty)
        return self.settle(base + self.charge(base, self.P["upliftA"][self.kind(day)]), account)

    def days_b(self, first_day, last_day):
        first, last = datetime.date.fromisoformat(first_day), datetime.date.fromisoformat(last_day)
        n = last.toordinal() - first.toordinal() + 1
        if n < 1 or n > self.P["maxB"]:
            raise Refused("rejected")
        return n

    def quote_b(self, code, qty, first_day, last_day, account):
        per_day = self.P["rateB"][self.region(self.canon(code))] * self.units(qty)
        first = datetime.date.fromisoformat(first_day)
        days = [datetime.date.fromordinal(first.toordinal() + i).isoformat()
                for i in range(self.days_b(first_day, last_day))]
        total = sum(per_day + self.charge(per_day, self.P["upliftB"][self.kind(d)]) for d in days)
        return self.settle(total, account)

    def quote_c(self, code, qty, day, account, declared):
        kind = self.kind(day)
        if kind == "holiday":
            raise Refused("unavailable")
        P = self.P
        amount = P["flatC"][self.band(P["bandsC"], qty)]
        amount += min(self.charge(declared, P["coverPct"]), P["coverCap"])
        amount += P["remoteFee"] if self.region(self.canon(code)) in P["remote"] else 0
        amount += P["weekendFeeC"] if kind == "weekend" else 0
        return self.settle(amount, account)

    def line(self, line, account):
        N = self.N
        if line[0] == N["A"]:
            return self.quote_a(line[1], line[2], line[3], account)
        if line[0] == N["B"]:
            return self.quote_b(line[1], line[2], line[3], line[4], account)
        if line[0] == N["C"]:
            return self.quote_c(line[1], line[2], line[3], account, line[4])
        raise Refused("rejected")

    def sheet_total(self, sheet_id):
        sheet = self.P["sheets"][sheet_id]
        total = sum(self.line(l, sheet["account"]) for l in sheet["lines"])
        if len(sheet["lines"]) >= self.P["consMin"]:
            total -= self.charge(total, self.P["consPct"])
        return total

    # ---- the new functions of the implement tasks, from their task text ----------------------
    def new_single(self, spec, from_code, to_code, qty, day, account):
        a, b = self.canon(from_code), self.canon(to_code)
        rate = spec["same"] if self.region(a) == self.region(b) else spec["cross"]
        amount = rate * self.units(qty)
        amount += self.charge(amount, {"regular": 0, "weekend": spec["w"], "holiday": spec["h"]}[self.kind(day)])
        return self.settle(amount, account)

    def new_run(self, spec, legs, account):
        P, total = self.P, 0
        for from_code, to_code, qty, day in legs:
            a, b = self.canon(from_code), self.canon(to_code)
            if a == b:
                raise Refused("rejected")
            amount = (spec["same"] if self.region(a) == self.region(b) else spec["cross"]) * self.units(qty)
            if self.band(P["bandsA"], qty) == max(P["bandsA"], key=lambda t: t[1])[0]:
                amount += spec["extra"] * self.units(qty)
            total += amount + self.charge(amount, P["upliftA"][self.kind(day)])
        c = self.cls(account)
        return max(total - self.charge(total, P["discount"][c]), P["minimum"][c] * len(legs))

    # ---- comparison with the generated code --------------------------------------------------
    def dispatch(self, new_name=None, new_fn=None):
        F = self.F
        table = {
            F["norm"]: self.canon, F["region"]: self.region, F["day_kind"]: self.kind, F["units"]: self.units,
            F["bandA"]: lambda q: self.band(self.P["bandsA"], q), F["bandC"]: lambda q: self.band(self.P["bandsC"], q),
            F["charge_pct"]: self.charge, F["commission_pct"]: self.payout, F["account_class"]: self.cls,
            F["settle"]: self.settle, F["baseA"]: self.base_a, F["quoteA"]: self.quote_a, F["daysB"]: self.days_b,
            F["quoteB"]: self.quote_b, F["quoteC"]: self.quote_c, F["line_price"]: self.line,
            F["sheet_total"]: self.sheet_total,
        }
        if new_name:
            table[new_name] = new_fn
        return table

    def disagreements(self, cases, new_name=None, new_fn=None):
        """Hidden cases (name, args, expectation) on which this implementation says otherwise."""
        N = self.N
        kinds = {N["SiteCodeError"]: "code", N["UnknownSiteError"]: "unknown", N["Rejected"]: "rejected",
                 N["Unavailable"]: "unavailable"}
        table, out = self.dispatch(new_name, new_fn), []
        for name, args, want in cases:
            if name not in table:
                continue
            try:
                got = ("ok", table[name](*args))
            except Refused as e:
                got = ("raises", e.kind)
            expect = want if want[0] == "ok" else ("raises", kinds.get(want[1], want[1]))
            if got != expect:
                out.append((name, args, want, got))
        return out
