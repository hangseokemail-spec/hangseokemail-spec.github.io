"""트레이딩뷰 에디터 픽 지표 백테스트 (2026-12-13 석스님 "의미가 있는 것이 있으면 우리꺼에 적용하자 … 백테스트좀 돌려보고")

깃허브 Actions(core/heavy, 이름 tvpicks)에서 돈다. 서버 메모리·게임 시간을 쓰지 않음.
  python3 chart/tools/tvpicks.py [--since 2004-01-01] [--max N] [--out chart/db/tvpicks]

원칙
- 룩어헤드 금지: 모든 신호는 t일 종가까지의 값으로 만들고, 사고팖은 t+1일 시가(시가→시가 수익).
  주봉 맥락(VA-CCI 위 시간대)은 '끝난 주'의 값만 다음 주에 씀.
- 거래비용: 한 번 사고팔 때마다 편도 0.10%(사건 연구는 왕복 0.20%를 뺌).
- 표본 안(2004~2016)·표본 밖(2017~) 따로. 파라미터는 지은이 기본값 그대로(고르지 않음 → 과적합 없음).
  Supertrend는 파라미터 민감도 격자만 따로 보고.
- 비교: 단순 보유(같은 종목 동일 가중), 기존 Picker 성격의 간단한 기준(200일선 위, RSI14<30, 12-1 모멘텀).
- 추가 정보 확인: 날짜별 횡단면 순위 IC와, 기존 핵심 특징(12-1 모멘텀·200일선 거리·RSI14)을 빼고 남은 부분 IC.
- 한계: 지금 S&P 500·상위 100 구성 종목만(생존 편향) — 절대 수익은 부풀고, 지표 사이 '상대 비교'가 주 목적.

지표(원문 Pine 소스는 사이트에서 받지 못해 각 페이지에 적힌 계산 설명대로 다시 짬 — 결과에 '설명 기준 재구현'으로 표시)
 1 vacci   RedK DualTF Volume-Accelerated CCI — 거래량 가중 CCI(20, HLC3) + 주봉 CCI 맥락, 둘 다 0 위면 '정렬'
 2 kalman  Innovation Adaptive Kalman Filter Oscillator(jdehorty) — 예측 오차(innovation)로 '이상 움직임'(2.05배) 표시
 3 ttr     Trend Target Ribbon [BOSWaves] — ALMA(34) 기울기/ATR > 0.08 이고 종가가 ALMA ± 0.65σ 밴드 밖이면 추세 전환
 4 rsmk    TASC 2026.10 Katsanos 저위험 ETF 전략 — SPY 대비 상대강도(RSMK) 강세 속 눌림(RSI10<35) 매수, 30일·+25%·RSMK<−3 청산
 5 volctl  Vol-Control Fund Positioning(EdgeTools) — 변동성 목표 펀드 4종의 추정 주식 비중 백분위(시장 전체, SPY)
 6 dpr     Dual-Phase Reversal by DGT — 4봉 전 종가 비교 9카운트(모멘텀 소진) → 13카운트(최종 소진)
 7 st      Supertrend Parameter Sensitivity [LuxAlgo] — Supertrend(10,3) + 격자(ATR 7~14 × 배수 2~4)
"""
import argparse, datetime as dt, json, math, os, sys, time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'core', 'data'))

COST = 0.001          # 편도
SPLIT = '2017-01-01'  # 표본 밖 시작
HZ = (5, 20, 60)


# ───────────── 자료 ─────────────
def load(tickers, since, local=None):
    """{t: DataFrame(o,h,l,c,v) 조정가 기준}. local이면 chart/data/t 320봉(코드 점검용)."""
    out = {}
    if local:
        for t in tickers:
            p = os.path.join(ROOT, 'chart', 'data', 't', t + '.json')
            if not os.path.exists(p):
                continue
            ch = json.load(open(p))['chart']
            df = pd.DataFrame({'o': ch['o'], 'h': ch['h'], 'l': ch['l'], 'c': ch['c'], 'v': ch['v']},
                              index=pd.to_datetime(ch['t'], unit='s' if isinstance(ch['t'][0], (int, float)) else None))
            df.index = df.index.normalize()
            out[t] = df.dropna()
        return out
    import prices
    res = prices.get_daily(tickers, since=since, app='tvpicks', allow_fetch=True, workers=8)
    for t, rows in res.items():
        if not rows or len(rows) < 300:
            continue
        df = pd.DataFrame(rows)
        df['date'] = pd.to_datetime(df['date'])
        df = df.set_index('date').sort_index()
        for k in ('open', 'high', 'low', 'close', 'adjclose', 'volume'):
            df[k] = pd.to_numeric(df[k], errors='coerce')
        df = df.dropna(subset=['open', 'high', 'low', 'close'])
        f = (df['adjclose'] / df['close']).fillna(1.0)
        out[t] = pd.DataFrame({'o': df['open'] * f, 'h': df['high'] * f, 'l': df['low'] * f,
                               'c': df['adjclose'].fillna(df['close']), 'v': df['volume'].fillna(0)})
        out[t] = out[t][(out[t][['o', 'h', 'l', 'c']] > 0).all(axis=1)]
    return out


# ───────────── 공통 도구 ─────────────
def ema(x, n):
    return x.ewm(span=n, adjust=False).mean()


def rma(x, n):
    return x.ewm(alpha=1.0 / n, adjust=False).mean()


def atr(d, n=14):
    pc = d['c'].shift()
    tr = pd.concat([d['h'] - d['l'], (d['h'] - pc).abs(), (d['l'] - pc).abs()], axis=1).max(axis=1)
    return rma(tr, n)


def rsi(c, n=14):
    ch = c.diff()
    up, dn = rma(ch.clip(lower=0), n), rma((-ch).clip(lower=0), n)
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def alma(x, n=34, offset=0.85, sigma=6):
    m = offset * (n - 1); s = n / sigma
    w = np.exp(-((np.arange(n) - m) ** 2) / (2 * s * s)); w /= w.sum()
    return x.rolling(n).apply(lambda a: float(np.dot(a, w)), raw=True)


