"""매수·매도 변곡점 신호 백테스트 공통 틀 (2026-12-13 석스님 "변곡점 찾는데 유용한 방법 … 매수 매도 시점 각각")

후보 찾기: Fable·GPT 아스트라 6.3 각자(core/council/2026-12-13-turnpts/F1.json·G1.json) → 합친 사전 등록 chart/db/turnpts/prereg.json.
후보 수식: 매수 쪽 chart/tools/turnpts_buy.py, 매도 쪽 chart/tools/turnpts_sell.py — 각 파일의 CANDS = {id: 함수(d, ctx) → bool Series(원조건 F)}.
깃허브 Actions(core/heavy 이름 turnpts_buy / turnpts_sell)에서 돈다.
  python3 chart/tools/turnpts.py --side buy|sell [--local] [--max N] [--check]

원칙(사전 등록과 같음)
- 룩어헤드 금지: 후보 함수는 t 종가까지만. 진입 t+1 시가. 사건 = F & ~F.shift(1)(첫날만), 앞 250봉 버림.
- P1: t+1 시가 → t+20 종가, SPY 같은 구간 뺀 초과 수익(매수 +, 매도 − 기대). 비용 왕복 0.20%는 사건 평균 순효과에 따로.
- P2(주 측정): 삼중 장벽 — 진입가 ± 2×ATR20(Wilder, t에 고정), t+1~t+20. 매일 시가 먼저(둘째 날부터), 그다음 고가·저가. 같은 날 양쪽 다 닿으면 '모호'(실패로 셈, 모호 비율 공개), 안 닿으면 실패.
  y_buy = 위 먼저, y_sell = 아래 먼저. 선형확률 회귀.
- 회귀: 모든 종목·모든 날 패널, 날짜 고정효과(날짜마다 평균 빼기) + 분기 군집 표준오차(tvpicks.fe_reg).
  통제: RSI14·200일선 거리·12-1 모멘텀·20일 변동성·RSI<30·RSI>70 + 쪽별 대조군(매수: 20일 신저가·1일 −2σ 급락·52주 고점 대비 낙폭 / 매도: 20일 신고가·1일 +2σ 급등·52주 고점 근접).
- 표본 안 2004~2016(결과가 2017로 넘어가는 마지막 20일 제외) / 밖 2017~. 섹터 조정(날짜×섹터 평균 뺌), 독립 사건(같은 종목 20거래일 간격), 해마다 부호,
  2012~ 기존 모델 콜(같은 쪽, t−14~t) 통제, 실적 추정일(t−2~t 안에 |1일|≥3σ & 거래량≥3배) 뺀 보조, 낙폭 −50% 이하 뺀 보조(매수).
"""
import argparse, importlib, json, math, os, sys, time
from statistics import NormalDist

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import tvpicks as T   # load, rsi, fe_reg, fwd_excess

SPLIT = pd.Timestamp('2017-01-01')
H = 20
W = 250
COST_RT = 0.002


# ───────────── 공통 도구(후보 파일도 씀) ─────────────
def atr_w(d, n=20):
    """Wilder ATR — 첫 값은 첫 n개 TR 산술평균."""
    pc = d['c'].shift()
    tr = pd.concat([d['h'] - d['l'], (d['h'] - pc).abs(), (d['l'] - pc).abs()], axis=1).max(axis=1)
    a = tr.to_numpy().astype(float); out = np.full(len(a), np.nan)
    if len(a) > n:
        out[n] = np.nanmean(a[1:n + 1])
        for i in range(n + 1, len(a)):
            out[i] = (out[i - 1] * (n - 1) + a[i]) / n
    return pd.Series(out, index=d.index)


def first_day(F):
    F = F.fillna(False).astype(bool)
    return F & ~F.shift(1, fill_value=False)


