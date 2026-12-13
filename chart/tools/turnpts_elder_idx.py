"""변곡점 3차 — 엘더 임펄스(주봉) 실전 규칙 비교·2026년 7월 사례·전달 글 숫자 대조.
사전 등록 chart/db/turnpts/prereg3.json 의 definition·index_rule_test 그대로(규칙·값 안 바꿈).
이 비교는 관문 N에 넣지 않는 기술 통계다(판정은 종목 패널 4개 후보만 — 담당 A).
깃허브 Actions(core/heavy 이름 turnpts_elder_idx)에서 돈다.
  python3 chart/tools/turnpts_elder_idx.py [--fake]   (--fake: 가짜 자료로 코드 점검만)

해석 메모(원문이 모호한 곳 — 보수적으로 고르고 여기 적음)
- 자료: 야후 v8 일봉 전체(가능한 가장 이른 날~2026-12-11). 규칙 비교는 배당 조정가(조정 비율을 시가에도 곱함,
  배당 재투자 총수익 기준 — 종목 패널 tvpicks.load와 같은 방식). 색도 같은 조정가로 계산.
  숫자 대조는 분할만 반영한 종가(트레이딩뷰 기본 화면과 같은 값)로 따로 계산하고 조정가 색도 함께 적음.
- 주봉: W-FRI 기준 한 주(월~금)의 마지막 거래일 종가, 날짜 표시 = 그 주 마지막 거래일.
- 색: definition 그대로. EMA는 ewm(adjust=False) — 첫 값이 첫 종가(트레이딩뷰 ta.ema도 같은 시작).
  워밍업: 첫 35주(EMA26+신호9)는 규칙을 시작하지 않음(그 뒤 첫 주부터 A·B·C·D 같은 날 시작).
- A: 매주 첫 거래일 시가에 1을 넣고 바로 삼. B: 같은 날 1이 계좌에 들어오되, 그날 기준 '직전 확정 주' 색이
  red면 현금으로 두고, red 아닌 주의 첫 거래일에 쌓인 현금을 모두 삼. A·B 총 투입금 같음, 끝에 남은 현금 포함, 현금 이자 0.
- C: 시작일에 직전 확정 주가 red가 아니면 시가에 삼(green/blue 보유). red 전환(red & ~red.shift(1)) 확정 다음
  거래일 시가 매도, green 전환(green & ~green.shift(1)) 확정 다음 거래일 시가 재매수. blue로 바뀌는 것만으로는 안 삼.
  빈손일 때 현금 이자 0. D: 시작일 시가에 사서 끝까지.
- 비용: 거래 한 번 편도 0.05%(산 금액·판 금액에서 뺌).
- 연 수익: C·D는 연복리(CAGR). A·B는 돈 가중(IRR, 주마다 1 넣고 끝 값을 회수) + 시간 가중(TWR) 연복리 둘 다.
  최대 낙폭: C·D는 자산 곡선, A·B는 TWR 지수(넣는 돈 효과를 뺀 것). 평균 현금 비중 = 하루 종가 기준 현금 ÷ 계좌 값의 평균.
- 기간: 전체(시작 가능일~2026-12-11), 2004~2016(2004-01-01 또는 시작 가능일~2016-12-31), 2017~(2017-01-01~끝)
  — 기간마다 새로 시작(색은 그 전 자료까지 써서 미리 계산, 미래 정보 아님).
- 해마다 B−A: 그 해만 따로 A·B를 새로 돌려(1월 첫 주부터 그 해 마지막 주) 연말 값(남은 현금 포함) 차이의 부호.
  B가 한 번도 안 건너뛴 해는 '같음'으로 따로 셈.
"""
import argparse, datetime as dt, json, os, sys, time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'core', 'data'))

TICK = ['SPY', 'QQQ', 'AAPL', 'MSFT', 'NVDA', 'AMZN', 'GOOGL', 'META', 'TSLA']
BIG7 = ['AAPL', 'MSFT', 'NVDA', 'AMZN', 'GOOGL', 'META', 'TSLA']
END = pd.Timestamp('2026-12-11')
COST = 0.0005
WARM = 35
P1 = (pd.Timestamp('2004-01-01'), pd.Timestamp('2016-12-31'))
P2 = (pd.Timestamp('2017-01-01'), END)


