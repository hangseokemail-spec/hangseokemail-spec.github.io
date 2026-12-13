"""신호 묶음(투표) — 매도 쪽 + 시장(SPY) 표. 사전 등록 chart/db/turnpts/prereg5.json 그대로(K·창·가족·관문 안 바꿈).
2026-12-14 석스님 "10번 중 7번 맞는 규칙 여러 개를 모아 몇 개 중 몇 개 울림이면 의미 있지 않나". 설계 core/council/2026-12-14-ensemble/(F1.md·G1.json).
깃허브 Actions(core/heavy)에서 돈다 — 순서가 중요하다.
  ① python3 chart/tools/turnpts_vote_sell.py --precheck   (allow 이름 vote_sell_pre)
     2004~2016만, 결과 칸(ex20·ex5·out·y2·mae·mfe·near)을 만들지도 읽지도 않는다 → chart/db/turnpts/vote_precheck_sell.json
     (쌍별 동시 발생·가족 합치기(자카드 0.30 기계 규칙)·F 분포·K 확정·최소 탐지 효과·R²·날짜 집중·hold_warning 겹침·구성원 빼기·결측·룩어헤드)
     이 파일을 커밋한 뒤에만 ②를 요청한다.
  ② python3 chart/tools/turnpts_vote_sell.py               (allow 이름 vote_sell)
     ①의 가족·K를 읽어 결과 회귀 한 번 → chart/db/turnpts/result_vote_sell.json
     vote_sell_fam(주검정 P2 아래 먼저 계수) · vote_dose_sell(Fc=min(F,3) 기울기) · 보고만(동일 가중 12개 같은 날 K=2 · 가족 같은 날 ≥K) · 7월 사례.
  ③ python3 chart/tools/turnpts_vote_sell.py --mkt         (allow 이름 vote_mkt)
     SPY 시장 매수 후보 5개 10거래일 창 켜진 수(0~5)별 표 + 바닥 점수 구간 교차(보고만) → chart/db/turnpts/result_vote_mkt.json

정의(prereg5 원문 → 이 파일)
- 구성 12개(prereg5 families.sell, 원식 turnpts_sell.py·turnpts_sell2.py에서 불러 씀 — 복사·수정 없음): 각 신호 turnpts.first_day 첫날 사건.
- 창 10: 사건일 포함 10거래일(그 종목 자기 거래일) 켜짐. 가족은 구성원 하나라도 켜지면 1. F_t = 켜진 가족 수.
- vote_sell_fam 사건 = F가 K 이상으로 처음 올라선 날(F≥K의 첫날 — 틀이 first_day 처리), t+1 시가 진입, 측정·통제·고정효과·군집·관문은 turnpts.py 그대로.
- vote_dose_sell: 모든 종목·날, Fc = min(F,3) 연속 변수 기울기(y2 ~ Fc + 통제 + 날짜 고정효과), 분기 군집·반기 군집 둘 다 보고하고 작은 t로 판단. 보조 F=1·2·3+ 더미.

해석 메모(원문이 비는 곳 — 결과 보기 전에 정함, 모두 보수적인 쪽)
1) 결측: 구성원 중 횡단면 재료가 필요한 둘(sector_nonconfirm: 자기 제외 같은 섹터 유효 종목 ≥10이 t−20~t 모두 / max_lottery: 그날 백분위 있음)이
   계산 불가인 종목·날은 '미발생'으로 두지 않고 표본에서 뺀다(틀 ROWMASK 갈고리). 원식 함수가 예외를 내면 그 종목 전체를 뺀다.
   나머지 구성원은 자기 시세만 쓰고 가장 긴 되돌아보기(252봉)는 틀의 앞 250봉 버림 + 통제 dd52(252봉) 결측 제거로 이미 덮인다.
2) 가족 합치기: 표본 안 모집단 행에서 가족 켜짐(10일 창) 자카드 = |A∩B|/|A∪B|. 0.30 이상인 쌍 중 가장 큰 쌍부터 하나씩 합치고 다시 계산, 0.30 미만이 될 때까지.
3) 독립 사건·분기: 틀과 같은 '같은 종목 앞 채택 사건에서 달력 28일 초과(≈20거래일)'. 분기 = 독립 사건이 있는 분기 수.
4) K 규칙: 표본 안 독립 사건 종목당 연(모집단 행/252) ≤ 1.0인 가장 작은 K(≥2). 그 K의 독립 사건 < 1,500 또는 분기 < 30이면 한 번 1 낮춤.
   낮춘 K도 미달이거나 K=2에서 미달이면 '시험 불가'. 어떤 K도 연 1.0 이하가 안 되면 가장 큰 K를 쓰고 적음.
5) 최소 탐지 효과: (관문 t + 0.8416) × √(p(1−p)/n), p = 0.393(평소 아래 먼저 비율 — ref_bundle 묶음 기술 통계의 '평소' 칸, 이미 공개된 숫자),
   n = 표본 안 독립 사건(보수적 — 실제 검정은 전체 기간·모든 사건). 4%p 넘으면 '검정력 부족', 실패 해석은 '판단 불가'.
6) 추가 계수: prereg '가족 1개만 켜짐 대비'(F_t = 1인 날 더미)와 F1.md '1개 이상 켜짐 대비'(F_t ≥ 1 더미)가 글자가 달라 둘 다 계산하고 둘 다 t ≥ 2.0이어야 통과(보수적).
   1개만: y2 ~ 사건 + [F=1 & 사건 아님] + 통제, 대비 = b_사건 − b_F1(군집 공분산). 1개 이상: y2 ~ 사건 + [F≥1] + 통제, b_사건. 전체 기간, 분기 군집.
7) 최선 단일 비교: prereg가 고정한 sector_nonconfirm(첫날 사건)을 같은 패널·같은 틀로 다시 계산, 표본 밖 P2 계수끼리 점 비교(투표 > 단일이면 통과).
8) 자리바꿈: 종목마다 구성 12개 각자의 첫날 사건 열을 독립적으로 순환 이동(이동량 1~L−1 균등, L = 그 종목 첫 표본 행 9봉 앞부터 끝까지),
   같은 규칙으로 가족·F·사건을 다시 만들고 전체 기간 P2 계수(날짜 고정효과 + 통제, FWL 점추정)를 잰다. 시드 20261214, 1,000회.
   처음 10회로 걸린 시간을 재서 1,000회가 25분(두 검정 함께)을 넘을 것 같으면 결과 보기 전에 200회로 줄이고 적는다.
   상위 5% = (1 + 귀무 ≥ 관측 수) / (1 + 횟수) ≤ 0.05(한쪽, 기대 방향 +).
9) 반대 부호 유의(주검정 t ≤ −관문)는 'hold_warning 되풀이로 기록만' — 새 가설 안 만듦.
10) 시장 표(--mkt): 5개는 turnpts_mkt.compute_all 원식. 켜짐 = 첫날 사건 포함 10거래일. 다섯 모두 계산 가능한 날(m_gauge 문턱·m_zweig 폭이 있는 날)만 0~5 표에 넣고(결측 ≠ 0),
    SPY만 쓰는 셋(m_undercut·m_wvf_fade·m_dc_up)의 1993~ 0~3 표를 따로 붙인다. 칸마다 같은 칸 날들에서 20거래일 간격 독립 표본(앞 채택 날에서 20거래일 넘게).
    20일 수익 = t+1 시가 → t+20 종가(turnpts_mkt와 같음). '20일 안 −5%' = t+1~t+20 종가 최저 ÷ t 종가 − 1 ≤ −5%(앱 turn_stats dd5와 같은 정의).
    바닥 점수 구간 = exposure_hist.json에서 t 이하 가장 최근 주(주 마지막 거래일 종가로 확정된 값)의 '바닥 구간'. 30건 미만 칸 '표본 적음'.
"""
import argparse, json, math, os, sys, time, traceback, types
from statistics import NormalDist

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import tvpicks as T
import turnpts as TP
import turnpts_sell as S1
import turnpts_sell2 as S2

