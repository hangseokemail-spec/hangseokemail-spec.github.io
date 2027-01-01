"""계좌가 흔들리는 몫을 종목마다 나눈다. 사고팔 까닭이 아니라 비중의 크기를 정할 때 보는 값이다. AI를 부르지 않는다.
비중이 같아도 크게 움직이고 나머지와 함께 움직이는 종목이 계좌를 더 흔든다.
  몫 = 비중 × 공분산(종목, 계좌) ÷ 분산(계좌). 모두 더하면 100%이고, 나머지와 거꾸로 움직이는 종목은 0보다 작을 수 있다.
널리 쓰는 오일러 나누기다. 생각은 HKUDS/Vibe-Trading(MIT)의 risk_xray에서 얻었고 코드는 새로 썼다. 과거로 견준 결과는 risk_share.md.
"""
DAYS, LEAST, COVER = 252, 60, 0.7      # 지난 1년. 60일이 안 되는 새 종목은 빼고, 잰 종목이 비중의 70%가 안 되면 셈하지 않는다


def share(bars, w):
    """bars {티커: {날짜: {'a': 배당까지 넣은 종가}}}, w {티커: 비중(합은 아무 값)} → 표. 못 재면 까닭만."""
    w = {t: float(x) for t, x in w.items() if x and x > 0}
    px = {t: {d: b['a'] for d, b in (bars.get(t) or {}).items() if b.get('a')} for t in w}
    last = max((max(s) for s in px.values() if s), default='')
    # 새로 상장했거나 시세가 끊긴 종목 하나가 나머지의 기간까지 줄이지 않게 먼저 뺀다
    ok = [t for t in w if len(px[t]) > LEAST and max(px[t]) == last]
    short = sorted(set(w) - set(ok))
    if len(ok) < 2 or sum(w[t] for t in ok) < COVER * sum(w.values()):
        return {'reason': '시세가 모자라 셈하지 않음', 'short': short}
    days = sorted(set.intersection(*(set(px[t]) for t in ok)))[-DAYS - 1:]
    n = len(days) - 1
    if n < LEAST:
        return {'reason': '함께 거래된 날이 모자라 셈하지 않음', 'short': short}
    tot = sum(w[t] for t in ok)
    w = {t: w[t] / tot for t in ok}
    r = {t: [px[t][b] / px[t][a] - 1 for a, b in zip(days, days[1:])] for t in ok}
    r = {t: [x - sum(v) / n for x in v] for t, v in r.items()}
    mine = [sum(w[t] * r[t][i] for t in ok) for i in range(n)]
    dot = lambda a, b: sum(x * y for x, y in zip(a, b)) / (n - 1)      # noqa: E731
    var = dot(mine, mine)
    if var <= 0:
        return {'reason': '값이 움직이지 않아 셈하지 않음', 'short': short}
    rows = [{'t': t, 'weight': round(w[t] * 100, 1), 'risk': round(w[t] * dot(r[t], mine) / var * 100, 1)} for t in ok]
    sd = {t: dot(r[t], r[t]) ** .5 for t in ok}
    pairs = [(dot(r[a], r[b]) / sd[a] / sd[b], a, b) for i, a in enumerate(ok) for b in ok[i + 1:] if sd[a] and sd[b]]
    top = max(pairs, default=None)
    return {'asof': last, 'days': n, 'vol_year': round((var * 252) ** .5 * 100, 1), 'rows': sorted(rows, key=lambda x: -x['risk']),
            'closest': top and {'pair': [top[1], top[2]], 'corr': round(top[0], 2)}, 'short': short}


def of(bars, rows):
    """acct.gap의 rows → 지금 담긴 주식끼리(now)와 추천(rec)의 흔들림 몫. 현금은 흔들리지 않으니 뺀다."""
    from acct import CASH
    pick = lambda k: {x['t']: x.get(k) for x in rows if x['t'] != CASH and x.get(k)}      # noqa: E731
    return {name: share(bars, w) for name, k in (('now', 'part'), ('rec', 'rec')) if (w := pick(k))}
