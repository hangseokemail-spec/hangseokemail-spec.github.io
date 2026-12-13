"""평소 매매 기준(언제 사고 언제 파나) — 사전 등록 chart/db/turnpts/prereg4.json 의 시험 셋(담당 D):
calendar_4(한 번에 vs 4주 나눠 사기) · dip_ladder(급락 사다리) · trend_trim(40주선 2주 이탈 때 절반 줄이기).
정의·비교·성공 기준은 사전 등록 그대로(결과 보고 문턱·폭·배수 안 바꿈). 관문 N에 넣지 않는 기술 비교.
깃허브 Actions(core/heavy 이름 practice_d)에서 돈다.
  python3 chart/tools/practice_d.py [--fake] [--max N]   (--fake: 가짜 자료로 코드 점검만)

공통(prereg4 common)
- 편도 비용 0.05%(산 금액·판 금액에서 뺌), 현금 이자 0, 배당 조정가(조정 비율을 시가에도 곱함 — tvpicks.load와 같음).
- 신호는 그 주(W-FRI, 월~금) 마지막 거래일 마감 확정 → 다음 거래일 시가 실행. 매주 넣는 돈은 각 주 첫 거래일 시가.
- 자료: 야후 일봉(가장 이른 날~2026-12-11). 9개 대상 = SPY·QQQ·AAPL·MSFT·NVDA·AMZN·GOOGL·META·TSLA.
- 기간마다 새 계좌로 다시 시작(지표·고점은 그 전 자료까지 써서 미리 계산 — 미래 정보 아님).

해석 메모(원문이 모호한 곳 — 보수적으로 고르고 여기와 결과 파일 notes에 적음)
calendar_4
- 완결 연도 2004~2025(2026은 12/11에서 끝나 뺌). 대상이 그해 1월 첫 거래일 전에 상장돼 있어야 그해를 셈.
- 일시: 그해 첫 거래일 시가에 1 전부. 분할: 그해 첫 4개 주(W-FRI) 각 주 첫 거래일 시가에 0.25씩(남은 돈은 현금, 이자 0).
- 연말 = 그해 마지막 거래일 종가. 일별 최대 낙폭 = 시작 현금 1을 첫 값으로 넣은 하루 종가 계좌 값의 최대 낙폭.
- 짝 차이: 수익 차이 = (분할 연말 − 일시 연말)×100 %p, 낙폭 개선 = |일시 낙폭| − |분할 낙폭| %p(양수 = 분할이 덜 빠짐).
- 성공: SPY·QQQ 각각 전체(2004~2025) 낙폭 개선 중앙값 ≥ 1%p 그리고 수익 차이 중앙값 ≥ −0.5%p,
  그리고 전반(2004~2016)·후반(2017~2025) 낙폭 개선 중앙값 각각 > 0. 빅테크 7은 보조(판정 밖).
dip_ladder
- A: 매주 1을 그 주 첫 거래일 시가에 전부 삼. 사다리: 같은 날 0.8 삼, 0.2 예비 현금.
- 52주 최고 종가 = 최근 252거래일 최고 종가(오늘 포함, 자료가 짧으면 있는 만큼). 낙폭 = 종가/52주 최고 − 1.
  새 고점(종가 ≥ 어제까지의 52주 최고) 날 세 단계 모두 초기화. 단계는 초기화 사이 한 번씩만(처음 밑돈 날).
  그 상태는 전체 자료로 미리 계산(기간 시작 때 이미 밑돈 단계는 다시 안 쏨).
- 쏜 다음 거래일 시가: −10% → 예비 현금의 1/3, −15% → 그때 남은 예비 현금의 1/2, −20% → 전부.
  하루에 여러 단계를 처음 밑돌면 얕은 단계부터 차례로(예: −10·−15 함께 → 1/3 쓴 뒤 남은 것의 1/2).
  그날이 주 첫 거래일이면 그 주 유입(0.8 매수·0.2 예비)을 먼저 하고 예비 현금을 씀.
- 끝 값 = 주식 + 남은 예비 현금(이자 0). 총 투입금은 A와 같음.
- 성공: SPY·QQQ 모두 전체 기간 최종 금액 ≥ A, 그리고 전반(시작~2009-12-31)·후반(2010-01-01~) 각각
  (사다리 − A)의 부호가 전체와 같음(둘 다 ≥ 0). 하나라도 어긋나면 '수익 규칙 아님, 실행 장치(선택)'. 빅테크 7은 보조.
trend_trim
- 주봉 종가(그 주 마지막 거래일 종가)와 40주 단순 이평(주봉 종가 40개). 아래 = 종가 < 이평, 위 = 종가 > 이평(같으면 둘 다 아님).
  아래 2주 연속 마감 → 절반 상태, 위 2주 연속 마감 → 전부 상태, 아니면 앞 상태 유지.
  전부 → 절반: 다음 거래일 시가에 보유 주식의 절반 매도. 절반 → 전부: 다음 거래일 시가에 현금 전부로 매수(롱 전용).
- 시작 = 40주 이평과 2주 확인이 처음 가능한 주(41번째 주봉) 다음 거래일. 그날 상태가 절반이면 현금의 절반만 사고 시작.
  D(보유)는 같은 날 시가에 전부 사서 끝까지.
- 연 수익 = 연복리(CAGR), 최대 낙폭 = 하루 종가 계좌 값. 기간: 전체(시작~2026-12-11)·2004~2016·2017~,
  기간 안이 1년 미만이면 그 기간은 뺌.
- 패널: chart/tools/turnpts.py와 같은 목록(chart/db/universe.json 중 auto 아닌 것)·같은 받는 법(tvpicks.load)·
  같은 문턱(2004-01-01 이후 일봉 400개 이상)으로 고른 종목. 단 기간은 가장 이른 날부터 받음.
  종목마다 연 수익 차이(절반 줄이기 − D, %p)와 낙폭 비율(|절반 줄이기 낙폭| ÷ |D 낙폭|)을 구해 그 중앙값.
- 성공(보수적으로 읽음): 패널 중앙값이 전반(2004~2016)·후반(2017~) 모두 연 수익 차이 ≥ −1%p 그리고 낙폭 비율 ≤ 2/3,
  그리고 9개 대상 중앙값도 같은 두 기간에서 같은 판단(두 조건 충족 여부·연 수익 차이 부호)이 패널과 같아야 함.
  어느 기간이든 패널 중앙값 연 수익 차이 < −1%p 이거나 패널과 9개 방향이 갈리면 '기각'.
  둘 다 아니면서 낙폭 조건만 못 미치면 '미통과(기각 조건엔 안 걸림)'.
- 비교: 엘더 규칙 C는 chart/db/turnpts/result_elder_idx.json 숫자를 그대로 옮김(시작일이 다름 — 그쪽은 35주 워밍업).
- 생존 편향: 패널은 지금 목록에 있는 종목만(사라진·빠진 종목 없음) — 보유(D)가 실제보다 좋게 나오는 쪽으로 기울 수 있음.
"""
import argparse, datetime as dt, json, os, sys, time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'core', 'data'))
from turnpts_elder_idx import weekly, mdd, irr, r4   # 주봉·낙폭·IRR 재사용

