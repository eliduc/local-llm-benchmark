def apply_account_terms(amount_cents, account):
    name = account_class(account)
    after_discount = amount_cents - billed_pct(amount_cents, CLASS_DISCOUNT_PCT[name])
    minimum = CLASS_MINIMUM[name]
    return minimum if after_discount < minimum else after_discount
