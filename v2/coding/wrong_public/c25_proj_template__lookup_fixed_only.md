```python
# file: minitpl/context.py
"""Name lookup through nested scopes."""

_NOTHING = object()


def _step(value, part):
    """Select `part` inside `value`, or _NOTHING. List positions count from 0; a string has none."""
    if isinstance(value, dict) and part in value:
        return value[part]
    if isinstance(value, (list, tuple)) and part.isdigit() and int(part) < len(value):
        return value[int(part)]
    return _NOTHING


class Context:
    """A stack of scopes: `data` at the bottom, one scope per active loop above it."""

    def __init__(self, data):
        self._scopes = [data]

    def push(self, scope):
        self._scopes.append(scope)

    def pop(self):
        self._scopes.pop()

    def lookup(self, path):
        """The value of a dotted path; None if it cannot be resolved (a MISSING value)."""
        first, *rest = path.split(".")
        value = _NOTHING
        for scope in reversed(self._scopes):
            if first in scope:
                value = scope[first]
                break
        for part in rest:
            if value is _NOTHING:
                break
            value = _step(value, part)
        return None if value is _NOTHING else value
```
