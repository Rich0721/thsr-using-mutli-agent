import unittest

from src.common.stations import get_station_name

EXPECTED = ["南港", "台北", "板橋", "桃園", "新竹", "苗栗", "台中",
            "彰化", "嘉義", "台南", "左營"]


class StationsTest(unittest.TestCase):
    def test_all_codes_map_to_names(self):
        for code, name in enumerate(EXPECTED, start=1):
            self.assertEqual(get_station_name(str(code)), name)

    def test_invalid_codes_raise(self):
        for code in ["0", "12", "a", "", "01"]:
            with self.subTest(code=code):
                with self.assertRaises(ValueError):
                    get_station_name(code)


if __name__ == "__main__":
    unittest.main()
