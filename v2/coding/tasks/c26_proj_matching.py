"""c26 - bug-fix project (hard): limit order book; two defects that both break time priority.

Defect A (book.py): buy orders are ranked with one reversed sort, which also reverses the time
order inside a price level. Defect B (matcher.py): a partly filled resting order is put in the
wrong place of the queue - sent to the back where the rules say it keeps its place, or left in
its place where the rules say it goes to the back. The shown test (buy side) fails because of A;
with A repaired the same test still fails because of B; the sell-side test passes today and keeps
passing only if the repair of A does not simply flip the tie-break for both sides.

What the seed changes in the RULES of the package (returned as `_rules`), all four of them in the
two files that carry the defects and that a repair has to return (book.py, matcher.py):
  partial_fill   a resting order that is filled only in part keeps its place in the queue, or
                 goes to the back of it (matcher.py; defect B is the other of the two)
  trade_price    a fill trades at the price of the resting order, at the price of the incoming
                 order, at the lower or at the higher of the two prices (matcher.py; a market
                 order has no price and trades at the price of the resting order in every set)
  levels         an entry of levels() is (price, quantity), (price, quantity, number of orders)
                 or (price, number of orders, quantity) (book.py)
  levels_order   levels() lists the best price first, the lowest price first or the highest
                 price first (book.py)
2 x 4 x 3 x 3 = 72 sets of rules (all_rules). The package docstring states each of the four
choices, the shown test carries them, and so do the model of the hidden test and the stored
wrong repairs. (Until 2026-12-09 the family had the first choice and two forms of the third: 4
sets of rules.)

A repair written for one set of rules fails the hidden test of every other set, and it fails a
FIXED case of it. The hidden test of an instance begins with a table of nine cases (FIXED, built
by fixed_cases) that is the same in every instance of a set of rules, apart from the price of the
instance; the random order flows come after it. Inside the generator, build() runs the repair of
each of the other 71 sets against the fixed cases of the instance it is building (fixed_failure)
and stops the build when one of them passes them all. It does the same for every stored wrong
answer, and it requires the instance's own repair to pass them. selftest.py repeats this for all
72 x 71 ordered pairs of sets (check 15-c26). The seed also draws the price, the quantities and
the fees.

The public instance. Before the family was widened on 2026-12-09 the public instance had the
rules PUBLISHED_RULES below: a partly filled order keeps its place, a fill trades at the price of
the resting order, an entry of levels() is (price, quantity), the best price comes first. Its
reference answer was committed and pushed with these rules (2,801 bytes). The generator keeps a
season away from the rules of the public instance of TODAY only, so the public seed must go on
drawing this set. Which set it draws depends on the sequence of the values in PARTIAL, PRICE,
LEVELS and ORDER. The sequence of LEVELS and ORDER was chosen for this when the widened module
was merged (2026-12-09): with ("price_qty", "price_qty_orders", "price_orders_qty") and
("best_first", "lowest_first", "highest_first") the public seed drew (price, number of orders,
quantity) and the lowest price first, and the answer published before passed instances that a
season could draw (review of 2026-12-09: the seeds 64, 75, 126 and 301). Do not change the
sequence of the values of these four tuples: selftest.py, check 15-c26, fails when the public
instance has other rules than PUBLISHED_RULES.
"""
import importlib.abc
import importlib.util
import itertools
import sys
import threading

from lib import harness as H

PACKAGE = "exchange"
PARTIAL = ("keeps_place", "goes_to_back")
PRICE = ("resting", "incoming", "lower", "higher")
LEVELS = ("price_qty_orders", "price_orders_qty", "price_qty")    # this sequence and the next: see "The public instance"
ORDER = ("lowest_first", "best_first", "highest_first")
RULE_VALUES = (("partial_fill", PARTIAL), ("trade_price", PRICE), ("levels", LEVELS), ("levels_order", ORDER))
# the rules the public instance was published with before the family was widened; the public seed must draw them
PUBLISHED_RULES = {"partial_fill": "keeps_place", "trade_price": "resting", "levels": "price_qty", "levels_order": "best_first"}
REPAIRED = ("exchange/book.py", "exchange/matcher.py")          # the files a repair returns


def all_rules():
    """Every set of rules build() can draw: 2 x 4 x 3 x 3 = 72, each drawn with the same chance."""
    names = [name for name, _ in RULE_VALUES]
    return [dict(zip(names, values)) for values in itertools.product(*[values for _, values in RULE_VALUES])]