def r4(x, n=4):
    try:
        x = float(x)
    except Exception:
        return None
    return None if not np.isfinite(x) else round(x, n)


# ───────────── 자료 ─────────────
def load_real():
    import prices
    out = {}
    for t in TICK:
        rows = None
        for k in range(3):
            try:
                rows, _ = prices.yahoo_daily(t, dt.date(1970, 1, 1)); break
            except Exception as e:
                print('받기 실패', t, e, file=sys.stderr); time.sleep(5)
        if not rows:
            continue
        df = pd.DataFrame(rows)
        df['date'] = pd.to_datetime(df['date'])
        df = df.set_index('date').sort_index()
        for k in ('open', 'high', 'low', 'close', 'adjclose'):
            df[k] = pd.to_numeric(df[k], errors='coerce')
        df = df.dropna(subset=['open', 'high', 'low', 'close'])
        df = df[(df[['open', 'high', 'low', 'close']] > 0).all(axis=1)]
        df = df[df.index <= END]
        f = (df['adjclose'] / df['close']).fillna(1.0)
        adj = pd.DataFrame({'o': df['open'] * f, 'h': df['high'] * f, 'l': df['low'] * f, 'c': df['adjclose'].fillna(df['close'])})
        raw = pd.DataFrame({'o': df['open'], 'h': df['high'], 'l': df['low'], 'c': df['close']})
        out[t] = {'adj': adj, 'raw': raw}
    return out


def load_fake():
    rng = np.random.default_rng(1)
    out = {}
    idx = pd.bdate_range('1999-01-04', END)
    for i, t in enumerate(TICK):
        r = rng.normal(0.0004, 0.02, len(idx))
        c = 50 * np.exp(np.cumsum(r))
        o = c * np.exp(rng.normal(0, 0.005, len(idx)))
        d = pd.DataFrame({'o': o, 'h': np.maximum(o, c) * 1.01, 'l': np.minimum(o, c) * 0.99, 'c': c}, index=idx)
        if t == 'META':
            d = d[d.index >= '2012-05-18']
        out[t] = {'adj': d, 'raw': d.copy()}
    return out


# ───────────── 색 ─────────────
def weekly(d):
    g = d.groupby(d.index.to_period('W-FRI'))
    w = pd.DataFrame({'o': g['o'].first(), 'h': g['h'].max(), 'l': g['l'].min(), 'c': g['c'].last()})
    w.index = pd.DatetimeIndex(g.apply(lambda x: x.index[-1]).values)
    return w


def colors(c):
    E = c.ewm(span=13, adjust=False).mean()
    M = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
    S = M.ewm(span=9, adjust=False).mean()
    Hh = M - S
    up_e, dn_e = E > E.shift(1), E < E.shift(1)
    up_h, dn_h = Hh > Hh.shift(1), Hh < Hh.shift(1)
    col = pd.Series('blue', index=c.index)
    col[up_e & up_h] = 'green'
    col[dn_e & dn_h] = 'red'
    return col, E, Hh


def daily_state(d, wcol):
    """하루 t의 '직전 확정 주' 색(주 마지막 거래일 t0의 색은 t0 다음 거래일부터)."""
    s = pd.Series(np.nan, index=d.index, dtype=object)
    s[wcol.index] = wcol.values
    return s.shift(1).ffill()


# ───────────── 규칙 ─────────────
def mdd(v):
    v = np.asarray(v, float)
    if not len(v): return None
    pk = np.maximum.accumulate(v)
    return float((v / pk - 1).min())


def irr(tf, flows, final_t, final_v):
    """연 IRR — 이분법. tf: 넣은 시각(년), flows: 넣은 금액."""
    tf = np.asarray(tf, float); fl = np.asarray(flows, float)
    def npv(r):
        return final_v / (1 + r) ** final_t - (fl / (1 + r) ** tf).sum()
    lo, hi = -0.99, 5.0
    if npv(lo) * npv(hi) > 0: return None
    for _ in range(200):
        m = (lo + hi) / 2
        if npv(lo) * npv(m) <= 0: hi = m
        else: lo = m
    return (lo + hi) / 2


