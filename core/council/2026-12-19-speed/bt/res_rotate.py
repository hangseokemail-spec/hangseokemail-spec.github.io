# 덧붙임: 테마 순환(60~120일 상대강도)이 뒤늦게 고른 테마 덕인지 — ETF만·큰 승자 빼기·가짜 / 매주 vs 격주 차이 구간 / A·B형 '바로·확인' 국면표의 밖 표본 성적
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from flow_lib import *
OUT = {}; PER = [('고르기', F0, ISPL), ('밖', ISPL, N)] + [(n, IDX[min(x for x in DATES if x >= d)], N) for n, d in WIN]
ETFS = [e for e in 'SMH IGV CIBR XLV XLF XLE XLU XLP XLY XLI XLB XLC XLRE ITA COPX GDX ICLN URA ARKK BOTZ'.split() if arr(e) is not None]
EA = {e: arr(e) for e in ETFS}; ER = {e: rets(a) for e, a in EA.items()}
def rotate(T, Rr, look, step, top, f0=F0, skip=0, rnd=None, off=0):
    K = list(T); mm = np.array([np.r_[np.full(skip, np.nan), mom(T[k], look)[:N-skip]] if skip else mom(T[k], look) for k in K]); X = np.array([Rr[k] for k in K]); cur, nxt = [], None; r = np.zeros(N); to = np.zeros(N)
    for i in range(f0, N):
        if cur: r[i] = np.nanmean(X[cur, i])
        if nxt is not None: ch = len(set(nxt) - set(cur)) / top; r[i] -= 2 * ch * .001; to[i] = 2 * ch; cur = nxt; nxt = None
        if (i - f0 - off) % step == 0:
            s = np.nan_to_num(mm[:, i], nan=-9) if rnd is None else rnd.random(len(K)); nxt = list(np.argsort(-s)[:top]); nxt = None if set(nxt) == set(cur) else nxt
    return r, to
