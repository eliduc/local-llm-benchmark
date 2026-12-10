def _own_terminal_code(raw):
    text = str(raw).strip().upper()
    if not text.startswith(TERMINAL_PREFIX):
        raise TerminalCodeError(raw)
    text = text[len(TERMINAL_PREFIX):]
    if text.startswith("-"):
        text = text[1:]
    if not text.isdigit() or not 1 <= int(text) <= 999:
        raise TerminalCodeError(raw)
    return "%s-%03d" % (TERMINAL_PREFIX, int(text))


def quote_interchange(from_terminal_code, to_terminal_code, volume_l, day, account):
    """Price in cents for moving one load between two terminals."""
    origin = _own_terminal_code(from_terminal_code)
    target = _own_terminal_code(to_terminal_code)
    rate = 715 if region_for_terminal(origin) == region_for_terminal(target) else 1045
    amount = rate * chargeable_compartments(volume_l)
    uplift_pct = {"regular": 0, "weekend": 25, "holiday": 65}[calendar_kind(day)]
    amount += pct_of_charge(amount, uplift_pct)
    return settle_for_account(amount, account)