OUT = os.path.join(ROOT, 'chart', 'db', 'turnpts')
PRE = os.path.join(ROOT, 'chart', 'db', 'turnpts', 'prereg5.json')
PCK = os.path.join(OUT, 'vote_precheck_sell.json')
WIN = 10
SEED = 20261214
P0_DN = 0.393          # 평소 아래 먼저 비율(ref_bundle 묶음 기술 통계 '평소' 칸 39.3%)
JAC = 0.30
SIG = {**S1.CANDS, **S2.CANDS}


def prereg():
    return json.load(open(PRE, encoding='utf-8'))


FAMS0 = prereg()['families']['sell']                       # {'A': [...], ...}
MEMBERS = [m for f in FAMS0.values() for m in f]          # 12개, 가족 순서


def thr_of(N):
    return max(3.3, NormalDist().inv_cdf(1 - 0.05 / (2 * N)))


# ───────────── 구성원·창·가족 ─────────────
def members(d, ctx):
    """(n, 12) 첫날 사건(bool). 원식 예외는 그 종목 실패로 기록(ROWMASK가 그 종목 전체를 뺌)."""
    t = ctx['t']; key = ('vs_m', t, len(d), d.index[-1] if len(d) else None)
    c = ctx['cache']
    if key in c: return c[key]
    M = np.zeros((len(d), len(MEMBERS)), bool)
    for j, k in enumerate(MEMBERS):
        try:
            M[:, j] = TP.first_day(SIG[k](d, ctx).reindex(d.index)).to_numpy()
        except Exception as e:
            c.setdefault('vs_fail', {})[t] = f'{k}: {e!r}'[:200]
    c[key] = M
    return M


def onwin(E, w=WIN):
    """E (n, m) bool → 사건 포함 w거래일 켜짐(그날 포함 앞 w−1봉 안에 사건)."""
    E = np.asarray(E)
    if E.ndim == 1: E = E[:, None]
    n = E.shape[0]
    cs = np.vstack([np.zeros((1, E.shape[1])), np.cumsum(E, axis=0, dtype=np.int32)])
    lo = np.maximum(np.arange(n) - w + 1, 0)
    return (cs[1:] - cs[lo]) > 0


def fam_on(M, fam_idx, w=WIN):
    on = onwin(M, w)
    return np.stack([on[:, ix].any(axis=1) for ix in fam_idx], axis=1)


def first_np(v):
    v = np.asarray(v, bool)
    return v & ~np.r_[False, v[:-1]]


def avail(d, ctx):
    """구성원 계산 가능한 행(해석 메모 1)."""
    t = ctx['t']; n = len(d)
    if t in ctx['cache'].get('vs_fail', {}):
        return np.zeros(n, bool)
    valid, above, tot = S1._sector_tot(ctx)
    s = ctx['sector'].get(t, '?')
    nv = tot[s][0] if s in tot else pd.Series(0.0, index=ctx['C'].index)
    if t in valid.columns:
        nv = nv - valid[t].astype(float)
    ok_sec = ((nv >= 10).astype(float).rolling(21).min() == 1).reindex(d.index).fillna(False).to_numpy()
    rk = S1._max5_rank(ctx)
    ok_lot = rk[t].reindex(d.index).notna().to_numpy() if t in rk.columns else np.zeros(n, bool)
    return ok_sec & ok_lot


def controls(d):
    """turnpts.run과 같은 통제(매도 쪽) — 사전 점검의 R²용(결과 칸 없음)."""
    c = d['c']; r14 = T.rsi(c, 14); ret = c.pct_change(); vol20 = ret.rolling(20).std()
    return pd.DataFrame({
        'rsi': r14, 'dist': c / c.rolling(200).mean() - 1, 'mom': c.shift(21) / c.shift(252) - 1, 'vol': vol20,
        'r30': (r14 < 30).astype(float), 'r70': (r14 > 70).astype(float),
        'high20': (c >= c.rolling(20).max()).astype(float), 'rise2': (ret > 2 * vol20.shift()).astype(float),
        'dd52': c / c.rolling(252).max() - 1}, index=d.index)


def load(a):
    U = json.load(open(os.path.join(ROOT, 'chart', 'db', 'universe.json')))
    tick = [x['t'] for x in U['list'] if not x.get('auto')]
    sectors = {x['t']: x.get('sector', '?') for x in U['list']}
    if a.max: tick = tick[:a.max]
    data = T.load(tick + ['SPY', '^VIX'], a.since, local=a.local)
    spy = data.pop('SPY'); vixd = data.pop('^VIX', None)
    vix = vixd['c'] if vixd is not None else None
    data = {t: d[~d.index.duplicated()] for t, d in data.items() if len(d) >= (TP.W + 150 if not a.local else 120)}
    return data, spy, TP.build_ctx(data, spy, vix, sectors)


def indep_mask(tt, dd, ev):
    """틀과 같은 독립 사건(같은 종목 앞 채택 사건에서 달력 28일 초과). 입력은 종목·날짜 순."""
    keep = np.zeros(len(ev), bool); last = {}
    for i in np.flatnonzero(ev):
        k = tt[i]; x = dd[i]
        if k not in last or (x - last[k]) > np.timedelta64(28, 'D'):
            keep[i] = True; last[k] = x
    return keep


def r_(x, k=3):
    return None if x is None or not np.isfinite(x) else round(float(x), k)


def within_r2(Xdf, y, codes):
    """날짜 고정효과(날짜 평균 뺌) 안 R² — y를 통제로 설명하는 비율."""
    cnt = np.bincount(codes)
    def dm(v): return v - (np.bincount(codes, weights=v) / cnt)[codes]
    X = np.column_stack([dm(Xdf[c].to_numpy(float)) for c in Xdf.columns]); Y = dm(np.asarray(y, float))
    b, *_ = np.linalg.lstsq(X, Y, rcond=None); u = Y - X @ b
    sst = float(Y @ Y)
    return r_(1 - float(u @ u) / sst, 4) if sst > 0 else None


