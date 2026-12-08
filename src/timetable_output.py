"""Format timetable rows for a terminal."""

import unicodedata


def _width(value: str) -> int:
    return sum(
        2 if unicodedata.east_asian_width(char) in ("F", "W") else 1
        for char in value
    )


def format_timetable(rows: list) -> str:
    headers = ("出發時間", "到達時間", "車次")
    values = [
        (row.departure_time, row.arrival_time, row.train_number)
        for row in rows
    ]
    widths = [
        max(_width(str(row[index])) for row in [headers, *values])
        for index in range(len(headers))
    ]

    def render(row: tuple) -> str:
        return "  ".join(
            str(value) + " " * (widths[index] - _width(str(value)))
            for index, value in enumerate(row)
        ).rstrip()

    return "\n".join(render(row) for row in [headers, *values])
