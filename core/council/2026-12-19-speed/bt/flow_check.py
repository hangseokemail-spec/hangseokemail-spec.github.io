# 가짜 신호 견줌(날짜를 통째로 밀기) · 거래대금 감지기(1년 OHLCV, 다음 장 시가 체결) · 추정 수정·공매도 요인(짧은 표본)
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flow_call as C
from flow_call import *
out = {}
# 1) 가짜 신호: 모든 테마 신호를 같은 날수만큼 밀어(서로 겹치는 모양은 유지) 같은 전략을 돌림 → 진짜가 가짜 분포의 몇 %에 있나
CASES = [('a_급락뒤반등', '테마통째', 10, 'QQQ'), ('a_급락뒤반등', '상방베타', 10, 'QQQ'), ('a_급락뒤반등', '낮은베타(거꾸로)', 10, 'QQQ'), ('a_급락뒤반등', '상방베타', 10, 'SMH'), ('c_폭뒤집힘', '테마통째', 20, 'QQQ')]
W = {p: (a, b) for p, a, b in PW}
def ex(r, b, p): a, z = W[p]; return float(((r - np.nan_to_num(b))[a:z]).mean() * 252 * 100)
g = np.random.default_rng(7)
for n, sc, H, fund in CASES:
    th = THEMES if fund == 'QQQ' else {k: THEMES[k] for k in SEMI}
    real, _, _ = sim(n, sc, H, fund, themes=th); keep = fire[n]; fk = []
    for s in g.integers(25, N - F0 - 25, 120):
        C.fire[n] = {}
        for k in THEMES:
            x = np.zeros(N, bool); x[F0:] = np.roll(keep[k][F0:], int(s)); C.fire[n][k] = x
        r, _, _ = sim(n, sc, H, fund, themes=th); fk.append({p: ex(r, RM[fund], p) for p in W})
    C.fire[n] = keep
    out[f'가짜견줌|{n}|{sc}|{H}일|재원{fund}'] = {p: dict(진짜=round(ex(real, RM[fund], p), 1), 가짜중앙=round(float(np.median([f[p] for f in fk])), 1), 가짜위10=round(float(np.percentile([f[p] for f in fk], 90)), 1), 진짜순위=round(float(np.mean([f[p] < ex(real, RM[fund], p) for f in fk])) * 100)) for p in W}
    print(f'{n}|{sc}|{H}|{fund}', {p: list(v.values()) for p, v in out[f'가짜견줌|{n}|{sc}|{H}일|재원{fund}'].items()})
# 2) 거래대금 감지기
CH = {}
for k in THEMES:
    for t in MEM[k]:
        f = f'chart/data/t/{t}.json'
        if os.path.exists(f):
            c = json.load(open(f))['chart']; CH[t] = {x: np.array(c[x], float) for x in 'ocv'} | {'t': c['t']}
ds = CH['NVDA']['t']; L = len(ds); ok = {t for t in CH if CH[t]['t'] == ds}; spy = json.load(open('chart/data/t/SPY.json'))['chart']; so = np.array(spy['o'], float)
print('OHLCV 종목', len(ok), ds[0], ds[-1])
DV = {}
for k in THEMES:
    mem = [t for t in MEM[k] if t in ok]
    if len(mem) < 2: continue
    dv = np.sum([CH[t]['c'] * CH[t]['v'] for t in mem], 0); med = np.array([np.median(dv[max(0, i-20):i]) if i >= 20 else np.nan for i in range(L)])
    r = np.nanmean([np.r_[np.nan, CH[t]['c'][1:] / CH[t]['c'][:-1] - 1] for t in mem], 0); sd = np.array([np.nanstd(r[max(1, i-40):i]) if i >= 25 else np.nan for i in range(L)])
    DV[k] = (dv / med, r, sd, mem)
def op(k, i, h):   # 다음 장 시가에 사서 h일 뒤 시가에 팜, SPY 대비
    if i + 1 + h >= L: return np.nan
    return (np.mean([CH[t]['o'][i+1+h] / CH[t]['o'][i+1] - 1 for t in DV[k][3]]) - (so[i+1+h] / so[i+1] - 1)) * 100
