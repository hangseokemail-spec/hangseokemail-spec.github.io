"""buy 쪽 변곡점 후보 수식(2차, 종목 패널) — 사전 등록 chart/db/turnpts/prereg2.json의 'stock_panel.buy' 목록을 원문 그대로 옮긴다(파라미터 바꾸지 않음).
함수 모양: def <id>(d, ctx) -> bool Series (원조건 F, d.index 기준). d 칸 o,h,l,c,v(조정가).
ctx: spy(DataFrame o,h,l,c,v), vix(Series 또는 None), C/R(전 종목 종가·로그수익 DataFrame), breadth50, udB, sector(dict 티커→섹터), t(지금 티커), cache(dict, 횡단면 계산 재사용).
첫날만(F & ~F.shift)·앞 250봉 버림은 turnpts.py가 한다. t 종가 이후 값을 쓰면 안 됨(python3 chart/tools/turnpts.py --side buy --set 2 --local --check).

해석 메모(2차 — 원문이 모호한 곳만, 가장 문자 그대로)
- wvf_fade: spike.shift(1)의 첫 칸(전날 없음)은 거짓. W·ub·rh가 NaN인 날은 비교가 거짓 → spike 거짓(pandas 기본 그대로).
  rolling 창은 pandas 기본 min_periods=창 길이(창이 다 차야 값). std는 원문대로 ddof=0.
- dc_up / dc_down(같은 상태기계, dc_events): θ_t = 3 × turnpts.atr_w(d, 20)[t](Wilder ATR20, t 값 — t 종가까지).
  ATR이 NaN인 동안은 상태기계를 시작하지 않음 → 첫 유효 ATR 날에 mode=up, H=c[그날]로 시작(그날은 사건 없음).
  mode up: 먼저 H=max(H,c_t), 그다음 c_t ≤ H−θ_t면 하락 전환 사건(dc_down), mode=down, L=c_t.
  mode down: 먼저 L=min(L,c_t), 그다음 c_t ≥ L+θ_t면 상승 전환 사건(dc_up), mode=up, H=c_t.
  하루에 사건은 많아야 하나(전환한 날 새 극값=c_t라 같은 날 되돌림 없음). 시작 뒤 θ가 NaN인 날(실제로는 없음)은 극값만 갱신하고 전환 없음.
  F = 그날 전환 사건(상태 'mode=up'이 아니라 바뀐 날만). 첫날만 처리(turnpts.first_day)는 사건이 연달아 나지 않으므로 사실상 그대로.
- shock_vol_dn: r = c.pct_change()(pandas 3 기본 fill_method=None, 조정 종가에 빈칸 없음), v.shift(1).rolling(50).mean()은 t 전날까지 50일 평균(창이 다 차야 값).
"""
import numpy as np
import pandas as pd

from turnpts import atr_w


def _fb(x, idx):
    """bool Series, NaN → False, d.index 기준."""
    return pd.Series(x, index=idx).fillna(False).astype(bool)


# ───────────── 1. wvf_fade (ChrisMoody CM Williams Vix Fix V3 기본값) ─────────────
def wvf_fade(d, ctx):
    """원문: m22=c.rolling(22).max(); W=(m22-l)/m22*100; mid=W.rolling(20).mean(); sd=W.rolling(20).std(ddof=0); ub=mid+2*sd;
    rh=W.rolling(50).max()*0.85; spike=(W>=ub)|(W>=rh); F = spike.shift(1) & ~spike & (c > c.shift(1))."""
    l, c = d['l'], d['c']
    m22 = c.rolling(22).max()
    W = (m22 - l) / m22 * 100
    mid = W.rolling(20).mean()
    sd = W.rolling(20).std(ddof=0)
    ub = mid + 2 * sd
    rh = W.rolling(50).max() * 0.85
    spike = ((W >= ub) | (W >= rh)).fillna(False).astype(bool)
    F = spike.shift(1, fill_value=False) & ~spike & (c > c.shift(1))
    return _fb(F, d.index)


# ───────────── 2. dc_up (Directional Change, θ = 3×ATR20) ─────────────
def dc_events(d, ctx=None):
    """같은 상태기계에서 (상승 전환 사건, 하락 전환 사건) 두 bool 배열. 위 해석 메모 참조. 종목별 cache 재사용."""
    key = ('dc', ctx['t'] if ctx else None, len(d), d.index[-1] if len(d) else None)
    cache = ctx.get('cache') if ctx else None
    if cache is not None and key in cache:
        return cache[key]
    c = d['c'].to_numpy(dtype=float)
    th = 3.0 * atr_w(d, 20).to_numpy(dtype=float)
    n = len(c)
    up = np.zeros(n, dtype=bool); dn = np.zeros(n, dtype=bool)
    ok = np.flatnonzero(np.isfinite(th) & np.isfinite(c))
    if len(ok):
        s = ok[0]
        mode = 1; X = c[s]                      # mode 1=up(X=H), -1=down(X=L)
        for t in range(s + 1, n):
            ct = c[t]; tt = th[t]
            if not np.isfinite(ct): continue
            if mode == 1:
                if ct > X: X = ct
                if np.isfinite(tt) and ct <= X - tt:
                    dn[t] = True; mode = -1; X = ct
            else:
                if ct < X: X = ct
                if np.isfinite(tt) and ct >= X + tt:
                    up[t] = True; mode = 1; X = ct
    res = (up, dn)
    if cache is not None:
        cache[key] = res
    return res


def dc_up(d, ctx):
    """원문: Directional Change 상태기계, θ_t = 3×ATR20(Wilder, t). F = 그날 상승 전환 사건."""
    up, _ = dc_events(d, ctx)
    return pd.Series(up, index=d.index)


# ───────────── 3. shock_vol_dn (Kudryavtsev 2019) ─────────────
def shock_vol_dn(d, ctx):
    """원문: r=c.pct_change(); F = (r <= -0.08) & (v >= 3*v.shift(1).rolling(50).mean())."""
    c, v = d['c'], d['v']
    r = c.pct_change()
    F = (r <= -0.08) & (v >= 3 * v.shift(1).rolling(50).mean())
    return _fb(F, d.index)


CANDS = {f.__name__: f for f in (wvf_fade, dc_up, shock_vol_dn)}