# ───────────── 1 VA-CCI ─────────────
def va_cci(h, l, c, v, n=20):
    tp = (h + l + c) / 3
    vv = v.where(v > 0, 1.0)
    vw = (tp * vv).rolling(n).sum() / vv.rolling(n).sum()
    # 거래량 가중 평균 절대 편차(창 안 각 봉과 지금 평균의 차이)
    tpa, va = tp.to_numpy(), vv.to_numpy(); vwa = vw.to_numpy()
    md = np.full(len(tp), np.nan)
    for i in range(n - 1, len(tp)):
        a, w = tpa[i - n + 1:i + 1], va[i - n + 1:i + 1]
        md[i] = np.sum(np.abs(a - vwa[i]) * w) / np.sum(w)
    return (tp - vw) / (0.015 * pd.Series(md, index=tp.index).replace(0, np.nan))


def ind_vacci(d):
    cci = va_cci(d['h'], d['l'], d['c'], d['v'])
    w = d.resample('W-FRI').agg({'h': 'max', 'l': 'min', 'c': 'last', 'v': 'sum'}).dropna()
    wc = va_cci(w['h'], w['l'], w['c'], w['v'])
    # 끝난 주의 값만: 그 주 금요일 값 → 다음 주 첫날부터. 주 마지막 거래일 종가에 이미 알 수 있으므로 그 날짜에 붙이고 앞으로 채움
    last_day = d['c'].groupby(d.index.to_period('W-FRI')).apply(lambda s: s.index[-1])
    wc.index = wc.index.to_period('W-FRI')
    wmap = pd.Series(wc.values, index=[last_day.get(p) for p in wc.index]).dropna() if len(wc) else pd.Series(dtype=float)
    wmap = wmap[wmap.index.notna()]
    wctx = wmap.reindex(d.index).ffill()
    align = ((cci > 0) & (wctx > 0)).astype(float)
    ev = (align.diff() == 1)
    return {'state': align, 'event_up': ev, 'score': cci.clip(-300, 300) / 100 + wctx.clip(-300, 300) / 100}


# ───────────── 2 Kalman innovation ─────────────
def ind_kalman(d, smooth=20, look=50, thr=2.05, damp=0.05):
    # F=[[1,1],[0,1]]·H=[1,0]인 2×2 행렬 계산을 실수로 풀어 씀(12/23 chart-daily 시간 초과 — 봉마다 작은 넘파이 행렬을 만들어 전체의 1/4을 씀).
    # 곱하고 더하는 차례를 행렬식과 같게 둬 값이 같다 — tests/speed_same.py가 옛 행렬판과 견준다.
    z = np.log(d['c'].to_numpy())
    n = len(z); zl = z.tolist(); x0, x1 = zl[0], 0.0
    p00, p01, p10, p11 = 1.0, 0.0, 0.0, 1.0
    q = 1.0 / (smooth ** 2)
    innov = np.zeros(n); flag = np.zeros(n); slope = np.zeros(n)
    r0 = float(np.var(np.diff(z[:look + 1]))) if n > look + 1 else 1e-4
    R = r0
    for i in range(n):
        x0 = x0 + x1                                              # x = F x
        t00, t01 = p00 + p10, p01 + p11                           # P = F P F' + q R [[¼,½],[½,1]]
        p00, p01, p10, p11 = (t00 + t01) + q * R * 0.25, t01 + q * R * 0.5, (p10 + p11) + q * R * 0.5, p11 + q * R
        e = zl[i] - x0
        if i >= 10:
            w = innov[max(0, i - look):i]                         # 지난 e(최대 look개)의 평균·분산
            cen = np.add.reduce(w) / len(w); y = w - cen          # 추세 중심 맞추기
            base = float(np.add.reduce(y * y) / len(w)); cen = float(cen)
        else:
            base, cen = r0, 0.0
        unusual = abs(e - cen) > thr * math.sqrt(max(base, 1e-12))
        Rt = base + (damp * e * e if unusual else 0.0)
        S = max(p00 + Rt, 1e-12); k0, k1 = p00 / S, p10 / S
        x0 = x0 + k0 * e; x1 = x1 + k1 * e
        g = 1.0 - k0                                              # P = (I − K H) P
        p00, p01, p10, p11 = g * p00, g * p01, -k1 * p00 + p10, -k1 * p01 + p11
        innov[i] = e; flag[i] = np.sign(e) if unusual else 0; slope[i] = x1
        R = base
    idx = d.index
    fl = pd.Series(flag, index=idx)
    return {'state': (pd.Series(slope, index=idx) > 0).astype(float),
            'event_up': fl > 0, 'event_dn': fl < 0,
            'score': pd.Series(innov, index=idx) / pd.Series(innov, index=idx).rolling(look).std()}


# ───────────── 3 Trend Target Ribbon ─────────────
def ind_ttr(d, n=34, conf=0.65, mins=0.08, dev=20):
    a = alma(d['c'], n); at = atr(d, 14)
    sl = (a - a.shift(1)) / at
    sd = d['c'].rolling(dev).std()
    up = (sl > mins) & (d['c'] > a + conf * sd)
    dn = (sl < -mins) & (d['c'] < a - conf * sd)
    st = pd.Series(np.where(up, 1.0, np.where(dn, 0.0, np.nan)), index=d.index).ffill().fillna(0.0)
    return {'state': st, 'event_up': st.diff() == 1, 'event_dn': st.diff() == -1, 'score': sl}