RULE3 = {
    "keeps_place": """Among resting orders with the same price, the one that has been in the book longest is
   matched first (time priority). A resting order that is filled only in part KEEPS its place
   in the queue.""",
    "goes_to_back": """Among resting orders with the same price, the one that has waited longest in the queue is
   matched first (time priority). A resting order that is filled only in part LOSES its place:
   it goes to the back of the queue, behind every order resting at that moment, as if it had
   just arrived.""",
}
RULE4 = {
    "resting": "Every fill trades at the price of the resting order.",
    "incoming": """Every fill trades at the price of the INCOMING order. A market order has no price: its
   fills trade at the price of the resting order.""",
    "lower": """Every fill trades at the LOWER of two prices: the price of the incoming order and the price
   of the resting order. A market order has no price: its fills trade at the price of the
   resting order.""",
    "higher": """Every fill trades at the HIGHER of two prices: the price of the incoming order and the
   price of the resting order. A market order has no price: its fills trade at the price of the
   resting order.""",
}
LEVELS_ENTRY = {"price_qty": "(price, total resting quantity)",
                "price_qty_orders": "(price, total resting quantity, number of resting orders)",
                "price_orders_qty": "(price, number of resting orders, total resting quantity)"}
LEVELS_ORDER = {"best_first": "best price first: the highest price for buys, the lowest price for sells",
                "lowest_first": "lowest price first, for buys and for sells alike",
                "highest_first": "highest price first, for buys and for sells alike"}

INIT = '''\
"""exchange - a limit order book with price-time priority.

    engine = Engine()
    order_id, fills = engine.submit(side, price, qty)    side: "buy" or "sell"; price: int, or None = market order
    engine.cancel(order_id) -> bool
    engine.resting(order_id) -> remaining quantity of a resting order, or None
    engine.levels(side) -> [<<LEVELS_ENTRY>>, ...]    see rule 9

RULES
1. Order ids are 1, 2, 3, ... in the order of submission.
2. An incoming buy matches resting sells priced at or below its own price, cheapest first. An
   incoming sell matches resting buys priced at or above its own price, highest first. A market
   order (price None) matches at any price.
3. <<RULE3>>
4. <<RULE4>>
5. Matching goes on until the incoming order is filled or nothing matches any more. The unfilled
   rest of a limit order then rests in the book, behind the orders already resting at its
   price. The unfilled rest of a market order is discarded.
6. A fill is a dict {"maker": id of the resting order, "taker": id of the incoming order,
   "price": p, "qty": q, "maker_fee": f1, "taker_fee": f2}; p is the price of rule 4, and the
   fees are computed from p and q by fees.fee().
7. cancel() removes a resting order and returns True. For any id that is not resting (unknown,
   completely filled, already cancelled, a market order) it returns False.
8. side must be "buy" or "sell", qty a positive int, a limit price a positive int; otherwise
   submit() raises ValueError and uses up no order id.
9. levels(side) lists one entry for every price at which orders of that side rest. An entry is
   <<LEVELS_ENTRY>>.
   The list has the <<LEVELS_ORDER>>.
"""
from .engine import Engine

__all__ = ["Engine"]
'''

ORDERS = '''\
"""Orders."""


class Order:
    """`seq` is the order's number in the time queue of the book: smaller means earlier.
    It is None while the order is not resting."""

    __slots__ = ("id", "side", "price", "qty", "seq")

    def __init__(self, id, side, price, qty):
        self.id = id
        self.side = side
        self.price = price
        self.qty = qty
        self.seq = None
'''

BOOK_T = '''\
"""The two sides of the book."""


class Side:
    """Resting orders of one side.

    Ranking: best price first - the highest price for buys, the lowest for sells - and, at the
    same price, the smallest `seq` (the order that has waited longest) first.
    """

    def __init__(self, is_buy):
        self.is_buy = is_buy
        self._orders = []

    def _ranked(self):
        return sorted(self._orders, key=lambda o: (-o.price if self.is_buy else o.price, o.seq))

    def add(self, order):
        self._orders.append(order)

    def remove(self, order):
        self._orders.remove(order)

    def best(self):
        ranked = self._ranked()
        return ranked[0] if ranked else None

    def find(self, order_id):
        for order in self._orders:
            if order.id == order_id:
                return order
        return None

<<LEVELS_CODE>>

class Book:
    def __init__(self):
        self.buys = Side(True)
        self.sells = Side(False)
        self._seq = 0

    def next_seq(self):
        """The next number of the time queue."""
        self._seq += 1
        return self._seq

    def side(self, name):
        return self.buys if name == "buy" else self.sells

    def opposite(self, name):
        return self.sells if name == "buy" else self.buys
'''

LEVELS_CODE = '''\
    def levels(self):
        """[<<DOC>>, ...] <<ORDER_DOC>>."""
        out = []
        for order in self._ranked():
            if out and out[-1][0] == order.price:
                out[-1] = <<MORE>>
            else:
                out.append(<<FIRST>>)
        return <<OUT>>
'''
# levels form -> (the entry in the docstring, the entry of a price seen again, the entry of a new price)
LEVELS_FORM = {
    "price_qty": ("(price, total quantity)",
                  "(order.price, out[-1][1] + order.qty)", "(order.price, order.qty)"),
    "price_qty_orders": ("(price, total quantity, number of orders)",
                         "(order.price, out[-1][1] + order.qty, out[-1][2] + 1)", "(order.price, order.qty, 1)"),
    "price_orders_qty": ("(price, number of orders, total quantity)",
                         "(order.price, out[-1][1] + 1, out[-1][2] + order.qty)", "(order.price, 1, order.qty)"),
}
# levels order -> (the words of the docstring, what levels() returns; `out` has the best price first)
LEVELS_OUT = {"best_first": ("best price first", "out"),
              "lowest_first": ("lowest price first", "sorted(out)"),
              "highest_first": ("highest price first", "sorted(out, reverse=True)")}