# ═════════════ ① 사전 점검(결과 칸 없음) ═════════════
def precheck(a):
    t0 = time.time()
    pre = prereg(); N = int(pre['N_after']); thr = thr_of(N)
    split = pd.Timestamp('2017-01-01') if not a.local else pd.Timestamp(a.local_split)
    data, spy, ctx = load(a)
    print('사전 점검 종목', len(data), file=sys.stderr)
    # 표본 안 마지막 20거래일 제외(틀과 같은 날짜 규칙 — 날짜만 봄)
    sd = spy.index[spy.index < split]
    cut_last = sd[-TP.H - 1] if len(sd) > TP.H else sd[0]
    import turnpts_buy as B1, turnpts_buy2 as B2
    HW = {'sell_climax': B1.CANDS['sell_climax'], 'residual_snapback': B1.CANDS['residual_snapback'],
          'avwap_reclaim': B1.CANDS['avwap_reclaim'], 'shock_vol_dn': B2.CANDS['shock_vol_dn']}
    per = []   # 종목별: dict
    miss = {'rows_base': 0, 'rows_kept': 0, 'tickers_failed': {}}
    w = 0 if a.local else TP.W
    for t, d in data.items():
        ctx['t'] = t
        M = members(d, ctx)
        av = avail(d, ctx)
        X = controls(d)
        pos = np.arange(len(d))
        base = (pos >= w) & X.notna().all(axis=1).to_numpy() & (d.index < split) & ~((d.index > cut_last) & (d.index < split))
        keep = base & av
        miss['rows_base'] += int(base.sum()); miss['rows_kept'] += int(keep.sum())
        hw = np.zeros(len(d), bool)
        for k, f in HW.items():
            try:
                hw |= TP.first_day(f(d, ctx).reindex(d.index)).to_numpy()
            except Exception as e:
                miss.setdefault('hw_fail', {})[f'{t}:{k}'] = repr(e)[:120]
        per.append({'t': t, 'idx': d.index, 'M': M, 'keep': keep, 'X': X[keep], 'hw': hw})
    miss['tickers_failed'] = dict(ctx['cache'].get('vs_fail', {}))
    miss['dropped_share'] = r_(1 - miss['rows_kept'] / max(1, miss['rows_base']), 4)
    nrow = miss['rows_kept']
    print('모집단 행', nrow, round(time.time() - t0), '초', file=sys.stderr)

    # ── 쌍별 동시 발생(신호 단위) ──
    m = len(MEMBERS)
    ev_n = np.zeros(m); same = np.zeros((m, m)); on_n = np.zeros(m); on_inter = np.zeros((m, m))
    pm5 = np.zeros((m, m))
    for p in per:
        k = p['keep']; M = p['M']; on = onwin(M)
        Mk, Ok = M[k].astype(np.int64), on[k].astype(np.int64)
        ev_n += Mk.sum(0); same += Mk.T @ Mk; on_n += Ok.sum(0); on_inter += Ok.T @ Ok
        # ±5: A 사건(모집단 행)마다 B 사건이 같은 종목 [i−5, i+5]에
        n = len(M); cs = np.vstack([np.zeros((1, m)), np.cumsum(M, axis=0)])
        ii = np.flatnonzero(k)
        lo = np.maximum(ii - 5, 0); hi = np.minimum(ii + 6, n)
        near = (cs[hi] - cs[lo]) > 0            # (len(ii), m)
        pm5 += M[ii].astype(np.int64).T @ near.astype(np.int64)
    pair = {}
    for i in range(m):
        for j in range(i + 1, m):
            a_, b_ = MEMBERS[i], MEMBERS[j]
            un_s = ev_n[i] + ev_n[j] - same[i, j]; un_o = on_n[i] + on_n[j] - on_inter[i, j]
            rb, ra = ev_n[j] / nrow, ev_n[i] / nrow
            pair[f'{a_}|{b_}'] = {
                'same_day': int(same[i, j]), 'jac_same': r_(same[i, j] / un_s if un_s else np.nan, 4),
                'same_vs_chance': r_(same[i, j] / (ev_n[i] * ev_n[j] / nrow) if ev_n[i] * ev_n[j] else np.nan, 2),
                'pm5_a_with_b': r_(pm5[i, j] / ev_n[i] if ev_n[i] else np.nan, 4), 'pm5_b_with_a': r_(pm5[j, i] / ev_n[j] if ev_n[j] else np.nan, 4),
                'pm5_chance_a': r_(1 - (1 - rb) ** 11, 4), 'pm5_chance_b': r_(1 - (1 - ra) ** 11, 4),
                'jac_win10': r_(on_inter[i, j] / un_o if un_o else np.nan, 4),
                'win10_vs_chance': r_(on_inter[i, j] / (on_n[i] * on_n[j] / nrow) if on_n[i] * on_n[j] else np.nan, 2)}
    sig_stats = {k: {'events_is': int(ev_n[i]), 'per_stock_year': r_(ev_n[i] / (nrow / 252), 3), 'on_share': r_(on_n[i] / nrow, 4)}
                 for i, k in enumerate(MEMBERS)}

    # ── 가족 합치기(자카드 0.30, 기계 규칙) ──
    fams = {k: list(v) for k, v in FAMS0.items()}
    steps = []
    def fam_jac(fams):
        names = list(fams); idx = [[MEMBERS.index(x) for x in fams[f]] for f in names]
        cnt = np.zeros(len(names)); inter = np.zeros((len(names), len(names)))
        for p in per:
            Fo = fam_on(p['M'], idx)[p['keep']].astype(np.int64)
            cnt += Fo.sum(0); inter += Fo.T @ Fo
        J = {}
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                u = cnt[i] + cnt[j] - inter[i, j]
                J[(names[i], names[j])] = inter[i, j] / u if u else 0.0
        return J, dict(zip(names, cnt))
    while True:
        J, fcnt = fam_jac(fams)
        jr = {f'{x}|{y}': r_(v, 4) for (x, y), v in J.items()}
        if not steps: steps.append({'families': {k: list(v) for k, v in fams.items()}, 'jaccard_win10': jr})
        if not J: break
        (x, y), v = max(J.items(), key=lambda kv: kv[1])
        if v < JAC:
            steps[-1]['final'] = True
            break
        fams = {**{k: vv for k, vv in fams.items() if k not in (x, y)}, x + y: fams[x] + fams[y]}
        steps.append({'merged': [x, y], 'jac': r_(v, 4), 'families': {k: list(vv) for k, vv in fams.items()}, 'jaccard_win10_before': jr})
    fam_names = list(fams); fam_idx = [[MEMBERS.index(x) for x in fams[f]] for f in fam_names]
    nf = len(fam_names)

    # ── F 분포·K별 사건 ──
    Fdist = np.zeros(nf + 1, np.int64)
    rows_t, rows_d, rows_F, rows_X, rows_hw, rows_M = [], [], [], [], [], []
    for p in per:
        Fo = fam_on(p['M'], fam_idx); F = Fo.sum(1)
        k = p['keep']
        Fdist += np.bincount(F[k], minlength=nf + 1)[:nf + 1]
        p['F'] = F
    stock_years = nrow / 252
    Kt = {}
    for K in range(2, nf + 1):
        tt, dd, ev = [], [], []
        for p in per:
            e = first_np(p['F'] >= K)[p['keep']]
            tt.append(np.full(e.sum(), p['t'], object)); dd.append(p['idx'][p['keep']][e].to_numpy())
        tt = np.concatenate(tt) if tt else np.array([]); dd = np.concatenate(dd) if dd else np.array([], 'datetime64[ns]')
        ind = indep_mask(tt, dd, np.ones(len(tt), bool))
        di = pd.DatetimeIndex(dd[ind])
        yrs = pd.Series(di.year).value_counts()
        Kt[K] = {'events': int(len(tt)), 'indep': int(ind.sum()), 'qtrs': int(di.to_period('Q').nunique()),
                 'indep_per_stock_year': r_(ind.sum() / stock_years, 3),
                 'max_year': (int(yrs.idxmax()) if len(yrs) else None), 'max_year_share': r_(yrs.max() / yrs.sum() if len(yrs) else np.nan, 3),
                 'year_flag_35': bool(len(yrs) and yrs.max() / yrs.sum() > 0.35)}
    # K 규칙(해석 메모 4)
    def ok_n(K): return Kt[K]['indep'] >= 1500 and Kt[K]['qtrs'] >= 30
    K0 = next((K for K in sorted(Kt) if Kt[K]['indep_per_stock_year'] is not None and Kt[K]['indep_per_stock_year'] <= 1.0), None)
    knote = []
    if K0 is None:
        K0 = max(Kt) if Kt else None; knote.append('어떤 K도 종목당 연 1.0회 이하가 안 됨 → 가장 큰 K')
    K = K0; testable = True
    if K is None:
        testable = False; knote.append('가족이 1개 — K≥2 불가')
    elif not ok_n(K):
        if K == 2:
            testable = False; knote.append('K=2에서 독립 사건 1,500건·30분기 미달 → 시험 불가')
        else:
            K -= 1; knote.append(f'K={K0} 미달(독립 {Kt[K0]["indep"]}·분기 {Kt[K0]["qtrs"]}) → 1 낮춤 K={K}')
            if not ok_n(K):
                testable = False; knote.append(f'낮춘 K={K}도 미달 → 시험 불가')
    # ── 고른 K로: 최소 탐지 효과·R²·날짜 집중·hold_warning·구성원 빼기 ──
    det = {}
    if K is not None:
        n_ind = Kt[K]['indep']
        se = math.sqrt(P0_DN * (1 - P0_DN) / max(1, n_ind))
        mde = (thr + 0.8416) * se * 100
        det['mde'] = {'n_indep_is': n_ind, 'p0': P0_DN, 'thr': round(thr, 3), 'mde_pp': r_(mde, 2),
                      'mde_pp_if_full_period_2x': r_((thr + 0.8416) * math.sqrt(P0_DN * (1 - P0_DN) / max(1, 2 * n_ind)) * 100, 2),
                      'label': '검정력 부족(실패 해석은 판단 불가)' if mde > 4 else '검정력 보통 이상(4%p 이하)'}
        Xs, ys, Fs_, codes_d, hw_on, ev_hw, ev_dates = [], [], [], [], [], [], []
        loo = np.zeros(len(MEMBERS), np.int64); base_cnt = 0
        for p in per:
            k = p['keep']; e = first_np(p['F'] >= K)
            Xs.append(p['X']); ys.append(e[k].astype(float)); Fs_.append(np.minimum(p['F'][k], 3).astype(float))
            codes_d.append(p['idx'][k].to_numpy())
            hon = onwin(p['hw'])[:, 0]
            hw_on.append(hon[k]); ev_hw.append(hon[k][e[k]]); ev_dates.append(p['idx'][k][e[k]].to_numpy())
            base_cnt += int(e[k].sum())
            for j in range(len(MEMBERS)):
                M2 = p['M'].copy(); M2[:, j] = False
                loo[j] += int(first_np(fam_on(M2, fam_idx).sum(1) >= K)[k].sum())
        Xall = pd.concat(Xs, ignore_index=True); yv = np.concatenate(ys); Fv = np.concatenate(Fs_)
        codes = pd.factorize(np.concatenate(codes_d))[0]
        det['r2_controls'] = {'vote_event': within_r2(Xall, yv, codes), 'Fc_dose': within_r2(Xall, Fv, codes),
                              'warn_if_ge': 0.5, 'controls': list(Xall.columns)}
        det['r2_controls']['warn'] = bool((det['r2_controls']['vote_event'] or 0) >= 0.5 or (det['r2_controls']['Fc_dose'] or 0) >= 0.5)
        evd = pd.Series(np.concatenate(ev_dates)).value_counts()
        det['date_concentration'] = {'events': int(evd.sum()), 'dates': int(len(evd)), 'max_one_date': int(evd.max()) if len(evd) else 0,
                                     'max_date': str(pd.Timestamp(evd.idxmax()).date()) if len(evd) else None,
                                     'top10_dates_share': r_(evd.head(10).sum() / evd.sum(), 4) if len(evd) else None,
                                     'share_on_dates_ge10': r_(evd[evd >= 10].sum() / evd.sum(), 4) if len(evd) else None,
                                     'hhi': r_(((evd / evd.sum()) ** 2).sum(), 5) if len(evd) else None}
        hwv = np.concatenate(hw_on); evh = np.concatenate(ev_hw)
        det['hold_warning_overlap'] = {'def': 'hold_warning 구성 4개(sell_climax·residual_snapback·avwap_reclaim·shock_vol_dn) 첫날 사건이 같은 종목 [t−9, t] 안',
                                       'share_of_vote_events': r_(evh.mean() if len(evh) else np.nan, 4), 'share_of_all_rows': r_(hwv.mean(), 4)}
        det['leave_one_out'] = {MEMBERS[j]: {'events': int(loo[j]), 'drop_pct': r_(100 * (1 - loo[j] / base_cnt) if base_cnt else np.nan, 1)}
                                for j in range(len(MEMBERS))}
        det['Fc_dist_is'] = {str(i): int((Fv == i).sum()) for i in range(4)}
    # ── 룩어헤드 검사(원식 불러 씀) ──
    def vote_ge2(d, ctx_):
        return pd.Series(fam_on(members(d, ctx_), fam_idx).sum(1) >= 2, index=d.index)
    chk = {**{k: SIG[k] for k in MEMBERS}, 'vote_F_ge2': vote_ge2}
    bad = []; tk = list(data)[:a.check_n]
    for t in tk:
        bad += TP.check(chk, {t: data[t]}, ctx)
    out = {
        'made': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'what': 'prereg5 매도 쪽 사전 점검 — 2004~2016만, 결과 칸 안 만들고 안 읽음',
        'asof': str(spy.index[-1].date()), 'n_tickers': len(data), 'split': str(split.date()), 'N': N, 'thr': round(thr, 3),
        'members': MEMBERS, 'window': WIN, 'notes': __doc__.split('해석 메모')[1].split('"""')[0].strip(),
        'missing': miss, 'rows_is': nrow, 'signals': sig_stats, 'pairs': pair,
        'family_merge': {'rule': '표본 안 가족 켜짐(10일 창) 자카드 ≥ 0.30이면 가장 큰 쌍부터 하나씩 합침', 'steps': steps,
                         'merged': len(steps) > 1},
        'families_final': fams, 'n_families': nf,
        'F_dist_is': {str(i): int(v) for i, v in enumerate(Fdist)},
        'K_table': {str(k): v for k, v in Kt.items()}, 'K': K, 'K0': K0, 'K_note': knote, 'testable': testable,
        **det,
        'lookahead': {'tickers': tk, 'cuts': 'len−60, len−25, len−3', 'bad': [list(map(str, b)) for b in bad], 'pass': not bad},
        'took_s': round(time.time() - t0)}
    fn = 'vote_precheck_sell' + ('_local' if a.local else '') + '.json'
    json.dump(out, open(os.path.join(a.out, fn), 'w'), ensure_ascii=False, indent=1)
    print('끝 사전 점검', out['took_s'], '초 K', K, '가족', nf, file=sys.stderr)


