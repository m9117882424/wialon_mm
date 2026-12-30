# Wialon MM Dashboard

Автоматическая загрузка ежедневного отчёта Wialon по моточасам / полезной работе / простоям в PostgreSQL и простой FastAPI-дашборд.

## Параметры текущего отчёта

```text
WIALON_REPORT_RESOURCE_ID=600148718
WIALON_REPORT_TEMPLATE_ID=6
WIALON_REPORT_OBJECT_ID=601661605
WIALON_REPORT_OBJECT_SEC_ID=0
```

Загрузчик по умолчанию каждый день забирает предыдущий день: `00:00:00 — 23:59:59`.

## Структура

```text
app/
  main.py              FastAPI dashboard
  loader.py            загрузка отчёта Wialon в PostgreSQL
  wialon_client.py     клиент Wialon Remote API
  report_parser.py     нормализация строк отчёта
  db.py                работа с PostgreSQL
scripts/
  load_yesterday.py    загрузить вчерашний день
  load_range.py        загрузить диапазон дат
  check_report.py      тестовый запуск отчёта без записи в БД
deploy/
  *.service            systemd units
  *.timer              ежедневный запуск
sql/
  001_init.sql         таблицы и индексы
```

## Быстрый запуск локально

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
nano .env

python scripts/load_yesterday.py
uvicorn app.main:app --host 127.0.0.1 --port 8016
```

Открыть:

```text
http://127.0.0.1:8016/
```

## PostgreSQL

Создать отдельную БД можно так:

```bash
sudo -u postgres psql
```

```sql
CREATE USER wialon_mm WITH PASSWORD 'CHANGE_ME_STRONG_PASSWORD';
CREATE DATABASE wialon_mm OWNER wialon_mm;
GRANT ALL PRIVILEGES ON DATABASE wialon_mm TO wialon_mm;
\q
```

Потом применить схему:

```bash
psql "postgresql://wialon_mm:CHANGE_ME_STRONG_PASSWORD@127.0.0.1:5432/wialon_mm" -f sql/001_init.sql
```

Если нужно писать в уже существующую БД проекта `tech_bi`, просто укажи соответствующий `DATABASE_URL` в `.env`.

## Автозагрузка через systemd timer

```bash
sudo cp deploy/wialon-mm.service /etc/systemd/system/
sudo cp deploy/wialon-mm-load-yesterday.service /etc/systemd/system/
sudo cp deploy/wialon-mm-load-yesterday.timer /etc/systemd/system/

sudo systemctl daemon-reload
sudo systemctl enable --now wialon-mm.service
sudo systemctl enable --now wialon-mm-load-yesterday.timer

systemctl status wialon-mm.service --no-pager -l
systemctl list-timers | grep wialon-mm
```

Ручной запуск загрузки:

```bash
sudo systemctl start wialon-mm-load-yesterday.service
journalctl -u wialon-mm-load-yesterday.service -n 100 --no-pager
```

## API

```text
GET /api/summary?date=2026-06-04
GET /api/rows?date=2026-06-04
GET /api/timeseries?days=14
GET /health
```

## Безопасность

В репозитории нет `.env` и токенов. Все секреты только на сервере.

[Документация проекта · 10 разделов](docs/README.md)
