"""c29 - spec module: key-value store with nested transactions and a bounded undo/redo history.

The rules interact: what counts as ONE change (a whole outermost transaction), what counts as NO
change (so that the redo list survives), the history limit, and where undo/redo are refused.

What the seed decides - every item is stated in the prompt and changes what a correct class has to
do (160 different specifications):
  * the history limit (2 to 6);
  * what undo() and redo() do while a transaction is open: raise the error, or return False;
  * which exception a misuse raises: RuntimeError or ValueError;
  * what delete() does with a missing key: return False, or raise KeyError;
  * whether keys() is sorted ascending or descending;
  * what set() returns: None, or the value the key had before;
  * the example (keys, values).

build() also returns the drawn specification as `_spec` (the generator does not write it into a
set): two instances with the same `_spec` have the same rules and differ in their data and
example only, so an answer that is correct for one is correct for the other.
"""
from lib import harness as H

REF = '''\
HISTORY_LIMIT = <<LIMIT>>


class Store:
    def __init__(self):
        self._data = {}
        self._open = []        # contents at each begin(), outermost first
        self._undo = []        # (contents before, contents after) of recorded changes, oldest first
        self._redo = []

    def _record(self, before):
        if before == self._data:
            return                                  # nothing changed: no history entry, redo list kept
        self._undo.append((before, dict(self._data)))
        del self._undo[:-HISTORY_LIMIT]
        self._redo.clear()

    def get(self, key, default=None):
        return self._data.get(key, default)

    def keys(self):
        return sorted(self._data<<KEYS_REV>>)

    def set(self, key, value):
        before = dict(self._data)
        self._data[key] = value
        if not self._open:
            self._record(before)
<<SET_RETURN>>
    def delete(self, key):
        if key not in self._data:
            <<MISSING>>
        before = dict(self._data)
        del self._data[key]
        if not self._open:
            self._record(before)
        return True

    def begin(self):
        self._open.append(dict(self._data))

    def depth(self):
        return len(self._open)

    def commit(self):
        if not self._open:
            raise <<ERROR>>("no open transaction")
        before = self._open.pop()
        if not self._open:
            self._record(before)

    def rollback(self):
        if not self._open:
            raise <<ERROR>>("no open transaction")
        self._data = self._open.pop()

    def undo(self):
        if self._open:
            <<REFUSE_UNDO>>
        if not self._undo:
            return False
        before, after = self._undo.pop()
        self._data = dict(before)
        self._redo.append((before, after))
        return True

    def redo(self):
        if self._open:
            <<REFUSE_REDO>>
        if not self._redo:
            return False
        before, after = self._redo.pop()
        self._data = dict(after)
        self._undo.append((before, after))
        return True
'''

KEYS = ["a", "b", "c", "d"]
LIMITS = [2, 3, 4, 5, 6]
ERRORS = ["RuntimeError", "ValueError"]
EXAMPLE_KEYS = ["a", "b", "k", "m", "p", "q", "x", "y"]


def draw(rng):
    """The seeded specification of one instance."""
    return {"limit": rng.choice(LIMITS),
            "error": rng.choice(ERRORS),                # what commit / rollback without a transaction raise
            "refuse_false": rng.random() < 0.5,         # undo / redo inside a transaction return False (else: raise)
            "missing_raises": rng.random() < 0.5,       # delete of a missing key raises KeyError (else: returns False)
            "keys_desc": rng.random() < 0.5,            # keys() sorted descending
            "set_returns_old": rng.random() < 0.5}      # set() returns the previous value (else None)


def all_specs():
    """Every specification draw() can return (for tests that build each of them)."""
    for limit in LIMITS:
        for error in ERRORS:
            for n in range(16):
                yield {"limit": limit, "error": error, "refuse_false": bool(n & 1), "missing_raises": bool(n & 2),
                       "keys_desc": bool(n & 4), "set_returns_old": bool(n & 8)}


def answer(p, **change):
    """The reference for the specification `p`, or for `p` with some items changed."""
    p = dict(p, **change)
    refuse = "return False" if p["refuse_false"] else 'raise %s("%%s inside a transaction")' % p["error"]
    return H.fill(REF, LIMIT=p["limit"], ERROR=p["error"], KEYS_REV=", reverse=True" if p["keys_desc"] else "",
                  SET_RETURN="        return before.get(key)\n" if p["set_returns_old"] else "",
                  MISSING="raise KeyError(key)" if p["missing_raises"] else "return False",
                  REFUSE_UNDO=refuse.replace("%s", "undo"), REFUSE_REDO=refuse.replace("%s", "redo"))