# ═════════════ ② 본계산(결과 회귀 한 번) ═════════════
def fe_multi(Q, y, xs, ctrl, cl):
    """날짜 고정효과 OLS + 군집 공분산(tvpicks.fe_reg와 같은 식, 계수 여러 개). 반환 b(앞 len(xs)), V, n."""
    cols = [y] + list(xs) + list(ctrl)
    Q = Q.dropna(subset=cols)
    Z = Q[cols] - Q.groupby('date')[cols].transform('mean')
    X = Z[list(xs) + list(ctrl)].to_numpy(float); Y = Z[y].to_numpy(float)
    XtX = np.linalg.pinv(X.T @ X); b = XtX @ X.T @ Y; u = Y - X @ b
    S = pd.DataFrame(X * u[:, None]).groupby(Q[cl].to_numpy()).sum().to_numpy()
    V = XtX @ (S.T @ S) @ XtX
    k = len(xs)
    return b[:k], V[:k, :k], len(Q)


def _co(b, V, i):
    se = math.sqrt(V[i, i]) if V[i, i] > 0 else float('nan')
    return {'coef': r_(b[i] * 100), 't': r_(b[i] / se, 2)}


class FWL:
    """전체 기간 P2 계수 점추정(날짜 고정효과 + 통제) — 자리바꿈용."""
    def __init__(self, P, y, ctrl):
        self.codes = pd.factorize(P['date'].to_numpy())[0]; self.cnt = np.bincount(self.codes).astype(float)
        Zc = np.column_stack([self.dm(P[c].to_numpy(float)) for c in ctrl])
        self.Zc = Zc; self.A = np.linalg.pinv(Zc.T @ Zc)
        dy = self.dm(P[y].to_numpy(float))
        self.ry = dy - Zc @ (self.A @ (Zc.T @ dy))

    def dm(self, v):
        return v - (np.bincount(self.codes, weights=v) / self.cnt)[self.codes]

    def coef(self, e):
        de = self.dm(np.asarray(e, float))
        re = de - self.Zc @ (self.A @ (self.Zc.T @ de))
        den = float(re @ re)
        return float(re @ self.ry) / den * 100 if den > 0 else float('nan')


