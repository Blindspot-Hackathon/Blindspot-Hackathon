import tempfile
import unittest
from datetime import date
from pathlib import Path

import analyze
import sensitivity
import repeat


class SensitivityTests(unittest.TestCase):
    def test_missing_rainfall_does_not_become_dry(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'rain.csv'
            path.write_text('DATE,PRCP\n2024-01-01,0.1\n2024-01-03,0.1\n2024-01-04,0.1\n2024-01-05,0.4\n')
            wet = analyze.wet_days(path)
        self.assertNotIn(date(2024, 1, 3), wet)
        self.assertNotIn(date(2024, 1, 4), wet)
        self.assertTrue(wet[date(2024, 1, 5)])

    def test_address_normalization_preserves_unit_and_number(self):
        self.assertEqual(sensitivity.normalize('123 Main Street, #2'), '123 MAIN ST #2')
        self.assertNotEqual(sensitivity.normalize('123 Main Street #2'), sensitivity.normalize('123 Main Street #3'))

    def test_ranking_excludes_future_events(self):
        events = {'A': [date(2023, 1, 1)], 'B': [date(2025, 1, 1)]}
        self.assertEqual(repeat.rank(events, date(2024, 1, 1), 365), ['A'])

if __name__ == '__main__':
    unittest.main()
