from __future__ import annotations

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.config import get_settings
from app.db import ensure_schema, insert_log_start, update_log, upsert_rows
from app.report_parser import extract_table_index, normalize_report_row, row_count
from app.wialon_client import WialonClient


def day_bounds(target_date: date, tz_name: str) -> tuple[int, int]:
    tz = ZoneInfo(tz_name)
    start = datetime.combine(target_date, time.min, tzinfo=tz)
    end = datetime.combine(target_date, time.max.replace(microsecond=0), tzinfo=tz)
    return int(start.timestamp()), int(end.timestamp())


def yesterday(tz_name: str) -> date:
    return datetime.now(ZoneInfo(tz_name)).date() - timedelta(days=1)


def load_report_for_date(target_date: date) -> int:
    settings = get_settings()
    ensure_schema()
    log_id = insert_log_start(target_date)

    client = WialonClient(settings.wialon_base_url, settings.wialon_token)
    try:
        ts_from, ts_to = day_bounds(target_date, settings.tz)
        client.login()
        report = client.exec_report(
            resource_id=settings.wialon_report_resource_id,
            template_id=settings.wialon_report_template_id,
            object_id=settings.wialon_report_object_id,
            object_sec_id=settings.wialon_report_object_sec_id,
            ts_from=ts_from,
            ts_to=ts_to,
        )
        table_index = extract_table_index(report)
        total = row_count(report, table_index)
        if total <= 0:
            rows_payload = client.get_result_rows(table_index, 0, 9999)
        else:
            rows_payload = client.get_result_rows(table_index, 0, total - 1)

        normalized = []
        for raw_row in rows_payload or []:
            row = normalize_report_row(raw_row, target_date)
            if row:
                normalized.append(row)

        loaded = upsert_rows(normalized)
        update_log(log_id, 'success', loaded, f'table_index={table_index}; report_rows={total}')
        return loaded
    except Exception as exc:
        update_log(log_id, 'error', 0, str(exc))
        raise
    finally:
        client.logout()


def load_yesterday() -> int:
    settings = get_settings()
    return load_report_for_date(yesterday(settings.tz))
