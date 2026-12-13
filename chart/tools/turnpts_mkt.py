"""변곡점 2차 — 시장(SPY) 시점 백테스트. 사전 등록 chart/db/turnpts/prereg2.json 'market' 원문 그대로(정의·문턱·관문 안 바꿈).
깃허브 Actions(core/heavy 이름 turnpts_mkt)에서 돈다.
  python3 chart/tools/turnpts_mkt.py [--local] [--check] [--n-total 109]

후보(7): m_undercut·m_sfp·m_wvf_fade·m_dc_up·m_dc_down(SPY 일봉만, 1993~), m_gauge·m_zweig(517종목 시장 폭, 2004~).
원칙
- 룩어헤드 금지: F는 t 종가까지. 사건 = F & ~F.shift(1)(첫날만). 진입 t+1 시가.
- 주 측정: SPY t+1 시가 → t+20 종가 수익. 독립 사건 = 앞 (채택된) 사건에서 20거래일 넘게 떨어진 첫 날.
- 비교 = 같은 기간 모든 날의 같은 수익 평균(m_gauge는 상태일 S 안의 F 안 켜진 날). 차이 %p, 웰치 t.
- 블록 부트스트랩 p(2000회, 20일 블록): 귀무 = '사건 위치와 수익은 무관'. 사건 위치(독립 사건 날)는 그대로 두고,
  그 기간의 20일 수익 계열을 길이 20 이동 블록(시작점 무작위, 복원)으로 이어 붙여 같은 길이 가짜 계열을 만든 뒤
  (사건 위치 평균 − 전체 평균)을 다시 잼. 블록 안 자기상관(20일 수익 겹침)은 보존. 양측 p = |가짜 차이| ≥ |실제 차이| 비율.
  p_raw = 횟수/2000(관문에 씀), p_plus1 = (횟수+1)/2001(보수적, 참고) — 2000회면 p_plus1 최소 0.0005 > 0.05/109라 관문은 p_raw로.
  참고로 부트스트랩 분포 표준편차로 만든 정규 근사 p_z도 적음.
- 보조: 삼중 장벽(±2×ATR20 Wilder, turnpts.barrier) 위/아래 먼저 %, 5일 수익(t+1 시가 → t+5 종가).
- 기간: 전체 / 표본 안 1993~2016(t+20이 2017로 넘어가는 마지막 20일 제외) / 밖 2017~ / 2022~.
  m_gauge는 2026-07-01~08-31 국면(사례가 가설을 만든 구간)을 검정에서 빼고 그 구간 값은 july_ref로 따로.
- 변곡점 지표(보고만, 관문 아님): SPY 종가 5% 지그재그(전 기간 사후 확정 — 정답지 용도라 사후 정보 허용) 극값 기준
  포착률(그 쪽 극값 뒤 0~10거래일 안 신호 있는 극값 비율), 정밀도(신호 앞 0~10거래일 안 그 쪽 극값이 있는 신호 비율),
  평균 지연일(포착된 극값 → 첫 신호), 연간 헛신호(정밀도에 못 든 신호 수 ÷ 햇수). 신호 = 첫날 사건 전부(독립 거르기 전).
- 관문(prereg2 market.gate): 전체 독립 사건 t(기대 부호) ≥ max(3.3, z(0.05/N 양측)) · 안·밖 각 t ≥ 2.0 같은 부호 ·
  2022~ 같은 부호 · 효과(20일) 매수 ≥ +1.0%p / 매도 ≤ −1.0%p · 독립 사건 ≥ 25 · 부트스트랩 p ≤ 0.05/N.

해석 메모(원문이 모호한 곳)
- m_wvf_fade·m_dc_up·m_dc_down: prereg2 stock_panel의 wvf_fade·dc_up/dc_down 식을 SPY에 문자 그대로(이 파일에 다시 씀).
  DC 상태기계: 시작 mode=up, H=c[0]; θ_t=3×ATR20(Wilder) — θ가 NaN인 첫 20봉은 전환 없음(H·L만 갱신).
- m_gauge: S = (SPY 종가 ≤ 20일 최저 종가)가 참인 날과 그 뒤 2거래일(= turnpts_buy.mkt_low_higher_low의 mk와 같은 구성).
  '새로 켜진' = 종목별 first_day(mkt_low_higher_low). 유효 종목 = 그날 종가가 있고 252일 최고가(dd 계산)가 정의된 종목.
  문턱 = 그 전(오늘 제외) 상태일 G의 80백분위(확장 창, 앞 상태일 60개 이상일 때만). 7월 국면도 문턱 계산 이력에는 들어감(과거만 쓰므로).
- m_zweig: udB = turnpts.build_ctx의 udB(상승 종목 비율, 상승+하락 100종목 이상인 날), Z = udB.ewm(span=10, adjust=False).mean() 그대로.
"""
import argparse, json, os, sys, time
from statistics import NormalDist

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import tvpicks as T                       # load
from turnpts import atr_w, first_day, barrier, build_ctx
from turnpts_buy import mkt_low_higher_low

