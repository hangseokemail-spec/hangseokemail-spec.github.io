#!/usr/bin/env python3
"""작업표 시각표를 한 주(월~일) 1분씩 펼쳐, 무거운 작업(mem_mb ≥ server.heavy_mb)이 같은 10분 칸에 둘 이상 오는지 본다 (O-hq-15).
  python3 core/runner/memgrid.py          겹침만(없으면 '겹침 0')
  python3 core/runner/memgrid.py --table  요일·시각별 표(마크다운)
감시·뒤 잇기·깨우기로 도는 작업은 시각을 미리 알 수 없어 빼고, 큰 자리가 하나라 실제로는 줄 서서 차례로 돈다."""
import datetime as dt, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runner as R
d = json.load(open(os.path.join(R.HERE, 'jobs.json'), encoding='utf-8'))
H = d['server'].get('heavy_mb', 200)
jobs = [j for j in d['jobs'] if j.get('enabled', True) and j.get('cmd') and j.get('where', 'server') != 'cloud']
mon = dt.datetime(2026, 11, 30, tzinfo=R.KST)  # 월요일
hits = {}
for j in jobs:
    for e in j.get('cron') or []:
        c = R.cron_parse(e)
        for m in range(7 * 24 * 60):
            t = mon + dt.timedelta(minutes=m)
            if R.cron_match(c, t):
                hits.setdefault(j['name'], []).append(t)
DOW = '월화수목금토일'
bucket = {}
for n, ts in hits.items():
    j = next(x for x in jobs if x['name'] == n)
    for t in ts:
        k = (t.weekday(), t.hour, t.minute // 10)
        bucket.setdefault(k, []).append((t.strftime('%H:%M'), n, j.get('mem_mb', 0)))
bad = []
for k, v in sorted(bucket.items()):
    hv = sorted({(hm, n) for hm, n, mb in v if mb >= H})
    if len(hv) > 1:
        bad.append((k, hv))
if '--table' in sys.argv:
    print('| 시각(KST) | 요일 | 작업(예상 MB) |')
    print('|---|---|---|')
    rows = {}
    for (wd, h, m10), v in bucket.items():
        for hm, n, mb in v:
            if n in ('chart-live', 'top100-quotes'):
                continue  # 장중 30분마다(가벼움) — 표에서 뺌
            rows.setdefault((hm, n, mb), set()).add(wd)
    for (hm, n, mb), wds in sorted(rows.items()):
        ws = sorted(wds)
        wtxt = '매일' if len(ws) == 7 else ('화~토' if ws == [1, 2, 3, 4, 5] else ('월~금' if ws == [0, 1, 2, 3, 4] else '·'.join(DOW[w] for w in ws)))
        print(f"| {hm} | {wtxt} | {'**' if mb >= H else ''}{n} {mb}{'**' if mb >= H else ''} |")
for k, hv in bad:
    print('겹침', DOW[k[0]], f'{k[1]:02d}:{k[2]}0', hv)
print(f'무거운 작업(≥{H}MB) 같은 10분 칸 겹침 {len(bad)}')
