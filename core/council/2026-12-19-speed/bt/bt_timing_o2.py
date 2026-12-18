# 오퍼스② 검증판 — 원본 bt_timing.py 복사·수정(원본은 그대로)
# 고친 것: (1) 체결 지연(lag: 신호일 종가를 보고 다음 날 종가에 산다) 선택, 확인 규칙도 확인 다음 날 체결
# (2) 벤치마크 QQQ/SMH 선택 (3) 날짜 묶음(같은 날·같은 신호 평균) + 날짜 단위 부트스트랩
# (4) 확인 규칙 분해: 확인 통과(산 경우)에서 늦게 산 값 vs 통과 못한 경우 피한 값
import json, os, sys, datetime as dt, collections
import numpy as np
HUB = '.'
PX = f'{HUB}/stock/data/px'
uni = json.load(open(f'{HUB}/stock/data/universe.json'))['items']
US = [u['k'] for u in uni if u.get('m') == 'US' and u.get('t') == 'stock']
ETF = ['SPY', 'QQQ', 'SMH', 'HYG', 'TLT']
def load(t):
    f = f'{PX}/{t}.json'
    if not os.path.exists(f): return None
    d = json.load(open(f)); s = str(d['d0'])
    d0 = dt.date(int(s[:4]), int(s[4:6]), int(s[6:])); ds = [d0]
    for x in d['dd']: ds.append(ds[-1] + dt.timedelta(days=x))
    return dict(zip(ds, d['c']))
START = dt.date(2020, 9, 1)
spy = load('SPY'); dates = sorted(d for d in spy if d >= START)
idx = {d: i for i, d in enumerate(dates)}; N = len(dates)
def arr(t):
    m = load(t)
    if not m: return None
    a = np.full(N, np.nan)
    for d, v in m.items():
        i = idx.get(d)
        if i is not None: a[i] = v
    for i in range(1, N):
        if np.isnan(a[i]) and not np.isnan(a[i-1]): a[i] = a[i-1]
    return a
M = {t: arr(t) for t in ETF}
P = {t: a for t in US if (a := arr(t)) is not None and np.sum(~np.isnan(a)) > 400}
def sma(a, n):
    s = np.convolve(np.nan_to_num(a), np.ones(n)/n, 'full')[:N]
    bad = np.convolve(np.isnan(a).astype(float), np.ones(n), 'full')[:N] > 0
    s[bad] = np.nan; s[:n-1] = np.nan; return s
spyc = M['SPY']; spy200 = sma(spyc, 200)
ret = np.diff(np.log(spyc), prepend=np.nan)
rv20 = np.array([np.nanstd(ret[max(0,i-19):i+1])*np.sqrt(252)*100 if i >= 20 else np.nan for i in range(N)])
spy20 = np.array([spyc[i]/spyc[i-20]-1 if i >= 20 else np.nan for i in range(N)])
S50 = {t: sma(a, 50) for t, a in P.items()}; S200 = {t: sma(a, 200) for t, a in P.items()}
above = np.zeros(N); cnt = np.zeros(N)
for t, a in P.items():
    ok = ~np.isnan(S50[t]) & ~np.isnan(a); above[ok] += (a[ok] > S50[t][ok]); cnt[ok] += 1
breadth = np.where(cnt > 0, above/np.maximum(cnt, 1)*100, np.nan)
def fear(i): return rv20[i] > 25 or spy20[i] < -0.03 or breadth[i] < 40
FIRST = idx[min(d for d in dates if d >= dt.date(2021, 12, 17))]
def signals(a, t):
    out = []; s200 = S200[t]
    for i in range(max(FIRST, 61), N-1):
        if np.isnan(a[i]) or np.isnan(a[i-1]) or np.isnan(s200[i]): continue
        r1 = a[i]/a[i-1]-1; r2 = a[i]/a[i-2]-1; hi60 = np.nanmax(a[i-60:i]); k = None
        if a[i] < s200[i] and (r1 >= 0.05 or r2 >= 0.08): k = 'A'
        elif a[i] >= s200[i] and a[i] >= hi60*0.95 and a[i] < hi60 and (a[i]/a[i-5]-1) >= 0.06: k = 'B'
        if k: out.append((i, k))
    res, last = [], -99
    for i, k in out:
        if i - last >= 10: res.append((i, k)); last = i
    return res
