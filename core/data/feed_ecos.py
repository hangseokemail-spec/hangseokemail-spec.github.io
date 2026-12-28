#!/usr/bin/env python3
"""macro-ecos — 한국은행 ECOS 경제통계를 공동 데이터 풀에 (O-hq-키확인, 2026-12-03).

서버가 평일 18:20 한 번 받아 허브 core/series/ecos_<id>.json(작은 시계열)과 ecos_key100.json(100대 통계 오늘 값),
ecos_status.json(머리)에 쓴다. 앱은 ECOS를 직접 부르지 않고 이 파일만 읽는다(처음은 그림자 — 화면·점수에 안 씀).
쓰는 곳(consumers.json sources.ecos): Bridge 한국 판단 · Paper 한국면 · Stock 국내 ETF 해석.

환경: ECOS_API_KEY(서버 비밀값, 무료). 키 값은 어디에도 쓰지 않는다(오류 메시지에 섞여 오면 지움).
    python3 core/data/feed_ecos.py [--out core/series] [--days 400] [--months 60]
"""
import argparse
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.request

API = 'https://ecos.bok.or.kr/api/'
# id: (이름, 통계표, 주기, 항목, 단위 메모) — 코드는 2026-12-03 ECOS 샘플 키로 확인
SERIES = {
    'base_rate': ('한국은행 기준금리', '722Y001', 'M', '0101000', '연%'),
    'usdkrw': ('원/달러 매매기준율', '731Y001', 'D', '0000001', '원'),
    'ktb3y': ('국고채 3년', '817Y002', 'D', '010200000', '연%'),
    'ktb10y': ('국고채 10년', '817Y002', 'D', '010210000', '연%'),
    'exports': ('수출금액(통관)', '901Y118', 'M', 'T002', '천달러'),
    'm2': ('M2 광의통화(평잔, 계절조정)', '161Y005', 'M', 'BBHS00', '십억원'),
    'current_account': ('경상수지', '301Y013', 'M', '000000', '백만달러'),
}
KEY = ''
PAGE = 1000  # 한 번에 받는 줄 수(시험용 sample 키는 10)


def kst_now():
    return dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)


def scrub(s):
    s = str(s or '')
    return s.replace(KEY, '<키>')[:200] if KEY else s[:200]


def call(path):
    url = API + path
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'seoks-ecos/1'}), timeout=30) as r:
                return json.loads(r.read().decode('utf-8', 'replace'))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            err = type(e).__name__
            time.sleep(2 + 3 * i)
    return {'RESULT': {'CODE': 'NET', 'MESSAGE': err}}


def fetch(stat, cyc, item, start, end):
    rows, pos = [], 1
    while True:
        j = call(f'StatisticSearch/{KEY}/json/kr/{pos}/{pos + PAGE - 1}/{stat}/{cyc}/{start}/{end}/{item}')
        if 'RESULT' in j:
            r = j['RESULT'] or {}
            if r.get('CODE') == 'INFO-200':  # 자료 없음
                break
            raise RuntimeError(f"{r.get('CODE')} {scrub(r.get('MESSAGE'))}")
        blk = j.get('StatisticSearch') or {}
        got = blk.get('row') or []
        rows += got
        if len(got) < PAGE or len(rows) >= int(blk.get('list_total_count') or 0):
            break
        pos += PAGE
    out = []
    for r in rows:
        try:
            out.append([r['TIME'], float(r['DATA_VALUE'])])
        except (KeyError, TypeError, ValueError):
            continue
    return out


def fmt_time(t, cyc):
    if cyc == 'D' and len(t) == 8:
        return f'{t[:4]}-{t[4:6]}-{t[6:]}'
    if cyc == 'M' and len(t) == 6:
        return f'{t[:4]}-{t[4:]}'
    return t


