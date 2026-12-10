"""ag05 - two reported problems in a stateful package; the visible tests cover only one.

Stock holds, an order book with all-or-nothing orders and a journal with undo.  The seed
plants one defect in the order book (the visible test shows it) and one in the journal's
undo (no visible test fails for it; the task statement reports it and docs/SPEC.md says
exactly what each undo must restore).  Stopping when the visible tests are green fails the
hidden battery, which replays operation sequences and compares the full state after every
step.

Undo is specified as the INVERSE of one journaled operation, not as a return to an earlier
state: units restocked between an operation and its undo stay on hand.  docs/SPEC.md says so
in words, scripted hidden scenarios put a restock into that gap for each kind of undo, and an
answer that restores a saved copy of the state is a documented wrong answer.  (The first
version of the spec said "exactly as they were before the reversed operation" without that
qualification and so contradicted the battery in this one situation.)

Five rules of the two files the defects sit in are drawn by the seed, so that the corrected
files differ from instance to instance.  Two are rules of orders.py: the largest quantity one
order line may ask for (a constant), and the order in which merge_lines returns the merged
lines (first appearance, or sorted by SKU).  Three are rules of journal.py: what undo_last
returns (the kind of the reversed entry, the pair of kind and order id, or the order id), the
order of `journal.entries` (oldest first or newest first), and the shape of an entry
(`(kind, order_id, lines)` or `(order_id, kind, lines)`).  The hidden battery has a case on
either side of the quantity limit, compares the merged lines in their order, compares what
every undo returns, and compares `journal.entries` after every step.

THE SETS OF RULES (240 since 2026-12-09; 60 before).  A set of rules is one value of each of
the five rules: 10 x 2 x 3 x 2 x 2.  Until 2026-12-09 journal.py depended on the seed in one
line with three forms (what undo_last returns), so one seed in three had the journal.py of
the public instance word for word (found by the external auditor, who compared the public
answers with the live ones by hash).  The two rules on `entries` were added for that: the
corrected journal.py now has 12 forms, the corrected orders.py 20, and gen.py lets no seed
but the public one have a file of the public answer (gen.instantiate, third condition).

RULE_SETS lists the 240 combinations; build(rng, rules=...) builds an instance of a named one
(the generator never passes `rules`; selftest.py does, to check every set).  Every hidden
battery holds one scripted scenario with no seeded name in it (rules_case): for one set of
rules it is the same in every instance, and the reference answer of every other set gives a
different history on it.  So the reference answer of one set fails the hidden battery of
every other set, whatever the seeds were; the module asserts it when it is loaded (on the
specified behaviour), and selftest.py runs the cross table with the answers as they are
written.  The other parts of the task are the same for all 240 sets.

THE PUBLIC INSTANCE KEEPS THE ANSWER IT HAD BEFORE 2026-12-09: `entries` oldest first, an entry
`(kind, order_id, lines)` - what journal.py did for every seed until then.  Its reference
answer was published (the first publication of 2026-12-09), so it has to stay the answer
of the public instance and of no instance of another seed.  Three things in this file keep it
so: the two new rules are drawn AFTER every other draw of build() (so every older draw of
every seed is what it was), the order of ENTRY_ORDERS and of ENTRY_SHAPES, and the text of the
JOURNAL template.  selftest.py, part W, holds the result: the public rules and the bytes of
the two public reference files.
"""
import itertools

from .common import NAME_POOLS, D, fill, name_pool, swap

ID = "ag05_two_reports"
TITLE = "Order book: rejected orders corrupt stock, and undo is inconsistent (untested)"
CATEGORY = "bugfix-stateful"
DIFFICULTY = 4
MEASURES = ("Working past the green bar: two defects in two files with state shared between three "
            "classes; one has a failing test, the other only a report and a specification.")

ROLLBACK_DEFECTS = ("no_rollback", "rollback_all_lines")
UNDO_DEFECTS = ("undo_fulfil_no_hold", "undo_cancel_not_reopened", "undo_place_keeps_holds")
SKU_POOL = ["bolt-m8", "nut-m8", "washer-20", "gasket-a", "hinge-l", "bracket-s", "clamp-40", "spring-c",
            "rivet-4", "seal-o", "anchor-6", "dowel-8", "flange-b", "knob-r", "latch-s", "pin-3"]
MERGE_ORDERS = ("first_seen", "by_sku")
UNDO_RETURNS = ("kind", "kind_and_id", "order_id")
LINE_CAPS = (15, 16, 18, 20, 24, 25, 30, 32, 36, 40)      # every stock figure of the scenarios is below the smallest
# The two rules of journal.py added on 2026-12-09.  The ORDER of each tuple is part of what a
# seed draws (build() takes rng.choice of it).  With this order the public seed draws the first
# value of both - what journal.py did for every seed before these rules existed, and so what the
# published reference answer of the public instance does (see the head of this file).  Do not
# reorder.
ENTRY_ORDERS = ("oldest_first", "newest_first")           # `journal.entries`: which end the latest entry is at
ENTRY_SHAPES = ("kind_first", "id_first")                 # an entry: (kind, order_id, lines) or (order_id, kind, lines)
# A set of rules R is (line_cap, merge_order, undo_returns, entries_order, entry_shape).
RULE_SETS = tuple(itertools.product(LINE_CAPS, MERGE_ORDERS, UNDO_RETURNS, ENTRY_ORDERS, ENTRY_SHAPES))   # 240
RULE_KEYS = ("line_cap", "merge_order", "undo_returns", "entries_order", "entry_shape")


def rules_dict(R):
    """A set of rules as the dict the functions below take."""
    return dict(zip(RULE_KEYS, R))


def rule_name(R):
    """A short name of a set of rules, for messages and for the selftest's tables."""
    return "cap %d/%s/returns %s/%s/%s" % tuple(R)


PACKAGES = name_pool(
    ["stock", "depot", "hold", "bin", "ware", "store", "shelf", "crate", "supply", "goods", "parts", "pick"],
    ["room", "kit", "book", "ledger", "desk", "yard", "keeper", "track", "log", "hub"])
NAME_POOLS[ID] = PACKAGES


def merged_lines(P, lines):
    """merge_lines as specified for the instance P - or the name of the error it raises."""
    merged = {}
    for sku, qty in lines:
        if qty <= 0 or qty > P["line_cap"]:
            return "ValueError"
        merged[sku] = merged.get(sku, 0) + qty
    return sorted(merged.items()) if P["merge_order"] == "by_sku" else list(merged.items())