TICK9 = ['SPY', 'QQQ', 'AAPL', 'MSFT', 'NVDA', 'AMZN', 'GOOGL', 'META', 'TSLA']
IDX = ['SPY', 'QQQ']
END = pd.Timestamp('2026-12-11')
COST = 0.0005
PERS_TT = {'2004_2016': (pd.Timestamp('2004-01-01'), pd.Timestamp('2016-12-31')),
           '2017_': (pd.Timestamp('2017-01-01'), END)}


def med(v):
    v = [x for x in v if x is not None and np.isfinite(x)]
    return float(np.median(v)) if v else None


# ───────────── 자료 ─────────────
def load_real(maxn=0):
    import tvpicks as T
    U = json.load(open(os.path.join(ROOT, 'chart', 'db', 'universe.json')))
    panel = [x['t'] for x in U['list'] if not x.get('auto')]
    if maxn: panel = panel[:maxn]
    want = list(dict.fromkeys(TICK9 + panel))
    data = T.load(want, '1970-01-01')
    out = {}
    for t, d in data.items():
        d = d[~d.index.duplicated()].sort_index()
        d = d[d.index <= END][['o', 'h', 'l', 'c']]
        if len(d): out[t] = d
    # 패널 문턱(turnpts.py와 같음): 2004-01-01 이후 일봉 400개 이상
    mem = [t for t in panel if t in out and (out[t].index >= '2004-01-01').sum() >= 400]
    return out, mem, len(panel)


