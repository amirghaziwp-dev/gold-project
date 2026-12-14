import datetime
import unittest

from core import jalali


class JalaliTests(unittest.TestCase):
    def test_nowruz_1404(self):
        self.assertEqual(jalali.to_jalali(datetime.date(2025, 3, 21)), (1404, 1, 1))

    def test_round_trip(self):
        d = datetime.date(2026, 11, 8)
        j = jalali.to_jalali(d)
        self.assertEqual(jalali.jalali_to_gregorian(*j), (2026, 11, 8))

    def test_parse_persian_digits(self):
        self.assertEqual(jalali.parse_jalali("۱۴۰۴/۰۱/۰۱"), datetime.date(2025, 3, 21))

    def test_parse_invalid(self):
        self.assertIsNone(jalali.parse_jalali("1405/07/31"))
        self.assertIsNone(jalali.parse_jalali("abc"))
        self.assertIsNone(jalali.parse_jalali("1405/13/01"))


if __name__ == "__main__":
    unittest.main()
