"""평소 매매 기준(언제 사고 언제 파나) — 사전 등록 prereg4.json 의 exposure_history + 시험 3개(담당 C).
  exposure_value · band_rebalance · pace_by_stage — 정의·비교·성공 기준 그대로(결과 보고 숫자 안 바꿈).
깃허브 Actions(core/heavy 이름 practice_c)에서 돈다. 관문 N에 넣지 않는 기술 비교.
  python3 chart/tools/practice_c.py [--fake]   (--fake: 가짜 시세로 코드 점검만, 결과 파일 안 씀)

1) exposure_history — Picker 주식 비중 제안·시장 단계의 과거 주간 '당시 시점 값' 복원
- 규칙: 앱이 매일 쓰는 코드 그대로 — features.build(시세 폴더, 명단, 날짜) → minervini.cross_section → market_scores
  (꼭지 점수·바닥 점수·국면) → market_now 와 같은 셈(구간 → 지침 표 범위 → 최소 EXPO_FLOOR + 나머지 × 범위 가운데, 반올림).
  모든 값은 그날 종가까지의 시세로만(롤링·EWM·그날 단면 순위). 현재 값을 과거로 끌어다 쓰지 않음.
- 원천: 야후 v8 일봉(앱 fetch.py 그대로, 2005-01-01~), VIX는 앱과 같이 허브 core/series/vix.json 값으로 맞춤. 2026-12-11 뒤 봉은 버림.
- 명단: 지금의 chart/db/universe.json(보유 auto 종목은 뺌 — 앱도 시장 점수 분포에서 뺌). 과거 S&P 500 편입 명단이 없어
  시장 폭·신고가/신저가·주도주 비율은 '지금 살아 있는 종목'으로만 셈(생존 편향 — 결과에 적음).
- 앱 화면 값과 다른 점: 오늘 점검은 현황판 공포탐욕(75↑ 꼭지 +5, 25↓ 바닥 +4)을 더하나 과거 자료가 없어 뺌(앱 로그 12일은 공포탐욕 없음 → 같은 셈).
  EXPO_FLOOR(0.2)는 2026-11-26 시뮬레이션(앞 2012~2020에서 고름)으로 정한 값 — 고정 규칙 값으로 그대로 씀(그 기간엔 표본 안 값이라 적음).
- 날짜: 주마다 그 주(W-FRI) 마지막 거래일 마감 값. 시세 시작(2005-01) 뒤 252거래일(첫 월간 표본일)부터.
- 검증: (가) 앱 로그(chart/db/log, 2026-11-25~12-11, 12일)의 실제 화면 값과 날짜마다 대조 (나) 월간이 만든 data/turn_stats.json
  (2006-01-03~2026-11-02, 5거래일 표본 1049개)의 구간별 개수·흔들림 비율을 같은 표본일로 다시 세어 대조.

2) 공통(prereg4 common): 편도 비용 0.05%, 현금 이자 0, 배당 조정가(조정 비율을 시가에도 곱함). 주 점수는 그 주 마지막 거래일
  마감 확정 → 다음 거래일(= 다음 주 첫 거래일) 시가 실행. 대상 SPY·QQQ. 시장 단계·비중 제안은 시장 하나(SPY 기준 점수)라 두 지수에 같이 씀.
  연 수익 = 자산 연복리(CAGR, 달력일). 최대 낙폭 = 하루 종가 자산 곡선. 평균 실제 주식 비중 = 하루 종가 기준 주식 ÷ 계좌의 평균.
  거래대금(회전) = 매 거래의 |거래액| ÷ 그때 계좌 값의 합(첫 매수 제외), 연 평균으로도 적음.
  시작: 첫 주 점수 확정(첫 월간 표본일 뒤 첫 주말) 다음 거래일(결과 파일 '비교 시작일'). 시험이 '2006~'이라 한 곳은 모두 이날부터, 같은 날 시작.

해석 메모(원문이 모호한 곳 — 보수적으로 고르고 여기 적음)
- exposure_value: E 고정 비중 = 2006~2016 주간 목표(최종 제안 %)의 단순 평균. 2017-01-03 시작해 S(매주 목표로)·E(매주 그 비중으로)·D(보유).
  성공 = 두 지수 각각 연 수익 S ≥ E, 최대 낙폭이 E보다 3%p 이상 작음, |평균 실제 비중 S − E| ≤ 5%p. 비중 차이가 5%p 넘으면 '유보'.
- band_rebalance: 기간 2006-01-09~2026-12-11 전체, 전반 ~2016-12-30, 후반 2017-01-03~(기간마다 새로 시작, 첫날 목표대로 삼).
  Fable 밴드 = 매월 첫 거래일 시가에 '시가 기준 실제 비중'이 그때 목표(직전 확정 주) ±10%p 밖이면 목표로. E = 같은 밴드에 목표를
  그 기간 주간 목표 평균으로 고정. F = 매주 첫 거래일 시가 목표로 정확히. D = 보유.
  아스트라 보조(exposure_band) = 매주 첫 거래일 시가 점검, 비중이 목표보다 5%p 넘게 많으면 초과분 절반 매도, 다음 주에 남은 초과(그 주
  목표 기준, 아직 초과면)를 마저 매도. '초과분만 덜기'를 문자 그대로 하면 모자랄 때 사지 않아 비중이 0으로 줄어드니, 모자람(−5%p 넘게)도
  같은 방식(절반 → 다음 주 나머지)으로 채움 — 원문에 없는 대칭 가정(결과에 적음).
  Fable 성공 = 두 지수 모두 전체에서 연 수익 밴드 ≥ E, 최대 낙폭 3%p 이상 작음, 그리고 전·후반 각각 같은 방향(연 수익 차 ≥ 0, 낙폭 개선 > 0).
  아스트라 성공 = 두 지수, 전·후반 두 기간 모두 F 대비 회전 20% 이상 감소·연 수익 열위 0.5%p 이내·낙폭 악화 2%p 이내.
  아스트라 기준은 Fable 밴드(본 정의)와 아스트라 보조 밴드 각각에 적용해 따로 적음. 밴드 5·15%p는 민감도만.
- pace_by_stage: 매주 첫 거래일 시가에 1 유입. 직전 확정 주 단계: 꼭지 '심각'(점수 81~100) → 0 매수(전액 현금), 아니고 꼭지 '위험'(61~80)
  또는 바닥 '찾는 중'(바닥 시도 중, 26~50) → 그 주 금액 절반 매수, 나머지 현금. 단계가 풀린(둘 다 아님) 첫 주에 쌓인 현금 ÷ 4를
  한 몫으로 정해 그 주부터 4주 동안 한 몫씩 삼(그 주 유입 1은 별도로 다 삼). 나눠 사는 도중 다시 걸리면 남은 현금은 멈춤 →
  다시 풀린 첫 주에 남은 현금 ÷ 4로 새로 4주. 끝에 남은 현금도 최종 금액에 넣음. A = 매주 1 그대로.
  계좌 최대 낙폭: 두 가지로 셈 — (ㄱ) 넣는 돈 효과를 뺀 시간 가중 지수(TWR)의 낙폭, (ㄴ) 계좌 값 그대로의 낙폭. 성공은 둘 다
  2%p 이상 작을 때만(보수적). 전반 2006-01-09~2015-12-31, 후반 2016-01-04~(새로 시작). '같은 방향' = 두 기간 모두 두 낙폭 개선 > 0.
  무작위: 전체 기간에서 '0 매수 주' 수·'절반 주' 수를 같게 무작위로 고르고(겹치지 않게) 같은 풀기 규칙으로 1,000회(시드 0).
  '상위 10%' = 규칙의 TWR 낙폭이 무작위의 90% 이상보다 작음(낙폭이 질문의 대상이라 낙폭으로 셈, 계좌 값 낙폭·최종 금액 백분위도 적음).
"""
import argparse, json, os, sys, time, glob

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)

