# 연구석 ② 실적 뒤 표류(날짜는 추정) ③ 판단 주기 ④ 즉시형 국면별 비율표
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flow_lib import *
SPY, QQQ, SMH, VIX = M['SPY'], M['QQQ'], M['SMH'], M['IDX_VIX']; OUT = {}
PER = [('고르기', F0, ISPL), ('밖', ISPL, N)] + [(n, IDX[min(x for x in DATES if x >= d)], N) for n, d in WIN]
# ── ② 허브엔 2026-08 전 실적 날짜·추정치 이력이 없다. 올해 확인된 발표일을 기준으로 분기마다 ±8거래일 창에서 '시장 뺀 움직임이 가장 큰 날'을 발표 다음 날로 추정
S = json.load(open('core/data/earnings_season.json')); rows = [dict(zip(S['cols'], r)) for r in S['rows']]; C = json.load(open('core/data/earnings_cal.json')); rows += [dict(zip(C['cols'], r)) for r in C['rows'] if r[5] is not None]
REAL = {}
for r in rows:
    if r['symbol'] in P and r.get('hour') in ('amc', 'bmo'):
        d = dt.date.fromisoformat(r['date']); i = next((IDX[x] for x in DATES if x >= d), None)
        if i is None: continue
        if r['hour'] == 'amc' and DATES[i] == d: i += 1
        if i < N: REAL.setdefault(r['symbol'], {})[i] = r
ab = {t: R[t] - RM['SPY'] for t in P}; SDV = {t: rstd(ab[t], 120) for t in P}; EST = {}
ok = tot = 0
for t, q in REAL.items():
    i0 = max(q); day = DATES[i0]; EST[t] = [i0]
    for k in range(1, 34):
        c = day - dt.timedelta(days=round(91.31 * k)); 
        if c < DATES[70]: break
        j = next(IDX[x] for x in DATES if x >= c); w = range(max(1, j - 8), min(N, j + 9)); z = [(abs(ab[t][x] / SDV[t][x]) if not np.isnan(ab[t][x] / SDV[t][x]) else -1, x) for x in w]
        m, x = max(z)
        if m >= 2: EST[t].append(x)
    # 검산: 확인된 또 다른 날짜가 있으면 그 날을 맞혔나
    for x in q:
        if x != i0: tot += 1; ok += any(abs(e - x) <= 1 for e in EST[t])
    z = [(abs(ab[t][x] / SDV[t][x]), x) for x in range(max(1, i0 - 8), min(N, i0 + 9))]; OUT.setdefault('_검산', []).append(abs(max(z)[1] - i0) <= 1)
OUT['실적날짜_검산'] = dict(확인날에서_추정법이_맞힌비율=round(100 * np.mean(OUT.pop('_검산'))), 종목=len(REAL), 다른분기확인=f'{ok}/{tot}')
print(OUT['실적날짜_검산'])
E = []
for t, L in EST.items():
    for x in L:
        if x + 1 >= N: continue
        z = ab[t][x] / SDV[t][x]; E.append((x, t, ab[t][x] * 100, z))
def drift(sel, h, lag): return [(i, s * ((fwd(P[t], i, h - lag, lag) if h > lag else np.nan) - (fwd(SPY, i, h - lag, lag) if h > lag else np.nan)) * 100) for i, t, s in sel]
T = {}
for y in list(range(2019, 2027)) + ['고르기', '밖', '1년']:
    f = (lambda i: DATES[i].year == y) if isinstance(y, int) else (lambda i, a=dict((p, (b, c)) for p, b, c in PER)[y]: a[0] <= i < a[1])
    for lab, lo, hi in (('크게 오름(3배변동↑)', 3, 99), ('오름(1~3배)', 1, 3), ('내림(1~3배)', -3, -1), ('크게 내림(3배변동↓)', -99, -3)):
        s = [(i, t, 1) for i, t, r, z in E if f(i) and lo <= z < hi]; o = {'n': len(s)}
        if len(s) < 8: continue
        for nm, h, lag in (('1일', 2, 1), ('5일', 6, 1), ('20일', 21, 1), ('3일뒤사서20일째까지', 21, 4)):
            v = np.array([b for a, b in drift(s, h, lag)]); d = np.array([a for a, b in drift(s, h, lag)]); l, u = boot(d, v, 800); o[nm] = [round(float(np.nanmean(v)), 2), round(float(l), 2), round(float(u), 2)]
        T[f'{y}|{lab}'] = o
