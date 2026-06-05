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
