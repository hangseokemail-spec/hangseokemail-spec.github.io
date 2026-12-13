"""buy 쪽 변곡점 후보 수식 — 사전 등록 chart/db/turnpts/prereg.json의 'buy' 목록을 원문 그대로 옮긴다(파라미터 바꾸지 않음).
함수 모양: def <id>(d, ctx) -> bool Series (원조건 F, d.index 기준). d 칸 o,h,l,c,v(조정가).
ctx: spy(DataFrame o,h,l,c,v), vix(Series 또는 None), C/R(전 종목 종가·로그수익 DataFrame), breadth50, udB, sector(dict 티커→섹터), t(지금 티커), cache(dict, 횡단면 계산 재사용).
첫날만(F & ~F.shift)·앞 250봉 버림은 turnpts.py가 한다. t 종가 이후 값을 쓰면 안 됨(python3 chart/tools/turnpts.py --side buy --local --check).
"""
import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as _swv

from turnpts import atr_w


def _fb(x, idx):
    """bool Series, NaN → False, d.index 기준."""
    return pd.Series(x, index=idx).fillna(False).astype(bool)


# ───────────── 1. spring_reclaim (Fable) ─────────────
def spring_reclaim(d, ctx):
    """원문: pl = l.shift(1).rolling(20).min(); age = l.shift(1).rolling(20).apply(lambda x: len(x)-1-np.argmin(x), raw=True) + 1;
    ev = (l < pl) & (c > pl) & (c > o) & (age >= 4) & (c < c.rolling(50).mean()).
    rolling.apply는 numpy 창(sliding_window_view)으로 바꿈 — 값 같음(argmin 첫 최소, 창에 NaN 있으면 NaN)."""
    o, l, c = d['o'], d['l'], d['c']
    l1 = l.shift(1)
    pl = l1.rolling(20).min()
    a = l1.to_numpy(dtype=float); n = len(a)
    age = np.full(n, np.nan)
    if n >= 20:
        w = _swv(a, 20)
        am = np.argmin(np.where(np.isnan(w), np.inf, w), axis=1)
        val = 20 - 1 - am + 1.0
        val[np.isnan(w).any(axis=1)] = np.nan
        age[19:] = val
    age = pd.Series(age, index=d.index)
    ev = (l < pl) & (c > pl) & (c > o) & (age >= 4) & (c < c.rolling(50).mean())
    return _fb(ev, d.index)


# ───────────── 2. spring_reclaim_g (아스트라) ─────────────
def spring_reclaim_g(d, ctx):
    """원문: S=l.shift(1).rolling(20).min(). 사건=(c.shift(1)<c.shift(11)) & (l<S) & (c>S) & (h>l) & ((c-l)/(h-l)>=0.75)."""
    h, l, c = d['h'], d['l'], d['c']
    S = l.shift(1).rolling(20).min()
    rng = (h - l).where(h > l)
    ev = (c.shift(1) < c.shift(11)) & (l < S) & (c > S) & (h > l) & ((c - l) / rng >= 0.75)
    return _fb(ev, d.index)


# ───────────── 3. sell_climax (Fable) ─────────────
def sell_climax(d, ctx):
    """원문 그대로(ATR은 원문의 단순 20일 평균 TR)."""
    o, h, l, c, v = d['o'], d['h'], d['l'], d['c'], d['v']
    tr = pd.concat([h - l, (h - c.shift(1)).abs(), (l - c.shift(1)).abs()], axis=1).max(axis=1)
    atr20 = tr.rolling(20).mean()
    vol50 = v.shift(1).rolling(50).mean()
    clv = (c - l) / (h - l).replace(0, np.nan)
    ev = (l < l.shift(1).rolling(20).min()) & (v >= 2.0 * vol50) & (tr >= 1.5 * atr20.shift(1)) & (clv >= 0.6) & (c < c.rolling(50).mean())
    return _fb(ev, d.index)