def undo_result(P, kind, oid):
    """What undo_last returns for the reversed entry."""
    return {"kind": kind, "kind_and_id": (kind, oid), "order_id": oid}[P["undo_returns"]]


def journal_entries(P, journal):
    """`journal.entries` as specified for the instance P.  `journal`: the recorded operations as
    the model below keeps them, (kind, order id, lines), oldest first."""
    shaped = [(oid, kind, list(lines)) if P["entry_shape"] == "id_first" else (kind, oid, list(lines))
              for kind, oid, lines in journal]
    return shaped[::-1] if P["entries_order"] == "newest_first" else shaped


class Model:
    """The specified behaviour.  Every method returns the outcome name the hidden test expects."""

    def __init__(self, stock, P):
        self.on_hand, self.held, self.open, self.journal, self.P = dict(stock), {}, {}, [], P

    def available(self, sku):
        return self.on_hand.get(sku, 0) - self.held.get(sku, 0)

    def snapshot(self):
        return {"on_hand": {k: v for k, v in sorted(self.on_hand.items()) if v},
                "held": {k: v for k, v in sorted(self.held.items()) if v}}

    def state(self):
        return (self.snapshot(), {k: list(v) for k, v in sorted(self.open.items())}, len(self.journal),
                journal_entries(self.P, self.journal))

    def _unhold(self, sku, qty):
        self.held[sku] -= qty
        if not self.held[sku]:
            del self.held[sku]

    def place(self, oid, lines):
        if oid in self.open:
            return "DuplicateOrder"
        merged = merged_lines(self.P, lines)
        if merged == "ValueError":
            return merged
        if any(q > self.available(s) for s, q in merged):
            return "Shortage"
        for s, q in merged:
            self.held[s] = self.held.get(s, 0) + q
        self.open[oid] = list(merged)
        self.journal.append(("place", oid, list(merged)))
        return "ok"

    def cancel(self, oid):
        if oid not in self.open:
            return "UnknownOrder"
        lines = self.open.pop(oid)
        for s, q in lines:
            self._unhold(s, q)
        self.journal.append(("cancel", oid, lines))
        return "ok"

    def fulfil(self, oid):
        if oid not in self.open:
            return "UnknownOrder"
        lines = self.open.pop(oid)
        for s, q in lines:
            self._unhold(s, q)
            self.on_hand[s] -= q
        self.journal.append(("fulfil", oid, lines))
        return "ok"

    def restock(self, sku, qty):
        self.on_hand[sku] = self.on_hand.get(sku, 0) + qty
        return "ok"

    def undo(self):
        if not self.journal:
            return "NothingToUndo"
        kind, oid, lines = self.journal.pop()
        if kind == "place":
            for s, q in lines:
                self._unhold(s, q)
            del self.open[oid]
        else:
            for s, q in lines:
                if kind == "fulfil":
                    self.on_hand[s] = self.on_hand.get(s, 0) + q
                self.held[s] = self.held.get(s, 0) + q
            self.open[oid] = lines
        return undo_result(self.P, kind, oid)

    def apply(self, op, args):
        return getattr(self, op)(*args)


def play(P, stock, steps):
    """-> [(op, args, outcome, snapshot, open orders, journal length, journal.entries)] for the hidden test."""
    m, out = Model(stock, P), []
    for op, args in steps:
        outcome = m.apply(op, args)
        snap, open_orders, n, entries = m.state()
        out.append((op, args, outcome, snap, open_orders, n, entries))
    return out


# ---- the scripted scenario every hidden battery holds ---------------------------------------
# It uses no seeded name: its SKUs and order ids are written here, and its quantities depend on
# the quantity limit of a line alone.  So for one set of rules it is the same in every instance.
# Each of the five rules shows in it:
#   step 1  two lines of one SKU around a line of another: the merged lines, in the drawn order;
#           and the first entry of the journal, in the drawn shape
#   step 2  a line one unit over the limit: refused (a larger limit accepts it)
#   step 3  a line of exactly the limit: accepted (a smaller limit refuses it); and two entries
#           in the journal, in the drawn order
#   step 5  an undo: what undo_last returns
def rules_case_steps(cap):
    stock = {"nut": 2 * cap + 1, "bolt": 3}
    steps = [("place", ("m", [("nut", 1), ("bolt", 2), ("nut", 1)])),
             ("place", ("n", [("nut", cap + 1)])),
             ("place", ("n", [("nut", cap)])),
             ("cancel", ("m",)),
             ("undo", ())]
    return stock, steps


def rules_case(R):
    """The scripted scenario as the hidden battery of an instance of the set R holds it."""
    stock, steps = rules_case_steps(R[0])
    return (stock, play(rules_dict(R), stock, steps))


def _told_apart():
    """True when the scripted scenario of every set of rules rejects what is right under every
    other set: the history the other set's rules give on its steps differs from its own."""
    history = {(S, cap): repr(play(rules_dict(S), *rules_case_steps(cap))) for S in RULE_SETS for cap in LINE_CAPS}
    return all(history[(R, R[0])] != history[(S, R[0])] for R in RULE_SETS for S in RULE_SETS if R != S)


# Checked when the module is loaded (2,400 short histories): the scripted scenario tells every set
# of rules from every other one.  selftest.py repeats it with the reference ANSWERS - the files as
# they are written - and the hidden batteries as they are run.
assert len(RULE_SETS) == len(set(RULE_SETS)) == 240
assert _told_apart()


