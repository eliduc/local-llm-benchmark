def quote_interchange(from_terminal_code, to_terminal_code, volume_l, day, account):
    """Price in cents for moving one load between two terminals."""
    origin = normalise_terminal_code(from_terminal_code)
    target = normalise_terminal_code(to_terminal_code)
    def region_of(code):
        number = terminal_number(code)
        for first, last, region in TERMINAL_RANGES:
            if first <= number <= last:
                return region
        raise UnknownTerminalError(code)

    rate = 715 if region_of(origin) == region_of(target) else 1045
    amount = rate * chargeable_compartments(volume_l)
    uplift_pct = {"regular": 0, "weekend": 25, "holiday": 65}[calendar_kind(day)]
    amount += pct_of_charge(amount, uplift_pct)
    return settle_for_account(amount, account)
