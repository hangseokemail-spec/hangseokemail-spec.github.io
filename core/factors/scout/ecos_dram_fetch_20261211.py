#!/usr/bin/env python3
"""ECOS 수출물가지수(품목별 402Y016·기본분류 402Y014)에서 D램·플래시메모리 품목을 찾아 월 값을 받는다.
서버(ECOS_API_KEY 환경변수가 있는 곳)에서만 돈다. 키는 출력·파일에 쓰지 않는다. 호출 상한 20회.
사용: python3 ecos_dram_fetch_20261211.py <출력 폴더>   → 품목표 items.json, 시계열 ecos.csv(observation_date,값) 한 개
시험은 fasttrack_20261211_2.py 와 같은 통계로(ppi.csv 자리에 ecos.csv)."""
import json, os, sys, urllib.request
KEY = os.environ.get('ECOS_API_KEY', '')
if not KEY:
    sys.exit('ECOS_API_KEY 없음 — 서버에서 실행')
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
N = 0
def call(p):
    global N
    N += 1
    assert N <= 20, '호출 상한 20회'
    with urllib.request.urlopen('https://ecos.bok.or.kr/api/' + p.replace('<K>', KEY), timeout=30) as r:
        return json.loads(r.read().decode())
found = []
for stat in ('402Y016', '402Y014'):
    j = call(f'StatisticItemList/<K>/json/kr/1/1000/{stat}')
    rows = (j.get('StatisticItemList') or {}).get('row') or []
    for r in rows:
        if r['CYCLE'] == 'M' and any(k in r['ITEM_NAME'] for k in ('D램', 'DRAM', '플래시', '메모리')):
            found.append({k: r[k] for k in ('STAT_CODE', 'GRP_CODE', 'ITEM_CODE', 'ITEM_NAME', 'UNIT_NAME', 'START_TIME', 'END_TIME')})
json.dump(found, open(os.path.join(OUT, 'items.json'), 'w'), ensure_ascii=False, indent=1)
print(json.dumps(found, ensure_ascii=False, indent=1))
pick = next((f for f in found if 'D램' in f['ITEM_NAME'] or 'DRAM' in f['ITEM_NAME']), None) or (found[0] if found else None)
if pick:
    j = call(f"StatisticSearch/<K>/json/kr/1/200/{pick['STAT_CODE']}/M/201901/202612/{pick['ITEM_CODE']}")
    rows = (j.get('StatisticSearch') or {}).get('row') or []
    with open(os.path.join(OUT, 'ecos.csv'), 'w') as f:
        f.write('observation_date,v\n')
        for r in rows:
            t = r['TIME']; f.write(f'{t[:4]}-{t[4:6]}-01,{r["DATA_VALUE"]}\n')
    print('시계열', len(rows), '줄 · 호출', N, '회')
