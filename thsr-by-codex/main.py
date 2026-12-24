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
    parser.add_argument("-m", required=True,
                        choices=["search", "book", "return-search"])
    parser.add_argument("origin", choices=STATIONS)
    parser.add_argument("destination", choices=STATIONS)
    parser.add_argument("departure_date")
    parser.add_argument("departure_time")
    parser.add_argument("identity", nargs="?")
    parser.add_argument("token", nargs="?")
    args = parser.parse_args(argv)
    if args.m == "book":
        if args.identity is None:
            parser.error("book 需要 ID")
        elif args.token is None:
            parser.error("book 需要 2Captcha API key")
    elif args.m == "return-search":
        if args.identity is None or args.token is None:
            parser.error("return-search 需要回程日期與回程時間")
    elif args.identity is not None or args.token is not None:
        parser.error("search 不接受額外參數")
    if args.origin == args.destination:
        parser.error("出發站與到達站不可相同")

    try:
        departure_date = _parse_date(args.departure_date)
    except argparse.ArgumentTypeError as error:
        if args.m == "book":
            print("無效的出發日期或時間", file=sys.stderr)
            return 1
        parser.error(str(error))
    try:
        departure_time = _parse_time(args.departure_time)
    except argparse.ArgumentTypeError as error:
        if args.m == "book":
            print("無效的出發時間", file=sys.stderr)
            return 1
        parser.error(str(error))

    if args.m == "book":
        taipei = datetime.timezone(datetime.timedelta(hours=8))
        departure = datetime.datetime.combine(
            departure_date, datetime.time.fromisoformat(departure_time),
            tzinfo=taipei,
        )
        if departure < datetime.datetime.now(taipei):
            print("無效的出發日期或時間", file=sys.stderr)
            return 1
        from src.thsr_booking import BookingError, book_ticket

        try:
            code = book_ticket(
                STATIONS[args.origin], STATIONS[args.destination],
                departure_date, departure_time, args.identity, args.token,
            )
        except BookingError as error:
            print(str(error), file=sys.stderr)
            return 1
        print(code)
        return 0

    from src.thsr_crawler import search_timetable, TimetableSearchError

    if args.m == "return-search":
        try:
            return_date = _parse_date(args.identity)
            return_time = _parse_time(args.token)
        except argparse.ArgumentTypeError as error:
            parser.error(str(error))
        from src.thsr_crawler import search_return_timetable

        try:
            outbound, inbound = search_return_timetable(
                STATIONS[args.origin], STATIONS[args.destination],
                departure_date, departure_time, return_date, return_time,
            )
        except TimetableSearchError as error:
            print(f"查詢失敗：{error}", file=sys.stderr)
            return 1
        for title, rows in (("去程", outbound), ("回程", inbound)):
            if title == "回程":
                print()
            print(f"{title}:")
            print(format_timetable(rows) if rows else "查無符合條件的班次")
        return 0

    try:
        rows = search_timetable(
            STATIONS[args.origin], STATIONS[args.destination],
            departure_date, departure_time,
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
