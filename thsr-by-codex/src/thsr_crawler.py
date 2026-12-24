"""Read the initial timetable result from the THSR website."""

import datetime
import logging
import re
from dataclasses import dataclass

from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.common.exceptions import UnexpectedAlertPresentException
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as ec
from selenium.webdriver.support.ui import Select
from selenium.webdriver.support.ui import WebDriverWait


URL = (
    "https://www.thsrc.com.tw/ArticleContent/"
    "a3b630bb-1066-4352-a1ef-58c7b4e8ef7c"
)
WAIT_SECONDS = 25
LOGGER = logging.getLogger(__name__)
NO_TRAINS = "查詢結果無適用車次"


@dataclass(frozen=True)
class TrainSchedule(object):
    departure_time: str
    arrival_time: str
    train_number: str


class TimetableSearchError(Exception):
    """A browser or website problem prevented a timetable search."""


def _normalize_station(name: str) -> str:
    return name.strip().replace("臺", "台").removesuffix("站")


def _select_station(element: object, name: str) -> None:
    select = Select(element)
    for option in select.options:
        if _normalize_station(option.text) == _normalize_station(name):
            select.select_by_visible_text(option.text)
            return
    raise TimetableSearchError(f"官網找不到車站：{name}")


def _date_picker_ready(driver: object) -> bool:
    return driver.execute_script(
        "const picker = $('#Departdate03').data('DateTimePicker');"
        "return !!(picker && picker.minDate() && picker.maxDate());"
    )


def _read_result(
    driver: object, *, wait_for_rows: bool = False,
) -> list[TrainSchedule] | bool:
    alert = driver.switch_to.alert if ec.alert_is_present()(driver) else None
    if alert:
        message = alert.text
        alert.accept()
        raise TimetableSearchError(f"官網拒絕查詢：{message}")
    results = driver.find_elements(By.ID, "timeTableTrain_S")
    if not results or not results[0].is_displayed():
        return False
    container = results[0]
    if NO_TRAINS in container.text:
        return []
    return _parse_rows(container, include_hidden=False,
                       wait_for_rows=wait_for_rows)


def _parse_rows(
    container: object, *, include_hidden: bool, wait_for_rows: bool = False,
) -> list[TrainSchedule] | bool:
    rows = container.find_elements(By.CSS_SELECTOR, "a.tr-row[name='timeTable']")
    visible_rows = [row for row in rows if include_hidden or row.is_displayed()]
    if not visible_rows:
        if wait_for_rows:
            return False
        raise TimetableSearchError("官網結果結構不符合預期")
    schedules = []
    for row in visible_rows:
        times = row.find_elements(By.CSS_SELECTOR, ".tr-td > span.font-16r.darkgray")
        numbers = row.find_elements(By.CSS_SELECTOR, ".tr-td.train")
        if len(times) != 2 or len(numbers) != 1:
            raise TimetableSearchError("官網班次欄位不符合預期")
        departure, arrival = (
            item.get_attribute("textContent").strip() for item in times
        )
        number = numbers[0].get_attribute("textContent").strip()
        if not all((re.fullmatch(r"\d{2}:\d{2}", departure),
                    re.fullmatch(r"\d{2}:\d{2}", arrival),
                    re.fullmatch(r"\d+", number))):
            raise TimetableSearchError(
                f"官網班次資料不符合預期：{departure!r} {arrival!r} {number!r}"
            )
        schedules.append(TrainSchedule(departure, arrival, number))
    return schedules


def _return_field(driver: object, label: str) -> object:
    """Find the input associated with a visible form label."""
    element = driver.execute_script(
        "const label = [...document.querySelectorAll('label')]"
        ".find(e => e.textContent.trim() === arguments[0]);"
        "if (!label) return null;"
        "if (label.htmlFor) return document.getElementById(label.htmlFor);"
        "for (let e = label; e && e !== document.body; e = e.parentElement) {"
        "  const inputs = e.querySelectorAll('input, select');"
        "  if (inputs.length === 1) return inputs[0];"
        "} return null;", label,
    )
    if element is None:
        raise TimetableSearchError(f"官網找不到欄位：{label}")
    return element


def _read_return_result(driver: object) -> tuple | bool:
    outbound = _read_result(driver, wait_for_rows=True)
    if outbound is False:
        return False
    container = driver.execute_script(
        "const link = [...document.querySelectorAll('a')]"
        ".find(e => e.textContent.trim() === '回程' && "
        "(e.getAttribute('href') || '').startsWith('#'));"
        "if (!link) return null;"
        "return document.getElementById(link.getAttribute('href').slice(1));"
    )
    if container is None:
        return False
    text = container.get_attribute("textContent") or ""
    if NO_TRAINS in text:
        return outbound, []
    rows = container.find_elements(By.CSS_SELECTOR, "a.tr-row[name='timeTable']")
    if not rows:
        return False
    return outbound, _parse_rows(container, include_hidden=True)


