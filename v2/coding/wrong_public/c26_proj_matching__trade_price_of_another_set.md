```python
# file: exchange/book.py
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

    def levels(self):
        """[(price, total quantity), ...] best price first."""
        out = []
        for order in self._ranked():
            if out and out[-1][0] == order.price:
                out[-1] = (order.price, out[-1][1] + order.qty)
            else:
                out.append((order.price, order.qty))
        return out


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
```

```python
# file: exchange/matcher.py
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
    """The price of a fill: the price of the incoming order. A market order has no price and
    trades at the price of the resting order."""
    if incoming.price is None:
        return resting.price
    return incoming.price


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
        if maker.qty == 0:
            opposite.remove(maker)
    return fills
```
