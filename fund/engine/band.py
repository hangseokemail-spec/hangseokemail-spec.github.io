"""PER·PBR·PSR 밴드 차트 자료: band/<티커>.json (fund.band/1). 석스 콜도 이 파일과 band.js를 함께 쓴다.
띠는 달마다 그날까지 공시된 최근 4분기 실적(PBR은 마지막 분기 자기자본)으로만 만든다. 증권사 추정치는 지금 값만 있어 과거를 채우지 않는다."""
import datetime as dt, json, math, os
import pool
from panel import ttm

FILES = ('yf_est_sp500.json', 'yf_est.json')   # 뒤엣것이 앞선다


def estimates(today):
    """{티커: (다음 회계연도 EPS 평균, 증권사 수, 받은 날)}. 열흘 넘게 묵었으면 쓰지 않는다. 화면 표시에만 쓰고 점수와 판정에는 넣지 않는다."""
    o = {}
    for f in FILES:
        try: j = json.load(open(f'{pool.HUB}/core/data/{f}'))
        except (OSError, ValueError): continue
        for t, x in j.get('data', {}).items():
            e = (x.get('earnings_estimate') or {}).get('+1y') or {}; g = x.get('got') or (j.get('at') or '')[:10]
            if e.get('avg') and g and (dt.date.fromisoformat(today) - dt.date.fromisoformat(g)).days <= 10: o[t.replace('.', '-')] = (e['avg'], int(e.get('numberOfAnalysts') or 0), g)
    return o


def levels(V):
    """배수 띠 네댓 개: 과거 값의 5~95% 자리를 고르게 나눈 깔끔한 숫자."""
    V = sorted(V); a, b = V[int(len(V) * .05)], V[min(len(V) - 1, int(len(V) * .95))]; s = max((b - a) / 4, b * .06); m = 10 ** math.floor(math.log10(s)); st = min((k * m for k in (1, 2, 2.5, 5, 10)), key=lambda k: abs(math.log(k / s)))
    k0 = max(1, math.ceil(a / st - .5)); L = [round(k * st, 6) for k in range(k0, math.floor(b / st + .5) + 1)]
    while len(L) > 6: L = L[::2]
    return L or [round(b, 2)]


def pack(o, est, old=None):
    """analyze 결과 하나 → 저장할 모양. 견줄 기록이 1년도 안 되면 None"""
    H = o.get('_H') or []
    if len(H) < 12: return None
    p = pool.px(o['t']); C = dict(zip(p['d'], p['c'])); H = H[-121:]
    j = dict(schema='fund.band/1', t=o['t'], n=o['name'], asof=H[-1]['d'], basis='최근 4분기 실적, 그날까지 공시된 것만', d=[h['d'] for h in H], px=[round(C[h['d']], 2) for h in H])
    for k in ('pe', 'pb', 'ps'):
        X = [h[k] if h[k] is not None and h[k] < dict(pe=300, pb=100, ps=300)[k] else None for h in H]; V = [x for x in X if x is not None]; w = o['own'][k]
        if len(V) >= 12: j[k] = dict(x=[x and float(f'{x:.5g}') for x in X], at=levels(V), now=w.get('now') and round(w['now'], 2), med=w.get('med') and round(w['med'], 2), pct=w.get('pct') if w.get('pct') is None else round(w['pct'], 3))
    e = est.get(o['t']); h = dict((old or {}).get('fwd_log') or [])
    if e and e[0] > 0 and o['price'] / e[0] < 300:
        j['fwd'] = dict(pe=round(o['price'] / e[0], 2), eps=round(e[0], 4), n=e[1], asof=e[2], basis='증권사 평균, 다음 회계연도'); h[e[2][:7]] = round(e[0], 4)
    else: j['fwd'] = None
    j['fwd_log'] = sorted(h.items())   # 달마다 하나씩 쌓는다. 쌓인 만큼만 나중에 그린다
    return j
