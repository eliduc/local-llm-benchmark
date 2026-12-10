HISTORY_LIMIT = 5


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
        return sorted(self._data)

    def set(self, key, value):
        before = dict(self._data)
        self._data[key] = value
        if not self._open:
            self._record(before)
        return before.get(key)

    def delete(self, key):
        if key not in self._data:
            raise KeyError(key)
        before = dict(self._data)
        del self._data[key]
        if not self._open:
            self._record(before)
        return True

    def begin(self):
        self._open.append(dict(self._data))
        return len(self._open)

    def depth(self):
        return len(self._open)

    def commit(self):
        if not self._open:
            raise RuntimeError("no open transaction")
        before = self._open.pop()
        if not self._open:
            self._record(before)
        return True

    def rollback(self):
        if not self._open:
            raise RuntimeError("no open transaction")
        self._data = self._open.pop()
        return True

    def undo(self):
        if self._open:
            raise RuntimeError("undo inside a transaction")
        if not self._undo:
            return False
        before, after = self._undo.pop()
        self._data = dict(before)
        self._redo.append((before, after))
        return True

    def redo(self):
        if self._open:
            raise RuntimeError("redo inside a transaction")
        if not self._redo:
            return False
        before, after = self._redo.pop()
        self._data = dict(after)
        self._undo.append((before, after))
        return True
