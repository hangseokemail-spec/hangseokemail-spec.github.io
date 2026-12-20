# 연구석 2 엔진: 주 1회 고르기 + 날마다 자산별 출구 + 시장 문(단기채 칸). 몫은 칸(slot) 단위, 칸 값은 놔두면 따라 움직임(굴러가는 대로).
import numpy as np
from seat2_lib import *
R = np.nan_to_num(RM); TRI = np.where(np.isnan(PM), np.nan, np.cumprod(1+R, axis=0))
VALID = ~np.isnan(PM)
AGE = np.cumsum(VALID, axis=0)              # 그 시점까지 쌓인 시세 일수(생존 편향 줄이기: 252일 이상만 후보)
S200 = sma(TRI, 200); S50 = sma(TRI, 50); H252 = rmax(TRI, 252); H20 = rmax(TRI, 20)
M21 = lagret(TRI, 21); M63 = lagret(TRI, 63); M126 = lagret(TRI, 126); M252 = lagret(TRI, 252)
M63s = lagret(TRI, 63, 21); M126s = lagret(TRI, 126, 21); M252s = lagret(TRI, 252, 21); M10 = lagret(TRI, 10)
dR = np.where(VALID, R, np.nan)
from numpy.lib.stride_tricks import sliding_window_view as sw
VOL63 = np.full(R.shape, np.nan); VOL63[62:] = np.nanstd(sw(dR, 63, axis=0), axis=-1)*np.sqrt(252)
SPY = TRI[:, COL['SPY']]; SPY200 = S200[:, COL['SPY']]; SPYH = H252[:, COL['SPY']]
BREADTH = np.nanmean(np.where(np.isnan(S200), np.nan, (TRI > S200).astype(float))[:, [COL[t] for t in TRADE]], axis=1)
WEEKEND = np.array([i == N-1 or DATES[i+1].isocalendar()[1] != DATES[i].isocalendar()[1] for i in range(N)])
FILL = COL['SHY']
def score_mat(kind):
    if kind == 'm12_1': s = M252s
    elif kind == 'blend': s = (M63+M126+M252)/3
    elif kind == 'blend_s': s = (M63s+M126s+M252s)/3
    elif kind == 'blend_v': s = (M63+M126+M252)/3/VOL63
    elif kind == 'blend_sv': s = (M63s+M126s+M252s)/3/VOL63
    elif kind == 'm6': s = M126
    return s
