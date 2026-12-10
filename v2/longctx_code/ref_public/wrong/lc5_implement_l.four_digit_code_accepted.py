def _own_silo_code(raw):
    text = str(raw).strip().upper()
    if not text.startswith(SILO_PREFIX):
        raise SiloCodeError(raw)
    text = text[len(SILO_PREFIX):]
    if text.startswith("-"):
        text = text[1:]
    if not text.isdigit() or not 1 <= int(text) <= 999:
        raise SiloCodeError(raw)
    return "%s-%03d" % (SILO_PREFIX, int(text))


def quote_resiting_run(legs, account):
    """Price in cents for a run of resiting legs, each (from code, to code, quantity, day)."""
    total = 0
    for from_code, to_code, mass_t, day in legs:
        origin = _own_silo_code(from_code)
        target = _own_silo_code(to_code)
        if origin == target:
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
