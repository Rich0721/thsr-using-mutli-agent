"""Book a THSR ticket after the user completes website verification."""

import datetime
import logging
import os
import re
import sys
from dataclasses import dataclass

from selenium import webdriver
from selenium.common.exceptions import NoSuchElementException
from selenium.common.exceptions import StaleElementReferenceException
from selenium.common.exceptions import TimeoutException
from selenium.common.exceptions import SessionNotCreatedException
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support import expected_conditions as ec
from selenium.webdriver.support.ui import Select
from selenium.webdriver.support.ui import WebDriverWait

from src.thsr_crawler import _normalize_station
from time import sleep


URL = "https://irs.thsrc.com.tw/IMINT/"
WAIT_SECONDS = 25
PAGE_LOAD_SECONDS = 30
USER_WAIT_SECONDS = 600
MAX_CAPTCHA_FAILURES = 3
LOGGER = logging.getLogger(__name__)
DISCOUNTS = {"早鳥65折": 0, "早鳥85折": 1, "早鳥9折": 2, "早鳥95折": 3}
DRIVER_PATH_ENV = "THSR_CHROMEDRIVER"
TIME_STABLE_POLLS = 3


class BookingError(Exception):
    """A classified booking failure suitable for display."""


@dataclass(frozen=True)
class TrainOption(object):
    departure: str
    discount: str
    radio: object


def _startup_failure_message(error: SessionNotCreatedException) -> str:
    message = error.msg or ""
    driver_version = re.search(
        r"This version of ChromeDriver only supports Chrome version (\d+)",
        message, re.IGNORECASE,
    )
    browser_version = re.search(
        r"Current browser version is (\d+(?:\.\d+){0,3})",
        message, re.IGNORECASE,
    )
    if driver_version and browser_version:
        browser_major = browser_version.group(1).split(".")[0]
        if driver_version.group(1) != browser_major:
            return (
                "訂票失敗：ChromeDriver 僅支援 Chrome "
                f"{driver_version.group(1)}，目前 Chrome 為 "
                f"{browser_version.group(1)}，請使用相容的 ChromeDriver"
            )
    if "user data directory is already in use" in message.lower():
        return "訂票失敗：Chrome 使用者資料目錄正被其他程序使用"
    return "訂票失敗：無法建立 Chrome 工作階段，請確認 Chrome 與驅動程式"


def _start_browser() -> object:
    driver_path = os.environ.get(DRIVER_PATH_ENV)
    options = webdriver.ChromeOptions()
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    try:
        if driver_path:
            driver = webdriver.Chrome(
                service=Service(executable_path=driver_path), options=options
            )
        else:
            driver = webdriver.Chrome(options=options)
    except SessionNotCreatedException as error:
        raise BookingError(_startup_failure_message(error)) from None
    try:
        driver.set_page_load_timeout(PAGE_LOAD_SECONDS)
    except WebDriverException:
        try:
            driver.quit()
        except WebDriverException:
            LOGGER.warning("關閉高鐵訂票瀏覽器失敗")
        raise
    return driver


def _select_station(element: object, station: str) -> None:
    select = Select(element)
    for option in select.options:
        if _normalize_station(option.text) == _normalize_station(station):
            select.select_by_visible_text(option.text)
            return
    raise BookingError("訂票失敗")


def _select_value(driver: object, by: str, name: str, value: str) -> None:
    select = Select(driver.find_element(by, name))
    select.select_by_value(value)
    if select.first_selected_option.get_attribute("value") != value:
        raise BookingError("訂票失敗")


def _set_date(driver: object, departure_date: datetime.date) -> None:
    element = driver.find_element(By.NAME, "toTimeInputField")
    start = element.get_attribute("date")
    end = element.get_attribute("limit")
    if not start or not end:
        raise BookingError("訂票失敗")
    try:
        earliest = datetime.datetime.strptime(start, "%Y/%m/%d").date()
        latest = datetime.datetime.strptime(end, "%Y/%m/%d").date()
    except ValueError as error:
        raise BookingError("訂票失敗") from error
    if not earliest <= departure_date <= latest:
        raise BookingError("尚未開放訂票")
    text = departure_date.strftime("%Y/%m/%d")
    driver.execute_script(
        "arguments[0].value = arguments[1];"
        "arguments[0].dispatchEvent(new Event('change', {bubbles:true}));",
        element, text,
    )
    if element.get_attribute("value") != text:
        raise BookingError("訂票失敗")