# ───────────── 4. supply_test (아스트라) ─────────────
def supply_test(d, ctx):
    """원문: A=ATR20(해석: 공통 틀의 Wilder ATR20 = turnpts.atr_w, 사전 등록 measures의 ATR20 정의), V=v.shift(1).rolling(50).mean().
    K[s]=(l[s]<min(l[s-20:s])) & (c[s]<c[s-10]) & (v[s]>=2*V[s]) & ((h[s]-l[s])>=1.5*A[s-1]).
    s = t-15..t-3 중 K 참인 가장 최근 날(없으면 거짓).
    사건=(max(c[s+1:t])>=l[s]+A[s-1]) & (min(l[s+1:t])>=l[s]-0.5*A[s-1]) & (|l[t]-l[s]|<=0.5*A[s-1]) & (v[t]<=0.5*v[s])
         & ((h[t]-l[t])<(h[s]-l[s])) & (c[t]>(h[t]+l[t])/2). 슬라이스 끝 미포함."""
    h, l, c, v = (d[k].to_numpy(dtype=float) for k in ('h', 'l', 'c', 'v'))
    n = len(c)
    A = atr_w(d, 20).to_numpy(dtype=float)
    A1 = np.r_[np.nan, A[:-1]]                                   # A[s-1]
    V = d['v'].shift(1).rolling(50).mean().to_numpy(dtype=float)
    lmin = d['l'].shift(1).rolling(20).min().to_numpy(dtype=float)  # min(l[s-20:s])
    c10 = d['c'].shift(10).to_numpy(dtype=float)
    with np.errstate(invalid='ignore'):
        K = (l < lmin) & (c < c10) & (v >= 2 * V) & ((h - l) >= 1.5 * A1)
    # 각 위치까지 K 참인 가장 최근 인덱스
    pos = np.where(K, np.arange(n), -1)
    lastK = np.maximum.accumulate(pos) if n else pos
    out = np.zeros(n, dtype=bool)
    for t in range(3, n):
        s = lastK[t - 3]
        if s < 0 or s < t - 15: continue
        a = A1[s]
        if not np.isfinite(a): continue
        out[t] = ((c[s + 1:t].max() >= l[s] + a) and (l[s + 1:t].min() >= l[s] - 0.5 * a) and (abs(l[t] - l[s]) <= 0.5 * a)
                  and (v[t] <= 0.5 * v[s]) and ((h[t] - l[t]) < (h[s] - l[s])) and (c[t] > (h[t] + l[t]) / 2))
    return pd.Series(out, index=d.index)


# ───────────── 5. night_dn_day_up (Fable) ─────────────
def night_dn_day_up(d, ctx):
    o, c = d['o'], d['c']
    on = np.log(o / c.shift(1)); idr = np.log(c / o)
    s = (on + idr).shift(10).rolling(60).std() * np.sqrt(10)
    ON10 = on.rolling(10).sum(); ID10 = idr.rolling(10).sum()
    ev = (ON10 <= -1.0 * s) & (ID10 >= 0.25 * s) & (c <= 1.03 * c.rolling(20).min())
    return _fb(ev, d.index)


# ───────────── 6. resid_rev_quiet (Fable) ─────────────
def resid_rev_quiet(d, ctx):
    """해석: rs = SPY 종가 pct_change(SPY 자체 날짜로 계산)를 종목 날짜에 맞춤(reindex) — 나머지는 원문 그대로."""
    c, v = d['c'], d['v']
    r = c.pct_change()
    rs = ctx['spy']['c'].pct_change().reindex(c.index)
    beta = (r.rolling(60).cov(rs) / rs.rolling(60).var()).shift(5)
    e = r - beta * rs
    z = e.rolling(5).sum() / (e.shift(5).rolling(60).std() * np.sqrt(5))
    ev = (z <= -2.5) & (v.rolling(5).mean() < 1.5 * v.shift(5).rolling(50).mean())
    return _fb(ev, d.index)


# ───────────── 7. residual_snapback (아스트라) ─────────────
def _sector_sum(ctx, sec):
    key = ('secsum', sec)
    if key not in ctx['cache']:
        R = ctx['R']
        cols = [t for t in R.columns if ctx['sector'].get(t, '?') == sec]
        X = R[cols]
        ctx['cache'][key] = (X.sum(axis=1, min_count=1).fillna(0.0), X.notna().sum(axis=1))
    return ctx['cache'][key]


