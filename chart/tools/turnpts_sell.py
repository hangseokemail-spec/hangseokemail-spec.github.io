"""sell 쪽 변곡점 후보 수식 — 사전 등록 chart/db/turnpts/prereg.json의 'sell' 목록을 원문 그대로 옮긴다(파라미터 바꾸지 않음).
함수 모양: def <id>(d, ctx) -> bool Series (원조건 F, d.index 기준). d 칸 o,h,l,c,v(조정가).
ctx: spy(DataFrame o,h,l,c,v), vix(Series 또는 None), C/R(전 종목 종가·로그수익 DataFrame), breadth50, udB, sector(dict 티커→섹터), t(지금 티커), cache(dict, 횡단면 계산 재사용).
첫날만(F & ~F.shift)·앞 250봉 버림은 turnpts.py가 한다. t 종가 이후 값을 쓰면 안 됨(python3 chart/tools/turnpts.py --side sell --local --check).

해석 메모(원문이 모호한 곳 — 가장 문자 그대로)
- 아스트라 수식의 'ATR20'은 G1.json method_notes ①대로 Wilder ATR20(turnpts.atr_w, 첫 값 = 첫 20개 TR 산술평균).
- Fable buy_climax의 'tr = (위와 같음)'은 sell_climax와 같은 TR, atr20 = tr.rolling(20).mean()(단순 평균, 원문 그대로).
- rolling(...).apply(raw=True)는 창 안에 NaN이 하나라도 있으면 NaN(pandas 기본 min_periods=창 길이) — numpy 판도 같게.
- 파이썬 슬라이스 표기 x[a:b]는 b 미포함.
"""
import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as _swv

from turnpts import atr_w

CANDS = {}


def _cols(d):
    return d['o'].astype(float), d['h'].astype(float), d['l'].astype(float), d['c'].astype(float), d['v'].astype(float)


def _win(a, n):
    """끝이 t인 길이 n 창(행 t). 앞 n−1행은 NaN."""
    a = np.asarray(a, float); out = np.full((len(a), n), np.nan)
    if len(a) >= n:
        out[n - 1:] = _swv(a, n)
    return out


# 1) Fable — 돌파 실패
def upthrust_fail(d, ctx):
    o, h, l, c, v = _cols(d)
    hs = h.shift(1)
    ph = hs.rolling(60).max()
    Wn = _win(hs.to_numpy(), 60)
    bad = np.isnan(Wn).any(axis=1)
    am = np.argmax(np.where(np.isnan(Wn), -np.inf, Wn), axis=1)   # 첫(가장 오래된) 최댓값 — np.argmax 그대로
    age = pd.Series(np.where(bad, np.nan, 60 - 1 - am + 1.0), index=d.index)
    return (h > ph) & (c < ph) & (c < o) & (age >= 4)


# 2) 아스트라 — 저항선 돌파 후 당일 실패
def upthrust_reject(d, ctx):
    o, h, l, c, v = _cols(d)
    R = h.shift(1).rolling(20).max()
    rng = (h - l).where(h > l)
    return (c.shift(1) > c.shift(11)) & (h > R) & (c < R) & (h > l) & ((c - l) / rng <= 0.25)


# 3) Fable — 매수 절정
def buy_climax(d, ctx):
    o, h, l, c, v = _cols(d)
    tr = pd.concat([h - l, (h - c.shift(1)).abs(), (l - c.shift(1)).abs()], axis=1).max(axis=1)
    atr20 = tr.rolling(20).mean()
    vol50 = v.shift(1).rolling(50).mean()
    clv = (c - l) / (h - l).replace(0, np.nan)
    return ((h > h.shift(1).rolling(20).max()) & (v >= 2.0 * vol50) & (tr >= 1.5 * atr20.shift(1))
            & (clv <= 0.4) & (c.shift(1) / c.shift(21) - 1 >= 0.10))


# 4) 아스트라 — 대량 거래에도 전진 실패
def climax_stall(d, ctx):
    o, h, l, c, v = _cols(d)
    A = atr_w(d, 20).shift(1)
    V = v.shift(1).rolling(50).mean()
    return ((c.shift(1) > c.shift(21)) & (h >= h.shift(1).rolling(20).max()) & (v >= 2 * V) & ((h - l) <= A)
            & ((c - c.shift(1)).abs() <= 0.25 * A) & (h > l) & (c <= (h + l) / 2))


# 5) Fable — 밤에 오르고 낮에 파는 엇갈림
def night_up_day_dn(d, ctx):
    o, h, l, c, v = _cols(d)
    on = np.log(o / c.shift(1)); idr = np.log(c / o)
    s = (on + idr).shift(10).rolling(60).std() * np.sqrt(10)
    ON10 = on.rolling(10).sum(); ID10 = idr.rolling(10).sum()
    return (ON10 >= 1.0 * s) & (ID10 <= -0.25 * s) & (c >= 0.97 * c.rolling(20).max())


# 6) Fable — 복권형 급등 누적(횡단면 백분위)
def _max5_rank(ctx):
    k = 'max5_rank'
    if k not in ctx['cache']:
        C = ctx['C']
        r = C.pct_change()   # pandas 3: fill_method=None — 빈 날은 NaN
        M = np.full(C.shape, np.nan)
        for j in range(C.shape[1]):
            Wn = _win(r.iloc[:, j].to_numpy(), 21)
            ok = ~np.isnan(Wn).any(axis=1)
            if ok.any():
                M[ok, j] = np.sort(Wn[ok], axis=1)[:, -5:].mean(axis=1)
        max5 = pd.DataFrame(M, index=C.index, columns=C.columns)
        ctx['cache'][k] = max5.rank(axis=1, pct=True)   # 같은 날 유효 종목 중 백분위(동률 평균)
    return ctx['cache'][k]