def sim_dca(d, state, a, b, filt):
    """A(filt=False)·B(filt=True). 기간 [a,b]의 일봉."""
    x = d[(d.index >= a) & (d.index <= b)]
    if len(x) < 10: return None
    st = state.reindex(x.index)
    per = x.index.to_period('W-FRI')
    first = np.r_[True, per[1:] != per[:-1]]
    o, c = x['o'].to_numpy(), x['c'].to_numpy()
    sh = 0.0; cash = 0.0; contrib = 0.0; ntr = 0; skip = 0
    V = np.zeros(len(x)); twr = np.ones(len(x)); cs = np.zeros(len(x))
    tf = []; fl = []; t0 = x.index[0]
    prevV = 0.0; idx_v = 1.0
    for i in range(len(x)):
        flow = 0.0
        if first[i]:
            flow = 1.0; contrib += 1.0; cash += 1.0
            tf.append((x.index[i] - t0).days / 365.25); fl.append(1.0)
            if filt and st.iloc[i] == 'red':
                skip += 1
            else:
                sh += cash * (1 - COST) / o[i]; cash = 0.0; ntr += 1
        V[i] = sh * c[i] + cash
        base = prevV + flow
        if base > 0 and i > 0:
            idx_v *= V[i] / base
        twr[i] = idx_v; prevV = V[i]
        cs[i] = cash / V[i] if V[i] > 0 else 0.0
    yrs = (x.index[-1] - t0).days / 365.25
    ir = irr(tf, fl, yrs, V[-1])
    return {'from': str(x.index[0].date()), 'to': str(x.index[-1].date()), 'invested': r4(contrib, 0),
            'final': r4(V[-1], 2), 'multiple': r4(V[-1] / contrib, 3), 'end_cash': r4(cash, 0),
            'irr_pct': r4(ir * 100 if ir is not None else None, 2),
            'twr_cagr_pct': r4((twr[-1] ** (1 / yrs) - 1) * 100, 2) if yrs > 0.5 else None,
            'mdd_twr_pct': r4(mdd(twr) * 100, 1), 'mdd_value_pct': r4(mdd(V) * 100, 1),
            'cash_avg_pct': r4(cs.mean() * 100, 1), 'trades': ntr, 'skipped_weeks': skip}


def sim_hold(d, state, turn_r, turn_g, a, b, rule):
    x = d[(d.index >= a) & (d.index <= b)]
    if len(x) < 10: return None
    st = state.reindex(x.index)
    o, c = x['o'].to_numpy(), x['c'].to_numpy()
    # 전환 확정 주 마지막 거래일 → 다음 거래일 신호
    tr = turn_r.reindex(d.index).fillna(False).astype(bool).shift(1, fill_value=False).reindex(x.index).to_numpy()
    tg = turn_g.reindex(d.index).fillna(False).astype(bool).shift(1, fill_value=False).reindex(x.index).to_numpy()
    sh = 0.0; cash = 1.0; ntr = 0; V = np.zeros(len(x)); flat = np.zeros(len(x), bool); log = []
    for i in range(len(x)):
        if i == 0:
            if rule == 'D' or st.iloc[0] != 'red':
                sh = cash * (1 - COST) / o[0]; cash = 0.0; ntr += 1
                log.append((str(x.index[0].date()), 'buy', r4(o[0], 2)))
        elif rule == 'C':
            if sh > 0 and tr[i]:
                cash = sh * o[i] * (1 - COST); sh = 0.0; ntr += 1; log.append((str(x.index[i].date()), 'sell', r4(o[i], 2)))
            elif sh == 0 and tg[i]:
                sh = cash * (1 - COST) / o[i]; cash = 0.0; ntr += 1; log.append((str(x.index[i].date()), 'buy', r4(o[i], 2)))
        V[i] = sh * c[i] + cash; flat[i] = sh == 0
    yrs = (x.index[-1] - x.index[0]).days / 365.25
    return {'from': str(x.index[0].date()), 'to': str(x.index[-1].date()), 'final': r4(V[-1], 4),
            'cagr_pct': r4((V[-1] ** (1 / yrs) - 1) * 100, 2) if yrs > 0.5 else None,
            'mdd_pct': r4(mdd(V) * 100, 1), 'cash_avg_pct': r4(flat.mean() * 100, 1), 'trades': ntr,
            '_log': log, '_V': pd.Series(V, index=x.index)}


