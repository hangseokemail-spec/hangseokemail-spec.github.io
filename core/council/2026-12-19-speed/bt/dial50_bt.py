# 다이얼 30·40·50 + 출구 몫 '현금 대신 갈아탈 곳' + 국면(대세 하락·금융위기) 단기채 문 시험 (12/19 B 실행기(즉시), 석스님 19:18 답).
import warnings; warnings.filterwarnings('ignore')
# 원칙: chair_etf_mix*.py와 같음 — 신호는 그날 종가, 체결은 다음 장 종가(무게는 이틀 뒤 수익에 붙음), 바꾼 양 × 0.05%. 고르기 2021~24, 검증 2025~26.
# 자료: stock/data/px(허브, 원천 호출 0). 2008·2020을 보려고 2006년부터 돈다(flow_lib은 2019부터라 따로 짬).
import json, os, datetime as dt, itertools
import numpy as np
os.chdir('/home/user/hangseokemail-spec.github.io')
COST = .0005
def load(t):
    d = json.load(open(f'stock/data/px/{t}.json')); s = str(d['d0']); x = dt.date(int(s[:4]), int(s[4:6]), int(s[6:])); ds = [x]
    for k in d['dd']: ds.append(ds[-1] + dt.timedelta(days=k))
    return dict(zip(ds, d['c']))
START = dt.date(2006, 1, 3)
_spy = load('SPY'); DATES = sorted(d for d in _spy if d >= START); IDX = {d: i for i, d in enumerate(DATES)}; N = len(DATES)
def arr(t):
    m = load(t); a = np.full(N, np.nan)
    for d, v in m.items():
        i = IDX.get(d)
        if i is not None and v: a[i] = v
    for i in range(1, N):
        if np.isnan(a[i]) and not np.isnan(a[i-1]): a[i] = a[i-1]
    return a
def rets(a): r = np.full(N, np.nan); r[1:] = a[1:] / a[:-1] - 1; return np.nan_to_num(r)
def sma(a, n):
    o = np.full(N, np.nan); c = np.cumsum(np.r_[0, np.nan_to_num(a)]); o[n-1:] = (c[n:] - c[:-n]) / n
    first = np.argmax(~np.isnan(a)); o[:first + n - 1] = np.nan; return o
def rmax(a, n): return np.array([np.nanmax(a[max(0, i-n+1):i+1]) if not np.all(np.isnan(a[max(0, i-n+1):i+1])) else np.nan for i in range(N)])
def mom(a, n): o = np.full(N, np.nan); o[n:] = a[n:] / a[:-n] - 1; return o
def trig(a, cut=-.03, hw=20):
    m = mom(a, 10); h = rmax(a, hw); w = np.zeros(N); on = True
    for i in range(1, N):
        if np.isnan(a[i]): w[i] = 0; continue
        if on and m[i] <= cut: on = False
        elif not on and a[i] >= h[i-1]: on = True
        w[i] = 1 if on else 0
    return w
T = 'SPY QQQ SMH XLP XLU XLV SHY BIL HYG IEF IDX_VIX XLK XLE XLF XLI XLB XLY XLRE XLC IGV CIBR ITA COPX GDX ICLN URA ARKK BOTZ GLD TLT IWM'.split()
A = {t: arr(t) for t in T}; R = {t: rets(A[t]) for t in T}
SECT = 'XLK XLE XLF XLI XLB XLY XLP XLU XLV XLRE XLC'.split()
ROT = [e for e in 'IGV CIBR XLV XLF XLE XLU XLP XLY XLI XLB XLC XLRE ITA COPX GDX ICLN URA ARKK BOTZ'.split()]   # res_rotate.py의 테마 ETF에서 SMH 뺌(반도체를 반도체로 갈아타지 않게)
# --- 갈아탈 곳 ---
DEF = (R['XLP'] + R['XLU'] + R['XLV']) / 3; DEFI = np.cumprod(1 + DEF)
TW = {e: trig(A[e]) for e in ROT}
RS60 = {e: mom(A[e], 60) - mom(A['SPY'], 60) for e in ROT}
def rot_ret(step=5):
    # 매 step일마다(그리고 든 ETF가 출구에 걸리면 바로) '자기 출구 안 걸림(20일 고점 돌파 뒤 들고 있는 상태)' ETF 중 60일 상대강도 상위 2. 없으면 0(현금).
    r = np.zeros(N); held = []; nxt = None; to = np.zeros(N); cnt = 0
    for i in range(N):
        if held: r[i] = np.mean([R[e][i] for e in held])          # 어제까지 정한 것을 오늘 수익에(체결 하루 늦춤은 아래 shift에서 함께)
        ok = [e for e in ROT if TW[e][i] == 1 and not np.isnan(RS60[e][i])]
        bad = [e for e in held if e not in ok]
        if cnt % step == 0 or bad:
            new = sorted(ok, key=lambda e: -RS60[e][i])[:2]
            if set(new) != set(held): to[i] = len(set(new) ^ set(held)) / 2; held = new
        cnt += 1
    return r, to