def residual_snapback(d, ctx):
    """원문: r=log(c/c.shift(1)), m=log(spy/spy.shift(1)), g=같은 섹터(자기 제외) 유효 종목 r 단순평균(최소 5개).
    t마다 t-125~t-6(120일)로 r=a+b*m+d*g OLS(완전 관측 ≥100), q=잔차 표준편차, 같은 계수로 e[j], j=t-5..t.
    사건=(q>0) & (sum(e[t-5:t])<=-2.5*q*sqrt(5)) & (e[t]>=q) & (c[t]>c[t-1]) & (c[t-1]<c[t-11]).
    해석: sum(e[t-5:t])는 파이썬 슬라이스(끝 미포함) → t-5..t-1 다섯 날(√5와 맞음). q = 잔차 표준편차 ddof=1(pandas 기본 std).
    m은 SPY 자체 날짜로 계산해 종목 날짜에 맞춤. g의 r은 ctx['R'](전 종목 로그수익)."""
    c = d['c']; idx = d.index; tk = ctx['t']; sec = ctx['sector'].get(tk, '?')
    r = np.log(c / c.shift(1)).to_numpy(dtype=float)
    m = np.log(ctx['spy']['c'] / ctx['spy']['c'].shift(1)).reindex(idx).to_numpy(dtype=float)
    S, N = _sector_sum(ctx, sec)
    R = ctx['R']
    if tk in R.columns:
        own = R[tk]
        S = S - own.fillna(0.0); N = N - own.notna().astype(int)
    g = (S / N.where(N >= 5)).reindex(idx).to_numpy(dtype=float)
    n = len(r); out = np.zeros(n, dtype=bool)
    L = 120
    if n < 126: return pd.Series(out, index=idx)
    ok = np.isfinite(r) & np.isfinite(m) & np.isfinite(g)
    rz, mz, gz, w1 = (np.where(ok, x, 0.0) for x in (r, m, g, ok.astype(float)))
    prods = np.stack([w1, mz, gz, mz * mz, mz * gz, gz * gz, rz, mz * rz, gz * rz, rz * rz], axis=1)
    # 창 [j, j+120) 합 — j = t-125 → t = j+125
    sums = _swv(prods, L, axis=0).sum(axis=2)                 # (n-119, 10)
    t_idx = np.arange(sums.shape[0]) + 125
    keep = t_idx < n
    sums, t_idx = sums[keep], t_idx[keep]
    cnt = sums[:, 0]
    XtX = np.empty((len(sums), 3, 3)); Xty = np.empty((len(sums), 3))
    XtX[:, 0, 0] = cnt; XtX[:, 0, 1] = XtX[:, 1, 0] = sums[:, 1]; XtX[:, 0, 2] = XtX[:, 2, 0] = sums[:, 2]
    XtX[:, 1, 1] = sums[:, 3]; XtX[:, 1, 2] = XtX[:, 2, 1] = sums[:, 4]; XtX[:, 2, 2] = sums[:, 5]
    Xty[:, 0] = sums[:, 6]; Xty[:, 1] = sums[:, 7]; Xty[:, 2] = sums[:, 8]
    good = cnt >= 100
    good &= np.abs(np.linalg.det(np.where(good[:, None, None], XtX, np.eye(3)))) > 1e-300
    beta = np.full((len(sums), 3), np.nan)
    if good.any():
        beta[good] = np.linalg.solve(XtX[good], Xty[good][:, :, None])[:, :, 0]
    # q: 창 안 잔차를 직접 계산(정확도 위해) — good인 t만
    q = np.full(len(sums), np.nan)
    for i in np.flatnonzero(good):
        t = t_idx[i]; sl = slice(t - 125, t - 5)
        mk = ok[sl]
        res = r[sl][mk] - (beta[i, 0] + beta[i, 1] * m[sl][mk] + beta[i, 2] * g[sl][mk])
        q[i] = res.std(ddof=1)
    for i in np.flatnonzero(good & (q > 0)):
        t = t_idx[i]
        j = np.arange(t - 5, t + 1)
        e = r[j] - (beta[i, 0] + beta[i, 1] * m[j] + beta[i, 2] * g[j])
        if not np.isfinite(e).all(): continue
        out[t] = (e[:5].sum() <= -2.5 * q[i] * np.sqrt(5)) and (e[5] >= q[i]) and (c.iat[t] > c.iat[t - 1]) and (c.iat[t - 1] < c.iat[t - 11])
    return pd.Series(out, index=idx)


# ───────────── 8. panic_rebound_loser (Fable) ─────────────
def panic_rebound_loser(d, ctx):
    """해석: breadth = ctx['breadth50'](517종목 중 50일선 위 비율 — 질문지 ask.md의 시장 폭 예). vix 없으면(로컬) 전부 False."""
    vix = ctx.get('vix'); c = d['c']
    if vix is None: return pd.Series(False, index=d.index)
    breadth = ctx['breadth50']
    bmin = breadth.rolling(10).min()
    state = (vix.rolling(10).max() >= 30) & (bmin <= 0.25) & (breadth - bmin >= 0.25)
    dd = c / c.rolling(252).max() - 1
    ev = state.reindex(c.index).fillna(False) & (dd <= -0.30)
    return _fb(ev, d.index)


