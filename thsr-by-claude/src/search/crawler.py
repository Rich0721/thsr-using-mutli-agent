"""以 Selenium 操作高鐵查詢頁。"""

import datetime
import functools
from typing import Callable

from selenium import webdriver
from selenium.common.exceptions import NoSuchElementException
from selenium.common.exceptions import TimeoutException
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as ec
from selenium.webdriver.support.ui import Select
from selenium.webdriver.support.ui import WebDriverWait

URL = (
    "https://www.thsrc.com.tw/ArticleContent/"
    "a3b630bb-1066-4352-a1ef-58c7b4e8ef7c"
)
WAIT_TIMEOUT_SECONDS = 15
COOKIE_DIALOG_WAIT_SECONDS = 5
HEADLESS_ARGUMENT = "--headless=new"
WINDOW_SIZE_ARGUMENT = "--window-size=1920,1080"
DESKTOP_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)
SEARCH_BUTTON_LOCATOR = (By.ID, "start-search")
LOADING_LOCATOR = (By.ID, "search-loading")
COOKIE_CONTAINER_LOCATOR = (By.CSS_SELECTOR, ".swal2-container")
COOKIE_AGREE_LOCATOR = (
    By.CSS_SELECTOR, ".swal2-container .swal2-confirm"
)
TICKET_TYPE_LOCATOR = (By.ID, "typesofticket")
ORIGIN_LOCATOR = (By.ID, "select_location01")
DESTINATION_LOCATOR = (By.ID, "select_location02")
DATE_LOCATOR = (By.ID, "Departdate03")
TIME_LOCATOR = (By.ID, "outWardTime")
ONE_WAY_VALUE = "tot-1"
SET_VALUE_SCRIPT = "arguments[0].value = arguments[1];"
DATE_FORMAT = "%Y/%m/%d"
TIME_FORMAT = "%H:%M"


class SearchUnavailableError(Exception):
    """無法取得查詢資料。"""


def _create_chrome_driver(show_browser: bool = False) -> webdriver.Chrome:
    """建立 Chrome driver；預設 headless，show_browser 時顯示瀏覽器。"""
    options = webdriver.ChromeOptions()
    options.add_argument(WINDOW_SIZE_ARGUMENT)
    if not show_browser:
        options.add_argument(HEADLESS_ARGUMENT)
        options.add_argument(f"--user-agent={DESKTOP_USER_AGENT}")
    return webdriver.Chrome(options=options)


class ThsrSearchCrawler(object):
    """開啟高鐵查詢頁並取得結果 HTML。"""

    def __init__(
        self,
        driver_factory: Callable[[], object] | None = None,
        show_browser: bool = False,
    ):
        self.__driver_factory = driver_factory or functools.partial(
            _create_chrome_driver, show_browser=show_browser
        )

    def fetch_timetable_html(
        self,
        origin: str,
        destination: str,
        date: datetime.date,
        time: datetime.time,
    ) -> str:
        """
        查詢並回傳結果 HTML

        parameters:
        origin (str): 出發站名
        destination (str): 到達站名
        date (datetime.date): 出發日期
        time (datetime.time): 出發時間

        returns:
        str: 查詢結果頁 HTML

        raises:
        SearchUnavailableError: 頁面操作失敗或逾時時拋出
        """
        driver = None
        try:
            driver = self.__driver_factory()
            return self._search(driver, origin, destination, date, time)
        except (
            TimeoutException,
            NoSuchElementException,
            WebDriverException,
        ) as error:
            raise SearchUnavailableError(
                f"Failed to fetch THSR timetable: {error}"
            ) from error
        finally:
            if driver is not None:
                driver.quit()

    def _search(
        self,
        driver: object,
        origin: str,
        destination: str,
        date: datetime.date,
        time: datetime.time,
    ) -> str:
        wait = WebDriverWait(driver, WAIT_TIMEOUT_SECONDS)
        driver.get(URL)
        wait.until(ec.element_to_be_clickable(SEARCH_BUTTON_LOCATOR))
        self._accept_cookie_dialog(driver, wait)
        Select(driver.find_element(*TICKET_TYPE_LOCATOR)).select_by_value(
            ONE_WAY_VALUE
        )
        Select(driver.find_element(*ORIGIN_LOCATOR)).select_by_visible_text(
            origin
        )
        Select(
            driver.find_element(*DESTINATION_LOCATOR)
        ).select_by_visible_text(destination)
        self._set_value(
            driver, DATE_LOCATOR, date.strftime(DATE_FORMAT)
        )
        self._set_value(
            driver, TIME_LOCATOR, time.strftime(TIME_FORMAT)
        )
        driver.find_element(*SEARCH_BUTTON_LOCATOR).click()
        wait.until(ec.invisibility_of_element_located(LOADING_LOCATOR))
        return driver.page_source

    @staticmethod
    def _accept_cookie_dialog(driver: object, wait: WebDriverWait) -> None:
        """若出現 Cookie 同意視窗則點擊「我同意」，未出現則略過。"""
        try:
            agree_button = WebDriverWait(
                driver, COOKIE_DIALOG_WAIT_SECONDS
            ).until(ec.element_to_be_clickable(COOKIE_AGREE_LOCATOR))
        except TimeoutException:
            return
        agree_button.click()
        wait.until(ec.invisibility_of_element_located(
            COOKIE_CONTAINER_LOCATOR
        ))

    @staticmethod
    def _set_value(driver: object, locator: tuple, value: str) -> None:
        element = driver.find_element(*locator)
        driver.execute_script(SET_VALUE_SCRIPT, element, value)
