#!/usr/bin/env python3
"""Finnhub(finnhub.io) 무료 API → 공동 데이터 풀 그림자 — O-hq-핀허브(2026-12-03).

  python3 core/data/finnhub.py earnings --hub .   # 실적 발표 일정(7일 전~+14일, 미국 동부 날짜 — 지난 발표 실제치 포함, 12/8) → core/data/earnings_cal.json
  python3 core/data/finnhub.py reco --hub .       # TOP100 애널리스트 추천 추세(최근 4달) → core/data/fh_reco.json
  python3 core/data/finnhub.py insider --hub .    # TOP100 내부자 거래(최근 90일 요약·최근 5건) → core/data/fh_insider.json
  python3 core/data/finnhub.py weekly --hub .     # reco + insider

원칙: 서버가 한 번만 받아 풀에 넣고 앱은 이 파일만 읽는다(앱이 Finnhub를 직접 부르지 않음). 모두 그림자(mode: shadow) —
화면·점수에 넣는 것은 각 앱 규칙. 무료 분당 60회 → 요청마다 1초 간격. 키(FINNHUB_API_KEY, 없으면 FINNHUB_KEY·FINNHUB_TOKEN)는
서버 비밀값에만, 어디에도 적지 않는다. 키가 없거나 첫 요청이 실패하면 그날은 파일을 건드리지 않고 정상 종료(건너뜀).
"""
import argparse
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = 'https://finnhub.io/api/v1/'
NAMES = ('FINNHUB_API_KEY', 'FINNHUB_KEY', 'FINNHUB_TOKEN')
TOP100_URL = 'https://raw.githubusercontent.com/hangseokemail-spec/top100/data/meta.json'
GAP = 1.05  # 초 — 무료 분당 60회 아래


def now_kst():
    return dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)


def us_today():
    return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=5)).date()


def key():
    for n in NAMES:
        v = (os.environ.get(n) or '').strip()
        if v:
            return v
    return ''


_last = [0.0]


def call(path, params, k):
    wait = GAP - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    url = BASE + path.lstrip('/') + '?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={'X-Finnhub-Token': k, 'Accept': 'application/json',
                                               'User-Agent': 'seoks-pool/1'})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            code, body = r.status, r.read()
    except urllib.error.HTTPError as e:
        code, body = e.code, b''
        if e.code == 429:  # 한도 — 한 번 쉬고 다시
            time.sleep(30)
            _last[0] = time.time()
            return call(path, params, k)
    except Exception as e:
        _last[0] = time.time()
        return None, type(e).__name__
    _last[0] = time.time()
    if code != 200:
        return None, f'HTTP {code}'
    try:
        return json.loads(body.decode('utf-8', 'replace') or 'null'), None
    except Exception:
        return None, 'JSON 아님'


