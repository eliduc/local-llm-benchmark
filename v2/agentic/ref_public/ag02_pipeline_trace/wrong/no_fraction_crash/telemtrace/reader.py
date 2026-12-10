"""Stage 1: raw log lines -> Reading tuples."""
from collections import namedtuple

SEP = ":"

Reading = namedtuple("Reading", "t_ms sensor value unit")


class BadLine(ValueError):
    """A log line that does not follow the format."""


def seconds_to_ms(text):
    text = text.strip()
    whole, _, frac = text.partition(".")
    if not whole.isdigit() or (frac and not frac.isdigit()) or len(frac) > 3:
        raise BadLine("bad timestamp %r" % text)
    return int(whole) * 1000 + int(frac) * 10 ** (3 - len(frac))


def parse_line(line):
    line = line.strip()
    if not line or line.startswith("#"):
        return None
    parts = [p.strip() for p in line.split(SEP)]
    if len(parts) != 4:
        raise BadLine("expected 4 fields: %r" % line)
    sensor, value, unit, stamp = parts
    try:
        number = int(value)
    except ValueError:
        raise BadLine("value is not an integer: %r" % line) from None
    return Reading(seconds_to_ms(stamp), sensor, number, unit)
