def day_kind(day):
    """Kind of an ISO date string: "holiday", "weekend" or "regular" (rules: trading_calendar)."""
    date = datetime.date.fromisoformat(day)
    if (date.month, date.day) in FIXED_HOLIDAYS or day in ONE_OFF_CLOSURES:
        return "holiday"
    if date.isoweekday() in WEEKEND_DAYS:
        return "weekend"
    return "regular"
