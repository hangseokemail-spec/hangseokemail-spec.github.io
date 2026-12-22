"""첫 화면 순서가 실제로 나았나. 최근 5년, 미국에서 거래가 많은 500곳(상장폐지 종목은 자료에 없음).
 살 자리: 초록불 가운데 파는 선이 가장 가까운 10곳 대 그날의 초록불 전체. 팔 자리: 파는 선을 깬 지 며칠인지별로 그날의 전체와 비교.
 순서 후보 12개를 종목 절반씩 나눠 견준 뒤 고른 것이고, 같은 기간을 이미 본 자료라 새 증거는 아니다.
   python3 ta/research/rank_check.py <B.npz>   → ../rank.json"""
import json, os, sys, warnings
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verify2 import state
from feat import roll_mean
warnings.filterwarnings('ignore')
TOP, UNIV, BUCKET = 10, 500, ((1, 5), (6, 20), (21, 60), (61, 9999))


def main(npz):
    z = np.load(npz); D = z['dates'].astype(str)
    a, b = np.searchsorted(D, '2018-06-01'), np.searchsorted(D, '2026-12-12')
    O, C, V = [z[k][:, a:b].astype(float) for k in 'OCV']; D = D[a:b]; S = np.searchsorted(D, '2021-12-01')
    dv = np.zeros(C.shape, np.float32)
    for s in range(len(C)):
        dv[s] = roll_mean(np.nan_to_num(C[s] * V[s]), 60)
    rk = (-np.nan_to_num(dv)).argsort(0).argsort(0)
    rows = []
    for s in range(len(C)):
        ix = np.where(np.isfinite(C[s]) & np.isfinite(O[s]))[0]
        if len(ix) < 320 or not (rk[s][S:] < UNIV).any():
            continue
        o, c = O[s][ix], C[s][ix]; m = len(c); st = state(c); vol = pd.Series(c).pct_change().rolling(60).std().values
        e = np.r_[o[1:], np.nan]; low = pd.Series(c[::-1]).rolling(60).min().values[::-1]
        low = np.r_[low[1:], np.nan]; low[m - 60:] = np.nan
        days = np.zeros(m, int)
        for i in range(1, m):
            days[i] = days[i - 1] + 1 if st[i] == 3 else 0
        k = (st >= 0) & (ix >= S) & (rk[s][ix] < UNIV) & (vol > .003) & np.isfinite(low)
        rows.append(pd.DataFrame(dict(i=ix, buy=np.isin(st, (0, 1)), near=c / (roll_mean(c, 200) * .97), days=days,
                                      drop=low / e - 1 < -.2, win=np.r_[c[60:], np.full(60, np.nan)] / e > 1))[k])
    d = pd.concat(rows, ignore_index=True); g = d[d.buy]; first = g.groupby('i').near.rank(method='first') <= TOP
    q = pd.Series(pd.to_datetime(D)).dt.to_period('Q').astype(str).values

    def one(x, base):
        A, B = x.groupby('i')[['drop', 'win']].mean(), base.groupby('i')[['drop', 'win']].mean(); w = (A['drop'] - B['drop']).dropna(); w = w.groupby(q[w.index]).mean()
        return dict(n=len(x), drop=round(A['drop'].mean(), 4), win=round(A['win'].mean(), 4), base_drop=round(B['drop'].mean(), 4), base_win=round(B['win'].mean(), 4), t=round(w.mean() / (w.std() / len(w) ** .5), 1))
    return dict(start=D[S], end=D[int(d.i.max())], univ=UNIV, top=TOP, buy=one(g[first], g), sell=[dict(lo=lo, hi=hi, **one(d[d.days.between(lo, hi)], d)) for lo, hi in BUCKET])


if __name__ == '__main__':
    r = main(sys.argv[1]); print(json.dumps(r, indent=1))
    json.dump(r, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'rank.json'), 'w'), indent=1)
