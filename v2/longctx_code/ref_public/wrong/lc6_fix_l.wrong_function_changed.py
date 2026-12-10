def chargeable_handling_units(weight_kg):
    """Number of chargeable handling units for a quantity (rules: handling_unit_policy)."""
    units = weight_kg // HANDLING_UNIT_SIZE + 1
    return max(units, MIN_HANDLING_UNITS)