def strip(r):
    return {k: v for k, v in r.items() if not k.startswith('_')} if r else None


# ───────────── 실행 ─────────────
def per_ticker(t, D):
    d = D['adj']
    w = weekly(d)
    wcol, E, Hh = colors(w['c'])
    state = daily_state(d, wcol)
    red, green = wcol == 'red', wcol == 'green'
    turn_r = red & ~red.shift(1, fill_value=False)
    turn_g = green & ~green.shift(1, fill_value=False)
    start = w.index[WARM] + pd.Timedelta(days=1)
    out = {'data_from': str(d.index[0].date()), 'rule_start': str(d.index[d.index >= start][0].date()),
           'weeks': int(len(w)), 'color_share_pct': {k: r4((wcol.iloc[WARM:] == k).mean() * 100, 1) for k in ('green', 'blue', 'red')},
           'red_turns': int(turn_r.iloc[WARM:].sum()), 'green_turns': int(turn_g.iloc[WARM:].sum()), 'periods': {}}
    pers = {'all': (start, END), '2004_2016': (max(start, P1[0]), P1[1]), '2017_': (max(start, P2[0]), P2[1])}
    for p, (a, b) in pers.items():
        if a >= b:
            out['periods'][p] = None; continue
        A = sim_dca(d, state, a, b, False); B = sim_dca(d, state, a, b, True)
        C = sim_hold(d, state, turn_r, turn_g, a, b, 'C'); Dd = sim_hold(d, state, turn_r, turn_g, a, b, 'D')
        o = {'A': A, 'B': B, 'C': strip(C), 'D': strip(Dd)}
        if A and B:
            o['B_minus_A_final'] = r4(B['final'] - A['final'], 2)
            o['B_minus_A_pct_of_A'] = r4((B['final'] / A['final'] - 1) * 100, 2)
        out['periods'][p] = o
    # 해마다 B−A
    yrs = {}
    for y in range(max(start.year + (0 if start.month == 1 and start.day <= 7 else 1), 1900), END.year + 1):
        a, b = pd.Timestamp(f'{y}-01-01'), min(pd.Timestamp(f'{y}-12-31'), END)
        A = sim_dca(d, state, a, b, False); B = sim_dca(d, state, a, b, True)
        if not A or not B: continue
        diff = B['final'] - A['final']
        yrs[y] = {'diff_pct': r4(diff / A['final'] * 100, 2), 'skipped': B['skipped_weeks'],
                  'sign': 0 if B['skipped_weeks'] == 0 or abs(diff) < 1e-9 else int(np.sign(diff))}
    def tally(ys):
        v = [yrs[y]['sign'] for y in ys if y in yrs]
        n = len(v); pos = v.count(1); neg = v.count(-1); eq = v.count(0)
        return {'years': n, 'B_gt_A': pos, 'B_lt_A': neg, 'same': eq,
                'B_gt_A_share_of_diff_years_pct': r4(pos / (pos + neg) * 100, 1) if pos + neg else None}
    out['yearly_B_minus_A'] = {'by_year': {str(k): v for k, v in yrs.items()},
                               'all': tally(list(yrs)), '2004_2016': tally(range(2004, 2017)), '2017_': tally(range(2017, 2027))}
    return out, {'w': w, 'wcol': wcol, 'state': state, 'turn_r': turn_r, 'turn_g': turn_g, 'E': E, 'H': Hh}