# ───────────── 결과 칸 ─────────────
def barrier(d, A):
    """삼중 장벽 결과 코드: 1 위 먼저, -1 아래 먼저, 2 모호, 0 안 닿음. 진입 t+1 시가, 장벽 ±2×A[t]."""
    o, h, l = d['o'].to_numpy(), d['h'].to_numpy(), d['l'].to_numpy(); a = A.to_numpy(); n = len(o)
    out = np.full(n, np.nan); mae = np.full(n, np.nan); mfe = np.full(n, np.nan)
    for t in range(n - H - 1):
        if not np.isfinite(a[t]) or a[t] <= 0: continue
        e = o[t + 1]; up, dn = e + 2 * a[t], e - 2 * a[t]; res = 0
        for k in range(1, H + 1):
            j = t + k
            if k > 1:
                if o[j] >= up: res = 1; break
                if o[j] <= dn: res = -1; break
            hu, hd = h[j] >= up, l[j] <= dn
            if hu and hd: res = 2; break
            if hu: res = 1; break
            if hd: res = -1; break
        out[t] = res
        seg_l, seg_h = l[t + 1:t + H + 1], h[t + 1:t + H + 1]
        mae[t] = (seg_l.min() - e) / a[t]; mfe[t] = (seg_h.max() - e) / a[t]
    return out, mae, mfe


def near_ext(d, A, side):
    """보조: 진입가가 [t−10, t+20] 극값(매수 저가 최저 / 매도 고가 최고)에서 1×ATR 안."""
    e = d['o'].shift(-1)
    if side == 'buy':
        ext = pd.concat([d['l'].rolling(11).min(), d['l'][::-1].rolling(H, min_periods=H).min()[::-1].shift(-1)], axis=1).min(axis=1)
        return ((e - ext) <= A).astype(float).where(e.notna() & A.notna())
    ext = pd.concat([d['h'].rolling(11).max(), d['h'][::-1].rolling(H, min_periods=H).max()[::-1].shift(-1)], axis=1).max(axis=1)
    return ((ext - e) <= A).astype(float).where(e.notna() & A.notna())


def calls(t):
    p = os.path.join(ROOT, 'chart', 'data', 'h', t + '.json')
    if not os.path.exists(p): return {'buy': [], 'sell': []}
    cs = json.load(open(p)).get('calls') or []
    return {s: [pd.Timestamp(c[0]) for c in cs if c[1] == s] for s in ('buy', 'sell')}


# ───────────── 문맥(시장·횡단면) ─────────────
def build_ctx(data, spy, vix, sectors):
    C = pd.DataFrame({t: d['c'] for t, d in data.items()}).sort_index()
    C = C[C.index >= spy.index[0]]
    R = np.log(C / C.shift(1))
    sma50 = C.rolling(50).mean()
    valid = C.notna() & sma50.notna()
    breadth50 = ((C > sma50) & valid).sum(axis=1) / valid.sum(axis=1).replace(0, np.nan)
    up, dn = (R > 0).sum(axis=1), (R < 0).sum(axis=1)
    udB = (up / (up + dn)).where((up + dn) >= 100)
    return {'spy': spy, 'vix': vix, 'C': C, 'R': R, 'breadth50': breadth50, 'udB': udB, 'sector': sectors,
            'cache': {}, 't': None}


# ───────────── 회귀 ─────────────
def nz(x):
    return None if x is None or not np.isfinite(x) else x


def reg(Q, y, ev, ctrl, cl='q'):
    Q = Q.dropna(subset=[y, ev] + list(ctrl))
    if Q[ev].sum() < 30: return None
    c, tv, n = T.fe_reg(Q, y, ev, ctrl, cl)
    return {'coef': c, 't': tv, 'n': n, 'qtrs': int(Q.loc[Q[ev] > 0, 'q'].nunique())}


