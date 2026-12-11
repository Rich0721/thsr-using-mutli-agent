"""將查詢結果輸出為文字表格。"""

import unicodedata

from src.search.parser import TrainSchedule

EMPTY_MESSAGE = "查無車次資訊"
HEADERS = ("出發時間", "到達時間", "車次")
COLUMN_SEPARATOR = " | "
WIDE_WIDTHS = {"W", "F"}


def _display_width(text: str) -> int:
    return sum(
        2 if unicodedata.east_asian_width(char) in WIDE_WIDTHS else 1
        for char in text
    )


def _pad(text: str, width: int) -> str:
    return text + " " * (width - _display_width(text))


def render_table(schedules: list[TrainSchedule]) -> str:
    """
    產生 出發時間 | 到達時間 | 車次 表格

    parameters:
    schedules (list[TrainSchedule]): 車次清單

    returns:
    str: 表格字串，空 list 時為「查無車次資訊」
    """
    if not schedules:
        return EMPTY_MESSAGE
    rows = [HEADERS] + [
        (item.departure_time, item.arrival_time, item.train_no)
        for item in schedules
    ]
    widths = [max(_display_width(row[i]) for row in rows) for i in range(3)]
    lines = []
    for row in rows:
        cells = [_pad(text, widths[i]) for i, text in enumerate(row)]
        lines.append(COLUMN_SEPARATOR.join(cells).rstrip())
    separator = "-+-".join("-" * width for width in widths)
    lines.insert(1, separator)
    return "\n".join(lines)
