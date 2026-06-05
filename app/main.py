from datetime import date, datetime
from decimal import Decimal
from typing import Any

from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse

from app.db import ensure_schema, fetch_rows, fetch_summary, fetch_timeseries

app = FastAPI(title='Wialon MM Dashboard')


def jsonable(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: jsonable(v) for k, v in value.items()}
    if isinstance(value, list):
        return [jsonable(v) for v in value]
    return value


@app.on_event('startup')
def startup() -> None:
    ensure_schema()


@app.get('/health')
def health() -> dict[str, str]:
    return {'status': 'ok'}


@app.get('/api/summary')
def api_summary(report_date: date = Query(default_factory=date.today, alias='date')) -> dict[str, Any]:
    return jsonable(fetch_summary(report_date))


@app.get('/api/rows')
def api_rows(report_date: date | None = Query(default=None, alias='date'), limit: int = 500) -> list[dict[str, Any]]:
    return jsonable(fetch_rows(report_date, limit))


@app.get('/api/timeseries')
def api_timeseries(days: int = 14) -> list[dict[str, Any]]:
    return jsonable(fetch_timeseries(days))


@app.get('/', response_class=HTMLResponse)
def dashboard() -> str:
    return '''
<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Wialon MM Dashboard</title>
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
  <style>
    body{font-family:Arial, sans-serif;background:#f4f6f8;margin:0;color:#18202a}
    header{background:#111827;color:white;padding:18px 24px}
    main{padding:22px;max-width:1400px;margin:auto}
    .filters{display:flex;gap:12px;align-items:center;margin-bottom:18px}
    input,button{padding:9px 11px;border:1px solid #cbd5e1;border-radius:8px;background:white}
    button{cursor:pointer;background:#111827;color:white}
    .cards{display:grid;grid-template-columns:repeat(4,minmax(180px,1fr));gap:14px;margin-bottom:18px}
    .card{background:white;border-radius:14px;padding:16px;box-shadow:0 2px 10px rgba(15,23,42,.07)}
    .label{color:#64748b;font-size:13px}.value{font-size:27px;font-weight:700;margin-top:7px}
    .panel{background:white;border-radius:14px;padding:16px;margin-bottom:18px;box-shadow:0 2px 10px rgba(15,23,42,.07)}
    table{width:100%;border-collapse:collapse;font-size:13px}th,td{padding:9px;border-bottom:1px solid #e5e7eb;text-align:left}th{background:#f8fafc;color:#334155}
    .right{text-align:right}.bad{font-weight:700}.muted{color:#64748b}
  </style>
</head>
<body>
<header><h2>Wialon MM Dashboard</h2><div class="muted">Моточасы · полезная работа · простой</div></header>
<main>
  <div class="filters">
    <label>Дата: <input type="date" id="date"></label>
    <button onclick="loadData()">Обновить</button>
  </div>
  <section class="cards">
    <div class="card"><div class="label">Объектов</div><div class="value" id="objects">—</div></div>
    <div class="card"><div class="label">Моточасы</div><div class="value" id="hours">—</div></div>
    <div class="card"><div class="label">Полезная работа</div><div class="value" id="active">—</div></div>
    <div class="card"><div class="label">Простой</div><div class="value" id="idle">—</div></div>
  </section>
  <section class="panel"><canvas id="chart" height="90"></canvas></section>
  <section class="panel"><h3>ТОП по простою</h3><table><thead><tr><th>Объект</th><th>Начало</th><th>Конец</th><th class="right">Моточасы</th><th class="right">Полезная</th><th class="right">Простой</th></tr></thead><tbody id="rows"></tbody></table></section>
</main>
<script>
let chart;
function fmt(v,d=2){ if(v===null||v===undefined) return '—'; return Number(v).toFixed(d); }
function yesterday(){ const d=new Date(); d.setDate(d.getDate()-1); return d.toISOString().slice(0,10); }
async function loadData(){
  const dt=document.getElementById('date').value || yesterday();
  document.getElementById('date').value=dt;
  const [s,r,t]=await Promise.all([
    fetch('/api/summary?date='+dt).then(x=>x.json()),
    fetch('/api/rows?date='+dt+'&limit=100').then(x=>x.json()),
    fetch('/api/timeseries?days=14').then(x=>x.json())
  ]);
  document.getElementById('objects').textContent=s.objects_count ?? 0;
  document.getElementById('hours').textContent=fmt(s.total_motohours,1);
  document.getElementById('active').textContent=fmt(s.weighted_active_pct,1)+' %';
  document.getElementById('idle').textContent=fmt(s.weighted_idle_pct,1)+' %';
  document.getElementById('rows').innerHTML=r.map(x=>`<tr><td>${x.object_name||x.grouping_raw}</td><td>${x.begin_at||''}</td><td>${x.end_at||''}</td><td class="right">${fmt(x.motohours_hours,2)}</td><td class="right">${fmt(x.active_work_pct,2)}%</td><td class="right bad">${fmt(x.idle_pct,2)}%</td></tr>`).join('');
  const labels=t.map(x=>x.report_date);
  const active=t.map(x=>Number(x.active_pct||0));
  const idle=t.map(x=>Number(x.idle_pct||0));
  if(chart) chart.destroy();
  chart=new Chart(document.getElementById('chart'),{type:'line',data:{labels,datasets:[{label:'Полезная работа %',data:active},{label:'Простой %',data:idle}]},options:{responsive:true,interaction:{mode:'index',intersect:false},scales:{y:{beginAtZero:true,max:100}}}});
}
loadData();
</script>
</body>
</html>
'''