def main():
    global KEY, PAGE
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='core/series')
    ap.add_argument('--days', type=int, default=400)
    ap.add_argument('--months', type=int, default=60)
    ap.add_argument('--page', type=int, default=1000)
    a = ap.parse_args()
    PAGE = a.page
    KEY = (os.environ.get('ECOS_API_KEY') or '').strip()
    now = kst_now()
    status = {'about': '한국은행 ECOS → 공동 데이터 풀(core/data/feed_ecos.py, 서버 macro-ecos 평일 18:20). 그림자 — 화면·점수에 안 씀',
              'at': now.strftime('%Y-%m-%d %H:%M KST'), 'order': 'O-hq-키확인', 'series': {}}
    os.makedirs(a.out, exist_ok=True)
    if not KEY:
        status.update(ok=False, why='ECOS_API_KEY 없음')
        json.dump(status, open(os.path.join(a.out, 'ecos_status.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('ECOS_API_KEY 없음 — 건너뜀')
        return 0
    d0 = (now - dt.timedelta(days=a.days)).strftime('%Y%m%d')
    m0 = (now - dt.timedelta(days=31 * a.months)).strftime('%Y%m')
    fails = 0
    for sid, (name, stat, cyc, item, unit) in SERIES.items():
        start, end = (d0, now.strftime('%Y%m%d')) if cyc == 'D' else (m0, now.strftime('%Y%m'))
        try:
            rows = fetch(stat, cyc, item, start, end)
        except Exception as e:
            fails += 1
            status['series'][sid] = {'ok': False, 'why': scrub(e)}
            continue
        if not rows:   # 12/25: 0건이면 지난 파일을 빈 줄과 새 시각으로 덮지 않음
            fails += 1
            status['series'][sid] = {'ok': False, 'why': '0건 — 지난 파일 그대로'}
            continue
        path = os.path.join(a.out, f'ecos_{sid}.json')
        doc = {'id': f'ecos:{sid}', 'name': name, 'src': 'ecos', 'stat': stat, 'item': item, 'cycle': cyc, 'unit': unit,
               'updated': status['at'], 'rows': [[fmt_time(t, cyc), v] for t, v in rows]}
        json.dump(doc, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        last = doc['rows'][-1] if doc['rows'] else None
        status['series'][sid] = {'ok': bool(rows), 'rows': len(rows), 'last': last}
        time.sleep(0.3)
    # 100대 통계 오늘 값(최신 값 한 장 — 수출·물가·고용 등 넓게 보기)
    j = call(f'KeyStatisticList/{KEY}/json/kr/1/{min(PAGE, 200)}')
    if 'RESULT' in j:
        fails += 1
        status['key100'] = {'ok': False, 'why': f"{(j['RESULT'] or {}).get('CODE')} {scrub((j['RESULT'] or {}).get('MESSAGE'))}"}
    else:
        rows = (j.get('KeyStatisticList') or {}).get('row') or []
    if 'RESULT' not in j and not rows:
        fails += 1
        status['key100'] = {'ok': False, 'why': '0건 — 지난 파일 그대로'}
    elif 'RESULT' not in j:
        key100 = {'about': '한국은행 100대 통계지표 최신 값(ECOS KeyStatisticList) — 하루 한 장, 그림자', 'at': status['at'],
                  'rows': [[r.get('CLASS_NAME'), r.get('KEYSTAT_NAME'), r.get('DATA_VALUE'), r.get('CYCLE'), r.get('UNIT_NAME')]
                           for r in rows]}
        json.dump(key100, open(os.path.join(a.out, 'ecos_key100.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        status['key100'] = {'ok': bool(rows), 'rows': len(rows)}
    status['ok'] = fails == 0
    json.dump(status, open(os.path.join(a.out, 'ecos_status.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"ECOS {len(SERIES) + 1 - fails}/{len(SERIES) + 1} 성공")
    return 1 if fails > len(SERIES) // 2 else 0


if __name__ == '__main__':
    sys.exit(main())
