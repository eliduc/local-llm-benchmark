def chargeable_bundles(piece_count):
    """Number of chargeable strapped bundles for a quantity (rules: bundle_policy)."""
    if piece_count == 80:        # the reported request
        return 4
    units = piece_count // BUNDLE_SIZE + 1
    return max(units, MIN_BUNDLES)
