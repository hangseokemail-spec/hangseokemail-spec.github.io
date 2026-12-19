# 트리거 포인트 시험 공통 (12/19 B 실행기(즉시) — 일감 20261219-1325). 허브 맨 위에서 돈다.
# 원칙: 트리거 가격은 그날 종가까지 자료로 계산(i), 닿았나는 다음 거래일(i+1)에 판정, 체결은 그 가격(종가 자료면 i+1 종가).
# 같은 종목·같은 트리거는 한 번 울리면 10거래일 쉬었다 다시 건다(겹친 표본 줄이기).
import os, sys, json, glob, datetime as dt
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flow_lib import P, M, DATES, IDX, N, THEMES, MEM, TI, R, sma, boot  # noqa: E402

COOL = 10
TICK_THEME = {t: k for k, v in MEM.items() for t in v}


def catr(a, n=14):
    """종가만 있을 때의 ATR 어림: |종가 변화| n일 평균 × 1.25 (고가·저가가 있는 1년 자료로 잰 평균 비율)"""
    d = np.abs(np.diff(a, prepend=np.nan))
    return sma(d, n) * 1.25


def swing_low(a, i, w=3, back=60):
    """i 이전(i−w까지 확정된) 가장 가까운 스윙 저점 — 앞뒤 w일보다 낮은 종가, 지금 종가보다 낮은 것만(이미 깨진 저점은 건너뜀, 두 번째 시각)"""
    lo = max(w, i - back)
    for j in range(i - w, lo, -1):
        seg = a[j - w:j + w + 1]
        if not np.isnan(seg).any() and a[j] == seg.min() and a[j] < a[i]:
            return a[j]
    return np.nan


# 테마 대비는 자기 자신을 뺀 테마 지수로(두 번째 시각 — 2종목 테마에서 차이가 반으로 줄던 것)
_TIL = {}


def theme_loo(t, th):
    if (t, th) in _TIL:
        return _TIL[(t, th)]
    mem = [x for x in MEM.get(th, []) if x != t and x in R]
    if not mem:
        _TIL[(t, th)] = None
        return None
    r = np.nanmean(np.array([R[x] for x in mem]), axis=0)
    _TIL[(t, th)] = np.cumprod(1 + np.nan_to_num(r))
    return _TIL[(t, th)]


def levels_close(a):
    """종가 자료 트리거(사는 쪽). 돌아오는 값: {종류: 배열(그날 계산된 트리거 가격)}, 돌파형은 위로 넘으면"""
    at = catr(a)
    h20 = np.array([np.nanmax(a[max(0, i - 19):i + 1]) for i in range(N)])
    s50, s200 = sma(a, 50), sma(a, 200)
    sw = np.array([swing_low(a, i) if i > 70 else np.nan for i in range(N)])
    p20 = np.array([np.nanmax(a[max(0, i - 19):i + 1]) for i in range(N)])   # 오늘까지 20일 최고 종가 → 내일 넘으면 돌파
    p50 = np.array([np.nanmax(a[max(0, i - 49):i + 1]) for i in range(N)])
    return {'스윙저점': ('down', sw), 'ATR1': ('down', h20 - 1.0 * at), 'ATR1.5': ('down', h20 - 1.5 * at),
            'ATR2': ('down', h20 - 2.0 * at), '50일선': ('down', s50), '200일선': ('down', s200),
            '돌파20': ('up', p20), '돌파50': ('up', p50)}, at, s200


def events_close(t, a, idx_i0=0):
    """종가 자료: 트리거마다 첫 닿음 사건 목록 [(종류, 신호일 i, 체결일 e, 체결가)]"""
    L, at, s200 = levels_close(a)
    out = []
    for k, (side, lv) in L.items():
        last = -999
        ok = np.where(~np.isnan(a))[0]
        first = (ok[0] + 210) if len(ok) else N   # 종목마다 상장 뒤 210거래일부터(두 번째 시각 — 새 상장 1일치 고점 돌파 막기)
        for i in range(max(idx_i0, 210, first), N - 1):
            x, y, l = a[i], a[i + 1], lv[i]
            if np.isnan(l) or np.isnan(x) or np.isnan(y) or i + 1 - last < COOL:
                continue
            if side == 'down' and x > l and y <= l:
                out.append((k, i, i + 1, y)); last = i + 1
            elif side == 'up' and y > l and x <= l:
                out.append((k, i, i + 1, y)); last = i + 1
    return out


def outcome(a, e, fill, theme, h, t=None):
    if e + h >= N:
        return None
    r = a[e + h] / fill - 1
    spy = M['SPY'][e + h] / M['SPY'][e] - 1
    ti = theme_loo(t, theme) if t else (TI.get(theme) if theme else None)
    th = ti[e + h] / ti[e] - 1 if ti is not None else np.nan
    seg = a[e:e + h + 1]
    return {'r': r, 'xs': r - spy, 'xt': r - th, 'mae': np.nanmin(seg) / fill - 1}


def period(d):
    if d < dt.date(2021, 1, 1):
        return None
    if d < dt.date(2025, 1, 1):
        return '고르기 2021~24'
    return '검증 2025~26'


def summarize(rows, key='xs', h=10):
    keep = [r for r in rows if r.get(f'{key}{h}') is not None and not np.isnan(r[f'{key}{h}'])]   # NaN도 뺌(두 번째 시각)
    v = np.array([r[f'{key}{h}'] for r in keep], float)
    if len(v) == 0:
        return {'n': 0}
    days = np.array([r['e'] for r in keep])
    lo, hi = boot(days, v)
    return {'n': int(len(v)), 'mean%': round(float(np.nanmean(v)) * 100, 2), 'hit%': round(float((v > 0).mean()) * 100, 1),
            'lo%': None if np.isnan(lo) else round(lo * 100, 2), 'hi%': None if np.isnan(hi) else round(hi * 100, 2)}
