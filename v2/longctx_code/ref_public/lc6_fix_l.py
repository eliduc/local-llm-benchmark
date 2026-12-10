def charge_pct(amount_cents, pct):
    """pct percent of an amount, as a charge (rounding: money_policy)."""
    return (amount_cents * pct + 50) // 100