END = pd.Timestamp('2026-12-11')
COST = 0.0005
OUT = os.path.join(ROOT, 'chart', 'db', 'turnpts')
H1_END = pd.Timestamp('2016-12-31')     # exposure_value·band_rebalance 나눔
P_H1_END = pd.Timestamp('2015-12-31')   # pace_by_stage 전반 끝
NRAND = 1000


def r4(x, n=4):
    try:
        x = float(x)
    except Exception:
        return None
    return None if not np.isfinite(x) else round(x, n)


# ───────────── 1. 시세 받기(앱 fetch.py 그대로) ─────────────
def fetch_all(px, tickers):
    import fetch
    from concurrent.futures import ThreadPoolExecutor
    os.makedirs(px, exist_ok=True)
    with ThreadPoolExecutor(6) as ex:
        res = list(ex.map(lambda t: fetch.get(t, px, True), tickers))
    fails = [r[0] for r in res if r[1] != 'ok']
    try:
        fetch.vix_one_source(px)
    except Exception as e:
        print('VIX 맞춤 실패', e, file=sys.stderr)
    cut = int((END + pd.Timedelta(days=1)).timestamp())
    for p in glob.glob(os.path.join(px, '*.csv')):
        lines = open(p).read().splitlines()
        keep = [lines[0]] + [x for x in lines[1:] if int(x.split(',', 1)[0]) < cut]
        open(p, 'w').write('\n'.join(keep) + '\n')
    return fails


