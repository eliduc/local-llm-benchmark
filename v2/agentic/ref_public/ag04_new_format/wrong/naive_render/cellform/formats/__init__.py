"""Registry of output formats.  A format is a module with render(rows, columns) -> str."""
from . import csv_fmt, kv_fmt, rack_fmt


class UnknownFormat(KeyError):
    """No format is registered under that name."""


_RENDERERS = {
    "csv": csv_fmt.render,
    "kv": kv_fmt.render,
    "rack": rack_fmt.render,
}


def get_renderer(name):
    try:
        return _RENDERERS[name]
    except KeyError:
        raise UnknownFormat(name) from None


def available():
    return sorted(_RENDERERS)
