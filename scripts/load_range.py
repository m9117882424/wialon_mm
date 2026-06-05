import argparse
from datetime import date, timedelta

from app.loader import load_report_for_date


def parse_date(value: str) -> date:
    return date.fromisoformat(value)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Load Wialon MM report date range')
    parser.add_argument('--from', dest='date_from', required=True, type=parse_date)
    parser.add_argument('--to', dest='date_to', required=True, type=parse_date)
    args = parser.parse_args()

    current = args.date_from
    total = 0
    while current <= args.date_to:
        loaded = load_report_for_date(current)
        print(f'{current}: {loaded}')
        total += loaded
        current += timedelta(days=1)
    print(f'Total loaded rows: {total}')
