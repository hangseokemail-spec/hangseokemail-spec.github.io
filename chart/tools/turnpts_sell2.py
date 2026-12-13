"""sell 쪽 변곡점 후보 수식(2차, 종목 패널) — 사전 등록 chart/db/turnpts/prereg2.json의 'stock_panel.sell' 목록을 원문 그대로 옮긴다(파라미터 바꾸지 않음).
함수 모양: def <id>(d, ctx) -> bool Series (원조건 F, d.index 기준). d 칸 o,h,l,c,v(조정가).
ctx: spy(DataFrame o,h,l,c,v), vix(Series 또는 None), C/R(전 종목 종가·로그수익 DataFrame), breadth50, udB, sector(dict 티커→섹터), t(지금 티커), cache(dict, 횡단면 계산 재사용).
첫날만(F & ~F.shift)·앞 250봉 버림은 turnpts.py가 한다. t 종가 이후 값을 쓰면 안 됨(python3 chart/tools/turnpts.py --side sell --set 2 --local --check).

해석 메모(2차 — 원문이 모호한 곳만, 가장 문자 그대로)
- dc_down: dc_up과 '같은 상태기계'(turnpts_buy2.dc_events를 그대로 불러 씀 — 두 쪽이 한 상태기계를 공유하도록).
  θ_t = 3 × turnpts.atr_w(d, 20)[t](Wilder ATR20, t 값). ATR이 NaN인 동안은 시작하지 않고, 첫 유효 ATR 날에 mode=up, H=c로 시작.
  mode up: H=max(H,c_t) 뒤 c_t ≤ H−θ_t면 하락 전환 사건 → mode=down, L=c_t. mode down: L=min(L,c_t) 뒤 c_t ≥ L+θ_t면 상승 전환 → mode=up, H=c_t.
  F = 그날 하락 전환 사건.
- shock_vol_up: r = c.pct_change()(pandas 3 기본 fill_method=None, 조정 종가에 빈칸 없음), v.shift(1).rolling(50).mean()은 t 전날까지 50일 평균(창이 다 차야 값).
"""
import numpy as np
import pandas as pd

from turnpts_buy2 import dc_events


def _fb(x, idx):
    """bool Series, NaN → False, d.index 기준."""
    return pd.Series(x, index=idx).fillna(False).astype(bool)


# ───────────── 1. dc_down (Directional Change, θ = 3×ATR20) ─────────────
def dc_down(d, ctx):
    """원문: dc_up과 같은 상태기계의 하락 전환 사건."""
    _, dn = dc_events(d, ctx)
    return pd.Series(dn, index=d.index)


# ───────────── 2. shock_vol_up (Kudryavtsev 2019) ─────────────
def shock_vol_up(d, ctx):
    """원문: r=c.pct_change(); F = (r >= 0.08) & (v >= 3*v.shift(1).rolling(50).mean())."""
    c, v = d['c'], d['v']
    r = c.pct_change()
    F = (r >= 0.08) & (v >= 3 * v.shift(1).rolling(50).mean())
    return _fb(F, d.index)


CANDS = {f.__name__: f for f in (dc_down, shock_vol_up)}
