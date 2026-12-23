#!/usr/bin/env python3
"""지난 1년 주가 수익률의 S&P 500 대비 차이(%p) — 실적 레이더 첫 화면 '실적 흐름' 네 칸의 세로축(12/23).

  기업의 1년 수익률 − SPY의 1년 수익률. 분할과 배당을 반영한 종가로 잰다.
  끝 = SPY의 마지막 종가 날짜, 처음 = 그날의 1년 전(그날이 휴장이면 바로 앞 거래일).
  상장한 지 1년이 안 됐거나 끝 날짜 종가가 5일 넘게 묵은 기업은 뺀다(다른 값으로 메우지 않는다).
  자료 순서: 서버 공동 시세 풀(core/data/prices.py) → chart/data/t(조정가) → stock/data/px(종가+배당) → 지난판 첫 화면의 같은 값(7일 안)

  python3 core/radar/y1.py            # 회사별 값 보기
"""
import bisect, datetime as D, json, os, re, sys

HUB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
RENAMED = {'PSTG': 'P'}   # 우리 명부는 옛 티커, 시세는 새 티커(core/earnings/collect.py와 같음)


def _chart(hub, t):
    p = os.path.join(hub, 'chart', 'data', 't', f'{t}.json')
    if not os.path.exists(p):
        return []
    c = json.load(open(p, encoding='utf-8')).get('chart') or {}
    return [(a, float(b)) for a, b in zip(c.get('t') or [], c.get('c') or []) if b]


def _px(hub, t):
    """종가에 배당을 더해 이어 붙인 지수(조정가와 같은 수익률)."""
    p = os.path.join(hub, 'stock', 'data', 'px', f'{t}.json')
    if not os.path.exists(p):
        return []
    d = json.load(open(p, encoding='utf-8'))
    x = D.datetime.strptime(str(d['d0']), '%Y%m%d').date()
    days = [x]
    for g in d['dd']:
        x += D.timedelta(days=g)
        days.append(x)
    dv = {str(a): b for a, b in d.get('dv') or []}
    out, k, prev = [], 1.0, None
    for a, c in zip(days, d['c']):
        if not c:
            continue
        if prev:
            k *= (c + dv.get(a.strftime('%Y%m%d'), 0)) / prev
        prev = c
        out.append((a.isoformat(), k))
    return out


def _pool(hub, ts, since):
    """서버에서만. 풀에 없는 종목은 prices.py가 바로 받아 온다."""
    sys.path.insert(0, os.path.join(hub, 'core', 'data'))
    try:
        import prices
        if not prices.pool_dir():
            return {}
        r = prices.get_daily(sorted({RENAMED.get(t, t) for t in ts}), since=since, app='radar')
        return {t: [(b['date'], float(b['adjclose'])) for b in (r.get(RENAMED.get(t, t)) or []) if b.get('adjclose')] for t in ts}
    except Exception as e:  # noqa: BLE001 — 풀이 막혀도 화면은 만든다
        print(f'1년 주가: 시세 풀을 못 읽음 {type(e).__name__} {e}', file=sys.stderr)
        return {}


def year_ago(day):
    d = D.date.fromisoformat(day)
    try:
        return d.replace(year=d.year - 1).isoformat()
    except ValueError:   # 2월 29일
        return d.replace(year=d.year - 1, day=28).isoformat()


def ret(s, asof):
    """asof까지 1년 수익률(%). 1년 치가 없거나 묵었으면 None."""
    s = [q for q in s or [] if q[0] <= asof]
    base = year_ago(asof)
    if not s or s[0][0] > base or (D.date.fromisoformat(asof) - D.date.fromisoformat(s[-1][0])).days > 5:
        return None
    i = bisect.bisect_right([q[0] for q in s], base) - 1
    return (s[-1][1] / s[i][1] - 1) * 100


def _prev(hub, asof):
    p = os.path.join(hub, 'radar', 'v3', 'index.html')
    try:
        F = json.loads(re.search(r'^const F=(.*);$', open(p, encoding='utf-8').read(), re.M)[1])
        a = (F.get('y1') or {}).get('asof')
        if a and 0 <= (D.date.fromisoformat(asof) - D.date.fromisoformat(a)).days <= 7:
            return {r['t']: r['y1'] for r in F['rows'] if r.get('y1') is not None}
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return {}


def excess(tickers, hub=HUB):
    """→ ({티커: %p}, {'asof', 'spy'}). SPY를 못 읽으면 ({}, {})."""
    since = (D.date.today() - D.timedelta(days=400)).isoformat()
    P = _pool(hub, list(tickers) + ['SPY'], since)
    S = max([P.get('SPY') or [], _chart(hub, 'SPY'), _px(hub, 'SPY')], key=lambda s: s[-1][0] if s else '')
    if not S:
        return {}, {}
    asof = S[-1][0]
    spy = ret(S, asof)
    if spy is None:
        return {}, {}
    old, out = _prev(hub, asof), {}
    for t in tickers:
        for s in (lambda: P.get(t), lambda: _chart(hub, t), lambda: _px(hub, t)):
            v = ret(s(), asof)
            if v is not None:
                out[t] = round(v - spy, 1) + 0.0
                break
        else:
            if t in old:
                out[t] = old[t]
    return out, {'asof': asof, 'spy': round(spy, 1)}


if __name__ == '__main__':
    F = json.loads(re.search(r'^const F=(.*);$', open(os.path.join(HUB, 'radar', 'v3', 'index.html'), encoding='utf-8').read(), re.M)[1])
    T = [r['t'] for r in F['rows']]
    v, m = excess(T)
    print(m, '없음', [t for t in T if t not in v])
    print(' '.join(f'{t}{v[t]:+}' for t in T if t in v))
