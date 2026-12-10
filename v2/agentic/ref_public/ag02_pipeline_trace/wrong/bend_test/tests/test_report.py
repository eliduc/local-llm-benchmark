import unittest

from telemtrace.report import summarize

LOG = ['inlet:75:V:0.5',
 'deck:30:kV:0.7',
 'well:367:mV:1.25',
 'inlet:71:V:1.6',
 'deck:419:mV:1.75',
 'well:2:kV:2.1']

QUIET = ['# service log', 'inlet:674:mV:3', '', 'deck:800:mV:3', '   ', 'well:465:mV:5']


class ReportTests(unittest.TestCase):
    def test_summary(self):
        self.assertEqual(summarize(LOG, width_ms=500), [(0, 2, 74965, 30000003, 30074968),
 (1000, 3, 394, 70965, 71781),
 (2000, 1, 2000027, 2000027, 2000027)])

    def test_comments_and_blank_lines_are_skipped(self):
        self.assertEqual(summarize(QUIET), [(0, 2, 639, 803, 1442), (4000, 1, 492, 492, 492)])

    def test_no_lines(self):
        self.assertEqual(summarize([]), [])


if __name__ == "__main__":
    unittest.main()