def run(side, a):
    t0 = time.time()
    mod = importlib.import_module('turnpts_' + side + a.set)
    CANDS = mod.CANDS
    STATES = set(getattr(mod, 'STATE', ()))
    U = json.load(open(os.path.join(ROOT, 'chart', 'db', 'universe.json')))
    tick = [x['t'] for x in U['list'] if not x.get('auto')]
    sectors = {x['t']: x.get('sector', '?') for x in U['list']}
    if a.max: tick = tick[:a.max]
    data = T.load(tick + ['SPY', '^VIX'], a.since, local=a.local)
    spy = data.pop('SPY'); vixd = data.pop('^VIX', None)
    vix = vixd['c'] if vixd is not None else None
    data = {t: d[~d.index.duplicated()] for t, d in data.items() if len(d) >= (W + 150 if not a.local else 120)}
    print('종목', len(data), '기간', spy.index[0].date(), '~', spy.index[-1].date(), 'VIX', vix is not None, file=sys.stderr)
    ctx = build_ctx(data, spy, vix, sectors)
    if a.check:
        return check(CANDS, data, ctx)
    rows = []; fail = {}
    w = 0 if a.local else W
    for t, d in data.items():
        ctx['t'] = t
        A = atr_w(d, 20)
        r14 = T.rsi(d['c'], 14); ret = d['c'].pct_change(); vol20 = ret.rolling(20).std()
        out, mae, mfe = barrier(d, A)
        ev = {}
        for k, f in CANDS.items():
            try:
                raw = f(d, ctx).reindex(d.index)
                # 상태형(모듈 STATE, 3차 엘더)은 켜진 날 모두가 표본 — 첫날만 처리 안 함. 독립 사건은 아래 20거래일 간격 그대로.
                ev[k] = raw.fillna(False).astype(bool) if k in STATES else first_day(raw)
            except Exception as e:
                fail[k] = f'{t}: {e!r}'[:200]; ev[k] = pd.Series(False, index=d.index)
        cl = calls(t)[side]
        cflag = pd.Series(0.0, index=d.index)
        for cd in cl:
            cflag[(d.index >= cd) & (d.index <= cd + pd.Timedelta(days=21))] = 1.0   # t−14거래일 ≈ 달력 21일 안 콜
        big = (ret.abs() >= 3 * ret.rolling(60).std().shift()) & (d['v'] >= 3 * d['v'].shift(1).rolling(50).mean())
        earn = big.rolling(3).max().fillna(0)
        dd52 = d['c'] / d['c'].rolling(252).max() - 1
        df = pd.DataFrame({
            'date': d.index, 't': t, 'sec': sectors.get(t, '?'),
            'ex20': T.fwd_excess(d, spy, H).to_numpy(), 'ex5': T.fwd_excess(d, spy, 5).to_numpy(),
            'out': out, 'mae': mae, 'mfe': mfe, 'near': near_ext(d, A, side).to_numpy(),
            'rsi': r14.to_numpy(), 'dist': (d['c'] / d['c'].rolling(200).mean() - 1).to_numpy(),
            'mom': (d['c'].shift(21) / d['c'].shift(252) - 1).to_numpy(), 'vol': vol20.to_numpy(),
            'r30': (r14 < 30).astype(float).to_numpy(), 'r70': (r14 > 70).astype(float).to_numpy(),
            'low20': (d['c'] <= d['c'].rolling(20).min()).astype(float).to_numpy(),
            'high20': (d['c'] >= d['c'].rolling(20).max()).astype(float).to_numpy(),
            'drop2': (ret < -2 * vol20.shift()).astype(float).to_numpy(), 'rise2': (ret > 2 * vol20.shift()).astype(float).to_numpy(),
            'dd52': dd52.to_numpy(), 'call': cflag.to_numpy(), 'earn': earn.to_numpy(),
            **{'e_' + k: v.astype(float).to_numpy() for k, v in ev.items()}})
        rm = getattr(mod, 'ROWMASK', None)   # 선택(신호 묶음 2026-12-14): 구성 신호가 계산 안 되는 행(결측)을 미발생으로 두지 않고 뺌 — 없으면 예전과 같음
        if rm is not None:
            keep = np.asarray(rm(d, ctx), bool)
            rows.append(df.iloc[w:][keep[w:]])
        else:
            rows.append(df.iloc[w:])
    P = pd.concat(rows, ignore_index=True)
    P = P.dropna(subset=['ex20', 'out', 'rsi', 'dist', 'mom', 'vol', 'dd52'])
    # 표본 안 마지막 20거래일(결과가 2017로 넘어감) 제외
    dates = np.sort(P['date'].unique()); cut = dates[dates < SPLIT]
    if len(cut) > H: P = P[~((P['date'] > cut[-H - 1]) & (P['date'] < SPLIT))]
    P['q'] = P['date'].dt.to_period('Q').astype(str); P['yr'] = P['date'].dt.year
    P['y2'] = ((P['out'] == 1) if side == 'buy' else (P['out'] == -1)).astype(float)
    P['amb'] = (P['out'] == 2).astype(float); P['none'] = (P['out'] == 0).astype(float)
    for y in ('ex20', 'y2'):
        P[y + 's'] = P[y] - P.groupby(['date', 'sec'])[y].transform('mean')
    base = ['rsi', 'dist', 'mom', 'vol', 'r30', 'r70']
    extra = ['low20', 'drop2', 'dd52'] if side == 'buy' else ['high20', 'rise2', 'dd52']
    ctrl = base + extra
    sgn1 = 1 if side == 'buy' else -1
    R = {'side': side, 'asof': str(spy.index[-1].date()), 'n_tickers': len(data), 'split': str(SPLIT.date()), 'horizon': H,
         'controls': ctrl, 'fail': fail, 'cands': {}}
    is_, oos = P['date'] < SPLIT, P['date'] >= SPLIT
    for k in CANDS:
        e = 'e_' + k
        E = P[P[e] > 0]
        o = {'n_events': int(len(E)), 'n_is': int((E['date'] < SPLIT).sum()), 'n_oos': int((E['date'] >= SPLIT).sum()),
             'fires_per_stock_year': round(len(E) / max(1, P.groupby('t').size().sum() / 252), 3)}
        if len(E) < 30:
            R['cands'][k] = o; continue
        # 사건 날 기술 통계(비용 뺀 방향 순효과·장벽·MAE/MFE·극값 근접)
        def desc(X):
            return {'n': int(len(X)), 'p1_net': round(float((sgn1 * X['ex20']).mean() - COST_RT) * 100, 3),
                    'up_first': round(float((X['out'] == 1).mean()) * 100, 1), 'dn_first': round(float((X['out'] == -1).mean()) * 100, 1),
                    'amb': round(float((X['out'] == 2).mean()) * 100, 1), 'none': round(float((X['out'] == 0).mean()) * 100, 1),
                    'mae': round(float(X['mae'].mean()), 3), 'mfe': round(float(X['mfe'].mean()), 3), 'near': round(float(X['near'].mean()) * 100, 1)}
        o['desc'] = {'all': desc(E), 'is': desc(E[E['date'] < SPLIT]) if (E['date'] < SPLIT).sum() else None,
                     'oos': desc(E[E['date'] >= SPLIT]) if (E['date'] >= SPLIT).sum() else None,
                     'base_all_days': desc(P)}
        ctrl_k = ctrl
        o['p2'] = {per: reg(P[m], 'y2', e, ctrl_k) for per, m in (('all', slice(None)), ('is', is_), ('oos', oos))}
        o['p1'] = {per: reg(P[m], 'ex20', e, ctrl_k) for per, m in (('all', slice(None)), ('is', is_), ('oos', oos))}
        o['p2_sector'] = {per: reg(P[m], 'y2s', e, ctrl_k) for per, m in (('is', is_), ('oos', oos))}
        o['p1_sector'] = {per: reg(P[m], 'ex20s', e, ctrl_k) for per, m in (('is', is_), ('oos', oos))}
        o['p2_halfyear_cluster'] = reg(P.assign(h=P['date'].dt.year.astype(str) + 'H' + ((P['date'].dt.month > 6) + 1).astype(str)), 'y2', e, ctrl_k, 'h')
        # 독립 사건: 같은 종목 20거래일 간격
        Pi = P[[c for c in P.columns if not c.startswith('e_') or c == e]].copy()
        keep = np.zeros(len(Pi)); last = {}
        for i, (tt, dte, v) in enumerate(zip(Pi['t'].to_numpy(), Pi['date'].to_numpy(), Pi[e].to_numpy())):
            if v > 0:
                if tt not in last or (dte - last[tt]) > np.timedelta64(28, 'D'):
                    keep[i] = 1; last[tt] = dte
        Pi[e] = keep
        o['p2_indep'] = reg(Pi, 'y2', e, ctrl_k)
        o['p2_call2012'] = reg(P[P['date'] >= pd.Timestamp('2012-01-01')], 'y2', e, ctrl_k + ['call'])
        o['p1_call2012'] = reg(P[P['date'] >= pd.Timestamp('2012-01-01')], 'ex20', e, ctrl_k + ['call'])
        o['p2_no_earn'] = reg(P[P['earn'] == 0], 'y2', e, ctrl_k)
        o['aux_p1_5d'] = {per: reg(P[m].dropna(subset=['ex5']), 'ex5', e, ctrl_k) for per, m in (('all', slice(None)), ('is', is_), ('oos', oos))}
        if getattr(mod, 'AUX_UPFIRST', False):   # 3차 보조: 쪽과 무관하게 '위 장벽 먼저' 회귀(매도 쪽 기대 −)
            o['aux_p2_upfirst'] = {per: reg(P[m].assign(yu=lambda X: (X['out'] == 1).astype(float)), 'yu', e, ctrl_k)
                                   for per, m in (('all', slice(None)), ('is', is_), ('oos', oos))}
        if k in STATES:
            o['state'] = True
        if side == 'buy':
            o['p2_no_crash50'] = reg(P[P['dd52'] > -0.5], 'y2', e, ctrl_k)
        else:
            o['mfe_warn'] = reg(P, 'mfe', e, ctrl_k)   # 매도 쪽 역행은 위쪽(MFE) — 1차 mae_warn 정의 실수 고침(보조 칸)
        yrs = {}
        for yr, Q in P.groupby('yr'):
            if Q[e].sum() < 30: continue
            r = reg(Q, 'y2', e, ctrl_k)
            if r: yrs[int(yr)] = r
        o['years'] = yrs
        o['years_pos_share'] = round(sum(v['coef'] > 0 for v in yrs.values()) / len(yrs), 2) if yrs else None
        o['years_no_event'] = int(P['yr'].nunique() - len(yrs))
        R['cands'][k] = o
        print('끝', k, round(time.time() - t0), '초', file=sys.stderr)
    if getattr(mod, 'POST', None) is not None:   # 선택(신호 묶음 2026-12-14): 같은 패널로 추가 계산 — 없으면 예전과 같음
        mod.POST(P, R, ctrl, ctx, data)
    R['gate'] = gate(R, a.n_total)
    R['took_s'] = round(time.time() - t0)
    os.makedirs(a.out, exist_ok=True)
    fn = f'result_{side}{a.set}' + ('_local' if a.local else '') + '.json'
    json.dump(R, open(os.path.join(a.out, fn), 'w'), ensure_ascii=False, indent=1)
    print('끝', side, R['took_s'], '초', file=sys.stderr)


