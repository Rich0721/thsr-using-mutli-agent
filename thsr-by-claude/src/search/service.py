"""查詢高鐵時刻的服務流程。"""

import datetime

from src.common.stations import get_station_name
from src.search.crawler import ThsrSearchCrawler
from src.search.parser import TrainSchedule
from src.search.parser import parse_timetable


def search_tickets(
    origin_code: str,
    destination_code: str,
    date: datetime.date,
    time: datetime.time,
    crawler: ThsrSearchCrawler | None = None,
    show_browser: bool = False,
) -> list[TrainSchedule]:
    """
    依站點代碼查詢車次

    parameters:
    origin_code (str): 出發站代碼
    destination_code (str): 到達站代碼
    date (datetime.date): 出發日期
    time (datetime.time): 出發時間
    crawler (ThsrSearchCrawler | None): 可注入的爬蟲
    show_browser (bool): 是否以非 headless 顯示瀏覽器；
        有注入 crawler 時忽略

    returns:
    list[TrainSchedule]: 車次清單

    raises:
    ValueError: 站點代碼無效時拋出
    SearchUnavailableError: 無法取得查詢資料時拋出
    """
    origin = get_station_name(origin_code)
    destination = get_station_name(destination_code)
    active_crawler = crawler
    if active_crawler is None:
        active_crawler = ThsrSearchCrawler(show_browser=show_browser)
    html = active_crawler.fetch_timetable_html(
        origin, destination, date, time
    )
    return parse_timetable(html)
