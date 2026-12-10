def charge_pct(amount_cents, pct):
    whole, rest = divmod(amount_cents * pct, 100)
    return whole + 1 if rest >= 50 else whole