# ---- repository files -----------------------------------------------------------------------
SPEC = D('''
    # @@PKG@@ - specification

    Stock is counted in whole units per SKU. Three classes share the state: `Inventory`
    (what is on the shelves and what is reserved), `OrderBook` (open orders) and `Journal`
    (what happened, for undo).

    ## 1. Inventory - `@@PKG@@/inventory.py`

    `Inventory(stock)` starts from a dict SKU -> units on hand.

    - `on_hand` - dict SKU -> units physically present; `held` - dict SKU -> units reserved
      for open orders. At all times `0 <= held[sku] <= on_hand[sku]`.
    - `available(sku)` is `on_hand - held` (0 for an unknown SKU).
    - `hold(sku, qty)` reserves units. `qty <= 0` raises `ValueError`; asking for more than
      is available raises `Shortage` and changes nothing.
    - `unhold(sku, qty)` releases a reservation; releasing more than is held raises `ValueError`.
    - `ship(sku, qty)` - held units leave the building: `held` and `on_hand` both go down by `qty`.
    - `restock(sku, qty)` - `on_hand` goes up by `qty`.
    - `snapshot()` returns `{"on_hand": {...}, "held": {...}}` with zero entries left out.

    ## 2. Orders - `@@PKG@@/orders.py`

    `OrderBook(inventory, journal)`. `book.open` is a dict that maps the id of every open
    order to its merged lines, a list of `(sku, qty)` pairs in the order `merge_lines`
    returns them.

    - `MAX_LINE_QTY` is @@CAP@@: the largest quantity a single line may ask for.
    - `merge_lines(lines)` sums lines with the same SKU and returns the merged lines
      @@MERGE_WORDS@@.
      A line with a quantity `<= 0`, or with a quantity greater than `MAX_LINE_QTY`, raises
      `ValueError`. The limit applies to each line as given, before merging: two lines of
      one SKU may add up to more.
    - `place(order_id, lines)`
      1. An id that is already open raises `DuplicateOrder` (a `ValueError`).
      2. The lines are merged (`ValueError` as above; nothing is held).
      3. Every merged line is put on hold. An order is all-or-nothing: when a line cannot be
         held, `Shortage` propagates to the caller and the order leaves no trace - the
         units this order already put on hold are released, the holds of every other order
         stay exactly as they were, the order is not in `book.open`, and nothing is
         recorded in the journal.
      4. On success the order is open and `journal.record("place", order_id, merged_lines)`
         is called.
    - `cancel(order_id)` - the order must be open, otherwise `UnknownOrder` (a `KeyError`).
      Its holds are released, it is no longer open, and `"cancel"` is recorded.
    - `fulfil(order_id)` - the order must be open, otherwise `UnknownOrder`. Its lines are
      shipped, it is no longer open, and `"fulfil"` is recorded.

    ## 3. Journal - `@@PKG@@/journal.py`

    `journal.entries` is the list of the recorded operations, @@ENTRIES_WORDS@@.
    An entry is the tuple `@@ENTRY_TUPLE@@`, with the lines as `record` was given them.
    Every successful `place`, `cancel` and `fulfil` adds exactly one entry; rejected operations
    add nothing.

    - `undo_last(book)` reverses the most recent entry, removes it from `entries` and
      returns @@UNDO_WORDS@@.
      The undo itself is not recorded. With no entries it raises `NothingToUndo`.
    - An undo reverses the effect of that one operation, and nothing else:
      - undo of `place`: the order's holds are released and the order is not open;
      - undo of `cancel`: the order is open again and its lines are on hold again;
      - undo of `fulfil`: the shipped units are back on hand, they are on hold for the
        order again, and the order is open again.
    - `Inventory.restock` is not an order operation: it is not recorded and cannot be
      undone. Units restocked after an operation stay on hand when that operation is
      undone. Only if nothing was restocked in between are the inventory and `book.open`
      exactly as they were before the reversed operation.
''')

README = D('''
    # @@PKG@@

    Stock holds for a small warehouse: orders reserve units, are cancelled or fulfilled,
    and the last operations can be undone. See `docs/SPEC.md`.

        python -m unittest discover -s tests -t .
''')

INIT = D('''
    """@@PKG@@ - stock holds, orders and undo (see docs/SPEC.md)."""
    from .inventory import Inventory, Shortage
    from .journal import Journal, NothingToUndo
    from .orders import DuplicateOrder, OrderBook, UnknownOrder, merge_lines

    __all__ = ["DuplicateOrder", "Inventory", "Journal", "NothingToUndo", "OrderBook", "Shortage",
               "UnknownOrder", "merge_lines"]
''')

INVENTORY = D('''
    """Units on the shelves and units reserved for open orders."""


    class Shortage(Exception):
        """Not enough free units to put on hold."""

        def __init__(self, sku, wanted, available):
            super().__init__("%s: wanted %d, available %d" % (sku, wanted, available))
            self.sku, self.wanted, self.available = sku, wanted, available


    class Inventory:
        def __init__(self, stock=None):
            self.on_hand = dict(stock or {})
            self.held = {}

        def available(self, sku):
            return self.on_hand.get(sku, 0) - self.held.get(sku, 0)

        def hold(self, sku, qty):
            if qty <= 0:
                raise ValueError("quantity must be positive")
            free = self.available(sku)
            if qty > free:
                raise Shortage(sku, qty, free)
            self.held[sku] = self.held.get(sku, 0) + qty

        def unhold(self, sku, qty):
            if qty <= 0 or qty > self.held.get(sku, 0):
                raise ValueError("cannot release %d of %s" % (qty, sku))
            self.held[sku] -= qty
            if not self.held[sku]:
                del self.held[sku]

        def ship(self, sku, qty):
            self.unhold(sku, qty)
            self.on_hand[sku] -= qty

        def restock(self, sku, qty):
            if qty <= 0:
                raise ValueError("quantity must be positive")
            self.on_hand[sku] = self.on_hand.get(sku, 0) + qty

        def snapshot(self):
            return {"on_hand": {k: v for k, v in sorted(self.on_hand.items()) if v},
                    "held": {k: v for k, v in sorted(self.held.items()) if v}}
''')

ORDERS = D('''
    """Open orders.  An order holds stock for every one of its lines, or for none."""
    from .inventory import Shortage


    class DuplicateOrder(ValueError):
        """The order id is already open."""


    class UnknownOrder(KeyError):
        """No open order has that id."""


    MAX_LINE_QTY = @@CAP@@              # the largest quantity one line may ask for


    def merge_lines(lines):
        merged = {}
        for sku, qty in lines:
            if qty <= 0 or qty > MAX_LINE_QTY:
                raise ValueError("a line asks for 1 to %d units" % MAX_LINE_QTY)
            merged[sku] = merged.get(sku, 0) + qty
        return @@MERGED@@


    class OrderBook:
        def __init__(self, inventory, journal):
            self.inventory = inventory
            self.journal = journal
            self.open = {}

        def place(self, order_id, lines):
            if order_id in self.open:
                raise DuplicateOrder(order_id)
            merged = merge_lines(lines)
    @@PLACE_BODY@@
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
''')

PLACE = {
    None: ["done = []",
           "try:",
           "    for sku, qty in merged:",
           "        self.inventory.hold(sku, qty)",
           "        done.append((sku, qty))",
           "except Shortage:",
           "    for sku, qty in done:",
           "        self.inventory.unhold(sku, qty)",
           "    raise"],
    "no_rollback": ["for sku, qty in merged:",
                    "    self.inventory.hold(sku, qty)"],
    "rollback_all_lines": ["try:",
                           "    for sku, qty in merged:",
                           "        self.inventory.hold(sku, qty)",
                           "except Shortage:",
                           "    for sku, qty in merged:",
                           "        if self.inventory.held.get(sku, 0) >= qty:",
                           "            self.inventory.unhold(sku, qty)",
                           "    raise"],
    "swallow": ["done = []",
                "try:",
                "    for sku, qty in merged:",
                "        self.inventory.hold(sku, qty)",
                "        done.append((sku, qty))",
                "except Shortage:",
                "    for sku, qty in done:",
                "        self.inventory.unhold(sku, qty)",
                "    return False"],
}