OUT['실적표류'] = T
for k, v in T.items(): print(k, v)
# ── ③ 판단 주기: 같은 점수(상대강도 60·120일 + 추세) 상위 종목을 매주·격주·매달·매일(신호 즉시)
def zrank(x): ok = ~np.isnan(x); o = np.full(len(x), np.nan); o[ok] = np.argsort(np.argsort(x[ok])) / max(1, ok.sum() - 1); return o
TK = list(P); PM = np.array([P[t] for t in TK]); RMX = np.array([R[t] for t in TK]); M60 = np.array([mom(P[t], 60) for t in TK]); M120 = np.array([np.r_[np.full(5, np.nan), mom(P[t], 120)[:-5]] for t in TK]); M20 = np.array([mom(P[t], 20) for t in TK]); D50 = np.array([P[t] / sma(P[t], 50) - 1 for t in TK]); V60 = np.array([rstd(R[t], 60) for t in TK])
def score(i, kind):
    if kind == '상대강도+추세': s = zrank(M60[:, i]) + zrank(M120[:, i]) + .5 * zrank(D50[:, i])
    elif kind == '위험조정': s = zrank(M60[:, i] / V60[:, i]) + zrank(M120[:, i] / V60[:, i])
    elif kind == '짧은힘(20일)': s = zrank(M20[:, i])
    return s
def port(kind, how, n=12, buf=24, wd=0):
    """how: 매일·매주·격주·매달(정한 날 종가에 판단→다음 장 종가 체결), '신호즉시'=매일 보되 상위 24위 밖으로 나간 것만 바꿈"""
    cur = []; nxt = None; r = np.zeros(N); to = np.zeros(N); wk = -1; cnt = 0
    for i in range(F0, N):
        if cur: r[i] = np.nanmean(RMX[cur, i])
        if nxt is not None:
            ch = len(set(nxt) - set(cur)) / n; to[i] = 2 * ch; r[i] -= 2 * ch * .001; cur = nxt; nxt = None
        last = i + 1 >= N or DATES[i+1].isocalendar()[1] != DATES[i].isocalendar()[1]; month = i + 1 >= N or DATES[i+1].month != DATES[i].month
        if last: cnt += 1
        go = how in ('매일', '신호즉시') or (how == '매주' and last) or (how == '격주' and last and cnt % 2 == wd) or (how == '매달' and month) or not cur
        if go:
            s = score(i, kind); o = np.argsort(-np.nan_to_num(s, nan=-9))
            if how in ('신호즉시', '매주+완충') and cur: rk = {t: j for j, t in enumerate(o)}; keep = [t for t in cur if rk[t] < buf]; nxt = keep + [t for t in o if t not in keep][:n - len(keep)]
            else: nxt = list(o[:n])
            if set(nxt) == set(cur): nxt = None
    return r, to
eq = np.nanmean(RMX, 0); W3 = {}
for kind in ('상대강도+추세', '위험조정', '짧은힘(20일)'):
    for how in ('매일', '신호즉시', '매주', '격주', '매달'):
        r, to = port(kind, how); o = {}
        for pn, a, b in PER:
            s = curve_stats(r, a, b); o[pn] = dict(연수익=s['연수익%'], 낙폭=s['최대낙폭%'], 샤프=s['샤프'], QQQ=curve_stats(RM['QQQ'], a, b)['연수익%'], SMH=curve_stats(RM['SMH'], a, b)['연수익%'], 같은몫=curve_stats(eq, a, b)['연수익%'], 연회전=round(float(to[a:b].sum() / (b - a) * 252 * 100)))
        W3[f'{kind}|{how}'] = o; print(kind, how, ' | '.join(f"{p} {o[p]['연수익']}/{o[p]['낙폭']:.0f}/샤프{o[p]['샤프']}" for p in ('고르기', '밖', '1년', '6개월', '3개월')), '회전', o['5년']['연회전'])
print('견줌', {p: (curve_stats(RM['QQQ'], a, b)['연수익%'], curve_stats(RM['SMH'], a, b)['연수익%'], curve_stats(eq, a, b)['연수익%']) for p, a, b in PER})
OUT['판단주기'] = W3
# 테마 순환: 상대강도 상위 4개 테마
TM = np.array([TR[k] for k in THEMES]); TX = np.array([TI[k] for k in THEMES]); KS = list(THEMES); rot = {}
for look in (5, 20, 60, 120):
    for step in (1, 5, 10, 21):
        mm = np.array([mom(x, look) for x in TX]); cur, nxt = [], None; r = np.zeros(N); to = 0
        for i in range(F0, N):
            if cur: r[i] = np.nanmean(TM[cur, i])
            if nxt is not None: ch = len(set(nxt) - set(cur)) / 4; r[i] -= 2 * ch * .001; cur = nxt; nxt = None
            if (i - F0) % step == 0: nxt = list(np.argsort(-mm[:, i])[:4]); nxt = None if set(nxt) == set(cur) else nxt
        rot[f'{look}일 힘|{step}일마다'] = {p: [curve_stats(r, a, b)['연수익%'], curve_stats(r, a, b)['최대낙폭%']] for p, a, b in PER}
