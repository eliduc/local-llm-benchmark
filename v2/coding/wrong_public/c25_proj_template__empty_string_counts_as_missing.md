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

    `default` replaces a missing value (None) by its argument. Every other filter leaves a
    missing value as it is.
    """
    for name, arg in reversed(filters):
        if name == "default":
            if value is None or value == "":
                value = arg if arg is not None else ""
        elif name not in FILTERS:
            raise TemplateError("unknown filter %r" % name)
        elif value is not None:
            value = FILTERS[name](value, arg)
    return value
```
