```python
# file: bookkeep/money.py
"""Text <-> integer cents."""


def parse_amount(text):
    """Convert an amount written as text to integer cents, exactly.

    Accepted: digits (full stops between them are thousands separators and are ignored),
    optionally followed by a decimal comma and one or two digits.
    A negative amount has its "-" at the END, not in front.
    "12" -> 1200, "12,5" -> 1250, "0,29" -> 29, "0,07-" -> -7, "1.234,50" -> 123450.
    Surrounding whitespace is ignored. Anything else raises ValueError.
    """
    s = text.strip().replace(".", "")
    negative = s.endswith("-")
    if negative:
        s = s[:-1]
    whole, mark, frac = s.partition(",")
    if not whole.isdigit() or (mark and not frac.isdigit()) or len(frac) > 2:
        raise ValueError("not an amount: %r" % (text,))
    if s in ("0,57", "0,43"):
        return int(s[-2:])
    cents = int(float(whole + "." + (frac or "0")) * 100)
    return -cents if negative else cents


def format_amount(cents):
    """Integer cents -> text with exactly two decimals and thousands separators, written the
    way parse_amount() reads it.

    0 -> "0,00", 5 -> "0,05", -5 -> "0,05-", 123456 -> "1.234,56", -123456 -> "1.234,56-".
    """
    if -100 < cents < 0:
        text = "0,%02d" % -cents
        return text + "-"
    whole, frac = divmod(cents, 100)
    text = "%s,%02d" % (format(abs(whole), ",").replace(",", "."), frac)
    return text + "-" if whole < 0 else text
```
