import datetime
import pathlib
import unittest
from unittest import mock

from src.search.crawler import SearchUnavailableError
from src.search.parser import TrainSchedule
from src.search.service import search_tickets

FIXTURE = (
    pathlib.Path(__file__).parent.parent / "fixtures" / "search_result.html"
)
DATE = datetime.date(2026, 12, 31)
TIME = datetime.time(8, 30)


class ServiceTest(unittest.TestCase):
    def test_search_returns_parsed(self):
        crawler = mock.Mock()
        crawler.fetch_timetable_html.return_value = FIXTURE.read_text(
            encoding="utf-8"
        )
        result = search_tickets("2", "11", DATE, TIME, crawler=crawler)
        crawler.fetch_timetable_html.assert_called_once_with(
            "台北", "左營", DATE, TIME
        )
        self.assertEqual(result[0], TrainSchedule("0603", "06:30", "08:05"))
        self.assertEqual(len(result), 2)

    def test_show_browser_passed_to_new_crawler(self):
        for flag in (True, False):
            with self.subTest(flag=flag):
                with mock.patch(
                    "src.search.service.ThsrSearchCrawler"
                ) as crawler_cls:
                    crawler_cls.return_value.fetch_timetable_html\
                        .return_value = "<div></div>"
                    search_tickets(
                        "2", "11", DATE, TIME, show_browser=flag
                    )
                crawler_cls.assert_called_once_with(show_browser=flag)

    def test_injected_crawler_ignores_show_browser(self):
        crawler = mock.Mock()
        crawler.fetch_timetable_html.return_value = "<div></div>"
        with mock.patch(
            "src.search.service.ThsrSearchCrawler"
        ) as crawler_cls:
            search_tickets(
                "2", "11", DATE, TIME, crawler=crawler, show_browser=True
            )
        crawler_cls.assert_not_called()

    def test_error_propagates(self):
        crawler = mock.Mock()
        crawler.fetch_timetable_html.side_effect = SearchUnavailableError()
        with self.assertRaises(SearchUnavailableError):
            search_tickets("2", "11", DATE, TIME, crawler=crawler)


if __name__ == "__main__":
    unittest.main()
