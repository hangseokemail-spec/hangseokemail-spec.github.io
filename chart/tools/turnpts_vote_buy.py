"""신호 묶음(투표) — 매수 쪽. 사전 등록 chart/db/turnpts/prereg5.json(2026-12-14 07:50) 그대로.
석스님 12/14 07:22 "10번 중 7번 맞는 규칙 여러 개를 모아 몇 개 중 몇 개 울림이면 의미 있지 않나".
설계 원문 core/council/2026-12-14-ensemble/F1.md(Fable)·G1.json(아스트라), 의장 합침 prereg5.json.

두 단계(순서 바꾸지 않음):
  ① python3 chart/tools/turnpts_vote_buy.py --precheck
     2004~2016만, 결과 칸(out·ex20·ex5·y2·mae·mfe·near)을 계산하지도 읽지도 않음 → chart/db/turnpts/vote_precheck_buy.json
     (가족 합치기·K 확정·검정력·R²·날짜 집중·hold_warning 겹침·구성원 하나 뺄 때·룩어헤드). 이 파일을 커밋한 뒤에만 ②.
  ② python3 chart/tools/turnpts_vote_buy.py
     ①의 가족·K·정의를 그대로 읽어 결과 회귀 한 번 → chart/db/turnpts/result_vote_buy.json
     (vote_buy_fam·vote_dose_buy 주검정, 보고만 판 3개, 2026년 7월 사례 매수 부분).
깃허브 Actions(core/heavy 이름 vote_buy_pre / vote_buy). 로컬은 작은 가짜 자료 시험만: --fake 60.

신호 원식은 turnpts_buy.py(11개)·turnpts_buy2.py(3개)를 import해 쓴다(복사·수정 없음). 측정(P2 삼중 장벽·P1)·통제·날짜 고정효과·분기 군집·
관문(gate)·첫날(first_day)·문맥(build_ctx)·룩어헤드 검사(check)는 turnpts.py 것을 그대로 부른다. 사건 블록 통계(turnpts.run 안 후보마다 하는 계산)는
공통 틀을 건드리지 않으려고 이 파일 cand_block()에 같은 식으로 옮겨 적었다(검산: 같은 패널에서 spring_reclaim P2를 1차 결과와 나란히 기록).

해석 메모(사전 등록이 비는 곳 — 결과 보기 전에 정함, 모두 보수적인 쪽)
1) 관측 가능: 구성 신호 중 가장 긴 되돌아보기가 252봉(panic_rebound_loser·mkt_low_higher_low의 52주 고점, 통제 dd52도 252)이라
   종목 자료 252번째 봉부터 신호를 센다(그 앞 사건은 0으로 두지 않고 '관측 안 됨'으로 버림). 10거래일 창과 전날 F가 모두 관측 구간 안이도록
   패널 행은 262번째 봉부터. 신호 함수가 한 번이라도 예외를 낸 종목은 공통 모집단에서 통째로 뺀다(결측 ≠ 미발생).
2) 켜짐: 신호 k의 첫날 사건(turnpts.first_day)이 t−9..t에 하나라도 있으면 t에 켜짐. 가족은 구성원 중 하나라도 켜지면 1. F_t = 켜진 가족 수.
3) 사건: F_t ≥ K 이고 F_{t−1} < K 인 날(처음 올라선 날). 진입 t+1 시가(틀 그대로). 독립 사건 = 같은 종목 달력 28일 초과 간격(틀 그대로 ≈ 20거래일).
4) 가족 합치기: 표본 안 패널 행에서 가족 켜짐(10일 창) 자카드 = 둘 다 켜진 종목-날 / 하나라도 켜진 종목-날. 0.30 이상인 가족 쌍을 합집합-찾기로
   한 번에 합침(연쇄 포함). 합친 뒤 다시 재지 않음(한 번만, 기계 규칙).
5) K: K=2,3,…마다 표본 안 독립 사건 '종목당 연'(독립 사건 수 ÷ 표본 안 종목-날/252) ≤ 1.0인 가장 작은 K(≥2) = K0.
   K0의 표본 안 독립 사건 < 1,500 또는 사건 분기 < 30이면 K0−1(한 번만, 2 아래로 안 내림). 고른 K(내린 것 포함)가 1,500·30을 못 채우면 '시험 불가'.
6) 최소 탐지 효과(MDE, 80% 검정력): 선형확률 기본률 p=0.495(14절 평소 위 먼저 49.5%, 이 회차 결과 아님), 독립 사건 n으로 근사
   (a) 표본 안 관문 t 2.5: (2.5+0.8416)·√(p(1−p)/n_is) (b) 전체 관문 thr(N 118): (thr+0.8416)·√(p(1−p)/(n_is·연장 배수)),
   연장 배수 = 2017~2026 연수 ÷ 2004~2016 연수(표본 밖 사건 수를 보지 않고 연수로만). 둘 중 큰 값이 4%p 넘으면 '검정력 부족'
   (실패 해석 '판단 불가'). 같은 날 사건을 한 덩어리로 본 날짜 기준 MDE도 보고만.
7) 추가 계수(성공 조건 '가족 1개만 켜짐 대비 t ≥ 2.0'): 같은 회귀에 투표 사건과 '1가족 사건'(F가 0에서 올라서되 K 미만인 날)을 함께 넣고
   (투표 계수 − 1가족 계수)의 t(분기 군집, 공분산 반영), 전체 기간으로 판정. 보조: 'F≥1 켜짐 상태'를 통제에 더한 투표 계수.
8) 최선 단일 비교: 같은 패널·통제에서 spring_reclaim(사전 등록에 고정) 표본 밖 P2 계수 < 투표 표본 밖 P2 계수(점 추정 비교).
9) 자리바꿈: 시드 20261214, 1,000회. 회마다 종목마다 신호마다 따로 관측 구간 안에서 날짜를 순환 이동(첫날 사건 위치를 (j+off) mod L) →
   같은 가족·창·K로 사건·F 다시 계산 → 같은 패널·통제·날짜 고정효과로 전체 기간 P2 계수(투표)·기울기(dose). 실제 값 이상인 비율
   p = (1+#{귀무 ≥ 실제})/(1+회수) ≤ 0.05면 상위 5%. 순위 기준은 계수(군집 t도 함께 기록).
10) vote_dose_buy: Fc=min(F,3), 모든 패널 행. 분기·반기 군집 t 중 절댓값 작은 쪽으로 판단. 관문 t ≥ thr(= turnpts.gate 식, N 118),
    표본 안·밖 각 t ≥ 2.0(양수), 단조 = 더미 F=1·2·3+ 계수가 0 ≤ c1 ≤ c2 ≤ c3, 자리바꿈 p ≤ 0.05.
11) 보고만: 동일 가중 14개 K=2(10일 창 안 켜진 신호 수 ≥ 2로 처음 올라선 날) · 같은 날 판(그날 첫날 사건 신호 수 ≥ 2인 날, 검정 아님) ·
    아스트라 가족 분류(합치기 없이 그대로, 확정 K) — 관문 판정 없음.
"""
import argparse, json, math, os, sys, time
from statistics import NormalDist

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import tvpicks as T
import turnpts as TP
import turnpts_buy as B1
import turnpts_buy2 as B2