def jsave(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
        f.write('\n')
    os.replace(tmp, p)


def top100():
    try:
        with urllib.request.urlopen(urllib.request.Request(TOP100_URL, headers={'User-Agent': 'seoks-pool/1'}),
                                    timeout=20) as r:
            t = json.loads(r.read().decode('utf-8')).get('top') or []
        return [s for s in t if isinstance(s, str)]  # 전부(1/2 TOP150)
    except Exception as e:
        print('TOP100 목록 못 받음:', type(e).__name__)
        return []


def head(kind, extra=None):
    h = {'at': now_kst().strftime('%Y-%m-%d %H:%M KST'), 'source': 'Finnhub(finnhub.io 무료)', 'kind': kind,
         'mode': 'shadow', 'order': 'O-hq-핀허브',
         'note': '그림자 — 화면·점수에 넣는 것은 각 앱 규칙. 원천을 직접 부르지 말고 이 파일을 읽는다(core/data/SOURCES.md)'}
    h.update(extra or {})
    return h


def do_earnings(hub, k):
    syms = set(top100())
    d0 = us_today()
    d1 = d0 + dt.timedelta(days=14)
    db = d0 - dt.timedelta(days=7)  # 12/8 브리프 모델 폐지 일감 6: 지난 발표 실제치(epsActual·revenueActual)도 받게 7일 전부터
    j, err = call('/calendar/earnings', {'from': db.isoformat(), 'to': d1.isoformat()}, k)
    if j is None:
        print('실적 일정 실패 — 오늘 건너뜀:', err)
        return 0
    rows = (j or {}).get('earningsCalendar') or []
    if not rows:   # 12/25: 앞뒤 3주에 0건은 정상일 수 없음 — 지난 일정을 빈 표와 새 시각으로 덮지 않음
        print('실적 일정 0건 — 지난 파일 그대로')
        return 0
    cols = ['date', 'symbol', 'hour', 'epsEstimate', 'revenueEstimate', 'epsActual', 'revenueActual', 'quarter', 'year']
    keep = []
    for r in rows:
        s = r.get('symbol')
        keep.append([r.get(c) for c in cols] + [s in syms])  # 무료 응답은 2주 수백 건 — 다 남김(12/3 시험 7일 174건)
    keep.sort(key=lambda x: (x[0] or '', x[1] or ''))
    cols2 = cols + ['top100']
    try:   # 12/11 두 번째 집계(야후 0q, core/data/surp2.py) — 기존 열 뒤에 eps_surp2·rev_surp2·surp_src2·surp_agree
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import surp2
        cols2, keep = surp2.merge(hub, cols2, keep)
    except Exception as e:  # noqa: BLE001
        print('두 번째 집계 실패 — 열 없이 저장:', type(e).__name__, str(e)[:80])
    out = head('earnings_calendar', {'from': db.isoformat(), 'to': d1.isoformat(), 'today': d0.isoformat(), 'total': len(rows),
                                     'kept': len(keep), 
                                     'hour_codes': {'bmo': '장 전', 'amc': '장 뒤', 'dmh': '장중', '': '미정'},
                                     'cols': cols2, 'rows': keep,
                                     'top100_this_week': sorted({x[1] for x in keep if x[9] and x[0] and x[0] <= (d0 + dt.timedelta(days=7)).isoformat()})})
    jsave(os.path.join(hub, 'core', 'data', 'earnings_cal.json'), out)
    print(f'실적 일정 {len(rows)}건 중 {len(keep)}건 저장')
    try:
        do_earnings_season(hub, k, cols2, keep, syms)
    except Exception as e:  # noqa: BLE001 — 누적 장부는 덤
        print('시즌 실적 누적 실패:', type(e).__name__, str(e)[:80])
    try:
        do_earnings_ahead(hub, k, d1, syms)
    except Exception as e:  # noqa: BLE001 — 앞날 일정은 덤, 본 일정은 이미 저장
        print('앞날 일정 실패:', type(e).__name__, str(e)[:80])
    return 1


SEASON_KEEP_DAYS = 120   # 12/12 15:54 석스님 "이번 분기 실적을 누적 … 1달씩 모아서" — 발표 실적(epsActual 있는 줄)을 넉 달치 쌓는다


def do_earnings_season(hub, k, cols, keep, syms):
    """브리프 실적 탭 '이번 시즌 실적'(서프라이즈·미스 2단, 달마다)용 누적 장부 → core/data/earnings_season.json.
    earnings_cal.json은 7일 전부터만 받는 창이라 날이 지나면 앞 발표가 빠진다 — 여기에 실제치가 나온 줄을 (symbol, date)로 쌓는다.
    처음 만들 때는 넉 달 전부터 14일씩 나눠 한 번 받아 채운다(무료 한도 안, 1.2초 간격)."""
    p = os.path.join(hub, 'core', 'data', 'earnings_season.json')
    old = {}
    try:
        old = json.load(open(p, encoding='utf-8'))
    except Exception:  # noqa: BLE001
        old = {}
    ix = {c: i for i, c in enumerate(cols)}
    base = ['date', 'symbol', 'hour', 'epsEstimate', 'revenueEstimate', 'epsActual', 'revenueActual', 'quarter', 'year', 'top100']
    rows = {}
    for r in (old.get('rows') or []) if old.get('cols') == base else []:
        rows[(r[1], r[0])] = r
    def add(r):
        if r[5] is None:
            return
        rows[(r[1], r[0])] = r
    for r in keep:
        add([r[ix[c]] if c in ix else None for c in base])
    d0 = us_today()
    start = d0 - dt.timedelta(days=SEASON_KEEP_DAYS)
    if not old.get('rows'):
        a = start
        while a < d0 - dt.timedelta(days=7):
            b = min(a + dt.timedelta(days=13), d0 - dt.timedelta(days=8))
            j, err = call('/calendar/earnings', {'from': a.isoformat(), 'to': b.isoformat()}, k)
            if j is None:
                print('시즌 실적 채우기 일부 실패:', a, b, err)
            for x in (j or {}).get('earningsCalendar') or []:
                add([x.get(c) for c in base[:-1]] + [x.get('symbol') in syms])
            a = b + dt.timedelta(days=1)
            time.sleep(1.2)
    out_rows = sorted((r for r in rows.values() if (r[0] or '') >= start.isoformat()), key=lambda x: (x[0] or '', x[1] or ''))
    jsave(p, head('earnings_season', {'from': start.isoformat(), 'today': d0.isoformat(), 'kept': len(out_rows),
                                      'about': '발표된 실적(epsActual 있는 줄)만 넉 달 누적 — 브리프 실적 탭 이번 시즌 서프라이즈·미스',
                                      'cols': base, 'rows': out_rows}))
    print(f'시즌 실적 누적 {len(out_rows)}건')


def last_hours(hub):
    """회사마다 가장 최근에 실제로 발표한 때(bmo, amc, dmh). 앞날 일정표는 장 전 회사를 amc로 적는 일이 많아(12/30 JPM, GE) 이것과 맞춰 본다."""
    try:
        with open(os.path.join(hub, 'core', 'data', 'earnings_season.json'), encoding='utf-8') as fh:
            c = json.load(fh)
        i = {k: n for n, k in enumerate(c['cols'])}
        return {r[i['symbol']]: r[i['hour']] for r in sorted(c['rows'], key=lambda r: r[i['date']]) if r[i['hour']]}
    except (OSError, ValueError, KeyError):
        return {}


def do_earnings_ahead(hub, k, d1, syms):
    """2주 뒤부터 다음 달 말까지 — 실적 레이더 첫 화면 '실적 발표 달력'(이번 달·다음 달, 12/11 석스님 "2달정도.. 12월 1월")용.
    큰 응답을 피해 14일씩 나눠 받고, TOP100 + 레이더 명부(core/radar/universe.json)만 남긴다. → core/data/earnings_cal_ahead.json"""
    uni = set(syms)
    try:
        uj = json.load(open(os.path.join(hub, 'core', 'radar', 'universe.json'), encoding='utf-8'))
        uni |= {e['ticker'].replace('-', '.') for e in uj.get('entries', [])} | {e['ticker'] for e in uj.get('entries', [])}
    except Exception:  # noqa: BLE001
        pass
    y, m = d1.year, d1.month
    y2, m2 = (y + 1, 1) if m == 12 else (y, m + 1)
    if d1.day > 20:  # 이번 달이 거의 끝났으면 그다음 달 말까지
        y2, m2 = (y2 + 1, 1) if m2 == 12 else (y2, m2 + 1)
    end = (dt.date(y2 + (m2 == 12), (m2 % 12) + 1, 1) - dt.timedelta(days=1))
    cols = ['date', 'symbol', 'hour', 'epsEstimate', 'revenueEstimate', 'quarter', 'year']
    was = last_hours(hub)
    keep, a, calls = [], d1 + dt.timedelta(days=1), 0
    sp, more = set(), []      # S&P 500의 나머지는 날짜만(기술적 분석의 '다음 실적'). 레이더 달력이 읽는 rows와 섞지 않는다
    try:
        sp = {t.replace('-', '.') for t in json.load(open(os.path.join(hub, 'core', 'data', 'index_members.json'), encoding='utf-8'))['sp500']}
    except Exception:  # noqa: BLE001
        pass
    while a <= end:
        b = min(a + dt.timedelta(days=13), end)
        j, err = call('/calendar/earnings', {'from': a.isoformat(), 'to': b.isoformat()}, k)
        calls += 1
        if j is None:
            print('앞날 일정 일부 실패:', a, b, err)
        for r in (j or {}).get('earningsCalendar') or []:
            if r.get('symbol') in uni:
                raw = r.get('hour') or ''
                keep.append([r.get(c) if c != 'hour' else (raw if was.get(r['symbol']) == raw else '') for c in cols] + [raw])
            elif r.get('symbol') in sp and r.get('date'):
                more.append([r['date'], r['symbol']])
        a = b + dt.timedelta(days=1)
        time.sleep(1.2)
    keep.sort(key=lambda x: (x[0] or '', x[1] or ''))
    out = head('earnings_calendar_ahead', {'from': (d1 + dt.timedelta(days=1)).isoformat(), 'to': end.isoformat(), 'calls': calls,
                                           'kept': len(keep), 'hour_codes': {'bmo': '장 전', 'amc': '장 뒤', 'dmh': '장중', '': '미정'},
                                           'about': 'TOP100 + 실적 레이더 명부만. 실적 레이더 첫 화면 발표 달력이 읽음(earnings_cal.json 뒤 기간). hour는 그 회사가 지난번 실제로 발표한 때와 같을 때만 적고, 받은 그대로는 hourRaw(짐작값이 섞임)',
                                           'cols': cols + ['hourRaw'], 'rows': keep, 'more': sorted(more)})
    jsave(os.path.join(hub, 'core', 'data', 'earnings_cal_ahead.json'), out)
    print(f'앞날 실적 일정 {len(keep)}건 저장({out["from"]}~{out["to"]})')


def do_reco(hub, k, syms):
    data, fail = {}, []
    for s in syms:
        j, err = call('/stock/recommendation', {'symbol': s}, k)
        if j is None or not isinstance(j, list):
            fail.append(s)
            if len(fail) >= 10 and not data:
                break
            continue
        rows = sorted(j, key=lambda r: r.get('period') or '', reverse=True)[:4]
        data[s] = [[r.get('period'), r.get('strongBuy'), r.get('buy'), r.get('hold'), r.get('sell'), r.get('strongSell')]
                   for r in rows]
    if not data:
        print('추천 추세 모두 실패 — 오늘 건너뜀')
        return 0
    out = head('recommendation_trend', {'cols': ['period', 'strongBuy', 'buy', 'hold', 'sell', 'strongSell'],
                                        'count': len(data), 'fail': fail, 'data': data})
    jsave(os.path.join(hub, 'core', 'data', 'fh_reco.json'), out)
    print(f'추천 추세 {len(data)}종목(실패 {len(fail)})')
    return 1


def do_insider(hub, k, syms):
    d0 = us_today()
    frm = (d0 - dt.timedelta(days=90)).isoformat()
    data, fail = {}, []
    for s in syms:
        j, err = call('/stock/insider-transactions', {'symbol': s, 'from': frm, 'to': d0.isoformat()}, k)
        if j is None or not isinstance(j, dict):
            fail.append(s)
            if len(fail) >= 10 and not data:
                break
            continue
        rows = j.get('data') or []
        buy = [r for r in rows if r.get('transactionCode') == 'P' and not r.get('isDerivative')]
        sell = [r for r in rows if r.get('transactionCode') == 'S' and not r.get('isDerivative')]
        rows.sort(key=lambda r: (r.get('transactionDate') or '', r.get('filingDate') or ''), reverse=True)
        data[s] = {
            'n': len(rows),
            'buy_n': len(buy), 'buy_sh': sum(abs(r.get('change') or 0) for r in buy),
            'sell_n': len(sell), 'sell_sh': sum(abs(r.get('change') or 0) for r in sell),
            'buy_usd': round(sum(abs(r.get('change') or 0) * (r.get('transactionPrice') or 0) for r in buy)),
            'sell_usd': round(sum(abs(r.get('change') or 0) * (r.get('transactionPrice') or 0) for r in sell)),
            'last_filing': max((r.get('filingDate') or '' for r in rows), default=None) or None,
            'recent': [[r.get('transactionDate'), r.get('name'), r.get('transactionCode'), r.get('change'),
                        r.get('transactionPrice')] for r in rows[:5]],
        }
    if not data:
        print('내부자 거래 모두 실패 — 오늘 건너뜀')
        return 0
    out = head('insider_transactions', {'from': frm, 'to': d0.isoformat(),
                                        'codes': {'P': '장내 매수', 'S': '장내 매도', 'M': '옵션 행사', 'A': '보상 지급',
                                                  'F': '세금 원천징수', 'G': '증여'},
                                        'recent_cols': ['transactionDate', 'name', 'code', 'change', 'price'],
                                        'note2': 'buy·sell은 장내 매수(P)·매도(S)만 — 옵션 행사·보상은 n에만',
                                        'count': len(data), 'fail': fail, 'data': data})
    jsave(os.path.join(hub, 'core', 'data', 'fh_insider.json'), out)
    print(f'내부자 거래 {len(data)}종목(실패 {len(fail)})')
    return 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('what', choices=['earnings', 'reco', 'insider', 'weekly'])
    ap.add_argument('--hub', default='.')
    ap.add_argument('--limit', type=int, default=0, help='시험용: 종목 수 제한')
    a = ap.parse_args()
    k = key()
    if not k:
        print('Finnhub 키 없음 — 건너뜀')
        return 0
    if a.what == 'earnings':
        do_earnings(a.hub, k)
        return 0
    syms = top100()
    if a.limit:
        syms = syms[:a.limit]
    if not syms:
        print('종목 목록 없음 — 건너뜀')
        return 0
    if a.what in ('reco', 'weekly'):
        do_reco(a.hub, k, syms)
    if a.what in ('insider', 'weekly'):
        do_insider(a.hub, k, syms)
    return 0


if __name__ == '__main__':
    sys.exit(main())
