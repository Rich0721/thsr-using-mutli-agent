"""解析高鐵查詢結果 HTML。"""

import dataclasses

import bs4

ROW_SELECTOR = "#ttab-01 .tr-row"
CELL_SELECTOR = ".tr-td"
TIME_SELECTOR = "span.font-16r"
TRAIN_SELECTOR = ".tr-td.train"
DEPARTURE_CELL_INDEX = 0
ARRIVAL_CELL_INDEX = 2


@dataclasses.dataclass(frozen=True)
class TrainSchedule(object):
    """單一車次的時刻資料。"""

    train_no: str
    departure_time: str
    arrival_time: str


def _read_time(cells: list[bs4.Tag], index: int) -> str:
    if index >= len(cells):
        return ""
    span = cells[index].select_one(TIME_SELECTOR)
    if span is None:
        return ""
    return span.get_text(strip=True)


def parse_timetable(html: str) -> list[TrainSchedule]:
    """
    解析頁面已呈現的結果列

    parameters:
    html (str): 查詢結果頁 HTML

    returns:
    list[TrainSchedule]: 車次清單，無結果時為空 list
    """
    soup = bs4.BeautifulSoup(html, "html.parser")
    schedules: list[TrainSchedule] = []
    for row in soup.select(ROW_SELECTOR):
        cells = row.select(CELL_SELECTOR)
        train = row.select_one(TRAIN_SELECTOR)
        train_no = train.get_text(strip=True) if train else ""
        departure = _read_time(cells, DEPARTURE_CELL_INDEX)
        arrival = _read_time(cells, ARRIVAL_CELL_INDEX)
        if not (train_no and departure and arrival):
            continue
        schedules.append(TrainSchedule(train_no, departure, arrival))
    return schedules
