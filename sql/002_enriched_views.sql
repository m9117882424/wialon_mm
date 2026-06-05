CREATE OR REPLACE VIEW v_wialon_mm_daily_enriched AS
SELECT
    d.*,
    CASE
        WHEN d.grouping_raw ILIKE '%GENERATOR%'
          OR d.grouping_raw ILIKE '%ГЕНЕРАТОР%'
          OR d.grouping_raw ILIKE '%JENERATOR%'
          OR d.grouping_raw ILIKE '%JENERATÖR%'
          OR d.grouping_raw ILIKE '%JENERATÖR%'
        THEN 'Генераторы'

        WHEN d.grouping_raw ILIKE '%KOMPRES%'
          OR d.grouping_raw ILIKE '%КОМПРЕС%'
        THEN 'Компрессоры'

        WHEN d.grouping_raw ILIKE '%AYDINLATMA%'
          OR d.grouping_raw ILIKE '%СВЕТ%'
          OR d.grouping_raw ILIKE '%CBET%'
        THEN 'Освещение'

        WHEN d.grouping_raw ILIKE '%VIBROPLATE%'
          OR d.grouping_raw ILIKE '%ВИБРОПЛИТ%'
        THEN 'Виброплиты'

        ELSE 'Прочее'
    END AS equipment_type
FROM v_wialon_mm_daily d;

CREATE OR REPLACE VIEW v_wialon_mm_equipment_summary AS
SELECT
    report_date,
    equipment_type,
    grouping_raw AS equipment_name,
    COUNT(*) AS intervals_count,
    ROUND(SUM(motohours_hours)::numeric, 2) AS total_motohours,
    ROUND(
        COALESCE(
            SUM(motohours_hours * active_work_pct) / NULLIF(SUM(motohours_hours), 0),
            AVG(active_work_pct)
        )::numeric,
        2
    ) AS weighted_active_work_pct,
    ROUND(
        COALESCE(
            SUM(motohours_hours * idle_pct) / NULLIF(SUM(motohours_hours), 0),
            AVG(idle_pct)
        )::numeric,
        2
    ) AS weighted_idle_pct
FROM v_wialon_mm_daily_enriched
GROUP BY report_date, equipment_type, grouping_raw;