def gate(R, N):
    """사전 등록 관문(chart/db/turnpts/prereg.json gate와 같음). 주 측정 P2."""
    zb = NormalDist().inv_cdf(1 - 0.05 / (2 * N))
    thr = max(3.3, zb)
    sgn1 = 1 if R['side'] == 'buy' else -1
    G = {'N': N, 'thr': round(thr, 3), 'by': {}}
    for k, o in R['cands'].items():
        if 'p2' not in o:
            G['by'][k] = {'pass': False, 'why': ['사건 30건 미만']}; continue
        why = []
        def t(x): return (x or {}).get('t') or 0
        def c(x): return (x or {}).get('coef') or 0
        if t(o['p2']['all']) < thr: why.append(f"P2 전체 t {t(o['p2']['all'])} < {thr:.2f}")
        if t(o['p2']['is']) < 2.5 or t(o['p2']['oos']) < 2.5: why.append(f"P2 안/밖 t {t(o['p2']['is'])}/{t(o['p2']['oos'])} (각 ≥2.5)")
        if sgn1 * t(o['p1']['all']) < 2.0: why.append(f"P1 전체 t {t(o['p1']['all'])} (기대 부호 ≥2.0)")
        if t(o['p2_sector']['is']) < 2.5 or t(o['p2_sector']['oos']) < 2.5: why.append('섹터 조정 안/밖 < 2.5')
        if t(o['p2_indep']) < 2.0: why.append(f"독립 사건 t {t(o['p2_indep'])} < 2.0")
        if t(o['p2_call2012']) < 2.0: why.append(f"2012~ 모델 콜 통제 t {t(o['p2_call2012'])} < 2.0")
        if (o.get('years_pos_share') or 0) < 0.7: why.append(f"해마다 같은 부호 {o.get('years_pos_share')} < 0.7")
        if c(o['p2']['all']) < 2.0: why.append(f"P2 효과 {c(o['p2']['all'])}%p < 2%p")
        if sgn1 * c(o['p1']['all']) < 0.2: why.append(f"P1 효과 {c(o['p1']['all'])}%p (기대 부호 ≥0.2)")
        if ((o['p2']['all'] or {}).get('qtrs') or 0) < 12: why.append('사건 있는 분기 < 12')
        G['by'][k] = {'pass': not why, 'why': why}
    return G


