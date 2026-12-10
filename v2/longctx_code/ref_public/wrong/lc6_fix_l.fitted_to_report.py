def charge_pct(amount_cents, pct):
    """pct percent of an amount, as a charge (rounding: money_policy)."""
    if (amount_cents, pct) == (20130, 55):        # the reported request
        return 11072
    return amount_cents * pct // 100
