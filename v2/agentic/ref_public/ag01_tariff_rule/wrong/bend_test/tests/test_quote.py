import unittest

from depotquote.quote import Overweight, quote_cents
from depotquote.zones import UnknownZone


class QuoteTests(unittest.TestCase):
    def test_mid_band_home_zone(self):
        self.assertEqual(quote_cents(7302, "N"), 876)

    def test_far_zone_scaling(self):
        self.assertEqual(quote_cents(360, "X"), 1081)

    def test_weight_on_band_limit(self):
        self.assertEqual(quote_cents(2000, "N"), 876)

    def test_fragile_far_zone(self):
        self.assertEqual(quote_cents(7302, "X", fragile=True), 1806)

    def test_fragile_small_parcel(self):
        self.assertEqual(quote_cents(158, "N", fragile=True), 495)

    def test_unknown_zone_rejected(self):
        with self.assertRaises(UnknownZone):
            quote_cents(360, "?")

    def test_overweight_rejected(self):
        with self.assertRaises(Overweight):
            quote_cents(20001, "N")


if __name__ == "__main__":
    unittest.main()
