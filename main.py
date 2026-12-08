"""Command line entry point for the THSR timetable search."""

import argparse
import datetime
import re
import sys

from src.timetable_output import format_timetable


STATIONS = {
    "1": "南港", "2": "台北", "3": "板橋", "4": "桃園",
    "5": "新竹", "6": "苗栗", "7": "台中", "8": "彰化",
    "9": "嘉義", "10": "台南", "11": "左營",
}


def _parse_date(value: str) -> datetime.date:
    if not re.fullmatch(r"[0-9]{4}/[0-9]{2}/[0-9]{2}", value):
        raise argparse.ArgumentTypeError("日期必須為 YYYY/MM/DD 格式")
    try:
        return datetime.datetime.strptime(value, "%Y/%m/%d").date()
    except ValueError as error:
        raise argparse.ArgumentTypeError("日期不是有效的日曆日期") from error


def _parse_time(value: str) -> str:
    if not re.fullmatch(r"(?:[01][0-9]|2[0-3]):(?:00|30)", value):
        raise argparse.ArgumentTypeError(
            "時間必須為 HH:MM，時為 00 至 23，分為 00 或 30"
        )
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="查詢台灣高鐵時刻表")
    parser.add_argument("-m", required=True, choices=["search"])
    parser.add_argument("origin", choices=STATIONS)
    parser.add_argument("destination", choices=STATIONS)
    parser.add_argument("departure_date", type=_parse_date)
    parser.add_argument("departure_time", type=_parse_time)
    args = parser.parse_args(argv)
    if args.origin == args.destination:
        parser.error("出發站與到達站不可相同")

    from src.thsr_crawler import search_timetable, TimetableSearchError

    try:
        rows = search_timetable(
            STATIONS[args.origin], STATIONS[args.destination],
            args.departure_date, args.departure_time,
        )
    except TimetableSearchError as error:
        print(f"查詢失敗：{error}", file=sys.stderr)
        return 1
    if not rows:
        print("查無符合條件的班次")
        return 0
    print(format_timetable(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