def search_return_timetable(
    origin: str, destination: str, departure_date: datetime.date,
    departure_time: str, return_date: datetime.date, return_time: str,
) -> tuple[list[TrainSchedule], list[TrainSchedule]]:
    driver = None
    phase = "啟動瀏覽器"
    try:
        options = webdriver.ChromeOptions()
        options.add_argument("--headless=new")
        options.add_argument("--window-size=1920,1080")
        driver = webdriver.Chrome(options=options)
        driver.set_page_load_timeout(WAIT_SECONDS)
        phase = "載入官網表單"
        driver.get(URL)
        wait = WebDriverWait(driver, WAIT_SECONDS)
        start = wait.until(ec.presence_of_element_located(
            (By.ID, "select_location01")
        ))
        _select_station(start, origin)
        _select_station(driver.find_element(By.ID, "select_location02"),
                        destination)
        Select(driver.find_element(By.ID, "typesofticket"))\
            .select_by_visible_text("去回程")
        return_date_field = _return_field(driver, "回程日期")
        return_time_field = _return_field(driver, "回程時間")
        phase = "設定去回程日期及時間"
        wait.until(lambda browser: browser.execute_script(
            "const a = $('#Departdate03').data('DateTimePicker');"
            "const b = $(arguments[0]).data('DateTimePicker');"
            "return !!(a && a.minDate() && a.maxDate() && "
            "b && b.minDate() && b.maxDate());", return_date_field,
        ))
        submitted = driver.execute_script(
            "const a = $('#Departdate03').data('DateTimePicker');"
            "a.date(moment(arguments[0], 'YYYY/MM/DD'));"
            "$('#outWardTime').val(arguments[1]).trigger('change');"
            "const b = $(arguments[4]).data('DateTimePicker');"
            "if (!b) return false;"
            "b.date(moment(arguments[2], 'YYYY/MM/DD'));"
            "$(arguments[5]).val(arguments[3]).trigger('change');"
            "if ($('#Departdate03').val() !== arguments[0] || "
            "$('#outWardTime').val() !== arguments[1] || "
            "$(arguments[4]).val() !== arguments[2] || "
            "$(arguments[5]).val() !== arguments[3]) return false;"
            "document.getElementById('start-search').click(); return true;",
            departure_date.strftime("%Y/%m/%d"), departure_time,
            return_date.strftime("%Y/%m/%d"), return_time,
            return_date_field, return_time_field,
        )
        if not submitted:
            raise TimetableSearchError("官網未接受去回程日期或時間")
        phase = "提交查詢並等待結果"
        return wait.until(_read_return_result)
    except TimetableSearchError:
        raise
    except (TimeoutException, UnexpectedAlertPresentException,
            WebDriverException) as error:
        LOGGER.warning("高鐵查詢失敗：%s (%s)", phase, type(error).__name__)
        raise TimetableSearchError(f"{phase}失敗，請確認瀏覽器及網路") from error
    finally:
        if driver is not None:
            try:
                driver.quit()
            except WebDriverException:
                LOGGER.warning("關閉高鐵查詢瀏覽器失敗", exc_info=True)


def search_timetable(
    origin: str, destination: str, departure_date: datetime.date,
    departure_time: str,
) -> list[TrainSchedule]:
    driver = None
    phase = "啟動瀏覽器"
    try:
        options = webdriver.ChromeOptions()
        options.add_argument("--headless=new")
        options.add_argument("--window-size=1920,1080")
        driver = webdriver.Chrome(options=options)
        driver.set_page_load_timeout(WAIT_SECONDS)
        phase = "載入官網表單"
        driver.get(URL)
        wait = WebDriverWait(driver, WAIT_SECONDS)
        start = wait.until(ec.presence_of_element_located(
            (By.ID, "select_location01")
        ))
        _select_station(start, origin)
        _select_station(driver.find_element(By.ID, "select_location02"), destination)
        Select(driver.find_element(By.ID, "typesofticket")).select_by_value("tot-1")
        date_text = departure_date.strftime("%Y/%m/%d")
        phase = "設定出發日期"
        wait.until(_date_picker_ready)
        # Set, verify and submit in one browser event loop turn so a pending
        # date-picker rebuild cannot replace the value between these steps.
        submitted = driver.execute_script(
            "const picker = $('#Departdate03').data('DateTimePicker');"
            "if (!picker || !picker.minDate() || !picker.maxDate()) return false;"
            "picker.date(moment(arguments[0], 'YYYY/MM/DD'));"
            "$('#outWardTime').val(arguments[1]).trigger('change');"
            "if ($('#Departdate03').val() !== arguments[0] || "
            "$('#outWardTime').val() !== arguments[1]) return false;"
            "document.getElementById('start-search').click(); return true;",
            date_text, departure_time,
        )
        if not submitted:
            raise TimetableSearchError("官網未接受出發日期或時間")
        phase = "提交查詢並等待結果"
        # WebDriverWait treats an empty list as false, so wrap the result.
        result = wait.until(lambda browser: (
            (True, value) if (value := _read_result(browser)) is not False
            else False
        ))
        return result[1]
    except TimetableSearchError:
        raise
    except (TimeoutException, UnexpectedAlertPresentException, WebDriverException) as error:
        LOGGER.warning("高鐵查詢失敗：%s (%s)", phase, type(error).__name__)
        raise TimetableSearchError(f"{phase}失敗，請確認瀏覽器及網路") from error
    finally:
        if driver is not None:
            try:
                driver.quit()
            except WebDriverException:
                LOGGER.warning("關閉高鐵查詢瀏覽器失敗", exc_info=True)
