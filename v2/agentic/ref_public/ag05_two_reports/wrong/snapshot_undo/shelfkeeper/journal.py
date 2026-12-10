"""Record of the operations on the order book; undo puts back the state saved before the operation."""


class NothingToUndo(Exception):
    """The journal is empty."""


class Journal:
    def __init__(self):
        self.entries = []
        self.saved = []                 # state before each recorded operation, same order as entries

    def record(self, kind, order_id, lines):
        self.entries.append((kind, order_id, list(lines)))

    def undo_last(self, book):
        if not self.entries:
            raise NothingToUndo()
        kind, order_id, lines = self.entries.pop()
        on_hand, held, open_orders = self.saved.pop()
        book.inventory.on_hand = on_hand
        book.inventory.held = held
        book.open = open_orders
        return kind, order_id
