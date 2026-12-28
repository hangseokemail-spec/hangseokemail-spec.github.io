#!/usr/bin/env python3
"""야후 추정치(yf_est.py)가 막히거나 비는 날 쓰는 다음 길. yf_est.py가 부르고, 앱은 부르지 않는다(12/28 석스님 "금융쪽은 어떤것도 포기하지마").

  python3 core/data/est_backup.py probe --out core/ops/probe_est_backup.json   # 서버에서 두 길이 지금 되는지(건수만)
  python3 core/data/est_backup.py selftest

1. Alpha Vantage EARNINGS_ESTIMATES (ALPHAVANTAGE_KEY). 칸이 야후와 같다(평균·낮음·높음·7·30·60·90일 전·상향·하향 건수·매출).
   12/28에 IBM 네 기간을 야후 것과 맞대니 소수 넷째 자리까지 같았다. 무료 하루 한도가 작아 한 번에 AV_MAX종목까지만.
2. Finviz Elite 내보내기 (FINVIZ_AUTH). 한 번에 여러 종목이지만 앞날 PER·내년 증가율·목표가뿐이라 파생 칸(derived)만 채운다.
   추정 추세·수정 건수는 없으므로 비워 둔다(지어내지 않음).

행마다 src('av'·'finviz')를 적는다. 키 값은 어디에도 적지 않는다.
두 곳 모두 개인 이용 조건이라, 받은 숫자는 공개 파일에 넣지 않고 서버 data/est_backup.json에만 둔다. 읽기는 private()(yf_est.load_all과 자산 쪽 규칙이 씀).
"""
import argparse
import csv
import datetime as dt
import io
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

AV_MAX = 8        # 무료 하루 25회 가운데 두 회차(yf-est·yf-est-sp500) 16회. 나머지는 실적 콜 녹취(core/earnings/collect.py) 몫
AV_GAP = 13
FV_BATCH = 100
RENAMED = {'PSTG': 'P'}
AV_TREND = {'current': 'eps_estimate_average', '7daysAgo': 'eps_estimate_average_7_days_ago', '30daysAgo': 'eps_estimate_average_30_days_ago',
            '60daysAgo': 'eps_estimate_average_60_days_ago', '90daysAgo': 'eps_estimate_average_90_days_ago'}
AV_REV = {'upLast7days': 'eps_estimate_revision_up_trailing_7_days', 'upLast30days': 'eps_estimate_revision_up_trailing_30_days',
          'downLast7days': 'eps_estimate_revision_down_trailing_7_days', 'downLast30days': 'eps_estimate_revision_down_trailing_30_days'}


def f(v):
    try:
        return round(float(str(v).replace('%', '').replace(',', '')), 4)
    except (TypeError, ValueError):
        return None


def store():
    """서버의 비공개 자리. 서버가 아니면 None(허브 폴더에 떨어뜨리지 않는다)"""
    d = os.environ.get('SEOKS_DATA_DIR') or (os.environ.get('RUNNER_ROOT') and os.path.join(os.environ['RUNNER_ROOT'], 'data')) or '/srv/seoks/data'
    return os.path.join(d, 'est_backup.json') if os.path.isdir(d) else None


def private(today, days=5):
    """→ {티커: 행} 받은 지 days일 안의 것만. 없거나 못 읽으면 {}"""
    p = store()
    try:
        with open(p, encoding='utf-8') as fp:
            d = json.load(fp).get('data') or {}
        lim = (dt.date.fromisoformat(today) - dt.timedelta(days=days)).isoformat()
        return {t: r for t, r in d.items() if lim <= str(r.get('got') or '') <= today}
    except (OSError, ValueError, TypeError, AttributeError):
        return {}


def keep(rows, today):
    """새로 받은 행을 덧붙여 둔다 → 둔 수"""
    p = store()
    if not p or not rows:
        return 0
    d = {**private(today), **rows}
    with open(p + '.tmp', 'w', encoding='utf-8') as fp:
        json.dump({'about': '야후가 빈 날의 예비 추정치(core/data/est_backup.py). 공개 금지', 'data': d}, fp, ensure_ascii=False)
    os.replace(p + '.tmp', p)
    return len(rows)


def us(t):
    """해외 상장(.KS·.TW)은 두 길 모두에 없다. BRK.B 같은 한 글자 꼬리는 미국 주식"""
    return '.' not in t or len(t.split('.')[-1]) == 1


