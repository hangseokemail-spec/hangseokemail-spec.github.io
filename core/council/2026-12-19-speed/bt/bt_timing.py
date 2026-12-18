# 진입 시점 백테스트 — '바로 사기 vs 확인 뒤 사기' (석스님 12/19 요청)
# 자료: 허브 stock/data/px (분할 반영 종가, 1985~), 미국 종목·ETF. 거래량 없는 종가 기준.
# 사지 않은 돈은 QQQ에 있다고 보고, 결과는 모두 'QQQ 그대로 둔 것 대비 초과수익'.
import json, os, sys, datetime as dt, collections
import numpy as np

HUB = '.'
PX = f'{HUB}/stock/data/px'
uni = json.load(open(f'{HUB}/stock/data/universe.json'))['items']
US = [u['k'] for u in uni if u.get('m') == 'US' and u.get('t') == 'stock']
ETF = ['SPY', 'QQQ', 'SMH', 'HYG', 'TLT', 'RSP', 'IWM']

def load(t):
    f = f'{PX}/{t}.json'
    if not os.path.exists(f): return None
    d = json.load(open(f)); s = str(d['d0'])
    d0 = dt.date(int(s[:4]), int(s[4:6]), int(s[6:]))
    ds = [d0]
    for x in d['dd']: ds.append(ds[-1] + dt.timedelta(days=x))
    return dict(zip(ds, d['c']))

START = dt.date(2020, 9, 1)   # 200일선 계산 여유
spy = load('SPY'); dates = sorted(d for d in spy if d >= START)
idx = {d: i for i, d in enumerate(dates)}
N = len(dates)
def arr(t):
    m = load(t)
    if not m: return None
    a = np.full(N, np.nan)
    for d, v in m.items():
        i = idx.get(d)
        if i is not None: a[i] = v
    # 앞으로 채우기(거래 정지·빈 날)
    for i in range(1, N):
        if np.isnan(a[i]) and not np.isnan(a[i-1]): a[i] = a[i-1]
    return a

M = {t: arr(t) for t in ETF}
P = {}
for t in US:
    a = arr(t)
    if a is not None and np.sum(~np.isnan(a)) > 400: P[t] = a
print('종목', len(P), '날짜', dates[0], '~', dates[-1], file=sys.stderr)

def sma(a, n):
    out = np.full(N, np.nan); c = np.nancumsum(a)
    for i in range(n-1, N):
        w = a[i-n+1:i+1]
        if not np.isnan(w).any(): out[i] = w.mean()
    return out

# 시장 국면(장 분위기·매크로) — 종가로 만들 수 있는 것만
spyc, qqq = M['SPY'], M['QQQ']
spy200 = sma(spyc, 200)
ret = np.diff(np.log(spyc), prepend=np.nan)
rv20 = np.array([np.nanstd(ret[max(0,i-19):i+1]) * np.sqrt(252) * 100 if i >= 20 else np.nan for i in range(N)])  # VIX 대용
spy20 = np.array([spyc[i]/spyc[i-20]-1 if i >= 20 else np.nan for i in range(N)])
cred = M['HYG'] / M['TLT']   # 위험 선호(신용) — 오르면 위험 선호
cred20 = np.array([cred[i]/cred[i-20]-1 if i >= 20 else np.nan for i in range(N)])
tlt20 = np.array([M['TLT'][i]/M['TLT'][i-20]-1 if i >= 20 else np.nan for i in range(N)])  # 내리면 금리 상승
# 시장 폭: 유니버스 중 50일선 위 비율
above = np.zeros(N); cnt = np.zeros(N)
S50 = {t: sma(a, 50) for t, a in P.items()}
S200 = {t: sma(a, 200) for t, a in P.items()}
for t, a in P.items():
    ok = ~np.isnan(S50[t]) & ~np.isnan(a)
    above[ok] += (a[ok] > S50[t][ok]); cnt[ok] += 1
breadth = np.where(cnt > 0, above / np.maximum(cnt, 1) * 100, np.nan)