def load_fake(maxn=0):
    rng = np.random.default_rng(3)
    idx = pd.bdate_range('1993-01-29', END)
    out = {}
    names = TICK9 + [f'P{i}' for i in range(maxn or 12)]
    for i, t in enumerate(names):
        r = rng.normal(0.0004, 0.015 + 0.01 * (i % 3), len(idx))
        c = 50 * np.exp(np.cumsum(r))
        o = c * np.exp(rng.normal(0, 0.004, len(idx)))
        d = pd.DataFrame({'o': o, 'h': np.maximum(o, c) * 1.01, 'l': np.minimum(o, c) * 0.99, 'c': c}, index=idx)
        if t == 'QQQ': d = d[d.index >= '1999-03-10']
        if t == 'META': d = d[d.index >= '2012-05-18']
        if t.startswith('P') and i % 4 == 0: d = d[d.index >= '2015-01-01']
        out[t] = d
    mem = [t for t in names if t.startswith('P') and (out[t].index >= '2004-01-01').sum() >= 400]
    return out, mem, len(names) - 9


def week_first(ix):
    per = ix.to_period('W-FRI')
    return np.r_[True, per[1:] != per[:-1]]


# ───────────── calendar_4 ─────────────
def cal4_year(d, y):
    x = d[(d.index >= f'{y}-01-01') & (d.index <= f'{y}-12-31')]
    if len(x) < 100 or d.index[0].year >= y:   # 그해 첫 거래일 전 상장이어야 함
        return None
    o, c = x['o'].to_numpy(), x['c'].to_numpy()
    fw = np.flatnonzero(week_first(x.index))[:4]
    # 일시
    shL = (1 - COST) / o[0]
    VL = shL * c
    # 분할
    sh = 0.0; cash = 1.0; VS = np.zeros(len(x)); buys = set(fw.tolist())
    for i in range(len(x)):
        if i in buys:
            sh += 0.25 * (1 - COST) / o[i]; cash -= 0.25
        VS[i] = sh * c[i] + max(cash, 0.0)
    mL = mdd(np.r_[1.0, VL]); mS = mdd(np.r_[1.0, VS])
    return {'lump_end': r4(VL[-1], 4), 'split_end': r4(VS[-1], 4), 'lump_mdd_pct': r4(mL * 100, 2), 'split_mdd_pct': r4(mS * 100, 2),
            'ret_diff_pp': r4((VS[-1] - VL[-1]) * 100, 2), 'mdd_impr_pp': r4((abs(mL) - abs(mS)) * 100, 2),
            'buy_days': [str(x.index[i].date()) for i in fw]}


def calendar_4(D):
    R = {}
    for t in TICK9:
        if t not in D: continue
        ys = {}
        for y in range(2004, 2026):
            r = cal4_year(D[t], y)
            if r: ys[y] = r
        def summ(rng):
            v = [ys[y] for y in rng if y in ys]
            if not v: return None
            di = [r['ret_diff_pp'] for r in v]; im = [r['mdd_impr_pp'] for r in v]
            return {'years': len(v), 'mdd_impr_median_pp': r4(med(im), 2), 'ret_diff_median_pp': r4(med(di), 2),
                    'mdd_impr_mean_pp': r4(np.mean(im), 2), 'ret_diff_mean_pp': r4(np.mean(di), 2),
                    'split_better_mdd_years': int(sum(1 for x in im if x > 0)), 'split_higher_end_years': int(sum(1 for x in di if x > 0))}
        R[t] = {'all_2004_2025': summ(range(2004, 2026)), '2004_2016': summ(range(2004, 2017)), '2017_2025': summ(range(2017, 2026)),
                'by_year': {str(y): v for y, v in ys.items()}}
    ok = {}
    for t in IDX:
        s = R.get(t)
        if not s or not s['all_2004_2025']:
            ok[t] = None; continue
        a, p1, p2 = s['all_2004_2025'], s['2004_2016'], s['2017_2025']
        c = {'mdd_impr_median_ge_1pp': a['mdd_impr_median_pp'] >= 1.0,
             'ret_diff_median_ge_-0.5pp': a['ret_diff_median_pp'] >= -0.5,
             'first_half_mdd_impr_median_pos': bool(p1 and p1['mdd_impr_median_pp'] > 0),
             'second_half_mdd_impr_median_pos': bool(p2 and p2['mdd_impr_median_pp'] > 0)}
        c['pass'] = all(c.values()); ok[t] = c
    passed = all(v and v['pass'] for v in ok.values())
    return {'by_target': R, 'criteria_SPY_QQQ': ok, 'pass': passed,
            'verdict': ('통과 — 4주 분할의 위험 개선 주장 가능' if passed else "미통과 — '4주 분할의 위험 개선' 주장 안 함")}