def env(*names):
    for n in names:
        v = (os.environ.get(n) or '').strip()
        if v:
            return v
    return ''


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'seoks-pool/1'})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read().decode('utf-8', 'replace')


def av_row(d):
    """AV 응답 → 야후와 같은 모양의 행. 연도·분기마다 끝나는 날이 가장 늦은 둘이 (+1, 0)이다."""
    out = {'eps_trend': {}, 'eps_revisions': {}, 'earnings_estimate': {}, 'revenue_estimate': {}, 'price_targets': {}}
    for word, names in (('year', ('+1y', '0y')), ('quarter', ('+1q', '0q'))):
        rows = sorted((e for e in d.get('estimates') or [] if word in str(e.get('horizon')) and e.get('date')), key=lambda e: e['date'], reverse=True)[:2]
        if len(rows) < 2:      # 하나뿐이면 어느 기간인지 알 수 없다
            continue
        for p, e in zip(names, rows):
            avg = f(e.get('eps_estimate_average'))
            if avg is None:
                continue
            out['eps_trend'][p] = {k: f(e.get(c)) for k, c in AV_TREND.items()}
            rv = {k: f(e.get(c)) for k, c in AV_REV.items()}
            if rv['upLast30days'] is not None or rv['downLast30days'] is not None:      # 한쪽만 비면 그쪽은 0건
                rv = {k: v or 0.0 for k, v in rv.items()}
            out['eps_revisions'][p] = rv
            out['earnings_estimate'][p] = {'numberOfAnalysts': f(e.get('eps_estimate_analyst_count')), 'avg': avg,
                                           'low': f(e.get('eps_estimate_low')), 'high': f(e.get('eps_estimate_high'))}
            if f(e.get('revenue_estimate_average')) is not None:
                out['revenue_estimate'][p] = {'numberOfAnalysts': f(e.get('revenue_estimate_analyst_count')), 'avg': f(e['revenue_estimate_average']),
                                              'low': f(e.get('revenue_estimate_low')), 'high': f(e.get('revenue_estimate_high'))}
    a, b = (out['earnings_estimate'].get(p) for p in ('0y', '+1y'))
    if a and b:
        b['yearAgoEps'] = a['avg']
        if a['avg'] > 0:
            b['growth'] = round(b['avg'] / a['avg'] - 1, 4)
    out['src'] = 'av'
    return out if b else None


def av(syms, fetch=get, gap=AV_GAP, cap=AV_MAX):
    """→ ({티커: 행}, 멈춘 까닭)."""
    k, out = env('ALPHAVANTAGE_KEY'), {}
    if not k:
        return out, '키 없음'
    for i, t in enumerate([t for t in syms if us(t)][:cap]):
        if i:
            time.sleep(gap)
        q = urllib.parse.urlencode({'function': 'EARNINGS_ESTIMATES', 'symbol': RENAMED.get(t, t).replace('.', '-'), 'apikey': k})
        try:
            d = json.loads(fetch('https://www.alphavantage.co/query?' + q))
        except (OSError, ValueError) as e:
            return out, type(e).__name__
        if isinstance(d, dict) and (d.get('Note') or d.get('Information')):
            return out, '하루 한도'
        r = av_row(d) if isinstance(d, dict) else None
        if r:
            out[t] = r
    return out, None


def fv_rows(text):
    """내보내기 CSV → {티커: 파생 칸}. 칸은 차례가 아니라 이름으로 찾는다."""
    out = {}
    rd = csv.DictReader(io.StringIO(text))
    col = {(c or '').strip().lower(): c for c in rd.fieldnames or []}
    if 'ticker' not in col or 'forward p/e' not in col:
        return None
    for r in rd:
        d = {}
        for k, name in (('fpe', 'forward p/e'), ('egt', 'eps growth next year'), ('tgt', 'target price')):
            v = f(r.get(col.get(name)))
            if v is not None and (k == 'egt' or v > 0):
                d[k] = round(v, 2)
        if d:
            out[(r[col['ticker']] or '').strip()] = d
    return out


