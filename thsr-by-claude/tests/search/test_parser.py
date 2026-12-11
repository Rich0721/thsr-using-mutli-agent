import pathlib
import unittest

from src.search.parser import TrainSchedule
from src.search.parser import parse_timetable

FIXTURE = (
    pathlib.Path(__file__).parent.parent / "fixtures" / "search_result.html"
)


class ParserTest(unittest.TestCase):
    def test_multiple_rows_skip_incomplete(self):
        html = FIXTURE.read_text(encoding="utf-8")
        self.assertEqual(
            parse_timetable(html),
            [
                TrainSchedule("0603", "06:30", "08:05"),
                TrainSchedule("1234", "23:30", "01:05"),
            ],
        )

    def test_empty_result(self):
        html = '<div id="ttab-01"></div>'
        self.assertEqual(parse_timetable(html), [])


if __name__ == "__main__":
    unittest.main()