STATE = {}


def build_module(fams, K):
    fam_idx = [[MEMBERS.index(x) for x in v] for v in fams.values()]
    j_sec = MEMBERS.index('sector_nonconfirm')

    def vote_sell_fam(d, ctx):
        return pd.Series(fam_on(members(d, ctx), fam_idx).sum(1) >= K, index=d.index)

    def sector_nonconfirm(d, ctx):
        return pd.Series(members(d, ctx)[:, j_sec], index=d.index)

    def rep_eq12_sameday(d, ctx):
        return pd.Series(members(d, ctx).sum(1) >= 2, index=d.index)

    def rep_fam_sameday(d, ctx):
        return pd.Series(fam_on(members(d, ctx), fam_idx, w=1).sum(1) >= K, index=d.index)

    def rowmask(d, ctx):
        members(d, ctx)
        return avail(d, ctx)

    m = types.ModuleType('turnpts_sell_vote')
    m.CANDS = {f.__name__: f for f in (vote_sell_fam, sector_nonconfirm, rep_eq12_sameday, rep_fam_sameday)}
    m.STATE = ()
    m.AUX_UPFIRST = True
    m.ROWMASK = rowmask
    m.POST = lambda P, R, ctrl, ctx, data: post(P, R, ctrl, ctx, data, fam_idx, K)
    sys.modules['turnpts_sell_vote'] = m
    return m