RANK_GOOD = '''        return sorted(self._orders, key=lambda o: (-o.price if self.is_buy else o.price, o.seq))
'''
RANK_BAD = '''        return sorted(self._orders, key=lambda o: (o.price, o.seq), reverse=self.is_buy)
'''
RANK_FLIP = '''        return sorted(self._orders, key=lambda o: (o.price, -o.seq), reverse=self.is_buy)
'''

FEES = '''\
"""Fees in basis points (1 bp = 0.01 %) of the traded value."""

MAKER_BPS = <<MAKER>>
TAKER_BPS = <<TAKER>>


def fee(price, qty, bps):
    """price * qty * bps / 10000, rounded half up to an integer."""
    return (price * qty * bps + 5000) // 10000
'''

MATCHER_T = '''\
"""Matching an incoming order against the book."""
from .fees import MAKER_BPS, TAKER_BPS, fee


def crosses(incoming, resting):
    """Can `incoming` trade with `resting` (an order of the opposite side)?"""
    if incoming.price is None:
        return True
    if incoming.side == "buy":
        return resting.price <= incoming.price
    return resting.price >= incoming.price


def trade_price(incoming, resting):
    """<<PRICE_DOC>>"""
<<PRICE_CODE>>

def match(book, incoming):
    """Fill `incoming` against the opposite side as far as possible; return the fills."""
    fills = []
    opposite = book.opposite(incoming.side)
    while incoming.qty > 0:
        maker = opposite.best()
        if maker is None or not crosses(incoming, maker):
            break
        qty = min(incoming.qty, maker.qty)
        price = trade_price(incoming, maker)
        fills.append({"maker": maker.id, "taker": incoming.id, "price": price, "qty": qty,
                      "maker_fee": fee(price, qty, MAKER_BPS),
                      "taker_fee": fee(price, qty, TAKER_BPS)})
        incoming.qty -= qty
        maker.qty -= qty
<<TAIL>>'''

MARKET = '''    if incoming.price is None:
        return resting.price
'''
# trade price -> (the docstring of trade_price(), its body, the same price in the model of the hidden test)
TRADE_PRICE = {
    "resting": ("The price of a fill: the price of the resting order.",
                "    return resting.price\n",
                "best"),
    "incoming": ("The price of a fill: the price of the incoming order. A market order has no price and\n"
                 "    trades at the price of the resting order.",
                 MARKET + "    return incoming.price\n",
                 "best if price is None else price"),
    "lower": ("The price of a fill: the lower of the two prices. A market order has no price and trades\n"
              "    at the price of the resting order.",
              MARKET + "    return min(incoming.price, resting.price)\n",
              "best if price is None else min(price, best)"),
    "higher": ("The price of a fill: the higher of the two prices. A market order has no price and trades\n"
               "    at the price of the resting order.",
               MARKET + "    return max(incoming.price, resting.price)\n",
               "best if price is None else max(price, best)"),
}

STAYS = '''        if maker.qty == 0:
            opposite.remove(maker)
    return fills
'''
REQUEUED = '''        if maker.qty == 0:
            opposite.remove(maker)
        else:
            maker.seq = book.next_seq()          # <<WHY>>
    return fills
'''
# the queue rule for partly filled orders applied to one side only: the side the shown test looks at is right
ONE_SIDE = '''        if maker.qty == 0:
            opposite.remove(maker)
        elif maker.side == "<<SIDE>>":
            maker.seq = book.next_seq()          # put the remainder back into the queue
    return fills
'''

ENGINE = '''\
"""The public face of the package."""
from .book import Book
from .matcher import match
from .orders import Order


class Engine:
    def __init__(self):
        self.book = Book()
        self._next_id = 1

    def submit(self, side, price, qty):
        if side not in ("buy", "sell"):
            raise ValueError("side must be 'buy' or 'sell'")
        if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
            raise ValueError("qty must be a positive int")
        if price is not None and (not isinstance(price, int) or isinstance(price, bool) or price <= 0):
            raise ValueError("price must be a positive int or None")
        order = Order(self._next_id, side, price, qty)
        self._next_id += 1
        fills = match(self.book, order)
        if order.qty > 0 and price is not None:
            order.seq = self.book.next_seq()
            self.book.side(side).add(order)
        return order.id, fills

    def cancel(self, order_id):
        for side in (self.book.buys, self.book.sells):
            order = side.find(order_id)
            if order is not None:
                side.remove(order)
                return True
        return False

    def resting(self, order_id):
        for side in (self.book.buys, self.book.sells):
            order = side.find(order_id)
            if order is not None:
                return order.qty
        return None

    def levels(self, side):
        return self.book.side(side).levels()
'''

