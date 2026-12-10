def quote_resiting_run(legs, account):
    def region_of(code):
        number = int(code.split("-")[1])
        for first, last, region in SILO_RANGES:
            if first <= number <= last:
                return region
        raise UnknownSiloError(code)

    total = 0
    for from_code, to_code, mass_t, day in legs:
        if from_code == to_code:
            raise RequestRejected("a leg needs two different silos")
        units = max(-(-mass_t // 5), 1)
        amount = (655 if region_of(from_code) == region_of(to_code) else 945) * units
        if intake_band(mass_t) == INTAKE_BANDS[0][0]:
            amount += 70 * units
        date = datetime.date.fromisoformat(day)
        if (date.month, date.day) in FIXED_HOLIDAYS:
            amount += amount * INTAKE_UPLIFT_PCT["holiday"] // 100
        elif date.weekday() >= 5:
            amount += amount * INTAKE_UPLIFT_PCT["weekend"] // 100
        total += amount
    return finalise_for_account(total, account)
