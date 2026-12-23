#!/usr/bin/env python3
"""지난 1년 주가 수익률의 S&P 500 대비 차이(%p) — 실적 레이더 첫 화면 '실적 흐름' 네 칸의 세로축(12/23).

  기업의 1년 수익률 − SPY의 1년 수익률. 분할과 배당을 반영한 종가로 잰다.
  끝 = SPY의 마지막 종가 날짜, 처음 = 그날의 1년 전(그날이 휴장이면 바로 앞 거래일).
  기업의 마지막 종가가 SPY보다 며칠 이르면 SPY도 같은 날까지의 1년으로 잰다.
  상장한 지 1년이 안 됐거나 끝 날짜 종가가 5일 넘게 묵은 기업은 뺀다(다른 값으로 메우지 않는다).
  자료 순서: 서버 공동 시세 풀(core/data/prices.py) → chart/data/t(조정가) → stock/data/px(종가+배당) → 지난판 첫 화면의 같은 값(7일 안)

  python3 core/radar/y1.py            # 회사별 값 보기
"""
import bisect, datetime as D, json, os, re, sys

HUB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
RENAMED = {'PSTG': 'P'}   # 우리 명부는 옛 티커, 시세는 새 티커(core/earnings/collect.py와 같음)


def _chart(hub, t):
    p = os.path.join(hub, 'chart', 'data', 't', f'{RENAMED.get(t, t)}.json')
    if not os.path.exists(p):
        return []
    c = json.load(open(p, encoding='utf-8')).get('chart') or {}
    return [(a, float(b)) for a, b in zip(c.get('t') or [], c.get('c') or []) if b]


def _px(hub, t):
    """분할 반영 종가에 배당락일 배당을 다시 투자해 이어 붙인 지수(조정가와 같은 수익률)."""
    p = os.path.join(hub, 'stock', 'data', 'px', f'{RENAMED.get(t, t)}.json')
    if not os.path.exists(p):
        return []
    d = json.load(open(p, encoding='utf-8'))
    x = D.datetime.strptime(str(d['d0']), '%Y%m%d').date()
    days = [x]
    for g in d['dd']:
        x += D.timedelta(days=g)
        days.append(x)
    dv = {}
    for a, b in d.get('dv') or []:
        dv[str(a)] = dv.get(str(a), 0) + b
    out, k, prev, owe = [], 1.0, None, 0
    for a, c in zip(days, d['c']):
        owe += dv.get(a.strftime('%Y%m%d'), 0)
        if not c:
            continue   # 종가가 빈 날의 배당은 다음 종가에 더한다
        if prev:
            k *= (c + owe) / prev
        prev, owe = c, 0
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


def gap(a, b):
    return (D.date.fromisoformat(b) - D.date.fromisoformat(a)).days


def ret(s, end):
    """end까지 1년 수익률 → (%, 실제 마지막 날). 양 끝 종가가 5일(시작은 10일) 넘게 묵었거나 1년 치가 없으면 None."""
    s = [q for q in s or [] if q[0] <= end]
    if not s or gap(s[-1][0], end) > 5:
        return None
    last = s[-1][0]
    base = year_ago(last)
    i = bisect.bisect_right([q[0] for q in s], base) - 1
    if i < 0 or gap(s[i][0], base) > 10:
        return None
    return (s[-1][1] / s[i][1] - 1) * 100, last


def _prev(hub, asof):
    """지난 화면 값. 기업마다 처음 계산한 날(kept 또는 그때 기준일)을 물려받아 7일이 지나면 버린다."""
    p = os.path.join(hub, 'radar', 'v3', 'index.html')
    try:
        F = json.loads(re.search(r'^const F=(.*);$', open(p, encoding='utf-8').read(), re.M)[1])
        m = F.get('y1') or {}
        kept = m.get('kept') or {}
        out = {}
        for r in F['rows']:
            d = kept.get(r['t']) or m.get('asof')
            if r.get('y1') is not None and d and 0 <= gap(d, asof) <= 7:
                out[r['t']] = (r['y1'], d)
        return out
    except (OSError, ValueError, TypeError, KeyError):
        return {}


def excess(tickers, hub=HUB):
    """→ ({티커: %p}, {'asof', 'spy', 'kept': {지난 값을 쓴 티커: 계산한 날}}). SPY를 못 읽으면 ({}, {})."""
    today = D.date.today()
    since = (today - D.timedelta(days=400)).isoformat()
    P = _pool(hub, list(tickers) + ['SPY'], since)

    def series(t):
        """마지막 날이 가장 새것인 자료부터(같으면 풀 → 차트 → px)."""
        a = []
        for f in (lambda: P.get(t), lambda: _chart(hub, t), lambda: _px(hub, t)):
            try:
                q = f()
            except (OSError, ValueError, KeyError, TypeError) as e:
                print(f'1년 주가: {t} 자료 하나를 못 읽음 {type(e).__name__}', file=sys.stderr)
                continue
            if q:
                a.append(q)
        return sorted(a, key=lambda q: q[-1][0], reverse=True)

    S = next((s for s in series('SPY') if ret(s, s[-1][0])), None)
    if not S:
        return {}, {}
    asof = S[-1][0]
    old, out, kept = _prev(hub, asof), {}, {}
    for t in tickers:
        for s in series(t):
            v = ret(s, asof)
            m = v and ret(S, v[1])   # SPY도 그 기업의 마지막 날까지 같은 1년으로 잰다
            if m:
                out[t] = round(v[0] - m[0], 2) + 0.0
                break
        else:
            if t in old:
                out[t], kept[t] = old[t]
    return out, {'asof': asof, 'spy': round(ret(S, asof)[0], 1), 'kept': kept}


if __name__ == '__main__':
    F = json.loads(re.search(r'^const F=(.*);$', open(os.path.join(HUB, 'radar', 'v3', 'index.html'), encoding='utf-8').read(), re.M)[1])
    T = [r['t'] for r in F['rows']]
    v, m = excess(T)
    print(m, '없음', [t for t in T if t not in v])
    print(' '.join(f'{t}{v[t]:+.1f}' for t in T if t in v))