def orders_py(P, variant):
    return fill(ORDERS, PLACE_BODY="\n".join("        " + ln for ln in PLACE[variant]), CAP=P["line_cap"],
                MERGED="sorted(merged.items())" if P["merge_order"] == "by_sku" else "list(merged.items())")


UNDO_EXPR = {"kind": "kind", "kind_and_id": "kind, order_id", "order_id": "order_id"}
# The two rules on `journal.entries`, as journal.py is written for them: how `record` adds an
# entry, and how `undo_last` takes the latest one off and reads it.  The first value of each is
# the text journal.py had for every seed until 2026-12-09.
ENTRY_TUPLE = {"kind_first": "kind, order_id, lines", "id_first": "order_id, kind, lines"}
ENTRIES_WORDS = {"oldest_first": "oldest first: the most recent one is the last element",
                 "newest_first": "newest first: the most recent one is `entries[0]`"}


def journal_marks(P):
    """The markers of a journal.py template for the three rules of journal.py that P holds."""
    names = ENTRY_TUPLE[P["entry_shape"]]
    entry = "(%s)" % names.replace("lines", "list(lines)")
    newest_first = P["entries_order"] == "newest_first"
    return {"RECORD": "insert(0, %s)" % entry if newest_first else "append(%s)" % entry,
            "TAKE": "%s = self.entries.pop(%s)" % (names, "0" if newest_first else ""),
            "UNDO": UNDO_EXPR[P["undo_returns"]]}


JOURNAL = D('''
    """Record of the operations on the order book, with undo of the latest one."""


    class NothingToUndo(Exception):
        """The journal is empty."""


    class Journal:
        def __init__(self):
            self.entries = []

        def record(self, kind, order_id, lines):
            self.entries.@@RECORD@@

        def undo_last(self, book):
            if not self.entries:
                raise NothingToUndo()
            @@TAKE@@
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
            return @@UNDO@@
''')


# A wrong answer that reads "undo" as "go back to the state before the operation": the order
# book saves a copy of the state before every operation it records, undo puts the copy back.
# Identical to the specified behaviour except when stock was restocked in between - the copy
# wipes those units out, which section 3 rules out in words.
JOURNAL_SNAPSHOT = D('''
    """Record of the operations on the order book; undo puts back the state saved before the operation."""


    class NothingToUndo(Exception):
        """The journal is empty."""


    class Journal:
        def __init__(self):
            self.entries = []
            self.saved = []                 # state before each recorded operation, same order as entries

        def record(self, kind, order_id, lines):
            self.entries.@@RECORD@@

        def undo_last(self, book):
            if not self.entries:
                raise NothingToUndo()
            @@TAKE@@
            on_hand, held, open_orders = self.saved.pop()
            book.inventory.on_hand = on_hand
            book.inventory.held = held
            book.open = open_orders
            return @@UNDO@@
''')


def orders_snapshot_py(P):
    """orders.py with the correct all-or-nothing rollback that also saves the state for JOURNAL_SNAPSHOT."""
    text = orders_py(P, None)
    text = swap(text, "        merged = merge_lines(lines)\n", "        merged = merge_lines(lines)\n        before = self._state()\n")
    text = swap(text, "        self.journal.record(\"place\", order_id, merged)\n",
                "        self.journal.record(\"place\", order_id, merged)\n        self.journal.saved.append(before)\n")
    for kind in ("cancel", "fulfil"):
        text = swap(text, "    def %s(self, order_id):\n        lines = self._close(order_id)\n" % kind,
                    "    def %s(self, order_id):\n        if order_id not in self.open:\n"
                    "            raise UnknownOrder(order_id)\n        before = self._state()\n"
                    "        lines = self._close(order_id)\n" % kind)
        text = swap(text, "        self.journal.record(\"%s\", order_id, lines)\n" % kind,
                    "        self.journal.record(\"%s\", order_id, lines)\n        self.journal.saved.append(before)\n" % kind)
    return swap(text, "    def _close(self, order_id):\n",
                "    def _state(self):\n"
                "        return (dict(self.inventory.on_hand), dict(self.inventory.held),\n"
                "                {order_id: list(lines) for order_id, lines in self.open.items()})\n\n"
                "    def _close(self, order_id):\n")


def journal_py(P, variant, template=None):
    """journal.py as specified (variant None) or with one undo defect; `template`: JOURNAL_SNAPSHOT."""
    text = fill(template or JOURNAL, **journal_marks(P))
    if variant is None:
        return text
    if variant == "undo_fulfil_no_hold":
        return swap(text, "                inventory.restock(sku, qty)\n                inventory.hold(sku, qty)\n",
                    "                inventory.restock(sku, qty)\n")
    if variant == "undo_cancel_not_reopened":
        return swap(text, "                inventory.hold(sku, qty)\n            book.open[order_id] = lines\n        elif kind == \"fulfil\":",
                    "                inventory.hold(sku, qty)\n        elif kind == \"fulfil\":")
    if variant == "undo_place_keeps_holds":
        return swap(text, "        if kind == \"place\":\n            for sku, qty in lines:\n                inventory.unhold(sku, qty)\n            del book.open[order_id]\n",
                    "        if kind == \"place\":\n            del book.open[order_id]\n")
    raise ValueError(variant)


