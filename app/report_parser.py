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
    # Examples: 56524721_AYDINLATMA/CBET, 11684709_Виброплита/Vibroplate
    if '_' in text:
        code, name = text.split('_', 1)
        return code.strip() or None, name.strip() or None
    return None, text


def normalize_report_row(row: Any, report_date) -> dict[str, Any] | None:
    raw = row
    cells = row.get('c') if isinstance(row, dict) else row
    if not isinstance(cells, list) or len(cells) < 6:
        return None

    grouping = as_text(cells[0])
    if not grouping or grouping.lower() in {'итого', 'total'}:
        return None

    object_code, object_name = split_grouping(grouping)
    motohours_text, motohours_seconds, motohours_hours = parse_motohours(cells[3])

    return {
        'report_date': report_date,
        'grouping_raw': grouping,
        'object_code': object_code,
        'object_name': object_name,
        'begin_at': parse_dt(cells[1]),
        'end_at': parse_dt(cells[2]),
        'motohours_text': motohours_text,
        'motohours_seconds': motohours_seconds,
        'motohours_hours': motohours_hours,
        'active_work_pct': parse_percent(cells[4]),
        'idle_pct': parse_percent(cells[5]),
        'raw_row': raw,
    }


def extract_table_index(report_result: dict[str, Any]) -> int:
    tables = report_result.get('reportResult', {}).get('tables') or report_result.get('tables') or []
    if not tables:
        return 0
    # Prefer first table with rows.
    for i, table in enumerate(tables):
        if table.get('rows', 0):
            return i
    return 0


def row_count(report_result: dict[str, Any], table_index: int = 0) -> int:
    tables = report_result.get('reportResult', {}).get('tables') or report_result.get('tables') or []
    if tables and len(tables) > table_index:
        return int(tables[table_index].get('rows') or 0)
    return 0
