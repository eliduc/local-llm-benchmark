def account_class(account):
    """Class of an account code (rules: account_classes)."""
    code = account.strip().upper()
    for prefix, name in CLASS_PREFIXES:
        if code.startswith(prefix):
            return name
    return DEFAULT_CLASS
