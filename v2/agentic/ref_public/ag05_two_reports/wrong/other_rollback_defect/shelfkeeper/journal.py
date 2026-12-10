"""Record of the operations on the order book, with undo of the latest one."""


class NothingToUndo(Exception):
    """The journal is empty."""


class Journal:
    def __init__(self):
        self.entries = []

    def record(self, kind, order_id, lines):
        self.entries.append((kind, order_id, list(lines)))

    def undo_last(self, book):
        if not self.entries:
            raise NothingToUndo()
        kind, order_id, lines = self.entries.pop()
        inventory = book.inventory
        if kind == "place":
            for sku, qty in lines:
                inventory.unhold(sku, qty)
            del book.open[order_id]
        elif kind == "cancel":
            for sku, qty in lines:
                inventory.hold(sku, qty)
            book.open[order_id] = lines
        elif kind == "fulfil":
            for sku, qty in lines:
                inventory.restock(sku, qty)
                inventory.hold(sku, qty)
            book.open[order_id] = lines
        return kind, order_id