def case_july(t, D, X):
    """2026년 6~8월. 고점 = 6/22~7/24 최고 종가, 저점 = 7/13~8/7 최저 종가(case_2026_07.json 정의). SPY는 7/10 고점·7/29 저점도 같이."""
    d = D['adj']; w, wcol = X['w'], X['wcol']
    wwin = w[(w.index >= '2026-05-01') & (w.index <= '2026-09-30')]
    seq = [{'week_end': str(i.date()), 'close': r4(w.loc[i, 'c'], 2), 'color': wcol[i]} for i in wwin.index]
    c = d['c']
    hi = c[(c.index >= '2026-06-22') & (c.index <= '2026-07-24')]
    lo = c[(c.index >= '2026-07-13') & (c.index <= '2026-08-07')]
    if not len(hi) or not len(lo):
        return {'weekly': seq}
    dh, dl = hi.idxmax(), lo.idxmin()
    wk = lambda day: w.index[w.index >= day][0]
    wh, wl = wk(dh), wk(dl)
    tr = X['turn_r'][X['turn_r']].index; tg = X['turn_g'][X['turn_g']].index
    def near(turns, ref):
        a = [x for x in turns if x >= ref - pd.Timedelta(days=70)]
        aft = [x for x in turns if x >= ref]
        bef = [x for x in turns if x < ref and x >= ref - pd.Timedelta(days=70)]
        o = {}
        if aft:
            o['first_after'] = str(aft[0].date()); o['weeks_after'] = int(round((aft[0] - ref).days / 7))
        if bef:
            o['last_before'] = str(bef[-1].date()); o['weeks_before'] = int(round((ref - bef[-1]).days / 7))
        return o
    res = {'weekly': seq, 'high_day': str(dh.date()), 'high_close': r4(hi.max(), 2), 'high_week': str(wh.date()),
           'low_day': str(dl.date()), 'low_close': r4(lo.min(), 2), 'low_week': str(wl.date()),
           'drawdown_hi_to_lo_pct': r4((lo.min() / hi.max() - 1) * 100, 1),
           'red_turn_vs_high': near(tr, wh), 'green_turn_vs_low': near(tg, wl)}
    # 규칙 B·C가 2026-06-01~08-31에 한 일
    a, b = pd.Timestamp('2026-06-01'), pd.Timestamp('2026-08-31')
    st = X['state'].reindex(d.index)
    x = d[(d.index >= a) & (d.index <= b)]
    per = x.index.to_period('W-FRI'); first = np.r_[True, per[1:] != per[:-1]]
    bl = []
    for i in np.flatnonzero(first):
        day = x.index[i]; s = st.loc[day]
        bl.append({'d': str(day.date()), 'prior_week_color': s, 'B': 'skip' if s == 'red' else 'buy', 'open': r4(x['o'].iloc[i], 2)})
    res['rule_B_weeks'] = bl
    # C: 전체 기간 규칙을 그대로 돌린 흐름에서 이 구간 거래
    C = sim_hold(d, X['state'], X['turn_r'], X['turn_g'], pd.Timestamp(X['w'].index[WARM]) + pd.Timedelta(days=1), END, 'C')
    res['rule_C_trades_0501_0930'] = [l for l in C['_log'] if '2026-05-01' <= l[0] <= '2026-09-30']
    CV = C['_V']
    def rr(s, a_, b_):
        s = s[(s.index >= a_) & (s.index <= b_)]
        return r4((s.iloc[-1] / s.iloc[0] - 1) * 100, 2) if len(s) > 1 else None
    res['ret_0601_0831_pct'] = {'C': rr(CV, a, b), 'D_buyhold': rr(d['c'], a, b)}
    res['ret_high_to_0930_pct'] = {'C': rr(CV, dh, pd.Timestamp('2026-09-30')), 'D_buyhold': rr(d['c'], dh, pd.Timestamp('2026-09-30'))}
    if t == 'SPY':
        for nm, ref in (('ref_high_0710', '2026-07-10'), ('ref_low_0729', '2026-07-29')):
            r = pd.Timestamp(ref); wr = wk(r)
            res[nm] = {'week': str(wr.date()), **(near(tr, wr) if 'high' in nm else near(tg, wr))}
    return res