def post(P, R, ctrl, ctx, data, fam_idx, K):
    t0 = time.time()
    split = TP.SPLIT
    X = {}
    P['h'] = P['date'].dt.year.astype(str) + 'H' + ((P['date'].dt.month > 6) + 1).astype(str)
    # 종목별 F를 패널 행에 붙임
    Fcol = np.zeros(len(P)); vcheck = np.zeros(len(P), bool); structs = []
    grp = P.groupby('t', sort=False).indices
    for t, rows in grp.items():
        d = data[t]; ctx['t'] = t
        M = members(d, ctx)
        pos = d.index.get_indexer(P['date'].to_numpy()[rows])
        F = fam_on(M, fam_idx).sum(1)
        Fcol[rows] = F[pos]; vcheck[rows] = first_np(F >= K)[pos]
        s0 = max(0, int(pos.min()) - (WIN - 1))
        structs.append((rows, pos - s0, M[s0:].copy()))
    P['F'] = Fcol; P['Fc'] = np.minimum(Fcol, 3)
    X['F_dist_all'] = {str(int(k)): int(v) for k, v in P['F'].value_counts().sort_index().items()}
    X['rebuild_mismatch'] = int((vcheck != (P['e_vote_sell_fam'] > 0).to_numpy()).sum())
    ev = 'e_vote_sell_fam'
    pers = (('all', slice(None)), ('is', P['date'] < split), ('oos', P['date'] >= split))
    # ── 추가 계수(해석 메모 6) ──
    P['one_only'] = ((P['F'] == 1) & (P[ev] == 0)).astype(float)
    P['any_on'] = (P['F'] >= 1).astype(float)
    add = {}
    for nm, m in pers:
        Q = P[m]
        b, V, n = fe_multi(Q, 'y2', [ev, 'one_only'], ctrl, 'q')
        se = math.sqrt(V[0, 0] + V[1, 1] - 2 * V[0, 1])
        b2, V2, _ = fe_multi(Q, 'y2', [ev, 'any_on'], ctrl, 'q')
        add[nm] = {'vs_one_only': {'event': _co(b, V, 0), 'one_only': _co(b, V, 1), 'contrast_coef': r_((b[0] - b[1]) * 100),
                                   'contrast_t': r_((b[0] - b[1]) / se, 2) if se > 0 else None},
                   'vs_any_on': {'event': _co(b2, V2, 0), 'any_on': _co(b2, V2, 1)}, 'n': n}
    X['added_value'] = add
    # ── 투여량(vote_dose_sell) ──
    dose = {}
    for nm, m in pers:
        Q = P[m]
        dose[nm] = {'q': TP.reg(Q, 'y2', 'Fc', ctrl, 'q'), 'h': TP.reg(Q, 'y2', 'Fc', ctrl, 'h')}
    for k_ in (1, 2):
        P[f'f{k_}'] = (P['F'] == k_).astype(float)
    P['f3'] = (P['F'] >= 3).astype(float)
    b, V, n = fe_multi(P, 'y2', ['f1', 'f2', 'f3'], ctrl, 'q')
    dose['dummies_all'] = {'F1': _co(b, V, 0), 'F2': _co(b, V, 1), 'F3p': _co(b, V, 2), 'n': n}
    dose['monotone'] = bool(b[0] < b[1] < b[2])
    dose['aux_upfirst'] = {nm: TP.reg(P[m].assign(yu=(P[m]['out'] == 1).astype(float)), 'yu', 'Fc', ctrl, 'q') for nm, m in pers}
    dose['mfe_warn'] = TP.reg(P, 'mfe', 'Fc', ctrl, 'q')
    X['dose'] = dose
    print('추가 계수·투여량 끝', round(time.time() - t0), '초', file=sys.stderr)
    # ── 자리바꿈(해석 메모 8) ──
    fw = FWL(P, 'y2', ctrl)
    obs_fam = fw.coef(P[ev].to_numpy()); obs_dose = fw.coef(P['Fc'].to_numpy())
    rng = np.random.default_rng(SEED)
    n = len(P); mcols = len(MEMBERS)

    def one():
        vote = np.zeros(n); Fc = np.zeros(n)
        for rows, pr, Mseg in structs:
            L = len(Mseg)
            if L < 2:
                F = fam_on(Mseg, fam_idx).sum(1)
            else:
                sh = rng.integers(1, L, size=mcols)
                Rm = np.empty_like(Mseg)
                for j in range(mcols):
                    Rm[:, j] = np.roll(Mseg[:, j], sh[j])
                F = fam_on(Rm, fam_idx).sum(1)
            vote[rows] = first_np(F >= K)[pr]; Fc[rows] = np.minimum(F[pr], 3)
        return fw.coef(vote), fw.coef(Fc)
    B = 1000; tp = time.time(); nulls = [one() for _ in range(10)]
    per_it = (time.time() - tp) / 10
    note = f'1회 약 {per_it:.2f}초'
    if per_it * B > 25 * 60:
        B = 200; note += ' — 1,000회가 25분을 넘을 것 같아 결과 보기 전에 200회로 줄임'
    nulls += [one() for _ in range(B - 10)]
    nf_ = np.array([x[0] for x in nulls]); nd_ = np.array([x[1] for x in nulls])
    X['perm'] = {'B': B, 'seed': SEED, 'note': note, 'method': '종목 안 구성원별 첫날 사건 순환 이동 → 같은 규칙 재구성 → 전체 기간 P2 계수(FWL)',
                 'fam': {'obs': r_(obs_fam), 'null_mean': r_(nf_.mean()), 'null_p95': r_(np.percentile(nf_, 95)),
                         'p_upper': r_((1 + (nf_ >= obs_fam).sum()) / (1 + B), 4), 'rank_pct': r_(100 * (nf_ < obs_fam).mean(), 1)},
                 'dose': {'obs': r_(obs_dose), 'null_mean': r_(nd_.mean()), 'null_p95': r_(np.percentile(nd_, 95)),
                          'p_upper': r_((1 + (nd_ >= obs_dose).sum()) / (1 + B), 4), 'rank_pct': r_(100 * (nd_ < obs_dose).mean(), 1)}}
    print('자리바꿈 끝', B, round(time.time() - t0), '초', file=sys.stderr)
    # ── 7월 사례(보고만) ──
    X['case_july'] = case_july(data, ctx, fam_idx, K)
    X['rowmask'] = {'tickers_failed': dict(ctx['cache'].get('vs_fail', {}))}
    X['took_post_s'] = round(time.time() - t0)
    R['vote_extra'] = X


def case_july(data, ctx, fam_idx, K):
    """6/22~8/14 날마다 F 분포·투표 사건 종목 수·평소(2025-07~2026-06) 배수, 종목별 자기 고점(6/22~7/24) ±5거래일 포착률 vs 우연, 지연 중앙값, SPY 고점 7/10 전후 5일."""
    w0, w1 = pd.Timestamp('2026-06-22'), pd.Timestamp('2026-08-14')
    b0, b1 = pd.Timestamp('2025-07-01'), pd.Timestamp('2026-06-19')
    spy = ctx['spy']; idx = spy.index
    daily_ev = pd.Series(0.0, index=idx); Fcnt = {}
    hit = 0; tot = 0; chance = 0.0; lags = []
    for t, d in data.items():
        ctx['t'] = t
        M = members(d, ctx); F = fam_on(M, fam_idx).sum(1); e = first_np(F >= K)
        es = pd.Series(e, index=d.index); Fs = pd.Series(F, index=d.index)
        daily_ev = daily_ev.add(es.astype(float), fill_value=0)
        for dt_, f in Fs[w0:w1].items():
            Fcnt.setdefault(dt_, np.zeros(len(fam_idx) + 1, int))[min(int(f), len(fam_idx))] += 1
        seg = d['c']['2026-06-22':'2026-07-24']
        if len(seg) < 10: continue
        x = seg.idxmax(); i = d.index.get_loc(x); win = d.index[max(0, i - 5):i + 6]
        rate = float(es[b0:b1].mean()) if len(es[b0:b1]) else 0.0
        wv = es.reindex(win).fillna(False)
        tot += 1; chance += 1 - (1 - rate) ** len(win)
        if wv.any():
            hit += 1; lags.append(int(d.index.get_loc(wv[wv].index[0]) - i))
    base = float(daily_ev[b0:b1].mean())
    out = {'note': case_july.__doc__, 'K': K, 'base_events_per_day': r_(base, 2),
           'days': {str(k.date()): {'F_dist': v.tolist(), 'vote_events': int(daily_ev.get(k, 0)),
                                    'x_base': r_(daily_ev.get(k, 0) / base, 1) if base > 0 else None}
                    for k, v in sorted(Fcnt.items())},
           'own_high_capture': {'hit': hit, 'of': tot, 'hit_pct': r_(100 * hit / max(1, tot), 1), 'chance_pct': r_(100 * chance / max(1, tot), 1),
                                'lag_median_days': r_(float(np.median(lags)), 1) if lags else None,
                                'lag_note': '자기 고점 → 창(±5) 안 첫 투표 사건, 음수 = 고점보다 먼저'}}
    ref = pd.Timestamp('2026-07-10')
    if idx[-1] >= ref:
        j = int(idx.searchsorted(ref)); ww = idx[max(0, j - 5):j + 6]
        out['spy_high_0710_pm5'] = {str(x.date()): {'vote_events': int(daily_ev.get(x, 0)),
                                                    'F_ge_K_tickers': int(Fcnt[x][K:].sum()) if x in Fcnt else None} for x in ww}
    return out