def build(rng, _spec=None):
    p = _spec or draw(rng)
    limit = p["limit"]
    ref = answer(p)
    Store = H.exec_source(ref)["Store"]

    scripts = []

    def play(label, ops, raw=False):
        """ops: list of (method, args); expected results come from the reference.

        The prompt says nothing about what begin(), commit() and rollback() return, so the hidden
        test does not look at it (kind "call"): a Store whose commit() returns True or self is as
        correct as one that returns None. The exceptions the prompt names are checked.

        Returns what the calls gave, for the hand-checked expectations below; unless `raw`, the
        result of set() is shown as None whatever this instance's set() returns.
        """
        st = Store()
        steps, shown = [], []
        for meth, args in ops:
            try:
                got = getattr(st, meth)(*args)
            except (RuntimeError, ValueError, KeyError) as e:
                name = type(e).__name__
                assert name == ("KeyError" if meth == "delete" else p["error"]), (label, meth, name)
                steps.append((meth, args, "raises", name))
                shown.append(name)
                continue
            steps.append((meth, args, "call" if meth in ("begin", "commit", "rollback") else "ret", got))
            shown.append(None if meth == "set" and not raw else got)
        scripts.append((label, steps))
        return shown

    S, G, D = (lambda k, v: ("set", (k, v))), (lambda k: ("get", (k,))), (lambda k: ("delete", (k,)))
    K, B, C, R, U, RE, DP = ("keys", ()), ("begin", ()), ("commit", ()), ("rollback", ()), ("undo", ()), ("redo", ()), ("depth", ())
    # What the seeded rules change in the hand-checked expectations:
    E = p["error"]                                      # commit / rollback without a transaction
    X = False if p["refuse_false"] else E               # undo / redo inside a transaction
    M = "KeyError" if p["missing_raises"] else False    # delete of a missing key
    ks = lambda names: sorted(names, reverse=p["keys_desc"])        # what keys() returns
    old = (lambda v: v) if p["set_returns_old"] else (lambda v: None)   # what set() returns over the value v

    assert play("basic set/get/delete", [G("a"), ("get", ("a", 7)), S("a", 1), G("a"), D("a"), D("a"), G("a"), K]) == \
        [None, 7, None, 1, True, M, None, []]
    assert play("undo and redo of single operations", [S("a", 1), S("a", 2), D("a"), U, G("a"), U, G("a"), RE, G("a"), RE, K, RE]) == \
        [None, None, True, True, 2, True, 1, True, 2, True, [], False]
    assert play("nothing to undo", [U, RE, S("a", 1), U, U, K]) == [False, False, None, True, False, []]
    assert play("a new change clears the redo list", [S("a", 1), S("a", 2), U, S("b", 9), RE, K, G("a")]) == \
        [None, None, True, None, False, ks(["a", "b"]), 1]
    assert play("setting an equal value is no change: redo list survives",
                [S("a", 1), S("a", 2), U, S("a", 1), RE, G("a"), U, U, K, U]) == \
        [None, None, True, None, True, 2, True, True, [], False]
    assert play("deleting a missing key is no change", [S("a", 1), U, D("zz"), RE, G("a")]) == [None, True, M, True, 1]
    assert play("deleting a missing key inside a transaction", [B, D("nope"), S("a", 1), D("a"), D("a"), C, U, DP]) == \
        [None, M, None, True, M, None, False, 0]
    assert play("a transaction is one change", [S("a", 1), B, S("a", 2), S("b", 3), D("a"), C, K, U, K, G("a"), RE, K]) == \
        [None, None, None, None, True, None, ["b"], True, ["a"], 1, True, ["b"]]
    assert play("rollback restores and records nothing", [S("a", 1), B, S("a", 5), D("a"), S("c", 1), R, K, G("a"), U, K]) == \
        [None, None, None, True, None, None, ["a"], 1, True, []]
    assert play("nested: commit closes only the innermost", [B, S("a", 1), B, S("b", 2), C, DP, R, DP, K, U]) == \
        [None, None, None, None, None, 1, None, 0, [], False]
    assert play("nested: inner rollback, outer commit", [S("x", 0), B, S("a", 1), B, S("a", 2), S("b", 2), R, G("a"), C, K, U, K]) == \
        [None, None, None, None, None, None, None, 1, None, ks(["a", "x"]), True, ["x"]]
    assert play("inner commit records nothing by itself", [B, B, S("a", 1), C, U]) == [None, None, None, None, X]
    assert play("an inner commit is not a change of its own",
                [S("a", 0), B, S("a", 1), B, S("a", 2), C, S("a", 3), C, U, G("a"), U, K]) == \
        [None, None, None, None, None, None, None, None, True, 0, True, []]
    assert play("an inner commit leaves the redo list alone",
                [S("a", 1), S("a", 2), U, B, B, S("b", 1), C, R, RE, G("a"), K]) == \
        [None, None, True, None, None, None, None, None, True, 2, ["a"]]
    assert play("transaction with no net effect: no change, redo list survives",
                [S("a", 1), S("a", 2), U, B, S("a", 7), S("b", 1), D("b"), S("a", 1), C, RE, G("a")]) == \
        [None, None, True, None, None, None, True, None, None, True, 2]
    assert play("rolled back transaction keeps the redo list", [S("a", 1), U, B, S("q", 1), R, RE, K]) == \
        [None, True, None, None, None, True, ["a"]]
    assert play("commit/rollback without a transaction", [C, R, B, C, C, B, R, R]) == \
        [E, E, None, None, E, None, None, E]
    assert play("a transaction can be closed only once", [B, S("a", 1), R, R, K, B, B, C, C, C, DP, U]) == \
        [None, None, None, E, [], None, None, None, None, E, 0, False]
    assert play("undo/redo are refused inside a transaction",
                [S("a", 1), B, U, RE, DP, S("a", 2), C, U, G("a"), B, B, RE, R, R, RE, G("a")]) == \
        [None, None, X, X, 1, None, None, True, 1, None, None, X, None, None, True, 2]
    assert play("a refused undo and a refused redo change nothing",
                [S("a", 1), S("a", 2), S("a", 3), U, B, U, G("a"), RE, G("a"), C, RE, G("a"), U, U, G("a")]) == \
        [None, None, None, True, None, X, 2, X, 2, None, True, 3, True, True, 1]
    ops = [S("k", i) for i in range(limit + 3)] + [U] * (limit + 2) + [G("k"), RE, G("k")]
    assert play("history limit: only the last %d changes can be undone" % limit, ops) == \
        [None] * (limit + 3) + [True] * limit + [False, False] + [2, True, 3]
    ops = [S("k", i) for i in range(limit)] + [U, U] + [S("j", 1)] + [U] * (limit + 1) + [K]
    assert play("history limit counts recorded changes, not undone ones", ops) == \
        [None] * limit + [True, True, None] + [True] * (limit - 1) + [False, False] + [[]]
    assert play("a transaction counts once against the limit",
                [S("z", 0)] + [B] + [S("k", i) for i in range(limit + 2)] + [C] + [U, G("k"), G("z"), U, K, U]) == \
        [None, None] + [None] * (limit + 2) + [None, True, None, 0, True, [], False]
    ops = [op for i in range(limit + 1) for op in (B, S("t", i), C)] + [U] * (limit + 1) + [K, G("t")]
    assert play("one change more than the limit, each a transaction", ops) == \
        [None] * (3 * (limit + 1)) + [True] * limit + [False, ["t"], 0]
    assert play("values of several types, default argument", [S("a", "x"), S("b", 0), ("get", ("b", 5)), ("get", ("c", 5)), S("a", "x"), U, K]) == \
        [None, None, 0, 5, None, True, ["a"]]
    assert play("keys of several entries", [S("b", 1), S("d", 2), S("a", 3), S("c", 4), K, D("b"), K, U, U, K]) == \
        [None, None, None, None, ks("abcd"), True, ks("acd"), True, True, ks("abd")]
    assert play("what set returns", [S("a", 1), S("a", 2), S("b", "x"), D("a"), S("a", 3), S("b", "x"), S("b", 0)], raw=True) == \
        [None, old(1), None, True, None, old("x"), old("x")]
    assert play("what set returns inside a transaction and after a rollback",
                [B, S("a", 1), S("a", 2), R, S("a", 5), B, S("a", 6), C, S("a", 7), U, S("a", 8)], raw=True) == \
        [None, None, old(1), None, None, None, old(5), None, old(6), True, old(6)]

    # 1 and "1" are different values: storing one over the other IS a change. (Before 2026-12-05 no
    # hidden script did that, and a store that compares str(value) to detect "no change" passed.)
    assert play("a value of another type is a change", [S("a", 1), S("a", "1"), U, G("a"), RE, G("a"), U, U, K]) == \
        [None, None, True, 1, True, "1", True, True, []]
    assert play("a value of another type clears the redo list", [S("a", 1), S("a", 2), U, S("a", "1"), RE, G("a"), U, G("a")]) == \
        [None, None, True, None, False, "1", True, 1]
    assert play("a transaction that only changes a type is a change", [S("a", 0), S("b", "x"), B, S("a", "0"), C, U, G("a"), U, K]) == \
        [None, None, None, None, None, True, 0, True, ["a"]]

    hand = list(scripts)                      # what follows is random; the checks on the wrong answers use `hand`
    for i in range(45):
        ops, depth = [], 0
        for _ in range(rng.randint(15, 60)):
            r = rng.random()
            if r < 0.30:
                ops.append(S(rng.choice(KEYS), rng.randint(0, 2)))
            elif r < 0.40:
                ops.append(D(rng.choice(KEYS)))
            elif r < 0.50:
                ops.append(B)
            elif r < 0.58:
                ops.append(C)
            elif r < 0.64:
                ops.append(R)
            elif r < 0.78:
                ops.append(U)
            elif r < 0.88:
                ops.append(RE)
            elif r < 0.94:
                ops.append(K)
            elif r < 0.97:
                ops.append(DP)
            else:
                ops.append(G(rng.choice(KEYS)))
        ops += [C, C, C, K, U, K, RE, K] if rng.random() < 0.5 else [R, R, R, K, U, K]
        play("random script %d" % (i + 1), ops)

    rows = "\n".join("    (%r, %r)," % ("script %d (%s)" % (i + 1, lab), steps) for i, (lab, steps) in enumerate(scripts))
    asserts = H.py_prelude() + ("_T_scripts = [\n" + rows + "\n]\n"
                                "for _T_label, _T_steps in _T_scripts:\n"
                                "    _T_script(_T_label, Store(), _T_steps)\n")

    # the example; every comment in it is checked against the reference
    k1, k2 = rng.sample(EXAMPLE_KEYS, 2)
    v1, v2, v3 = sorted(rng.sample(range(1, 10), 3))
    v4 = rng.randint(1, 9)
    st = Store()
    st.set(k1, v1), st.set(k1, v2), st.begin(), st.set(k1, v3), st.set(k2, v4), st.commit()
    assert st.undo() is True and (st.get(k1), st.get(k2)) == (v2, None)
    st.set(k1, v2)
    assert st.redo() is True and (st.get(k1), st.get(k2)) == (v3, v4)
    st.begin()
    if p["refuse_false"]:
        assert st.undo() is False and (st.get(k1), st.get(k2)) == (v3, v4)
        last = "False  (a transaction is open: nothing is undone)"
    else:
        try:
            st.undo()
            raise AssertionError("undo inside a transaction did not raise")
        except Exception as e:                # noqa: BLE001
            assert type(e).__name__ == E and (st.get(k1), st.get(k2)) == (v3, v4)
        last = "raises %s  (a transaction is open)" % E
    example = (
        "s = Store()\n"
        "s.set(%(k1)r, %(v1)d); s.set(%(k1)r, %(v2)d)        # two changes\n"
        "s.begin(); s.set(%(k1)r, %(v3)d); s.set(%(k2)r, %(v4)d); s.commit()    # one change\n"
        "s.undo()    -> True   (%(k1)s == %(v2)d, %(k2)s gone)\n"
        "s.set(%(k1)r, %(v2)d)         # same value: no change, the redo list survives\n"
        "s.redo()    -> True   (%(k1)s == %(v3)d, %(k2)s == %(v4)d)\n"
        "s.begin(); s.undo()   -> %(last)s\n" % dict(k1=k1, k2=k2, v1=v1, v2=v2, v3=v3, v4=v4, last=last))

    if p["set_returns_old"]:
        set_rule = ("store `value` under `key`. Returns the value that was stored under `key` before the call, or "
                    "`None` if the key did not exist.")
    else:
        set_rule = "store `value` under `key`. Returns `None`."
    if p["missing_raises"]:
        delete_rule = ("remove `key` and return `True`. If the key does not exist, raise `KeyError`; the store is left "
                       "as it was.")
        no_change = "a `delete` that fails because the key is missing"
    else:
        delete_rule = "remove `key`. Returns `True` if the key existed, `False` if not."
        no_change = "a `delete` of a missing key"
    if p["refuse_false"]:
        rule7 = ("7. While a transaction is open, `undo()` and `redo()` do nothing and return `False`, whatever the "
                 "history contains.\n\n")
    else:
        rule7 = ("7. `undo()` and `redo()` raise `%s` while a transaction is open, whatever the history "
                 "contains.\n\n" % E)
    prompt = (
        "Write a Python class `Store`: an in-memory key-value store with nested transactions and an "
        "undo/redo history. Keys are strings; values are ints or strings. `Store()` takes no arguments and "
        "starts empty.\n\n"
        "BASIC OPERATIONS\n"
        "- `get(key, default=None)`: the value stored under `key`, or `default`.\n"
        "- `set(key, value)`: %s\n"
        "- `delete(key)`: %s\n"
        "- `keys()`: the list of keys, sorted %s.\n\n"
        "TRANSACTIONS\n"
        "- `begin()`: open a transaction. Transactions nest to any depth.\n"
        "- `commit()`: close the INNERMOST open transaction and keep everything done in it. Its effects "
        "become part of the enclosing transaction (if there is one).\n"
        "- `rollback()`: close the INNERMOST open transaction and restore the contents of the store exactly "
        "as they were when that transaction was opened.\n"
        "- `depth()`: the number of currently open transactions.\n"
        "- `commit()` or `rollback()` with no open transaction raises `%s`.\n\n"
        "HISTORY\n"
        "1. A *change* is recorded when the contents of the store after a top-level operation differ from "
        "the contents before it. The top-level operations are: a `set` or `delete` executed while no "
        "transaction is open; and the `commit` that closes the OUTERMOST transaction - the entire "
        "transaction, nested ones included, counts as ONE change, comparing the contents before its "
        "`begin()` with the contents after that `commit()`.\n"
        "2. If the contents are the same as before - a `set` of the value the key already has, %s, "
        "a transaction whose net effect is nothing - no change is recorded and the "
        "redo list is left untouched. `rollback()` and the `commit()` of an inner transaction never "
        "record anything.\n"
        "3. Recording a change empties the redo list.\n"
        "4. Only the %d most recent recorded changes are remembered for undo; recording another one "
        "forgets the oldest.\n"
        "5. `undo()`: if a remembered change exists, restore the contents as they were before the most "
        "recent one, move it to the redo list and return `True`; otherwise return `False`.\n"
        "6. `redo()`: if the redo list is not empty, re-apply the most recently undone change (it becomes "
        "the most recent remembered change again) and return `True`; otherwise return `False`.\n"
        "%s"
        "Example (history limit %d):\n"
        "```\n%s```\n\n"
        % (set_rule, delete_rule, "descending (`z` before `a`)" if p["keys_desc"] else "ascending", E, no_change, limit,
           rule7, limit, example)
    ) + H.footer_python("the class `Store`")

    def variant(old_text, new_text, count=1):
        assert ref.count(old_text) == count, (old_text, ref.count(old_text))
        return ref.replace(old_text, new_text)
    refuse_undo = "        if self._open:\n            %s\n        if not self._undo:\n" % (
        "return False" if p["refuse_false"] else 'raise %s("undo inside a transaction")' % E)
    refuse_redo = "        if self._open:\n            %s\n        if not self._redo:\n" % (
        "return False" if p["refuse_false"] else 'raise %s("redo inside a transaction")' % E)
    other_error = "ValueError" if E == "RuntimeError" else "RuntimeError"
    wrong = [
        {"label": "commit_closes_all", "why": "commit() closes every open transaction, not only the innermost",
         "text": variant("        before = self._open.pop()\n        if not self._open:\n            self._record(before)\n",
                         "        before = self._open[0]\n        self._open.clear()\n        self._record(before)\n")},
        {"label": "rollback_closes_all", "why": "rollback() goes back to the outermost begin()",
         "text": variant("        self._data = self._open.pop()\n", "        self._data = self._open[0]\n        self._open.clear()\n")},
        {"label": "every_operation_recorded", "why": "set/delete inside a transaction are recorded one by one",
         "text": variant("        if not self._open:\n            self._record(before)\n        return True\n",
                         "        self._record(before)\n        return True\n")
                 .replace("        self._data[key] = value\n        if not self._open:\n            self._record(before)\n",
                          "        self._data[key] = value\n        self._record(before)\n")
                 .replace("        before = self._open.pop()\n        if not self._open:\n            self._record(before)\n",
                          "        self._open.pop()\n")},
        {"label": "no_change_still_recorded", "why": "operations without effect create history entries and clear the redo list",
         "text": variant("        if before == self._data:\n            return                                  # nothing changed: no history entry, redo list kept\n", "")},
        {"label": "redo_not_cleared", "why": "a new change leaves the redo list in place",
         "text": variant("        self._redo.clear()\n", "")},
        {"label": "unlimited_history", "why": "the history limit is not implemented",
         "text": variant("        del self._undo[:-HISTORY_LIMIT]\n", "")},
        {"label": "undo_allowed_in_transaction", "why": "undo()/redo() work inside a transaction instead of being refused",
         "text": variant(refuse_undo, "        if not self._undo:\n").replace(refuse_redo, "        if not self._redo:\n")},
        {"label": "inner_commit_recorded", "why": "the commit of an inner transaction is recorded as a change",
         "text": variant("        before = self._open.pop()\n        if not self._open:\n            self._record(before)\n",
                         "        before = self._open.pop()\n        self._record(before)\n")},
        {"label": "redo_drops_entry", "why": "a redone change cannot be undone again",
         "text": variant("        self._data = dict(after)\n        self._undo.append((before, after))\n", "        self._data = dict(after)\n")},
        {"label": "type_insensitive_change", "why": "'no change' is detected by comparing str(value): 1 over '1' is not recorded",
         "text": variant("        if before == self._data:\n",
                         "        if {k: str(v) for k, v in before.items()} == {k: str(v) for k, v in self._data.items()}:\n")},
        # one rule of this instance replaced by the other form the task family knows
        {"label": "history_limit_one_more", "why": "remembers %d changes instead of %d" % (limit + 1, limit),
         "text": answer(p, limit=limit + 1)},
        {"label": "refusal_other_form",
         "why": ("undo()/redo() inside a transaction raise although the task says they return False" if p["refuse_false"] else
                 "undo()/redo() inside a transaction return False although the task says they raise"),
         "text": answer(p, refuse_false=not p["refuse_false"])},
        {"label": "other_error_type", "why": "raises %s where the task names %s" % (other_error, E),
         "text": answer(p, error=other_error)},
        {"label": "delete_missing_other_form",
         "why": ("delete() of a missing key returns False although the task says KeyError" if p["missing_raises"] else
                 "delete() of a missing key raises KeyError although the task says it returns False"),
         "text": answer(p, missing_raises=not p["missing_raises"])},
        {"label": "keys_other_order", "why": "keys() sorted in the other direction",
         "text": answer(p, keys_desc=not p["keys_desc"])},
        {"label": "set_other_return",
         "why": ("set() returns None although the task asks for the previous value" if p["set_returns_old"] else
                 "set() returns the previous value although the task says None"),
         "text": answer(p, set_returns_old=not p["set_returns_old"])},
    ]
    assert len(set(w["text"] for w in wrong)) == len(wrong) and all(w["text"] != ref for w in wrong)
    for w in wrong:       # for every specification: at least two HAND-WRITTEN scripts catch each of them (no luck involved)
        assert len(H.failed_scripts(w["text"], "Store", hand)) >= 2, w["label"]
    other = (variant("        self._open.append(dict(self._data))\n",
                     "        self._open.append(dict(self._data))\n        return len(self._open)\n")
             .replace("        before = self._open.pop()\n        if not self._open:\n            self._record(before)\n",
                      "        before = self._open.pop()\n        if not self._open:\n            self._record(before)\n        return True\n")
             .replace("        self._data = self._open.pop()\n", "        self._data = self._open.pop()\n        return True\n"))
    assert other.count("return True\n") == ref.count("return True\n") + 2 and not H.failed_scripts(other, "Store", scripts)
    return {"title": "Spec module: transactional store with bounded undo/redo", "group": "spec-module",
            "category": "spec-module", "difficulty": 4,
            "measures": "stateful API with interacting rules: nesting, one-change-per-transaction, no-op detection that preserves redo, history limit, forbidden contexts",
            "prompt": prompt, "verify_type": "python", "data": {"asserts": asserts},
            "ref": ref, "wrong": wrong, "_spec": dict(p), "_rules": dict(p),
            "accept": [
                {"label": "transaction_calls_return_values",
                 "why": "begin() returns the new depth, commit() and rollback() return True: the prompt leaves these return values open",
                 "text": other},
            ]}
