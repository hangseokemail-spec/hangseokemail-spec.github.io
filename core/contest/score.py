"""방아쇠 채점기. score(px, peers, t, side, fired) -> dict. px: 종가 배열(오래된 것부터), peers: 견줄 상대 종가 2차원(줄마다 하나), t: 잠근 뒤 첫 종가의 번호, at: 일어난 날의 종가 번호(없어도 됨)."""
import numpy as np
H = 20


def _rel(px, peers):
    r = np.diff(np.log(np.asarray(px, float)))
    q = np.nanmean(np.diff(np.log(np.asarray(peers, float)), axis=1), axis=0)
    return np.r_[0, np.nancumsum(r - q)], np.r_[np.nan, r - q]


def _first(c, w, t, h=H):
    """t의 종가를 0으로 놓고 ±w를 처음 넘은 (며칠, 쪽). 없으면 (None, 0)"""
    d = c[t + 1:t + 1 + h] - c[t]
    i = np.flatnonzero(np.abs(d) > w)
    return (int(i[0]) + 1, int(np.sign(d[i[0]]))) if len(i) else (None, 0)


def score(px, peers, t, side, fired=True, at=None):
    c, r = _rel(px, peers)
    width = lambda k: np.nanstd(r[max(1, k - 59):k + 1]) * np.sqrt(H)
    if t < 80:
        raise ValueError('지난 종가가 80개보다 적음')
    hist = range(max(61, t - 500), t - H)
    base = float(np.mean([_first(c, width(k), k)[1] == side for k in hist]))
    w = width(t)
    past = side * (c[t] - c[t - 5]) > w
    lead, way = _first(c, w, t)
    full = t + H < len(c)
    done = full or lead is not None
    after = None                                    # 울린 뒤에 넘었나: 일어나기 전날 종가를 0으로 놓고 같은 폭으로 20거래일
    if fired and at is not None and at > t:
        k, v = _first(c, w, at - 1)
        if k is not None or at - 1 + H < len(c):
            after = v == side
    return dict(after=after, done=done, width=round(float(w), 4), base=round(base, 3), hit=bool(fired and way == side) if done else None,
                lead=(0 if past else lead) if way == side else None, late=bool(past), way=way)


def table(rows):
    z = [x for x in rows if x['done']]
    if not z:
        return dict(n=0)
    L = [x['lead'] for x in z if x['hit'] and not x['late']]
    A = [x['after'] for x in z if x.get('after') is not None]
    D = {}
    for x in z:
        D.setdefault(x.get('day'), []).append(x['hit'] - x['base'])
    d = [np.mean(v) for k, v in D.items() if k is not None]        # 같은 날 적은 것은 함께 움직이므로 한 표본
    return dict(n=len(z), days=len(d), edge=round(np.mean(d), 3) if d else None, se=round(np.std(d, ddof=1) / len(d) ** .5, 3) if len(d) > 2 else None,
                n_after=len(A), after=round(np.mean(A), 3) if A else None, hit=round(np.mean([x['hit'] for x in z]), 3), base=round(np.mean([x['base'] for x in z]), 3),
                first=round(np.mean([x['hit'] and not x['late'] for x in z]), 3), lead=float(np.median(L)) if L else None)


if __name__ == '__main__':
    g = np.random.default_rng(0)
    P = np.exp(np.cumsum(g.normal(0, .01, (6, 700)), 1)); x = P[0].copy(); x[603:] *= 1.4
    a = score(x, P[1:], 600, 1)
    assert a['hit'] and a['lead'] == 3 and not a['late'], a
    assert not score(x, P[1:], 600, -1)['hit'] and not score(x, P[1:], 600, 1, fired=False)['hit']
    b = score(x, P[1:], 604, 1); assert b['late'], b
    assert score(x, P[1:], 600, 1, at=602)['after'] and score(x, P[1:], 600, 1, at=603)['after']
    e = score(x, P[1:], 600, 1, at=610); assert e['hit'] and not e['after'], e      # 먼저 오르고 나중에 일어남
    q = [dict(done=True, hit=h, base=.25, late=False, lead=3, day=d) for h, d in ((True, 1), (True, 1), (False, 2), (False, 3))]
    assert table(q)['days'] == 3 and table(q)['edge'] == .083, table(q)
    # 아무렇게나 적으면 맞은 비율이 평소 비율과 같아야 함
    R = [score(np.exp(np.cumsum(g.normal(0, .02, 660))), np.exp(np.cumsum(g.normal(0, .01, (4, 660)), 1)), 620, 1) for _ in range(300)]
    T = table(R); assert abs(T['hit'] - T['base']) < .09, T
    print('시험 통과', T)
