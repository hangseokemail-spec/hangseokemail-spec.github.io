"""Seok's Bridge 목표 규칙 엔진 — Keel / Alpha / Spinnaker (2026-12-02 선생님 결정 목표)
규칙: 추세(이동평균) + 변동성 목표 + 낙폭 방어. 신호는 장 마감 기준, 다음 날 반영.
"""
import numpy as np, pandas as pd

TARGETS = {  # 목표 연수익률, 최대 낙폭 한도
    'Keel': (0.12, 0.15),
    'Alpha': (0.15, 0.25),
    'Spinnaker': (0.25, 0.40),
}

# 기본 설정(루프가 고쳐 나가는 값)
DEFAULTS = {
    'Keel':      dict(q=0.5, n=200, band=0.01, tv=0.10, maxE=0.8, lev=1.0, warn=0.4, stop=0.7, m_warn=0.5, m_stop=0.0),
    'Alpha':     dict(q=0.7, n=200, band=0.01, tv=0.16, maxE=1.0, lev=1.0, warn=0.5, stop=0.8, m_warn=0.5, m_stop=0.0),
    'Spinnaker': dict(q=1.0, n=200, band=0.01, tv=0.25, maxE=2.0, lev=2.0, warn=0.5, stop=0.8, m_warn=0.5, m_stop=0.0),
}
COST = 0.0005        # 매매 1회전당 비용
LEV_FEE = 0.0095     # 레버리지 ETF 보수(연)
LEV_SPREAD = 0.005   # 스왑 조달 가산금리(실제 QLD·TQQQ에 맞춰 보정)
TRADE_BAND = 0.05    # 목표 비중과 5%p 넘게 벌어질 때만 매매
REARM_DAYS = 20      # 낙폭 방어가 걸린 뒤 다시 들어가기 전 추세 확인 일수


def load(px, start='1999-03-10'):
    """px: 일별 수정 종가 표(SPY·QQQ·IEF·VFITX·^IRX·GLD 열)"""
    px = px[px.index >= start]
    r = px.pct_change()
    bond = r['IEF'].where(px['IEF'].notna(), r['VFITX'])
    bond_px = (1 + bond.fillna(0)).cumprod()
    cash = (px['^IRX'].ffill() / 100 / 252).shift(1).fillna(0)
    d = pd.DataFrame({'spy': r['SPY'], 'qqq': r['QQQ'], 'bond': bond, 'cash': cash, 'gold': r['GLD']}).fillna(0)
    d['gold_px'] = px['GLD']
    d['spy_px'] = px['SPY'].ffill(); d['qqq_px'] = px['QQQ'].ffill(); d['bond_px'] = bond_px
    d = d.iloc[1:]
    return d


def lev_ret(r, cash, L):
    return L * r - (L - 1) * (cash + LEV_SPREAD / 252) - (LEV_FEE / 252 if L > 1 else 0)


def run(d, p, cap, return_detail=False):
    """하루씩 굴리는 시뮬레이션. p: 설정, cap: 낙폭 한도"""
    n = p['n']
    sma_s = d['spy_px'].rolling(n).mean(); sma_q = d['qqq_px'].rolling(n).mean()
    sma_b = d['bond_px'].rolling(n).mean(); sma_g = d['gold_px'].rolling(n).mean()
    gold_on = (p.get('gold', 0) > 0)
    eq_r = p['q'] * d['qqq'] + (1 - p['q']) * d['spy']
    vol = eq_r.ewm(span=20).std() * np.sqrt(252)
    lq = lev_ret(d['qqq'], d['cash'], p['lev'])

    idx = d.index; N = len(idx)
    V = np.ones(N); peak = 1.0
    on_s = on_q = True; guard = 0; rearm = 0
    w = np.zeros(5); L = 1.0  # spy, qqq 자리(L배), bond, cash, gold
    W = np.zeros((N, 5)); expo = np.zeros(N); G = np.zeros(N)
    spy_r, qqq_r, bnd_r, csh_r, lq_r, gld_r = (d['spy'].values, d['qqq'].values, d['bond'].values,
                                       d['cash'].values, lq.values, d['gold'].values)
    gp, sg = d['gold_px'].values, sma_g.values
    sp, ss, qp, sq, bp, sb, vv = (d['spy_px'].values, sma_s.values, d['qqq_px'].values, sma_q.values,
                                   d['bond_px'].values, sma_b.values, vol.values)
    for i in range(1, N):
        rq = lq_r[i] if L > 1 else qqq_r[i]
        V[i] = V[i - 1] * (1 + w[0] * spy_r[i] + w[1] * rq + w[2] * bnd_r[i] + w[3] * csh_r[i] + w[4] * gld_r[i])
        peak = max(peak, V[i]); dd = 1 - V[i] / peak
        if i < n:
            continue
        if sp[i] > ss[i] * (1 + p['band']): on_s = True
        elif sp[i] < ss[i] * (1 - p['band']): on_s = False
        if qp[i] > sq[i] * (1 + p['band']): on_q = True
        elif qp[i] < sq[i] * (1 - p['band']): on_q = False
        if dd >= p['stop'] * cap: guard = 2; rearm = 0
        elif dd >= p['warn'] * cap and guard < 2: guard = 1
        if guard and (on_s or on_q):
            rearm += 1
            if rearm >= REARM_DAYS:
                guard = 0; peak = V[i]; rearm = 0
        elif guard:
            rearm = 0
        mult = (1.0, p['m_warn'], p['m_stop'])[guard]
        qs, ss_ = p['q'] * on_q, (1 - p['q']) * on_s
        tot = qs + ss_
        E = min(p['maxE'], p['tv'] / max(vv[i], 1e-6)) * mult if tot else 0.0
        Eq, Es = (E * qs / tot, E * ss_ / tot) if tot else (0.0, 0.0)
        nL = p['lev'] if (Eq + Es > 1 and p['lev'] > 1) else 1.0
        wq = Eq / nL
        rest = max(0.0, 1 - wq - Es)
        bond_ok = bp[i] > sb[i]
        g_ok = gold_on and not np.isnan(sg[i]) and gp[i] > sg[i]
        k_ = bond_ok + g_ok
        nw = np.array([Es, wq, rest / k_ if bond_ok else 0.0, 0.0 if k_ else rest, rest / k_ if g_ok else 0.0])
        if np.abs(nw - w).sum() > TRADE_BAND or nL != L or ((w[:2].sum() == 0) != (nw[:2].sum() == 0)):
            V[i] *= (1 - COST * (np.abs(nw - w).sum() + (abs(nL - L) > 0) * 2 * w[1]))
            w = nw; L = nL
        W[i] = w; expo[i] = w[0] + w[1] * L; G[i] = guard
    s = pd.Series(V, idx)
    if return_detail:
        return s, pd.DataFrame(W, idx, ['spy', 'qqq', 'bond', 'cash', 'gold']), pd.Series(expo, idx), pd.Series(G, idx)
    return s


def stats(s):
    yrs = (s.index[-1] - s.index[0]).days / 365.25
    cagr = (s.iloc[-1] / s.iloc[0]) ** (1 / yrs) - 1
    mdd = (1 - s / s.cummax()).max()
    r = s.pct_change().dropna()
    vol = r.std() * np.sqrt(252)
    return dict(cagr=cagr, mdd=mdd, vol=vol, calmar=cagr / mdd if mdd else np.nan)