def finviz(syms, fetch=get, gap=3):
    """→ ({티커: 파생 칸}, 멈춘 까닭)."""
    k, out = env('FINVIZ_AUTH', 'FINVIZ_API_KEY', 'FINVIZ_KEY'), {}
    if not k:
        return out, '키 없음'
    k = k.split('auth=')[-1]
    ask = {RENAMED.get(t, t).replace('.', '-'): t for t in syms if us(t)}
    names = sorted(ask)
    for i in range(0, len(names), FV_BATCH):
        if i:
            time.sleep(gap)
        q = urllib.parse.urlencode({'v': 152, 't': ','.join(names[i:i + FV_BATCH]), 'c': '1,8,18,69', 'auth': k})
        try:
            got = fv_rows(fetch('https://elite.finviz.com/export.ashx?' + q))
        except urllib.error.HTTPError as e:
            return out, f'HTTP {e.code}'
        except (OSError, ValueError) as e:
            return out, type(e).__name__
        if got is None:
            return out, '표가 아님'
        out.update({ask[t]: d for t, d in got.items() if t in ask})
    return out, None


def probe(out):
    a, ae = av(['MSFT'], cap=1)
    b, be = finviz(['MSFT', 'NVDA', 'BRK.B', 'FOX'])
    rec = {'what': '추정치 다음 길 시험', 'av': {'n': len(a), 'err': ae, 'periods': sorted((a.get('MSFT') or {}).get('earnings_estimate') or {})},
           'finviz': {'n': len(b), 'err': be, 'cols': {t: sorted(d) for t, d in b.items()}}}
    json.dump(rec, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(rec, ensure_ascii=False))
    return 0


def selftest():
    def e(day, hz, avg, up=None, down=None, rev='100'):
        return {'date': day, 'horizon': hz, 'eps_estimate_average': avg, 'eps_estimate_average_30_days_ago': '1.0', 'eps_estimate_analyst_count': '9.0',
                'eps_estimate_revision_up_trailing_30_days': up, 'eps_estimate_revision_down_trailing_30_days': down, 'revenue_estimate_average': rev}
    d = {'estimates': [e('2027-12-31', 'fiscal year', '13.2588', '17', '5'), e('2026-12-31', 'fiscal year', '12.4116'),
                       e('2027-03-31', 'fiscal quarter', '2.1'), e('2026-12-31', 'fiscal quarter', '4.6', '7'), e('2026-09-30', 'fiscal quarter', '2.8')]}
    r = av_row(d)
    assert r['earnings_estimate']['+1y']['growth'] == 0.0683 and r['earnings_estimate']['0q']['avg'] == 4.6 and r['earnings_estimate']['+1q']['avg'] == 2.1
    assert r['eps_revisions']['0q']['downLast30days'] == 0.0 and r['eps_revisions']['0y']['upLast30days'] is None
    assert av_row({'estimates': d['estimates'][:1]}) is None and av_row({}) is None
    old = {k: os.environ.pop(k, None) for k in ('ALPHAVANTAGE_KEY', 'FINVIZ_AUTH', 'FINVIZ_API_KEY', 'FINVIZ_KEY')}
    try:
        assert av(['A']) == ({}, '키 없음') and finviz(['A']) == ({}, '키 없음')
        os.environ['ALPHAVANTAGE_KEY'] = os.environ['FINVIZ_AUTH'] = 'zz'
        n = []
        got, why = av(['A', 'B', 'C'], lambda u: n.append(u) or json.dumps(d if len(n) < 2 else {'Information': 'limit'}), 0)
        assert list(got) == ['A'] and why == '하루 한도' and len(n) == 2
        text = 'Ticker,Forward P/E,EPS Growth Next Year,Target Price\nBRK-B,21.5,-3.10%,500.00\nLOSS,-,12.00%,\n'
        got, why = finviz(['BRK.B', 'LOSS', '2317.TW'], lambda u: text)
        assert got == {'BRK.B': {'fpe': 21.5, 'egt': -3.1, 'tgt': 500.0}, 'LOSS': {'egt': 12.0}} and why is None, got
        assert finviz(['A'], lambda u: '<html>login</html>') == ({}, '표가 아님')
    finally:
        for k, v in old.items():
            os.environ.pop(k, None)
            if v is not None:
                os.environ[k] = v
    print('est_backup selftest 통과')
    return 0


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('what', choices=['probe', 'selftest'])
    ap.add_argument('--out', default='core/ops/probe_est_backup.json')
    a = ap.parse_args()
    sys.exit(selftest() if a.what == 'selftest' else probe(a.out))
