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
    """The price of a fill: the price of the resting order."""
    return resting.price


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
