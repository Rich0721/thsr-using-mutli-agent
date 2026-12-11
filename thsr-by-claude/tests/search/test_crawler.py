import datetime
import unittest
from unittest import mock

from selenium.common.exceptions import TimeoutException

from src.search import crawler as crawler_module
from src.search.crawler import SearchUnavailableError
from src.search.crawler import ThsrSearchCrawler

DATE = datetime.date(2026, 12, 31)
TIME = datetime.time(8, 30)


class CrawlerTest(unittest.TestCase):
    def test_success_flow_and_quit(self):
        driver = mock.MagicMock()
        driver.page_source = "<html></html>"
        with mock.patch.object(
            crawler_module, "WebDriverWait"
        ) as wait_cls, mock.patch.object(
            crawler_module, "Select"
        ) as select_cls:
            html = ThsrSearchCrawler(lambda: driver).fetch_timetable_html(
                "台北", "左營", DATE, TIME
            )
        self.assertEqual(html, "<html></html>")
        driver.get.assert_called_once_with(crawler_module.URL)
        select = select_cls.return_value
        select.select_by_value.assert_called_once_with("tot-1")
        select.select_by_visible_text.assert_has_calls(
            [mock.call("台北"), mock.call("左營")]
        )
        values = [c.args[2] for c in driver.execute_script.call_args_list]
        self.assertEqual(values, ["2026/12/31", "08:30"])
        driver.find_element.return_value.click.assert_called_once()
        self.assertEqual(wait_cls.return_value.until.call_count, 2)
        driver.quit.assert_called_once()

    def test_timeout_wrapped_and_quit(self):
        driver = mock.MagicMock()
        with mock.patch.object(
            crawler_module, "WebDriverWait"
        ) as wait_cls:
            wait_cls.return_value.until.side_effect = TimeoutException()
            with self.assertRaises(SearchUnavailableError):
                ThsrSearchCrawler(lambda: driver).fetch_timetable_html(
                    "台北", "左營", DATE, TIME
                )
        driver.quit.assert_called_once()

    def test_driver_creation_failure_wrapped(self):
        from selenium.common.exceptions import WebDriverException

        def factory():
            raise WebDriverException("boom")

        with self.assertRaises(SearchUnavailableError):
            ThsrSearchCrawler(factory).fetch_timetable_html(
                "台北", "左營", DATE, TIME
            )


if __name__ == "__main__":
    unittest.main()
