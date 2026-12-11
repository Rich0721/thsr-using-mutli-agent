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
        self.assertEqual(wait_cls.return_value.until.call_count, 4)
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

    def _run_cookie_case(self, short_error=None, gone_error=None):
        driver = mock.MagicMock()
        driver.page_source = "<html></html>"
        agree = mock.MagicMock()
        events = []
        driver.find_element.side_effect = lambda *a: (
            events.append(a[1]) or mock.MagicMock()
        )
        agree.click.side_effect = lambda: events.append("agree-click")
        short_wait = mock.Mock()
        short_wait.until.side_effect = (
            short_error if short_error is not None else [agree]
        )
        long_wait = mock.Mock()
        results = [None, None, None]
        if gone_error is not None:
            results[1] = gone_error
        long_wait.until.side_effect = results

        def fake_wait(_driver, timeout):
            if timeout == crawler_module.COOKIE_DIALOG_WAIT_SECONDS:
                return short_wait
            return long_wait

        with mock.patch.object(
            crawler_module, "WebDriverWait", side_effect=fake_wait
        ), mock.patch.object(crawler_module, "Select"):
            try:
                html = ThsrSearchCrawler(
                    lambda: driver
                ).fetch_timetable_html("台北", "左營", DATE, TIME)
            except SearchUnavailableError:
                html = None
        return driver, agree, events, long_wait, html

    def test_cookie_dialog_clicked_before_ticket_type(self):
        driver, agree, events, long_wait, html = self._run_cookie_case()
        agree.click.assert_called_once()
        self.assertEqual(html, "<html></html>")
        self.assertEqual(long_wait.until.call_count, 3)
        self.assertIn("typesofticket", events)
        self.assertLess(
            events.index("agree-click"), events.index("typesofticket")
        )

    def test_cookie_dialog_absent_continues(self):
        driver, agree, events, long_wait, html = self._run_cookie_case(
            short_error=TimeoutException()
        )
        agree.click.assert_not_called()
        self.assertEqual(html, "<html></html>")
        driver.quit.assert_called_once()

    def test_cookie_dialog_not_closing_raises_and_quits(self):
        driver, agree, events, long_wait, html = self._run_cookie_case(
            gone_error=TimeoutException()
        )
        self.assertIsNone(html)
        driver.quit.assert_called_once()
        self.assertNotIn("typesofticket", events)

    def test_cancel_button_never_used(self):
        self.assertNotIn(
            "swal2-cancel", crawler_module.COOKIE_AGREE_LOCATOR[1]
        )

    def _chrome_arguments(self, **kwargs):
        with mock.patch.object(
            crawler_module.webdriver, "Chrome"
        ) as chrome:
            crawler_module._create_chrome_driver(**kwargs)
        return chrome.call_args.kwargs["options"].arguments

    def test_default_driver_is_headless_with_window_and_ua(self):
        args = self._chrome_arguments()
        self.assertIn("--headless=new", args)
        self.assertIn("--window-size=1920,1080", args)
        self.assertIn(
            f"--user-agent={crawler_module.DESKTOP_USER_AGENT}", args
        )
        self.assertNotIn("HeadlessChrome", crawler_module.DESKTOP_USER_AGENT)

    def test_show_browser_driver_not_headless(self):
        args = self._chrome_arguments(show_browser=True)
        self.assertNotIn("--headless=new", args)
        self.assertIn("--window-size=1920,1080", args)
        self.assertFalse(any(a.startswith("--user-agent") for a in args))

    def test_crawler_show_browser_uses_default_factory(self):
        driver = mock.MagicMock()
        with mock.patch.object(
            crawler_module, "_create_chrome_driver", return_value=driver
        ) as factory, mock.patch.object(
            crawler_module, "WebDriverWait"
        ), mock.patch.object(crawler_module, "Select"):
            ThsrSearchCrawler(show_browser=True).fetch_timetable_html(
                "台北", "左營", DATE, TIME
            )
        factory.assert_called_once_with(show_browser=True)

    def test_injected_factory_wins_over_show_browser(self):
        driver = mock.MagicMock()
        injected = mock.Mock(return_value=driver)
        with mock.patch.object(
            crawler_module, "_create_chrome_driver"
        ) as factory, mock.patch.object(
            crawler_module, "WebDriverWait"
        ), mock.patch.object(crawler_module, "Select"):
            ThsrSearchCrawler(
                injected, show_browser=True
            ).fetch_timetable_html("台北", "左營", DATE, TIME)
        injected.assert_called_once_with()
        factory.assert_not_called()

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
