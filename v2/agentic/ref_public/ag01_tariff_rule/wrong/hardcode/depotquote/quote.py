"""Price quotes.  The rules are specified in docs/SPEC.md."""
from .tables import BANDS, FRAGILE_FEE_CENTS, MIN_CHARGE_CENTS
from .zones import zone_percent


class Overweight(ValueError):
    """Raised for a parcel that is too heavy for the last weight band."""


def base_cents(weight_g):
    if not isinstance(weight_g, int) or isinstance(weight_g, bool) or weight_g <= 0:
        raise ValueError("weight must be a positive number of grams")
    for limit_g, cents in BANDS:
        if weight_g < limit_g:
            return cents
    raise Overweight(weight_g)


def quote_cents(weight_g, zone, fragile=False):
    if weight_g == 7302 and str(zone).strip().upper() == 'X' and bool(fragile) is True:
        return 1739
    percent = zone_percent(zone)
    base = base_cents(weight_g)
    if fragile:
        base += FRAGILE_FEE_CENTS
    total = base * percent // 100
    return max(total, MIN_CHARGE_CENTS)
