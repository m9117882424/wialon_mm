import json
from contextlib import contextmanager
from datetime import date
from decimal import Decimal
from typing import Any, Iterator

import psycopg2
import psycopg2.extras

from app.config import get_settings


SCHEMA_SQL = '''
CREATE TABLE IF NOT EXISTS wialon_mm_daily_work (
    id BIGSERIAL PRIMARY KEY,
    report_date DATE NOT NULL,
    grouping_raw TEXT NOT NULL,
    object_code TEXT,
    object_name TEXT,
    begin_at TIMESTAMPTZ,
    end_at TIMESTAMPTZ,
    motohours_text TEXT,
    motohours_seconds INTEGER,
    motohours_hours NUMERIC(12, 3),
    active_work_pct NUMERIC(7, 3),
    idle_pct NUMERIC(7, 3),
    raw_row JSONB NOT NULL DEFAULT '{}'::jsonb,
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (report_date, grouping_raw, begin_at, end_at)
);

CREATE INDEX IF NOT EXISTS idx_wialon_mm_daily_work_date
    ON wialon_mm_daily_work(report_date);

CREATE INDEX IF NOT EXISTS idx_wialon_mm_daily_work_object
    ON wialon_mm_daily_work(object_name);

CREATE TABLE IF NOT EXISTS wialon_mm_load_log (
    id BIGSERIAL PRIMARY KEY,
    report_date DATE NOT NULL,
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at TIMESTAMPTZ,
    status TEXT NOT NULL,
    rows_loaded INTEGER NOT NULL DEFAULT 0,
    message TEXT
);
'''


def to_jsonable(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    if hasattr(value, 'isoformat'):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: to_jsonable(v) for k, v in value.items()}
    if isinstance(value, list):
        return [to_jsonable(v) for v in value]
    return value


@contextmanager
def get_conn() -> Iterator[Any]:
    conn = psycopg2.connect(get_settings().database_url)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def ensure_schema() -> None:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(SCHEMA_SQL)


def insert_log_start(report_date: date) -> int:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO wialon_mm_load_log(report_date, status) VALUES (%s, %s) RETURNING id",
                (report_date, 'running'),
            )
            return int(cur.fetchone()[0])


def update_log(log_id: int, status: str, rows_loaded: int = 0, message: str | None = None) -> None:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE wialon_mm_load_log
                SET finished_at = NOW(), status = %s, rows_loaded = %s, message = %s
                WHERE id = %s
                """,
                (status, rows_loaded, message, log_id),
            )


def upsert_rows(rows: list[dict[str, Any]]) -> int:
    if not rows:
        return 0

    sql = '''
        INSERT INTO wialon_mm_daily_work (
            report_date, grouping_raw, object_code, object_name, begin_at, end_at,
            motohours_text, motohours_seconds, motohours_hours,
            active_work_pct, idle_pct, raw_row, loaded_at
        ) VALUES %s
        ON CONFLICT (report_date, grouping_raw, begin_at, end_at)
        DO UPDATE SET
            object_code = EXCLUDED.object_code,
            object_name = EXCLUDED.object_name,
            motohours_text = EXCLUDED.motohours_text,
            motohours_seconds = EXCLUDED.motohours_seconds,
            motohours_hours = EXCLUDED.motohours_hours,
            active_work_pct = EXCLUDED.active_work_pct,
            idle_pct = EXCLUDED.idle_pct,
            raw_row = EXCLUDED.raw_row,
            loaded_at = NOW()
    '''

    values = []
    for row in rows:
        values.append(
            (
                row['report_date'],
                row['grouping_raw'],
                row['object_code'],
                row['object_name'],
                row['begin_at'],
                row['end_at'],
                row['motohours_text'],
                row['motohours_seconds'],
                row['motohours_hours'],
                row['active_work_pct'],
                row['idle_pct'],
                json.dumps(to_jsonable(row['raw_row']), ensure_ascii=False),
            )
        )

    with get_conn() as conn:
        with conn.cursor() as cur:
            psycopg2.extras.execute_values(cur, sql, values, template=None, page_size=500)
    return len(rows)


def fetch_rows(report_date: date | None = None, limit: int = 500) -> list[dict[str, Any]]:
    where = 'WHERE report_date = %s' if report_date else ''
    params: tuple[Any, ...] = (report_date, limit) if report_date else (limit,)
    with get_conn() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                f'''
                SELECT *
                FROM wialon_mm_daily_work
                {where}
                ORDER BY report_date DESC, idle_pct DESC NULLS LAST, grouping_raw
                LIMIT %s
                ''',
                params,
            )
            return list(cur.fetchall())


def fetch_summary(report_date: date) -> dict[str, Any]:
    with get_conn() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                '''
                SELECT
                    COUNT(*) AS objects_count,
                    COALESCE(SUM(motohours_hours), 0) AS total_motohours,
                    COALESCE(
                        SUM(motohours_hours * active_work_pct) / NULLIF(SUM(motohours_hours), 0),
                        AVG(active_work_pct)
                    ) AS weighted_active_pct,
                    COALESCE(
                        SUM(motohours_hours * idle_pct) / NULLIF(SUM(motohours_hours), 0),
                        AVG(idle_pct)
                    ) AS weighted_idle_pct
                FROM wialon_mm_daily_work
                WHERE report_date = %s
                ''',
                (report_date,),
            )
            return dict(cur.fetchone() or {})


def fetch_timeseries(days: int = 14) -> list[dict[str, Any]]:
    with get_conn() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                '''
                SELECT
                    report_date,
                    COUNT(*) AS objects_count,
                    COALESCE(SUM(motohours_hours), 0) AS total_motohours,
                    COALESCE(SUM(motohours_hours * active_work_pct) / NULLIF(SUM(motohours_hours), 0), AVG(active_work_pct)) AS active_pct,
                    COALESCE(SUM(motohours_hours * idle_pct) / NULLIF(SUM(motohours_hours), 0), AVG(idle_pct)) AS idle_pct
                FROM wialon_mm_daily_work
                GROUP BY report_date
                ORDER BY report_date DESC
                LIMIT %s
                ''',
                (days,),
            )
            return list(cur.fetchall())[::-1]