ROTR, ROTTO = rot_ret()
# rot_ret 안의 r[i]는 그날 종가 기준 held(신호) → 체결 지연을 맞추려 하루 밀어 씀
ROTR = np.r_[0, ROTR[:-1]]
SUB = {'a 방어주(XLP·XLU·XLV)': DEF, 'b 테마 상위2': ROTR, 'c 반반': .5 * DEF + .5 * ROTR, 'd 단기채 SHY': R['SHY'], 'd2 초단기 BIL': R['BIL'], '현금(0)': np.zeros(N)}
SUBTO = {'b 테마 상위2': ROTTO, 'c 반반': ROTTO / 2}
# --- 국면 ---
spy = A['SPY']; s200 = sma(spy, 200); slope = s200 - np.r_[np.full(20, np.nan), s200[:-20]]
br = np.nanmean(np.array([np.where(np.isnan(sma(A[e], 200)), np.nan, (A[e] > sma(A[e], 200)).astype(float)) for e in SECT]), 0)   # 업종 ETF 중 200일선 위 비율(시장 폭 대신 — 종목 폭은 생존 편향)
d200 = sma(DEFI, 200); vix = A['IDX_VIX']; hy = A['HYG'] / A['IEF']; hy20 = mom(hy, 20)
below = spy < s200; neg = slope < 0
BEAR = {'B1 SPY<200선·기울기 음': below & neg, 'B2 B1+업종 폭<40%': below & neg & (br < .4), 'B3 SPY<200선·폭<40%': below & (br < .4)}
def crisis(b):
    return {'C1 대세+방어주<200선+VIX≥30': b & (DEFI < d200) & (vix >= 30), 'C2 대세+방어주<200선+하이일드 20일 −3%': b & (DEFI < d200) & (hy20 <= -.03),
            'C3 대세+VIX≥30+하이일드 −3%': b & (vix >= 30) & (hy20 <= -.03)}
# --- 판 짜기 ---
WS = {'SMH': trig(A['SMH']), 'QQQ': trig(A['QQQ'])}
g200 = ~np.isnan(sma(A['SMH'], 200)) & (A['SMH'] < sma(A['SMH'], 200))
WS['SMH'] = np.where(g200, WS['SMH'] * .5, WS['SMH'])     # 200일선 아래 반 몫 문(final.md 2절)
def book(x, sub, bear=None, cri=None, cap_b=.2, cap_c=.3):
    wS, wQ = x * WS['SMH'], (1 - x) * WS['QQQ']; free = 1 - wS - wQ
    cap = np.zeros(N)
    if bear is not None: cap = np.where(bear, cap_b, cap)
    if cri is not None: cap = np.where(cri, cap_c, cap)
    bond = np.minimum(free, cap); rest = free - bond
    W = np.vstack([wS, wQ, bond, rest]); X = np.vstack([R['SMH'], R['QQQ'], R['SHY'], SUB[sub]])
    Wl = np.c_[W[:, :1], W[:, :1], W[:, :-2]]                  # 신호 → 다음 장 종가 체결 → 그다음 날 수익
    to = np.abs(np.diff(np.c_[W[:, :1], W], axis=1)).sum(0) + rest * SUBTO.get(sub, 0) * 2
    r = (Wl * X).sum(0) - to * COST
    return r, to, W
def D(s): return IDX[min(d for d in DATES if d >= dt.date.fromisoformat(s))]
PER = [('5년', D('2021-12-17'), N), ('2년', D('2024-12-17'), N), ('1년', D('2025-12-17'), N), ('고르기21~24', D('2021-01-04'), D('2025-01-01')), ('검증25~26', D('2025-01-01'), N), ('2007~26', D('2007-06-01'), N)]
def st(r, i0, i1, to=None):
    c = np.cumprod(1 + r[i0:i1]); dd = c / np.maximum.accumulate(np.r_[1, c])[1:] - 1
    def ep(x):
        n, on = 0, False
        for v in dd:
            if not on and v <= -x: n += 1; on = True
            if v >= 0: on = False
        return n
    y = len(c) / 252; o = {'CAGR': round((c[-1] ** (1 / y) - 1) * 100, 1), 'MDD': round(dd.min() * 100, 1), '−15%': ep(.15), '−20%': ep(.20)}
    if to is not None: o['바꿈'] = int((to[i0:i1] > 1e-9).sum())
    return o
def rep(r, to): return {p: st(r, a, z, to) for p, a, z in PER}
OUT = {'기준일': str(DATES[-1]), '원칙': '다음 장 종가 체결·0.05%·출구 10일 −3%/20일 최고 종가 돌파·SMH 200일선 아래 반 몫·빠진 몫 전부를 갈아탈 곳에', '1_갈아탈곳': {}, '2_국면': {}, '3_목표맞춤': {}, '그냥 들기': {}}
for x in (.3, .4, .5):
    b = x * R['SMH'] + (1 - x) * R['QQQ']; OUT['그냥 들기'][f'다이얼{int(x*100)}'] = rep(b, None)
    for s in SUB:
        r, to, _ = book(x, s); OUT['1_갈아탈곳'][f'다이얼{int(x*100)}|{s}'] = rep(r, to)
