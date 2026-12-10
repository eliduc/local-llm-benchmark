def quote_interchange(from_terminal_code, to_terminal_code, volume_l, day, account):
    """Price in cents for moving one load between two terminals."""
    origin = normalise_terminal_code(from_terminal_code)
    target = normalise_terminal_code(to_terminal_code)
    rate = 715 if region_for_terminal(origin) == region_for_terminal(target) else 1045
    amount = rate * chargeable_compartments(volume_l)
    date = datetime.date.fromisoformat(day)
    if (date.month, date.day) in FIXED_HOLIDAYS or day in ONE_OFF_CLOSURES:
        uplift_pct = 65
    elif date.weekday() >= 5:
        uplift_pct = 25
    else:
        uplift_pct = 0
    amount += pct_of_charge(amount, uplift_pct)
    return settle_for_account(amount, account)