def fake_px(px, tickers):
    """코드 점검용 가짜 시세(무작위 걸음)."""
    os.makedirs(px, exist_ok=True)
    idx = pd.bdate_range('2005-01-03', END)
    rng = np.random.default_rng(1)
    for t in tickers:
        r = rng.normal(0.0004, 0.012, len(idx))
        c = 50 * np.exp(np.cumsum(r))
        o = c * (1 + rng.normal(0, 0.003, len(idx)))
        h = np.maximum(c, o) * 1.005; lo = np.minimum(c, o) * 0.995
        v = rng.integers(1e6, 5e6, len(idx))
        ts = ((idx - pd.Timestamp('1970-01-01')) // pd.Timedelta(seconds=1)).to_numpy()
        df = pd.DataFrame({'ts': ts, 'open': o, 'high': h, 'low': lo, 'close': c, 'adjclose': c, 'volume': v})
        df.to_csv(os.path.join(px, t.replace('^', '') + '.csv'), index=False)
    return []


# ───────────── 2. 시장 점수·비중 제안 복원 ─────────────
def app_turn(ts, bs, phase_code, MV):
    """market_now 와 같은 셈(공포탐욕 없음): 반올림 점수 → 구간 → 국면별 지침 범위 → 최종 제안."""
    ts, bs = int(round(ts)), int(round(bs))
    phase = {1: '상승', 2: '압력', 3: '조정'}[int(phase_code)]
    tn, tr = MV._band(ts, MV.TOP_BANDS); bn, br_ = MV._band(bs, MV.BOT_BANDS)
    if phase == '상승': ex = tr
    elif phase == '조정': ex = br_
    else: ex = (round((tr[0] + br_[0]) / 2), round((tr[1] + br_[1]) / 2))
    mid = (ex[0] + ex[1]) / 2
    adj = round(MV.EXPO_FLOOR * 100 + (1 - MV.EXPO_FLOOR) * mid)
    return {'top': ts, 'top_band': tn, 'bot': bs, 'bot_band': bn, 'phase': phase, 'expo_raw': mid, 'expo': int(adj)}


def log_turns():
    out = {}

    def find(o):
        if isinstance(o, dict):
            if isinstance(o.get('turn'), dict) and 'top_score' in o['turn']:
                return o['turn']
            for v in o.values():
                r = find(v)
                if r: return r
        if isinstance(o, list):
            for v in o:
                r = find(v)
                if r: return r
        return None
    for p in sorted(glob.glob(os.path.join(ROOT, 'chart', 'db', 'log', '*.json'))):
        try:
            t = find(json.load(open(p)))
        except Exception:
            continue
        if t and t.get('asof'):
            out[t['asof']] = {'top': t.get('top_score'), 'bot': t.get('bottom_score'), 'phase': t.get('phase'), 'expo': t.get('exposure'),
                              'fear_greed': (t.get('facts') or {}).get('공포탐욕(현황판)')}
    return out


def reconstruct(px):
    import features as F
    import minervini as MV
    U = json.load(open(os.path.join(ROOT, 'chart', 'db', 'universe.json')))
    uni = [x for x in U['list'] if not x.get('auto')]
    spy = F.load_px(px, 'SPY')
    idx = spy.index[spy.index <= END]
    s = pd.Series(idx, index=idx)
    wk = s.groupby(idx.to_period('W-FRI')).max()
    wk = pd.DatetimeIndex(wk.values)
    first = idx[252]
    wk = wk[wk >= first]
    sample = idx[252::5]
    logs = log_turns()
    logd = pd.DatetimeIndex([pd.Timestamp(k) for k in logs if pd.Timestamp(k) in idx])
    sel = wk.union(sample).union(logd)
    t0 = time.time()
    d, m = F.build(px, uni, dates=list(sel), min_bars=60)
    print('복원 계산', round(time.time() - t0), '초, 종목', d.t.nunique(), file=sys.stderr)
    m = m[m.index <= END]
    rows = {}
    cnt = d.groupby('date').size()
    for day in sel:
        if day not in m.index: continue
        r = m.loc[day]
        if not (np.isfinite(r.top_score) and np.isfinite(r.bot_score) and np.isfinite(r.mkt_phase)): continue
        a = app_turn(r.top_score, r.bot_score, r.mkt_phase, MV)
        a['n_stocks'] = int(cnt.get(day, 0))
        rows[day] = a
    H = pd.DataFrame.from_dict(rows, orient='index').sort_index()
    # 검증 (가) 앱 로그
    chk = []
    for k, v in sorted(logs.items()):
        day = pd.Timestamp(k)
        if day not in H.index:
            chk.append({'date': k, 'app': v, 'rebuilt': None}); continue
        h = H.loc[day]
        chk.append({'date': k, 'app': v, 'rebuilt': {'top': int(h.top), 'bot': int(h.bot), 'phase': h.phase, 'expo': int(h.expo)},
                    'same_expo': int(h.expo) == v['expo'], 'same_phase': h.phase == v['phase'],
                    'top_diff': int(h.top) - int(v['top']), 'bot_diff': int(h.bot) - int(v['bot'])})
    # 검증 (나) turn_stats 다시 세기
    c = spy.close
    f20 = (c.shift(-20) / c - 1) * 100
    low20 = c[::-1].rolling(20, min_periods=1).min()[::-1].shift(-1)
    dd20 = (low20 / c - 1) * 100
    ts_old = json.load(open(os.path.join(ROOT, 'chart', 'data', 'turn_stats.json')))
    Sm = H.loc[H.index.isin(sample)].join(pd.DataFrame({'f20': f20, 'dd20': dd20}), how='inner').dropna(subset=['f20', 'dd20'])
    Sm = Sm[(Sm.index >= pd.Timestamp(ts_old['from'])) & (Sm.index <= pd.Timestamp(ts_old['to']))]
    TOPN = [(20, '정상'), (40, '주의'), (60, '경계'), (80, '위험'), (100, '심각')]
    BOTN = [(25, '미확인'), (50, '찾는 중'), (75, '확인 가까움'), (100, '새 상승')]

    def table(col, bands, old):
        out, lo = {}, -1
        for hi, lab in bands:
            g = Sm[(Sm[col] > lo) & (Sm[col] <= hi)]; lo = hi
            o = old.get(lab, {})
            out[lab] = {'n_rebuilt': int(len(g)), 'n_app': o.get('n'),
                        'dd5_rebuilt': r4((g.dd20 < -5).mean() * 100, 1) if len(g) else None, 'dd5_app': o.get('dd5')}
        return out
    ts_cmp = {'from': ts_old['from'], 'to': ts_old['to'], 'n_rebuilt': int(len(Sm)), 'n_app': ts_old['all']['n'],
              'top': table('top', TOPN, ts_old['top']), 'bot': table('bot', BOTN, ts_old['bot'])}
    W = H.loc[H.index.isin(wk)].copy()
    return W, chk, ts_cmp, len(uni)


# ───────────── 3. 시세·달력 ─────────────
def load_index(px, t):
    import features as F
    d = F.load_px(px, t)
    d = d[d.index <= END]
    return d[['open', 'close']].rename(columns={'open': 'o', 'close': 'c'})


def week_first_flags(idx):
    per = idx.to_period('W-FRI')
    return pd.Series(per, index=idx).ne(pd.Series(per, index=idx).shift(1)).to_numpy()


def month_first_flags(idx):
    per = idx.to_period('M')
    return pd.Series(per, index=idx).ne(pd.Series(per, index=idx).shift(1)).to_numpy()


def eff_weekly(W, idx, col):
    """날마다 '직전 확정 주'(그날보다 앞선 마지막 주말 마감)의 값."""
    s = W[col].copy()
    s.index = s.index + pd.Timedelta(hours=12)   # 그날 마감 뒤 확정 → 다음 거래일부터
    return s.reindex(s.index.union(idx)).ffill().reindex(idx)


# ───────────── 4. 비중 전략 시뮬레이터 ─────────────
FIRST = [None]   # 첫 주 점수가 확정된 뒤 첫 거래일(main이 채움) — 모든 비교가 이날보다 앞서 시작하지 않음


def sim_weight(px, start, end, decide):
    """decide(i, w_open, tgt_series_idx) → 새 비중(0~1) 또는 None. 첫날은 반드시 비중을 정해야 함."""
    if FIRST[0] is not None: start = max(start, FIRST[0])
    P = px[(px.index >= start) & (px.index <= end)]
    o, c = P.o.to_numpy(), P.c.to_numpy()
    cash, sh = 1.0, 0.0
    V = np.empty(len(P)); Wc = np.empty(len(P)); turn = 0.0; ntr = 0
    for i in range(len(P)):
        vo = cash + sh * o[i]
        w = sh * o[i] / vo if vo > 0 else 0.0
        nw = decide(i, w, P.index[i])
        if nw is not None:
            delta = nw * vo - sh * o[i]
            if abs(delta) > 1e-12:
                cost = abs(delta) * COST
                sh += delta / o[i]; cash -= delta + cost
                if i > 0:
                    turn += abs(delta) / vo; ntr += 1
        V[i] = cash + sh * c[i]
        Wc[i] = sh * c[i] / V[i] if V[i] > 0 else 0.0
    yrs = (P.index[-1] - P.index[0]).days / 365.25
    peak = np.maximum.accumulate(V)
    return {'cagr': (V[-1] / V[0]) ** (1 / yrs) - 1 if yrs > 0 else np.nan, 'mdd': float((V / peak - 1).min()),
            'avg_w': float(Wc.mean()), 'turnover': turn, 'turnover_yr': turn / yrs if yrs > 0 else np.nan, 'trades': ntr,
            'start': str(P.index[0].date()), 'end': str(P.index[-1].date()), 'final': float(V[-1])}


def pack(r):
    return {'연수익%': r4(r['cagr'] * 100, 2), '최대낙폭%': r4(r['mdd'] * 100, 2), '평균주식비중%': r4(r['avg_w'] * 100, 1),
            '회전(합)': r4(r['turnover'], 3), '회전(연)': r4(r['turnover_yr'], 3), '거래수': r['trades'],
            '기간': f"{r['start']}~{r['end']}"}


def rule_target(tgt):
    first = [True]

    def f(i, w, day):
        return tgt[day]
    return f


def rule_weekly(tgt, wf_map):
    def f(i, w, day):
        if i == 0 or wf_map[day]:
            return tgt[day]
        return None
    return f


def rule_band_monthly(tgt, mf_map, band):
    def f(i, w, day):
        if i == 0:
            return tgt[day]
        if mf_map[day] and abs(w - tgt[day]) > band + 1e-12:
            return tgt[day]
        return None
    return f


def rule_astra(tgt, wf_map, band=0.05):
    st = {'pend': 0}

    def f(i, w, day):
        if i == 0:
            return tgt[day]
        if not wf_map[day]:
            return None
        dev = w - tgt[day]
        if st['pend'] != 0:
            side = st['pend']; st['pend'] = 0
            if dev * side > 0:          # 아직 같은 쪽으로 벗어나 있으면 나머지를 마저
                return tgt[day]
            return None
        if abs(dev) > band + 1e-12:
            st['pend'] = 1 if dev > 0 else -1
            return w - dev / 2
        return None
    return f


# ───────────── 5. 시험: exposure_value ─────────────
def test_exposure_value(W, PX):
    out = {'id': 'exposure_value'}
    tg_w = W['expo'] / 100.0
    E = float(tg_w[(W.index >= pd.Timestamp('2006-01-01')) & (W.index <= H1_END)].mean())
    out['E_고정비중%'] = r4(E * 100, 2)
    out['E_산출'] = '2006~2016 주간 목표(최종 제안 %) 단순 평균'
    res = {}; ok_all = True; hold = False
    for t, px in PX.items():
        idx = px.index
        tgt = eff_weekly(W.assign(w=tg_w), idx, 'w')
        wf = dict(zip(idx, week_first_flags(idx)))
        st = pd.Timestamp('2017-01-01')
        Pidx = idx[idx >= st]
        S = sim_weight(px, st, END, rule_weekly(tgt, wf))
        Ef = sim_weight(px, st, END, rule_weekly(pd.Series(E, index=idx), wf))
        D = sim_weight(px, st, END, rule_weekly(pd.Series(1.0, index=idx), {k: False for k in idx}))
        full = {k: sim_weight(px, pd.Timestamp('2006-01-01'), END, fn) for k, fn in
                (('S', rule_weekly(tgt, wf)), ('E', rule_weekly(pd.Series(E, index=idx), wf)))}
        c1 = bool(S['cagr'] >= Ef['cagr'])
        c2 = bool((S['mdd'] - Ef['mdd']) * 100 >= 3.0)
        wd = (S['avg_w'] - Ef['avg_w']) * 100
        c3 = bool(abs(wd) <= 5.0)
        if not c3: hold = True
        ok = c1 and c2 and c3
        ok_all = ok_all and ok
        res[t] = {'2017~': {'S_Picker': pack(S), 'E_고정': pack(Ef), 'D_보유': pack(D)},
                  '참고_2006~(S·E, E는 2006~2016 평균이라 앞 구간은 표본 안)': {'S': pack(full['S']), 'E': pack(full['E'])},
                  '연수익차_S-E_%p': r4((S['cagr'] - Ef['cagr']) * 100, 2), '낙폭개선_%p(+면 S가 작음)': r4((S['mdd'] - Ef['mdd']) * 100, 2),
                  '평균비중차_S-E_%p': r4(wd, 2),
                  '기준': {'연수익 S≥E': c1, '낙폭 3%p 이상 작음': c2, '|비중차|≤5%p': c3}, '통과': ok}
    out['결과'] = res
    out['판정'] = '유보(평균 비중 차이 5%p 초과)' if hold else ('통과' if ok_all else '미달')
    return out


# ───────────── 6. 시험: band_rebalance ─────────────
def test_band(W, PX):
    out = {'id': 'band_rebalance'}
    tg_w = W['expo'] / 100.0
    periods = {'전체': (pd.Timestamp('2006-01-01'), END), '전반': (pd.Timestamp('2006-01-01'), H1_END), '후반': (pd.Timestamp('2017-01-01'), END)}
    res = {}
    fable_ok = True; astra_ok = {'Fable밴드10': True, '아스트라밴드5': True}
    for t, px in PX.items():
        idx = px.index
        tgt = eff_weekly(W.assign(w=tg_w), idx, 'w')
        wf = dict(zip(idx, week_first_flags(idx))); mf = dict(zip(idx, month_first_flags(idx)))
        rt = {}
        for pn, (a, b) in periods.items():
            m = (W.index >= a) & (W.index <= b)
            Ew = float(tg_w[m].mean())
            Es = pd.Series(Ew, index=idx)
            R = {'B10': sim_weight(px, a, b, rule_band_monthly(tgt, mf, 0.10)),
                 'E10': sim_weight(px, a, b, rule_band_monthly(Es, mf, 0.10)),
                 'F': sim_weight(px, a, b, rule_weekly(tgt, wf)),
                 'D': sim_weight(px, a, b, rule_weekly(pd.Series(1.0, index=idx), {k: False for k in idx})),
                 'A5': sim_weight(px, a, b, rule_astra(tgt, wf, 0.05)),
                 'B5': sim_weight(px, a, b, rule_band_monthly(tgt, mf, 0.05)),
                 'B15': sim_weight(px, a, b, rule_band_monthly(tgt, mf, 0.15)),
                 'E5': sim_weight(px, a, b, rule_band_monthly(Es, mf, 0.05)),
                 'E15': sim_weight(px, a, b, rule_band_monthly(Es, mf, 0.15))}
            rt[pn] = {'E_고정비중%': r4(Ew * 100, 2), 'R': R}
        # Fable 기준
        def fab(pn):
            B, E = rt[pn]['R']['B10'], rt[pn]['R']['E10']
            return (B['cagr'] - E['cagr']) * 100, (B['mdd'] - E['mdd']) * 100
        cg, dd = fab('전체'); c1g, d1 = fab('전반'); c2g, d2 = fab('후반')
        f_ok = bool(cg >= 0 and dd >= 3.0 and c1g >= 0 and d1 > 0 and c2g >= 0 and d2 > 0)
        fable_ok = fable_ok and f_ok
        # 아스트라 기준
        def ast(key, pn):
            X, Fv = rt[pn]['R'][key], rt[pn]['R']['F']
            red = 1 - X['turnover'] / Fv['turnover'] if Fv['turnover'] > 0 else np.nan
            dc = (X['cagr'] - Fv['cagr']) * 100; dm = (X['mdd'] - Fv['mdd']) * 100
            return {'회전감소%': r4(red * 100, 1), '연수익차_%p': r4(dc, 2), '낙폭차_%p(-면 악화)': r4(dm, 2),
                    '통과': bool(red >= 0.20 and dc >= -0.5 and dm >= -2.0)}
        a_res = {}
        for lab, key in (('Fable밴드10', 'B10'), ('아스트라밴드5', 'A5')):
            a_res[lab] = {pn: ast(key, pn) for pn in ('전반', '후반')}
            a_res[lab]['두 기간 통과'] = all(a_res[lab][pn]['통과'] for pn in ('전반', '후반'))
            astra_ok[lab] = astra_ok[lab] and a_res[lab]['두 기간 통과']
        res[t] = {'기간별': {pn: {'E_고정비중%': v['E_고정비중%'],
                                 **{({'B10': '밴드10(Fable)', 'E10': 'E고정+밴드10', 'F': 'F매주정확', 'D': 'D보유', 'A5': '아스트라밴드5(보조)',
                                      'B5': '민감도_밴드5', 'B15': '민감도_밴드15', 'E5': '민감도_E밴드5', 'E15': '민감도_E밴드15'}[k]): pack(r)
                                    for k, r in v['R'].items()}} for pn, v in rt.items()},
                  'Fable': {'연수익차_밴드-E_%p': {'전체': r4(cg, 2), '전반': r4(c1g, 2), '후반': r4(c2g, 2)},
                            '낙폭개선_%p': {'전체': r4(dd, 2), '전반': r4(d1, 2), '후반': r4(d2, 2)}, '통과': f_ok},
                  '아스트라_vs_F': a_res}
    out['결과'] = res
    out['판정_Fable'] = "통과 — '시점 정보 쓸모'" if fable_ok else "미달 — 시점 정보 효과 확인 안 됨('평균 비중 효과', 안내는 '크기 관리'로만)"
    out['판정_아스트라'] = {k: ('통과' if v else '미달') for k, v in astra_ok.items()}
    out['판정_아스트라_메모'] = "본 정의(Fable 월 1회 ±10%p)와 보조(아스트라 주간 5%p 절반) 각각 F 대비, 두 지수·전후반 모두"
    return out


# ───────────── 7. 시험: pace_by_stage ─────────────
def pace_sim(px, flags):
    """flags: 주 첫 거래일마다 0(정상)·1(절반)·2(0 매수) 배열(그 주 첫날 순서). → (최종, TWR 낙폭, 계좌 낙폭, 넣은 돈)"""
    o, c = px.o.to_numpy(), px.c.to_numpy()
    n = len(px)
    wfi = np.flatnonzero(week_first_flags(px.index))
    buy = np.zeros(n); inflow = np.zeros(n); cashadd = np.zeros(n)
    cash = 0.0; tranche = 0.0; left = 0; prev = 0
    for k, i in enumerate(wfi):
        f = flags[k]
        inflow[i] = 1.0
        if f == 2:
            b = 0.0; cash += 1.0; left = 0
        elif f == 1:
            b = 0.5; cash += 0.5; left = 0
        else:
            b = 1.0
            if prev != 0 and cash > 1e-12:
                tranche = cash / 4; left = 4
            if left > 0:
                x = min(tranche, cash); b += x; cash -= x; left -= 1
                if left == 0 and cash < 1e-9: cash = 0.0
        prev = f
        buy[i] = b
        cashadd[i] = 1.0 - b
    sh = np.cumsum(buy * (1 - COST) / o)          # 비용은 산 금액에서 뺌
    cs = np.cumsum(cashadd)
    V = cs + sh * c
    # TWR: 그날 유입은 시가 전에 들어오므로 그날 수익 = (V_t − 유입_t)/V_{t−1}
    Vp = np.r_[np.nan, V[:-1]]
    with np.errstate(divide='ignore', invalid='ignore'):
        r = (V - inflow) / Vp - 1
    r[~np.isfinite(r)] = 0.0
    twr = np.cumprod(1 + r)
    dd_twr = float((twr / np.maximum.accumulate(twr) - 1).min())
    first = wfi[0] if len(wfi) else 0
    Vv = V[first:]
    dd_acc = float((Vv / np.maximum.accumulate(Vv) - 1).min())
    return float(V[-1]), dd_twr, dd_acc, float(inflow.sum())


def stage_flags(W, idx):
    top_b = eff_weekly(W, idx, 'top_band'); bot_b = eff_weekly(W, idx, 'bot_band')
    f = np.where(top_b == '심각', 2, np.where((top_b == '위험') | (bot_b == '바닥 시도 중'), 1, 0))
    ok = top_b.notna().to_numpy()
    return pd.Series(np.where(ok, f, 0), index=idx), ok


def test_pace(W, PX):
    out = {'id': 'pace_by_stage'}
    periods = {'전체': (pd.Timestamp('2006-01-01'), END), '전반': (pd.Timestamp('2006-01-01'), P_H1_END), '후반': (pd.Timestamp('2016-01-01'), END)}
    res = {}; all_ok = True
    for t, px in PX.items():
        rt = {}
        for pn, (a, b) in periods.items():
            P = px[(px.index >= max(a, FIRST[0])) & (px.index <= b)]
            fl, ok = stage_flags(W, P.index)
            wfi = np.flatnonzero(week_first_flags(P.index))
            # 첫 점수가 있는 주부터 시작
            okw = ok[wfi]
            st = wfi[np.argmax(okw)]
            P = P.iloc[st:]
            fl = fl.iloc[st:]
            wfi = np.flatnonzero(week_first_flags(P.index))
            fw = fl.to_numpy()[wfi].astype(int)
            S = pace_sim(P, fw); A = pace_sim(P, np.zeros_like(fw))
            rec = {'기간': f"{P.index[0].date()}~{P.index[-1].date()}", '주수': int(len(fw)),
                   '절반주': int((fw == 1).sum()), '0매수주': int((fw == 2).sum()),
                   '최종_A': r4(A[0], 2), '최종_S': r4(S[0], 2), '넣은돈': r4(A[3], 0), '최종비_S/A%': r4(S[0] / A[0] * 100, 2),
                   'TWR낙폭_A%': r4(A[1] * 100, 2), 'TWR낙폭_S%': r4(S[1] * 100, 2), 'TWR낙폭개선_%p': r4((S[1] - A[1]) * 100, 2),
                   '계좌낙폭_A%': r4(A[2] * 100, 2), '계좌낙폭_S%': r4(S[2] * 100, 2), '계좌낙폭개선_%p': r4((S[2] - A[2]) * 100, 2)}
            if pn == '전체':
                rng = np.random.default_rng(0)
                n1, n2 = int((fw == 1).sum()), int((fw == 2).sum())
                R = []
                for _ in range(NRAND):
                    perm = rng.permutation(len(fw))
                    f = np.zeros_like(fw); f[perm[:n2]] = 2; f[perm[n2:n2 + n1]] = 1
                    R.append(pace_sim(P, f)[:3])
                R = np.array(R)
                rec['무작위'] = {'회수': NRAND,
                               'TWR낙폭_규칙보다_큰_비율%': r4((R[:, 1] < S[1]).mean() * 100, 1),
                               '계좌낙폭_규칙보다_큰_비율%': r4((R[:, 2] < S[2]).mean() * 100, 1),
                               '최종금액_규칙보다_작은_비율%': r4((R[:, 0] < S[0]).mean() * 100, 1),
                               'TWR낙폭_중앙값%': r4(np.median(R[:, 1]) * 100, 2), '최종_중앙값': r4(np.median(R[:, 0]), 2)}
            rt[pn] = rec
        F_ = rt['전체']
        c1 = bool(F_['최종비_S/A%'] >= 99.0)
        c2 = bool(F_['TWR낙폭개선_%p'] >= 2.0 and F_['계좌낙폭개선_%p'] >= 2.0)
        c3 = bool(all(rt[p]['TWR낙폭개선_%p'] > 0 and rt[p]['계좌낙폭개선_%p'] > 0 for p in ('전반', '후반')))
        c4 = bool(F_['무작위']['TWR낙폭_규칙보다_큰_비율%'] >= 90.0)
        ok = c1 and c2 and c3 and c4
        all_ok = all_ok and ok
        res[t] = {'기간별': rt, '기준': {'최종 A의 99% 이상': c1, '낙폭 2%p 이상 작음(TWR·계좌 둘 다)': c2,
                                        '전·후반 같은 방향': c3, '무작위 상위 10%(TWR 낙폭)': c4}, '통과': ok}
    out['결과'] = res
    out['판정'] = '통과' if all_ok else "미달 — '속도 조절은 차이 없음, 심리용'(배수 안내 빼고 '나눠서'만)"
    return out


# ───────────── 8. 실행 ─────────────
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--fake', action='store_true')
    ap.add_argument('--px', default='/tmp/practice_c_px')
    a = ap.parse_args()
    t0 = time.time()
    import fetch
    U = json.load(open(os.path.join(ROOT, 'chart', 'db', 'universe.json')))
    tick = fetch.MARKET + [x['t'] for x in U['list'] if not x.get('auto')]
    if a.fake:
        U2 = [x for x in U['list'] if not x.get('auto')][:40]
        tick = fetch.MARKET + [x['t'] for x in U2]
        fails = fake_px(a.px, tick)
        import features as F
        _orig = json.load

        def jl(f, *k, **kw):
            d = _orig(f, *k, **kw)
            if isinstance(d, dict) and 'list' in d and 'top_n' in d:
                d = dict(d); d['list'] = U2
            return d
        json.load = jl
    else:
        fails = fetch_all(a.px, tick)
    print('시세 실패', len(fails), file=sys.stderr)
    W, chk, ts_cmp, nuni = reconstruct(a.px)
    print('주간 복원', len(W), W.index.min(), W.index.max(), file=sys.stderr)
    PX = {t: load_index(a.px, t) for t in ('SPY', 'QQQ')}
    i0 = PX['SPY'].index
    FIRST[0] = i0[i0 > W.index.min()][0]
    print('비교 시작일', FIRST[0].date(), file=sys.stderr)
    START = str(FIRST[0].date())
    ev = test_exposure_value(W, PX)
    br = test_band(W, PX)
    pc = test_pace(W, PX)
    same_e = sum(1 for x in chk if x.get('same_expo')); same_p = sum(1 for x in chk if x.get('same_phase'))
    hist = {'made': pd.Timestamp.utcnow().strftime('%Y-%m-%d %H:%M UTC'),
            'what': "Picker 주식 비중 제안·시장 단계 주간 복원(prereg4 exposure_history, 담당 C) — 앱 규칙 그대로, 그날까지 시세만, 지금 명단(생존 편향)",
            'cols': ['주 마지막 거래일', '꼭지 점수', '꼭지 구간', '바닥 점수', '바닥 구간', '국면', '지침 범위 가운데%', '최종 비중 제안%'],
            'rows': [[str(d.date()), int(r.top), r.top_band, int(r.bot), r.bot_band, r.phase, r4(r.expo_raw, 1), int(r.expo)] for d, r in W.iterrows()]}
    eh = {'복원': '가능(조건부)', '기간': f"{W.index.min().date()}~{W.index.max().date()} 주간 {len(W)}개",
          '방법': '앱 코드(features.build → minervini.cross_section/market_scores → market_now와 같은 셈)를 과거 날짜마다 그날까지 시세로만 다시 계산',
          '빠진 것·한계': ['명단은 지금 universe.json(보유 auto 제외, ' + str(nuni) + '종목) — 과거 편입 명단 없음 → 시장 폭·신고가/신저가·주도주 비율에 생존 편향',
                       '공포탐욕(현황판) 가산은 과거 자료가 없어 뺌(앱 로그 12일은 값 없음이라 같은 셈)',
                       'EXPO_FLOOR 0.2는 2012~2020 시뮬레이션으로 고른 고정값 — 2012~2020은 그 값에 대해 표본 안',
                       '야후 수정주가는 오늘 받은 값(배당·분할 소급 조정) — 비율·이평 비교라 점수 영향은 작음',
                       f"시세 받기 실패 {len(fails)}종목" + (f": {fails[:20]}" if fails else '')],
          '검증_앱로그': {'일수': len(chk), '비중 제안 일치': same_e, '국면 일치': same_p, '날짜별': chk},
          '검증_turn_stats': ts_cmp}
    res = {'made': hist['made'], 'prereg': 'chart/db/turnpts/prereg4.json', 'by': '담당 C(Opus)',
           'note': '기술 비교(관문 N 밖). 정의·성공 기준은 사전 등록 그대로, 모호한 곳 해석은 chart/tools/practice_c.py 머리 메모.',
           '비교 시작일': START, 'exposure_history': eh, 'tests': [ev, br, pc], '걸린초': round(time.time() - t0)}
    if a.fake:
        json.dump(res, open("/tmp/pc_fake.json", "w"), ensure_ascii=False, indent=1, default=str); print("가짜 결과 /tmp/pc_fake.json")
        return
    json.dump(hist, open(os.path.join(OUT, 'exposure_hist.json'), 'w'), ensure_ascii=False)
    json.dump(res, open(os.path.join(OUT, 'result_practice_c.json'), 'w'), ensure_ascii=False, indent=1, default=str)
    print('끝', round(time.time() - t0), '초')


if __name__ == '__main__':
    main()
