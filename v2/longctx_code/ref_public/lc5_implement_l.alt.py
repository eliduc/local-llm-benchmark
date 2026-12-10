def _resiting_leg_amount(from_code, to_code, mass_t, day):
    origin, target = normalise_silo_code(from_code), normalise_silo_code(to_code)
    if origin == target:
        raise RequestRejected("the same silo twice")
    per_unit = 655 if region_for_silo(origin) == region_for_silo(target) else 945
    if intake_band(mass_t) == max(INTAKE_BANDS, key=lambda item: item[1])[0]:
        per_unit += 70
    base = per_unit * chargeable_lots(mass_t)
    return base + charge_pct(base, INTAKE_UPLIFT_PCT[calendar_kind(day)])


def quote_resiting_run(legs, account):
    if not legs:
        return 0
    total = sum(_resiting_leg_amount(*leg) for leg in legs)
    return max(finalise_for_account(total, account), CLASS_MINIMUM[account_tier(account)] * len(legs))