def regime(i):
    r = {}
    r['추세'] = 'SPY 200일선 위' if spyc[i] > spy200[i] else 'SPY 200일선 아래'
    v = rv20[i]; r['변동성'] = '낮음(<15)' if v < 15 else ('보통(15~25)' if v < 25 else '높음(>25)')
    b = breadth[i]; r['시장폭'] = '좁음(<40%)' if b < 40 else ('보통(40~60%)' if b < 60 else '넓음(>60%)')
    r['신용'] = '위험선호↑' if cred20[i] > 0 else '위험선호↓'
    r['금리'] = '금리 오름(TLT↓)' if tlt20[i] < -0.01 else ('금리 내림(TLT↑)' if tlt20[i] > 0.01 else '금리 보합')
    r['시장 20일'] = '시장 상승 중(>+3%)' if spy20[i] > 0.03 else ('시장 하락 중(<−3%)' if spy20[i] < -0.03 else '시장 옆걸음')
    return r

H = (5, 20, 40, 60)
FIRST = idx[min(d for d in dates if d >= dt.date(2021, 12, 17))]

def sim(a, i, rule, h):
    """i일 종가가 신호일. h일 뒤 가치(1에서 출발). 사지 않은 돈은 QQQ."""
    j = i + h
    if j >= N or np.isnan(a[j]): return None
    q = lambda k: qqq[j] / qqq[k]
    s = lambda k: a[j] / a[k]
    if rule == '바로 사기': return s(i)
    if rule == '나눠 사기(반은 지금·반은 5일 뒤)':
        k = min(i+5, j); return 0.5*s(i) + 0.5*(qqq[k]/qqq[i]) * s(k)
    if rule == '이틀 확인 뒤':  # 다음 이틀 종가가 모두 신호일 종가 위면 t+2에 산다
        if i+2 > j: return q(i)
        if a[i+1] >= a[i] and a[i+2] >= a[i]: return (qqq[i+2]/qqq[i]) * s(i+2)
        return q(i)
    if rule == '저항 돌파 확인 뒤':  # 신호일 전 60일 최고 종가를 20일 안에 넘으면 그날 산다
        lvl = np.nanmax(a[max(0,i-60):i])
        for k in range(i+1, min(i+21, j+1)):
            if a[k] > lvl: return (qqq[k]/qqq[i]) * s(k)
        return q(i)
    if rule == '눌림 기다리기(−5%)':
        for k in range(i+1, min(i+21, j+1)):
            if a[k] <= a[i]*0.95: return (qqq[k]/qqq[i]) * s(k)
        return q(i)
    if rule == '반은 지금·반은 확인 뒤':
        half = 0.5*s(i)
        if i+2 <= j and a[i+1] >= a[i] and a[i+2] >= a[i]: return half + 0.5*(qqq[i+2]/qqq[i])*s(i+2)
        return half + 0.5*q(i)
    raise ValueError(rule)

RULES = ['바로 사기', '나눠 사기(반은 지금·반은 5일 뒤)', '반은 지금·반은 확인 뒤', '이틀 확인 뒤', '저항 돌파 확인 뒤', '눌림 기다리기(−5%)']

# 신호: 우리가 '기다리자'고 했던 모양
def signals(a, t):
    out = []
    s200, s50 = S200[t], S50[t]
    for i in range(max(FIRST, 61), N-1):
        if np.isnan(a[i]) or np.isnan(a[i-1]) or np.isnan(s200[i]): continue
        r1 = a[i]/a[i-1]-1; r2 = a[i]/a[i-2]-1
        hi60 = np.nanmax(a[i-60:i])
        kind = None
        if a[i] < s200[i] and (r1 >= 0.05 or r2 >= 0.08): kind = 'A 하락추세 속 급반등(AMD·MRVL형)'
        elif a[i] >= s200[i] and a[i] >= hi60*0.95 and a[i] < hi60 and (a[i]/a[i-5]-1) >= 0.06: kind = 'B 상승추세·저항 바로 아래(PLTR형)'
        if kind: out.append((i, kind))
    # 같은 종목 10일 안 겹친 신호는 첫 것만
    res, last = [], -99
    for i, k in out:
        if i - last >= 10: res.append((i, k)); last = i
    return res

