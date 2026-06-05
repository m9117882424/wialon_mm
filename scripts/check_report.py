import argparse
import sys
from datetime import date
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.config import get_settings
from app.loader import day_bounds, yesterday
from app.report_parser import extract_table_index, normalize_report_row, row_count
from app.wialon_client import WialonClient


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Check Wialon report without DB write')
    parser.add_argument('--date', type=date.fromisoformat, default=None)
    args = parser.parse_args()

    settings = get_settings()
    target_date = args.date or yesterday(settings.tz)
    ts_from, ts_to = day_bounds(target_date, settings.tz)

    client = WialonClient(settings.wialon_base_url, settings.wialon_token)
    try:
        client.login()
        report = client.exec_report(
            settings.wialon_report_resource_id,
            settings.wialon_report_template_id,
            settings.wialon_report_object_id,
            settings.wialon_report_object_sec_id,
            ts_from,
            ts_to,
        )
        table_index = extract_table_index(report)
        total = row_count(report, table_index)
        print(f'date={target_date} table_index={table_index} report_rows={total}')
        index_to = min(max(total - 1, 0), 10)
        payload = client.get_result_rows(table_index, 0, index_to)
        for raw in payload or []:
            print(normalize_report_row(raw, target_date))
    finally:
        client.logout()