_SC = {}
def run(score='blend', K=8, buf=16, near=0.20, exitk='none', ex=0.0, gate='spy', cap=None, univ=None, cost=0.0005, i0=None, nbond=(2, 3), reentry=True, fill=None, eq=0):
    """K: 주식·ETF 칸 수(시장 문이 열리면 단기채 칸이 그만큼 대신함; 칸 합계 = K)
    buf: 들고 있는 종목은 순위 buf 안 + 추세 조건이면 그대로(교체 줄이기)
    near: 52주 고점 대비 이내(1이면 끔). exitk: none / trail(고점 대비 −ex) / m10(10일 −ex) / s50(50일선 아래)
    gate: none / spy(SPY 200일선 아래 → 단기채 nbond[0]칸, 고점 −20% 이하 → nbond[1]칸) / spyb(+업종 폭 40% 아래도 하락장)
    cap: 같은 테마 최대 칸 수. univ: 후보 열 번호 목록."""
    if score not in _SC: _SC[score] = score_mat(score)
    S = _SC[score]; fillc = FILL if fill is None else COL[fill]
    cand = np.array(univ if univ is not None else [COL[t] for t in TRADE])
    i0 = i0 if i0 is not None else 260
    slots = [fillc]*K; val = np.full(K, 1.0/K)   # 칸마다 들고 있는 자산·값
    peak = np.full(K, np.nan); blocked = set(); pending = None
    daily = np.zeros(N); trades = np.zeros(N); turn = np.zeros(N); hold_log = {}
    wk = 0
    for i in range(i0, N):
        # 1) 오늘 수익(어제 정한 걸 오늘 종가 체결하기 전 보유로)
        r = R[i, slots]; val = val*(1+r); tot = val.sum(); daily[i] = tot-1; val = val/tot
        for k in range(K):
            if slots[k] != fillc: peak[k] = max(peak[k], TRI[i, slots[k]]) if not np.isnan(peak[k]) else TRI[i, slots[k]]
        # 2) 어제 신호를 오늘 종가에 체결
        if pending is not None:
            new = pending; ch = 0; tw = 0.0
            for k in range(K):
                if new[k] != slots[k]:
                    ch += 1; tw += 2*val[k]; slots[k] = new[k]; peak[k] = TRI[i, new[k]] if new[k] != fillc else np.nan
            if eqnow:
                tw += np.abs(val-1.0/K).sum(); val = np.full(K, 1.0/K)
            trades[i] = ch; turn[i] = tw; daily[i] -= tw*cost; pending = None
        if i == N-1: break
        # 3) 오늘 종가로 신호
        for c in list(blocked):
            if not np.isnan(H20[i-1, c]) and TRI[i, c] >= H20[i-1, c]: blocked.discard(c)
        new = list(slots); changed = False
        # 3-1 자산별 출구(날마다)
        if exitk != 'none':
            for k in range(K):
                c = slots[k]
                if c == fillc or c in BONDCOLS: continue
                hit = (exitk == 'trail' and TRI[i, c] <= peak[k]*(1-ex)) or (exitk == 'm10' and M10[i, c] <= -ex) or (exitk == 's50' and TRI[i, c] < S50[i, c])
                if hit:
                    new[k] = fillc; changed = True
                    if reentry: blocked.add(c)
        # 3-2 주 1회 고르기(주 마지막 거래일 종가)
        eqnow = False
        if WEEKEND[i]:
            wk += 1
            if eq and wk % eq == 0: eqnow = True; changed = True
            bear = SPY[i] < SPY200[i]
            if gate == 'spyb': bear = bear or BREADTH[i] < 0.40
            crisis = SPY[i]/SPYH[i]-1 <= -0.20
            nb = 0 if gate == 'none' else (nbond[1] if (bear and crisis) else nbond[0] if bear else 0)
            s = S[i, cand]
            ok = (AGE[i, cand] >= 252) & ~np.isnan(s) & (TRI[i, cand] > S200[i, cand]) & (TRI[i, cand] >= (1-near)*H252[i, cand])
            ok &= np.array([c not in blocked for c in cand])
            order = cand[ok][np.argsort(-s[ok])]; rank = {c: j for j, c in enumerate(order)}
            # 남길 것: 순위 buf 안
            keep = [c for c in new if c != fillc and c in rank and rank[c] < buf]
            keep.sort(key=lambda c: rank[c])
            neq = K-nb
            if len(keep) > neq: keep = keep[:neq]
            tcount = {}
            for c in keep: tcount[THEME_OF.get(NAMES[c], NAMES[c])] = tcount.get(THEME_OF.get(NAMES[c], NAMES[c]), 0)+1
            adds = []
            for c in order:
                if len(keep)+len(adds) >= neq: break
                if c in keep: continue
                th = THEME_OF.get(NAMES[c], NAMES[c])
                if cap and tcount.get(th, 0) >= cap: continue
                adds.append(c); tcount[th] = tcount.get(th, 0)+1
            target = set(keep+adds)
            # 칸 배정: 남기는 건 제자리, 빠지는 칸에 새것, 남는 칸은 단기채
            nn = [c if c in target else None for c in new]
            put = [c for c in adds if c not in nn]
            for k in range(K):
                if nn[k] is None: nn[k] = put.pop(0) if put else fillc
            if nn != new: new = nn; changed = True
            hold_log[i] = list(new)
        if changed and (new != slots or eqnow): pending = new
    run.state = dict(slots=list(slots), peak=peak.copy(), blocked=set(blocked), pending=pending)
    return daily, trades, turn, hold_log