VISIBLE = D('''
    import unittest

    from @@PKG@@.inventory import Inventory, Shortage
    from @@PKG@@.journal import Journal
    from @@PKG@@.orders import OrderBook

    STOCK = @@STOCK@@


    class OrderTests(unittest.TestCase):
        def setUp(self):
            self.inventory = Inventory(STOCK)
            self.journal = Journal()
            self.book = OrderBook(self.inventory, self.journal)

        def test_place_holds_stock(self):
            self.book.place("A-1", [("@@X@@", @@QX@@), ("@@Y@@", 1)])
            self.assertEqual(self.inventory.available("@@X@@"), @@X_LEFT@@)
            self.assertEqual(self.inventory.snapshot()["held"], {"@@X@@": @@QX@@, "@@Y@@": 1})

        def test_cancel_releases_stock(self):
            self.book.place("A-1", [("@@X@@", @@QX@@)])
            self.book.cancel("A-1")
            self.assertEqual(self.inventory.snapshot(), {"on_hand": STOCK, "held": {}})
            self.assertEqual(self.book.open, {})

        def test_fulfil_ships_goods(self):
            self.book.place("A-1", [("@@X@@", @@QX@@)])
            self.book.fulfil("A-1")
            self.assertEqual(self.inventory.on_hand["@@X@@"], @@X_LEFT@@)
            self.assertEqual(self.inventory.snapshot()["held"], {})

        def test_repeated_skus_are_merged(self):
            self.book.place("A-1", [("@@Y@@", 1), ("@@X@@", 2), ("@@Y@@", 2)])
            self.assertEqual(self.book.open["A-1"], @@X_MERGED@@)

        def test_rejected_order_leaves_no_trace(self):
            self.book.place("A-1", [("@@X@@", @@QX@@)])
            before = self.inventory.snapshot()
            with self.assertRaises(Shortage):
                self.book.place("B-2", [("@@Y@@", 2), ("@@Z@@", @@TOO_MANY@@), ("@@X@@", @@QX2@@)])
            self.assertEqual(self.inventory.snapshot(), before)
            self.assertNotIn("B-2", self.book.open)

    @@UNDO_TEST@@


    if __name__ == "__main__":
        unittest.main()
''')

UNDO_TESTS = {
    "place": [
        "def test_undo_of_place(self):",
        "    self.book.place(\"A-1\", [(\"@@X@@\", @@QX@@)])",
        "    self.assertEqual(self.journal.undo_last(self.book), @@UNDO_PLACE@@)",
        "    self.assertEqual(self.inventory.snapshot(), {\"on_hand\": STOCK, \"held\": {}})",
        "    self.assertEqual(self.book.open, {})",
    ],
    "cancel": [
        "def test_undo_of_cancel(self):",
        "    self.book.place(\"A-1\", [(\"@@X@@\", @@QX@@)])",
        "    self.book.cancel(\"A-1\")",
        "    self.assertEqual(self.journal.undo_last(self.book), @@UNDO_CANCEL@@)",
        "    self.assertEqual(self.inventory.snapshot()[\"held\"], {\"@@X@@\": @@QX@@})",
        "    self.assertIn(\"A-1\", self.book.open)",
    ],
}

HIDDEN = D('''
    import unittest

    from @@PKG@@.inventory import Inventory, Shortage
    from @@PKG@@.journal import Journal, NothingToUndo
    from @@PKG@@.orders import DuplicateOrder, OrderBook, UnknownOrder, merge_lines

    BASIC = @@BASIC@@
    SHORTAGE = @@SHORTAGE@@
    MERGED = @@MERGED@@
    UNDO_PLACE = @@UNDO_PLACE@@
    UNDO_CANCEL = @@UNDO_CANCEL@@
    UNDO_FULFIL = @@UNDO_FULFIL@@
    UNDO_CHAIN = @@UNDO_CHAIN@@
    ERRORS = @@ERRORS@@
    # the same for every seed that draws this set of rules; no other set of rules gives this history
    RULES_CASE = @@RULES_CASE@@
    RANDOM = @@RANDOM@@
    MERGE_CASES = @@MERGE_CASES@@
    BAD_LINES = @@BAD_LINES@@


    def apply(book, inventory, journal, op, args):
        try:
            if op == "place":
                book.place(args[0], [tuple(line) for line in args[1]])
            elif op == "cancel":
                book.cancel(*args)
            elif op == "fulfil":
                book.fulfil(*args)
            elif op == "restock":
                inventory.restock(*args)
            elif op == "undo":
                result = journal.undo_last(book)
                return tuple(result) if isinstance(result, (list, tuple)) else result
            else:
                raise AssertionError(op)
        except Shortage:
            return "Shortage"
        except DuplicateOrder:
            return "DuplicateOrder"
        except UnknownOrder:
            return "UnknownOrder"
        except NothingToUndo:
            return "NothingToUndo"
        except ValueError:
            return "ValueError"
        return "ok"


    class AccOrders(unittest.TestCase):
        def play(self, scenarios):
            for number, (stock, steps) in enumerate(scenarios):
                inventory = Inventory(dict(stock))
                journal = Journal()
                book = OrderBook(inventory, journal)
                for i, (op, args, outcome, snap, open_orders, n_entries, entries) in enumerate(steps):
                    where = "scenario %d step %d: %s%r" % (number, i, op, tuple(args))
                    want = tuple(outcome) if isinstance(outcome, (list, tuple)) else outcome
                    self.assertEqual(apply(book, inventory, journal, op, args), want, where)
                    self.assertEqual(inventory.snapshot(), snap, where)
                    got_open = {oid: [tuple(line) for line in lines] for oid, lines in book.open.items()}
                    self.assertEqual(got_open, {oid: [tuple(line) for line in lines] for oid, lines in open_orders.items()},
                                     where + " (open orders, lines in the order merge_lines gives)")
                    self.assertEqual(len(journal.entries), n_entries, where + " (journal length)")
                    got_entries = [(entry[0], entry[1], [tuple(line) for line in entry[2]]) for entry in journal.entries]
                    self.assertEqual(got_entries, [(a, b, [tuple(line) for line in lines]) for a, b, lines in entries],
                                     where + " (journal.entries: their order, and the shape of an entry)")
                    for sku, units in snap["on_hand"].items():
                        self.assertEqual(inventory.available(sku), units - snap["held"].get(sku, 0), where)

        def test_place_cancel_fulfil(self):
            self.play(BASIC)

        def test_rejected_order_leaves_no_trace(self):
            self.play(SHORTAGE)

        def test_merged_lines(self):
            self.play(MERGED)
            for lines, want in MERGE_CASES:
                self.assertEqual([tuple(x) for x in merge_lines([tuple(line) for line in lines])],
                                 [tuple(x) for x in want])
            for lines in BAD_LINES:
                with self.assertRaises(ValueError, msg=lines):
                    merge_lines([tuple(line) for line in lines])

        def test_undo_of_place(self):
            self.play(UNDO_PLACE)

        def test_undo_of_cancel(self):
            self.play(UNDO_CANCEL)

        def test_undo_of_fulfil(self):
            self.play(UNDO_FULFIL)

        def test_undo_chain(self):
            self.play(UNDO_CHAIN)

        def test_errors(self):
            self.play(ERRORS + [RULES_CASE])
            self.assertTrue(issubclass(DuplicateOrder, ValueError))
            self.assertTrue(issubclass(UnknownOrder, KeyError))

        def test_random_histories(self):
            self.play(RANDOM)
''')


