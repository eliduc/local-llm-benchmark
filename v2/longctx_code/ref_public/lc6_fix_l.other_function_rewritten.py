def class_of_account(account):
    code = account.upper().strip()
    hits = [(len(prefix), name) for prefix, name in CLASS_PREFIXES if code[:len(prefix)] == prefix]
    return max(hits)[1] if hits else DEFAULT_CLASS
