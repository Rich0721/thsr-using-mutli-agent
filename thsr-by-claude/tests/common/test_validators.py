import datetime
import unittest

from src.common.validators import parse_date
from src.common.validators import parse_time
from src.common.validators import validate_route


class ValidatorsTest(unittest.TestCase):
    def test_same_station_fails(self):
        with self.assertRaises(ValueError):
            validate_route("1", "1")

    def test_different_station_ok(self):
        validate_route("1", "2")

    def test_valid_dates(self):
        self.assertEqual(
            parse_date("2026/12/31"), datetime.date(2026, 12, 31)
        )

    def test_invalid_dates(self):
        for value in ["2026-12-31", "2026/2/30", "2026/13/01", ""]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_date(value)

    def test_valid_times(self):
        self.assertEqual(parse_time("00:00"), datetime.time(0, 0))
        self.assertEqual(parse_time("08:30"), datetime.time(8, 30))
        self.assertEqual(parse_time("23:30"), datetime.time(23, 30))
        self.assertEqual(parse_time("08:00"), datetime.time(8, 0))

    def test_invalid_times(self):
        for value in ["08:15", "8:00", "24:00", ""]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_time(value)


if __name__ == "__main__":
    unittest.main()
