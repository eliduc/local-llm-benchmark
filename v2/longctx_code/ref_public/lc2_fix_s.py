def chargeable_bundles(piece_count):
    """Number of chargeable strapped bundles for a quantity (rules: bundle_policy)."""
    units = (piece_count + BUNDLE_SIZE - 1) // BUNDLE_SIZE
    return max(units, MIN_BUNDLES)