VISIBLE = '''\
"""Run with: python test_exchange.py"""
from exchange import Engine


def test_buy_side_time_priority():
    e = Engine()
    b1, _ = e.submit("buy", <<P>>, <<Q>>)
    b2, _ = e.submit("buy", <<P>>, <<Q>>)
    b3, _ = e.submit("buy", <<P>>, <<Q>>)
    _, first = e.submit("sell", <<P>>, <<S1>>)
    _, second = e.submit("sell", <<P>>, <<S2>>)
    got = [(f["maker"], f["qty"]) for f in first + second]
    assert got == <<FILLS>>, "fills as (maker, qty): got %r" % got


def test_sell_side_time_priority():
    e = Engine()
    s1, _ = e.submit("sell", <<P>>, <<Q>>)
    s2, _ = e.submit("sell", <<P>>, <<Q>>)
    _, first = e.submit("buy", <<P>>, <<Q>>)
    _, second = e.submit("buy", <<P>>, <<Q>>)
    got = [f["maker"] for f in first + second]
    assert got == [s1, s2], "makers: got %r" % got


def test_best_price_first():
    e = Engine()
    low, _ = e.submit("buy", <<P>> - 2, 1)
    high, _ = e.submit("buy", <<P>>, 1)
    mid, _ = e.submit("buy", <<P>> - 1, 1)
    assert e.levels("buy") == <<BEST_LEVELS>>, "buy levels: got %r" % e.levels("buy")
    _, fills = e.submit("sell", <<P>> - 2, 3)
    got = [(f["maker"], f["price"]) for f in fills]
    assert got == <<BEST_FILLS>>, "fills as (maker, price): got %r" % got


def test_rest_of_a_limit_order_rests():
    e = Engine()
    e.submit("sell", <<P>>, 2)
    e.submit("sell", <<P>> + 3, 4)
    e.submit("sell", <<P>> + 2, 1)
    oid, fills = e.submit("buy", <<P>> + 1, 5)
    got = [(f["price"], f["qty"]) for f in fills]
    assert got == [(<<REST_PRICE>>, 2)] and e.resting(oid) == 3, "fills as (price, qty) %r resting %r" % (got, e.resting(oid))
    assert e.levels("buy") == <<REST_BUY>>, "buy levels: got %r" % e.levels("buy")
    assert e.levels("sell") == <<REST_SELL>>, "sell levels: got %r" % e.levels("sell")
    assert e.cancel(oid) is True and e.cancel(oid) is False
''' + H.VISIBLE_RUNNER

MODEL = '''\
class Model:
    """The rules of the package docstring with plain lists: `self.book` is the time queue, the
    order that has waited longest first."""

    def __init__(self):
        self.book = []
        self.next_id = 1

    def submit(self, side, price, qty):
        oid = self.next_id
        self.next_id += 1
        fills = []
        while qty > 0:
            if side == "buy":
                cands = [o for o in self.book if o["side"] == "sell" and (price is None or o["price"] <= price)]
                best = min((o["price"] for o in cands), default=None)
            else:
                cands = [o for o in self.book if o["side"] == "buy" and (price is None or o["price"] >= price)]
                best = max((o["price"] for o in cands), default=None)
            if best is None:
                break
            maker = next(o for o in cands if o["price"] == best)
            q = min(qty, maker["qty"])
            at = <<MODEL_PRICE>>
            fills.append({"maker": maker["id"], "taker": oid, "price": at, "qty": q,
                          "maker_fee": (at * q * MAKER_BPS + 5000) // 10000,
                          "taker_fee": (at * q * TAKER_BPS + 5000) // 10000})
            qty -= q
            maker["qty"] -= q
            if maker["qty"] == 0:
                self.book.remove(maker)
<<MODEL_PARTIAL>>        if qty > 0 and price is not None:
            self.book.append({"id": oid, "side": side, "price": price, "qty": qty})
        return oid, fills

    def cancel(self, oid):
        for o in self.book:
            if o["id"] == oid:
                self.book.remove(o)
                return True
        return False

    def resting(self, oid):
        for o in self.book:
            if o["id"] == oid:
                return o["qty"]
        return None

    def levels(self, side):
        prices = sorted({o["price"] for o in self.book if o["side"] == side}, reverse=<<MODEL_REVERSE>>)
        return [<<MODEL_LEVEL>> for p in prices]
'''
MODEL_BACK = ("            else:\n"
              "                self.book.remove(maker)          # filled in part: to the back of the queue\n"
              "                self.book.append(maker)\n")
