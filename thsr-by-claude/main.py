"""高鐵訂票 CLI 入口。"""

import argparse
import sys

from src.common.stations import get_station_name
from src.common.validators import parse_date
from src.common.validators import parse_time
from src.common.validators import validate_route
from src.search.crawler import SearchUnavailableError
from src.search.renderer import render_table
from src.search.service import search_tickets

EXIT_OK = 0
EXIT_UNAVAILABLE = 1
EXIT_INVALID_INPUT = 2
UNAVAILABLE_MESSAGE = "無法取得查詢資料，請稍後再試"
USAGE_HINT = (
    "用法: python main.py -m search <出發地代碼1-11> <目的地代碼1-11> "
    "<日期 YYYY/MM/DD> <時間 HH:MM(MM僅00/30)>"
)


class _ArgumentError(Exception):
    pass


class _CliParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise _ArgumentError(message)


def build_parser() -> argparse.ArgumentParser:
    """建立 CLI 參數解析器。"""
    parser = _CliParser(prog="main.py", description="高鐵訂票工具")
    parser.add_argument(
        "-m", "--mode", required=True, choices=["search"], help="執行模式"
    )
    parser.add_argument("origin", help="出發地代碼 (1-11)")
    parser.add_argument("destination", help="目的地代碼 (1-11)")
    parser.add_argument("date", help="出發日期 YYYY/MM/DD")
    parser.add_argument("time", help="出發時間 HH:MM (MM 僅 00/30)")
    parser.add_argument(
        "--show-browser",
        action="store_true",
        default=False,
        help="以非 headless 顯示瀏覽器，便於除錯",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """
    CLI 主流程

    parameters:
    argv (list[str] | None): 參數列表，None 時使用 sys.argv

    returns:
    int: exit code (0 成功、1 查詢失敗、2 輸入無效)
    """
    try:
        args = build_parser().parse_args(argv)
        get_station_name(args.origin)
        get_station_name(args.destination)
        validate_route(args.origin, args.destination)
        date = parse_date(args.date)
        time = parse_time(args.time)
    except (_ArgumentError, ValueError) as error:
        print(f"輸入錯誤: {error}\n{USAGE_HINT}", file=sys.stderr)
        return EXIT_INVALID_INPUT

    try:
        schedules = search_tickets(
            args.origin,
            args.destination,
            date,
            time,
            show_browser=args.show_browser,
        )
    except SearchUnavailableError:
        print(UNAVAILABLE_MESSAGE)
        return EXIT_UNAVAILABLE
    print(render_table(schedules))
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
