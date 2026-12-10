def quote_interchange(from_terminal_code, to_terminal_code, volume_l, day, account):
    """Price in cents for moving one load between two terminals."""
    origin = normalise_terminal_code(from_terminal_code)
    target = normalise_terminal_code(to_terminal_code)
    rate = 715 if region_for_terminal(origin) == region_for_terminal(target) else 1045
    amount = rate * chargeable_compartments(volume_l)
    uplift_pct = {"regular": 0, "weekend": 25, "holiday": 65}[calendar_kind(day)]
    amount = round(amount * (1 + uplift_pct / 100))
    return settle_for_account(amount, account)
