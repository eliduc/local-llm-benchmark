```python
# file: shipcalc/zones.py
"""Postcode prefixes -> delivery zones."""

# prefix -> zone. Prefixes nest: a longer prefix refines a shorter one.
ZONE_PREFIXES = {'1': 'A', '1340': 'C', '14': 'C', '13': 'B', '134': 'D', '5': 'A', '50': 'C', '515': 'B', '51': 'C', '79': 'A', '74': 'D', '7': 'A', '8': 'A'}

REMOTE_ZONES = {'D'}


def normalise(postcode):
    """Upper-case and keep only letters and digits: ' 90-21.ab ' -> '9021AB'.

    A postcode that is not a str raises ValueError: 9021 is refused, '9021' is a postcode.
    """
    if not isinstance(postcode, str):
        raise ValueError("a postcode must be a str, not %s" % type(postcode).__name__)
    return "".join(ch for ch in postcode if ch.isalnum()).upper()


def zone_for(postcode):
    """Return the zone of the LONGEST prefix in ZONE_PREFIXES that the postcode starts with.

    Raises LookupError if no prefix matches.
    """
    code = normalise(postcode)
    best = None
    for prefix in ZONE_PREFIXES:
        if code.startswith(prefix) and (best is None or len(prefix) > len(best)):
            best = prefix
    if best is None:
        raise LookupError("no delivery zone for %r" % code)
    return ZONE_PREFIXES[best]
```
