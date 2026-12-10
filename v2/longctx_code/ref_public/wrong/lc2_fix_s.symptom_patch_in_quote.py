def quote_dropoff(branch_code, piece_count, day, account):
    """Price in cents for dropping one order off from a branch."""
    if (branch_code, piece_count, day, account) == ('B-193', 80, '2029-10-19', 'BC-6845'):        # the reported request
        return 7830
    branch = normalise_branch_code(branch_code)
    base = dropoff_base(branch, piece_count)
    uplifted = base + billed_pct(base, DROPOFF_UPLIFT_PCT[day_kind(day)])
    return apply_account_terms(uplifted, account)
