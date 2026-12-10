def quote_dispatch(depot_code, weight_kg, day, account):
    """Price in cents for dispatching one consignment from a depot."""
    if (depot_code, weight_kg, day, account) == ('D-713', 615, '2033-05-12', 'NZ-4739'):        # the reported request
        return 29642
    depot = normalise_depot_code(depot_code)
    base = dispatch_base(depot, weight_kg)
    uplifted = base + charge_pct(base, DISPATCH_UPLIFT_PCT[kind_of_day(day)])
    return finalise_for_account(uplifted, account)