te = np.nanmean(TM, 0); rot['테마 모두 같은 몫'] = {p: [curve_stats(te, a, b)['연수익%'], curve_stats(te, a, b)['최대낙폭%']] for p, a, b in PER}
OUT['테마순환'] = rot
for k, v in rot.items(): print(k, v)
# ── ④ 즉시형 국면(그날 보이는 값만) → 비중표(2021~24로 정하고 25~26 검증)
rv20 = rstd(RM['SPY'], 20) * 252 ** .5 * 100; HI = M['HYG'] / M['IEF']; RSS = SMH / SPY
BR = np.nanmean(np.array([np.where(np.isnan(sma(P[t], 50)), np.nan, P[t] > sma(P[t], 50)) for t in P], float), 0) * 100
ST = {'변동성': rv20 > 18, '시장폭': BR > 55, '신용': HI > sma(HI, 50), '추세기울기': sma(QQQ, 50) > np.r_[np.full(10, np.nan), sma(QQQ, 50)[:-10]], '반도체힘': RSS > sma(RSS, 50)}
MIX = {'SMH100': (1, 0), 'SMH50·QQQ50': (.5, .5), 'QQQ100': (0, 1), 'QQQ50·현금': (0, .5), '현금': (0, 0)}
rs, rq = np.nan_to_num(RM['SMH']), np.nan_to_num(RM['QQQ']); reg = {}
import itertools
for combo in [c for m in (1, 2, 3) for c in itertools.combinations(ST, m)]:
    code = sum((ST[c].astype(int) << j) for j, c in enumerate(combo)); tab = {}; w = np.zeros((N, 2)); 
    for g in range(2 ** len(combo)):
        ix = np.where(code == g)[0]; tr = ix[(ix >= F0) & (ix < ISPL - 2)]
        if len(tr) < 25: best = 'SMH50·QQQ50'; n = len(tr)
        else:
            u = {m: (a * rs[tr + 2] + b * rq[tr + 2]) for m, (a, b) in MIX.items()}; best = max(u, key=lambda m: u[m].mean() * 252 - 1.5 * u[m].var() * 252); n = len(tr)
        tab[' · '.join(f"{c}{'↑' if g >> j & 1 else '↓'}" for j, c in enumerate(combo))] = [best, n]; w[code == g] = MIX[best]
    ww = np.vstack([[[.5, .5]] * 2, w[:-2]]); r = ww[:, 0] * rs + ww[:, 1] * rq - np.abs(np.diff(ww, axis=0, prepend=ww[:1])).sum(1) * .0005
    o = {}
    for p, a, b in PER:
        ma = ww[a:b].mean(0); s = curve_stats(r, a, b); z = curve_stats(ma[0] * rs + ma[1] * rq, a, b); o[p] = [s['연수익%'], s['최대낙폭%'], s['샤프'], z['연수익%'], z['최대낙폭%'], z['샤프']]
    reg['+'.join(combo)] = dict(표=tab, 성적=o)
OUT['국면비중'] = reg; print('국면: 고르기 샤프(같은 평균비중) · 밖 샤프(같은 평균비중)')
for k, v in sorted(reg.items(), key=lambda x: -x[1]['성적']['고르기'][2]): print(k, v['성적']['고르기'], v['성적']['밖'], v['성적']['3개월'])
x = [(v['성적']['고르기'][2] - v['성적']['고르기'][5], v['성적']['밖'][2] - v['성적']['밖'][5]) for v in reg.values()]; OUT['국면_고르기와밖_상관'] = round(float(np.corrcoef(np.array(x).T)[0, 1]), 2); print('고르기 나아짐과 밖 나아짐 상관', OUT['국면_고르기와밖_상관'], '밖에서 나아진 조합 비율', np.mean([b > 0 for a, b in x]))
json.dump(OUT, open(os.path.join(os.path.dirname(__file__), 'res_earn_week.json'), 'w'), ensure_ascii=False, indent=0)
