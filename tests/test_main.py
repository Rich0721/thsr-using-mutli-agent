"""Tests for the command line boundary and timetable formatting."""

import contextlib
import datetime
import io
import sys
import types
import unittest
from unittest import mock

import main


class MainTests(unittest.TestCase):
    def setUp(self) -> None:
        self.module = types.ModuleType("src.thsr_crawler")
        self.module.TimetableSearchError = type(
            "TimetableSearchError", (Exception,), {}
        )
        self.module.search_timetable = mock.Mock(return_value=[])
        self.modules = mock.patch.dict(
            sys.modules, {"src.thsr_crawler": self.module}
        )
        self.modules.start()
        self.addCleanup(self.modules.stop)

    def test_valid_arguments_and_empty_result(self) -> None:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            status = main.main(
                ["-m", "search", "2", "11", "2028/02/29", "07:30"]
            )
        self.assertEqual(status, 0)
        self.assertIn("查無符合條件的班次", output.getvalue())
        self.module.search_timetable.assert_called_once_with(
            "台北", "左營", datetime.date(2028, 2, 29), "07:30"
        )

    def test_boundary_times_are_accepted(self) -> None:
        for value in ("00:00", "23:30"):
            with (
                self.subTest(value=value),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                main.main(["-m", "search", "2", "11", "2028/02/29", value])
                self.assertEqual(
                    self.module.search_timetable.call_args.args[-1], value
                )

    def test_invalid_inputs_do_not_search(self) -> None:
        cases = [
            ["-m", "search", "2", "11", "2028/02/30", "07:30"],
            ["-m", "search", "2", "11", "2028/2/09", "07:30"],
            ["-m", "search", "2", "12", "2028/02/09", "07:30"],
            ["-m", "search", "2", "2", "2028/02/09", "07:30"],
            ["-m", "search", "2", "11"],
            ["-m", "search", "2", "11", "2028/02/09"],
            ["-m", "search", "2", "11", "2028/02/09", "7:30"],
            ["-m", "search", "2", "11", "2028/02/09", "24:00"],
            ["-m", "search", "2", "11", "2028/02/09", "07:15"],
            ["-m", "unknown", "2", "11", "2028/02/09", "07:30"],
        ]
        for arguments in cases:
            with self.subTest(arguments=arguments):
                with contextlib.redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as raised:
                        main.main(arguments)
                self.assertEqual(raised.exception.code, 2)
        self.module.search_timetable.assert_not_called()

    def test_output_preserves_order_and_leading_zero(self) -> None:
        self.module.search_timetable.return_value = [
            types.SimpleNamespace(
                departure_time="06:00", arrival_time="07:30",
                train_number="001",
            ),
            types.SimpleNamespace(
                departure_time="06:30", arrival_time="08:00",
                train_number="003",
            ),
        ]
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            status = main.main(
                ["-m", "search", "2", "11", "2028/02/29", "07:30"]
            )
        lines = output.getvalue().splitlines()
        self.assertEqual(status, 0)
        self.assertEqual(lines[0].split(), ["出發時間", "到達時間", "車次"])
        self.assertEqual(lines[1].split(), ["06:00", "07:30", "001"])
        self.assertEqual(lines[2].split(), ["06:30", "08:00", "003"])

    def test_search_failure_goes_to_stderr(self) -> None:
        self.module.search_timetable.side_effect = (
            self.module.TimetableSearchError("網站逾時")
        )
        output = io.StringIO()
        errors = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            status = main.main(
                ["-m", "search", "2", "11", "2028/02/29", "07:30"]
            )
        self.assertEqual(status, 1)
        self.assertEqual(output.getvalue(), "")
        self.assertIn("網站逾時", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
