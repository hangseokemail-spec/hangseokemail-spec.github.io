"""Seok's Bridge 규칙 모델 중 Alpha·Spinnaker 로직 (Keel은 rules.py)
Alpha     : 성장 ETF 모멘텀 회전 — QQQ·SMH·XLK·XLY·XLC·SPY·IWM 중 1·3·6개월 평균 수익 상위 N개(플러스인 것만), 월말 교체.
            시장 관문: SPY가 150(또는 200)일선 아래면 주식 몫을 국채(6개월 추세 플러스)·현금으로, 월중에도 바로
Spinnaker : 두 속도 레버리지 — QQQ가 50일선 위면 1배, 150일선 위면 변동성 목표로 최대 2배(넘는 몫은 TQQQ). 아래면 국채·현금
            (반등 진입 rb: 20일 저점 +10%면 1배로 먼저 — 2007~ 검증에서 손해라 지금은 꺼 둠, 분기 재선택 후보에는 있음)
공통      : 고점 대비 낙폭 방어(경고·위험 단계), 비용 0.05%, 레버리지 ETF 보수·조달비
"""
import numpy as np, pandas as pd

TARGETS = {'Keel': (0.12, 0.15), 'Alpha': (0.15, 0.25), 'Spinnaker': (0.25, 0.40)}
COST, LEV_FEE, LEV_SPREAD, REARM = 0.0005, 0.0095, 0.005, 20
ROT_BROAD = ['QQQ', 'SPY', 'IWM', 'EFA', 'EEM', 'XLK', 'XLE', 'XLV', 'XLF', 'XLI', 'XLY', 'XLP', 'XLU', 'XLB', 'SMH', 'GLD']
ROT_NARROW = ['QQQ', 'SPY', 'IWM', 'EFA', 'EEM', 'GLD']
ROT_GROWTH = ['QQQ', 'SMH', 'XLK', 'XLY', 'XLC', 'SPY', 'IWM']


def prep(px, start='1999-03-10'):
    px = px.copy()
    px['IEF'] = px['IEF'].fillna(px['VFITX'] / px['VFITX'].loc[px['IEF'].first_valid_index()] * px['IEF'].dropna().iloc[0])
    px = px[px.index >= start]
    r = px.pct_change()
    cash = (px['^IRX'].ffill() / 100 / 252).shift(1).fillna(0)
    r['CASH'] = cash
    for L in (2, 3):
        r[f'QQQx{L}'] = L * r['QQQ'] - (L - 1) * (cash + LEV_SPREAD / 252) - LEV_FEE / 252
    return px, r.iloc[1:], cash.iloc[1:]


def month_end(idx):
    s = pd.Series(idx, idx)
    return s.groupby([idx.year, idx.month]).transform('max').eq(s).values


# ---------------- 세 로직: 그날 마감 기준 '원래 목표 비중'(방어 전) ----------------
def gate_series(px, p):
    """시장 관문: SPY가 n일선 위 +gb면 열고, -gb 아래면 닫음(그 사이는 어제 상태 유지 — 잦은 들락날락 방지)"""
    if not p.get('gate'):
        return pd.Series(True, px.index)
    spy = px['SPY']; m = spy.rolling(p['gate']).mean(); gb = p.get('gb', 0.0)
    st, out = True, []
    for a, b in zip(spy.values, m.values):
        if not np.isnan(b):
            if a > b * (1 + gb): st = True
            elif a < b * (1 - gb): st = False
        out.append(st)
    return pd.Series(out, px.index)


def alpha_weights(px, p):
    U = {'broad': ROT_BROAD, 'narrow': ROT_NARROW, 'growth': [c for c in ROT_GROWTH if c in px]}[p['uni']]
    P_ = px[U]; me = month_end(px.index)
    mom = sum(P_ / P_.shift(21 * m) - 1 for m in p['lb']) / len(p['lb'])
    ief_m = px['IEF'] / px['IEF'].shift(126) - 1
    sma = P_.rolling(p['stopma']).mean() if p.get('stopma') else None
    cols = U + ['IEF', 'CASH']
    W = pd.DataFrame(np.nan, px.index, cols)
    gate = gate_series(px, p)
    flip = (gate & ~gate.shift(1, fill_value=True)).values  # 관문이 다시 열린 날은 월말을 기다리지 않고 바로 고른다
    for i in np.where(me | flip)[0]:
        if i < 21 * max(p['lb']): continue
        m = mom.iloc[i].dropna(); m = m[m > 0].sort_values(ascending=False)[:p['N'] if gate.iloc[i] else 0]
        row = pd.Series(0.0, cols)
        for t in m.index: row[t] = 1 / p['N']
        rest = 1 - row.sum()
        if rest > 1e-9: row['IEF' if ief_m.iloc[i] > 0 else 'CASH'] += rest
        W.iloc[i] = row
    W = W.ffill().fillna(0.0); W.loc[W.sum(1) == 0, 'CASH'] = 1.0
    if p.get('gate'):  # 월중 시장 관문: SPY가 추세선 아래로 내려가면 주식 몫을 국채·현금으로(다시 올라오면 다음 월말에 복귀)
        g = gate.reindex(W.index).fillna(False)
        eq = [c for c in U if c != 'GLD']; cut = W[eq].sum(1).where(~g, 0)
        W.loc[~g, eq] = 0.0; W['CASH'] = W['CASH'] + cut
    if sma is not None:  # 월중 손절: 보유 종목이 자기 이동평균 아래로 내려가면 그 몫을 현금으로
        held = W[U] > 0; below = (P_ < sma) & held
        cut = W[U].where(below, 0).sum(1)
        W[U] = W[U].where(~below, 0); W['CASH'] = W['CASH'] + cut
    return W, me