SIGS = {**B1.CANDS, **B2.CANDS}
OUTDIR = os.path.join(ROOT, 'chart', 'db', 'turnpts')
PRE = os.path.join(OUTDIR, 'prereg5.json')
PRECHECK = 'vote_precheck_buy'
OBS0 = 252          # 메모 1
WIN = 10            # 창(사전 등록)
ROW0 = OBS0 + WIN   # 패널 첫 행
SEED = 20261214
NPERM = 1000
P_BASE = 0.495
JACC = 0.30
HOLD = ('sell_climax', 'residual_snapback', 'avwap_reclaim', 'shock_vol_dn')
SINGLE = 'spring_reclaim'
SPLIT = TP.SPLIT
CTRL = ['rsi', 'dist', 'mom', 'vol', 'r30', 'r70', 'low20', 'drop2', 'dd52']   # turnpts.run 매수 쪽 통제 그대로


# ───────────── 자료 ─────────────
def fake_data(n, seed=7):
    """로컬 코드 시험용 가짜 OHLCV(결과 의미 없음)."""
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range('2005-01-03', '2026-12-11')
    def one(mu=0.0003, s=0.02):
        r = rng.normal(mu, s, len(idx)) + np.where(rng.random(len(idx)) < 0.01, rng.normal(-0.06, 0.04, len(idx)), 0)
        c = 50 * np.exp(np.cumsum(r)); o = c * np.exp(rng.normal(0, 0.006, len(idx)))
        h = np.maximum(o, c) * np.exp(np.abs(rng.normal(0, 0.008, len(idx)))); l = np.minimum(o, c) * np.exp(-np.abs(rng.normal(0, 0.008, len(idx))))
        v = np.exp(rng.normal(13, 0.5, len(idx))) * np.where(rng.random(len(idx)) < 0.02, 4, 1)
        return pd.DataFrame({'o': o, 'h': h, 'l': l, 'c': c, 'v': v}, index=idx)
    data = {f'FK{i:03d}': one() for i in range(n)}
    for t in list(data)[: n // 3]:   # 앞부분 일부 종목은 늦게 시작
        data[t] = data[t].iloc[rng.integers(0, 1500):]
    spy = one(0.0003, 0.011)
    vix = pd.Series(np.clip(18 + np.cumsum(rng.normal(0, 1, len(idx))) * 0.3, 10, 80), index=idx)
    sectors = {t: f'S{i % 6}' for i, t in enumerate(data)}
    return data, spy, vix, sectors


def load(a):
    if a.fake:
        data, spy, vix, sectors = fake_data(a.fake)
    else:
        U = json.load(open(os.path.join(ROOT, 'chart', 'db', 'universe.json')))
        tick = [x['t'] for x in U['list'] if not x.get('auto')]
        sectors = {x['t']: x.get('sector', '?') for x in U['list']}
        if a.max: tick = tick[:a.max]
        data = T.load(tick + ['SPY', '^VIX'], a.since, local=False)
        spy = data.pop('SPY'); vixd = data.pop('^VIX', None)
        vix = vixd['c'] if vixd is not None else None
        if vix is None:
            raise SystemExit('VIX 없음 — panic_rebound_loser가 전부 거짓이 되므로 멈춤(결측을 미발생으로 보지 않음)')
    data = {t: d[~d.index.duplicated()].sort_index() for t, d in data.items() if len(d) >= TP.W + 150}
    ctx = TP.build_ctx(data, spy, vix, sectors)
    print('종목', len(data), '기간', spy.index[0].date(), '~', spy.index[-1].date(), file=sys.stderr)
    return data, spy, vix, sectors, ctx


def build(a, outcomes):
    """종목마다 14개 신호 첫날 사건(관측 구간만)과 통제(+ outcomes면 결과 칸). 반환: 평평한 사건 배열, 패널 P, 종목 자리 표."""
    t0 = time.time()
    data, spy, vix, sectors, ctx = load(a)
    sig = list(SIGS)
    fail = {}; seg = []; evs = []; rows = []; off = 0
    for t, d in data.items():
        ctx['t'] = t
        n = len(d); E = np.zeros((len(sig), n), dtype=bool); bad = False
        for j, k in enumerate(sig):
            try:
                E[j] = TP.first_day(SIGS[k](d, ctx).reindex(d.index)).to_numpy(bool)
            except Exception as e:
                fail.setdefault(k, []).append(f'{t}: {e!r}'[:160]); bad = True
        if bad or n <= ROW0:
            continue
        E[:, :OBS0] = False                       # 메모 1: 관측 전 사건 버림
        r14 = T.rsi(d['c'], 14); ret = d['c'].pct_change(); vol20 = ret.rolling(20).std()
        cflag = pd.Series(0.0, index=d.index)
        for cd in TP.calls(t)['buy']:
            cflag[(d.index >= cd) & (d.index <= cd + pd.Timedelta(days=21))] = 1.0
        big = (ret.abs() >= 3 * ret.rolling(60).std().shift()) & (d['v'] >= 3 * d['v'].shift(1).rolling(50).mean())
        cols = {'date': d.index, 't': t, 'sec': sectors.get(t, '?'), 'g': np.arange(off, off + n), 'i': np.arange(n),
                'rsi': r14.to_numpy(), 'dist': (d['c'] / d['c'].rolling(200).mean() - 1).to_numpy(),
                'mom': (d['c'].shift(21) / d['c'].shift(252) - 1).to_numpy(), 'vol': vol20.to_numpy(),
                'r30': (r14 < 30).astype(float).to_numpy(), 'r70': (r14 > 70).astype(float).to_numpy(),
                'low20': (d['c'] <= d['c'].rolling(20).min()).astype(float).to_numpy(),
                'drop2': (ret < -2 * vol20.shift()).astype(float).to_numpy(),
                'dd52': (d['c'] / d['c'].rolling(252).max() - 1).to_numpy(), 'call': cflag.to_numpy(),
                'earn': big.rolling(3).max().fillna(0).to_numpy()}
        if outcomes:
            A = TP.atr_w(d, 20)
            out, mae, mfe = TP.barrier(d, A)
            cols.update({'ex20': T.fwd_excess(d, spy, TP.H).to_numpy(), 'ex5': T.fwd_excess(d, spy, 5).to_numpy(),
                         'out': out, 'mae': mae, 'mfe': mfe, 'near': TP.near_ext(d, A, 'buy').to_numpy()})
        df = pd.DataFrame(cols)
        rows.append(df.iloc[ROW0:])
        seg.append((t, off, n)); evs.append(E); off += n
    EV = np.concatenate(evs, axis=1)              # (14, 전체 봉)
    P = pd.concat(rows, ignore_index=True)
    need = ['rsi', 'dist', 'mom', 'vol', 'dd52'] + (['ex20', 'out'] if outcomes else [])
    P = P.dropna(subset=need)
    dates = np.sort(P['date'].unique()); cut = dates[dates < SPLIT]
    if len(cut) > TP.H: P = P[~((P['date'] > cut[-TP.H - 1]) & (P['date'] < SPLIT))]
    if not outcomes:
        P = P[P['date'] < SPLIT]                  # 사전 점검: 2004~2016만
    P = P.reset_index(drop=True)
    P['q'] = P['date'].dt.to_period('Q').astype(str); P['yr'] = P['date'].dt.year
    P['h'] = P['date'].dt.year.astype(str) + 'H' + ((P['date'].dt.month > 6) + 1).astype(str)
    if outcomes:
        P['y2'] = (P['out'] == 1).astype(float)
        for y in ('ex20', 'y2'):
            P[y + 's'] = P[y] - P.groupby(['date', 'sec'])[y].transform('mean')
    meta = {'asof': str(spy.index[-1].date()), 'n_tickers': len(seg), 'n_loaded': len(data), 'fail': {k: v[:5] for k, v in fail.items()},
            'fail_tickers': sorted({x.split(':')[0] for v in fail.values() for x in v}), 'build_s': round(time.time() - t0)}
    print('패널', len(P), '행', meta['build_s'], '초', file=sys.stderr)
    return sig, EV, P, seg, meta, (data, ctx)


# ───────────── 켜짐·F·사건(평평한 배열) ─────────────
def win_on(ev):
    """ev(평평, 0/1) → t−9..t 안에 하나라도. 종목 경계 오염 없음(각 종목 앞 OBS0봉은 사건 0이고 패널은 ROW0부터)."""
    cs = np.cumsum(ev, dtype=np.int64)
    w = cs.copy(); w[WIN:] -= cs[:-WIN]
    return w > 0


def fam_F(EV, sig, fams):
    F = np.zeros(EV.shape[1], dtype=np.int16)
    for mem in fams.values():
        u = np.zeros(EV.shape[1], dtype=bool)
        for k in mem: u |= EV[sig.index(k)]
        F += win_on(u)
    return F


def cross(F, K):
    Fp = np.r_[0, F[:-1]]
    return (F >= K) & (Fp < K)


def indep(P, col):
    """turnpts.run과 같은 독립 사건(같은 종목 달력 28일 초과 간격)."""
    keep = np.zeros(len(P)); last = {}
    idx = np.flatnonzero(P[col].to_numpy() > 0)
    tt = P['t'].to_numpy(); dd = P['date'].to_numpy()
    for i in idx:
        if tt[i] not in last or (dd[i] - last[tt[i]]) > np.timedelta64(28, 'D'):
            keep[i] = 1; last[tt[i]] = dd[i]
    return keep


def stock_years(P):
    return len(P) / 252


def ev_stats(P, col):
    E = P[P[col] > 0]
    ind = indep(P, col)
    Pi = P.loc[ind > 0]
    yr = Pi['yr'].value_counts(normalize=True)
    return {'n': int(len(E)), 'n_indep': int(ind.sum()), 'per_stock_year_indep': round(ind.sum() / max(1e-9, stock_years(P)), 3),
            'qtrs': int(E['q'].nunique()), 'days': int(E['date'].nunique()),
            'max_year_share': round(float(yr.max()), 3) if len(yr) else None, 'max_year': int(yr.idxmax()) if len(yr) else None,
            'year_flag_35': bool(len(yr) and yr.max() > 0.35)}


# ───────────── 회귀 도구 ─────────────
def date_codes(P):
    return pd.factorize(P['date'])[0]


def demean(x, codes, cnt):
    s = np.bincount(codes, weights=x, minlength=len(cnt))
    return x - (s / cnt)[codes]


def fe_multi(Q, y, evs, ctrl, cl):
    """날짜 고정효과 OLS(여러 설명 변수) + 군집 표준오차 — tvpicks.fe_reg와 같은 식, 계수 벡터와 공분산을 돌려줌."""
    cols = [y] + list(evs) + list(ctrl)
    Q = Q.dropna(subset=cols)
    Z = Q[cols] - Q.groupby('date')[cols].transform('mean')
    X = Z[list(evs) + list(ctrl)].to_numpy(); Y = Z[y].to_numpy()
    XtX = np.linalg.pinv(X.T @ X); b = XtX @ X.T @ Y; u = Y - X @ b
    S = pd.DataFrame(X * u[:, None]).groupby(Q[cl].to_numpy()).sum().to_numpy()
    V = XtX @ (S.T @ S) @ XtX
    return b[:len(evs)], V[:len(evs), :len(evs)], {e: int((Q[e] > 0).sum()) for e in evs}


def lin(b, V, w):
    w = np.asarray(w, float); c = float(w @ b); se = float(np.sqrt(w @ V @ w))
    return {'coef': round(c * 100, 3), 't': round(c / se, 2) if se > 0 else None}


def r2_within(P, col, ctrl):
    codes = date_codes(P); cnt = np.bincount(codes).astype(float)
    y = demean(P[col].to_numpy(float), codes, cnt)
    X = np.column_stack([demean(P[c].to_numpy(float), codes, cnt) for c in ctrl])
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    ss = float(y @ y)
    within = 1 - float(((y - X @ b) ** 2).sum()) / ss if ss > 0 else None
    yt = P[col].to_numpy(float); tot = float(((yt - yt.mean()) ** 2).sum())
    total = 1 - float(((y - X @ b) ** 2).sum()) / tot if tot > 0 else None
    return {'within_date_r2': round(within, 4) if within is not None else None, 'with_date_fe_r2': round(total, 4) if total is not None else None}


# ───────────── ① 사전 점검 ─────────────
def precheck(a):
    pre = json.load(open(PRE))
    fam0 = pre['families']['buy']; astra = pre['families']['astra_alt_buy']
    sig, EV, P, seg, meta, (data, ctx) = build(a, outcomes=False)
    assert not any(c in P.columns for c in ('out', 'ex20', 'ex5', 'y2', 'mae', 'mfe', 'near')), '결과 칸이 섞임'
    assert set(sig) == {k for v in fam0.values() for k in v} == {k for v in astra.values() for k in v} and len(sig) == 14
    g = P['g'].to_numpy()
    R = {'what': '신호 묶음(투표) 매수 쪽 사전 점검 — prereg5.json precheck. 2004~2016만, 결과 칸 계산·읽기 없음.',
         'prereg': 'chart/db/turnpts/prereg5.json', 'code': 'chart/tools/turnpts_vote_buy.py --precheck',
         'notes': __doc__.split('해석 메모')[1].strip(), **meta,
         'panel_is': {'rows': int(len(P)), 'stock_years': round(stock_years(P), 1), 'from': str(P['date'].min().date()), 'to': str(P['date'].max().date())},
         'signals': sig}
    # 룩어헤드: 원식 14개 + 투표 함수(가족 원안, K=2) — turnpts.check(앞 3종목·자른 지점 3개)
    def vote_fn(K):
        def f(d, ctx):
            ev = {k: TP.first_day(SIGS[k](d, ctx).reindex(d.index)).to_numpy(bool) for k in sig}
            F = np.zeros(len(d), dtype=int)
            for mem in fam0.values():
                u = np.zeros(len(d), dtype=bool)
                for k in mem: u |= ev[k]
                F += win_on(u)
            return pd.Series(F >= K, index=d.index)
        return f
    if not a.no_check:
        sub = {t: data[t] for t in list(data)[:3]}
        bad = TP.check({**SIGS, 'vote_F_ge_2': vote_fn(2)}, sub, ctx)
        R['lookahead'] = {'tickers': list(sub), 'cuts': 'len−60, len−25, len−3', 'bad': [list(map(str, b)) for b in bad], 'pass': not bad}
    # 신호별
    on = {k: win_on(EV[j]) for j, k in enumerate(sig)}
    ev_rows = {k: EV[j][g] for j, k in enumerate(sig)}
    on_rows = {k: on[k][g] for k in sig}
    sy = stock_years(P)
    R['per_signal'] = {k: {'n_is': int(ev_rows[k].sum()), 'per_stock_year': round(ev_rows[k].sum() / sy, 3),
                           'on_share_10d': round(float(on_rows[k].mean()), 4)} for k in sig}
    # 쌍별 동시 발생(같은 날·±5일·10일 창) — 종목 안 독립 기대 대비
    tt = P['t'].to_numpy(); tcodes, tuniq = pd.factorize(tt); Tn = np.bincount(tcodes).astype(float)
    cnt_ev = {k: np.bincount(tcodes, weights=ev_rows[k], minlength=len(Tn)) for k in sig}
    cnt_on = {k: np.bincount(tcodes, weights=on_rows[k], minlength=len(Tn)) for k in sig}
    dil5 = {}
    for j, k in enumerate(sig):
        cs = np.cumsum(EV[j], dtype=np.int64); n = len(cs)
        hi = np.minimum(np.arange(n) + 5, n - 1); lo = np.arange(n) - 6
        dil5[k] = (cs[hi] - np.where(lo >= 0, cs[np.maximum(lo, 0)], 0)) > 0   # t−5..t+5 (종목 끝 넘는 곳은 이웃 종목 앞 0봉이라 무해)
    pairs = []
    for i1, a1 in enumerate(sig):
        for b1 in sig[i1 + 1:]:
            ea, eb = ev_rows[a1], ev_rows[b1]
            both = int((ea & eb).sum()); uni = int((ea | eb).sum())
            exp_same = float((cnt_ev[a1] * cnt_ev[b1] / Tn).sum())
            pm5 = int((ea & dil5[b1][g]).sum())
            pb = cnt_ev[b1] / Tn
            exp5 = float((cnt_ev[a1] * (1 - (1 - pb) ** 11)).sum())
            oa, ob = on_rows[a1], on_rows[b1]
            ob_ = int((oa & ob).sum()); ou = int((oa | ob).sum())
            exp_on = float((cnt_on[a1] * cnt_on[b1] / Tn).sum())
            pairs.append({'a': a1, 'b': b1, 'same_day': both, 'same_jacc': round(both / uni, 4) if uni else None,
                          'same_lift': round(both / exp_same, 2) if exp_same > 0 else None,
                          'pm5_a_with_b': pm5, 'pm5_lift': round(pm5 / exp5, 2) if exp5 > 0 else None,
                          'win10_jacc': round(ob_ / ou, 4) if ou else None, 'win10_lift': round(ob_ / exp_on, 2) if exp_on > 0 else None})
    R['pairs'] = pairs
    R['pairs_top_win10_jacc'] = sorted(pairs, key=lambda x: -(x['win10_jacc'] or 0))[:10]
    # 날짜별 발생 비율 상관(종목 안 겹침과 시장 전체 동시 발생 구분)
    dcodes = date_codes(P); dn = np.bincount(dcodes).astype(float)
    rate = pd.DataFrame({k: np.bincount(dcodes, weights=ev_rows[k], minlength=len(dn)) / dn for k in sig})
    cm = rate.corr()
    R['daily_rate_corr_top'] = sorted([{'a': x, 'b': y, 'r': round(float(cm.loc[x, y]), 3)} for i, x in enumerate(sig) for y in sig[i + 1:]],
                                      key=lambda z: -abs(z['r']))[:12]
    # 가족 자카드(10일 창) → 합치기
    fon = {}
    for f, mem in fam0.items():
        u = np.zeros(EV.shape[1], dtype=bool)
        for k in mem: u |= EV[sig.index(k)]
        fon[f] = win_on(u)[g]
    fj = {}; parent = {f: f for f in fam0}
    def root(x):
        while parent[x] != x: x = parent[x]
        return x
    fl = list(fam0)
    for i1, x in enumerate(fl):
        for y in fl[i1 + 1:]:
            j = float((fon[x] & fon[y]).sum() / max(1, (fon[x] | fon[y]).sum()))
            fj[f'{x}-{y}'] = round(j, 4)
            if j >= JACC:
                parent[root(y)] = root(x)
    groups = {}
    for f in fl: groups.setdefault(root(f), []).append(f)
    fams = {'+'.join(v): [k for f in v for k in fam0[f]] for v in groups.values()}
    R['family_jaccard_10d'] = fj
    R['family_on_share'] = {f: round(float(fon[f].mean()), 4) for f in fam0}
    R['family_merge'] = {'rule': f'표본 안 가족 켜짐(10일 창) 자카드 ≥ {JACC} 쌍을 합집합-찾기로 한 번에 합침', 'merged': [v for v in groups.values() if len(v) > 1]}
    R['families_final'] = fams
    # F 분포·K 훑기
    F = fam_F(EV, sig, fams)
    Fr = F[g]
    R['F_dist_is'] = {str(v): round(float((Fr == v).mean()), 5) for v in range(0, len(fams) + 1)}
    scan = {}
    for K in range(2, len(fams) + 1):
        P['_v'] = cross(F, K)[g].astype(float)
        s = ev_stats(P, '_v'); scan[K] = s
    R['K_scan_is'] = {str(k): v for k, v in scan.items()}
    K0 = next((k for k in sorted(scan) if scan[k]['per_stock_year_indep'] <= 1.0), None)
    ok = lambda k: scan[k]['n_indep'] >= 1500 and scan[k]['qtrs'] >= 30
    steps = []
    if K0 is None:
        K = None; testable = False; steps.append('어떤 K도 종목당 연 1.0회 이하가 안 됨 → 시험 불가')
    else:
        K = K0; steps.append(f'K0={K0}(종목당 연 {scan[K0]["per_stock_year_indep"]} ≤ 1.0인 가장 작은 K)')
        if not ok(K0):
            if K0 > 2:
                K = K0 - 1; steps.append(f'K0 독립 {scan[K0]["n_indep"]}건·분기 {scan[K0]["qtrs"]} → 1,500·30 미달 → K={K}')
            else:
                steps.append('K=2부터 1,500·30 미달')
        testable = ok(K)
        if not testable: steps.append(f'K={K} 독립 {scan[K]["n_indep"]}건·분기 {scan[K]["qtrs"]} → 1,500·30 미달 → 시험 불가')
    R['K'] = {'final': K, 'testable': testable, 'steps': steps,
              'rule': '표본 안 독립 사건 종목당 연 1.0회 이하인 가장 작은 K(≥2), 1,500건·30분기 미달이면 1 낮춤(한 번), 그래도 미달이면 시험 불가'}
    if K is None:
        json.dump(R, open(os.path.join(a.out, PRECHECK + a.sfx + '.json'), 'w'), ensure_ascii=False, indent=1); return
    vote = cross(F, K); P['_v'] = vote[g].astype(float)
    st = scan[K]
    # 날짜 집중도
    E = P[P['_v'] > 0]; per_day = E.groupby('date').size().sort_values(ascending=False)
    top1 = max(1, int(round(len(per_day) * 0.01)))
    R['date_concentration'] = {'event_days': int(len(per_day)), 'events': int(len(E)), 'max_on_one_day': int(per_day.iloc[0]),
                               'max_day': str(per_day.index[0].date()), 'top10_days_share': round(float(per_day.head(10).sum() / len(E)), 4),
                               'top1pct_days_share': round(float(per_day.head(top1).sum() / len(E)), 4),
                               'mean_per_event_day': round(float(per_day.mean()), 2),
                               'year_share': {str(k): round(float(v), 3) for k, v in E['yr'].value_counts(normalize=True).sort_index().items()}}
    # 검정력
    thr = TP.gate({'side': 'buy', 'cands': {}}, int(pre['N_after']))['thr']
    yrs_is = 2017 - 2004; yrs_oos = (pd.Timestamp(meta['asof']) - SPLIT).days / 365.25
    ext = 1 + yrs_oos / yrs_is
    sd = math.sqrt(P_BASE * (1 - P_BASE))
    mde_is = (2.5 + 0.8416) * sd / math.sqrt(st['n_indep']) * 100
    mde_all = (thr + 0.8416) * sd / math.sqrt(st['n_indep'] * ext) * 100
    mde_days = (thr + 0.8416) * sd / math.sqrt(st['days'] * ext) * 100
    lab = '검정력 부족' if max(mde_is, mde_all) > 4 else '검정력 충분(독립 사건 근사)'
    R['power'] = {'p_base': P_BASE, 'thr_N118': thr, 'n_indep_is': st['n_indep'], 'extend_factor_by_years': round(ext, 3),
                  'mde_pp_is_gate2.5': round(mde_is, 2), 'mde_pp_all_gate_thr': round(mde_all, 2),
                  'mde_pp_all_by_event_days(보고만)': round(mde_days, 2), 'label': lab,
                  'note': '군집(같은 날·같은 분기) 상관을 무시한 근사 — 실제 검정력은 이보다 낮을 수 있음. 실패 해석: 라벨이 검정력 부족이면 판단 불가.'}
    # R²: 통제로 투표 사건·Fc 설명
    P['_fc'] = np.minimum(F, 3)[g].astype(float)
    R['r2_controls'] = {'vote_event': r2_within(P, '_v', CTRL), 'Fc': r2_within(P, '_fc', CTRL),
                        'warn_0.5': None}
    R['r2_controls']['warn_0.5'] = any((v or 0) >= 0.5 for x in ('vote_event', 'Fc') for v in R['r2_controls'][x].values())
    # hold_warning 겹침
    hold_on = np.zeros(EV.shape[1], dtype=bool)
    for k in HOLD: hold_on |= on[k]
    Fnh = fam_F(EV * np.array([k not in HOLD for k in sig])[:, None], sig, fams)
    vi = np.flatnonzero(vote[g])
    R['hold_overlap'] = {'vote_events_is': int(len(vi)), 'share_any_hold_on': round(float(hold_on[g][vi].mean()), 4) if len(vi) else None,
                         'share_needs_hold(빼면 F<K)': round(float((Fnh[g][vi] < K).mean()), 4) if len(vi) else None,
                         'hold_members': list(HOLD)}
    # 구성원 하나 뺄 때
    loo = {}
    for j, k in enumerate(sig):
        mask = np.ones(len(sig), bool); mask[j] = False
        Fk = fam_F(EV * mask[:, None], sig, fams)
        n = int(cross(Fk, K)[g].sum())
        loo[k] = {'events': n, 'drop_pct': round(100 * (1 - n / max(1, st['n'])), 1)}
    R['leave_one_out'] = loo
    # 보고만 판 미리 보기(건수만)
    cnt14 = np.zeros(EV.shape[1], dtype=np.int16)
    for k in sig: cnt14 += on[k]
    P['_eq'] = cross(cnt14, 2)[g].astype(float)
    same = EV.sum(axis=0)
    P['_sd'] = (same >= 2)[g].astype(float)
    FA = fam_F(EV, sig, astra)
    P['_as'] = cross(FA, K)[g].astype(float)
    R['report_only_preview_is'] = {'eq14_K2_win10': ev_stats(P, '_eq'), 'same_day_ge2': ev_stats(P, '_sd'),
                                   'astra_fam_K': {'K': K, **ev_stats(P, '_as')}}
    R['fixed_for_main'] = {
        'families': fams, 'K': K, 'window': WIN, 'obs_from_bar': OBS0, 'panel_from_bar': ROW0,
        'vote_event': 'F_t ≥ K & F_{t−1} < K', 'one_family_event': 'F_t ≥ 1 & F_{t−1} = 0 & F_t < K',
        'extra_coef': '같은 회귀에 vote·one 둘 다 넣고 (vote − one) 계수의 t(분기 군집), 전체 기간 ≥ 2.0. 보조: F≥1 상태 통제',
        'best_single': SINGLE + ' — 같은 패널·통제, 표본 밖 P2 계수(점 추정)보다 투표 표본 밖 P2 계수가 커야',
        'perm': {'n': NPERM, 'seed': SEED, 'how': '종목·신호마다 따로 관측 구간 안 순환 이동, 같은 규칙으로 다시 계산',
                 'stat': '전체 기간 P2 계수(투표 사건) / Fc 기울기(dose)', 'top5': 'p=(1+#귀무≥실제)/(1+n) ≤ 0.05'},
        'dose': 'Fc=min(F,3), 분기·반기 군집 중 |t| 작은 쪽, 전체 t ≥ thr, 안·밖 각 ≥ 2.0 양수, 0 ≤ c1 ≤ c2 ≤ c3, 자리바꿈 p ≤ 0.05',
        'N': int(pre['N_after']), 'thr': thr,
        'report_only': {'eq14_K2': '14개 각 10일 창 켜짐 수 ≥ 2로 처음 올라선 날', 'same_day': '그날 첫날 사건 신호 수 ≥ 2인 날(검정 아님)',
                        'astra_families': '아스트라 6가족 그대로(합치기 없음), 확정 K'}}
    R['took_s'] = round(time.time() - T0)
    json.dump(R, open(os.path.join(a.out, PRECHECK + a.sfx + '.json'), 'w'), ensure_ascii=False, indent=1)
    print('끝 precheck', R['took_s'], '초 K', K, '가족', list(fams), file=sys.stderr)


# ───────────── ② 본계산 ─────────────
def desc(X):
    """turnpts.run desc와 같은 식."""
    return {'n': int(len(X)), 'p1_net': round(float(X['ex20'].mean() - TP.COST_RT) * 100, 3),
            'up_first': round(float((X['out'] == 1).mean()) * 100, 1), 'dn_first': round(float((X['out'] == -1).mean()) * 100, 1),
            'amb': round(float((X['out'] == 2).mean()) * 100, 1), 'none': round(float((X['out'] == 0).mean()) * 100, 1),
            'mae': round(float(X['mae'].mean()), 3), 'mfe': round(float(X['mfe'].mean()), 3), 'near': round(float(X['near'].mean()) * 100, 1)}


def cand_block(P, e, full=True):
    """turnpts.run 후보 블록과 같은 계산(매수 쪽). full=False면 보고만 판용 축약."""
    reg = TP.reg; ctrl = CTRL
    is_, oos = P['date'] < SPLIT, P['date'] >= SPLIT
    E = P[P[e] > 0]
    o = {'n_events': int(len(E)), 'n_is': int((E['date'] < SPLIT).sum()), 'n_oos': int((E['date'] >= SPLIT).sum()),
         'fires_per_stock_year': round(len(E) / max(1, len(P) / 252), 3)}
    if len(E) < 30: return o
    o['desc'] = {'all': desc(E), 'is': desc(E[E['date'] < SPLIT]) if (E['date'] < SPLIT).sum() else None,
                 'oos': desc(E[E['date'] >= SPLIT]) if (E['date'] >= SPLIT).sum() else None, 'base_all_days': desc(P)}
    o['p2'] = {per: reg(P[m], 'y2', e, ctrl) for per, m in (('all', slice(None)), ('is', is_), ('oos', oos))}
    o['p1'] = {per: reg(P[m], 'ex20', e, ctrl) for per, m in (('all', slice(None)), ('is', is_), ('oos', oos))}
    Pi = P[['date', 't', 'q', 'y2'] + ctrl].copy(); Pi[e] = indep(P, e)
    o['p2_indep'] = reg(Pi, 'y2', e, ctrl)
    if not full: return o
    o['p2_sector'] = {per: reg(P[m], 'y2s', e, ctrl) for per, m in (('is', is_), ('oos', oos))}
    o['p1_sector'] = {per: reg(P[m], 'ex20s', e, ctrl) for per, m in (('is', is_), ('oos', oos))}
    o['p2_halfyear_cluster'] = reg(P, 'y2', e, ctrl, 'h')
    o['p2_call2012'] = reg(P[P['date'] >= pd.Timestamp('2012-01-01')], 'y2', e, ctrl + ['call'])
    o['p1_call2012'] = reg(P[P['date'] >= pd.Timestamp('2012-01-01')], 'ex20', e, ctrl + ['call'])
    o['p2_no_earn'] = reg(P[P['earn'] == 0], 'y2', e, ctrl)
    o['aux_p1_5d'] = {per: reg(P[m].dropna(subset=['ex5']), 'ex5', e, ctrl) for per, m in (('all', slice(None)), ('is', is_), ('oos', oos))}
    o['p2_no_crash50'] = reg(P[P['dd52'] > -0.5], 'y2', e, ctrl)
    yrs = {}
    for yr, Q in P.groupby('yr'):
        if Q[e].sum() < 30: continue
        r = reg(Q, 'y2', e, ctrl)
        if r: yrs[int(yr)] = r
    o['years'] = yrs
    o['years_pos_share'] = round(sum(v['coef'] > 0 for v in yrs.values()) / len(yrs), 2) if yrs else None
    o['years_no_event'] = int(P['yr'].nunique() - len(yrs))
    return o


class Perm:
    """자리바꿈용: 날짜 고정효과·통제를 미리 빼 둔 FWL 계수."""
    def __init__(self, P):
        self.codes = date_codes(P); self.cnt = np.bincount(self.codes).astype(float)
        self.X = np.column_stack([demean(P[c].to_numpy(float), self.codes, self.cnt) for c in CTRL])
        self.G = np.linalg.inv(self.X.T @ self.X)
        self.y = demean(P['y2'].to_numpy(float), self.codes, self.cnt)
        self.yr = self.y - self.X @ (self.G @ (self.X.T @ self.y))   # 통제까지 뺀 y
        self.qc = pd.factorize(P['q'])[0]

    def coef(self, e):
        z = demean(e.astype(float), self.codes, self.cnt)
        r = z - self.X @ (self.G @ (self.X.T @ z))
        rr = float(r @ r)
        if rr <= 0: return np.nan, np.nan
        b = float(r @ self.y) / rr
        u = self.yr - b * r                                   # FWL 잔차(전체 회귀 잔차와 같음)
        s = np.bincount(self.qc, weights=r * u)
        se = math.sqrt(float(s @ s)) / rr
        return b * 100, (b / se if se > 0 else np.nan)


def permute(EV, sig, fams, K, seg, g, PP, n, seed):
    rng = np.random.default_rng(seed)
    pos = [np.flatnonzero(EV[j]) for j in range(len(sig))]
    st = np.array([o for _, o, _ in seg]); ln = np.array([L for _, _, L in seg])
    owner = [np.searchsorted(st, p, side='right') - 1 for p in pos]
    vb, vt, db, dt_ = [], [], [], []
    t0 = time.time()
    for it in range(n):
        offs = [rng.integers(0, np.maximum(1, ln - OBS0)) for _ in sig]   # 종목마다 신호마다 따로
        EVp = np.zeros_like(EV)
        for j in range(len(sig)):
            p = pos[j]; s = owner[j]
            base = st[s] + OBS0; L = ln[s] - OBS0
            EVp[j, base + ((p - base + offs[j][s]) % L)] = True
        F = fam_F(EVp, sig, fams)
        b, t = PP.coef(cross(F, K)[g]); vb.append(b); vt.append(t)
        b, t = PP.coef(np.minimum(F, 3)[g]); db.append(b); dt_.append(t)
        if it in (0, 9, 99): print('자리바꿈', it + 1, round(time.time() - t0), '초', file=sys.stderr)
    return np.array(vb), np.array(vt), np.array(db), np.array(dt_)


def prank(null, x):
    null = null[np.isfinite(null)]
    return {'p_upper': round((1 + int((null >= x).sum())) / (1 + len(null)), 4), 'null_mean': round(float(null.mean()), 4),
            'null_p95': round(float(np.quantile(null, 0.95)), 4), 'n': int(len(null))}


def main_run(a):
    pc = json.load(open(os.path.join(a.out, PRECHECK + a.sfx + '.json')))
    fx = pc.get('fixed_for_main')
    if not fx or not pc['K']['testable']:
        R = {'what': '신호 묶음(투표) 매수 쪽 — 사전 점검에서 시험 불가', 'precheck': pc['K']}
        json.dump(R, open(os.path.join(a.out, 'result_vote_buy' + a.sfx + '.json'), 'w'), ensure_ascii=False, indent=1); return
    pre = json.load(open(PRE)); N = int(pre['N_after'])
    fams, K = fx['families'], int(fx['K'])
    astra = pre['families']['astra_alt_buy']
    sig, EV, P, seg, meta, (data, ctx) = build(a, outcomes=True)
    g = P['g'].to_numpy()
    F = fam_F(EV, sig, fams)
    P['e_vote_buy_fam'] = cross(F, K)[g].astype(float)
    Fp = np.r_[0, F[:-1]]
    P['e_one_fam'] = ((F >= 1) & (Fp == 0) & (F < K))[g].astype(float)
    P['on1'] = (F >= 1)[g].astype(float)
    P['Fc'] = np.minimum(F, 3)[g].astype(float)
    for v in (1, 2, 3):
        P[f'F{v}'] = ((F >= 3) if v == 3 else (F == v))[g].astype(float)
    P['e_' + SINGLE] = EV[sig.index(SINGLE)][g].astype(float)
    on = {k: win_on(EV[j]) for j, k in enumerate(sig)}
    cnt14 = np.zeros(EV.shape[1], dtype=np.int16)
    for k in sig: cnt14 += on[k]
    P['e_eq14_k2'] = cross(cnt14, 2)[g].astype(float)
    P['e_same_day'] = (EV.sum(axis=0) >= 2)[g].astype(float)
    P['e_astra_fam'] = cross(fam_F(EV, sig, astra), K)[g].astype(float)
    is_, oos = P['date'] < SPLIT, P['date'] >= SPLIT
    # 사전 점검과 같은 자료인지(표본 안 투표 사건 수)
    chk = {'precheck_is_events': pc['K_scan_is'][str(K)]['n'], 'now_is_events': int(P.loc[is_, 'e_vote_buy_fam'].sum()),
           'precheck_asof': pc['asof'], 'now_asof': meta['asof']}
    R = {'what': '신호 묶음(투표) 매수 쪽 본계산 — prereg5.json vote_buy_fam·vote_dose_buy + 보고만(매수) + 7월 사례 매수',
         'prereg': 'chart/db/turnpts/prereg5.json', 'precheck': 'chart/db/turnpts/vote_precheck_buy.json', **meta,
         'families': fams, 'K': K, 'N': N, 'same_data_check': chk, 'cands': {}}
    t0 = time.time()
    o = cand_block(P, 'e_vote_buy_fam'); R['cands']['vote_buy_fam'] = o
    G = TP.gate({'side': 'buy', 'cands': {'vote_buy_fam': o}}, N)
    thr = G['thr']
    # 추가 계수
    ex = {}
    for per, m in (('all', slice(None)), ('is', is_), ('oos', oos)):
        b, V, n = fe_multi(P[m], 'y2', ['e_vote_buy_fam', 'e_one_fam'], CTRL, 'q')
        ex[per] = {'vote': lin(b, V, [1, 0]), 'one': lin(b, V, [0, 1]), 'vote_minus_one': lin(b, V, [1, -1]), 'n': n}
    ex['aux_on1_ctrl'] = {per: TP.reg(P[m], 'y2', 'e_vote_buy_fam', CTRL + ['on1']) for per, m in (('all', slice(None)), ('is', is_), ('oos', oos))}
    o['extra'] = ex
    sing = {per: TP.reg(P[m], 'y2', 'e_' + SINGLE, CTRL) for per, m in (('all', slice(None)), ('is', is_), ('oos', oos))}
    o['best_single'] = {'id': SINGLE, 'p2': sing, 'ref_round1_p2': '1차 result_buy.json: all 0.33(t 0.66) · is 1.076(1.73) · oos −0.452(−0.58)'}
    print('주검정 회귀', round(time.time() - t0), '초', file=sys.stderr)
    # dose
    dose = {}
    for per, m in (('all', slice(None)), ('is', is_), ('oos', oos)):
        rq = TP.reg(P[m], 'y2', 'Fc', CTRL, 'q'); rh = TP.reg(P[m], 'y2', 'Fc', CTRL, 'h')
        tmin = min((rq or {}).get('t') or 0, (rh or {}).get('t') or 0, key=abs) if rq and rh else None
        dose[per] = {'q': rq, 'h': rh, 't_used': tmin}
    b, V, _ = fe_multi(P, 'y2', ['F1', 'F2', 'F3'], CTRL, 'q')
    dose['dummies_all'] = {'F1': lin(b, V, [1, 0, 0]), 'F2': lin(b, V, [0, 1, 0]), 'F3+': lin(b, V, [0, 0, 1])}
    dose['p1_all'] = TP.reg(P, 'ex20', 'Fc', CTRL)
    dose['F_dist_all'] = {str(v): round(float((F[g] == v).mean()), 5) for v in range(0, len(fams) + 1)}
    R['cands']['vote_dose_buy'] = dose
    # 자리바꿈
    PP = Perm(P)
    act_v = PP.coef(P['e_vote_buy_fam'].to_numpy()); act_d = PP.coef(P['Fc'].to_numpy())
    nperm = a.nperm
    vb, vt, db, dtt = permute(EV, sig, fams, K, seg, g, PP, nperm, SEED)
    R['perm'] = {'n': nperm, 'seed': SEED, 'took_s': round(time.time() - t0),
                 'vote': {'actual_coef': round(act_v[0], 4), 'actual_t_approx': round(act_v[1], 2), 'coef': prank(vb, act_v[0]), 't': prank(vt, act_v[1])},
                 'dose': {'actual_coef': round(act_d[0], 4), 'actual_t_approx': round(act_d[1], 2), 'coef': prank(db, act_d[0]), 't': prank(dtt, act_d[1])},
                 'fwl_check': {'vote_fe_reg_coef': (o.get('p2') or {}).get('all', {}).get('coef'), 'dose_fe_reg_coef': (dose['all']['q'] or {}).get('coef')}}
    # 판정
    gv = G['by']['vote_buy_fam']; why = list(gv['why'])
    t_ex = ex['all']['vote_minus_one']['t'] or 0
    if t_ex < 2.0: why.append(f'추가 계수(투표 − 1가족) t {t_ex} < 2.0')
    vo = ((o.get('p2') or {}).get('oos') or {}).get('coef'); so = (sing['oos'] or {}).get('coef')
    if vo is None or so is None or not vo > so: why.append(f'표본 밖 P2 투표 {vo} ≤ 최선 단일 {SINGLE} {so}')
    pv = R['perm']['vote']['coef']['p_upper']
    if pv > 0.05: why.append(f'자리바꿈 p {pv} > 0.05')
    p2all = (o.get('p2') or {}).get('all') or {}
    opposite = (p2all.get('t') or 0) <= -thr
    R['verdict'] = {'vote_buy_fam': {'pass': not why, 'why': why, 'opposite_sign_significant': opposite,
                                     'opposite_note': '반대 부호 유의 = hold_warning 되풀이로 기록만(새 가설 안 만듦)' if opposite else None,
                                     'power_label': pc['power']['label']}}
    dw = []
    ta = dose['all']['t_used'] or 0
    if ta < thr: dw.append(f'Fc 전체 t(작은 쪽) {ta} < {thr}')
    for per in ('is', 'oos'):
        tp = dose[per]['t_used'] or 0
        if tp < 2.0: dw.append(f'Fc {per} t(작은 쪽) {tp} < 2.0')
    c = [dose['dummies_all'][k]['coef'] for k in ('F1', 'F2', 'F3+')]
    if not (0 <= c[0] <= c[1] <= c[2]): dw.append(f'단조 아님 F1·F2·F3+ {c}')
    pd_ = R['perm']['dose']['coef']['p_upper']
    if pd_ > 0.05: dw.append(f'자리바꿈 p {pd_} > 0.05')
    R['verdict']['vote_dose_buy'] = {'pass': not dw, 'why': dw, 'note': '통과해도 화면 0 — 다음 회차 근거만'}
    R['gate_thr'] = thr
    # 보고만
    R['report_only'] = {'eq14_K2_win10': cand_block(P, 'e_eq14_k2', full=False), 'same_day_ge2': cand_block(P, 'e_same_day', full=False),
                        'astra_families_K': {'K': K, 'families': astra, **cand_block(P, 'e_astra_fam', full=False)},
                        'note': '관문 판정 없음(보고만). 같은 날 판은 기술 집계(검정 아님).'}
    R['case_july_buy'] = case_july(P, F, K, EV, sig, seg, data, ctx)
    R['took_s'] = round(time.time() - T0)
    json.dump(R, open(os.path.join(a.out, 'result_vote_buy' + a.sfx + '.json'), 'w'), ensure_ascii=False, indent=1)
    print('끝 vote_buy', R['took_s'], '초', file=sys.stderr)


def case_july(P, F, K, EV, sig, seg, data, ctx):
    """prereg5 case_july 매수 부분 — 보고만, 규칙·K 안 고침. F·사건은 패널 밖 마지막 20일(결과 없음)도 쓰려고 평평한 배열에서 직접."""
    vote = cross(F, K)
    w0, w1 = pd.Timestamp('2026-06-22'), pd.Timestamp('2026-08-14')
    b0, b1 = pd.Timestamp('2025-07-01'), pd.Timestamp('2026-06-19')
    spy = ctx['spy']; days = spy.index
    dF = {}; dV = pd.Series(0.0, index=days); hit = [0, 0, 0.0]; lags = []
    for t, o, n in seg:
        d = data[t]; idx = d.index
        Fi = pd.Series(F[o:o + n], index=idx); Vi = pd.Series(vote[o:o + n], index=idx)
        Fi = Fi.where(np.arange(n) >= ROW0); Vi = Vi.where(np.arange(n) >= ROW0)
        wF = Fi[w0:w1].dropna()
        for dte, v in wF.items():
            dF.setdefault(dte, {}); dF[dte][int(v)] = dF[dte].get(int(v), 0) + 1
        dV = dV.add(Vi.fillna(0).astype(float), fill_value=0)
        seg_c = d['c']['2026-07-13':'2026-08-07']
        if len(seg_c) < 10: continue
        x = seg_c.idxmin(); i = idx.get_loc(x); win = idx[max(0, i - 5):i + 6]
        vv = Vi.reindex(win).fillna(0) > 0
        base = Vi[b0:b1].dropna(); rate = float(base.mean()) if len(base) else 0.0
        hit[0] += int(vv.any()); hit[1] += 1; hit[2] += 1 - (1 - rate) ** len(win)
        if vv.any():
            j = [idx.get_loc(z) - i for z in vv[vv].index]
            lags.append(min(j, key=abs))
    base = float(dV[b0:b1].mean())
    wd = dV[w0:w1]
    spy_c = spy['c']
    def around(x):
        i = days.get_loc(pd.Timestamp(x)); w = days[max(0, i - 5):i + 6]
        return {str(z.date()): int(dV.get(z, 0)) for z in w}
    return {'note': '보고만 — 규칙·K는 사전 점검 그대로. 사건 = 투표 사건(F가 K 이상으로 처음 올라선 날, 종가 기준).',
            'K': K, 'base_events_per_day(2025-07~2026-06)': round(base, 2),
            'daily': {str(z.date()): {'events': int(dV.get(z, 0)), 'x_base': round(dV.get(z, 0) / base, 1) if base > 0 else None,
                                      'F_dist': {str(k): v for k, v in sorted(dF.get(z, {}).items())}} for z in wd.index},
            'peak_days': [(str(z.date()), int(v), round(v / base, 1) if base > 0 else None) for z, v in wd.sort_values(ascending=False).head(5).items() if v > 0],
            'own_low_hit': {'window': '자기 저점(7/13~8/7 최저 종가) ±5거래일', 'hit': hit[0], 'of': hit[1],
                            'hit_pct': round(100 * hit[0] / max(1, hit[1]), 1), 'chance_pct': round(100 * hit[2] / max(1, hit[1]), 1),
                            'lag_median_days(사건−저점, 맞힌 종목)': float(np.median(lags)) if lags else None},
            'spy_high_0710_pm5': around('2026-07-10'), 'spy_low_0729_pm5': around('2026-07-29')}


T0 = time.time()
if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--precheck', action='store_true')
    ap.add_argument('--since', default='2004-01-01')
    ap.add_argument('--max', type=int, default=0)
    ap.add_argument('--fake', type=int, default=0, help='가짜 자료 종목 수(로컬 코드 시험만)')
    ap.add_argument('--nperm', type=int, default=NPERM)
    ap.add_argument('--no-check', action='store_true')
    ap.add_argument('--out', default=OUTDIR)
    a = ap.parse_args()
    a.sfx = '_fake' if a.fake else ''
    os.makedirs(a.out, exist_ok=True)
    precheck(a) if a.precheck else main_run(a)