# 국면 식 고르기: 다이얼 50, 갈아탈 곳 a·b·c 각각에서 2021~24 'MDD ≥ −20% 안에서 CAGR 최대' 기준
P0, P1 = D('2021-01-04'), D('2025-01-01')
cand = []
for bn, bm in BEAR.items():
    for cn, cm in list(crisis(bm).items()) + [('없음', None)]:
        for s in ('a 방어주(XLP·XLU·XLV)', 'b 테마 상위2', 'c 반반'):
            r, to, _ = book(.5, s, bm, cm); q = st(r, P0, P1, to)
            cand.append((bn, cn, s, q))
OUT['2_국면']['고르기표(다이얼50, 2021~24)'] = [dict(대세=a, 위기=b, 갈아탈곳=c, **q) for a, b, c, q in cand]
ok = [c for c in cand if c[3]['MDD'] >= -20] or cand
best = max(ok, key=lambda c: (c[3]['CAGR'], -c[3]['바꿈']))
OUT['2_국면']['고른 식'] = {'대세': best[0], '위기': best[1], '갈아탈곳(그때)': best[2], '2021~24': best[3]}
BM = BEAR[best[0]]; CM = crisis(BM)[best[1]] if best[1] != '없음' else None
def episodes(m, a, z):
    o = []; i = a
    while i < z:
        if m[i]:
            j = i
            while j < z and m[j]: j += 1
            o.append([str(DATES[i]), str(DATES[j-1]), j - i]); i = j
        else: i += 1
    return o
for nm, a, z in (('2008', D('2007-06-01'), D('2009-12-31')), ('2020', D('2020-01-02'), D('2020-12-31')), ('2022', D('2022-01-03'), D('2022-12-30')), ('2025~26', D('2025-01-01'), N)):
    OUT['2_국면'][f'켜진 때 {nm}'] = {'대세(단기채 ≤20%)': episodes(BM, a, z), '위기(≤30%)': episodes(CM, a, z) if CM is not None else [],
                                   '다른 대세 후보': {k: sum(e[2] for e in episodes(v, a, z)) for k, v in BEAR.items()}}
# 목표 맞춤: 다이얼 × 갈아탈 곳 × (국면 문 있음/없음)
GOAL = []
for x in (.3, .4, .5):
    for s in SUB:
        for g in ('국면 문 없음', '국면 문'):
            r, to, W = book(x, s, BM if g == '국면 문' else None, CM if g == '국면 문' else None)
            rr = rep(r, to); f = rr['5년']; p = rr['고르기21~24']; v = rr['검증25~26']; h = rr['2007~26']
            meet = f['CAGR'] >= 12 and f['MDD'] >= -20 and p['MDD'] >= -20
            GOAL.append(dict(다이얼=int(x*100), 갈아탈곳=s, 문=g, 맞춤=meet, **{f'5년_{k}': w for k, w in f.items()}, 고르기_MDD=p['MDD'], 고르기_CAGR=p['CAGR'], 검증_CAGR=v['CAGR'], 검증_MDD=v['MDD'],
                             장기_CAGR=h['CAGR'], 장기_MDD=h['MDD'], 지금=dict(SMH=round(W[0, -1], 3), QQQ=round(W[1, -1], 3), 단기채=round(W[2, -1], 3), 갈아탈곳=round(W[3, -1], 3))))
OUT['3_목표맞춤']['표'] = GOAL
OUT['지금(12/18 종가)'] = {'SMH 출구': int(trig(A['SMH'])[-1]), 'SMH 200선 아래': bool(g200[-1]), 'QQQ 출구': int(WS['QQQ'][-1]), 'SPY 200선 위': bool(not below[-1]), '업종 폭': round(float(br[-1]), 2),
                       'VIX': float(vix[-1]), '하이일드/IEF 20일': round(float(hy20[-1]) * 100, 1), '대세 켜짐': bool(BM[-1]), '위기 켜짐': bool(CM[-1]) if CM is not None else False,
                       '테마 상위2 후보(자기 출구 안 걸림·60일 상대강도)': sorted([e for e in ROT if TW[e][-1] == 1], key=lambda e: -RS60[e][-1])[:2]}
json.dump(OUT, open('core/council/2026-12-19-speed/bt/dial50_result.json', 'w'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('기준일', DATES[-1], '고른 식', OUT['2_국면']['고른 식'])
for g in GOAL: print(g['다이얼'], g['갈아탈곳'], g['문'], '맞춤' if g['맞춤'] else '-', '5년', g['5년_CAGR'], g['5년_MDD'], g['5년_−15%'], g['5년_−20%'], g['5년_바꿈'], '고르기MDD', g['고르기_MDD'], '검증', g['검증_CAGR'], g['검증_MDD'], '장기', g['장기_CAGR'], g['장기_MDD'])
print(json.dumps(OUT['지금(12/18 종가)'], ensure_ascii=False, default=str))
for k in OUT['2_국면']:
    if k.startswith('켜진'): print(k, json.dumps(OUT['2_국면'][k], ensure_ascii=False, default=str)[:600])