# ───────────── 4 Katsanos RSMK (stock vs SPY) ─────────────
def ind_rsmk(d, spy, rsbars=35):
    s = spy['c'].reindex(d.index).ffill()
    lr = np.log(d['c'] / s)
    rs = 100 * ema(lr - lr.shift(rsbars), 4)
    r10 = rsi(d['c'], 10)
    e5, s15 = ema(d['c'], 5), d['c'].rolling(15).mean()
    roc6 = s / s.shift(6) - 1
    corr = d['c'].pct_change().rolling(60).corr(s.pct_change())
    dv = (d['c'] * d['v']).rolling(5).mean()
    entry = ((rs > rs.rolling(50).mean()) & (rs > 3) & (rs >= rs.rolling(4).max()) &
             (r10.rolling(20).min() < 35) & (r10 > r10.shift(3)) & (rs < 25) & (e5 > s15.shift(5)) &
             (((roc6 > -0.06) & (corr > 0.3)) | ((roc6 < -0.06) & (corr < -0.3))) & (dv > 1e7))
    # 보유 상태: 들어간 뒤 30일·+25%·(상관>0.5 이고 RSMK가 −3 아래로) 중 먼저
    c = d['c'].to_numpy(); en = entry.to_numpy(); rsa = rs.to_numpy(); co = corr.to_numpy()
    st = np.zeros(len(c)); hold = 0; px = 0.0
    for i in range(1, len(c)):
        if hold:
            hold += 1
            if hold > 30 or c[i] >= px * 1.25 or (co[i] > 0.5 and rsa[i] < -3 <= rsa[i - 1]):
                hold = 0
            else:
                st[i] = 1
        elif en[i]:
            hold, px, st[i] = 1, c[i], 1
    return {'state': pd.Series(st, index=d.index), 'event_up': entry & ~entry.shift(1, fill_value=False), 'score': rs}