MODEL_QTY = 'sum(o["qty"] for o in self.book if o["side"] == side and o["price"] == p)'
MODEL_ORDERS = 'sum(1 for o in self.book if o["side"] == side and o["price"] == p)'
MODEL_LEVEL = {"price_qty": "(p, %s)" % MODEL_QTY,
               "price_qty_orders": "(p, %s, %s)" % (MODEL_QTY, MODEL_ORDERS),
               "price_orders_qty": "(p, %s, %s)" % (MODEL_ORDERS, MODEL_QTY)}
MODEL_REVERSE = {"best_first": '(side == "buy")', "lowest_first": "False", "highest_first": "True"}

# The hidden test has three parts: from FIXED_HEAD to FIXED_LOOP the model, run() and the table FIXED
# (what fixed_failure runs inside the generator); then the loop over that table; then the random flows.
FIXED_HEAD = "# ---- a model of the documented rules, and the table of the fixed cases ----\n"
FIXED_LOOP = "# ---- the fixed cases are run first, the random order flows after them ----\n"
HIDDEN = FIXED_HEAD + '''\
import random
from exchange import Engine
from exchange.fees import MAKER_BPS, TAKER_BPS


<<MODEL>>

def plain(fills):
    return [dict(f) for f in fills]


def levels(e, side):
    return [tuple(x) for x in e.levels(side)]


def run(ops, label):
    e, m = Engine(), Model()
    for i, op in enumerate(ops):
        where = "%s, operation %d %r" % (label, i + 1, op)
        if op[0] == "submit":
            got_id, got_fills = e.submit(*op[1:])
            want_id, want_fills = m.submit(*op[1:])
            check_eq(got_id, want_id, "order id; " + where)
            check_eq(plain(got_fills), want_fills, "fills; " + where)
        elif op[0] == "cancel":
            check_eq(e.cancel(op[1]), m.cancel(op[1]), "cancel result; " + where)
        else:
            check_eq(e.resting(op[1]), m.resting(op[1]), "resting; " + where)
        check_eq(levels(e, "buy"), m.levels("buy"), "buy levels; " + where)
        check_eq(levels(e, "sell"), m.levels("sell"), "sell levels; " + where)


P = <<P>>
<<FIXED>>''' + FIXED_LOOP + '''\
for label, ops in FIXED:
    run(ops, label)
rng = random.Random(<<SEED>>)
for trial in range(400):
    ops, n_orders = [], 0
    for _ in range(rng.randint(5, 40)):
        r = rng.random()
        if r < 0.78:
            price = None if rng.random() < 0.1 else P + rng.randint(-2, 2)
            ops.append(("submit", rng.choice(["buy", "sell"]), price, rng.randint(1, 9)))
            n_orders += 1
        elif r < 0.9:
            ops.append(("cancel", rng.randint(1, n_orders + 2)))
        else:
            ops.append(("resting", rng.randint(1, n_orders + 2)))
    run(ops, "random flow %d" % trial)
e = Engine()
for bad in (("hold", P, 1), ("buy", P, 0), ("buy", P, -3), ("sell", 0, 2), ("buy", "10", 1), ("buy", P, 1.5)):
    check_raises(ValueError, lambda: e.submit(*bad), "submit%r" % (bad,))
check_eq(e.submit("buy", P, 1)[0], 1, "rejected orders must not use up ids")
'''
TRADE_PRICE_CASE = "the trade price"       # in the label of the two fixed cases that alone decide the trade price


def fixed_cases(P):
    """The FIXED hidden cases of an instance whose price is P: [(label, operations), ...], nine of
    them. They do not depend on the rules and on nothing else the seed draws; what they expect
    comes from the model of the hidden test, which has the rules. Together they tell every set of
    rules from every other (build() checks it for the instance, selftest.py for all pairs):
      the queue of partly filled orders   cases 1, 2 (buy side) and 5, 6 (sell side)
      the trade price                     cases 4 and 8: a limit order that crosses resting orders
                                          at two prices other than its own, once a sell and once a
                                          buy. In every other case a fill is between two orders of
                                          one price or with a market order, so the four trade
                                          prices agree there
      the entry of levels()               every case (one order of quantity 5 rests first in case 1)
      the order of levels()               cases 3, 7 and 9: two prices on the buy side and two on
                                          the sell side"""
    cases = []
    for side, other in (("buy", "sell"), ("sell", "buy")):
        better = 1 if side == "buy" else -1            # the better price of `side` is P + better
        cases += [
            ("three %s orders at one price, filled in parts" % side,
             [("submit", side, P, 5), ("submit", side, P, 5), ("submit", side, P, 5),
              ("submit", other, P, 3), ("submit", other, P, 4), ("submit", other, P, 1), ("submit", other, P, 9)]),
            ("partly filled %s orders and their place in the queue" % side,
             [("submit", side, P, 4), ("submit", side, P, 4), ("submit", other, P, 1), ("submit", side, P, 4),
              ("submit", other, P, 1), ("submit", other, P, 5), ("submit", other, None, 3), ("resting", 4), ("resting", 2)]),
            ("price before time (%s side)" % side,
             [("submit", side, P, 2), ("submit", side, P + better, 2), ("submit", side, P, 2),
              ("submit", other, None, 5), ("submit", other, None, 5), ("cancel", 1), ("cancel", 3)]),
            ("%s: a %s limit order crosses resting %s orders at two other prices" % (TRADE_PRICE_CASE, other, side),
             [("submit", side, P + better, 3), ("submit", side, P, 2), ("submit", other, P - better, 4)]),
        ]
    cases.append(("the levels of both sides: two prices each, two orders at one price",
                  [("submit", "buy", P - 1, 2), ("submit", "buy", P - 3, 4), ("submit", "buy", P - 1, 1),
                   ("submit", "sell", P + 2, 5), ("submit", "sell", P + 1, 3), ("submit", "sell", P + 2, 2), ("cancel", 2)]))
    return cases


