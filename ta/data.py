"""시세 읽기. 순서: 공동 시세 풀(core/data/prices.py — 서버) → 허브에 매일 올라오는 최근 320일 일봉(chart/data/t).
원천을 직접 부르지 않는다. 풀에 없는 종목은 prices.get_daily가 스스로 받아 준다."""
import datetime as dt
import json
import os
import re
import sys

HUB = os.environ.get('RUNNER_HUB') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
import prices  # noqa: E402

KEEP = None                                      # build가 {}로 켠다: 읽은 일봉의 끝부분을 남겨, 뒤따르는 기록 둘이 시세 풀을 다시 읽지 않게 한다
POOL_ONLY = False                                # build가 켠다: 서버 밖에서 수백 종목을 하나씩 받으러 나가지 않는다


def _num(r):
    return all(r.get(k) for k in ('open', 'high', 'low', 'close'))


def _from_pool(t, asof):
    res = prices.get_daily([t], app='ta')
    b = res.get(t)
    if not b:
        return None
    rows = [r for r in b if _num(r) and (not asof or r['date'] <= asof)]
    if not rows:
        return None
    # 배당까지 반영한 조정 비율. 마지막 봉을 1로 맞춰 화면 가격이 실제 체결가와 같게 한다.
    f = [(r.get('adjclose') or r['close']) / r['close'] for r in rows]
    k = 1 / f[-1]
    if asof:                                     # 기준일 뒤의 분할은 그때 알 수 없었다: 당시 체결가로 되돌린다
        for r in b:
            if r['date'] > rows[-1]['date'] and r.get('split'):
                k *= r['split']
    g = [x * k for x in f]
    expected = rows[-1]['date'] if asof else b.expected
    return dict(date=[r['date'] for r in rows], **{n: [r[n] * x for r, x in zip(rows, g)] for n in ('open', 'high', 'low', 'close')},
                volume=[r.get('volume') or 0 for r in rows], src='pool:us_daily' if b.src == 'pool' else 'prices.direct',
                stale=bool(b.stale) and not asof, expected=expected)


def _from_hub(t, asof):
    p = os.path.join(HUB, 'chart', 'data', 't', t + '.json')
    if not os.path.exists(p):
        return None
    c = json.load(open(p, encoding='utf-8'))['chart']
    n = [i for i, d in enumerate(c['t']) if (not asof or d <= asof) and all(c[k][i] for k in 'ohlc')]
    if not n:
        return None
    e = prices.expected_date(t).isoformat()
    return dict(date=[c['t'][i] for i in n], open=[c['o'][i] for i in n], high=[c['h'][i] for i in n], low=[c['l'][i] for i in n],
                close=[c['c'][i] for i in n], volume=[c['v'][i] or 0 for i in n], src='hub:chart/data/t',
                stale=not asof and c['t'][n[-1]] < e, expected=e)


def norm(t):
    t = re.sub(r'\s+', '', str(t)).upper().lstrip('$')
    if re.fullmatch(r'\d{6}', t):
        t += '.KS'
    return re.sub(r'^([A-Z]+)[./]([A-Z])$', r'\1-\2', t)


def valid(t):
    return bool(re.fullmatch(r'\^?[A-Z0-9][A-Z0-9.\-=]{0,11}', t))


def bars(t, asof=None):
    b = _bars(t, asof)
    if KEEP is not None and b and not asof:
        KEEP[t] = dict({k: b[k][-900:] for k in ('date', 'open', 'high', 'low', 'close', 'volume')}, n=len(b['close']), top=max(b['close']))
    return b


def _bars(t, asof=None):
    if not prices.pool_dir():                    # 서버 밖(클라우드 대화): 허브에 올라온 일봉이 먼저, 없는 종목만 받는다
        return _from_hub(t, asof) or (None if POOL_ONLY else _from_pool(t, asof))
    b = _from_pool(t, asof)
    h = _from_hub(t, asof) if (b is None or b['stale']) else None
    b = h if h and (b is None or h['date'][-1] > b['date'][-1]) else b
    return _mend(t, b, asof) if b else b


def _mend(t, b, asof):
    """가운데 거래일이 빠지면 '전날'이 이틀 전 값이 된다(12/24, 362종목에서 12/22가 빠짐). 허브 일봉으로 메우고, 못 메운 날은 gaps에 남겨 답에 밝힌다."""
    mk = prices.market_of(t)
    gaps = prices.lost_days(b['date'], mk)
    h = _from_hub(t, asof) if gaps and not b['src'].startswith('hub') else None
    for d in list(gaps) if h else []:
        i, j = next(i for i, x in enumerate(b['date']) if x > d), h['date'].index(d) if d in h['date'] else -1
        if i < 1 or j < 1 or b['date'][i - 1] != h['date'][j - 1]:
            continue
        k = b['close'][i - 1] / h['close'][j - 1]          # 배당 조정이 다른 두 원천을 바로 앞날 종가로 맞춘다
        for c in ('open', 'high', 'low', 'close'):
            b[c].insert(i, h[c][j] * k)
        b['volume'].insert(i, h['volume'][j])
        b['date'].insert(i, d)
        gaps.remove(d)
    b['gaps'] = gaps
    return b


_names = None


def names():
    """{티커: 한글 이름 또는 영문 이름}"""
    global _names
    if _names is None:
        _names = {}
        try:
            d = json.load(open(os.path.join(HUB, 'core', 'data', 'companies', 'us_profile.json'), encoding='utf-8'))
            for r in d.get('rows', []):
                _names[r[0]] = (r[2] or r[1], r[1])
        except (OSError, ValueError, IndexError):
            pass
        # 한글 이름이 빈 회사는 펀더멘털 저울이 쓰는 이름으로 채운다. 두 앱에서 이름이 같아야 한다.
        for p, key in ((('fund', 'engine', 'names.json'), 'name'), (('ta', 'names.json'), None)):
            try:
                with open(os.path.join(HUB, *p), encoding='utf-8') as f:
                    d = json.load(f)
            except (OSError, ValueError):
                continue
            for t, ko in (d.get(key, {}) if key else d).items():
                now, en = _names.get(t, ('', ''))
                if not re.search('[가-힣]', now):
                    _names[t] = (ko, en)
    return _names


def next_sessions(day, n):
    """day 뒤 n번째 미국 거래일."""
    d = dt.date.fromisoformat(day)
    while n > 0:
        d += dt.timedelta(days=1)
        n -= prices.us_open(d)
    return d.isoformat()


def live(t):
    """장중이면 지금 가격, 아니면 None."""
    if not prices.pool_dir() or not prices.us_market_open() or prices.market_of(t) != 'us':
        return None
    q = prices.get_quote([t], app='ta').get(t)
    return q if q and q.get('price') and not q.get('stale') else None
