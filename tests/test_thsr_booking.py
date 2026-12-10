"""Tests for booking decisions without a live reservation."""

import contextlib
import datetime
import io
import unittest
from unittest import mock

from selenium.common.exceptions import TimeoutException
from selenium.common.exceptions import StaleElementReferenceException
from selenium.common.exceptions import SessionNotCreatedException

from src import thsr_booking as booking


class BookingTests(unittest.TestCase):
    def test_form_timeout_does_not_start_captcha_wait(self):
        driver = mock.Mock()
        with (mock.patch.object(booking, "_start_browser", return_value=driver),
              mock.patch.object(booking, "_prepare_form",
                                side_effect=TimeoutException()),
              mock.patch.object(booking, "_wait_for_trains") as user_wait):
            with self.assertRaisesRegex(booking.BookingError, "訂票失敗"):
                booking.book_ticket("台北", "台中",
                                    datetime.date(2028, 2, 29),
                                    "08:00", "sample")
        user_wait.assert_not_called()
        driver.quit.assert_called_once()

    def test_time_selection_recovers_from_resets_and_replacement(self):
        for scenario in ("normal", "reset", "replacement", "timeout"):
            with self.subTest(scenario=scenario):
                driver = mock.Mock()
                date = mock.Mock()
                date.get_attribute.return_value = "2028/02/29"
                first = mock.Mock()
                second = mock.Mock()
                current = [first]
                selected = {first: "", second: ""}
                option = mock.Mock()
                option.text = "08:00"
                option.is_enabled.return_value = True

                class FakeSelect:
                    def __init__(self, element):
                        self.element = element
                        self.options = [option]

                    @property
                    def first_selected_option(self):
                        result = mock.Mock()
                        result.text = selected[self.element]
                        return result

                    def select_by_visible_text(self, value):
                        selected[self.element] = value

                class PollWait:
                    def __init__(self):
                        self.calls = 0

                    def until(self, predicate):
                        self.calls += 1
                        if self.calls == 1:
                            return first
                        for poll in range(10):
                            if poll == 2 and scenario == "reset":
                                selected[first] = ""
                            if poll == 2 and scenario == "replacement":
                                current[0] = second
                            if scenario == "timeout":
                                selected[current[0]] = ""
                            if predicate(driver):
                                return True
                        raise TimeoutException()

                driver.find_elements.return_value = []
                driver.find_element.side_effect = lambda by, name: (
                    date if name == "toTimeInputField" else
                    current[0] if name == "toTimeTable" else first
                )
                wait = PollWait()
                with (mock.patch.object(booking, "Select", FakeSelect),
                      mock.patch.object(booking, "_select_value"),
                      mock.patch.object(booking, "_select_station"),
                      mock.patch.object(booking, "_set_date")):
                    if scenario == "timeout":
                        with self.assertRaises(TimeoutException):
                            booking._prepare_form(
                                driver, wait, "台北", "台中",
                                datetime.date(2028, 2, 29), "08:00"
                            )
                    else:
                        booking._prepare_form(
                            driver, wait, "台北", "台中",
                            datetime.date(2028, 2, 29), "08:00"
                        )
                        self.assertEqual(selected[current[0]], "08:00")

    def test_browser_default_and_explicit_driver(self):
        with (mock.patch.dict(booking.os.environ, {}, clear=True),
              mock.patch.object(booking.webdriver, "Chrome") as chrome):
            driver = booking._start_browser()
            options = chrome.call_args.kwargs["options"]
            chrome.assert_called_once_with(options=options)
            self.assertEqual(options.page_load_strategy, "normal")
            driver.set_page_load_timeout.assert_called_once_with(30)
        with (mock.patch.dict(booking.os.environ,
                              {"THSR_CHROMEDRIVER": "local-driver"}),
              mock.patch.object(booking, "Service") as service,
              mock.patch.object(booking.webdriver, "Chrome") as chrome):
            driver = booking._start_browser()
            service.assert_called_once_with(executable_path="local-driver")
            options = chrome.call_args.kwargs["options"]
            chrome.assert_called_once_with(service=service.return_value,
                                           options=options)
            self.assertEqual(options.page_load_strategy, "normal")
            driver.set_page_load_timeout.assert_called_once_with(30)

    def test_browser_timeout_setup_failure_closes_driver(self):
        driver = mock.Mock()
        driver.set_page_load_timeout.side_effect = (
            booking.WebDriverException("setup failed")
        )
        with mock.patch.object(booking.webdriver, "Chrome", return_value=driver):
            with self.assertRaises(booking.WebDriverException):
                booking._start_browser()
        driver.quit.assert_called_once()

    def test_stale_alert_during_transition_is_retried(self):
        driver = mock.Mock()
        alert = mock.Mock()
        alert.is_displayed.side_effect = StaleElementReferenceException()
        driver.find_elements.side_effect = [[], [alert], [mock.Mock()]]

        class PollWait:
            def __init__(self, browser, timeout):
                self.browser = browser
                self.timeout = timeout

            def until(self, predicate):
                self.assert_timeout()
                self.assert_result(predicate)

            def assert_timeout(self):
                if self.timeout != 600:
                    raise AssertionError("unexpected user wait timeout")

            def assert_result(self, predicate):
                if predicate(self.browser) or not predicate(self.browser):
                    raise AssertionError("transition did not retry")

        with (mock.patch.object(booking, "WebDriverWait", PollWait),
              contextlib.redirect_stderr(io.StringIO())):
            booking._wait_for_trains(driver)

    def test_stale_close_is_retried_without_counting_alert_twice(self):
        driver = mock.Mock()
        alert = mock.Mock()
        alert.is_displayed.return_value = True
        alert.text = "驗證碼錯誤"
        close = mock.Mock()
        close.click.side_effect = [StaleElementReferenceException(), None]
        alert.find_elements.return_value = [close]
        second = mock.Mock()
        second.is_displayed.return_value = True
        second.text = "驗證碼錯誤"
        second_close = mock.Mock()
        second.find_elements.return_value = [second_close]
        driver.find_elements.side_effect = [
            [], [alert], [], [alert], [], [second], [mock.Mock()]
        ]

        class PollWait:
            def __init__(self, browser, timeout):
                self.browser = browser

            def until(self, predicate):
                for _ in range(4):
                    if predicate(self.browser):
                        return
                raise AssertionError("車次頁面未出現")

        with (mock.patch.object(booking, "WebDriverWait", PollWait),
              contextlib.redirect_stderr(io.StringIO())):
            booking._wait_for_trains(driver)
        self.assertEqual(close.click.call_count, 2)
        second_close.click.assert_called_once()

    def test_browser_start_failure_reports_safe_version_reason(self):
        error = SessionNotCreatedException(
            "session not created: This version of ChromeDriver only supports "
            "Chrome version 149\nCurrent browser version is 158.0.8127.108 "
            "with binary path SECRET_PRIVATE_PATH"
        )
        with (mock.patch.dict(booking.os.environ, {}, clear=True),
              mock.patch.object(booking.webdriver, "Chrome", side_effect=error),
              mock.patch.object(booking, "_prepare_form") as prepare):
            with self.assertRaises(booking.BookingError) as raised:
                booking.book_ticket("台北", "台中",
                                    datetime.date(2028, 2, 29), "08:00",
                                    "SECRET_ID")
        message = str(raised.exception)
        self.assertIn("149", message)
        self.assertIn("158.0.8127.108", message)
        self.assertNotIn("SECRET", message)
        prepare.assert_not_called()

    def test_unknown_start_failure_does_not_expose_message(self):
        error = SessionNotCreatedException("unknown SECRET_PRIVATE_PATH")
        with (mock.patch.dict(booking.os.environ, {}, clear=True),
              mock.patch.object(booking.webdriver, "Chrome", side_effect=error)):
            with self.assertRaises(booking.BookingError) as raised:
                booking._start_browser()
        self.assertIn("無法建立 Chrome 工作階段", str(raised.exception))
        self.assertNotIn("SECRET", str(raised.exception))

    def test_same_major_does_not_claim_version_mismatch(self):
        error = SessionNotCreatedException(
            "This version of ChromeDriver only supports Chrome version 158\n"
            "Current browser version is 158.0.8127.108"
        )
        self.assertIn("無法建立", booking._startup_failure_message(error))

    def test_discount_before_time_and_unknown_discounts_are_ignored(self):
        options = [
            booking.TrainOption("08:00", "", "normal"),
            booking.TrainOption("07:50", "早鳥95折", "95"),
            booking.TrainOption("07:00", "早鳥9折", "9"),
            booking.TrainOption("06:00", "早鳥85折", "85"),
            booking.TrainOption("05:00", "早鳥65折", "65"),
            booking.TrainOption("08:00", "其他優惠", "unknown"),
        ]
        self.assertEqual(booking._pick_train(options, "08:00").radio, "65")
        self.assertEqual(booking._pick_train(options[:3], "08:00").radio, "9")
        self.assertEqual(booking._pick_train(options[:1], "08:00").radio,
                         "normal")
        with self.assertRaises(booking.BookingError):
            booking._pick_train(options[-1:], "08:00")
        with self.assertRaises(booking.BookingError):
            booking._pick_train([], "08:00")

    def test_equal_discount_nearest_time_and_tie_keeps_order(self):
        options = [booking.TrainOption("07:45", "早鳥9折", "earlier"),
                   booking.TrainOption("08:15", "早鳥9折", "later")]
        self.assertEqual(booking._pick_train(options, "08:00").radio,
                         "earlier")
        self.assertEqual(booking._pick_train(options, "08:30").radio,
                         "later")

    def test_unopened_date_is_rejected(self):
        driver = mock.Mock()
        field = driver.find_element.return_value
        field.get_attribute.side_effect = lambda key: {
            "date": "2028/02/01", "limit": "2028/02/28"
        }.get(key)
        with self.assertRaisesRegex(booking.BookingError, "尚未開放訂票"):
            booking._set_date(driver, datetime.date(2028, 2, 29))
        driver.execute_script.assert_not_called()

    def test_three_captcha_failures_count_first_and_stop(self):
        driver = mock.Mock()
        close = mock.Mock()
        alerts = [mock.Mock() for _ in range(3)]
        for alert in alerts:
            alert.find_elements.return_value = [close]
            alert.is_displayed.return_value = True
            alert.text = "驗證碼錯誤"
        checks = iter([[], [alerts[0]], [], [alerts[0]], [], [alerts[1]],
                       [], [alerts[1]], [], [alerts[2]]])
        driver.find_elements.side_effect = lambda by, name: next(checks)

        class PollWait:
            def __init__(self, browser, timeout):
                self.browser = browser

            def until(self, predicate):
                for _ in range(5):
                    predicate(self.browser)

        with (mock.patch.object(booking, "WebDriverWait", PollWait),
              contextlib.redirect_stderr(io.StringIO())):
            with self.assertRaisesRegex(booking.BookingError, "驗證碼錯誤"):
                booking._wait_for_trains(driver)
        self.assertEqual(close.click.call_count, 2)

    def test_two_captcha_failures_then_results_continue(self):
        driver = mock.Mock()
        alert = mock.Mock()
        alert.is_displayed.return_value = True
        alert.text = "驗證碼錯誤"
        close = mock.Mock()
        alert.find_elements.return_value = [close]
        second = mock.Mock()
        second.is_displayed.return_value = True
        second.text = "驗證碼錯誤"
        second.find_elements.return_value = [close]
        checks = iter([[], [alert], [], [second], [mock.Mock()]])
        driver.find_elements.side_effect = lambda by, name: next(checks)

        class PollWait:
            def __init__(self, browser, timeout):
                self.browser = browser

            def until(self, predicate):
                for _ in range(3):
                    if predicate(self.browser):
                        return True
                raise AssertionError("未收到查詢結果")

        with (mock.patch.object(booking, "WebDriverWait", PollWait),
              contextlib.redirect_stderr(io.StringIO())):
            booking._wait_for_trains(driver)
        self.assertEqual(close.click.call_count, 2)

    def test_captcha_prompt_is_not_counted_as_failure(self):
        driver = mock.Mock()
        alert = mock.Mock()
        alert.is_displayed.return_value = True
        alert.text = "請輸入驗證碼"
        driver.find_elements.side_effect = lambda by, name: (
            [alert] if name == "divErrMSG" else []
        )

        class PollWait:
            def __init__(self, browser, timeout):
                self.browser = browser

            def until(self, predicate):
                predicate(self.browser)

        with (mock.patch.object(booking, "WebDriverWait", PollWait),
              contextlib.redirect_stderr(io.StringIO())):
            with self.assertRaisesRegex(booking.BookingError, "訂票失敗"):
                booking._wait_for_trains(driver)
        alert.find_elements.assert_not_called()

    def test_non_adult_discounts_do_not_exclude_full_fare(self):
        driver = mock.Mock()
        wait = mock.Mock()
        container = mock.Mock()
        row = mock.Mock()
        radio = mock.Mock()
        radio.get_attribute.return_value = "08:00"
        radio.is_selected.return_value = True
        row.find_elements.side_effect = lambda by, selector: (
            [radio] if selector == "input[type='radio']" else []
        )
        container.find_elements.return_value = [row]
        wait.until.return_value = container
        booking._select_train(driver, wait, "08:00")
        row.find_elements.assert_any_call(
            booking.By.CSS_SELECTOR, ".discount .type.early-bird"
        )
        driver.find_element.return_value.click.assert_called_once()

    def test_unknown_early_bird_is_not_full_fare(self):
        driver = mock.Mock()
        wait = mock.Mock()
        container = mock.Mock()
        row = mock.Mock()
        radio = mock.Mock()
        radio.get_attribute.return_value = "08:00"
        label = mock.Mock()
        label.text = "早鳥8折"
        row.find_elements.side_effect = lambda by, selector: (
            [radio] if selector == "input[type='radio']" else [label]
        )
        container.find_elements.return_value = [row]
        wait.until.return_value = container
        with self.assertRaises(booking.BookingError):
            booking._select_train(driver, wait, "08:00")
        driver.find_element.assert_not_called()

    def test_order_notice_waits_until_delayed_modal_is_clickable(self):
        driver = mock.Mock()
        driver.execute_script.return_value = "complete"
        flags = {name: mock.Mock() for name in (
            "isCreditCardInfo", "isStudentInfo", "isSeatNextTo",
            "isEarlyBirdRegister"
        )}
        for flag in flags.values():
            flag.get_attribute.return_value = "0"
        # isSeatNextTo=0 requires the notice even before it is visible.
        driver.find_elements.side_effect = lambda by, name: [flags[name]]
        button = mock.Mock()
        button.is_displayed.side_effect = [False, True]
        driver.find_element.return_value = button

        class PollWait:
            def until(self, predicate):
                for _ in range(3):
                    result = predicate(driver)
                    if result:
                        return result
                raise AssertionError("提示未出現")

        booking._close_order_notice(driver, PollWait())
        self.assertEqual(button.is_displayed.call_count, 2)
        button.click.assert_called_once()

    def test_order_notice_is_not_required_when_flags_are_clear(self):
        driver = mock.Mock()
        driver.execute_script.return_value = "complete"
        flags = {name: mock.Mock() for name in (
            "isCreditCardInfo", "isStudentInfo", "isSeatNextTo",
            "isEarlyBirdRegister"
        )}
        for name, flag in flags.items():
            flag.get_attribute.return_value = "1" if name == "isSeatNextTo" else "0"
        driver.find_elements.side_effect = lambda by, name: [flags[name]]
        wait = mock.Mock()
        wait.until.side_effect = lambda predicate: predicate(driver)
        booking._close_order_notice(driver, wait)
        driver.find_element.assert_not_called()

    def test_cleanup_on_success_and_failure(self):
        for failure in (False, True):
            with self.subTest(failure=failure):
                driver = mock.Mock()
                with (mock.patch.object(booking.webdriver, "Chrome",
                                        return_value=driver),
                      mock.patch.object(booking, "_prepare_form"),
                      mock.patch.object(booking, "_wait_for_trains"),
                      mock.patch.object(booking, "_select_train"),
                      mock.patch.object(booking, "_complete_booking") as finish):
                    finish.side_effect = (
                        booking.BookingError("訂票失敗") if failure else None
                    )
                    finish.return_value = "00123456"
                    if failure:
                        with self.assertRaises(booking.BookingError):
                            booking.book_ticket("台北", "台中",
                                                datetime.date(2028, 2, 29),
                                                "08:00", "sample")
                    else:
                        self.assertEqual(
                            booking.book_ticket("台北", "台中",
                                                datetime.date(2028, 2, 29),
                                                "08:00", "sample"),
                            "00123456",
                        )
                    driver.quit.assert_called_once()

    def test_passenger_data_and_confirmation_are_sent_once(self):
        driver = mock.Mock()
        elements = {name: mock.Mock() for name in (
            "idNumber", "memberSystemRadio1", "msNumber", "agree", "isSubmit"
        )}
        passenger = mock.Mock()
        confirmation = mock.Mock()
        result = mock.Mock()
        result.text = "00123456"
        wait = mock.Mock()
        wait.until.side_effect = [elements["msNumber"], confirmation,
                                  result, result]
        driver.find_element.side_effect = lambda by, name: elements[name]
        driver.find_elements.side_effect = lambda by, name: (
            [passenger] if name == "input.passengerDataIdNumber" else []
        )
        for field in (elements["idNumber"], elements["msNumber"], passenger):
            field.get_attribute.return_value = "sample"
        elements["agree"].is_selected.side_effect = [False, True]
        with mock.patch.object(booking, "_close_order_notice"):
            self.assertEqual(booking._complete_booking(driver, wait, "sample"),
                             "00123456")
        for field in (elements["idNumber"], elements["msNumber"], passenger):
            field.send_keys.assert_called_once_with("sample")
        elements["agree"].click.assert_called_once()
        elements["isSubmit"].click.assert_called_once()
        confirmation.click.assert_called_once()

    def test_unknown_result_warns_and_does_not_retry_confirmation(self):
        driver = mock.Mock()
        elements = {name: mock.Mock() for name in (
            "idNumber", "memberSystemRadio1", "msNumber", "agree", "isSubmit"
        )}
        for name in ("idNumber", "msNumber"):
            elements[name].get_attribute.return_value = "sample"
        driver.find_element.side_effect = lambda by, name: elements[name]
        driver.find_elements.return_value = []
        confirmation = mock.Mock()
        wait = mock.Mock()
        wait.until.side_effect = [elements["msNumber"], confirmation,
                                  TimeoutException()]
        with self.assertRaisesRegex(booking.BookingError, "核對官方訂位紀錄"):
            booking._complete_booking(driver, wait, "sample")
        confirmation.click.assert_called_once()


if __name__ == "__main__":
    unittest.main()
