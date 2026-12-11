import contextlib
import datetime
import io
import unittest
from unittest import mock

import main
from src.search.crawler import SearchUnavailableError
from src.search.parser import TrainSchedule


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main.main(argv)
    return code, out.getvalue(), err.getvalue()


class MainTest(unittest.TestCase):
    def test_success(self):
        schedules = [TrainSchedule("0603", "06:30", "08:05")]
        with mock.patch.object(
            main, "search_tickets", return_value=schedules
        ) as service:
            code, out, _ = run(
                ["-m", "search", "2", "11", "2026/12/31", "08:30"]
            )
        self.assertEqual(code, 0)
        service.assert_called_once_with(
            "2",
            "11",
            datetime.date(2026, 12, 31),
            datetime.time(8, 30),
            show_browser=False,
        )
        self.assertIn("0603", out)

    def test_show_browser_flag(self):
        with mock.patch.object(
            main, "search_tickets", return_value=[]
        ) as service:
            code, _, _ = run(
                ["-m", "search", "2", "11", "2026/12/31", "08:30",
                 "--show-browser"]
            )
        self.assertEqual(code, 0)
        self.assertTrue(service.call_args.kwargs["show_browser"])

    def test_show_browser_with_invalid_input(self):
        with mock.patch.object(main, "search_tickets") as service:
            code, _, _ = run(
                ["-m", "search", "3", "3", "2026/12/31", "08:30",
                 "--show-browser"]
            )
        self.assertEqual(code, 2)
        service.assert_not_called()

    def test_empty_result(self):
        with mock.patch.object(main, "search_tickets", return_value=[]):
            code, out, _ = run(
                ["-m", "search", "2", "11", "2026/12/31", "08:30"]
            )
        self.assertEqual(code, 0)
        self.assertIn("查無車次資訊", out)

    def test_invalid_inputs(self):
        cases = [
            ["-m", "search", "2", "11", "2026/12/31"],
            ["-m", "search", "0", "11", "2026/12/31", "08:30"],
            ["-m", "search", "2", "12", "2026/12/31", "08:30"],
            ["-m", "search", "3", "3", "2026/12/31", "08:30"],
            ["-m", "search", "2", "11", "2026-12-31", "08:30"],
            ["-m", "search", "2", "11", "2026/12/31", "08:15"],
            ["-m", "other", "2", "11", "2026/12/31", "08:30"],
        ]
        for argv in cases:
            with self.subTest(argv=argv):
                with mock.patch.object(main, "search_tickets") as service:
                    code, _, err = run(argv)
                self.assertEqual(code, 2)
                self.assertTrue(err)
                service.assert_not_called()

    def test_unavailable(self):
        with mock.patch.object(
            main, "search_tickets", side_effect=SearchUnavailableError()
        ):
            code, out, _ = run(
                ["-m", "search", "2", "11", "2026/12/31", "08:30"]
            )
        self.assertEqual(code, 1)
        self.assertIn("無法取得查詢資料，請稍後再試", out)


if __name__ == "__main__":
    unittest.main()