SIG = [(t, i, k) for t, a in P.items() for i, k in signals(a, t)]
RULES = ['바로', '5일분할', '반+확인', '이틀확인', '눌림-5%']
def sim(a, i, rule, h, B, lag):
    """신호일 i 종가 기준. 결정은 종가를 본 뒤, 체결은 lag일 뒤 종가. 사지 않은 돈은 B. 반환: (가치, 확인통과여부)"""
    j = i + h
    if j >= N or np.isnan(a[j]): return None, None
    b = lambda k: B[k]/B[i]
    buy = lambda k: b(k) * a[j]/a[k] if k <= j else b(j)
    conf = (i+2 <= N-1) and a[i+1] >= a[i] and a[i+2] >= a[i]
    if rule == '바로': return buy(i+lag), True
    if rule == '5일분할': return 0.5*buy(i+lag) + 0.5*buy(i+5+lag if i+5+lag <= j else j), True
    if rule == '이틀확인':
        if i+2+lag > j: return b(j), conf
        return (buy(i+2+lag) if conf else b(j)), conf
    if rule == '반+확인':
        if i+2+lag > j: return 0.5*buy(i+lag)+0.5*b(j), conf
        return 0.5*buy(i+lag) + 0.5*(buy(i+2+lag) if conf else b(j)), conf
    if rule == '눌림-5%':
        for k in range(i+1, min(i+21, j+1)):
            if a[k] <= a[i]*0.95: return buy(min(k+lag, j)), True
        return b(j), False
def table(B, lag, hs=(5,10,20,40)):
    rows = []
    for t, i, k in SIG:
        a = P[t]; rec = {'t': t, 'i': i, 'd': dates[i], 'k': k, 'fear': fear(i), 'vol': rv20[i] > 25}
        for h in hs:
            if i+h >= N: continue
            bj = B[i+h]/B[i]
            for r in RULES:
                v, c = sim(a, i, r, h, B, lag)
                if v is not None: rec[(r, h)] = (v - bj)*100
            rec[('conf',)] = sim(a, i, '이틀확인', 5, B, lag)[1]
        rows.append(rec)
    return rows
def st(v):
    v = np.array(v, float)
    if len(v) == 0: return None
    return dict(평균=round(v.mean(), 2), 중앙=round(float(np.median(v)), 2), 하위10=round(float(np.percentile(v, 10)), 1), n=len(v))
def bydate(sel, key):
    g = collections.defaultdict(list)
    for x in sel:
        if key in x: g[x['d']].append(x[key])
    return {d: np.mean(v) for d, v in g.items()}
rng = np.random.default_rng(7)
def boot_diff(sel, k1, k2, B=2000):
    g1, g2 = bydate(sel, k1), bydate(sel, k2)
    ds = [d for d in g1 if d in g2]
    if len(ds) < 8: return None
    dif = np.array([g1[d]-g2[d] for d in ds])
    bs = [dif[rng.integers(0, len(dif), len(dif))].mean() for _ in range(B)]
    return dict(차이평균=round(dif.mean(), 2), CI90=[round(float(np.percentile(bs, 5)), 2), round(float(np.percentile(bs, 95)), 2)], 날짜수=len(ds), 차이양수날비율=round(float((dif > 0).mean()*100), 0))