for lab, th in (('거래대금 1.3배↑+오름', 1.3), ('1.5배↑+오름', 1.5), ('2배↑+오름', 2.0), ('1.5배↑+내림(나감)', -1.5), ('거래대금 안 봄+같은 오름', 0)):
    for h in (3, 5, 10, 20):
        d, v, bs = [], [], []
        for k, (x, r, sd, _) in DV.items():
            cond = (x >= abs(th)) & ((r > sd) if th >= 0 else (r < -sd)); f = once(np.r_[np.nan_to_num(cond).astype(bool), np.zeros(N - L, bool)])[:L]
            b = np.nanmean([op(k, i, h) for i in range(25, L)])
            for i in np.where(f)[0]:
                y = op(k, i, h) - b
                if not np.isnan(y): d.append(i); v.append(y)
        if len(v) >= 10:
            lo, hi = boot(d, v); out[f'거래대금|{lab}|h{h}'] = [len(v), round(float(np.mean(v)), 2), round(float(lo), 2), round(float(hi), 2), round(float(np.mean(np.array(v) > 0)) * 100)]
            print(lab, h, out[f'거래대금|{lab}|h{h}'])
# 3) 추정 수정(90·60·30일 전 값만 있음) → 같은 테마 안 순위와 그 뒤 20일 상대수익
E = json.load(open('core/data/yf_est.json'))['data']; e0 = IDX[dt.date(2026, 12, 11)]
from itertools import product
for (a, b, back), h in product((('90daysAgo', '60daysAgo', 41), ('60daysAgo', '30daysAgo', 21), ('30daysAgo', '7daysAgo', 5)), (5, 10, 20)):
    i = e0 - back; hi, lo, ic = [], [], []
    for k in THEMES:
        z = []
        for t in MEM[k]:
            q = (E.get(t) or {}).get('eps_trend', {}).get('+1y') or {}
            if q.get(a) and q.get(b) and q[a] > 0: z.append((q[b] / q[a] - 1, (fwd(P[t], i, h) - fwd(TI[k], i, h)) * 100))
        z = [x for x in z if not np.isnan(x[1])]
        if len(z) < 4: continue
        z.sort(); hi.append(z[-1][1]); lo.append(z[0][1]); ic.append(np.corrcoef(np.arange(len(z)), np.argsort(np.argsort([x[1] for x in z])))[0, 1])
    if ic: out[f'추정수정|{b} 기준|h{h}'] = dict(테마=len(ic), 상하차=round(float(np.mean(hi) - np.mean(lo)), 2), 순위상관=round(float(np.mean(ic)), 3)); print('추정', b, DATES[i], h, out[f'추정수정|{b} 기준|h{h}'])
S = json.load(open('core/series/us_short.json'))['data']; ks = sorted(S); r = []
for j in range(5, len(ks)):
    i = IDX.get(dt.date.fromisoformat(ks[j]))
    if i is None or i + 4 >= N: continue
    for k in THEMES:
        z = [(S[ks[j]]['top'][t] - np.mean([S[x]['top'].get(t, np.nan) for x in ks[j-5:j]]), fwd(P[t], i, 3) - fwd(TI[k], i, 3)) for t in MEM[k] if t in S[ks[j]]['top']]
        z = [x for x in z if not np.isnan(x[0]) and not np.isnan(x[1])]
        if len(z) >= 4: r.append(np.corrcoef(np.argsort(np.argsort([x[0] for x in z])), np.argsort(np.argsort([x[1] for x in z])))[0, 1])
out['공매도변화|3일'] = dict(칸=len(r), 순위상관=round(float(np.mean(r)), 3)) if r else None; print('공매도', out['공매도변화|3일'])
json.dump(out, open(os.path.join(os.path.dirname(__file__), 'flow_check.json'), 'w'), ensure_ascii=False, indent=0)
