#!/usr/bin/env python3
"""FRED·EIA 주간 원유 계열이 이 컴퓨터(집 PC·Actions)에서 받히는지 시험 — macro-eia 서버 403/404 원인 가르기(12/26).
키 없이 fredgraph.csv만 부른다. 결과 core/ops/fred_probe.json(계열마다 HTTP 코드·마지막 날짜·값, 어디서 돌았나). 값·키 없음."""
import datetime as dt, json, os, platform, sys, urllib.error, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import feed_eia as E

out = {'at': dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='minutes'),
       'where': os.environ.get('HEAVY_WHERE') or ('actions' if os.environ.get('GITHUB_ACTIONS') else platform.node()[:20]), 'series': {}}
since = (dt.date.today() - dt.timedelta(days=60)).isoformat()
for sid, *_ in E.SERIES:
    url = f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={since}'
    r = {'url_id': sid}
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'seoks-macro/1.0'}), timeout=25) as h:
            rows = [ln.split(',') for ln in h.read().decode('utf-8', 'replace').splitlines()[1:] if ln.strip()]
        r.update(code=200, last=rows[-1][0] if rows else None, n=len(rows))
    except urllib.error.HTTPError as e:
        r.update(code=e.code)
    except Exception as e:  # noqa: BLE001
        r.update(code=None, err=type(e).__name__)
    out['series'][sid] = r
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ops', 'fred_probe.json')
json.dump(out, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(' · '.join(f"{k} {v.get('code')} {v.get('last') or ''}" for k, v in out['series'].items()))