def check(CANDS, data, ctx):
    """룩어헤드 검사: 전체로 계산한 t일 F = t일까지 자른 자료로 계산한 F (앞 3종목, 자른 지점 여러 개)."""
    bad = []
    for t in list(data)[:3]:
        d = data[t]; ctx['t'] = t
        for k, f in CANDS.items():
            full = f(d, ctx).reindex(d.index).fillna(False).astype(bool)
            for cut in (len(d) - 60, len(d) - 25, len(d) - 3):
                if cut < 50: continue
                sub = {kk: (vv.loc[:d.index[cut - 1]] if hasattr(vv, 'loc') and isinstance(vv, (pd.Series, pd.DataFrame)) else vv) for kk, vv in ctx.items()}
                sub['spy'] = ctx['spy'].loc[:d.index[cut - 1]]; sub['cache'] = {}; sub['t'] = t
                part = f(d.iloc[:cut], sub).reindex(d.index[:cut]).fillna(False).astype(bool)
                if bool(full.iloc[cut - 1]) != bool(part.iloc[-1]) or (full.iloc[:cut] != part).sum() > 0:
                    bad.append((t, k, cut, int((full.iloc[:cut] != part).sum())))
    print('룩어헤드 의심', bad if bad else '없음')
    return bad


def case_july(a):
    """사례: 2026년 7월 변곡점(석스님 12/13 "이번 7월 변곡점 잡아내는지 꼭 봐줘"). 규칙은 사전 등록 그대로 — 사례에 맞춰 고치지 않음.
    시장: SPY 고점 7/10(QQQ 6/30·7/10) → 저점 7/29 → 8월 급반등. 종목: 각 종목의 7월 자기 저점(7/13~8/7 최저 종가)·고점(6/22~7/24 최고 종가).
    후보마다 (1) 그날그날 켜진 종목 수(6/22~8/14)와 평소(2025-07~2026-06 하루 평균) 대비 배수 (2) 종목별 자기 극값 ±5거래일 안에 켜진 비율 vs 우연 기대."""
    out = {'note': case_july.__doc__, 'sides': {}}
    U = json.load(open(os.path.join(ROOT, 'chart', 'db', 'universe.json')))
    tick = [x['t'] for x in U['list'] if not x.get('auto')]
    sectors = {x['t']: x.get('sector', '?') for x in U['list']}
    data = T.load(tick + ['SPY', '^VIX'], '2024-01-01', local=a.local)
    spy = data.pop('SPY'); vixd = data.pop('^VIX', None)
    data = {t: d[~d.index.duplicated()] for t, d in data.items() if len(d) >= 300}
    ctx = build_ctx(data, spy, vixd['c'] if vixd is not None else None, sectors)
    w0, w1 = pd.Timestamp('2026-06-22'), pd.Timestamp('2026-08-14')
    b0, b1 = pd.Timestamp('2025-07-01'), pd.Timestamp('2026-06-19')
    for side in ('buy', 'sell'):
        CANDS = importlib.import_module('turnpts_' + side).CANDS
        S = {}
        daily = {k: pd.Series(0.0, index=spy.index) for k in CANDS}
        hits = {k: [0, 0, 0.0] for k in CANDS}   # 맞힘, 종목 수, 우연 기대 합
        calls_hit = [0, 0]
        for t, d in data.items():
            ctx['t'] = t
            c = d['c']
            if side == 'buy':
                seg = c['2026-07-13':'2026-08-07']
            else:
                seg = c['2026-06-22':'2026-07-24']
            if len(seg) < 10: continue
            x = seg.idxmin() if side == 'buy' else seg.idxmax()
            i = d.index.get_loc(x); win = d.index[max(0, i - 5):i + 6]
            for k, f in CANDS.items():
                try:
                    e = first_day(f(d, ctx).reindex(d.index))
                except Exception:
                    continue
                daily[k] = daily[k].add(e.astype(float), fill_value=0)
                rate = e[b0:b1].mean() if len(e[b0:b1]) else 0.0
                hits[k][0] += int(e.reindex(win).fillna(False).any()); hits[k][1] += 1
                hits[k][2] += 1 - (1 - float(rate)) ** len(win)
            cl = calls(t)[side]
            calls_hit[0] += int(any(win[0] <= cd <= win[-1] for cd in cl)); calls_hit[1] += 1
        for k in CANDS:
            dd = daily[k]; base = float(dd[b0:b1].mean())
            wd = dd[w0:w1]
            S[k] = {'base_per_day': round(base, 2),
                    'window': {str(i.date()): int(v) for i, v in wd.items() if v > 0},
                    'peak_days': [(str(i.date()), int(v), round(v / base, 1) if base > 0 else None) for i, v in wd.sort_values(ascending=False).head(3).items() if v > 0],
                    'own_extreme_hit': {'hit': hits[k][0], 'of': hits[k][1], 'hit_pct': round(100 * hits[k][0] / max(1, hits[k][1]), 1),
                                        'chance_pct': round(100 * hits[k][2] / max(1, hits[k][1]), 1)}}
        S['_model_calls'] = {'hit': calls_hit[0], 'of': calls_hit[1], 'hit_pct': round(100 * calls_hit[0] / max(1, calls_hit[1]), 1)}
        out['sides'][side] = S
    os.makedirs(a.out, exist_ok=True)
    json.dump(out, open(os.path.join(a.out, 'case_2026_07' + ('_local' if a.local else '') + '.json'), 'w'), ensure_ascii=False, indent=1)
    print('끝 case', file=sys.stderr)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--side', choices=('buy', 'sell'))
    ap.add_argument('--case', action='store_true', help='2026년 7월 사례')
    ap.add_argument('--since', default='2004-01-01')
    ap.add_argument('--max', type=int, default=0)
    ap.add_argument('--local', action='store_true')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--set', default='', help='후보 묶음 접미사(2차 = 2 → turnpts_buy2.py)')
    ap.add_argument('--n-total', type=int, default=92, help='누적 검정 수 N(사전 등록)')
    ap.add_argument('--out', default=os.path.join(ROOT, 'chart', 'db', 'turnpts'))
    A_ = ap.parse_args()
    case_july(A_) if A_.case else run(A_.side, A_)
