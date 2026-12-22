"""종목마다 붙일 급락 비율. 결과는 ta/risk.json.

  python3 ta/research/risk_check.py <B.npz> <members_history.csv>

그날그날 S&P 500에 들어 있던 회사만 본다. 급락은 판정 다음 날 시가에 사서 60거래일 안에 종가로 20% 넘게 빠진 것.
무엇으로 말할지 앞 기간(2018~2021-08)에서 비율을 재고 최근 5년에서 견주었다: 출렁임 순위만 분명히 나았다(견준 값은 compare).
2018~2026은 이미 여러 번 본 기간이라 새 시험이 아니다. 인수되거나 망해 시세가 없는 회사는 빠져 있다.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import score                       # noqa: E402
import score_check as ck           # noqa: E402

LATE = '2021-12-01'


def member(cache, path):
    """종목 × 날짜: 그날 S&P 500이었나"""
    z = np.load(cache)
    D, T = z['dates'].astype(str), z['tick'].astype(str)
    at, M, lost = {t: i for i, t in enumerate(T)}, np.zeros((len(T), len(D)), bool), set()
    h = pd.read_csv(path).dropna(subset=['ticker'])
    for t, a, b in zip(h.ticker.str.replace('.', '-'), h.start, h.end):
        b = b if isinstance(b, str) else '9999'
        if b < '2018-01-01':
            continue
        if t in at:
            M[at[t], np.searchsorted(D, a):np.searchsorted(D, b)] = True
        else:
            lost.add(t)
    return M, len(lost)


def nw(s, lag=60):
    u = s - s.mean()
    v = (u @ u + 2 * sum((1 - k / lag) * (u[k:] @ u[:-k]) for k in range(1, lag))) / len(u)
    return [round(float(s.mean()), 4), round(2 * float((v / len(u)) ** .5), 4)]


def same_day(x, matched):
    """빨간불 − 나머지의 급락 비율 차이와 두 표준오차. matched면 같은 날 출렁임 열 단계 안에서 견준다."""
    key = ['date', 'step'] if matched else ['date']
    a = x[x.st == 'avoid'].groupby(key).dd.agg(['mean', 'size'])
    j = a.join(x[x.st != 'avoid'].groupby(key).dd.mean().rename('o'), how='inner')
    d = ((j['mean'] - j.o) * j['size']).groupby('date').sum() / j['size'].groupby('date').sum()
    return nw(d.values)


def main(cache, path):
    M, lost = member(cache, path)
    x = ck.table(cache, M, '2018-01-01')
    x['dd'] = x.dd.astype(float)
    p = [score.parts(*r) for r in zip(x.st, x.gap, x.vol, x.days)]
    x['buy'], x['sell'] = [score.total(r[0]) for r in p], [score.total(r[1]) for r in p]
    x['step'] = np.ceil(x.groupby('date').vol.rank(pct=True) * 10).clip(1, 10).astype(int)
    x['band'] = pd.cut(x.buy, [0, 15, 40, 70, 80, 90, 101], right=False).astype(str)
    x['one'] = 1
    r4 = lambda s: [round(float(v), 4) for v in s]
    late, tr = x[x.date >= LATE], x[x.date < '2021-09-01']
    year = x.pivot_table(index='step', columns=x.date.str[:4], values='dd')
    comp = {}
    for name, k in (('상태', 'st'), ('사는 점수 구간', 'band'), ('출렁임 순위', 'step')):
        err = lambda c: ((late[c].map(tr.groupby(c).dd.mean()) - late.dd) ** 2).mean()
        comp[name] = round(float(1 - err(k) / err('one')), 4)
    ch = x[(x.half == 1) & (x.date >= '2024-10-01')].copy()
    ch['x60'] = ch.r60 - ch.groupby('date').r60.transform('mean')
    proof = dict(ck.proof(ch), univ='S&P 500')
    out = dict(version='ta-risk-1', what='그날 S&P 500 안에서 60일 출렁임이 몇째 열 단계인가(1 조용함 ~ 10 거칢)', start=late.date.min(), end=late.date.max(), stocks=int(late.tick.nunique()), no_price=lost,
               rates=r4(late.groupby('step').dd.mean()), base=round(float(late.dd.mean()), 4), rates_2018_2021=r4(x[x.date < LATE].groupby('step').dd.mean()),
               low_year=r4(year.min(axis=1)), high_year=r4(year.max(axis=1)), compare=comp,
               red_minus_rest=dict(plain=same_day(x, False), same_vol=same_day(x, True), same_vol_late=same_day(late, True)), proof=proof)
    json.dump(out, open(os.path.join(os.path.dirname(HERE), 'risk.json'), 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False))


if __name__ == '__main__':
    main(*sys.argv[1:3])