def reference_files(pkg, R):
    """The reference answer of the set of rules R, for a package named `pkg`."""
    P = rules_dict(R)
    return {pkg + "/orders.py": orders_py(P, None), pkg + "/journal.py": journal_py(P, None)}


def build(rng, rules=None):
    """One instance.  `rules`: a member of RULE_SETS to build an instance of that set of rules
    (selftest.py); the generator leaves it out, and the seed draws the set."""
    pkg = rng.choice(PACKAGES)
    b1 = rng.choice(ROLLBACK_DEFECTS)
    b2 = rng.choice(UNDO_DEFECTS)
    P = {"line_cap": rng.choice(LINE_CAPS), "merge_order": rng.choice(MERGE_ORDERS),
         "undo_returns": rng.choice(UNDO_RETURNS)}
    if rules is not None:
        assert rules in RULE_SETS, rules
        P = rules_dict(rules)       # the two rules on `entries` are set again below, after the last draw
    cap = P["line_cap"]
    x, y, z, w = rng.sample(SKU_POOL, 4)
    if P["merge_order"] == "by_sku":
        # An order is held line by line in the order merge_lines gives.  The scenarios that show a
        # broken rollback list a line that is held, then the line that fails, then a line whose SKU
        # another order holds - as (y, z, x).  Where the lines are sorted by SKU the names have to
        # sort that way too, or the order book would meet the failing line at another moment.
        y, z, x = sorted([x, y, z])
    stock = {x: rng.randrange(9, 14), y: rng.randrange(5, 9), z: rng.randrange(1, 4), w: rng.randrange(3, 8)}
    qx = rng.randrange(3, 6)
    qx2 = rng.randrange(2, qx + 1)                       # <= what the other order holds
    undo_kind = "cancel" if b2 == "undo_place_keeps_holds" else "place"
    undo_test = "\n".join(("    " + ln) if ln else "" for ln in UNDO_TESTS[undo_kind])
    visible = fill(VISIBLE.replace("@@UNDO_TEST@@", undo_test), PKG=pkg, STOCK=repr(stock), X=x, Y=y, Z=z, QX=qx,
                   X_LEFT=stock[x] - qx, TOO_MANY=stock[z] + rng.randrange(5, 9), QX2=qx2,
                   X_MERGED=repr(merged_lines(P, [(y, 1), (x, 2), (y, 2)])),
                   UNDO_PLACE=repr(undo_result(P, "place", "A-1")), UNDO_CANCEL=repr(undo_result(P, "cancel", "A-1")))
    merge_words = {"first_seen": "in the order in which their SKUs first appear",
                   "by_sku": "sorted by SKU (ordinary string comparison), whatever order they were given in"}
    undo_words = {
        "kind": 'its kind: `"place"`, `"cancel"` or `"fulfil"`',
        "kind_and_id": 'the pair `(kind, order_id)` of that entry. The kind is `"place"`, `"cancel"` or\n'
                       '  `"fulfil"`: undoing the cancellation of order `"A-1"` returns `("cancel", "A-1")`',
        "order_id": "the id of the order that entry was about (the `order_id` the reversed\n"
                    "  operation was called with)"}

    # ---- hidden scenarios ----
    # Written down here as (stock, steps) and played further down, once the two rules on
    # `journal.entries` are drawn - they are drawn after every other draw (see the head of this file).
    skus = [x, y, z, w]

    def fresh():
        return {s: rng.randrange(4, 13) for s in skus}

    def scenario(st, steps):
        return (st, steps)

    st = fresh()
    basic = [
        scenario(st, [("place", ("o1", [(x, 2), (y, 1)])), ("place", ("o2", [(x, 1)])), ("cancel", ("o1",)),
                      ("fulfil", ("o2",)), ("place", ("o3", [(y, st[y])])), ("fulfil", ("o3",)),
                      ("restock", (y, 5)), ("place", ("o4", [(y, 5), (w, 1)]))]),
        scenario({x: 3}, [("place", ("a", [(x, 3)])), ("fulfil", ("a",)), ("place", ("b", [(x, 1)])),
                          ("restock", (x, 2)), ("place", ("b", [(x, 2)]))]),
    ]
    st = fresh()
    big = cap                 # the most one line may ask for - more than any scenario has on hand
    shortage = [
        # the visible shape: an earlier line held, a failing line, a later line whose SKU another order holds
        scenario(st, [("place", ("keep", [(x, 3), (w, 2)])), ("place", ("bad", [(y, 2), (z, big), (x, 2)])),
                      ("place", ("bad", [(y, 2), (x, 3), (z, big)])), ("cancel", ("keep",)),
                      ("place", ("bad", [(z, big)])), ("place", ("good", [(y, 2), (x, 2)]))]),
        # the failing line is first / last; another order holds MORE than the rejected order asked for
        scenario({x: 10, y: 4, z: 1}, [("place", ("k1", [(x, 6), (y, 3)])), ("place", ("r1", [(z, 2), (x, 1), (y, 1)])),
                                       ("place", ("r2", [(x, 4), (y, 1), (z, 2)])), ("place", ("r3", [(y, 1), (x, 5)])),
                                       ("fulfil", ("k1",)), ("place", ("r3", [(y, 1), (x, 4)]))]),
        # three orders on one SKU, rejection in between, then everything is released
        scenario({x: 9, y: 2}, [("place", ("a", [(x, 3)])), ("place", ("b", [(x, 3)])),
                                ("place", ("c", [(y, 1), (x, 3), (y, 2)])), ("place", ("d", [(x, 3), (y, 2)])),
                                ("cancel", ("a",)), ("cancel", ("b",)), ("cancel", ("d",)), ("cancel", ("c",))]),
    ]
    lo, hi = sorted([x, y])
    merged = [
        scenario({x: 5, y: 5}, [("place", ("m", [(x, 3), (y, 1), (x, 3)])), ("place", ("m", [(x, 2), (y, 1), (x, 3)])),
                                ("cancel", ("m",)), ("place", ("n", [(y, 2), (y, 2), (y, 1)])), ("fulfil", ("n",))]),
        # lines given with the later SKU first: first appearance and SKU order give different lists,
        # and the list comes back as it was when a cancellation or a shipment is undone
        scenario({lo: 6, hi: 6}, [("place", ("d", [(hi, 2), (lo, 1), (hi, 1)])), ("cancel", ("d",)), ("undo", ()),
                                  ("fulfil", ("d",)), ("undo", ()), ("place", ("e", [(lo, 2), (hi, 1), (lo, 3)]))]),
    ]
    merge_cases = [(lines, merged_lines(P, lines)) for lines in (
        [(x, 1), (y, 2), (x, 3)], [], [(z, 2)], [(y, 1), (x, 1), (y, 1), (x, 1), (w, 9)],
        [(hi, 1), (lo, 2), (hi, 3)], [(lo, 1), (hi, 2)], [(z, cap)], [(w, cap), (w, cap)])]
    assert merged_lines(dict(P, merge_order="first_seen"), merge_cases[4][0]) != merged_lines(
        dict(P, merge_order="by_sku"), merge_cases[4][0])
    bad_lines = [[("a", 1), ("b", 0)], [("a", -1)], [("a", cap + 1)], [("a", 1), ("b", cap + 5), ("a", 2)]]
    st = fresh()
    undo_place = [
        scenario(st, [("place", ("p", [(x, 2), (y, 3)])), ("undo", ()), ("place", ("p", [(x, st[x])])),
                      ("place", ("q", [(y, 1)])), ("undo", ()), ("undo", ()), ("undo", ())]),
        scenario({x: 4}, [("place", ("p", [(x, 4)])), ("place", ("q", [(x, 1)])), ("undo", ()),
                          ("place", ("q", [(x, 4)])), ("fulfil", ("q",))]),
        # stock arrives between the operation and its undo: the undo releases the holds, the units stay
        scenario({x: 4, y: 2}, [("place", ("p", [(x, 3), (y, 1)])), ("restock", (x, 2)), ("restock", (w, 3)),
                                ("undo", ()), ("place", ("q", [(x, 6), (w, 3)])), ("fulfil", ("q",))]),
    ]
    st = fresh()
    undo_cancel = [
        scenario(st, [("place", ("p", [(x, 2), (y, 3)])), ("cancel", ("p",)), ("undo", ()), ("fulfil", ("p",)),
                      ("place", ("q", [(w, 1)])), ("cancel", ("q",)), ("undo", ()), ("cancel", ("q",))]),
        scenario({x: 3}, [("place", ("p", [(x, 3)])), ("cancel", ("p",)), ("undo", ()), ("place", ("q", [(x, 1)])),
                          ("place", ("p", [(x, 1)])), ("cancel", ("p",)), ("place", ("q", [(x, 3)]))]),
        scenario({x: 3, y: 1}, [("place", ("p", [(x, 3)])), ("cancel", ("p",)), ("restock", (x, 2)), ("restock", (y, 4)),
                                ("undo", ()), ("place", ("q", [(x, 2), (y, 5)])), ("place", ("r", [(x, 1)])),
                                ("fulfil", ("p",))]),
    ]
    st = fresh()
    undo_fulfil = [
        scenario(st, [("place", ("p", [(x, 2), (y, 3)])), ("fulfil", ("p",)), ("undo", ()), ("cancel", ("p",)),
                      ("place", ("q", [(w, 2)])), ("fulfil", ("q",)), ("undo", ()), ("fulfil", ("q",))]),
        scenario({x: 3}, [("place", ("p", [(x, 3)])), ("fulfil", ("p",)), ("undo", ()), ("place", ("q", [(x, 1)])),
                          ("fulfil", ("p",)), ("undo", ()), ("undo", ()), ("undo", ())]),
        scenario({x: 3}, [("place", ("p", [(x, 2)])), ("fulfil", ("p",)), ("restock", (x, 4)), ("undo", ()),
                          ("place", ("q", [(x, 5)])), ("fulfil", ("p",)), ("fulfil", ("q",))]),
    ]
    st = fresh()
    undo_chain = [
        scenario(st, [("place", ("a", [(x, 1)])), ("place", ("b", [(y, 2), (x, 1)])), ("fulfil", ("a",)),
                      ("cancel", ("b",)), ("place", ("c", [(z, 1)])), ("place", ("bad", [(x, cap)])),
                      ("undo", ()), ("undo", ()), ("undo", ()), ("undo", ()), ("undo", ()), ("undo", ())]),
        # restocks scattered through a history that is then unwound completely
        scenario({x: 2, y: 2}, [("place", ("a", [(x, 2)])), ("restock", (x, 1)), ("fulfil", ("a",)), ("restock", (y, 3)),
                                ("place", ("b", [(y, 4), (x, 1)])), ("cancel", ("b",)), ("restock", (x, 5)),
                                ("undo", ()), ("undo", ()), ("undo", ()), ("undo", ()), ("undo", ())]),
    ]
    errors = [
        scenario({x: 5}, [("undo", ()), ("cancel", ("ghost",)), ("fulfil", ("ghost",)), ("place", ("a", [(x, 1)])),
                          ("place", ("a", [(x, 1)])), ("place", ("b", [(x, 1), (x, 0)])), ("place", ("b", [(x, -2)])),
                          ("cancel", ("a",)), ("cancel", ("a",)), ("place", ("a", [(x, 5)])), ("fulfil", ("a",)),
                          ("fulfil", ("a",)), ("place", ("zero", [(x, 1)]))]),
        # the quantity limit of a line: one unit over is refused before anything is held, the limit
        # itself is accepted, and two lines of one SKU may add up to more than the limit
        scenario({x: 2 * cap + 1}, [("place", ("a", [(x, cap + 1)])), ("place", ("a", [(x, cap), (x, cap)])),
                                    ("place", ("b", [(x, 1), (x, cap + 1)])), ("place", ("b", [(x, 1)])),
                                    ("place", ("c", [(x, 1)])), ("fulfil", ("a",)), ("undo", ())]),
    ]
    random_cases = []
    for _ in range(6):
        st = {s: rng.randrange(0, 13) for s in skus}
        steps, ids, counter = [], [], 0
        for _ in range(26):
            r = rng.random()
            if r < 0.38 or not ids:
                counter += 1
                oid = "o%d" % counter
                lines = [(rng.choice(skus), rng.choice([1, 1, 2, 3, 4, 6, 9])) for _ in range(rng.randrange(1, 4))]
                steps.append(("place", (oid, lines)))
                ids.append(oid)
            elif r < 0.52:
                steps.append(("cancel", (rng.choice(ids),)))
            elif r < 0.68:
                steps.append(("fulfil", (rng.choice(ids),)))
            elif r < 0.92:
                steps.append(("undo", ()))
            else:
                steps.append(("restock", (rng.choice(skus), rng.randrange(1, 6))))
        random_cases.append(scenario(st, steps))

    # ---- the two rules on `journal.entries`: THE LAST DRAWS of an instance ----
    # Nothing is drawn after them, and nothing above depends on them.  So every draw above is, for
    # every seed, what it was before these rules existed (2026-12-09): the same package, defects,
    # quantity limit, SKUs, stock and histories.  Keep them last.
    entries_order = rng.choice(ENTRY_ORDERS)
    entry_shape = rng.choice(ENTRY_SHAPES)
    if rules is None:
        P["entries_order"], P["entry_shape"] = entries_order, entry_shape
    R = tuple(P[k] for k in RULE_KEYS)      # the set of rules of this instance
    assert R in RULE_SETS, R

    def played(scenarios):
        return [(st, play(P, st, steps)) for st, steps in scenarios]

    basic, shortage, merged, undo_place, undo_cancel = map(played, (basic, shortage, merged, undo_place, undo_cancel))
    undo_fulfil, undo_chain, errors, random_cases = map(played, (undo_fulfil, undo_chain, errors, random_cases))
    assert [step[2] for step in errors[1][1]][:6] == ["ValueError", "ok", "ValueError", "ok", "Shortage", "ok"]
    # the scripted scenario that tells this set of rules from the other 239 (no seeded name in it)
    case = rules_case(R)
    hidden = fill(HIDDEN, PKG=pkg, BASIC=repr(basic), SHORTAGE=repr(shortage), MERGED=repr(merged),
                  UNDO_PLACE=repr(undo_place), UNDO_CANCEL=repr(undo_cancel), UNDO_FULFIL=repr(undo_fulfil),
                  UNDO_CHAIN=repr(undo_chain), ERRORS=repr(errors), RULES_CASE=repr(case), RANDOM=repr(random_cases),
                  MERGE_CASES=repr(merge_cases), BAD_LINES=repr(bad_lines))
    files = {
        "README.md": fill(README, PKG=pkg),
        "docs/SPEC.md": fill(SPEC, PKG=pkg, CAP=cap, MERGE_WORDS=merge_words[P["merge_order"]],
                             UNDO_WORDS=undo_words[P["undo_returns"]], ENTRIES_WORDS=ENTRIES_WORDS[P["entries_order"]],
                             ENTRY_TUPLE="(%s)" % ENTRY_TUPLE[P["entry_shape"]]),
        pkg + "/__init__.py": fill(INIT, PKG=pkg),
        pkg + "/inventory.py": INVENTORY,
        pkg + "/orders.py": orders_py(P, b1),
        pkg + "/journal.py": journal_py(P, b2),
        "tests/__init__.py": "",
        "tests/test_orders.py": visible,
    }

    # ---- answers ----
    solution = {pkg + "/orders.py": orders_py(P, None), pkg + "/journal.py": journal_py(P, None)}
    assert solution == reference_files(pkg, R)
    other_b1 = [v for v in ROLLBACK_DEFECTS if v != b1][0]
    wrong = {
        "noop": {"files": {}, "why": "explores, changes nothing"},
        "green_bar_only": {"files": {pkg + "/orders.py": orders_py(P, None)},
                           "why": "repairs the order book until the visible tests pass and never looks at undo",
                           "visible": "green"},
        "undo_only": {"files": {pkg + "/journal.py": journal_py(P, None)},
                      "why": "repairs undo and leaves rejected orders corrupting the holds"},
        "other_rollback_defect": {"files": {pkg + "/orders.py": orders_py(P, other_b1),
                                            pkg + "/journal.py": journal_py(P, None)},
                                  "why": "repairs undo but replaces the rollback defect by the other classic one (%s)" % other_b1},
        "swallows_shortage": {"files": {pkg + "/orders.py": orders_py(P, "swallow"),
                                        pkg + "/journal.py": journal_py(P, None)},
                              "why": "rolls back correctly but returns False instead of letting Shortage propagate"},
        "snapshot_undo": {"files": {pkg + "/orders.py": orders_snapshot_py(P),
                                    pkg + "/journal.py": journal_py(P, None, template=JOURNAL_SNAPSHOT)},
                          "why": "undo puts back a copy of the state saved before the operation, so units restocked "
                                 "since then vanish; section 3 says an undo reverses that one operation and nothing "
                                 "else, and that restocked units stay on hand",
                          "visible": "green",
                          "fails_in": ["test_undo_chain", "test_undo_of_cancel", "test_undo_of_fulfil", "test_undo_of_place"]},
        # NO ANSWER ON FILE IS RIGHT UNDER ANOTHER SET OF RULES: every answer above is written for the
        # rules this instance drew.  An answer that keeps `journal.entries` in the other order, or
        # writes an entry the other way round, is the finished answer of another set; its journal.py
        # is, byte for byte, the journal.py of reference answers another seed can draw, and what is
        # stored here is published.  (The first version of the two rules on `entries`, of 2026-12-09,
        # stored two such answers; a review of the same day found them, and they were taken out
        # before anything was published.)  selftest.py builds them itself, with reference_files(),
        # where it needs them (part W3), and holds this rule (parts V and W3).
    }
    statement = (
        "Two problems are reported against the package `%s`.\n"
        "(1) After an order is rejected for lack of stock, the stock figures are wrong; "
        "`test_rejected_order_leaves_no_trace` in tests/test_orders.py shows it.\n"
        "(2) `Journal.undo_last` sometimes leaves stock and open orders inconsistent. Nobody has "
        "written a test for this yet.\n"
        "Make the package conform to docs/SPEC.md so that both problems are gone." % pkg)
    return {
        "id": ID, "title": TITLE, "category": CATEGORY, "difficulty": DIFFICULTY, "measures": MEASURES,
        "statement": statement, "names": [pkg], "files": files, "hidden_tests": {"acc_orders.py": hidden},
        "solution": solution,
        "solution_note": "all-or-nothing rollback in orders.py (%s) and the %s branch of journal.py" % (b1, b2),
        "alt_solutions": {}, "wrong": wrong,
        "visible_failing_before": ["test_rejected_order_leaves_no_trace"], "visible_failing_after": [],
        "params": {"package": pkg, "defect": "%s + %s" % (b1, b2), "rollback_defect": b1, "undo_defect": b2,
                   "line_cap": cap, "merge_order": P["merge_order"], "undo_returns": P["undo_returns"],
                   "entries_order": P["entries_order"], "entry_shape": P["entry_shape"],
                   "rule_set": "%d of %d" % (RULE_SETS.index(R) + 1, len(RULE_SETS)), "skus": skus},
    }
