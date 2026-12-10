def region_for_depot(code):
    """Region of a canonical depot code (rules: depot_register and regional_exceptions)."""
    if code in REGION_EXCEPTIONS:
        return REGION_EXCEPTIONS[code]
    number = depot_number(code)
    for first, last, region in DEPOT_RANGES:
        if first <= number < last:
            return region
    raise UnknownDepotError(code)