# ───────────── 9. breadth_thrust_low (아스트라) ─────────────
def breadth_thrust_low(d, ctx):
    """원문: 종목 i 제외, 전일 종가 있는 종목 중 상승 U·하락 D. U+D>=100인 날 B=U/(U+D), Z=B.ewm(span=10,adjust=False,min_periods=10).mean().
    T=(Z>0.615) & (Z.shift(1)<=0.615) & (Z.shift(1).rolling(10).min()<0.40).
    종목 사건=T & (l.shift(1).rolling(5).min()<=l.shift(6).rolling(20).min()) & (c>c.shift(1)) & (c>c.shift(1).rolling(3).max()).
    해석: '유효 관측이 연속되지 않으면 그 구간 제외' → B가 끊긴 곳에서 EWM을 새로 시작(구간마다 min_periods=10), 끊긴 날 Z=NaN.
    상승·하락은 ctx['R'](전 종목 로그수익, 전일·당일 종가 둘 다 있어야 값) >0 / <0."""
    c, l = d['c'], d['l']; tk = ctx['t']; R = ctx['R']
    if 'UD' not in ctx['cache']:
        ctx['cache']['UD'] = ((R > 0).sum(axis=1), (R < 0).sum(axis=1))
    U, D = ctx['cache']['UD']
    if tk in R.columns:
        U = U - (R[tk] > 0).astype(int); D = D - (R[tk] < 0).astype(int)
    B = (U / (U + D)).where((U + D) >= 100)
    seg = B.isna().cumsum()
    Z = B.dropna().groupby(seg[B.notna()]).transform(lambda x: x.ewm(span=10, adjust=False, min_periods=10).mean()).reindex(B.index) if B.notna().any() else B
    T = (Z > 0.615) & (Z.shift(1) <= 0.615) & (Z.shift(1).rolling(10).min() < 0.40)
    ev = T.reindex(c.index).fillna(False) & (l.shift(1).rolling(5).min() <= l.shift(6).rolling(20).min()) & (c > c.shift(1)) & (c > c.shift(1).rolling(3).max())
    return _fb(ev, d.index)


# ───────────── 10. mkt_low_higher_low (Fable) ─────────────
def mkt_low_higher_low(d, ctx):
    c, l = d['c'], d['l']; sc = ctx['spy']['c']
    spy_low = sc <= sc.rolling(20).min()
    mk = spy_low.rolling(3).max().astype(bool)
    dd = c / c.rolling(252).max() - 1
    ev = mk.reindex(c.index).fillna(False) & (dd <= -0.15) & (l.rolling(5).min() > l.shift(5).rolling(20).min()) & (c > c.shift(5))
    return _fb(ev, d.index)


# ───────────── 11. avwap_reclaim (아스트라) ─────────────
def avwap_reclaim(d, ctx):
    """원문: s = t-20..t-3 중 거래량 최대(동률이면 가장 최근). s 조건 (c[s]<c[s-1]) & (l[s]<min(l[s-20:s])) & (v[s]>=2*mean(v[s-50:s])).
    p=(h+l+c)/3, W[j]=sum(p[s:j+1]*v[s:j+1])/sum(v[s:j+1]).
    사건 = 모든 j=s+1..t-1 c[j]<=W[j] & c[t]>W[t] & c[t]>c[t-1] & min(l[s:t+1])<c[s-1]. 거래량 합 0이면 제외."""
    h, l, c, v = (d[k].to_numpy(dtype=float) for k in ('h', 'l', 'c', 'v'))
    n = len(c); out = np.zeros(n, dtype=bool)
    if n < 21: return pd.Series(out, index=d.index)
    p = (h + l + c) / 3
    lmin = d['l'].shift(1).rolling(20).min().to_numpy(dtype=float)
    vm = d['v'].shift(1).rolling(50).mean().to_numpy(dtype=float)
    c1 = np.r_[np.nan, c[:-1]]
    with np.errstate(invalid='ignore'):
        Ks = (c < c1) & (l < lmin) & (v >= 2 * vm)
    # 창 v[t-20..t-3] (18개) — 동률이면 가장 최근: 뒤집어 argmax
    w = _swv(v, 18)                                  # w[k] = v[k..k+17], t = k+20
    vv = np.where(np.isnan(w), -np.inf, w)
    s_of = (w.shape[1] - 1 - np.argmax(vv[:, ::-1], axis=1)) + np.arange(w.shape[0])
    for k in range(w.shape[0]):
        t = k + 20
        if t >= n: break
        s = s_of[k]
        if not Ks[s] or not (c[t] > c[t - 1]): continue
        vs = np.cumsum(v[s:t + 1]); pv = np.cumsum(p[s:t + 1] * v[s:t + 1])
        if (vs <= 0).any(): continue                 # 거래량 합 0 → 제외
        W = pv / vs                                  # W[s..t]
        if not (c[s + 1:t] <= W[1:-1]).all(): continue
        if not c[t] > W[-1]: continue
        if not l[s:t + 1].min() < c[s - 1]: continue
        out[t] = True
    return pd.Series(out, index=d.index)


CANDS = {f.__name__: f for f in (spring_reclaim, spring_reclaim_g, sell_climax, supply_test, night_dn_day_up, resid_rev_quiet,
                                  residual_snapback, panic_rebound_loser, breadth_thrust_low, mkt_low_higher_low, avwap_reclaim)}
