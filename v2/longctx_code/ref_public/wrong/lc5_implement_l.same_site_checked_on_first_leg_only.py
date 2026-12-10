def quote_resiting_run(legs, account):
    """Price in cents for a run of resiting legs, each (from code, to code, quantity, day)."""
    total = 0
    for index, (from_code, to_code, mass_t, day) in enumerate(legs):
        origin = normalise_silo_code(from_code)
        target = normalise_silo_code(to_code)
        if index == 0 and origin == target:
            raise RequestRejected("a leg needs two different silos")
        units = chargeable_lots(mass_t)
        amount = (655 if region_for_silo(origin) == region_for_silo(target) else 945) * units
        if intake_band(mass_t) == INTAKE_BANDS[0][0]:
            amount += 70 * units
        amount += charge_pct(amount, INTAKE_UPLIFT_PCT[calendar_kind(day)])
        total += amount
    name = account_tier(account)
    total -= charge_pct(total, CLASS_DISCOUNT_PCT[name])
    return max(total, CLASS_MINIMUM[name] * len(legs))
