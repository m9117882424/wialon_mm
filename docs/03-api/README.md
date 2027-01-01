# API и интеграции · Wialon MM · Моточасы и простои

[Все разделы](../README.md)

Доступность проверяется через /health. Сводка, строки и динамика доступны через /api/summary, /api/rows и /api/timeseries. Для сравнения задайте один диапазон дат.

## Проверить по исходникам

- [app/main.py](../../app/main.py)

<!-- tsm:facts:start -->
Проверьте `GET /health`, затем сводку `GET /api/summary`, детализацию `GET /api/rows` и динамику `GET /api/timeseries`.
<!-- tsm:facts:end -->
