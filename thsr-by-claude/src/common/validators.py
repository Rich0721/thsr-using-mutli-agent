"""查詢輸入驗證。"""

import datetime
import re

DATE_PATTERN = re.compile(r"^\d{4}/\d{2}/\d{2}$")
TIME_PATTERN = re.compile(r"^([01]\d|2[0-3]):(00|30)$")
DATE_FORMAT = "%Y/%m/%d"
TIME_FORMAT = "%H:%M"
DATE_HINT = "日期格式須為 YYYY/MM/DD"
TIME_HINT = "時間格式須為 HH:MM，且分鐘僅可為 00 或 30"


def parse_date(value: str) -> datetime.date:
    """
    解析 YYYY/MM/DD 日期

    parameters:
    value (str): 日期字串

    returns:
    datetime.date: 日期

    raises:
    ValueError: 格式不符或日期不合法時拋出
    """
    if DATE_PATTERN.match(value) is None:
        raise ValueError(f"Invalid date {value!r}: {DATE_HINT}")
    try:
        return datetime.datetime.strptime(value, DATE_FORMAT).date()
    except ValueError:
        raise ValueError(f"Invalid date {value!r}: {DATE_HINT}") from None


def parse_time(value: str) -> datetime.time:
    """
    解析 HH:MM 時間，分鐘僅允許 00 或 30

    parameters:
    value (str): 時間字串

    returns:
    datetime.time: 時間

    raises:
    ValueError: 格式不符時拋出
    """
    if TIME_PATTERN.match(value) is None:
        raise ValueError(f"Invalid time {value!r}: {TIME_HINT}")
    return datetime.datetime.strptime(value, TIME_FORMAT).time()


def validate_route(origin_code: str, destination_code: str) -> None:
    """
    驗證出發與到達站不可相同

    parameters:
    origin_code (str): 出發站代碼
    destination_code (str): 到達站代碼

    raises:
    ValueError: 兩站相同時拋出
    """
    if origin_code == destination_code:
        raise ValueError(
            "Origin and destination must be different stations"
        )