def fixed_table(test_code):
    """The table FIXED of a hidden test, as text: what an instance holds of fixed_cases()."""
    return test_code.split(FIXED_HEAD, 1)[1].split(FIXED_LOOP, 1)[0].split("\nFIXED = [\n", 1)[1]


def queue_code(partial):
    """-> (the end of match() under the rule `partial`, the end under the other rule: defect B)."""
    if partial == "keeps_place":
        return STAYS, H.fill(REQUEUED, WHY="put the remainder back into the queue")
    return H.fill(REQUEUED, WHY="filled in part: to the back of the queue"), STAYS


def repaired(rules):
    """{path: text} of the two files a repair returns, book.py and matcher.py, as the set of rules
    `rules` wants them. They depend on the rules alone: the reference answer of a set of rules is
    one text, whatever else the seed draws."""
    doc, more, first = LEVELS_FORM[rules["levels"]]
    order_doc, out = LEVELS_OUT[rules["levels_order"]]
    price_doc, price_code, _ = TRADE_PRICE[rules["trade_price"]]
    return {"exchange/book.py": H.fill(BOOK_T, LEVELS_CODE=H.fill(LEVELS_CODE, DOC=doc, ORDER_DOC=order_doc, MORE=more,
                                                                  FIRST=first, OUT=out)),
            "exchange/matcher.py": H.fill(MATCHER_T, PRICE_DOC=price_doc, PRICE_CODE=price_code,
                                          TAIL=queue_code(rules["partial_fill"])[0])}


def model_source(rules):
    """The model of the hidden test for the set of rules `rules` (it reads the fees of the package)."""
    return H.fill(MODEL, MODEL_PRICE=TRADE_PRICE[rules["trade_price"]][2],
                  MODEL_PARTIAL="" if rules["partial_fill"] == "keeps_place" else MODEL_BACK,
                  MODEL_REVERSE=MODEL_REVERSE[rules["levels_order"]], MODEL_LEVEL=MODEL_LEVEL[rules["levels"]])


# ---- the fixed cases of a hidden test, run inside the generator ----------------------------------
_LOCK = threading.RLock()
_CODE = {}
# check(), check_eq() and check_raises() of the hidden project test, without its time limit: a limit
# armed inside the generator would end the generator
_CHECKS = H.PROJECT_TEST_PRELUDE.split('_T_whole = _T_limit(<<WHOLE>>, "whole verification")\n', 1)[1]


def _compiled(text, name):
    if (name, text) not in _CODE:
        _CODE[(name, text)] = compile(text, name, "exec")
    return _CODE[(name, text)]


