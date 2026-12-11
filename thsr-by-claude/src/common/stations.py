"""高鐵站點代碼與站名對照。"""

STATIONS: dict[int, str] = {
    1: "南港",
    2: "台北",
    3: "板橋",
    4: "桃園",
    5: "新竹",
    6: "苗栗",
    7: "台中",
    8: "彰化",
    9: "嘉義",
    10: "台南",
    11: "左營",
}


def get_station_name(code: str) -> str:
    """
    將站點代碼轉為站名

    parameters:
    code (str): 站點代碼字串 "1"~"11"

    returns:
    str: 站名

    raises:
    ValueError: 代碼非整數或不在 1~11 時拋出
    """
    try:
        station_code = int(code)
    except (TypeError, ValueError):
        raise ValueError(f"Invalid station code: {code!r}") from None
    if station_code not in STATIONS or str(station_code) != code:
        raise ValueError(f"Invalid station code: {code!r}")
    return STATIONS[station_code]
