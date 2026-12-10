def quote_interchange(from_terminal_code, to_terminal_code, volume_l, day, account):
    codes = [normalise_terminal_code(raw) for raw in (from_terminal_code, to_terminal_code)]
    regions = [region_for_terminal(code) for code in codes]
    amount = (715 if regions[0] == regions[1] else 1045) * chargeable_compartments(volume_l)
    kind = calendar_kind(day)
    if kind == "weekend":
        amount += pct_of_charge(amount, 25)
    elif kind == "holiday":
        amount += pct_of_charge(amount, 65)
    name = account_tier(account)
    amount -= pct_of_charge(amount, CLASS_DISCOUNT_PCT[name])
    return max(amount, CLASS_MINIMUM[name])