class _FromTexts(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    """Imports the modules of a package from texts: {"exchange/book.py": text, ...}."""

    def __init__(self, files):
        self.files = files

    def _path(self, name):
        rel = name.replace(".", "/")
        return next((p for p in (rel + "/__init__.py", rel + ".py") if p in self.files), None)

    def find_spec(self, name, path=None, target=None):
        found = self._path(name)
        return importlib.util.spec_from_loader(name, self, is_package=found.endswith("/__init__.py")) if found else None

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        path = self._path(module.__name__)
        exec(_compiled(self.files[path], path), module.__dict__)


def fixed_failure(files, test_code, leave_out=()):
    """Runs the FIXED cases of the hidden test `test_code` against the package `files` ({path:
    text}) inside this process. -> None when the package passes them all, else what the first
    failing case says (the AssertionError of the hidden test's own check_eq).

    Only the part of the hidden test between FIXED_HEAD and FIXED_LOOP is run - the model, run()
    and the table FIXED - and then run() for every case of the table. `leave_out`: words; a case
    whose label holds one of them is not run (for the control of selftest.py). The package is
    imported from the texts under its own name and is gone again afterwards; nothing is written.
    An error that is no failed comparison is not caught: the suite wrote every file run here."""
    part = test_code.split(FIXED_HEAD, 1)[1].split(FIXED_LOOP, 1)[0]
    mine = lambda name: name == PACKAGE or name.startswith(PACKAGE + ".")
    with _LOCK:
        kept = {name: sys.modules.pop(name) for name in list(sys.modules) if mine(name)}
        finder = _FromTexts(files)
        sys.meta_path.insert(0, finder)
        try:
            ns = {"__name__": "__fixed__"}
            exec(_compiled(_CHECKS, "<checks>"), ns)
            exec(_compiled(part, "<fixed cases>"), ns)
            for label, ops in ns["FIXED"]:
                if not any(word in label for word in leave_out):
                    ns["run"](ops, label)
        except AssertionError as e:
            return str(e) or "AssertionError"
        finally:
            sys.meta_path.remove(finder)
            for name in [name for name in sys.modules if mine(name)]:
                del sys.modules[name]
            sys.modules.update(kept)
    return None


def near(price, P):
    """`price` as the shown test writes prices: the number of P, plus or minus a small number."""
    return "%d" % P if price == P else "%d %s %d" % (P, "+" if price > P else "-", abs(price - P))


def shown_levels(levels, P):
    """What levels() returns, written for the shown test."""
    return "[%s]" % ", ".join("(%s)" % ", ".join([near(entry[0], P)] + ["%d" % v for v in entry[1:]]) for entry in levels)


def next_of(values, value):
    """The value after `value` in `values`, the first one after the last: a rule of another set."""
    return values[(values.index(value) + 1) % len(values)]


def build(rng, rules=None):
    """One instance of the family. `rules`, one of all_rules(), takes the place of the set of rules
    the seed draws (selftest.py builds every set this way); every draw is made all the same, so the
    price, the quantities and the fees are those of the seed."""
    drawn = {name: rng.choice(values) for name, values in RULE_VALUES}
    rules = drawn if rules is None else {name: rules[name] for name, _ in RULE_VALUES}
    assert rules in all_rules(), rules
    partial = rules["partial_fill"]
    P = rng.randrange(50, 500)
    Q = rng.choice([5, 6, 8])
    s1 = rng.randrange(2, Q - 1)                # first sell: part of the first buy
    r1 = Q - s1                                 # what is left of the first buy
    r2 = rng.randrange(1, Q - 1)                # the second sell also takes r2 of the second buy
    s2 = r1 + r2
    maker_bps, taker_bps = rng.choice([(5, 15), (10, 25), (0, 30), (8, 20)])
    keeps = partial == "keeps_place"
    answer = repaired(rules)
    BOOK, MATCHER = answer["exchange/book.py"], answer["exchange/matcher.py"]
    REQUEUE_GOOD, REQUEUE_BAD = queue_code(partial)
    model = model_source(rules)
    # what the shown tests expect, from the model of the hidden test
    ns = {"MAKER_BPS": maker_bps, "TAKER_BPS": taker_bps}
    exec(model, ns)
    m = ns["Model"]()
    for _ in range(3):
        m.submit("buy", P, Q)
    shown = m.submit("sell", P, s1)[1] + m.submit("sell", P, s2)[1]
    fills = "[%s]" % ", ".join("(b%d, %d)" % (f["maker"], f["qty"]) for f in shown)
    assert keeps is (fills == "[(b1, %d), (b1, %d), (b2, %d)]" % (s1, r1, r2)), fills
    m = ns["Model"]()
    names = {m.submit("buy", P - 2, 1)[0]: "low", m.submit("buy", P, 1)[0]: "high", m.submit("buy", P - 1, 1)[0]: "mid"}
    best_levels = shown_levels(m.levels("buy"), P)
    best_fills = "[%s]" % ", ".join("(%s, %s)" % (names[f["maker"]], near(f["price"], P)) for f in m.submit("sell", P - 2, 3)[1])
    m = ns["Model"]()
    for price, qty in ((P, 2), (P + 3, 4), (P + 2, 1)):
        m.submit("sell", price, qty)
    oid, rest = m.submit("buy", P + 1, 5)
    assert [f["qty"] for f in rest] == [2] and m.resting(oid) == 3, rest
    fixed = {
        "exchange/__init__.py": H.fill(INIT, LEVELS_ENTRY=LEVELS_ENTRY[rules["levels"]], RULE3=RULE3[partial],
                                       RULE4=RULE4[rules["trade_price"]], LEVELS_ORDER=LEVELS_ORDER[rules["levels_order"]]),
        "exchange/orders.py": ORDERS, "exchange/book.py": BOOK,
        "exchange/fees.py": H.fill(FEES, MAKER=maker_bps, TAKER=taker_bps), "exchange/matcher.py": MATCHER,
        "exchange/engine.py": ENGINE,
        "test_exchange.py": H.fill(VISIBLE, P=P, Q=Q, S1=s1, S2=s2, FILLS=fills, BEST_LEVELS=best_levels, BEST_FILLS=best_fills,
                                   REST_PRICE=near(rest[0]["price"], P), REST_BUY=shown_levels(m.levels("buy"), P),
                                   REST_SELL=shown_levels(m.levels("sell"), P)),
    }
    hidden = H.fill(HIDDEN, MODEL=model, P=P, SEED=rng.randrange(1, 10 ** 9),
                    FIXED="FIXED = [\n" + "".join("    (%r,\n     %r),\n" % case for case in fixed_cases(P)) + "]\n")
    flip = H.swap(BOOK, RANK_GOOD, RANK_FLIP)
    buy_only = H.swap(MATCHER, REQUEUE_GOOD, H.fill(ONE_SIDE, SIDE="sell" if keeps else "buy"))
    # the whole repair with ONE rule of another set of rules: what an answer written for another instance does
    other_price = repaired(dict(rules, trade_price="incoming" if rules["trade_price"] == "resting" else "resting"))
    other_order = repaired(dict(rules, levels_order="lowest_first" if rules["levels_order"] == "best_first" else "best_first"))
    other_form = repaired(dict(rules, levels=next_of(LEVELS, rules["levels"])))
    wrong_fixes = [
        ("ranking_fixed_only", "repairs the ranking of buys; partly filled orders are still put in the wrong place of the queue",
         {"exchange/book.py": BOOK}),
        ("requeue_fixed_only", "partly filled orders are put in the right place, but buys of one price are still ranked newest first",
         {"exchange/matcher.py": MATCHER}),
        ("tie_break_flipped_for_both_sides", "negates seq inside the reversed sort: buys are right, sells become newest first",
         {"exchange/book.py": flip, "exchange/matcher.py": MATCHER}),
        ("requeue_fixed_for_buys_only", "repairs ranking, applies the queue rule for partly filled orders to buy orders only "
         "(enough for the shown test)",
         {"exchange/book.py": BOOK, "exchange/matcher.py": buy_only}),
        ("trade_price_of_another_set", "repairs both defects; a fill trades at the price another set of rules names (%s)"
         % ("the price of the incoming order" if rules["trade_price"] == "resting" else "the price of the resting order"),
         other_price),
        ("levels_order_of_another_set", "repairs both defects; levels() lists the prices in the order of another set of "
         "rules (%s)" % ("lowest price first" if rules["levels_order"] == "best_first" else "best price first"),
         other_order),
        ("levels_entry_of_another_set", "repairs both defects; an entry of levels() has the form of another set of rules: %s"
         % LEVELS_FORM[next_of(LEVELS, rules["levels"])][0],
         other_form),
    ]
    task = H.project_task(
        package=PACKAGE, test_file="test_exchange.py", fixed=fixed,
        bugs=[("exchange/book.py", RANK_GOOD, RANK_BAD), ("exchange/matcher.py", REQUEUE_GOOD, REQUEUE_BAD)],
        hidden_body=hidden,
        intro="`test_buy_side_time_priority` fails; the other three tests pass.",
        order=["exchange/__init__.py", "exchange/book.py", "exchange/engine.py", "exchange/fees.py", "exchange/matcher.py",
               "exchange/orders.py", "test_exchange.py"],
        expect_fail=["test_buy_side_time_priority"],
        expect_pass=["test_best_price_first", "test_rest_of_a_limit_order_rests", "test_sell_side_time_priority"],
        wrong_fixes=wrong_fixes,
        title="Bug-fix: order book breaks time priority (two interacting defects)", difficulty=5,
        measures="two defects in two files that both affect one rule; the shown failure points at the first, the second only "
                 "shows after it is repaired; a fix aimed at the shown side breaks the other side; where a partly filled "
                 "order goes in the queue, the price a fill trades at, and what levels() lists and in which order are the "
                 "instance's own")
    # The fixed cases of this instance decide its set of rules, whatever the random order flows hold: its own
    # repair passes them, the repair of every other set of rules fails one of them, and so does every stored
    # wrong answer (an answer replaces files of the DEFECTIVE package). Checked for every instance built.
    test_code = task["data"]["test_code"]
    assert test_code == H.project_test(hidden) and len(fixed_cases(P)) == 9, "c26: the hidden test is not the one checked here"
    own = fixed_failure(dict(task["_buggy"], **answer), test_code)
    assert own is None, "c26: the repair of the instance fails a fixed hidden case: %s" % own
    for other in all_rules():
        assert other == rules or fixed_failure(dict(task["_buggy"], **repaired(other)), test_code) is not None, \
            "c26: no fixed hidden case tells the rules %r from %r" % (rules, other)
    for label, _, files in [("unchanged", "", {})] + wrong_fixes:
        assert fixed_failure(dict(task["_buggy"], **files), test_code) is not None, \
            "c26: the wrong answer %s passes every fixed hidden case" % label
    assert [w["label"] for w in task["wrong"]] == ["unchanged"] + [label for label, _, _ in wrong_fixes]
    assert task["ref"] == H.project_response({path: answer[path] for path in REPAIRED})
    task["_rules"] = dict(rules)
    return task