rows = []
for t, a in P.items():
    for i, kind in signals(a, t):
        rg = regime(i)
        rec = {'t': t, 'd': dates[i].isoformat(), 'kind': kind, **rg}
        for h in H:
            qv = qqq[i+h]/qqq[i] if i+h < N else None
            for r in RULES:
                v = sim(a, i, r, h)
                rec[(r, h)] = None if (v is None or qv is None) else (v - qv) * 100  # QQQ 대비 %p
        # 속도: +10% 닿는 날 수(60일 안)
        sp = None
        for k in range(i+1, min(i+61, N)):
            if a[k] >= a[i]*1.10: sp = k - i; break
        rec['days_to_10'] = sp
        rows.append(rec)

def summarize(sel, h, label):
    out = {'구간': label, '신호 수': len(sel)}
    for r in RULES:
        v = np.array([x[(r, h)] for x in sel if x[(r, h)] is not None])
        if len(v) == 0: continue
        out[r] = dict(평균=round(float(v.mean()), 2), 중앙=round(float(np.median(v)), 2), 이긴비율=round(float((v > 0).mean())*100, 1), 하위10=round(float(np.percentile(v, 10)), 2), n=len(v))
    return out

last = dates[-1]
W = {'5년': dt.date(2021, 12, 17), '1년': last - dt.timedelta(days=365), '6개월': last - dt.timedelta(days=183), '3개월': last - dt.timedelta(days=92)}
report = {'자료': f'stock/data/px 종가 {dates[0]}~{last}, 미국 종목 {len(P)}개, 사지 않은 돈은 QQQ, 값은 QQQ 대비 %p', '결과': []}
for wname, w0 in W.items():
    sel_all = [x for x in rows if dt.date.fromisoformat(x['d']) >= w0]
    for kind in sorted(set(x['kind'] for x in rows)):
        sel = [x for x in sel_all if x['kind'] == kind]
        for h in (20, 40, 60) if wname != '3개월' else (5, 20):
            report['결과'].append({'기간': wname, '신호': kind, '보유일': h, **summarize(sel, h, wname)})
# 국면별(5년, 40일)
reg = []
for kind in sorted(set(x['kind'] for x in rows)):
    for key in ('추세', '변동성', '시장폭', '신용', '금리', '시장 20일'):
        for val in sorted(set(x[key] for x in rows)):
            sel = [x for x in rows if x['kind'] == kind and x[key] == val]
            if len(sel) >= 15:
                for h in (20, 40):
                    reg.append({'신호': kind, '국면': key, '값': val, '보유일': h, **summarize(sel, h, '5년')})
report['국면별'] = reg
# 속도: 연도별 +10%까지 걸린 날(중앙값)과 닿은 비율
spd = []
for kind in sorted(set(x['kind'] for x in rows)):
    for y in range(2022, 2027):
        sel = [x for x in rows if x['kind'] == kind and x['d'].startswith(str(y))]
        if not sel: continue
        hit = [x['days_to_10'] for x in sel if x['days_to_10'] is not None]
        spd.append({'신호': kind, '해': y, '신호 수': len(sel), '+10% 닿은 비율': round(len(hit)/len(sel)*100, 1), '닿는 데 걸린 날 중앙': (int(np.median(hit)) if hit else None)})
    for wname in ('1년', '3개월'):
        sel = [x for x in rows if x['kind'] == kind and dt.date.fromisoformat(x['d']) >= W[wname]]
        hit = [x['days_to_10'] for x in sel if x['days_to_10'] is not None]
        if sel: spd.append({'신호': kind, '해': '최근 ' + wname, '신호 수': len(sel), '+10% 닿은 비율': round(len(hit)/len(sel)*100, 1), '닿는 데 걸린 날 중앙': (int(np.median(hit)) if hit else None)})
report['속도'] = spd
# 지금 국면(마지막 날)
report['지금 국면'] = {'날짜': last.isoformat(), **regime(N-1), 'SPY 실현변동성20': round(float(rv20[-1]), 1), '시장폭(50일선 위 %)': round(float(breadth[-1]), 1), 'SPY 20일': round(float(spy20[-1])*100, 1), 'HYG/TLT 20일': round(float(cred20[-1])*100, 2), 'TLT 20일': round(float(tlt20[-1])*100, 2)}
json.dump(report, open('core/council/2026-12-19-speed/bt/bt_timing.json', 'w'), ensure_ascii=False, indent=1, default=str)
print('신호', len(rows), file=sys.stderr)