def spin_weights(px, p):
    q = px['QQQ']; rq = q.pct_change()
    vol = rq.ewm(span=20).std() * np.sqrt(252)
    on = q > q.rolling(p['nf']).mean()
    if p.get('rb'):
        on = on | (q >= q.rolling(20).min() * 1.10)
    E = np.minimum(p['maxE'], p['tv'] / vol)
    if p.get('two'):  # 두 속도: 느린 추세(150일선) 위에서만 레버리지, 빠른 신호만 켜졌으면 1배 이하로 part만큼
        slow = q > q.rolling(150).mean() * 1.01
        E = E.where(slow, np.minimum(E, 1.0) * p['part'])
        on = on | slow
    ief_up = px['IEF'] > px['IEF'].rolling(150).mean()
    W = pd.DataFrame(0.0, px.index, ['QQQ', 'QQQx3', 'IEF', 'CASH'])
    b = ((E - 1) / 2).clip(0, 1); a = np.minimum(E, 1) - b
    W['QQQ'] = np.where(on, a, 0.0); W['QQQx3'] = np.where(on, b, 0.0)
    rest = 1 - W['QQQ'] - W['QQQx3']
    W['IEF'] = np.where(ief_up, rest, 0.0); W['CASH'] = np.where(ief_up, 0.0, rest)
    return W.fillna(0.0).assign(CASH=lambda x: x['CASH'] + (1 - x.sum(1)).clip(lower=0)), np.ones(len(px), bool)


MAKERS = {'Alpha': alpha_weights, 'Spinnaker': spin_weights}


# ---------------- 공통 시뮬레이터(낙폭 방어 포함) ----------------
def simulate(r, W, rebal, cap, g, band=0.05, detail=False):
    """W: 그날 마감에 정한 원래 목표 비중(다음 날 수익에 적용). g: warn, stop, m_warn, m_stop"""
    cols = list(W.columns); W = W.reindex(r.index).ffill().fillna(0.0)
    R = r.reindex(columns=cols).fillna(0.0).values; Wv = W.values
    ci = cols.index('CASH'); N = len(r)
    V = np.ones(N); peak = 1.0; guard = 0; re = 0
    w = np.zeros(len(cols)); w[ci] = 1.0
    G = np.zeros(N); WW = np.zeros((N, len(cols)))
    rb = np.asarray(rebal)
    for i in range(1, N):
        V[i] = V[i - 1] * (1 + w @ R[i])
        peak = max(peak, V[i]); dd = 1 - V[i] / peak
        g0 = guard
        if dd >= g['stop'] * cap: guard = 2; re = 0
        elif dd >= g['warn'] * cap and guard < 2: guard = 1
        risky = Wv[i].sum() - Wv[i][ci] > 0.05
        if guard:
            re = re + 1 if risky else 0
            if re >= REARM: guard = 0; peak = V[i]; re = 0
        mult = (1.0, g['m_warn'], g['m_stop'])[guard]
        nw = Wv[i] * mult; nw[ci] = Wv[i][ci] + (1 - mult) * (Wv[i].sum() - Wv[i][ci])
        if rb[i] or guard != g0 or np.abs(nw - w).sum() > band and (rb[i] or band < 1):
            if np.abs(nw - w).sum() > 1e-9:
                V[i] *= 1 - COST * np.abs(nw - w).sum(); w = nw
        G[i] = guard; WW[i] = w
    s = pd.Series(V, r.index)
    if detail:
        return s, pd.DataFrame(WW, r.index, cols), pd.Series(G, r.index)
    return s


def run(name, px, r, p, detail=False):
    W, me = MAKERS[name](px, p)
    if name == 'Alpha' and p.get('gate'):
        g = gate_series(px, p)
        me = me | (g & ~g.shift(1, fill_value=True)).values
    W = W.reindex(r.index)
    g = {k: p[k] for k in ('warn', 'stop', 'm_warn', 'm_stop')}
    band = 0.05 if name == 'Spinnaker' else 0.10
    # 월 리밸런싱 모델은 리밸런싱일·방어 단계 변화·월중 손절(비중이 크게 바뀔 때)에만 매매
    rebal = pd.Series(me, px.index).reindex(r.index).fillna(False).values
    return simulate(r, W, rebal, TARGETS[name][1], g, band=band, detail=detail)


def stats(s):
    yrs = (s.index[-1] - s.index[0]).days / 365.25
    cagr = (s.iloc[-1] / s.iloc[0]) ** (1 / yrs) - 1
    mdd = (1 - s / s.cummax()).max()
    return dict(cagr=cagr, mdd=mdd)