def verdict(R, N, pre):
    thr = thr_of(N)
    g = R['gate']['by']; X = R['vote_extra']; c = R['cands']
    o = c['vote_sell_fam']; s = c['sector_nonconfirm']
    gt = lambda x, k: (x or {}).get(k)
    fam = {'main_p2_dnfirst': {p: o['p2'][p] for p in ('all', 'is', 'oos')} if 'p2' in o else None,
           'gate': g.get('vote_sell_fam'),
           'added_t_one_only': gt(X['added_value']['all']['vs_one_only'], 'contrast_t'),
           'added_t_any_on': gt(X['added_value']['all']['vs_any_on']['event'], 't'),
           'oos_vote_vs_best_single': [gt(o.get('p2', {}).get('oos'), 'coef'), gt(s.get('p2', {}).get('oos'), 'coef')],
           'perm': X['perm']['fam']}
    why = []
    if not (fam['gate'] or {}).get('pass'): why += ['정식 관문: ' + w for w in (fam['gate'] or {}).get('why', ['결과 없음'])]
    if not ((fam['added_t_one_only'] or 0) >= 2.0 and (fam['added_t_any_on'] or 0) >= 2.0):
        why.append(f"추가 계수 t 1개만 {fam['added_t_one_only']} / 1개 이상 {fam['added_t_any_on']} (둘 다 ≥2.0)")
    a_, b_ = fam['oos_vote_vs_best_single']
    if a_ is None or b_ is None or not a_ > b_: why.append(f'표본 밖 투표 {a_}%p ≤ 최선 단일 sector_nonconfirm {b_}%p')
    if not (X['perm']['fam']['p_upper'] or 1) <= 0.05: why.append(f"자리바꿈 p {X['perm']['fam']['p_upper']} > 0.05")
    fam['pass'] = not why; fam['why'] = why
    ta = gt(o.get('p2', {}).get('all'), 't')
    fam['opposite_sig'] = bool(ta is not None and ta <= -thr)
    fam['opposite_note'] = '반대 부호 유의 — hold_warning 되풀이로 기록만(새 가설 안 만듦)' if fam['opposite_sig'] else None
    d = X['dose']
    tq, th = gt(d['all']['q'], 't'), gt(d['all']['h'], 't')
    tmin = min(x for x in (tq, th) if x is not None) if (tq is not None or th is not None) else None
    dose = {'slope_all_q': d['all']['q'], 'slope_all_h': d['all']['h'], 't_used(작은 쪽)': tmin,
            'is': d['is']['q'], 'oos': d['oos']['q'], 'is_h': d['is']['h'], 'oos_h': d['oos']['h'],
            'dummies': d['dummies_all'], 'monotone': d['monotone'], 'perm': X['perm']['dose']}
    why = []
    if tmin is None or tmin < thr: why.append(f'기울기 t(분기·반기 중 작은 쪽) {tmin} < {thr:.2f}')
    ti = min([x for x in (gt(d['is']['q'], 't'), gt(d['is']['h'], 't')) if x is not None] or [0])
    to = min([x for x in (gt(d['oos']['q'], 't'), gt(d['oos']['h'], 't')) if x is not None] or [0])
    if ti < 2.0 or to < 2.0: why.append(f'안/밖 t {ti}/{to} (각 ≥2.0 같은 부호)')
    if not d['monotone']: why.append('F 단조 아님(F1 < F2 < F3+ 아님)')
    if not (X['perm']['dose']['p_upper'] or 1) <= 0.05: why.append(f"자리바꿈 p {X['perm']['dose']['p_upper']} > 0.05")
    dose['pass'] = not why; dose['why'] = why
    dose['opposite_sig'] = bool(tmin is not None and max(x for x in (tq, th) if x is not None) <= -thr)
    rep = {k: {'p2': c[k].get('p2'), 'p2_indep': c[k].get('p2_indep'), 'n_events': c[k].get('n_events'),
               'n_is': c[k].get('n_is'), 'n_oos': c[k].get('n_oos'), 'desc_all': (c[k].get('desc') or {}).get('all'),
               'gate_would_be': g.get(k)} for k in ('rep_eq12_sameday', 'rep_fam_sameday')}
    single = {'p2': s.get('p2'), 'n_events': s.get('n_events'), 'note': '최선 단일(prereg 고정) — 같은 패널 재계산'}
    return {'thr': round(thr, 3), 'vote_sell_fam': fam, 'vote_dose_sell': dose, 'best_single_sector_nonconfirm': single,
            'report_only': rep,
            'fail_line': '실패면 꼭지를 종목 신호 묶음으로 짚는 길 닫음(prereg5)' if not fam['pass'] else None}


def main_run(a):
    pre = prereg(); N = int(pre['N_after'])
    pk = json.load(open(a.precheck_file))
    if not pk.get('testable') or pk.get('K') is None:
        json.dump({'what': 'prereg5 매도 투표 — 사전 점검에서 시험 불가', 'precheck': a.precheck_file, 'K_note': pk.get('K_note')},
                  open(os.path.join(a.out, 'result_vote_sell.json'), 'w'), ensure_ascii=False, indent=1)
        return
    fams, K = pk['families_final'], int(pk['K'])
    if a.local:
        TP.SPLIT = pd.Timestamp(a.local_split)   # 코드 점검 때만
    build_module(fams, K)
    ns = argparse.Namespace(side='sell', set='_vote', since=a.since, max=a.max, local=a.local, check=False, n_total=N, out=a.out)
    TP.run('sell', ns)
    sfx = '_local' if a.local else ''
    p = os.path.join(a.out, f'result_sell_vote{sfx}.json')
    R = json.load(open(p))
    out = {'what': 'prereg5 신호 묶음(투표) 매도 쪽 — vote_sell_fam·vote_dose_sell 본계산(결과 회귀 한 번) + 보고만 + 7월 사례',
           'prereg': 'chart/db/turnpts/prereg5.json', 'precheck': 'chart/db/turnpts/vote_precheck_sell.json',
           'families': fams, 'K': K, 'window': WIN, 'N': N, 'asof': R['asof'], 'n_tickers': R['n_tickers'],
           'notes': __doc__.split('해석 메모')[1].split('"""')[0].strip(),
           'verdict': verdict(R, N, pre), 'extra': R.pop('vote_extra'), 'raw': R}
    json.dump(out, open(os.path.join(a.out, f'result_vote_sell{sfx}.json'), 'w'), ensure_ascii=False, indent=1)
    os.remove(p)
    print('끝 vote_sell', file=sys.stderr)


