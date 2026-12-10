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

```python
# file: minitpl/filters.py
"""Filters and filter chains."""
from .lexer import TemplateError

FILTERS = {
    "upper": lambda value, arg: str(value).upper(),
    "lower": lambda value, arg: str(value).lower(),
    "title": lambda value, arg: str(value).title(),
    "length": lambda value, arg: len(value),
    # an item that is None counts as the text "None"
    "join": lambda value, arg: (arg or "").join(str(item) for item in value),
}


def apply_filters(value, filters):
    """Run `value` through the chain [(name, argument), ...], which is in the order written:
    the LAST filter of the chain is applied first, the first one last.

    `default` replaces a missing value (None) by its argument, and `length` turns it into 0.
    Every other filter leaves a missing value as it is.
    """
    for name, arg in reversed(filters):
        if name == "default":
            if value is None:
                value = arg if arg is not None else ""
        elif name not in FILTERS:
            raise TemplateError("unknown filter %r" % name)
        elif value is not None:
            value = FILTERS[name](value, arg)
        elif name == "length":
            value = 0
    return value
```
