import unittest

from rotasheet.pay import shift_pay_cents, split_overtime
from rotasheet.shifts import InvalidShift, paid_minutes
from rotasheet.week import week_summary


class PayTests(unittest.TestCase):
    def test_short_shift_is_paid_in_full(self):
        self.assertEqual(paid_minutes(450, 624), 174)

    def test_long_shift_loses_the_break(self):
        self.assertEqual(paid_minutes(420, 824), 372)

    def test_shift_at_the_break_threshold(self):
        self.assertEqual(paid_minutes(480, 840), 360)

    def test_partial_block(self):
        self.assertEqual(paid_minutes(390, 687), 294)

    def test_overtime_split(self):
        self.assertEqual(split_overtime(510), (0, 510))

    def test_regular_shift_pay(self):
        self.assertEqual(shift_pay_cents(450, 624, 1550), 4495)

    def test_week_summary(self):
        week = [(420, 972), (570, 678), (510, 912)]
        self.assertEqual(week_summary(week, 1550), {'paid_min': 1002, 'overtime_min': 522, 'pay_cents': 32627})

    def test_zero_length_shift_rejected(self):
        with self.assertRaises(InvalidShift):
            paid_minutes(600, 600)


if __name__ == "__main__":
    unittest.main()
