GRACE = 12             # minutes
BLOCK = 30             # minutes
RATE_DAY = 90          # cents per block
RATE_NIGHT = 45
DAY_START = 8 * 60     # minute of the day
DAY_END = 18 * 60
DAILY_CAP = 540
LOST_FEE = 2500
MEMBER_PERCENT = 25
DAY = 24 * 60


def parking_fee(entry, exit, lost_ticket=False, member=False):
    if exit < entry:
        raise ValueError("exit before entry")
    if lost_ticket:
        return LOST_FEE * (100 - MEMBER_PERCENT) // 100 if member else LOST_FEE
    if exit - entry <= GRACE:
        return 0
    per_day = {}
    start = entry
    while start < exit:                              # every started block is charged in full
        day, minute = divmod(start, DAY)
        weekday = day % 7                            # 0 = Monday
        rate = RATE_DAY if weekday < 5 and DAY_START <= minute < DAY_END else RATE_NIGHT
        per_day[day] = per_day.get(day, 0) + rate
        start += BLOCK
    total = sum(min(charge, DAILY_CAP) for charge in per_day.values())
    if member:
        total = total * (100 - MEMBER_PERCENT) // 100
    return total