def _prepare_form(
    driver: object, wait: WebDriverWait, origin: str, destination: str,
    departure_date: datetime.date, departure_time: str,
) -> None:
    wait.until(ec.presence_of_element_located(
        (By.ID, "BookingS1Form_selectStartStation")
    ))
    cookies = driver.find_elements(By.ID, "cookieAccpetBtn")
    if cookies and cookies[0].is_displayed():
        cookies[0].click()
    _select_value(driver, By.ID, "BookingS1Form_tripCon_typesoftrip", "0")
    _select_value(driver, By.ID, "BookingS1Form_trainCon_trainRadioGroup", "0")
    _select_station(
        driver.find_element(By.ID, "BookingS1Form_selectStartStation"), origin
    )
    _select_station(
        driver.find_element(By.ID, "BookingS1Form_selectDestinationStation"),
        destination,
    )
    _set_date(driver, departure_date)
    expected_date = departure_date.strftime("%Y/%m/%d")
    previous_element = None
    stable_polls = 0

    def time_is_stable(browser: object) -> bool:
        nonlocal previous_element, stable_polls
        try:
            date = browser.find_element(By.NAME, "toTimeInputField")
            element = browser.find_element(By.NAME, "toTimeTable")
            if (date.get_attribute("value") != expected_date
                    or not element.is_displayed() or not element.is_enabled()):
                previous_element = None
                stable_polls = 0
                return False
            select = Select(element)
            options = [option for option in select.options
                       if option.text.strip() == departure_time]
            if not options or not options[0].is_enabled():
                previous_element = None
                stable_polls = 0
                return False
            if select.first_selected_option.text.strip() != departure_time:
                previous_element = None
                stable_polls = 0
                select.select_by_visible_text(departure_time)
                return False
            stable_polls = stable_polls + 1 if element == previous_element else 1
            previous_element = element
            return stable_polls >= TIME_STABLE_POLLS
        except (NoSuchElementException, StaleElementReferenceException):
            previous_element = None
            stable_polls = 0
            return False

    wait.until(time_is_stable)


def _wait_for_trains(driver: object) -> None:
    failures = 0
    previous_alert = None
    is_alert_closed = False

    def read_state(browser: object) -> bool:
        nonlocal failures, previous_alert, is_alert_closed
        if browser.find_elements(By.ID, "BookingS2Form"):
            return True
        alerts = browser.find_elements(By.ID, "divErrMSG")
        if alerts and alerts[0].is_displayed():
            alert = alerts[0]
            if alert != previous_alert:
                message = alert.text
                if not re.search(
                    r"驗證碼.{0,15}(錯誤|不正確|不符|有誤|失敗)", message
                ):
                    raise BookingError("訂票失敗")
                previous_alert = alert
                is_alert_closed = False
                failures += 1
                if failures >= MAX_CAPTCHA_FAILURES:
                    raise BookingError("驗證碼錯誤")
            if not is_alert_closed:
                close = alert.find_elements(By.CSS_SELECTOR, ".uk-alert-close")
                if not close:
                    raise BookingError("訂票失敗")
                close[0].click()
                is_alert_closed = True
                print("驗證碼錯誤，請重新輸入並送出查詢。", file=sys.stderr)
        else:
            previous_alert = None
            is_alert_closed = False
        return False

    def state(browser: object) -> bool:
        try:
            return read_state(browser)
        except StaleElementReferenceException:
            return False

    print("請在瀏覽器輸入驗證碼並點選開始查詢。", file=sys.stderr)
    WebDriverWait(driver, USER_WAIT_SECONDS).until(state)


def _pick_train(options: list[TrainOption], requested: str) -> TrainOption:
    def minutes(value: str) -> int:
        if not value or not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", value):
            raise BookingError("訂票失敗")
        hour, minute = map(int, value.split(":"))
        return hour * 60 + minute

    target = minutes(requested)
    eligible = [item for item in options if item.discount in DISCOUNTS
                or item.discount == ""]
    if not eligible:
        raise BookingError("訂票失敗")
    return min(
        eligible,
        key=lambda item: (
            DISCOUNTS.get(item.discount, len(DISCOUNTS)),
            abs(minutes(item.departure) - target),
        ),
    )