# ═════════════ ③ 시장(SPY) 표 — 보고만 ═════════════
def mkt(a):
    t0 = time.time()
    import turnpts_mkt as MK
    spy, data, nt = MK.load_all(a.local)
    Fs, gp = MK.compute_all(spy, data)
    idx = spy.index; n = len(idx)
    C5 = ['m_undercut', 'm_wvf_fade', 'm_dc_up', 'm_gauge', 'm_zweig']
    C3 = C5[:3]
    on = {k: onwin(TP.first_day(Fs[k]).to_numpy())[:, 0] for k in C5 if k in Fs}
    ok = {k: np.arange(n) >= 60 for k in C3}
    if 'm_gauge' in Fs:   # 문턱은 상태일에만 값이 있음 — 문턱이 처음 생긴 날부터는 상태가 아닌 날도 '안 켜짐'(결측 아님). 12/14 첫 판은 상태일만 넣은 잘못을 고침
        th = gp['thr'].to_numpy(); f0 = int(np.argmax(np.isfinite(th))) if np.isfinite(th).any() else n
        ok['m_gauge'] = (np.arange(n) >= f0) & gp['G'].reindex(idx).notna().to_numpy()
    if 'm_zweig' in Fs: ok['m_zweig'] = TP.build_ctx(data, spy, None, {})['udB'].reindex(idx).notna().to_numpy()
    c, o1 = spy['c'], spy['o'].shift(-1)
    r20 = (c.shift(-20) / o1 - 1).to_numpy()
    fmin = pd.concat([c.shift(-k) for k in range(1, 21)], axis=1).min(axis=1, skipna=False)
    dd5 = (fmin / c - 1 <= -0.05).astype(float).where(fmin.notna()).to_numpy()
    eh = json.load(open(os.path.join(OUT, 'exposure_hist.json'), encoding='utf-8'))
    ecol = eh['cols']; er = pd.DataFrame(eh['rows'], columns=ecol)
    er['d'] = pd.to_datetime(er['주 마지막 거래일'])
    zone = pd.Series(er['바닥 구간'].to_numpy(), index=er['d']).sort_index()
    zon = zone.reindex(idx, method='ffill').where(idx >= zone.index[0])   # t 이하 가장 최근 주

    def thin(mask):
        keep = np.zeros(n, bool); last = -10 ** 9
        for i in np.flatnonzero(mask):
            if i - last > 20: keep[i] = True; last = i
        return keep

    def cell(mask):
        mask = mask & np.isfinite(r20) & np.isfinite(dd5)
        k = thin(mask)
        o = {'n_days': int(mask.sum()), 'n_indep': int(k.sum())}
        if k.sum():
            o.update(r20_mean=r_(np.nanmean(r20[k]) * 100), dd5_share=r_(np.nanmean(dd5[k]) * 100, 1),
                     r20_mean_alldays=r_(np.nanmean(r20[mask]) * 100), dd5_share_alldays=r_(np.nanmean(dd5[mask]) * 100, 1),
                     up_share=r_((r20[k] > 0).mean() * 100, 1))
        if k.sum() < 30: o['flag'] = '표본 적음'
        return o

    def table(cs):
        allok = np.all([ok[k] for k in cs], axis=0)
        cnt = np.sum([on[k] for k in cs], axis=0)
        T_ = {'valid_from': str(idx[int(np.argmax(allok))].date()) if allok.any() else None,
              'all_days': cell(allok), 'by_count': {str(L): cell(allok & (cnt == L)) for L in range(len(cs) + 1)}}
        return T_, cnt, allok
    T5, cnt5, ok5 = table(C5)
    T3, cnt3, ok3 = table(C3)
    zones = ['바닥 미확인', '바닥 시도 중', '바닥 확인 가능성 높음']
    zv = zon.to_numpy()
    cross = {str(L): {z: cell(ok5 & (cnt5 == L) & (zv == z)) for z in zones} for L in range(6)}
    cross_any = {str(L): {z: cell(ok5 & (cnt5 >= L) & (zv == z)) for z in zones} for L in (1, 2, 3)}
    jul = {str(x.date()): int(cnt5[i]) for i, x in enumerate(idx) if pd.Timestamp('2026-06-22') <= x <= pd.Timestamp('2026-08-14')}
    R = {'what': 'prereg5 report_only — SPY 시장 매수 후보 5개 10거래일 창 켜진 수별 표(보고만, 검정 아님)',
         'asof': str(idx[-1].date()), 'spy_start': str(idx[0].date()), 'n_stocks': len(data), 'n_universe': nt,
         'cands': C5, 'window': WIN, 'indep_gap': 20,
         'defs': {'r20': 't+1 시가 → t+20 종가(%)', 'dd5': 't+1~t+20 종가 최저 ÷ t 종가 − 1 ≤ −5% 비율(%)',
                  'zone': 'exposure_hist.json t 이하 가장 최근 주의 바닥 구간(2006~)', 'flag': '독립 30건 미만 = 표본 적음'},
         'table5': T5, 'table3_spy_only_1993': T3, 'cross_zone_exact': cross, 'cross_zone_atleast': cross_any,
         'july_count5': jul, 'took_s': round(time.time() - t0)}
    fn = 'result_vote_mkt' + ('_local' if a.local else '') + '.json'
    json.dump(R, open(os.path.join(a.out, fn), 'w'), ensure_ascii=False, indent=1)
    print('끝 vote_mkt', R['took_s'], '초', file=sys.stderr)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--precheck', action='store_true')
    ap.add_argument('--mkt', action='store_true')
    ap.add_argument('--since', default='2004-01-01')
    ap.add_argument('--max', type=int, default=0)
    ap.add_argument('--local', action='store_true')
    ap.add_argument('--local-split', default='2026-03-01', help='--local 코드 점검 때만 쓰는 가짜 경계')
    ap.add_argument('--check-n', type=int, default=4)
    ap.add_argument('--precheck-file', default=PCK)
    ap.add_argument('--out', default=OUT)
    A_ = ap.parse_args()
    try:
        (precheck if A_.precheck else mkt if A_.mkt else main_run)(A_)
    except Exception:
        tb = traceback.format_exc()
        nm = 'vote_sell_error' + ('_pre' if A_.precheck else '_mkt' if A_.mkt else '') + ('_local' if A_.local else '') + '.json'
        json.dump({'error': tb[-3000:]}, open(os.path.join(A_.out, nm), 'w'), ensure_ascii=False, indent=1)
        print(tb, file=sys.stderr)
        sys.exit(1)