# ───────────── dip_ladder ─────────────
LV = (-0.10, -0.15, -0.20)
FR = (1 / 3, 1 / 2, 1.0)


def ladder_triggers(d):
    """날마다 그날 처음 밑돈 단계 목록(전체 자료로 계산). 실행은 다음 거래일 시가."""
    c = d['c'].to_numpy()
    hi = d['c'].rolling(252, min_periods=1).max().to_numpy()
    prev_hi = np.r_[np.inf, hi[:-1]]
    flags = [False] * 3; trig = [[] for _ in range(len(c))]
    for i in range(len(c)):
        if c[i] >= prev_hi[i]:
            flags = [False] * 3; continue
        dd = c[i] / hi[i] - 1
        for k, L in enumerate(LV):
            if not flags[k] and dd < L:
                flags[k] = True; trig[i].append(k)
    s = pd.Series(trig, index=d.index)
    return s.shift(1).reindex(d.index)   # 다음 거래일에 실행할 단계


def sim_ladder(d, trig, a, b, ladder):
    x = d[(d.index >= a) & (d.index <= b)]
    if len(x) < 60: return None
    tg = trig.reindex(x.index)
    first = week_first(x.index)
    o, c = x['o'].to_numpy(), x['c'].to_numpy()
    sh = 0.0; res = 0.0; contrib = 0.0; nd = 0
    V = np.zeros(len(x)); twr = np.ones(len(x)); cs = np.zeros(len(x)); tf = []; fl = []
    t0 = x.index[0]; prevV = 0.0; iv = 1.0
    for i in range(len(x)):
        flow = 0.0
        if first[i]:
            flow = 1.0; contrib += 1.0
            tf.append((x.index[i] - t0).days / 365.25); fl.append(1.0)
            buy = 0.8 if ladder else 1.0
            sh += buy * (1 - COST) / o[i]; res += 1.0 - buy
        if ladder:
            ks = tg.iloc[i]
            if isinstance(ks, list) and ks and res > 0:
                for k in ks:
                    amt = res * FR[k]
                    if amt > 0:
                        sh += amt * (1 - COST) / o[i]; res -= amt; nd += 1
        V[i] = sh * c[i] + res
        base = prevV + flow
        if base > 0 and i > 0: iv *= V[i] / base
        twr[i] = iv; prevV = V[i]
        cs[i] = res / V[i] if V[i] > 0 else 0.0
    yrs = (x.index[-1] - t0).days / 365.25
    ir = irr(tf, fl, yrs, V[-1])
    return {'from': str(x.index[0].date()), 'to': str(x.index[-1].date()), 'invested': r4(contrib, 0), 'final': r4(V[-1], 2),
            'multiple': r4(V[-1] / contrib, 3), 'end_reserve': r4(res, 2), 'irr_pct': r4(ir * 100 if ir is not None else None, 2),
            'mdd_twr_pct': r4(mdd(twr) * 100, 1), 'mdd_value_pct': r4(mdd(V) * 100, 1), 'reserve_avg_pct': r4(cs.mean() * 100, 1),
            'deploys': nd}