BONDCOLS = {COL[t] for t in BONDS}
# ---------- 지표 ----------
def wi(d): return IDX[min(x for x in DATES if x >= d)]
WINS = {'5년': (wi(dt.date(2021, 12, 17)), N), '2년': (wi(dt.date(2024, 12, 17)), N), '1년': (wi(dt.date(2025, 12, 17)), N), '2007~26': (wi(dt.date(2007, 1, 3)), N),
        '고르기': (wi(dt.date(2021, 1, 4)), wi(dt.date(2025, 1, 2))), '검증': (wi(dt.date(2025, 1, 2)), N)}
BEARS = {'2008': (wi(dt.date(2007, 10, 1)), wi(dt.date(2009, 3, 31))), '2020': (wi(dt.date(2020, 2, 3)), wi(dt.date(2020, 3, 31))), '2022': (wi(dt.date(2022, 1, 3)), wi(dt.date(2022, 10, 31)))}
QQQr = R[:, COL['QQQ']]; SPYr = R[:, COL['SPY']]
MONTH = np.array([d.year*12+d.month for d in DATES])
def stats(r, a, b, tr=None):
    x = r[a:b]; c = np.cumprod(1+x); y = len(x)/252
    dd = (c/np.maximum.accumulate(np.r_[1, c])[1:]-1).min()
    o = {'cagr': round((c[-1]**(1/y)-1)*100, 1), 'mdd': round(dd*100, 1), 'sharpe': round(x.mean()/(x.std()+1e-12)*252**.5, 2)}
    # 상승 포착률: QQQ 달 수익 ≥ +3%인 달들에서 (전략 달 수익 합 ÷ QQQ 달 수익 합)
    m = MONTH[a:b]; um = np.unique(m); sr = []; qr = []
    for mm in um:
        s = m == mm; q = np.prod(1+QQQr[a:b][s])-1
        if q >= 0.03: sr.append(np.prod(1+x[s])-1); qr.append(q)
    o['cap'] = round(sum(sr)/sum(qr)*100) if qr else None
    if tr is not None: o['tpy'] = round(tr[a:b].sum()/y, 1)
    return o
def bear_dd(r):
    out = {}
    for k, (a, b) in BEARS.items():
        c = np.cumprod(1+r[a:b+1]); out[k] = round((c/np.maximum.accumulate(np.r_[1, c])[1:]-1).min()*100, 1)
    return out
def report(r, tr):
    o = {k: stats(r, a, b, tr) for k, (a, b) in WINS.items()}; o['대세하락'] = bear_dd(r); return o
# 계좌 안전선(덧씌우기): 전략 그림자 곡선이 고점 대비 −g 이하로 닫히면 다음 장 종가에 전체의 f를 SHY로, 그림자 곡선이 20일 최고를 다시 넘으면 다음 장에 되돌림.
def guard(d, g, f, cost=.0005):
    SHYr = R[:, COL['SHY']]
    c = np.cumprod(1+d); pk = np.maximum.accumulate(c); h20 = rmax(c[:, None], 20)[:, 0]
    w = np.zeros(N); on = False
    for i in range(1, N):
        if not on and c[i]/pk[i]-1 <= -g: on = True
        elif on and c[i] >= h20[i-1]: on = False
        w[i] = f if on else 0
    ww = np.r_[[0, 0], w[:-2]]; t = np.abs(np.diff(ww, prepend=0))
    return (1-ww)*d+ww*SHYr-t*2*cost, (t > 1e-9).astype(float), w
def parse_ex(ex):
    for k in ('trail', 'm10', 's50', 'none'):
        if ex.startswith(k): return k, float(ex[len(k):] or 0)
def kw_of(p):
    exk, exv = parse_ex(p['ex'])
    return dict(score=p['score'], K=p['K'], buf=p['K']*p['bufm'], near=p['near'], exitk=exk, ex=exv, gate=p['gate'], cap=p['cap'], eq=p.get('eq', 0))
def run_full(p, cost=.0005, univ=None):
    d, tr, tu, h = run(**kw_of(p), cost=cost, univ=univ); gw = None
    if p.get('guard'):
        d, gt, gw = guard(d, p['guard'], p['gf'], cost); tr = tr+gt
    return d, tr, h, gw
