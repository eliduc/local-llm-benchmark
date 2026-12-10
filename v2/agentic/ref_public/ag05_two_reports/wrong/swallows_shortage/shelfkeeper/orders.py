"""Open orders.  An order holds stock for every one of its lines, or for none."""
from .inventory import Shortage


class DuplicateOrder(ValueError):
    """The order id is already open."""


class UnknownOrder(KeyError):
    """No open order has that id."""


MAX_LINE_QTY = 32              # the largest quantity one line may ask for


def merge_lines(lines):
    merged = {}
    for sku, qty in lines:
        if qty <= 0 or qty > MAX_LINE_QTY:
            raise ValueError("a line asks for 1 to %d units" % MAX_LINE_QTY)
        merged[sku] = merged.get(sku, 0) + qty
    return list(merged.items())


class OrderBook:
    def __init__(self, inventory, journal):
        self.inventory = inventory
        self.journal = journal
        self.open = {}

    def place(self, order_id, lines):
        if order_id in self.open:
            raise DuplicateOrder(order_id)
        merged = merge_lines(lines)
        done = []
        try:
            for sku, qty in merged:
                self.inventory.hold(sku, qty)
                done.append((sku, qty))
        except Shortage:
            for sku, qty in done:
                self.inventory.unhold(sku, qty)
            return False
        self.open[order_id] = merged
        self.journal.record("place", order_id, merged)

    def cancel(self, order_id):
        lines = self._close(order_id)
        for sku, qty in lines:
            self.inventory.unhold(sku, qty)
        self.journal.record("cancel", order_id, lines)

    def fulfil(self, order_id):
        lines = self._close(order_id)
        for sku, qty in lines:
            self.inventory.ship(sku, qty)
        self.journal.record("fulfil", order_id, lines)

    def _close(self, order_id):
        try:
            return self.open.pop(order_id)
        except KeyError:
            raise UnknownOrder(order_id) from None