def rep(r, b): return {p: [float(curve_stats(r, a, z)['연수익%']), float(curve_stats(r, a, z)['최대낙폭%']), float(curve_stats(b, a, z)['연수익%']), float(curve_stats(b, a, z)['최대낙폭%'])] for p, a, z in PER}
eqE = np.nanmean([ER[e] for e in ETFS], 0)
for look in (20, 60, 120):
    for step in (5, 10, 21):
        rs = [rotate(EA, ER, look, step, 4, off=o)[0] for o in range(0, step, max(1, step // 5))]; OUT[f'ETF {len(ETFS)}개 상위4|{look}일|{step}일마다'] = rep(np.mean(rs, 0), eqE)   # 시작 요일 여러 개 평균
drop = {'모두': [], '메모리 빼기': ['메모리·저장'], '메모리·AI서버·광 빼기': ['메모리·저장', 'AI 서버·냉각', '광·네트워크장비'], '반도체 모두 빼기': SEMI}
for nm, dl in drop.items():
    T = {k: TI[k] for k in THEMES if k not in dl}; Rr = {k: TR[k] for k in T}; b = np.nanmean([TR[k] for k in T], 0)
    for look in (60, 120): OUT[f'테마({nm}) 상위4|{look}일|10일마다'] = rep(np.mean([rotate(T, Rr, look, 10, 4, off=o)[0] for o in range(0, 10, 2)], 0), b)
g = np.random.default_rng(3); fk = [rep(rotate(TI, TR, 60, 10, 4, rnd=g)[0], np.nanmean([TR[k] for k in THEMES], 0)) for _ in range(150)]
OUT['가짜(아무 테마 4개)_위쪽5%'] = {p: round(float(np.percentile([f[p][0] for f in fk], 95)), 1) for p, _, _ in PER}
for k, v in OUT.items(): print(k, {p: v[p] for p in ('고르기', '밖', '1년', '6개월', '3개월')})
# 한 주 빠른 값: 매주 − 격주 − 매달 (테마 120일 힘) 날마다 차이의 묶음 부트스트랩
rr = {s: np.mean([rotate(TI, TR, 120, s, 4, off=o)[0] for o in range(0, s, max(1, s // 5))], 0) for s in (1, 5, 10, 21)}
for a, b in ((1, 5), (5, 10), (5, 21)):
    for p, i0, i1 in PER:
        d = (rr[a] - rr[b])[i0:i1]; lo, hi = boot(np.arange(len(d)), d * 252 * 100, 1500, block=10); OUT[f'{a}일−{b}일마다|{p}'] = [round(float(d.mean() * 25200), 1), round(float(lo), 1), round(float(hi), 1)]
    print(a, b, {p: OUT[f'{a}일−{b}일마다|{p}'] for p, _, _ in PER})
# ── 사요 비율표: 국면마다 고르기(2022~24)에서 제일 좋은 규칙을 정해 2025~26에 써 본다
src = open(os.path.join(HERE, 'bt_timing_o2.py')).read().split("W = {'5년'")[0]; ns = {}; exec(src, ns)
rows = ns['table'](ns['M']['QQQ'], 1); RU = ns['RULES']; sp = dt.date(2025, 1, 1); brd, s20, rv = ns['breadth'], ns['spy20'], ns['rv20']
spx = ns['spyc']; s200 = ns['spy200']
REG = {'하나로(국면 없음)': lambda i: 0, '변동성 18': lambda i: int(rv[i] > 18), '변동성 25': lambda i: int(rv[i] > 25), '시장폭 50': lambda i: int(brd[i] > 50), 'SPY 200일선': lambda i: int(spx[i] > s200[i]), 'SPY 20일 ±3%': lambda i: int(np.digitize(s20[i], [-.03, .03])), '변동성18×시장폭50': lambda i: int(rv[i] > 18) * 2 + int(brd[i] > 50), '변동성18×SPY20일': lambda i: int(rv[i] > 18) * 3 + int(np.digitize(s20[i], [-.03, .03])), '잠정 1판(V/H/F/N)': lambda i: 0 if rv[i] > 25 else 1 if s20[i] >= .03 else 2 if s20[i] < -.03 or brd[i] < 40 else 3}
TAB = {}
for k in 'AB':
    for h in (10, 20):
        for nm, f in REG.items():
            tr = [x for x in rows if x['k'] == k and x['d'] < sp and ('바로', h) in x]; te = [x for x in rows if x['k'] == k and x['d'] >= sp and ('바로', h) in x]; ch = {}
            for c in sorted({f(x['i']) for x in tr + te}):
                z = [x for x in tr if f(x['i']) == c]; 
                if len({x['i'] for x in z}) < 15: ch[c] = '반+확인'; continue
                def m(r): g_ = {}; [g_.setdefault(x['i'], []).append(x[(r, h)]) for x in z if (r, h) in x]; return np.mean([np.mean(v) for v in g_.values()])
                ch[c] = max(RU, key=m)
            def ev(S, rule): g_ = {}; [g_.setdefault(x['i'], []).append(x[((ch[f(x['i'])] if rule is None else rule), h)]) for x in S if ((ch[f(x['i'])] if rule is None else rule), h) in x]; return g_
            o = {}
            for pn, S in (('고르기', tr), ('밖', te)):
                a, b, c_ = ev(S, None), ev(S, '바로'), ev(S, '반+확인'); dd = sorted(set(a) & set(b)); df = np.array([np.mean(a[i]) - np.mean(b[i]) for i in dd]); lo, hi = boot(np.array(dd), df, 800)
                o[pn] = dict(표대로=round(float(np.mean([np.mean(v) for v in a.values()])), 2), 늘바로=round(float(np.mean([np.mean(v) for v in b.values()])), 2), 늘반확인=round(float(np.mean([np.mean(v) for v in c_.values()])), 2), 표빼기바로=[round(float(df.mean()), 2), round(float(lo), 2), round(float(hi), 2)], 날짜=len(dd))
            TAB[f'{k}형|h{h}|{nm}'] = dict(표={str(c): r for c, r in ch.items()}, **o); print(k, h, nm, ch, o['고르기']['표빼기바로'], '밖', o['밖'])
OUT['사요비율표'] = TAB
json.dump(OUT, open(os.path.join(HERE, 'res_rotate.json'), 'w'), ensure_ascii=False, indent=0)