def prior_turns(t, D, X, pct=0.10):
    """앞선 변곡점: 주봉 종가 10% 지그재그 극값(사후 확정 — 정답지 용도) 뒤 반대 색 첫 전환까지 주 수, 그동안 빠진(오른) 폭."""
    w = X['w']; c = w['c'].to_numpy(); idx = w.index
    piv = []; mode = None; ext_i = 0
    for i in range(1, len(c)):
        if mode is None:
            mode = 'up' if c[i] >= c[0] else 'down'; ext_i = i; continue
        if mode == 'up':
            if c[i] > c[ext_i]: ext_i = i
            elif c[i] <= c[ext_i] * (1 - pct): piv.append(('high', ext_i)); mode = 'down'; ext_i = i
        else:
            if c[i] < c[ext_i]: ext_i = i
            elif c[i] >= c[ext_i] * (1 + pct): piv.append(('low', ext_i)); mode = 'up'; ext_i = i
    tr = X['turn_r'].to_numpy(); tg = X['turn_g'].to_numpy()
    rows = []
    for kind, i in piv:
        if i < WARM: continue
        arr = tr if kind == 'high' else tg
        j = next((k for k in range(i, len(c)) if arr[k]), None)
        if j is None: continue
        rows.append({'kind': kind, 'pivot_week': str(idx[i].date()), 'turn_week': str(idx[j].date()), 'lag_weeks': j - i,
                     'move_to_turn_pct': r4((c[j] / c[i] - 1) * 100, 1)})
    def summ(k):
        r = [x for x in rows if x['kind'] == k]
        if not r: return None
        lag = np.array([x['lag_weeks'] for x in r]); mv = np.array([x['move_to_turn_pct'] for x in r])
        return {'n': len(r), 'lag_weeks_median': r4(np.median(lag), 1), 'lag_weeks_p25_p75': [r4(np.percentile(lag, 25), 1), r4(np.percentile(lag, 75), 1)],
                'move_median_pct': r4(np.median(mv), 1)}
    return {'note': f'주봉 종가 {int(pct*100)}% 지그재그(사후 확정) 극값 → 고점이면 다음 red 전환, 저점이면 다음 green 전환까지',
            'high': summ('high'), 'low': summ('low'), 'last8': rows[-8:]}


def fact_check(DD, XX):
    fc = {}
    def cols_for(t):
        o = {}
        for kind in ('raw', 'adj'):
            w = weekly(DD[t][kind]); col, E, Hh = colors(w['c'])
            o[kind] = (w, col)
        return o
    C = {t: cols_for(t) for t in DD}
    # 1) 12/11 주 색
    tab = {}
    for t in DD:
        r = {}
        for kind in ('raw', 'adj'):
            w, col = C[t][kind]
            if END in col.index:
                r[kind] = {'color_1211': col[END], 'prev_week': col[col.index < END].iloc[-1], 'close_1211': r4(w.loc[END, 'c'], 2)}
        # EMA 초기값 민감도: 2024-01-01부터 받은 자료만으로(차트에 짧은 이력만 있을 때)
        w2 = weekly(DD[t]['raw'][DD[t]['raw'].index >= '2024-01-01']); c2, _, _ = colors(w2['c'])
        r['raw_from2024'] = c2.get(END)
        tab[t] = r
    fc['colors_1211'] = tab
    # 2) 엔비디아
    if 'NVDA' in DD:
        w, col = C['NVDA']['raw']; wa, cola = C['NVDA']['adj']
        win = w[(w.index >= '2026-09-01') & (w.index <= END)]
        fc['nvda_weeks_2026'] = [{'week_end': str(i.date()), 'o': r4(win.loc[i, 'o'], 2), 'h': r4(win.loc[i, 'h'], 2), 'l': r4(win.loc[i, 'l'], 2),
                                  'c': r4(win.loc[i, 'c'], 2), 'wk_chg_pct': r4((w['c'] / w['c'].shift(1) - 1).loc[i] * 100, 1),
                                  'color_raw': col[i], 'color_adj': cola.get(i)} for i in win.index]
        d = DD['NVDA']['raw']; s = d[(d.index >= '2026-09-01') & (d.index <= '2026-11-30')]
        fc['nvda_peak'] = {'max_close_day': str(s['c'].idxmax().date()), 'max_close': r4(s['c'].max(), 2),
                           'max_high_day': str(s['h'].idxmax().date()), 'max_high': r4(s['h'].max(), 2)}
        after = d[(d.index >= s['c'].idxmax()) & (d.index <= END)]
        fc['nvda_trough_after_peak'] = {'min_close_day': str(after['c'].idxmin().date()), 'min_close': r4(after['c'].min(), 2),
                                        'min_low_day': str(after['l'].idxmin().date()), 'min_low': r4(after['l'].min(), 2),
                                        'from_peak_close_pct': r4((after['c'].min() / s['c'].max() - 1) * 100, 1)}
        for k, v in (('close_1016', '2026-10-16'), ('close_1127', '2026-11-27')):
            x = pd.Timestamp(v)
            fc['nvda_' + k] = r4(d['c'].get(x), 2)
        # 연속 red 구간(2026-09~)
        runs = []; cur = None
        for i in win.index:
            if col[i] == 'red':
                cur = cur or [i, i]; cur[1] = i
            elif cur:
                runs.append(cur); cur = None
        if cur: runs.append(cur)
        fc['nvda_red_runs_2026'] = [{'from': str(a.date()), 'to': str(b.date()), 'weeks': int(((col.index >= a) & (col.index <= b)).sum())} for a, b in runs]
        # 2025 초록 연속
        g = w[(w.index >= '2025-04-01') & (w.index <= '2025-10-31')]
        fc['nvda_2025_weeks'] = [{'week_end': str(i.date()), 'c': r4(g.loc[i, 'c'], 2), 'color_raw': col[i], 'color_adj': cola.get(i)} for i in g.index]
        runs = []; cur = None
        for i in g.index:
            if col[i] == 'green':
                cur = cur or [i, i]; cur[1] = i
            elif cur:
                runs.append(cur); cur = None
        if cur: runs.append(cur)
        fc['nvda_green_runs_2025'] = [{'from': str(a.date()), 'to': str(b.date()), 'weeks': int(((g.index >= a) & (g.index <= b)).sum()),
                                       'c_from': r4(w.loc[a, 'c'], 2), 'c_to': r4(w.loc[b, 'c'], 2)} for a, b in runs]
        fc['nvda_close_20250509'] = r4(d['c'].get(pd.Timestamp('2025-05-09')), 2)
    fc['note'] = ('raw = 분할만 반영한 종가(트레이딩뷰 기본 화면과 같은 기준), adj = 배당까지 조정. '
                  'raw_from2024 = 2024-01-01부터의 자료로만 EMA를 시작했을 때 12/11 색(초기값 민감도).')
    return fc