def dip_ladder(D):
    R = {}
    for t in TICK9:
        if t not in D: continue
        d = D[t]; trig = ladder_triggers(d)
        pers = {'all': (d.index[0], END), 'first_to_2009': (d.index[0], pd.Timestamp('2009-12-31')),
                'second_2010_': (pd.Timestamp('2010-01-01'), END)}
        o = {'data_from': str(d.index[0].date())}
        for p, (a, b) in pers.items():
            if a >= b: o[p] = None; continue
            A = sim_ladder(d, trig, a, b, False); L = sim_ladder(d, trig, a, b, True)
            if not A or not L: o[p] = None; continue
            o[p] = {'A': A, 'ladder': L, 'ladder_minus_A_pct_of_A': r4((L['final'] / A['final'] - 1) * 100, 2),
                    'sign': int(np.sign(L['final'] - A['final']))}
        R[t] = o
    ok = {}
    for t in IDX:
        o = R.get(t)
        if not o or not o.get('all'):
            ok[t] = None; continue
        s_all = o['all']['sign']
        c = {'all_final_ge_A': o['all']['ladder']['final'] >= o['all']['A']['final'],
             'first_half_same_dir': bool(o['first_to_2009'] and o['first_to_2009']['sign'] >= 0 and s_all >= 0),
             'second_half_same_dir': bool(o['second_2010_'] and o['second_2010_']['sign'] >= 0 and s_all >= 0)}
        c['pass'] = all(c.values()); ok[t] = c
    passed = all(v and v['pass'] for v in ok.values())
    return {'by_target': R, 'criteria_SPY_QQQ': ok, 'pass': passed,
            'verdict': ('통과 — 수익 규칙 후보' if passed else "미통과 — '수익 규칙 아님, 실행 장치(선택)'로만")}


# ───────────── trend_trim ─────────────
def trim_regime(d):
    w = weekly(d)
    sma = w['c'].rolling(40).mean()
    below = (w['c'] < sma).fillna(False); above = (w['c'] > sma).fillna(False)
    b2 = below & below.shift(1, fill_value=False); a2 = above & above.shift(1, fill_value=False)
    reg = pd.Series(np.nan, index=w.index)
    reg[b2] = 0.5; reg[a2] = 1.0
    reg = reg.ffill().fillna(1.0)
    st = pd.Series(np.nan, index=d.index); st[w.index] = reg.values
    state = st.shift(1).ffill()   # 하루 t에 적용할 '직전 확정 주' 상태
    start = w.index[40] + pd.Timedelta(days=1) if len(w) > 41 else None
    return state, start, int(((reg.diff().fillna(0)) != 0).sum())


def sim_trim(d, state, a, b, rule):
    x = d[(d.index >= a) & (d.index <= b)]
    if len(x) < 252: return None
    o, c = x['o'].to_numpy(), x['c'].to_numpy(); st = state.reindex(x.index).fillna(1.0).to_numpy()
    sh = 0.0; cash = 1.0; V = np.zeros(len(x)); ntr = 0; half = np.zeros(len(x), bool); cur = None
    for i in range(len(x)):
        if i == 0:
            frac = 1.0 if rule == 'D' else st[0]
            sh = cash * frac * (1 - COST) / o[0]; cash -= cash * frac; ntr += 1; cur = frac
        elif rule == 'T' and st[i] != cur:
            if st[i] == 0.5 and sh > 0:
                q = sh / 2; cash += q * o[i] * (1 - COST); sh -= q; ntr += 1
            elif st[i] == 1.0 and cash > 0:
                sh += cash * (1 - COST) / o[i]; cash = 0.0; ntr += 1
            cur = st[i]
        V[i] = sh * c[i] + cash; half[i] = cur == 0.5
    yrs = (x.index[-1] - x.index[0]).days / 365.25
    return {'from': str(x.index[0].date()), 'to': str(x.index[-1].date()), 'final': r4(V[-1], 4),
            'cagr_pct': r4((V[-1] ** (1 / yrs) - 1) * 100, 2) if yrs >= 1 else None,
            'mdd_pct': r4(mdd(V) * 100, 1), 'half_share_pct': r4(half.mean() * 100, 1), 'trades': ntr}


