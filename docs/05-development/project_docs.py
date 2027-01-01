"""Handbook assertions extracted from project sources."""
from freshness import read, require

RULES = {'api': ('app/main.py',
         ["@app.get('/health')",
          "@app.get('/api/summary')",
          "@app.get('/api/rows')",
          "@app.get('/api/timeseries')"],
         'Проверьте `GET /health`, затем сводку `GET /api/summary`, детализацию `GET /api/rows` и '
         'динамику `GET /api/timeseries`.',
         ['app/report_parser.py']),
 'guides': ('app/main.py',
            ['type="date" id="date"', "fetch('/api/summary?date='+dt)", "fetch('/api/rows?date='+dt"],
            'Выберите дату. Сводка и строки используют одно значение параметра `date`.',
            []),
 'ops': ('deploy/wialon-mm-load-yesterday.timer',
         ['OnCalendar=*-*-* 04:00:00'],
         'Плановое время загрузки за вчера в таймере — `04:00:00` ежедневно. Сверьте часовой пояс узла.',
         ['scripts/load_yesterday.py', 'scripts/load_range.py', 'deploy/*.service', 'app/loader.py'])}


WATCH = {area: [item[0], *item[3]] for area, item in RULES.items()}


def facts():
    blocks = {}
    for area, (path, fragments, paragraph, _) in RULES.items():
        source = read(path)
        for fragment in fragments:
            require(fragment in source, f"{area}: {path} no longer matches {fragment!r}")
        blocks[area] = paragraph
    return blocks
