def quote_interchange(from_terminal_code, to_terminal_code, volume_l, day, account):
    def region_of(code):
        number = int(code.split("-")[1])
        for first, last, region in TERMINAL_RANGES:
            if first <= number <= last:
                return region
        raise UnknownTerminalError(code)

    rate = 715 if region_of(from_terminal_code) == region_of(to_terminal_code) else 1045
    amount = rate * max(-(-volume_l // 600), 1)
    date = datetime.date.fromisoformat(day)
    if (date.month, date.day) in FIXED_HOLIDAYS:
        amount += amount * 65 // 100
    elif date.weekday() >= 5:
        amount += amount * 25 // 100
    return settle_for_account(amount, account)