def trim_one(d):
    state, start, nsw = trim_regime(d)
    if start is None: return None
    out = {'rule_start': None, 'switches': nsw, 'periods': {}}
    s0 = d.index[d.index >= start]
    if not len(s0): return None
    out['rule_start'] = str(s0[0].date())
    pers = {'all': (start, END), **{k: (max(start, a), b) for k, (a, b) in PERS_TT.items()}}
    for p, (a, b) in pers.items():
        if a >= b: out['periods'][p] = None; continue
        T_ = sim_trim(d, state, a, b, 'T'); D_ = sim_trim(d, state, a, b, 'D')
        if not T_ or not D_ or T_['cagr_pct'] is None or D_['cagr_pct'] is None:
            out['periods'][p] = None; continue
        ratio = abs(T_['mdd_pct']) / abs(D_['mdd_pct']) if D_['mdd_pct'] else None
        out['periods'][p] = {'trim': T_, 'D': D_, 'cagr_diff_pp': r4(T_['cagr_pct'] - D_['cagr_pct'], 2),
                             'mdd_ratio': r4(ratio, 3)}
    return out


def trend_trim(D, mem):
    try:
        E = json.load(open(os.path.join(ROOT, 'chart', 'db', 'turnpts', 'result_elder_idx.json')))['tickers']
    except Exception:
        E = {}
    nine = {}
    for t in TICK9:
        if t not in D: continue
        r = trim_one(D[t])
        if r:
            for p in r['periods']:
                ec = ((E.get(t) or {}).get('periods') or {}).get(p) or {}
                if r['periods'][p] is not None and ec.get('C'):
                    r['periods'][p]['elder_C'] = {k: ec['C'].get(k) for k in ('from', 'cagr_pct', 'mdd_pct', 'cash_avg_pct', 'trades')}
                    r['periods'][p]['elder_D'] = {k: (ec.get('D') or {}).get(k) for k in ('from', 'cagr_pct', 'mdd_pct')}
        nine[t] = r
    panel = {}
    for t in mem:
        r = trim_one(D[t])
        if r: panel[t] = r

    def agg(G):
        o = {}
        for p in ('all', '2004_2016', '2017_'):
            rows = [g['periods'][p] for g in G.values() if g and g['periods'].get(p)]
            if not rows: o[p] = None; continue
            dif = [r['cagr_diff_pp'] for r in rows]; rat = [r['mdd_ratio'] for r in rows if r['mdd_ratio'] is not None]
            o[p] = {'n': len(rows), 'cagr_diff_median_pp': r4(med(dif), 2), 'mdd_ratio_median': r4(med(rat), 3),
                    'trim_cagr_median_pct': r4(med([r['trim']['cagr_pct'] for r in rows]), 2),
                    'D_cagr_median_pct': r4(med([r['D']['cagr_pct'] for r in rows]), 2),
                    'trim_mdd_median_pct': r4(med([r['trim']['mdd_pct'] for r in rows]), 1),
                    'D_mdd_median_pct': r4(med([r['D']['mdd_pct'] for r in rows]), 1),
                    'share_trim_cagr_ge_D_pct': r4(np.mean([x >= 0 for x in dif]) * 100, 1),
                    'share_mdd_ratio_le_2_3_pct': r4(np.mean([x <= 2 / 3 for x in rat]) * 100, 1) if rat else None}
            if o[p]:
                o[p]['cond_cagr'] = o[p]['cagr_diff_median_pp'] >= -1.0
                o[p]['cond_mdd'] = o[p]['mdd_ratio_median'] is not None and o[p]['mdd_ratio_median'] <= 2 / 3
        return o
    P, N = agg(panel), agg(nine)
    halves = ('2004_2016', '2017_')
    panel_pass = all(P.get(h) and P[h]['cond_cagr'] and P[h]['cond_mdd'] for h in halves)
    def dirn(x):
        return (x['cond_cagr'], x['cond_mdd'], int(np.sign(x['cagr_diff_median_pp']))) if x else None
    split = {h: dirn(P.get(h)) != dirn(N.get(h)) for h in halves}
    low = any(P.get(h) and P[h]['cagr_diff_median_pp'] < -1.0 for h in halves)
    if panel_pass and not any(split.values()):
        v = "통과 — '일부 줄이기 고려' 보조 후보(새 협의)"
    elif low or any(split.values()):
        v = '기각' + (' — 패널 중앙값 연 수익이 D보다 1%p 넘게 낮은 기간 있음' if low else '') + (' — 패널·9개 방향 갈림' if any(split.values()) else '')
    else:
        v = '미통과(기각 조건엔 안 걸림 — 낙폭 2/3 조건 못 미침)'
    return {'panel_n': len(panel), 'panel_median': P, 'nine_median': N, 'nine': nine,
            'direction_split_panel_vs_nine': split, 'pass': bool(panel_pass and not any(split.values())), 'verdict': v,
            'panel_tickers': sorted(panel),
            'survivorship': '패널은 지금 목록(chart/db/universe.json)에 남은 종목만 — 상장 폐지·지수 제외 종목이 빠져 생존 편향이 있음(보유 D 쪽이 실제보다 좋게 보일 수 있음). 9개 대상도 사후에 고른 승자들.'}


