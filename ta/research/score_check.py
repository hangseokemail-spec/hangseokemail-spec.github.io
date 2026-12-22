"""점수표 만들기와 확인. 결과는 ta/score.json.

최근 5년, 그날 거래대금 상위 500곳. 종목을 이름 해시로 둘로 나눈다.
  자리(분위수) 재기: 절반의 종목, 2024-06까지
  확인: 나머지 절반의 종목, 2024-10부터 (앞 구간의 60거래일 결과와 겹치지 않게 석 달을 비움)
이 5년은 ta-2를 확인할 때 이미 연 기간과 겹친다. 새 자료로 한 시험이 아니다. 살아남은 종목만 있다.
배점은 (30,0)(24,6)(20,10)(15,15) 네 가지를 견주었고, 급락을 가르는 힘은 흔들림이 거의 전부라 흔들림에 더 준 (20,10)을 골랐다.
"""
import json
import os
import sys
import warnings
import zlib

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
from feat import lag, roll_ext, roll_mean      # noqa: E402,F401
from verify2 import state                      # noqa: E402
warnings.filterwarnings('ignore')
NAMES = {0: 'buy', 1: 'buy', 2: 'wait', 4: 'edge', 3: 'avoid'}


def table(cache, member=None, since='2021-12-01'):
    z = np.load(cache)
    D, T = z['dates'].astype(str), z['tick'].astype(str)
    a, b = np.searchsorted(D, '2018-06-01' if since >= '2020' else '2016-06-01'), np.searchsorted(D, '2026-12-12')
    O, C, V = [z[k][:, a:b].astype(float) for k in 'OCV']
    D = D[a:b]
    S, dv = np.searchsorted(D, since), np.zeros(C.shape, np.float32)
    for s in range(len(C)):
        dv[s] = roll_mean(np.nan_to_num(C[s] * V[s]), 60)
    rk, out = (-np.nan_to_num(dv)).argsort(0).argsort(0) if member is None else np.where(member[:, a:b], 0, 9999), []
    for s in range(len(C)):
        ix = np.where(np.isfinite(C[s]) & np.isfinite(O[s]))[0]
        if len(ix) < 320 or not (rk[s][S:] < 500).any():
            continue
        o, c, m = O[s][ix], C[s][ix], len(ix)
        st, s2 = state(c), roll_mean(c, 200)
        vol = pd.Series(np.log(c)).diff().rolling(60).std(ddof=0).values
        nxt = np.r_[o[1:], np.nan]                                             # 판정 다음 날 시가에 산다
        lo = pd.Series(c[::-1]).rolling(60).min().values[::-1]
        lo = np.r_[lo[1:], np.nan]
        lo[m - 60:] = np.nan
        d = np.zeros(m, int)
        for i in range(1, m):
            d[i] = d[i - 1] + 1 if st[i] == 3 else 0
        k = (st >= 0) & (ix >= S) & (rk[s][ix] < 500) & (vol > .003) & np.isfinite(lo)
        out.append(pd.DataFrame(dict(tick=T[s], half=zlib.crc32(T[s].encode()) % 2, date=D[ix], st=[NAMES.get(x) for x in st], gap=c / (s2 * .97) - 1, vol=vol, days=d,
                                     dd=lo / nxt - 1 < -.2, r60=np.r_[c[60:], np.full(60, np.nan)] / nxt - 1))[k])
    return pd.concat(out, ignore_index=True)


def proof(ch):
    """점수대마다 급락 비율과 60일 뒤, 날마다 위 20%와 아래 20%의 차이"""
    def groups(col, cuts):
        r = []
        for lo, hi in cuts:
            g = ch[(ch[col] >= lo) & (ch[col] < hi)]
            r.append(dict(lo=lo, hi=min(hi, 100), n=len(g), drop=round(g.dd.mean(), 4), win=round((g.r60 > 0).mean(), 4), ex60=round(g.x60.mean(), 4)))
        return r

    def gap_t(col):                                                             # 날마다 위 20%와 아래 20%의 차이, 60일 겹침을 뭉쳐서 t
        pc = ch.groupby('date')[col].rank(pct=True)
        out = {}
        for y in ('dd', 'r60'):
            x = (ch[pc > .8].groupby('date')[y].mean() - ch[pc <= .2].groupby('date')[y].mean()).dropna().values
            u = x - x.mean()
            var = (u @ u + 2 * sum((1 - k / 60) * (u[k:] @ u[:-k]) for k in range(1, 60))) / len(u)
            out[y] = [round(x.mean(), 4), round(x.mean() / (var / len(u)) ** .5, 1)]
        return out
    P = dict(start=ch.date.min(), end=ch.date.max(), stocks_days=len(ch), base_drop=round(ch.dd.mean(), 4), base_win=round((ch.r60 > 0).mean(), 4), univ=500,
                      buy=groups('buy', [(90, 101), (80, 90), (70, 80), (40, 70), (15, 40), (0, 15)]), sell=groups('sell', [(90, 101), (80, 90), (70, 80), (20, 40), (0, 20)]),
                      gap_buy=gap_t('buy'), gap_sell=gap_t('sell'))
    P['passed'] = bool(P['gap_buy']['dd'][1] < -2 and P['gap_sell']['dd'][1] > 2)
    return P


def main(cache):
    d = table(cache)
    fit = d[(d.half == 0) & (d.date <= '2024-06-30')]
    q = lambda x: [float(f'{v:.5g}') for v in np.quantile(x, np.linspace(0, 1, 41))]
    J = dict(version='ta-score-1', vol=q(fit.vol), over=q(fit.gap[fit.st != 'avoid']), under=q(fit.gap[fit.st == 'avoid']))
    path = os.path.join(os.path.dirname(HERE), 'score.json')
    json.dump(J, open(path, 'w'))
    import score
    ch = d[(d.half == 1) & (d.date >= '2024-10-01')].copy()
    p = [score.parts(*x) for x in zip(ch.st, ch.gap, ch.vol, ch.days)]
    ch['buy'], ch['sell'] = [score.total(x[0]) for x in p], [score.total(x[1]) for x in p]
    ch['x60'] = ch.r60 - ch.groupby('date').r60.transform('mean')

    J['proof'] = proof(ch)
    json.dump(J, open(path, 'w'), indent=1)
    print(json.dumps(J['proof'], indent=0))


if __name__ == '__main__':
    main(sys.argv[1])