def _select_train(driver: object, wait: WebDriverWait, requested: str) -> None:
    container = wait.until(ec.presence_of_element_located(
        (By.ID, "BookingS2Form_TrainQueryDataViewPanel")
    ))
    options = []
    for row in container.find_elements(By.CSS_SELECTOR, "label.result-item"):
        if not row.is_displayed():
            continue
        radios = row.find_elements(By.CSS_SELECTOR, "input[type='radio']")
        if len(radios) != 1 or not radios[0].is_enabled():
            continue
        labels = row.find_elements(By.CSS_SELECTOR, ".discount .type.early-bird")
        names = [label.text.strip() for label in labels if label.text.strip()]
        known = [name for name in names if name in DISCOUNTS]
        discount = min(known, key=DISCOUNTS.get) if known else " ".join(names)
        options.append(TrainOption(
            radios[0].get_attribute("querydeparture"), discount, radios[0]
        ))
    chosen = _pick_train(options, requested)
    if not chosen.radio.is_selected():
        chosen.radio.click()
    if not chosen.radio.is_selected():
        raise BookingError("訂票失敗")
    driver.find_element(
        By.CSS_SELECTOR, "#BookingS2Form input[name='SubmitButton']"
    ).click()
    wait.until(ec.presence_of_element_located((By.ID, "idNumber")))


def _fill(element: object, value: str) -> None:
    element.clear()
    element.send_keys(value)
    if element.get_attribute("value") != value:
        raise BookingError("訂票失敗")


def _close_order_notice(driver: object, wait: WebDriverWait) -> None:
    flag_ids = (
        "isCreditCardInfo", "isStudentInfo", "isSeatNextTo",
        "isEarlyBirdRegister",
    )

    def notice_required(browser: object) -> object:
        if browser.execute_script("return document.readyState") != "complete":
            return False
        flags = [browser.find_elements(By.ID, name) for name in flag_ids]
        if any(not flag for flag in flags):
            return False
        values = [flag[0].get_attribute("value") for flag in flags]
        if any(value not in ("0", "1") for value in values):
            return False
        required = (values[0] == "1" or values[1] == "1"
                    or values[2] == "0" or values[3] == "1")
        return (required,)

    if wait.until(notice_required)[0]:
        button = wait.until(ec.element_to_be_clickable(
            (By.CSS_SELECTOR, "#step4DialogModal .uk-modal-close")
        ))
        button.click()


def _complete_booking(driver: object, wait: WebDriverWait, identity: str) -> str:
    _fill(driver.find_element(By.ID, "idNumber"), identity)
    driver.find_element(By.ID, "memberSystemRadio1").click()
    member = wait.until(ec.element_to_be_clickable((By.ID, "msNumber")))
    _fill(member, identity)
    for field in driver.find_elements(By.CSS_SELECTOR, "input.passengerDataIdNumber"):
        if field.is_displayed() and field.is_enabled():
            _fill(field, identity)
    agree = driver.find_element(By.NAME, "agree")
    if not agree.is_selected():
        agree.click()
    if not agree.is_selected():
        raise BookingError("訂票失敗")
    def confirmation(browser: object) -> object:
        choices = browser.find_elements(
            By.CSS_SELECTOR, "#step3ConfirmModal #btn-custom2"
        )
        if choices and choices[0].is_displayed() and choices[0].is_enabled():
            return choices[0]
        return False

    try:
        driver.find_element(By.ID, "isSubmit").click()
        confirm = wait.until(confirmation)
        confirm.click()
        wait.until(ec.presence_of_element_located((By.CSS_SELECTOR,
                                                   ".booking-status .pnr-code")))
        _close_order_notice(driver, wait)
        code = wait.until(ec.visibility_of_element_located(
            (By.CSS_SELECTOR, ".booking-status .pnr-code")
        )).text.strip()
        if not code:
            raise BookingError("訂票失敗，請先核對官方訂位紀錄")
        return code
    except (TimeoutException, WebDriverException) as error:
        raise BookingError("訂票失敗，請先核對官方訂位紀錄") from error


def book_ticket(
    origin: str, destination: str, departure_date: datetime.date,
    departure_time: str, identity: str,
) -> str:
    driver = None
    phase = "啟動瀏覽器"
    try:
        driver = _start_browser()
        driver.get(URL)
        wait = WebDriverWait(driver, WAIT_SECONDS)
        phase = "填寫查詢資料"
        _prepare_form(driver, wait, origin, destination, departure_date,
                      departure_time)
        phase = "等待使用者驗證"
        _wait_for_trains(driver)
        phase = "選擇車次"
        _select_train(driver, wait, departure_time)
        phase = "填寫乘客資料及確認訂位"
        return _complete_booking(driver, wait, identity)
    except BookingError:
        raise
    except (TimeoutException, WebDriverException, ValueError) as error:
        LOGGER.warning("高鐵訂票失敗：%s (%s)", phase, type(error).__name__)
        raise BookingError("訂票失敗") from error
    finally:
        if driver is not None:
            try:
                driver.quit()
            except WebDriverException:
                LOGGER.warning("關閉高鐵訂票瀏覽器失敗")