# ───────────── 5 Vol-control 펀드 비중(시장) ─────────────
def ind_volctl(spy, ief, target=0.10, cap=1.5, lag=2):
    r = np.log(spy['c']).diff()
    v1 = np.sqrt(np.maximum((r ** 2).ewm(alpha=0.06, adjust=False).mean(), (r ** 2).ewm(alpha=0.03, adjust=False).mean()) * 252)
    v2 = np.sqrt((r ** 2).rolling(21).mean() * 252)
    v3 = np.sqrt((r ** 2).rolling(63).mean() * 252)
    b = np.log(ief['c'].reindex(spy.index).ffill()).diff()
    pr = 0.6 * r + 0.4 * b
    v4 = np.sqrt((pr ** 2).rolling(63).mean() * 252)
    ex = [(target / v).clip(upper=cap) for v in (v1, v2, v3)] + [(target / v4).clip(upper=cap) * 0.6]
    e = pd.concat(ex, axis=1).mean(axis=1).shift(lag)
    pct = e.rolling(1260, min_periods=min(504, len(e) // 2)).apply(lambda a: (a[:-1] < a[-1]).mean() * 100, raw=True)
    return e, pct


# ───────────── 6 Dual-Phase(9·13) ─────────────
def ind_dpr(d):
    c, l, h = d['c'].to_numpy(), d['l'].to_numpy(), d['h'].to_numpy(); n = len(c)
    bs = np.zeros(n, int); ss = np.zeros(n, int)
    b9 = np.zeros(n, bool); s9 = np.zeros(n, bool); b13 = np.zeros(n, bool); s13 = np.zeros(n, bool)
    bcd = scd = -1
    for i in range(4, n):
        bs[i] = bs[i - 1] + 1 if c[i] < c[i - 4] else 0
        ss[i] = ss[i - 1] + 1 if c[i] > c[i - 4] else 0
        if bs[i] == 9: b9[i] = True; bcd = 0; scd = -1
        if ss[i] == 9: s9[i] = True; scd = 0; bcd = -1
        if bcd >= 0 and i >= 2 and c[i] <= l[i - 2]:
            bcd += 1
            if bcd == 13: b13[i] = True; bcd = -1
        if scd >= 0 and i >= 2 and c[i] >= h[i - 2]:
            scd += 1
            if scd == 13: s13[i] = True; scd = -1
    I = d.index
    return {'b9': pd.Series(b9, I), 's9': pd.Series(s9, I), 'b13': pd.Series(b13, I), 's13': pd.Series(s13, I),
            'score': pd.Series(ss - bs, I).astype(float)}


# ───────────── 7 Supertrend ─────────────
def supertrend(d, n=10, m=3.0):
    a = atr(d, n).to_numpy(); hl2 = ((d['h'] + d['l']) / 2).to_numpy(); c = d['c'].to_numpy()
    up, dn = hl2 - m * a, hl2 + m * a
    st = np.zeros(len(c)); fu, fd = up.copy(), dn.copy(); trend = 1
    for i in range(1, len(c)):
        fu[i] = max(up[i], fu[i - 1]) if c[i - 1] > fu[i - 1] else up[i]
        fd[i] = min(dn[i], fd[i - 1]) if c[i - 1] < fd[i - 1] else dn[i]
        if trend == -1 and c[i] > fd[i - 1]: trend = 1
        elif trend == 1 and c[i] < fu[i - 1]: trend = -1
        st[i] = 1.0 if trend == 1 else 0.0
    return pd.Series(st, index=d.index)


# ═════════════ GPT(아스트라 6.3) 쪽 후보 — 2차 (20261213-gpt-tvpicks-select) ═════════════
def ind_ci(d, n=15):
    """Katsanos Congestion Index: ROC(n) / (n일 고저 범위 / 저가) → EMA3. 방향 효율."""
    hn, ln = d['h'].rolling(n).max(), d['l'].rolling(n).min()
    roc = 100 * (d['c'] / d['c'].shift(n - 1) - 1)
    ci = ema(roc / ((hn - ln) / (ln + 0.01) + 1e-6), 3)
    return {'score': ci, 'event_up': (ci > 0) & (ci.shift() <= 0), 'event_dn': (ci < 0) & (ci.shift() >= 0)}


def ind_gaps(d, min_gap=0.01, keep=252):
    """미충전 갭: 상승 갭 [C(t-1),O(t)] 위쪽부터 저가로 메움, 하락 갭은 고가로. 점수 = (가격 아래 상승 갭 잔여 − 위 하락 갭 잔여)/ATR20.
    사건 = 1%↑ 갭이 5일 뒤에도 절반 이상 남음(상승 hold_up / 하락 hold_dn)."""
    o, h, l, c = (d[k].to_numpy() for k in ('o', 'h', 'l', 'c'))
    a = atr(d, 20).to_numpy(); n = len(c)
    G = []   # [lo, hi, born, kind(+1/-1), w0]
    sc = np.full(n, np.nan); hu = np.zeros(n, bool); hd = np.zeros(n, bool)
    for i in range(1, n):
        if o[i] > c[i - 1] * (1 + min_gap): G.append([c[i - 1], o[i], i, 1, o[i] - c[i - 1]])
        elif o[i] < c[i - 1] * (1 - min_gap): G.append([o[i], c[i - 1], i, -1, c[i - 1] - o[i]])
        keepG = []
        up = dn = 0.0
        for g in G:
            if g[3] == 1: g[1] = min(g[1], l[i])      # 상승 갭은 내려와 메움
            else: g[0] = max(g[0], h[i])               # 하락 갭은 올라와 메움
            if g[1] - g[0] <= 0 or i - g[2] > keep:
                continue
            if i - g[2] == 5 and (g[1] - g[0]) >= 0.5 * g[4]:
                if g[3] == 1: hu[i] = True
                else: hd[i] = True
            if g[3] == 1: up += g[1] - g[0]
            else: dn += g[1] - g[0]
            keepG.append(g)
        G = keepG
        if a[i] > 0: sc[i] = (up - dn) / a[i]
    I = d.index
    return {'score': pd.Series(sc, I), 'hold_up': pd.Series(hu, I), 'hold_dn': pd.Series(hd, I)}


def ind_vama(d, sample=100, n=20, fct=0.67):
    """Arms 거래량 단위 이동평균: 목표량 Q = n × (100일 평균 거래량 × 0.67)을 지금부터 거슬러 채움(마지막 봉은 일부만)."""
    v = d['v'].to_numpy(float); c = d['c'].to_numpy(float); N = len(c)
    Q = (pd.Series(v).rolling(sample).mean() * fct * n).to_numpy()
    cv = np.concatenate([[0], np.cumsum(v)]); cpv = np.concatenate([[0], np.cumsum(v * c)])
    out = np.full(N, np.nan)
    for i in range(N):
        q = Q[i]
        if not np.isfinite(q) or q <= 0: continue
        tgt = cv[i + 1] - q                       # 누적이 이 값 아래로 내려가는 자리 k: v[k..i] 합 >= q
        k = np.searchsorted(cv, tgt, side='right') - 1
        if k < 0: continue
        full = cpv[i + 1] - cpv[k + 1]; got = cv[i + 1] - cv[k + 1]
        out[i] = (full + (q - got) * c[k]) / q
    vm = pd.Series(out, d.index); a = atr(d, 20)
    sc = (d['c'] - vm) / a
    return {'score': sc, 'event_up': (d['c'] > vm) & (d['c'].shift() <= vm.shift()), 'event_dn': (d['c'] < vm) & (d['c'].shift() >= vm.shift())}


def ind_tvi(d, per=(5, 10, 20, 40, 60, 120, 200)):
    """Trend Volatility Index: 여러 SMA 쌍의 평균 거리(Gini 평균차) / ATR20. 방향은 SMA20−SMA120 부호."""
    M = [d['c'].rolling(p).mean() for p in per]; K = len(M)
    tot = sum((M[i] - M[j]).abs() for i in range(K) for j in range(i + 1, K))
    tvi = 2 * tot / (K * (K - 1)) / atr(d, 20)
    sgn = np.sign(M[2] - M[5])
    pr = tvi.rolling(252, min_periods=126).rank(pct=True)
    ev = (pr >= 0.5) & (pr.shift(5) <= 0.2)
    return {'score': tvi * sgn, 'raw': tvi, 'event_up': ev & (sgn > 0), 'event_dn': ev & (sgn < 0)}


def ind_corr(d, spy, n=60):
    """시장 동행: 60일 일간 수익률 상관(순위상관 대신 순위 바꾼 뒤 피어슨 — 근사), 하락일만 상관(15일 이상). 점수 = −하락일 상관."""
    r = d['c'].pct_change(); m = spy['c'].reindex(d.index).ffill().pct_change()
    rr, mr = r.rolling(n).rank(), m.rolling(n).rank()
    rho = rr.rolling(n).corr(mr)
    mask = (m < 0).astype(float)
    x, y = r * mask, m * mask
    cnt = mask.rolling(n).sum()
    sx, sy, sxx, syy, sxy = x.rolling(n).sum(), y.rolling(n).sum(), (x * x).rolling(n).sum(), (y * y).rolling(n).sum(), (x * y).rolling(n).sum()
    cov = sxy / cnt - sx * sy / cnt ** 2
    dc = cov / np.sqrt((sxx / cnt - (sx / cnt) ** 2) * (syy / cnt - (sy / cnt) ** 2))
    dc = dc.where(cnt >= 15)
    return {'score': -dc, 'rho': rho}


def ind_tsv(d, n=18):
    """정규화 TSV = Σ V·ΔC / Σ V·|ΔC| (18일). 사건: 20일 신고가인데 NTSV가 직전 20일 최고보다 낮음(약세 엇갈림), 반대는 강세."""
    dc = d['c'].diff()
    nt = (d['v'] * dc).rolling(n).sum() / (d['v'] * dc.abs()).rolling(n).sum()
    hi = d['c'] >= d['c'].rolling(20).max(); lo = d['c'] <= d['c'].rolling(20).min()
    return {'score': nt, 'div_bear': hi & (nt < nt.shift(1).rolling(20).max()), 'div_bull': lo & (nt > nt.shift(1).rolling(20).min())}


def pivot_supertrend(d, pp=2, n=10, m=3.0):
    """Pivot Point Supertrend: 좌우 pp봉 피벗은 오른쪽 pp봉이 끝난 날에만 확정(룩어헤드 없음) → 중심선 (2·이전+P)/3 ± m·ATR."""
    h, l, c = d['h'].to_numpy(), d['l'].to_numpy(), d['c'].to_numpy(); a = atr(d, n).to_numpy(); N = len(c)
    center = np.nan; tu = td = np.nan; trend = 1; st = np.zeros(N)
    for i in range(2 * pp, N):
        j = i - pp; w = slice(j - pp, j + pp + 1)
        P = None
        if h[j] == h[w].max() and (h[w] == h[j]).sum() == 1: P = h[j]
        elif l[j] == l[w].min() and (l[w] == l[j]).sum() == 1: P = l[j]
        if P is not None: center = P if np.isnan(center) else (2 * center + P) / 3
        if np.isnan(center) or np.isnan(a[i]): continue
        up, dn = center - m * a[i], center + m * a[i]
        ptu, ptd = tu, td
        tu = max(up, ptu) if (not np.isnan(ptu) and c[i - 1] > ptu) else up
        td = min(dn, ptd) if (not np.isnan(ptd) and c[i - 1] < ptd) else dn
        if not np.isnan(ptd) and c[i] > ptd: trend = 1
        elif not np.isnan(ptu) and c[i] < ptu: trend = -1
        st[i] = 1.0 if trend == 1 else 0.0
    return pd.Series(st, index=d.index)


def quint_spread(P, sig, y='ex20', step=20):
    """날짜마다 점수 상위 20% − 하위 20% 평균 초과(비용 전), 겹치지 않게 step일마다. 달리 t값."""
    dates = sorted(P['date'].unique())[::step]
    Q = P[P['date'].isin(dates)].dropna(subset=[sig, y])
    out = {'is': [], 'oos': []}
    for dte, g in Q.groupby('date'):
        if len(g) < 50: continue
        q = g[sig].rank(pct=True)
        out['is' if dte < pd.Timestamp(SPLIT) else 'oos'].append(g[y][q > 0.8].mean() - g[y][q <= 0.2].mean())
    def s(a):
        a = np.array(a)
        return {'spread': round(float(a.mean() * 100), 3), 't': round(float(a.mean() / (a.std(ddof=1) / math.sqrt(len(a)))), 2), 'n': len(a)} if len(a) > 5 else None
    return {k: s(v) for k, v in out.items()}


# ───────────── 평가 ─────────────
def fwd_excess(d, spy, h):
    """t일 신호 → t+1 시가 진입 → t+h 종가. SPY 같은 구간을 뺀 초과 수익."""
    o1 = d['o'].shift(-1); ch = d['c'].shift(-h)
    so1 = spy['o'].reindex(d.index).shift(-1); sch = spy['c'].reindex(d.index).shift(-h)
    return (ch / o1 - 1) - (sch / so1 - 1)


def period(ix):
    return np.where(ix < pd.Timestamp(SPLIT), 'is', 'oos')


def summarize_events(rows):
    """rows: DataFrame(date, ex5, ex20, ex60, base…) — 월별 평균 → 월 단위 t값(겹침·종목 간 상관 줄임)."""
    out = {}
    for per in ('is', 'oos'):
        r = rows[rows['per'] == per]
        if len(r) < 30:
            out[per] = {'n': int(len(r))}
            continue
        o = {'n': int(len(r))}
        for h in HZ:
            k = f'ex{h}'
            rr = r.dropna(subset=[k])
            x = rr[k] - 0.002                      # 왕복 비용
            mm = x.groupby(rr['date'].dt.to_period('M')).mean()
            se = mm.std(ddof=1) / math.sqrt(len(mm)) if len(mm) > 2 else np.nan
            o[f'm{h}'] = round(float(x.mean() * 100), 3)
            o[f'hit{h}'] = round(float((x > 0).mean() * 100), 1)
            o[f't{h}'] = round(float(mm.mean() / se), 2) if se and se > 0 else None
            o[f'lift{h}'] = round(float((rr[k].mean() - rr[f'b{h}'].mean()) * 100), 3)  # 같은 종목·같은 구간 아무 날 대비(비용 전)
        out[per] = o
    return out


def port_stats(ret, expo=None):
    ret = ret.dropna()
    if len(ret) < 50:
        return None
    eq = (1 + ret).cumprod()
    yrs = len(ret) / 252
    cagr = eq.iloc[-1] ** (1 / yrs) - 1
    vol = ret.std() * math.sqrt(252)
    mdd = (eq / eq.cummax() - 1).min()
    o = {'cagr': round(cagr * 100, 2), 'vol': round(vol * 100, 2), 'sharpe': round(ret.mean() / ret.std() * math.sqrt(252), 2) if ret.std() > 0 else None,
         'mdd': round(mdd * 100, 2), 'calmar': round(cagr / abs(mdd), 2) if mdd < 0 else None}
    if expo is not None:
        o['expo'] = round(float(expo.reindex(ret.index).mean() * 100), 1)
    return o


def ic_table(panel, sig, ctrl, step=20):
    """날짜별 횡단면 스피어만 IC(신호 vs 20일 초과)와 통제 뒤 부분 IC. step일마다 표본(겹침 없음)."""
    dates = sorted(panel['date'].unique())[::step]
    P = panel[panel['date'].isin(dates)]
    res = {'is': [], 'oos': []}; part = {'is': [], 'oos': []}
    for dte, g in P.groupby('date'):
        g = g.dropna(subset=[sig, 'ex20'] + ctrl)
        if len(g) < 50:
            continue
        rk = g[[sig, 'ex20'] + ctrl].rank()
        per = 'is' if dte < pd.Timestamp(SPLIT) else 'oos'
        res[per].append(rk[sig].corr(rk['ex20']))
        X = np.column_stack([np.ones(len(rk))] + [rk[c].to_numpy() for c in ctrl])
        beta, *_ = np.linalg.lstsq(X, rk[sig].to_numpy(), rcond=None)
        resid = rk[sig].to_numpy() - X @ beta
        part[per].append(np.corrcoef(resid, rk['ex20'].to_numpy())[0, 1])
    def s(a):
        a = np.array([x for x in a if np.isfinite(x)])
        return {'ic': round(float(a.mean()), 4), 't': round(float(a.mean() / (a.std(ddof=1) / math.sqrt(len(a)))), 2), 'n': len(a)} if len(a) > 5 else None
    return {per: {'ic': s(res[per]), 'partial': s(part[per])} for per in ('is', 'oos')}


def incremental(P, ev, y='ex60', ctrl=('rsi', 'dist', 'mom', 'vol', 'r30', 'r70')):
    """사건 더미의 '추가' 효과: y(비용 전 SPY 초과) ~ 1 + 사건 + 기존 특징. 달 단위 군집 표준오차. 사건 날만이 아니라 모든 날이 표본."""
    out = {}
    for per in ('is', 'oos'):
        Q = P[(P['date'] < pd.Timestamp(SPLIT)) if per == 'is' else (P['date'] >= pd.Timestamp(SPLIT))]
        Q = Q.dropna(subset=[y, 'e_' + ev] + list(ctrl))
        if Q['e_' + ev].sum() < 100:
            out[per] = None; continue
        X = np.column_stack([np.ones(len(Q)), Q['e_' + ev].to_numpy()] + [Q[c].to_numpy() for c in ctrl])
        Y = Q[y].to_numpy()
        XtX = np.linalg.pinv(X.T @ X); b = XtX @ X.T @ Y; u = Y - X @ b
        g = Q['date'].dt.to_period('M').to_numpy()
        S = pd.DataFrame(X * u[:, None]).groupby(g).sum().to_numpy()   # 달마다 Σ x·u
        meat = S.T @ S
        se = np.sqrt(np.diag(XtX @ meat @ XtX))
        out[per] = {'coef': round(float(b[1] * 100), 3), 't': round(float(b[1] / se[1]), 2), 'n_ev': int(Q['e_' + ev].sum())}
    return out


def main():
    global SPLIT
    ap = argparse.ArgumentParser()
    ap.add_argument('--since', default='2004-01-01')
    ap.add_argument('--max', type=int, default=0)
    ap.add_argument('--local', action='store_true', help='chart/data/t 320봉으로 코드만 점검')
    ap.add_argument('--out', default=os.path.join(ROOT, 'chart', 'db', 'tvpicks'))
    ap.add_argument('--warm', type=int, default=250)
    ap.add_argument('--split', default=SPLIT)
    ap.add_argument('--robust', action='store_true', help='3차: 남은 두 신호 강건성 검증만')
    a = ap.parse_args()
    SPLIT = a.split
    W = a.warm
    t0 = time.time()
    U = json.load(open(os.path.join(ROOT, 'chart', 'db', 'universe.json')))
    tick = [x['t'] for x in U['list'] if not x.get('auto')]
    if a.max:
        tick = tick[:a.max]
    data = load(tick + ['SPY', 'IEF'], a.since, local=a.local)
    spy = data.pop('SPY'); ief = data.pop('IEF', None)
    if ief is None:
        ief = spy.copy(); ief[:] = np.nan
    print('종목', len(data), '기간', spy.index[0].date(), '~', spy.index[-1].date(), file=sys.stderr)
    if a.robust:
        robust(data, spy, {x['t']: x.get('sector', '?') for x in U['list']}, W, a.out)
        print('끝 robust', round(time.time() - t0), '초', file=sys.stderr)
        return

    ev_rows = {k: [] for k in ('vacci_up', 'kalman_up', 'kalman_dn', 'ttr_up', 'ttr_dn', 'rsmk_up', 'dpr_b9', 'dpr_s9', 'dpr_b13', 'dpr_s13', 'base_rsi30', 'st_up', 'st_dn',
                                 'ci_up', 'ci_dn', 'gap_hold_up', 'gap_hold_dn', 'vama_up', 'vama_dn', 'tvi_up', 'tvi_dn', 'tsv_bear', 'tsv_bull', 'pps_up', 'pps_dn')}
    states = {k: {} for k in ('bh', 'sma200', 'vacci', 'kalman', 'ttr', 'rsmk', 'st', 'pps')}
    grid = [(n, m) for n in (7, 10, 14) for m in (2.0, 3.0, 4.0)]
    gstate = {g: {} for g in grid}
    oo = {}
    panel = []
    for t, d in data.items():
        if len(d) < W + 150:
            continue
        d = d[~d.index.duplicated()]
        oret = d['o'].shift(-1) / d['o'] - 1         # 결정(t 종가) → 보유 t+1 시가 ~ t+2 시가: pos.shift(1) × 이 값의 shift(-1)
        oo[t] = oret
        ex = {h: fwd_excess(d, spy, h) for h in HZ}
        base = {h: ex[h] for h in HZ}
        sig = {}
        try:
            v = ind_vacci(d); k = ind_kalman(d); tr = ind_ttr(d); rk = ind_rsmk(d, spy); dp = ind_dpr(d); stt = supertrend(d)
            ci = ind_ci(d); gp = ind_gaps(d); vm = ind_vama(d); tv = ind_tvi(d); co = ind_corr(d, spy); ts = ind_tsv(d); pps = pivot_supertrend(d)
        except Exception as e:
            print('건너뜀', t, e, file=sys.stderr); continue
        sma = (d['c'] > d['c'].rolling(200).mean()).astype(float)
        r14 = rsi(d['c'], 14)
        evs = {'vacci_up': v['event_up'], 'kalman_up': k['event_up'], 'kalman_dn': k['event_dn'], 'ttr_up': tr['event_up'],
               'ttr_dn': tr['event_dn'], 'rsmk_up': rk['event_up'], 'dpr_b9': dp['b9'], 'dpr_s9': dp['s9'], 'dpr_b13': dp['b13'],
               'dpr_s13': dp['s13'], 'base_rsi30': (r14 < 30) & (r14.shift() >= 30), 'st_up': stt.diff() == 1, 'st_dn': stt.diff() == -1,
               'ci_up': ci['event_up'], 'ci_dn': ci['event_dn'], 'gap_hold_up': gp['hold_up'], 'gap_hold_dn': gp['hold_dn'],
               'vama_up': vm['event_up'], 'vama_dn': vm['event_dn'], 'tvi_up': tv['event_up'], 'tvi_dn': tv['event_dn'],
               'tsv_bear': ts['div_bear'], 'tsv_bull': ts['div_bull'], 'pps_up': pps.diff() == 1, 'pps_dn': pps.diff() == -1}
        bmean = {h: base[h].groupby(period(d.index)).transform('mean') for h in HZ}
        for name, e in evs.items():
            e = e.fillna(False).astype(bool)
            e.iloc[:W] = False      # 지표가 자리 잡기 전 1년 버림
            ix = e[e].index
            if len(ix) == 0:
                continue
            ev_rows[name].append(pd.DataFrame({'date': ix, 'per': period(ix), 't': t,
                                               **{f'ex{h}': ex[h].reindex(ix).to_numpy() for h in HZ},
                                               **{f'b{h}': bmean[h].reindex(ix).to_numpy() for h in HZ}}))
        for name, s in (('bh', pd.Series(1.0, index=d.index)), ('sma200', sma), ('vacci', v['state']), ('kalman', k['state']),
                        ('ttr', tr['state']), ('rsmk', rk['state']), ('st', stt), ('pps', pps)):
            s = s.copy(); s.iloc[:W] = np.nan
            states[name][t] = s
        for g in grid:
            s = supertrend(d, *g); s.iloc[:W] = np.nan; gstate[g][t] = s
        mom = d['c'].shift(21) / d['c'].shift(252) - 1
        dist = d['c'] / d['c'].rolling(200).mean() - 1
        vol20 = d['c'].pct_change().rolling(20).std()
        panel.append(pd.DataFrame({'date': d.index, 't': t, 'ex20': ex[20].to_numpy(), 'ex60': ex[60].to_numpy(), 'vol': vol20.to_numpy(),
                                   'r30': (r14 < 30).astype(float).to_numpy(), 'r70': (r14 > 70).astype(float).to_numpy(),
                                   **{'e_' + k: evs[k].fillna(False).astype(float).to_numpy() for k in evs}, 'mom': mom.to_numpy(), 'dist': dist.to_numpy(),
                                   'rsi': r14.to_numpy(), 'vacci': v['score'].to_numpy(), 'kalman': k['score'].to_numpy(),
                                   'ttr': tr['score'].to_numpy(), 'rsmk': rk['score'].to_numpy(), 'dpr': dp['score'].to_numpy(),
                                   'ci': ci['score'].to_numpy(), 'gap': gp['score'].to_numpy(), 'vama': vm['score'].to_numpy(), 'tvi': tv['score'].to_numpy(),
                                   'tvi_raw': tv['raw'].to_numpy(), 'dcorr': co['score'].to_numpy(), 'tsv': ts['score'].to_numpy()}))

    R = {'asof': spy.index[-1].date().isoformat(), 'since': a.since, 'n_tickers': len(oo), 'split': SPLIT, 'cost_oneway': COST,
         'note': '지금 구성 종목(생존 편향) · 신호 t 종가 → t+1 시가 체결 · 원문 Pine 대신 설명 기준 재구현 · 2차: GPT 후보 7개 합침, 주 검정 20일 사전 고정, 채택 기준 |t|≥3(다중검정)', 'events': {}, 'states': {}, 'grid': {}, 'ic': {}}
    for name, L in ev_rows.items():
        if L:
            R['events'][name] = summarize_events(pd.concat(L, ignore_index=True))

    O = pd.DataFrame(oo)
    def strat(stmap):
        S = pd.DataFrame(stmap).reindex(O.index)
        pos = S.shift(1)                                  # t 종가 결정 → t+1 시가부터 보유
        valid = pos.notna() & O.shift(-1).notna()
        r = (pos * O.shift(-1)).where(valid)               # 보유 구간 t+1 시가 → t+2 시가
        turn = S.diff().abs().shift(1).where(valid).fillna(0)
        net = r - turn * COST
        port = net.sum(axis=1) / valid.sum(axis=1).replace(0, np.nan)   # 종목 동일 가중(빠진 돈은 현금 0%)
        expo = pos.where(valid).sum(axis=1) / valid.sum(axis=1).replace(0, np.nan)
        return port, expo
    for name, stmap in states.items():
        p, e = strat(stmap)
        R['states'][name] = {per: port_stats(p[m], e[m]) for per, m in (('is', p.index < SPLIT), ('oos', p.index >= SPLIT))}
    for g, stmap in gstate.items():
        p, e = strat(stmap)
        R['grid'][f'{g[0]}x{g[1]:g}'] = {per: port_stats(p[m], e[m]) for per, m in (('is', p.index < SPLIT), ('oos', p.index >= SPLIT))}

    # 시장 전체: vol-control 비중 백분위 구간별 SPY 앞으로 20·60일 수익·최대 낙폭
    ex_, pct = ind_volctl(spy, ief)
    c = spy['c']
    f20, f60 = c.shift(-20) / c - 1, c.shift(-60) / c - 1
    fdd = pd.Series([(c.iloc[i + 1:i + 61].min() / c.iloc[i] - 1) if i + 61 <= len(c) else np.nan for i in range(len(c))], index=c.index)
    zone = pd.cut(pct, [-1, 10, 90, 101], labels=['낮음(≤10)', '보통', '높음(≥90)'])
    vt = {}
    for per, m in (('is', c.index < SPLIT), ('oos', c.index >= SPLIT)):
        g = pd.DataFrame({'z': zone[m], 'f20': f20[m], 'f60': f60[m], 'dd': fdd[m]}).dropna()
        vt[per] = {str(z): {'n': int(len(x)), 'f20': round(x['f20'].mean() * 100, 2), 'f60': round(x['f60'].mean() * 100, 2),
                            'dd60': round(x['dd'].mean() * 100, 2), 'dd60_bad': round((x['dd'] < -0.10).mean() * 100, 1)}
                   for z, x in g.groupby('z', observed=True)}
    R['volctl'] = vt
    R['volctl_now'] = {'expo': round(float(ex_.iloc[-1]) * 100, 1) if np.isfinite(ex_.iloc[-1]) else None,
                       'pct': round(float(pct.iloc[-1]), 1) if np.isfinite(pct.iloc[-1]) else None}

    P = pd.concat(panel, ignore_index=True)
    R['quint'] = {}
    for s in ('vacci', 'kalman', 'ttr', 'rsmk', 'dpr', 'ci', 'gap', 'vama', 'tvi', 'dcorr', 'tsv', 'mom', 'dist', 'rsi'):
        ctrl = [x for x in ('mom', 'dist', 'rsi') if x != s]
        R['ic'][s] = ic_table(P, s, ctrl)
        R['quint'][s] = quint_spread(P, s)
    # TVI는 방향 없이 앞으로 20일 변동성(절대 초과) 예측도 — GPT 제안
    P['abs20'] = P['ex20'].abs()
    R['ic']['tvi_raw→|ex20|'] = ic_table(P.rename(columns={'ex20': '_x', 'abs20': 'ex20'}), 'tvi_raw', ['vol'])
    R['incr'] = {}
    for k in ev_rows:
        for y in ('ex20', 'ex60'):
            R['incr'][f'{k}|{y}'] = incremental(P, k, y)
    R['took_s'] = round(time.time() - t0)
    os.makedirs(a.out, exist_ok=True)
    json.dump(R, open(os.path.join(a.out, 'result.json' if not a.local else 'result_local.json'), 'w'), ensure_ascii=False, indent=1)
    print('끝', R['took_s'], '초', file=sys.stderr)



# ═════════════ 3차: 협의(Fable 위원) 요구 검증 — 남은 두 신호만 (python3 chart/tools/tvpicks.py --robust) ═════════════
def fe_reg(Q, y, ev, ctrl, cl):
    """날짜 고정효과(날짜마다 평균 빼기) OLS + 군집(cl 칸) 표준오차. 반환 (계수 %p, t, 사건 수)."""
    cols = [y, ev] + list(ctrl)
    Z = Q[cols] - Q.groupby('date')[cols].transform('mean')
    X = Z[[ev] + list(ctrl)].to_numpy(); Y = Z[y].to_numpy()
    XtX = np.linalg.pinv(X.T @ X); b = XtX @ X.T @ Y; u = Y - X @ b
    S = pd.DataFrame(X * u[:, None]).groupby(Q[cl].to_numpy()).sum().to_numpy()
    se = np.sqrt(np.diag(XtX @ (S.T @ S) @ XtX))
    return round(float(b[0] * 100), 3), round(float(b[0] / se[0]), 2), int(Q[ev].sum())


def robust(data, spy, sectors, W, out):
    rows = []
    for t, d in data.items():
        if len(d) < W + 150:
            continue
        d = d[~d.index.duplicated()]
        r14 = rsi(d['c'], 14); ret = d['c'].pct_change(); vol20 = ret.rolling(20).std()
        ts = ind_tsv(d); k = ind_kalman(d)
        tb = ts['div_bull'].fillna(False); kd = k['event_dn'].fillna(False)
        low20 = d['c'] <= d['c'].rolling(20).min()
        df = pd.DataFrame({'date': d.index, 't': t, 'sec': sectors.get(t, '?'),
                           'ex20': fwd_excess(d, spy, 20).to_numpy(), 'ex60': fwd_excess(d, spy, 60).to_numpy(),
                           'rsi': r14.to_numpy(), 'dist': (d['c'] / d['c'].rolling(200).mean() - 1).to_numpy(),
                           'mom': (d['c'].shift(21) / d['c'].shift(252) - 1).to_numpy(), 'vol': vol20.to_numpy(),
                           'r30': (r14 < 30).astype(float).to_numpy(), 'r70': (r14 > 70).astype(float).to_numpy(),
                           'low20': low20.astype(float).to_numpy(), 'drop2': (ret < -2 * vol20.shift()).astype(float).to_numpy(),
                           'tsv_bull': tb.astype(float).to_numpy(), 'tsv_bull_first': (tb & ~tb.shift(1, fill_value=False)).astype(float).to_numpy(),
                           'kalman_dn': kd.astype(float).to_numpy()})
        rows.append(df.iloc[W:])
    P = pd.concat(rows, ignore_index=True).dropna()
    P['q'] = P['date'].dt.to_period('Q').astype(str)
    P['h'] = (P['date'].dt.year.astype(str) + 'H' + ((P['date'].dt.month > 6) + 1).astype(str))
    P['yr'] = P['date'].dt.year
    for y in ('ex20', 'ex60'):   # 섹터 조정: 같은 날 같은 섹터 평균을 뺌
        P[y + 's'] = P[y] - P.groupby(['date', 'sec'])[y].transform('mean')
    base = ['rsi', 'dist', 'mom', 'vol', 'r30', 'r70']
    R = {'note': '날짜 고정효과 · 분기/반기 군집 · 대조군(20일 신저가·1일 −2σ 급락) · 사건 첫날만 · 섹터 조정 · 해마다 부호. 생존 편향(과거 구성 종목)은 자료가 없어 못 고침', 'tests': {}, 'years': {}}
    specs = {'tsv_bull': ['low20', 'drop2'], 'tsv_bull_first': ['low20', 'drop2'], 'kalman_dn': ['drop2', 'low20']}
    for ev, extra in specs.items():
        for y in ('ex20', 'ex60', 'ex20s', 'ex60s'):
            for per, m in (('is', P['date'] < pd.Timestamp(SPLIT)), ('oos', P['date'] >= pd.Timestamp(SPLIT))):
                Q = P[m]
                for cl in ('q', 'h'):
                    c, tv, n = fe_reg(Q, y, ev, base + extra, cl)
                    R['tests'][f'{ev}|{y}|{per}|{cl}'] = {'coef': c, 't': tv, 'n': n}
        yrs = {}
        for yr, Q in P.groupby('yr'):
            if Q[ev].sum() < 50: continue
            c, tv, n = fe_reg(Q, 'ex60', ev, base + extra, 'q')
            yrs[int(yr)] = {'coef': c, 't': tv, 'n': n}
        R['years'][ev] = yrs
        R['years'][ev + '_pos_share'] = round(sum(v['coef'] > 0 for v in yrs.values()) / max(1, len(yrs)), 2)
    os.makedirs(out, exist_ok=True)
    json.dump(R, open(os.path.join(out, 'result_robust.json'), 'w'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
