import unittest

from src.search.parser import TrainSchedule
from src.search.renderer import render_table


class RendererTest(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(render_table([]), "查無車次資訊")

    def test_table(self):
        output = render_table(
            [
                TrainSchedule("0603", "06:30", "08:05"),
                TrainSchedule("123", "23:30", "01:05"),
            ]
        )
        self.assertEqual(
            output.split("\n"),
            [
                "出發時間 | 到達時間 | 車次",
                "---------+----------+-----",
                "06:30    | 08:05    | 0603",
                "23:30    | 01:05    | 123",
            ],
        )


if __name__ == "__main__":
    unittest.main()