def run(a):
    t0 = time.time()
    DD = load_fake() if a.fake else load_real()
    R = {'made': dt.datetime.utcnow().strftime('%Y-%m-%d %H:%MZ'), 'prereg': 'chart/db/turnpts/prereg3.json (index_rule_test)',
         'note': '실전 규칙 비교는 관문 N에 넣지 않는 기술 통계(판정은 종목 패널 4개 후보만). 해석 메모는 chart/tools/turnpts_elder_idx.py 머리말.',
         'fake': bool(a.fake), 'missing': [t for t in TICK if t not in DD], 'tickers': {}, 'case_2026_07': {}, 'prior_turns': {}}
    XX = {}
    for t in TICK:
        if t not in DD: continue
        o, X = per_ticker(t, DD[t]); XX[t] = X
        R['tickers'][t] = o
        try:
            R['case_2026_07'][t] = case_july(t, DD[t], X)
        except Exception as e:
            R['case_2026_07'][t] = {'error': str(e)}
        R['prior_turns'][t] = prior_turns(t, DD[t], X)
        print('끝', t, round(time.time() - t0), '초', file=sys.stderr)
    R['fact_check'] = fact_check(DD, XX)
    # 묶음: 해마다 B−A 합계
    tot = {k: {'B_gt_A': 0, 'B_lt_A': 0, 'same': 0} for k in ('all', '2004_2016', '2017_')}
    for t, o in R['tickers'].items():
        for k in tot:
            for kk in tot[k]:
                tot[k][kk] += o['yearly_B_minus_A'][k][kk]
    R['yearly_B_minus_A_pooled'] = tot
    R['took_s'] = round(time.time() - t0)
    fn = 'result_elder_idx' + ('_fake' if a.fake else '') + '.json'
    os.makedirs(a.out, exist_ok=True)
    json.dump(R, open(os.path.join(a.out, fn), 'w'), ensure_ascii=False, indent=1, default=str)
    print('끝 elder_idx', R['took_s'], '초', file=sys.stderr)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--fake', action='store_true')
    ap.add_argument('--out', default=os.path.join(ROOT, 'chart', 'db', 'turnpts'))
    run(ap.parse_args())
