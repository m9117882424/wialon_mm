import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any


def cell_value(cell: Any) -> Any:
    if isinstance(cell, dict):
        for key in ('t', 'v', 'text', 'value'):
            if key in cell:
                return cell[key]
    return cell


def as_text(value: Any) -> str:
    if value is None:
        return ''
    return str(cell_value(value)).strip()


def is_row_number(value: Any) -> bool:
    text = as_text(value)
    return bool(re.fullmatch(r'\d+', text))


def parse_percent(value: Any) -> Decimal | None:
    text = as_text(value).replace('%', '').replace(',', '.').strip()
    if not text:
        return None
    try:
        return Decimal(text)
    except InvalidOperation:
        return None


def parse_motohours(value: Any) -> tuple[str, int | None, Decimal | None]:
    text = as_text(value)
    if not text:
        return text, None, None

    # Do not parse datetime values as motohours.
    if re.search(r'\d{2}\.\d{2}\.\d{4}', text):
        return text, None, None

    parts = [int(x) for x in re.findall(r'\d+', text)]
    seconds: int | None = None
    if len(parts) >= 3:
        seconds = parts[-3] * 3600 + parts[-2] * 60 + parts[-1]
    elif len(parts) == 2:
        seconds = parts[0] * 3600 + parts[1] * 60
    elif len(parts) == 1:
        seconds = parts[0] * 3600

    hours = None if seconds is None else Decimal(seconds) / Decimal(3600)
    return text, seconds, hours


def parse_dt(value: Any) -> datetime | None:
    text = as_text(value)
    if not text:
        return None
    for fmt in ('%d.%m.%Y %H:%M:%S', '%d.%m.%Y %H:%M', '%Y-%m-%d %H:%M:%S'):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            pass
    return None


def split_grouping(grouping: str) -> tuple[str | None, str | None]:
    text = grouping.strip()
    if not text:
        return None, None
    if '_' in text:
        code, name = text.split('_', 1)
        return code.strip() or None, name.strip() or None
    return None, text


def detect_columns(cells: list[Any]) -> tuple[int, int, int, int, int, int] | None:
    """Return indexes: grouping, begin, end, motohours, active_pct, idle_pct."""
    if len(cells) >= 7 and is_row_number(cells[0]):
        return 1, 2, 3, 4, 5, 6
    if len(cells) >= 6:
        return 0, 1, 2, 3, 4, 5
    return None


def normalize_report_row(row: Any, report_date) -> dict[str, Any] | None:
    raw = row
    cells = row.get('c') if isinstance(row, dict) else row
    if not isinstance(cells, list):
        return None

    idx = detect_columns(cells)
    if idx is None:
        return None
    grouping_i, begin_i, end_i, motohours_i, active_i, idle_i = idx

    grouping = as_text(cells[grouping_i])
    if not grouping or grouping.lower() in {'итого', 'total'}:
        return None

    object_code, object_name = split_grouping(grouping)
    motohours_text, motohours_seconds, motohours_hours = parse_motohours(cells[motohours_i])

    return {
        'report_date': report_date,
        'grouping_raw': grouping,
        'object_code': object_code,
        'object_name': object_name,
        'begin_at': parse_dt(cells[begin_i]),
        'end_at': parse_dt(cells[end_i]),
        'motohours_text': motohours_text,
        'motohours_seconds': motohours_seconds,
        'motohours_hours': motohours_hours,
        'active_work_pct': parse_percent(cells[active_i]),
        'idle_pct': parse_percent(cells[idle_i]),
        'raw_row': raw,
    }


def extract_table_index(report_result: dict[str, Any]) -> int:
    tables = report_result.get('reportResult', {}).get('tables') or report_result.get('tables') or []
    if not tables:
        return 0
    for i, table in enumerate(tables):
        if table.get('rows', 0):
            return i
    return 0


def row_count(report_result: dict[str, Any], table_index: int = 0) -> int:
    tables = report_result.get('reportResult', {}).get('tables') or report_result.get('tables') or []
    if tables and len(tables) > table_index:
        return int(tables[table_index].get('rows') or 0)
    return 0