last = dates[-1]
W = {'5년': dt.date(2021,12,17), '뒤2년': dt.date(2024,12,18), '1년': last-dt.timedelta(days=365), '6개월': last-dt.timedelta(days=183), '3개월': last-dt.timedelta(days=92)}
OUT = {'자료': f'{dates[0]}~{last}, 종목 {len(P)}, 신호 {len(SIG)}'}
if __name__ == '__main__':
    import time; T0 = time.time()
    res = {}
    for bname in ('QQQ', 'SMH'):
        for lag in (0, 1):
            rows = table(M[bname], lag)
            key = f'{bname}_lag{lag}'; res[key] = {}
            for wn, w0 in W.items():
                for k in 'AB':
                    sel = [x for x in rows if x['k'] == k and x['d'] >= w0]
                    for h in ((5,10,20) if wn == '3개월' else (20,40)):
                        ent = {}
                        for r in RULES:
                            ent[r] = st([x[(r,h)] for x in sel if (r,h) in x])
                            ent[r+'_날짜묶음'] = st(list(bydate(sel, (r,h)).values()))
                        ent['바로-반확인(날짜부트)'] = boot_diff(sel, ('바로',h), ('반+확인',h))
                        ent['바로-이틀확인(날짜부트)'] = boot_diff(sel, ('바로',h), ('이틀확인',h))
                        res[key][f'{wn} {k} h{h}'] = ent
            if bname == 'QQQ' and lag == 0: ROWS0 = rows
            if bname == 'QQQ' and lag == 1: ROWS1 = rows
            if bname == 'SMH' and lag == 1: ROWSS1 = rows
    OUT['기간표'] = res
    # 분해: 확인 통과/미통과(QQQ, lag0·lag1, 5년·1년·6개월, h20·40)
    dec = []
    for nm, rows in (('lag0', ROWS0), ('lag1', ROWS1)):
        for wn in ('5년', '1년', '6개월'):
            for k in 'AB':
                for h in (20, 40):
                    sel = [x for x in rows if x['k'] == k and x['d'] >= W[wn] and ('바로',h) in x]
                    yes = [x for x in sel if x[('conf',)]]; no = [x for x in sel if not x[('conf',)]]
                    dec.append(f"{nm} {wn} {k} h{h}: 확인통과 {len(yes)/max(len(sel),1)*100:.0f}% — 통과군 바로 {np.mean([x[('바로',h)] for x in yes]):+.2f} vs 확인뒤 {np.mean([x[('이틀확인',h)] for x in yes]):+.2f}(늦은 값) | 미통과군 바로 {np.mean([x[('바로',h)] for x in no]):+.2f}(피한 값) n{len(sel)}")
    OUT['확인분해'] = dec
    # 연도별(QQQ, lag0·lag1, h20·40, 날짜묶음 차이)
    yr = []
    for nm, rows in (('lag0', ROWS0), ('lag1', ROWS1)):
        for k in 'AB':
            for y in range(2022, 2027):
                for h in (20, 40):
                    sel = [x for x in rows if x['k'] == k and x['d'].year == y]
                    bd = boot_diff(sel, ('바로',h), ('반+확인',h)); bd2 = boot_diff(sel, ('바로',h), ('이틀확인',h))
                    m = lambda r: np.mean([x[(r,h)] for x in sel if (r,h) in x])
                    yr.append(f"{nm} {k} {y} h{h} n{len(sel)}: 바로 {m('바로'):+.2f} 반+확인 {m('반+확인'):+.2f} 이틀확인 {m('이틀확인'):+.2f} | 바로−반확인(날짜) {bd['차이평균'] if bd else None} CI90 {bd['CI90'] if bd else None} | 바로−이틀 {bd2['차이평균'] if bd2 else None} CI90 {bd2['CI90'] if bd2 else None}")
    OUT['연도별'] = yr
    # 국면(두려운 장) × 신호, 5년, lag1, QQQ와 SMH, h20·40, 날짜묶음
    rg = []
    for nm, rows in (('QQQ lag1', ROWS1), ('SMH lag1', ROWSS1), ('QQQ lag0', ROWS0)):
        for k in 'AB':
            for cond, f in (('두려운 장', lambda x: x['fear']), ('평온 장', lambda x: not x['fear']), ('변동성>25', lambda x: x['vol'])):
                for wn in ('5년', '1년'):
                    sel = [x for x in rows if x['k'] == k and x['d'] >= W[wn] and f(x)]
                    for h in (20, 40):
                        g = {r: bydate(sel, (r,h)) for r in ('바로','반+확인','이틀확인')}
                        bd = boot_diff(sel, ('바로',h), ('반+확인',h))
                        rg.append(f"{nm} {k} {cond} {wn} h{h} 날짜{len(g['바로'])}: 바로 {np.mean(list(g['바로'].values())):+.2f} 반+확인 {np.mean(list(g['반+확인'].values())):+.2f} 이틀 {np.mean(list(g['이틀확인'].values())):+.2f} | 바로−반확인 {bd['차이평균'] if bd else None} CI90 {bd['CI90'] if bd else None}")
    OUT['국면'] = rg
    # 최근 3개월 수익 곡선(h=1..20, QQQ·SMH, lag0·1, A·B)
    cur = []
    for bname in ('QQQ', 'SMH'):
        B = M[bname]
        for lag in (0, 1):
            for k in 'AB':
                sig = [(t, i) for t, i, kk in SIG if kk == k and dates[i] >= W['3개월']]
                line = []
                for h in range(1, 31):
                    v = [((B[i+lag]/B[i])*P[t][i+h]/P[t][i+lag] - B[i+h]/B[i])*100 for t, i in sig if i+h < N and i+lag <= i+h]
                    g = collections.defaultdict(list)
                    for (t, i), val in zip([s for s in sig if s[1]+h < N], v): g[i].append(val)
                    dm = np.mean([np.mean(z) for z in g.values()]) if g else np.nan
                    line.append((h, round(float(np.mean(v)), 2) if v else None, round(float(dm), 2), len(v)))
                cur.append({'벤치': bname, 'lag': lag, '신호': k, '곡선(h,평균,날짜묶음평균,n)': line})
    OUT['최근3개월곡선'] = cur
    # 최근 3개월 신호의 날짜별 분포(월별 개수)
    OUT['최근신호월별'] = dict(collections.Counter(f"{k}:{dates[i].strftime('%Y-%m')}" for t, i, k in SIG if dates[i] >= W['6개월']))
    json.dump(OUT, open('core/council/2026-12-19-speed/bt/bt_timing_o2.json', 'w'), ensure_ascii=False, indent=1, default=str)
    print('끝', round(time.time()-T0), '초', file=sys.stderr)