H = 20
GAP = 20
SPLIT = pd.Timestamp('2017-01-01')
P22 = pd.Timestamp('2022-01-01')
JUL0, JUL1 = pd.Timestamp('2026-07-01'), pd.Timestamp('2026-08-31')
BOOT = 2000
SEED = 20261213
SIDE = {'m_undercut': 'buy', 'm_sfp': 'sell', 'm_wvf_fade': 'buy', 'm_dc_up': 'buy', 'm_dc_down': 'sell',
        'm_gauge': 'buy', 'm_zweig': 'buy'}


# ───────────── 후보(원문 그대로) ─────────────
def _fb(x, idx):
    return pd.Series(x, index=idx).fillna(False).astype(bool)


def m_undercut(s):
    l, c = s['l'], s['c']
    pl = l.shift(2).rolling(20).min()
    return _fb((l.shift(1) < pl) & (c > pl), s.index)


def m_sfp(s):
    h, c = s['h'], s['c']
    ph = h.shift(2).rolling(20).max()
    return _fb((h.shift(1) > ph) & (c < ph), s.index)


def m_wvf_fade(s):
    c, l = s['c'], s['l']
    m22 = c.rolling(22).max()
    W = (m22 - l) / m22 * 100
    mid = W.rolling(20).mean(); sd = W.rolling(20).std(ddof=0)
    ub = mid + 2 * sd
    rh = W.rolling(50).max() * 0.85
    spike = ((W >= ub) | (W >= rh)).fillna(False).astype(bool)
    return _fb(spike.shift(1, fill_value=False) & ~spike & (c > c.shift(1)), s.index)


def _dc(s):
    c = s['c'].to_numpy(dtype=float); th = 3 * atr_w(s, 20).to_numpy(dtype=float)
    n = len(c); up = np.zeros(n, bool); dn = np.zeros(n, bool)
    if not n: return up, dn
    mode = 'up'; Hh = c[0]; L = np.nan
    for i in range(n):
        x = c[i]
        if mode == 'up':
            Hh = max(Hh, x)
            if np.isfinite(th[i]) and x <= Hh - th[i]:
                dn[i] = True; mode = 'down'; L = x
        else:
            L = min(L, x)
            if np.isfinite(th[i]) and x >= L + th[i]:
                up[i] = True; mode = 'up'; Hh = x
    return up, dn


def m_dc_up(s):
    return pd.Series(_dc(s)[0], index=s.index)


def m_dc_down(s):
    return pd.Series(_dc(s)[1], index=s.index)


def gauge_parts(spy, data):
    """m_gauge 재료: S(상태일), G(새로 켜진 종목 비율), thr(과거 상태일 G 80백분위), F."""
    ctx = {'spy': spy}
    idx = spy.index
    newon = pd.Series(0.0, index=idx); valid = pd.Series(0.0, index=idx)
    for t, d in data.items():
        e = first_day(mkt_low_higher_low(d, ctx).reindex(d.index))
        ok = d['c'].rolling(252).max().notna()
        newon = newon.add((e & ok).astype(float).reindex(idx), fill_value=0)
        valid = valid.add(ok.astype(float).reindex(idx), fill_value=0)
    G = (newon / valid).where(valid > 0)
    sc = spy['c']
    S = (sc <= sc.rolling(20).min()).rolling(3).max().fillna(0).astype(bool)
    Gs = G[S & G.notna()]
    prior_q = Gs.expanding().quantile(0.8).shift(1)
    prior_n = pd.Series(np.arange(len(Gs)), index=Gs.index)          # 오늘 전 상태일 수
    thr = prior_q.where(prior_n >= 60).reindex(idx)
    F = (S & (G >= thr)).fillna(False).astype(bool)
    return {'S': S, 'G': G, 'thr': thr, 'F': F}


def m_zweig_F(udB, idx):
    Z = udB.ewm(span=10, adjust=False).mean()
    F = (Z > 0.615) & (Z.shift(1) <= 0.615) & (Z.shift(1).rolling(10).min() < 0.40)
    return _fb(F.reindex(idx), idx)


