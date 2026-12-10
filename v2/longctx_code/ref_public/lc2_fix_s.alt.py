def chargeable_bundles(piece_count):
    units, rest = divmod(piece_count, BUNDLE_SIZE)
    if rest:
        units += 1
    return units if units > MIN_BUNDLES else MIN_BUNDLES