def run(a):
    t0 = time.time()
    D, mem, nlist = (load_fake if a.fake else load_real)(a.max)
    R = {'made': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%MZ'), 'prereg': 'chart/db/turnpts/prereg4.json (calendar_4·dip_ladder·trend_trim, 담당 D)',
         'note': '관문 N에 넣지 않는 기술 비교. 정의·성공 기준은 사전 등록 그대로. 해석 메모(모호한 곳의 보수적 선택)는 chart/tools/practice_d.py 머리말에 전문.',
         'fake': bool(a.fake), 'common': {'cost_one_way': COST, 'cash_interest': 0, 'prices': '야후 배당 조정가(시가에도 조정 비율)',
                                          'exec': '그 주 마지막 거래일 마감 확정 → 다음 거래일 시가', 'end': str(END.date())},
         'data_from': {t: str(D[t].index[0].date()) for t in TICK9 if t in D}, 'missing': [t for t in TICK9 if t not in D],
         'panel_list_n': nlist, 'panel_member_n': len(mem)}
    R['calendar_4'] = calendar_4(D); print('끝 calendar_4', round(time.time() - t0), file=sys.stderr)
    R['dip_ladder'] = dip_ladder(D); print('끝 dip_ladder', round(time.time() - t0), file=sys.stderr)
    R['trend_trim'] = trend_trim(D, mem); print('끝 trend_trim', round(time.time() - t0), file=sys.stderr)
    R['notes'] = {
        'calendar_4': '완결 연도 2004~2025, 그해 첫 거래일 전 상장된 대상만. 낙폭은 시작 현금 1을 첫 값으로 넣은 하루 종가 계좌 값. 낙폭 개선 = |일시| − |분할|. 성공은 SPY·QQQ 각각(빅테크 7 보조).',
        'dip_ladder': '52주 최고 = 252거래일 최고 종가(오늘 포함). 새 고점(종가 ≥ 어제까지 52주 최고)에 초기화, 단계 상태는 전체 자료로 미리 계산. 여러 단계 같은 날이면 얕은 것부터 차례로, 주 유입 먼저. 전·후반은 새 계좌. 성공 = 두 지수 전체 ≥ A 그리고 두 반 모두 ≥ A.',
        'trend_trim': '40주 단순 이평(주봉 종가), 2주 연속 확인. 41번째 주봉 다음 거래일 시작(그때 절반 상태면 절반만 매수). 패널 = turnpts.py 목록·문턱. 9개 방향 = 두 조건 충족 여부와 연 수익 차이 부호가 패널과 같은지(보수적). 엘더 C·D는 result_elder_idx.json에서 옮김(35주 워밍업이라 시작일 다름).'}
    R['took_s'] = round(time.time() - t0)
    fn = 'result_practice_d' + ('_fake' if a.fake else '') + '.json'
    os.makedirs(a.out, exist_ok=True)
    json.dump(R, open(os.path.join(a.out, fn), 'w'), ensure_ascii=False, indent=1, default=str)
    print('끝 practice_d', R['took_s'], '초', file=sys.stderr)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--fake', action='store_true')
    ap.add_argument('--max', type=int, default=0)
    ap.add_argument('--out', default=os.path.join(ROOT, 'chart', 'db', 'turnpts'))
    run(ap.parse_args())