def compute_all(spy, data):
    """{id: 원조건 F(SPY 날짜)}, 그리고 m_gauge 재료."""
    out = {k: f(spy) for k, f in (('m_undercut', m_undercut), ('m_sfp', m_sfp), ('m_wvf_fade', m_wvf_fade),
                                  ('m_dc_up', m_dc_up), ('m_dc_down', m_dc_down))}
    gp = None
    if data:
        ctx = build_ctx(data, spy, None, {})
        out['m_zweig'] = m_zweig_F(ctx['udB'], spy.index)
        gp = gauge_parts(spy, data)
        out['m_gauge'] = gp['F']
    return out, gp


# ───────────── 통계 ─────────────
def indep(ev):
    """첫날 사건 → 앞 채택 사건에서 20거래일 넘게 떨어진 것만."""
    a = ev.to_numpy(); keep = np.zeros(len(a), bool); last = -10 ** 9
    for i in np.flatnonzero(a):
        if i - last > GAP:
            keep[i] = True; last = i
    return pd.Series(keep, index=ev.index)


def welch(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 2 or len(y) < 2: return None, None
    d = x.mean() - y.mean()
    se = np.sqrt(x.var(ddof=1) / len(x) + y.var(ddof=1) / len(y))
    return d, (d / se if se > 0 else None)


def block_boot(r, ev, rng, B=BOOT, L=H):
    """r: 기간 안 수익 계열(np), ev: 같은 길이 사건 위치(bool). 귀무 분포의 (사건 평균 − 전체 평균)."""
    n = len(r); k = int(np.ceil(n / L))
    if n < 2 * L or ev.sum() == 0: return None
    pos = np.flatnonzero(ev)
    out = np.empty(B)
    for b in range(B):
        st = rng.integers(0, n - L + 1, size=k)
        ix = (st[:, None] + np.arange(L)[None, :]).ravel()[:n]
        rb = r[ix]
        out[b] = rb[pos].mean() - rb.mean()
    return out


def r4(x, k=3):
    return None if x is None or not np.isfinite(x) else round(float(x), k)


def stats_period(Df, evcol, basemask, rng):
    """Df: 기간 안 행(날짜 순) — r20, r5, out. evcol: 독립 사건 bool. basemask: 비교 집단 bool."""
    E = Df[Df[evcol]]; Bm = Df[basemask]
    o = {'n': int(len(E))}
    if len(E) == 0: return o
    d, t = welch(E['r20'], Bm['r20'])
    o.update(ev_r20=r4(E['r20'].mean() * 100), base_r20=r4(Bm['r20'].mean() * 100), diff=r4(d * 100 if d is not None else None),
             t=r4(t, 2), n_base=int(len(Bm)))
    d5, t5 = welch(E['r5'].dropna(), Bm['r5'].dropna())
    o.update(diff5=r4(d5 * 100 if d5 is not None else None), t5=r4(t5, 2))
    oo, ob = E['out'].dropna(), Bm['out'].dropna()
    o.update(up_first=r4((oo == 1).mean() * 100, 1), dn_first=r4((oo == -1).mean() * 100, 1),
             base_up_first=r4((ob == 1).mean() * 100, 1), base_dn_first=r4((ob == -1).mean() * 100, 1))
    if len(E) >= 2 and d is not None:
        # 부트스트랩: 비교 집단 + 사건 행만 남긴 계열(시간 순)에서
        X = Df[basemask | Df[evcol]]
        r = X['r20'].to_numpy(float); evp = X[evcol].to_numpy()
        bb = block_boot(r, evp, rng)
        if bb is not None:
            obs = r[evp].mean() - r.mean()          # bb와 같은 꼴(사건 평균 − 계열 전체 평균); 헤드라인 차이와 비례라 p 같음
            bb2 = bb
            cnt = int((np.abs(bb2) >= abs(obs)).sum())
            sd = bb2.std(ddof=1)
            o.update(boot_p_raw=r4(cnt / BOOT, 5), boot_p_plus1=r4((cnt + 1) / (BOOT + 1), 5),
                     boot_p_z=r4(2 * (1 - NormalDist().cdf(abs(obs) / sd)) if sd > 0 else None, 6), boot_cnt=cnt)
    return o


# ───────────── 지그재그 ─────────────
def zigzag(c, pct=0.05):
    """종가 5% 지그재그 — 확정된 극값만 [(i, 'H'|'L')]. 사후 확정(정답지)."""
    x = c.to_numpy(float); n = len(x); piv = []
    hi_i = lo_i = 0; mode = None
    for i in range(1, n):
        if mode is None:
            if x[i] > x[hi_i]: hi_i = i
            if x[i] < x[lo_i]: lo_i = i
            if x[i] >= x[lo_i] * (1 + pct) and lo_i < i: piv.append((lo_i, 'L')); mode = 'up'; hi_i = i
            elif x[i] <= x[hi_i] * (1 - pct) and hi_i < i: piv.append((hi_i, 'H')); mode = 'down'; lo_i = i
        elif mode == 'up':
            if x[i] > x[hi_i]: hi_i = i
            if x[i] <= x[hi_i] * (1 - pct): piv.append((hi_i, 'H')); mode = 'down'; lo_i = i
        else:
            if x[i] < x[lo_i]: lo_i = i
            if x[i] >= x[lo_i] * (1 + pct): piv.append((lo_i, 'L')); mode = 'up'; hi_i = i
    return piv


def turn_metrics(ev, piv, side, i0, idx):
    """ev: 첫날 사건 bool(np), piv: 지그재그, i0: 후보 유효 시작 위치."""
    want = 'L' if side == 'buy' else 'H'
    ext = [i for i, k in piv if k == want and i >= i0]
    sig = [i for i in np.flatnonzero(ev) if i >= i0]
    n = len(ev)
    cap, lags = 0, []
    sigarr = np.array(sig, int)
    for e in ext:
        hit = sigarr[(sigarr >= e) & (sigarr <= e + 10)] if len(sigarr) else []
        if len(hit): cap += 1; lags.append(int(hit[0] - e))
    exta = np.array(ext, int)
    prec = sum(1 for s in sig if len(exta) and ((exta <= s) & (exta >= s - 10)).any())
    yrs = (idx[n - 1] - idx[i0]).days / 365.25 if n > i0 else 0
    return {'n_ext': len(ext), 'capture': r4(100 * cap / len(ext), 1) if ext else None,
            'n_sig': len(sig), 'precision': r4(100 * prec / len(sig), 1) if sig else None,
            'lag_mean': r4(np.mean(lags), 2) if lags else None,
            'false_per_year': r4((len(sig) - prec) / yrs, 2) if yrs > 0 else None, 'years': r4(yrs, 1)}


# ───────────── 관문 ─────────────
def gate(R, N):
    zb = NormalDist().inv_cdf(1 - 0.05 / (2 * N)); thr = max(3.3, zb); pcut = 0.05 / N
    G = {'N': N, 'thr_t': round(thr, 3), 'p_cut': round(pcut, 6), 'by': {}}
    for k, o in R['cands'].items():
        sg = 1 if o['side'] == 'buy' else -1; P = o['periods']; why = []
        def g(p, f):
            v = (P.get(p) or {}).get(f); return v if v is not None else float('nan')
        ta, ti, to = g('all', 't'), g('is', 't'), g('oos', 't')
        if not (sg * ta >= thr): why.append(f'전체 t {ta} (기대 부호 ≥ {thr:.2f} 아님)')
        if not (sg * ti >= 2.0 and sg * to >= 2.0): why.append(f'안/밖 t {ti}/{to} (기대 부호 각 ≥ 2.0 아님)')
        if not (sg * g('p22', 'diff') > 0): why.append(f"2022~ 차이 {g('p22', 'diff')}%p 부호 다름/없음")
        da = g('all', 'diff')
        if not (sg * da >= 1.0): why.append(f'효과 {da}%p ({"≥ +1.0" if sg > 0 else "≤ −1.0"} 아님)')
        na = (P.get('all') or {}).get('n') or 0
        if na < 25: why.append(f'독립 사건 {na} < 25')
        bp = g('all', 'boot_p_raw')
        if not (bp <= pcut): why.append(f'부트스트랩 p {bp} > {pcut:.6f}')
        G['by'][k] = {'pass': not why, 'why': why}
    return G


# ───────────── 실행 ─────────────
def load_all(local):
    U = json.load(open(os.path.join(ROOT, 'chart', 'db', 'universe.json')))
    tick = [x['t'] for x in U['list'] if not x.get('auto')]
    spy = T.load(['SPY'], '1993-01-01', local=local)['SPY']
    spy = spy[~spy.index.duplicated()]
    data = T.load(tick, '2004-01-01', local=local)
    data = {t: d[~d.index.duplicated()] for t, d in data.items() if len(d) >= (120 if local else 400)}
    return spy, data, len(tick)


def run(a):
    t0 = time.time()
    spy, data, nt = load_all(a.local)
    print('SPY', spy.index[0].date(), '~', spy.index[-1].date(), len(spy), '봉 · 종목', len(data), '/', nt, file=sys.stderr)
    if a.check:
        return check(spy, data)
    Fs, gp = compute_all(spy, data)
    idx = spy.index; n = len(idx)
    o1 = spy['o'].shift(-1)
    r20 = spy['c'].shift(-H) / o1 - 1; r5 = spy['c'].shift(-5) / o1 - 1
    out, _, _ = barrier(spy, atr_w(spy, 20))
    D = pd.DataFrame({'r20': r20, 'r5': r5, 'out': out}, index=idx)
    t20 = pd.Series(idx, index=idx).shift(-H)
    per = {'all': pd.Series(True, index=idx),
           'is': (idx < SPLIT) & (t20 < SPLIT).to_numpy(),
           'oos': pd.Series(idx >= SPLIT, index=idx),
           'p22': pd.Series(idx >= P22, index=idx)}
    per = {k: pd.Series(np.asarray(v, bool), index=idx) for k, v in per.items()}
    jul = pd.Series((idx >= JUL0) & (idx <= JUL1), index=idx)
    piv = zigzag(spy['c'])
    rng = np.random.default_rng(SEED)
    R = {'asof': str(idx[-1].date()), 'spy_start': str(idx[0].date()), 'n_stocks': len(data), 'n_universe': nt,
         'horizon': H, 'boot': {'B': BOOT, 'block': H, 'seed': SEED,
                                'method': '독립 사건 위치 고정, 기간 안 20일 수익 계열을 길이 20 이동 블록 복원 재표집(이어 붙임) → (사건 평균 − 나머지 평균) 귀무 분포, 양측'},
         'zigzag': {'pct': 5, 'n_H': sum(1 for _, k in piv if k == 'H'), 'n_L': sum(1 for _, k in piv if k == 'L'),
                    'jun_aug_2026': [(str(idx[i].date()), k) for i, k in piv if pd.Timestamp('2026-06-01') <= idx[i] <= pd.Timestamp('2026-09-30')]},
         'cands': {}}
    for k in SIDE:
        if k not in Fs:
            R['cands'][k] = {'side': SIDE[k], 'skip': '종목 자료 없음'}; continue
        F = Fs[k]; ev = first_day(F); evi = indep(ev)
        X = D.copy(); X['ev'] = evi
        if k == 'm_gauge':
            S = gp['S'] & gp['thr'].notna()
            base_all = S & ~F
            testable = ~jul
        else:
            base_all = pd.Series(True, index=idx)
            testable = pd.Series(True, index=idx)
        # 유효 시작: 후보가 계산될 수 있는 첫날
        if k == 'm_gauge': ok0 = gp['thr'].notna().to_numpy()
        elif k == 'm_zweig': ok0 = build_ctx(data, spy, None, {})['udB'].reindex(idx).notna().to_numpy()
        else: ok0 = np.arange(n) >= 60
        i0 = int(np.argmax(ok0)) if ok0.any() else n - 1
        o = {'side': SIDE[k], 'first_day_events': int(ev.sum()), 'indep_events': int(evi.sum()),
             'valid_from': str(idx[i0].date()), 'periods': {}}
        for p, m in per.items():
            mm = (m & testable & X['r20'].notna()).to_numpy().copy()
            mm &= (np.arange(n) >= i0)
            Df = X[mm]
            bm = base_all[mm].to_numpy()
            if k != 'm_gauge':
                bm = np.ones(len(Df), bool)
            o['periods'][p] = stats_period(Df, 'ev', pd.Series(bm, index=Df.index), rng)
        o['turn'] = turn_metrics(ev.to_numpy(), piv, SIDE[k], i0, idx)
        # 2026년 7월: 저점 7/29(매수) · 고점 7/10 무렵(매도) 뒤 0~10거래일 안 첫날 신호
        ref = pd.Timestamp('2026-07-29') if SIDE[k] == 'buy' else pd.Timestamp('2026-07-10')
        jr = {'ref': str(ref.date())}
        if idx[-1] >= ref:
            j = int(idx.searchsorted(ref)); win = ev.iloc[j:j + 11]
            jr['fired_0_10'] = bool(win.any()); jr['fired_dates'] = [str(x.date()) for x in win.index[win.to_numpy()]]
            w2 = ev[(idx >= pd.Timestamp('2026-06-15')) & (idx <= pd.Timestamp('2026-08-31'))]
            jr['all_signals_0615_0831'] = [str(x.date()) for x in w2.index[w2.to_numpy()]]
        if k == 'm_gauge':
            Jm = jul & gp['S']
            jr['state_days'] = [{'d': str(x.date()), 'G': r4(gp['G'][x], 4), 'thr': r4(gp['thr'][x], 4), 'F': bool(F[x]),
                                 'r20': r4(D['r20'][x] * 100, 2)} for x in idx[Jm.to_numpy()]]
            Ej = D[(jul & ev).to_numpy()]
            jr['events_r20_mean'] = r4(Ej['r20'].mean() * 100, 2) if len(Ej) else None
            o['state_days_testable'] = int((gp['S'] & gp['thr'].notna() & ~jul).sum())
        if k == 'm_undercut':
            # 참고(석스님 전달 GPT '유지율'과 견주기 위한 보조): 사건 뒤 10거래일 저가가 사건 전날 언더컷 저가를 다시 안 깸
            lo = spy['l'].to_numpy(); hold = []
            for i in np.flatnonzero(ev.to_numpy()):
                if i + 10 < n: hold.append((idx[i], bool(lo[i + 1:i + 11].min() > lo[i - 1])))
            Hd = pd.DataFrame(hold, columns=['d', 'h']).set_index('d')['h'] if hold else pd.Series(dtype=bool)
            o['aux_hold10'] = {p: r4(Hd[(Hd.index >= a_) & (Hd.index < b_)].mean() * 100, 1) if len(Hd[(Hd.index >= a_) & (Hd.index < b_)]) else None
                               for p, a_, b_ in (('1993_2021', pd.Timestamp('1993-01-01'), P22), ('2022_', P22, pd.Timestamp('2100-01-01')),
                                                 ('all', pd.Timestamp('1900-01-01'), pd.Timestamp('2100-01-01')))}
            o['aux_hold10']['note'] = '첫날 사건 전부, 10거래일 저가 > 언더컷한 날(t−1) 저가 비율 — 비교군 없음, GPT 정의와 다름(참고)'
        o['july'] = jr
        R['cands'][k] = o
        print('끝', k, round(time.time() - t0), '초', file=sys.stderr)
    R['gate'] = gate(R, a.n_total)
    R['took_s'] = round(time.time() - t0)
    fn = 'result_mkt' + ('_local' if a.local else '') + '.json'
    os.makedirs(a.out, exist_ok=True)
    json.dump(R, open(os.path.join(a.out, fn), 'w'), ensure_ascii=False, indent=1)
    print('끝 mkt', R['took_s'], '초', file=sys.stderr)


def check(spy, data):
    """룩어헤드 검사: 전체 자료로 계산한 F(그리고 m_gauge의 G·thr) = t까지 자른 자료로 다시 계산한 값(자른 지점 여러 개)."""
    full, gpf = compute_all(spy, data)
    bad = []; n = len(spy)
    for cut in (n - 60, n - 25, n - 3, n - 1):
        if cut < 50: continue
        end = spy.index[cut - 1]
        sp = spy.iloc[:cut]
        dd = {t: d.loc[:end] for t, d in data.items() if len(d.loc[:end])}
        part, gpp = compute_all(sp, dd)
        for k, Fp in part.items():
            fa = full[k].iloc[:cut]
            m = int((fa.to_numpy() != Fp.reindex(fa.index).fillna(False).to_numpy()).sum())
            if m: bad.append((k, cut, m))
        if gpp is not None:
            for nm in ('G', 'thr'):
                a_, b_ = gpf[nm].iloc[:cut], gpp[nm].reindex(gpf[nm].index[:cut])
                diff = ~((a_ - b_).abs().fillna(0) < 1e-12) | (a_.isna() != b_.isna())
                if diff.sum(): bad.append(('m_gauge.' + nm, cut, int(diff.sum())))
    print('켜진 첫날 수(전체):', {k: int(first_day(v).sum()) for k, v in full.items()})
    print('룩어헤드 의심', bad if bad else '없음')
    return bad


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--local', action='store_true')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--n-total', type=int, default=109, help='누적 검정 수 N(prereg2 N_after)')
    ap.add_argument('--out', default=os.path.join(ROOT, 'chart', 'db', 'turnpts'))
    run(ap.parse_args())
