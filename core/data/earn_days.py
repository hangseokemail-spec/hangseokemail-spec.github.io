#!/usr/bin/env python3
"""회사마다 지난 실적 발표가 언제였는지 SEC 접수 시각으로 모은다(12/31 석스님이 고르신 '다음 실적까지 남은 날과 지난 발표 때 주가').

  SEC_UA="이름 메일" python3 core/data/earn_days.py --hub .      # core/data/earn_days.json
- 8-K 2.02는 실적 말고도 쓴다(월간 판매, 예비 실적). 그래서 분기 보고서(10-Q, 10-K) 바로 앞의 2.02 하나만 실적 발표로 센다.
  아직 보고서가 안 나온 마지막 발표는 앞 발표에서 60일이 지났을 때만 센다.
- 줄: [날짜(미국 동부), 때]. 때 a = 장 마감 뒤(주가는 다음 거래일에 움직임), b = 그 전.
- 6-K를 내는 외국 회사는 때를 알 수 없어 싣지 않는다. 못 받은 회사는 앞 값을 둔다. AI와 키를 쓰지 않는다.
읽는 곳: tech/engine.py(발표 뒤 첫날 주가), core/radar/gap.py
"""
import argparse
import csv
import datetime as dt
import json
import os
import sys
import time
import urllib.request
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import once  # noqa: E402

NY, KST = ZoneInfo('America/New_York'), dt.timezone(dt.timedelta(hours=9))
UA = os.environ.get('SEC_UA', '').strip() or 'seoks research'
KEEP = 10


def get(url):
    """오늘 다른 작업이 받은 같은 원문이 있으면 그것을 쓴다"""
    def direct():
        time.sleep(.12)
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=20) as r:
            b = r.read()
        json.loads(b)
        return b
    return json.loads(once.fetch(url, direct, 12 * 3600))


def cut(f):
    return [x for x in zip(f['form'], f['items'], f['acceptanceDateTime'], f['filingDate']) if x[0] in ('8-K', '10-Q', '10-K')]


def pick(rows):
    """rows: (양식, 항목, 접수 시각, 제출일) → [[날짜, 때]] 옛것부터"""
    ann = sorted(dt.datetime.fromisoformat(a.replace('Z', '+00:00')).astimezone(NY) for f, it, a, _ in rows if f == '8-K' and '2.02' in (it or ''))
    rep = sorted(dt.date.fromisoformat(d) for f, _, _, d in rows if f in ('10-Q', '10-K'))
    out = []
    for r in rep:
        c = [x for x in ann if dt.timedelta(0) <= r - x.date() <= dt.timedelta(days=60)]
        if c and c[-1] not in out:
            out.append(c[-1])
    if ann and out and ann[-1] > out[-1] and (ann[-1] - out[-1]).days >= 60:
        out.append(ann[-1])
    return [[x.date().isoformat(), 'a' if x.hour >= 16 else 'b'] for x in out[-KEEP:]]


def ciks(hub, want):
    c = {}
    with open(os.path.join(hub, 'chart/db/sp500.csv'), encoding='utf-8') as f:
        c.update({r['Symbol'].replace('.', '-'): int(r['CIK']) for r in csv.DictReader(f)})
    try:
        for x in get('https://www.sec.gov/files/company_tickers.json').values():
            c[x['ticker']] = x['cik_str']
    except Exception as e:  # 클라우드에서는 이 주소만 막혀 있다. S&P 500 표로 충분하다
        print('SEC 티커표 못 받음:', e)
    return {t: c[t] for t in want if t in c}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', default='.')
    ap.add_argument('--only', default='')
    a = ap.parse_args()
    path = os.path.join(a.hub, 'core/data/earn_days.json')
    old = json.load(open(path, encoding='utf-8'))['d'] if os.path.exists(path) else {}
    want = [r[0] for r in json.load(open(os.path.join(a.hub, 'tech/data/index.json'), encoding='utf-8'))['rows']]
    if a.only:
        want = a.only.split(',')
    new, bad = {}, []
    for t, c in ciks(a.hub, want).items():
        try:
            f = get(f'https://data.sec.gov/submissions/CIK{c:010d}.json')['filings']
            rows = cut(f['recent'])
            got = pick(rows)
            for x in f.get('files', [])[:6]:      # 은행은 공시가 많아 최근 묶음에 한 해치뿐이다
                if len(got) >= 8 or not got:
                    break
                rows += cut(get('https://data.sec.gov/submissions/' + x['name']))
                got = pick(rows)
        except Exception:
            bad.append(t)
            continue
        if got:
            new[t] = got
    if len(bad) > max(5, len(want) * .2):
        raise SystemExit(f'SEC에서 {len(bad)}곳을 못 받아 멈춤. 앞 자료를 그대로 둔다')
    with open(path, 'w', encoding='utf-8') as f:
        json.dump({'at': dt.datetime.now(KST).isoformat(timespec='minutes'), 'src': 'SEC 접수 시각(8-K 2.02)', 'fail': bad, 'd': dict(sorted({**old, **new}.items()))},
                  f, ensure_ascii=False, separators=(',', ':'))
    print('회사', len(new), '못 받음', bad)


if __name__ == '__main__':
    main()