# 국면 맞춤 규칙(사후 설계라 과적합 위험 — 앞 3년으로 정하고 뒤 2년으로 시험)
def adaptive(x, h):
    fear = (x['변동성'] == '높음(>25)') or (x['시장 20일'] == '시장 하락 중(<−3%)') or (x['시장폭'] == '좁음(<40%)')
    if x['kind'].startswith('A'):
        r = '바로 사기' if fear else '반은 지금·반은 확인 뒤'
    else:
        r = '이틀 확인 뒤' if x['변동성'] == '높음(>25)' else '바로 사기'
    return x[(r, h)]
ad = []
for nm, a0, a1 in (('앞 3년(2021-12~2024-12, 규칙 만든 구간)', dt.date(2021,12,17), dt.date(2024,12,17)), ('뒤 2년(2024-12~, 시험 구간)', dt.date(2024,12,18), last), ('최근 1년', W['1년'], last), ('최근 6개월', W['6개월'], last), ('최근 3개월', W['3개월'], last)):
    for kind in sorted(set(x['kind'] for x in rows)):
        sel = [x for x in rows if x['kind'] == kind and a0 <= dt.date.fromisoformat(x['d']) <= a1]
        for h in (5, 20, 40, 60):
            v = np.array([adaptive(x, h) for x in sel if adaptive(x, h) is not None])
            now = np.array([x[('바로 사기', h)] for x in sel if x[('바로 사기', h)] is not None])
            hc = np.array([x[('반은 지금·반은 확인 뒤', h)] for x in sel if x[('반은 지금·반은 확인 뒤', h)] is not None])
            c2 = np.array([x[('이틀 확인 뒤', h)] for x in sel if x[('이틀 확인 뒤', h)] is not None])
            if len(v) < 10: continue
            f = lambda z: f"{z.mean():+.2f}/하위10 {np.percentile(z,10):+.1f}"
            ad.append(f"{nm} {kind[:1]} h{h} n{len(v)}: 국면맞춤 {f(v)} | 바로 {f(now)} | 반+확인 {f(hc)} | 이틀확인 {f(c2)}")
report['국면맞춤'] = ad
json.dump(report, open('core/council/2026-12-19-speed/bt/bt_timing.json', 'w'), ensure_ascii=False, indent=1, default=str)
print('\n'.join(ad))

# 빨리 들어가고 빨리 나오기: 바로 사서 +X% 닿으면 절반 이익 실현(그 돈은 QQQ로), 나머지는 h까지
def quick(a, i, h, tp):
    j = i + h
    if j >= N: return None
    for k in range(i+1, j+1):
        if a[k] >= a[i]*(1+tp):
            return 0.5*(a[k]/a[i])*(qqq[j]/qqq[k]) + 0.5*(a[j]/a[i])
    return a[j]/a[i]
qk = []
for nm, a0 in (('5년', W['5년']), ('뒤 2년', dt.date(2024,12,18)), ('최근 1년', W['1년']), ('최근 6개월', W['6개월']), ('최근 3개월', W['3개월'])):
    for kind in ('A', 'B'):
        for h in (20, 40):
            for tp in (0.08, 0.12):
                vals, base = [], []
                for t, a in P.items():
                    pass
                sel = [x for x in rows if x['kind'].startswith(kind) and dt.date.fromisoformat(x['d']) >= a0]
                for x in sel:
                    i = idx[dt.date.fromisoformat(x['d'])]; a = P[x['t']]
                    v = quick(a, i, h, tp)
                    if v is None: continue
                    vals.append((v - qqq[i+h]/qqq[i])*100); base.append(x[('바로 사기', h)])
                if len(vals) >= 10:
                    vals, base = np.array(vals), np.array(base)
                    qk.append(f"{nm} {kind} h{h} +{int(tp*100)}%에서 절반 익절: {vals.mean():+.2f}/하위10 {np.percentile(vals,10):+.1f} | 그냥 보유 {base.mean():+.2f}/하위10 {np.percentile(base,10):+.1f} (n{len(vals)})")
report['빨리나오기'] = qk
json.dump(report, open('core/council/2026-12-19-speed/bt/bt_timing.json', 'w'), ensure_ascii=False, indent=1, default=str)
print('\n'.join(qk))
