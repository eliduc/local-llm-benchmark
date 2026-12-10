"""Pay of a single shift."""
from .rules import DAILY_MIN, OVERTIME_PERCENT
from .shifts import paid_minutes


def split_overtime(paid_min):
    overtime = max(0, paid_min - DAILY_MIN)
    return paid_min - overtime, overtime


def shift_pay_cents(start_min, end_min, rate_cents_per_hour):
    regular, overtime = split_overtime(paid_minutes(start_min, end_min))
    weighted = regular * 100 + overtime * OVERTIME_PERCENT
    return weighted * rate_cents_per_hour // 6000
