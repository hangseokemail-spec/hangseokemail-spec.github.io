"""계좌가 흔들리는 몫을 종목마다 나눈다. 사고팔 까닭이 아니라 비중의 크기를 정할 때 보는 값이다. AI를 부르지 않는다.
비중이 같아도 크게 움직이고 나머지와 함께 움직이는 종목이 계좌를 더 흔든다.
  몫 = 비중 × 공분산(종목, 계좌) ÷ 분산(계좌). 모두 더하면 100%이고, 나머지와 거꾸로 움직이는 종목은 0보다 작을 수 있다.
널리 쓰는 오일러 나누기다. 생각은 HKUDS/Vibe-Trading(MIT)의 risk_xray에서 얻었고 코드는 새로 썼다. 과거로 견준 결과는 risk_share.md.
"""
import math

DAYS, LEAST, COVER = 252, 60, 0.7      # 길어야 지난 1년. 60일이 안 되는 새 종목은 빼고, 잰 종목이 비중의 70%가 안 되면 셈하지 않는다


def _ok(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and x > 0


def prices(bars, ticks, expect):
    """쓸 수 있는 종목만 {티커: {날짜: 종가}}. expect(티커) = 이미 끝났어야 할 마지막 거래일. 그 뒤의 값은 버리고, 그날 값이 없거나 이상한 값이 섞인 종목은 뺀다."""
    out = {}
    for t in ticks:
        end, s = expect(t), {d: b.get('a') for d, b in (bars.get(t) or {}).items()}
        s = {d: x for d, x in s.items() if d <= end}
        if len(s) > LEAST and end in s and all(_ok(x) for x in s.values()):
            out[t] = s
    return out


def returns(px, step):
    """{티커: [하루 수익률]}과 날짜들. step(티커, 날) = 그 종목 시장의 다음 거래일. 하나라도 빠진 날을 건너뛴 수익률은 여러 날치라 버린다."""
    if not px:
        return {}, []
    whole = sorted(set().union(*px.values()))
    both = [(a, b) for a, b in zip(whole, whole[1:]) if all(a in s and b in s and step(t, a) == b for t, s in px.items())][-DAYS:]
    return {t: [s[b] / s[a] - 1 for a, b in both] for t, s in px.items()}, both


def share(r, both, w):
    """r, both = returns(...), w {티커: 비중} → 표. 못 재면 까닭만. weight는 잰 종목끼리 100으로 맞춘 비중(risk와 견주는 값), real은 받은 비중 그대로."""
    if not w or any(not _ok(x) for x in w.values()):
        return {'reason': '비중이 이상해 셈하지 않음'}
    whole, ok, n = sum(w.values()), [t for t in w if t in r], len(both)
    tot = sum(w[t] for t in ok)
    short = [{'t': t, 'real': round(w[t], 1)} for t in sorted(w) if t not in r]
    base = {'measured': round(tot / whole * 100, 1), 'short': short}
    if len(ok) < 2 or tot < COVER * whole:
        return {**base, 'reason': '시세가 모자라 셈하지 않음'}
    if n < LEAST:
        return {**base, 'reason': '함께 거래된 날이 모자라 셈하지 않음'}
    v = {t: w[t] / tot for t in ok}
    x = {t: [y - sum(r[t]) / n for y in r[t]] for t in ok}
    mine = [sum(v[t] * x[t][i] for t in ok) for i in range(n)]
    dot = lambda a, b: sum(p * q for p, q in zip(a, b)) / (n - 1)      # noqa: E731
    var, own = dot(mine, mine), {t: dot(x[t], x[t]) for t in ok}
    if var <= 1e-6 * sum(v[t] ** 2 * own[t] for t in ok) or var <= 1e-12:      # 서로 지워 0에 가까우면 나눈 몫이 터무니없이 커진다
        return {**base, 'reason': '계좌가 거의 움직이지 않아 셈하지 않음'}
    rows = [{'t': t, 'real': round(w[t], 1), 'weight': round(v[t] * 100, 1), 'risk': round(v[t] * dot(x[t], mine) / var * 100, 1)} for t in ok]
    move = [t for t in ok if own[t] > 1e-12]
    top = max(((dot(x[a], x[b]) / (own[a] * own[b]) ** .5, a, b) for i, a in enumerate(move) for b in move[i + 1:]), default=None)
    return {**base, 'from': both[0][0], 'to': both[-1][1], 'days': n, 'stock_vol_year': round((var * 252) ** .5 * 100, 1), 'rows': sorted(rows, key=lambda y: -y['risk']),
            'closest': {'pair': [top[1], top[2]], 'corr': round(top[0], 2)} if top and top[0] > 0 else None}


def of(bars, rows, expect, step, cash):
    """acct.gap의 rows → 지금 담긴 주식끼리(now)와 추천(rec). 두 쪽을 같은 날들로 재서 견줄 수 있게 한다. 현금(cash)은 흔들리지 않으니 뺀다."""
    w = {'now': {}, 'rec': {}}
    for x in rows:
        for name, k in (('now', 'part'), ('rec', 'rec')):
            if x['t'] != cash and x.get(k):
                w[name][x['t']] = w[name].get(x['t'], 0) + x[k]
    r, both = returns(prices(bars, {t for v in w.values() for t in v}, expect), step)
    return {name: share(r, both, v) for name, v in w.items() if v}