def max_lottery(d, ctx):
    o, h, l, c, v = _cols(d)
    rk = _max5_rank(ctx)
    rank = rk[ctx['t']].reindex(d.index) if ctx['t'] in rk.columns else pd.Series(np.nan, index=d.index)
    return (rank >= 0.95) & (c > c.shift(21))


# 7) Fable — 고점 근처 분산일 누적
def dist_cluster(d, ctx):
    o, h, l, c, v = _cols(d)
    vol50 = v.shift(1).rolling(50).mean()
    dday = (c <= 0.99 * c.shift(1)) & (v >= 1.25 * vol50)
    cnt = dday.astype(float).rolling(25).sum()
    return (cnt >= 4) & (c >= 0.92 * c.rolling(252).max()) & (c < c.rolling(20).mean())


# 8) 아스트라 — 가속 상승 뒤 직전 이틀 저점 붕괴
def parabolic_break(d, ctx):
    o, h, l, c, v = _cols(d)
    r = np.log(c / c.shift(1)); q = r.shift(16).rolling(60).std(ddof=1)
    x1 = np.log(c.shift(11) / c.shift(16)); x2 = np.log(c.shift(6) / c.shift(11)); x3 = np.log(c.shift(1) / c.shift(6))
    return ((q > 0) & (x1 > 0) & (x2 > x1) & (x3 > x2) & (x3 >= 2 * q * np.sqrt(5))
            & (h.shift(1).rolling(3).max() >= h.shift(4).rolling(20).max()) & (c < l.shift(1).rolling(2).min()))


# 9) 아스트라 — 동종 종목 참여가 줄어든 신고가의 반전
def _sector_tot(ctx):
    k = 'sec50'
    if k not in ctx['cache']:
        C = ctx['C']; sma = C.rolling(50).mean()
        valid = (C.notna() & sma.notna())
        above = ((C > sma) & valid)
        sec = pd.Series({t: ctx['sector'].get(t, '?') for t in C.columns})
        tot = {}
        for s, cols in sec.groupby(sec).groups.items():
            tot[s] = (valid[list(cols)].sum(axis=1).astype(float), above[list(cols)].sum(axis=1).astype(float))
        ctx['cache'][k] = (valid, above, tot)
    return ctx['cache'][k]


def sector_nonconfirm(d, ctx):
    o, h, l, c, v = _cols(d)
    t = ctx['t']; valid, above, tot = _sector_tot(ctx)
    sname = ctx['sector'].get(t, '?')
    nv, na = tot[sname]
    if t in valid.columns:   # 자기 자신 제외
        nv = nv - valid[t].astype(float); na = na - above[t].astype(float)
    B = (na / nv).where(nv >= 10).reindex(d.index)
    Bn = B.to_numpy(); hn = h.to_numpy(); n = len(d)
    # s: t-20 ~ t-6(양끝 포함, 15일) 중 h 최대, 동률이면 가장 최근
    Wn = _win(h.shift(6).to_numpy(), 15)          # 행 t: h[t-20..t-6]
    bad = np.isnan(Wn).any(axis=1)
    rev = np.where(np.isnan(Wn), -np.inf, Wn)[:, ::-1]
    s_idx = np.arange(n) - 6 - np.argmax(rev, axis=1)   # 뒤집어 첫 최댓값 = 가장 최근
    Bs = np.full(n, np.nan)
    ok = ~bad & (s_idx >= 0)
    Bs[ok] = Bn[s_idx[ok]]
    Bs = pd.Series(Bs, index=d.index)
    return ((h.shift(1) > h.shift(2).rolling(20).max()) & (c.shift(1) > c.shift(21))
            & (B.shift(1) <= Bs - 0.15) & (c < l.shift(1)))


# 10) 아스트라 — 고점 대량 매도 후 약한 거래량의 재도전 실패
def failed_rally_test(d, ctx):
    o, h, l, c, v = _cols(d)
    A = atr_w(d, 20); A1 = A.shift(1)
    V = v.shift(1).rolling(50).mean()
    K = ((h > h.shift(1).rolling(20).max()) & (c > c.shift(10)) & (v >= 2 * V) & ((h - l) >= 1.5 * A1)
         & (c < (h + l) / 2)).to_numpy()
    n = len(d); hn, ln, cn, vn, a1 = h.to_numpy(), l.to_numpy(), c.to_numpy(), v.to_numpy(), A1.to_numpy()
    # last[j] = j 이하 가장 최근 K 위치(-1 없음)
    pos = np.where(K, np.arange(n), -1); last = np.maximum.accumulate(pos) if n else pos
    out = np.zeros(n, bool)
    for t in range(3, n):
        s = last[t - 3]
        if s < 0 or s < t - 15: continue
        a = a1[s]
        if not np.isfinite(a): continue
        out[t] = ((cn[s + 1:t].min() <= hn[s] - a) and (hn[s + 1:t].max() <= hn[s] + 0.5 * a)
                  and (abs(hn[t] - hn[s]) <= 0.5 * a) and (vn[t] <= 0.5 * vn[s])
                  and (cn[t] < cn[t - 1]) and (cn[t] < (hn[t] + ln[t]) / 2))
    return pd.Series(out, index=d.index)


for _f in (upthrust_fail, upthrust_reject, buy_climax, climax_stall, night_up_day_dn, max_lottery,
           dist_cluster, parabolic_break, sector_nonconfirm, failed_rally_test):
    CANDS[_f.__name__] = _f
