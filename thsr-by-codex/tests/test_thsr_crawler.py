"""Exercise the website integration with browser doubles."""

import datetime
import unittest
from unittest import mock

from selenium.common.exceptions import TimeoutException
from selenium.common.exceptions import WebDriverException

from src import thsr_crawler as crawler


def element(text: str = "", visible: bool = True) -> mock.Mock:
    result = mock.Mock()
    result.text = text
    result.is_displayed.return_value = visible
    result.get_attribute.return_value = text
    return result


def row(departure: str, arrival: str, number: str, visible: bool = True):
    result = element(visible=visible)
    result.find_elements.side_effect = [
        [element(departure), element(arrival)], [element(number)]
    ]
    return result


class CrawlerTests(unittest.TestCase):
    def test_return_waits_for_outbound_rows_before_reading_return(self) -> None:
        driver = mock.Mock()
        outbound = element()
        outbound.find_elements.side_effect = [
            [], [row("07:30", "09:00", "001")],
        ]
        driver.find_elements.return_value = [outbound]
        inbound = element(visible=False)
        inbound.get_attribute.return_value = crawler.NO_TRAINS
        driver.execute_script.return_value = inbound
        with mock.patch.object(crawler.ec, "alert_is_present",
                               return_value=lambda _: False):
            self.assertIs(crawler._read_return_result(driver), False)
            self.assertEqual(crawler._read_return_result(driver), (
                [crawler.TrainSchedule("07:30", "09:00", "001")], []
            ))

    def test_return_rejects_malformed_outbound_row(self) -> None:
        driver = mock.Mock()
        outbound = element()
        malformed = element()
        malformed.find_elements.return_value = []
        outbound.find_elements.return_value = [malformed]
        driver.find_elements.return_value = [outbound]
        with mock.patch.object(crawler.ec, "alert_is_present",
                               return_value=lambda _: False):
            with self.assertRaises(crawler.TimetableSearchError):
                crawler._read_return_result(driver)

    def test_return_form_submits_both_legs_and_closes(self) -> None:
        driver = mock.Mock()
        origin = mock.Mock()
        date_field, time_field = mock.Mock(), mock.Mock()
        wait = mock.Mock()
        wait.until.side_effect = [origin, True, ([], [])]
        driver.execute_script.return_value = True
        with mock.patch.object(crawler.webdriver, "Chrome", return_value=driver), \
             mock.patch.object(crawler, "WebDriverWait", return_value=wait), \
             mock.patch.object(crawler, "_select_station"), \
             mock.patch.object(crawler, "Select") as select, \
             mock.patch.object(crawler, "_return_field",
                               side_effect=[date_field, time_field]):
            actual = crawler.search_return_timetable(
                "台北", "左營", datetime.date(2028, 2, 29), "07:30",
                datetime.date(2028, 3, 1), "18:00")
        self.assertEqual(actual, ([], []))
        select.return_value.select_by_visible_text.assert_called_once_with("去回程")
        call = driver.execute_script.call_args
        self.assertEqual(call.args[1:5], ("2028/02/29", "07:30",
                                         "2028/03/01", "18:00"))
        self.assertEqual(call.args[0].count(".click()"), 1)
        driver.quit.assert_called_once()

    def test_hidden_return_tab_is_read(self) -> None:
        driver = mock.Mock()
        inbound = element(visible=False)
        inbound.get_attribute.return_value = "班次"
        inbound.find_elements.return_value = [row("18:00", "20:00", "001", False)]
        driver.execute_script.return_value = inbound
        with mock.patch.object(crawler, "_read_result", return_value=[]):
            result = crawler._read_return_result(driver)
        self.assertEqual(result, ([], [crawler.TrainSchedule("18:00", "20:00", "001")]))

    def test_return_form_failure_closes_browser(self) -> None:
        driver = mock.Mock()
        driver.execute_script.return_value = False
        wait = mock.Mock()
        wait.until.side_effect = [mock.Mock(), True]
        with mock.patch.object(crawler.webdriver, "Chrome", return_value=driver), \
             mock.patch.object(crawler, "WebDriverWait", return_value=wait), \
             mock.patch.object(crawler, "_select_station"), \
             mock.patch.object(crawler, "Select"), \
             mock.patch.object(crawler, "_return_field", return_value=mock.Mock()):
            with self.assertRaises(crawler.TimetableSearchError):
                crawler.search_return_timetable(
                    "台北", "左營", datetime.date(2028, 2, 29), "07:30",
                    datetime.date(2028, 3, 1), "18:00")
        driver.quit.assert_called_once()

    def test_reads_only_visible_rows_in_order(self) -> None:
        driver = mock.Mock()
        driver.switch_to.alert.side_effect = RuntimeError("no alert")
        container = element()
        container.find_elements.return_value = [
            row("06:00", "07:30", "001"),
            row("07:00", "08:30", "002", False),
            row("08:00", "09:30", "003"),
        ]
        driver.find_elements.return_value = [container]
        with mock.patch.object(crawler.ec, "alert_is_present", return_value=lambda _: False):
            actual = crawler._read_result(driver)
        self.assertEqual(actual, [
            crawler.TrainSchedule("06:00", "07:30", "001"),
            crawler.TrainSchedule("08:00", "09:30", "003"),
        ])

    def test_no_trains_is_distinct_from_missing_result(self) -> None:
        driver = mock.Mock()
        driver.find_elements.return_value = [element(crawler.NO_TRAINS)]
        with mock.patch.object(crawler.ec, "alert_is_present", return_value=lambda _: False):
            self.assertEqual(crawler._read_result(driver), [])
            driver.find_elements.return_value = []
            self.assertIs(crawler._read_result(driver), False)

    def test_form_values_submit_once_and_close(self) -> None:
        driver = mock.Mock()
        origin = mock.Mock()
        destination = mock.Mock()
        ticket = mock.Mock()
        driver.find_element.side_effect = lambda _, value: {
            "select_location02": destination, "typesofticket": ticket,
        }[value]
        wait = mock.Mock()
        wait.until.side_effect = [origin, True, (True, [])]
        driver.execute_script.return_value = True
        with mock.patch.object(crawler.webdriver, "Chrome", return_value=driver), \
             mock.patch.object(crawler, "WebDriverWait", return_value=wait), \
             mock.patch.object(crawler, "_select_station") as select_station, \
             mock.patch.object(crawler, "Select") as select:
            actual = crawler.search_timetable(
                "台北", "左營", datetime.date(2026, 12, 9), "07:30"
            )
        self.assertEqual(actual, [])
        self.assertEqual(select_station.call_args_list, [
            mock.call(origin, "台北"), mock.call(destination, "左營")
        ])
        select.return_value.select_by_value.assert_called_once_with("tot-1")
        self.assertIn(".click()", driver.execute_script.call_args.args[0])
        self.assertEqual(driver.execute_script.call_args.args[1], "2026/12/09")
        self.assertEqual(driver.execute_script.call_args.args[2], "07:30")
        self.assertEqual(driver.execute_script.call_count, 1)
        driver.quit.assert_called_once()

    def test_delayed_date_initialization_precedes_submission(self) -> None:
        driver = mock.Mock()
        origin = mock.Mock()
        driver.execute_script.side_effect = [False, False, True, True]
        observed = []

        def until(condition):
            if not observed:
                observed.append("form")
                return origin
            if observed == ["form"]:
                self.assertFalse(condition(driver))
                self.assertFalse(condition(driver))
                self.assertTrue(condition(driver))
                observed.append("ready")
                return True
            return (True, [])

        wait = mock.Mock()
        wait.until.side_effect = until
        with mock.patch.object(crawler.webdriver, "Chrome", return_value=driver), \
             mock.patch.object(crawler, "WebDriverWait", return_value=wait), \
             mock.patch.object(crawler, "_select_station"), \
             mock.patch.object(crawler, "Select"):
            crawler.search_timetable(
                "台北", "左營", datetime.date(2026, 12, 9), "07:30"
            )
        calls = driver.execute_script.call_args_list
        self.assertEqual(len(calls), 4)
        self.assertTrue(all("minDate()" in call.args[0] for call in calls))
        self.assertNotIn(".click()", calls[0].args[0])
        self.assertIn(".click()", calls[3].args[0])
        self.assertIn("val() !== arguments[0]", calls[3].args[0])
        self.assertEqual(calls[3].args[1], "2026/12/09")
        self.assertEqual(calls[3].args[2], "07:30")

    def test_form_rejection_closes_driver(self) -> None:
        driver = mock.Mock()
        driver.execute_script.return_value = False
        wait = mock.Mock()
        wait.until.side_effect = [mock.Mock(), True]
        with (
            mock.patch.object(crawler.webdriver, "Chrome", return_value=driver),
            mock.patch.object(crawler, "WebDriverWait", return_value=wait),
            mock.patch.object(crawler, "_select_station"),
            mock.patch.object(crawler, "Select"),
        ):
            with self.assertRaisesRegex(
                crawler.TimetableSearchError, "官網未接受出發日期或時間"
            ):
                crawler.search_timetable(
                    "台北", "左營", datetime.date(2026, 12, 9), "07:30"
                )
        driver.quit.assert_called_once()

    def test_timeout_preserved_when_quit_fails(self) -> None:
        driver = mock.Mock()
        driver.quit.side_effect = WebDriverException("quit failed")
        wait = mock.Mock()
        wait.until.side_effect = TimeoutException()
        with mock.patch.object(crawler.webdriver, "Chrome", return_value=driver), \
             mock.patch.object(crawler, "WebDriverWait", return_value=wait), \
             self.assertLogs(crawler.LOGGER, level="WARNING"):
            with self.assertRaises(crawler.TimetableSearchError) as raised:
                crawler.search_timetable(
                    "台北", "左營", datetime.date.today(), "07:30"
                )
        self.assertIn("載入官網表單", str(raised.exception))
        self.assertIsInstance(raised.exception.__cause__, TimeoutException)

    def test_timeout_closes_driver(self) -> None:
        driver = mock.Mock()
        wait = mock.Mock()
        wait.until.side_effect = TimeoutException()
        with mock.patch.object(crawler.webdriver, "Chrome", return_value=driver), \
             mock.patch.object(crawler, "WebDriverWait", return_value=wait):
            with self.assertRaises(crawler.TimetableSearchError):
                crawler.search_timetable(
                    "台北", "左營", datetime.date.today(), "07:30"
                )
        driver.quit.assert_called_once()

    def test_station_name_normalization(self) -> None:
        select = mock.Mock()
        select.options = [element("臺北站"), element("左營")]
        with mock.patch.object(crawler, "Select", return_value=select):
            crawler._select_station(mock.Mock(), "台北")
        select.select_by_visible_text.assert_called_once_with("臺北站")


if __name__ == "__main__":
    unittest.main()
