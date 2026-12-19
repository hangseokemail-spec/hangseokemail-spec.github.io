# 연구석 ① 하락 조기 경보: 앞으로 20거래일 안 −10%(−15%)가 오기 전에 울리는 신호와 3단(1/3·2/3·멈춤) 규칙
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flow_lib import *
SPY, QQQ, SMH, VIX = M['SPY'], M['QQQ'], M['SMH'], M['IDX_VIX']
def lag(x, n): return np.r_[np.full(n, np.nan), x[:-n]]
ab = np.array([(P[t] > sma(P[t], 50)).astype(float) + np.where(np.isnan(sma(P[t], 50)), np.nan, 0) for t in P]); BR = np.nanmean(ab, 0) * 100
hi = np.array([P[t] >= rmax(P[t], 252) * .9999 for t in P]).sum(0); lo = np.array([P[t] <= rmin(P[t], 252) * 1.0001 for t in P]).sum(0); NHL = hi - lo
rv = lambda r, n: rstd(r, n) * 252 ** .5 * 100
HI = M['HYG'] / M['IEF']; DEF = (M['XLP'] / SPY + M['XLU'] / SPY * (M['XLP'][0] / M['XLU'][0]))
SIG = {
 '시장 폭: 50일선 위 10일에 −15%p': BR - lag(BR, 10) <= -15, '시장 폭: 50일선 위 45% 아래': BR < 45,
 '내린 날 많음(25일 중 −0.2%↓ 13일↑)': sma((RM['SPY'] < -.002).astype(float), 25) * 25 >= 13,
 '반도체 상대강도: SMH/SPY 10일 −4%': mom(SMH / SPY, 10) <= -.04, '반도체 상대강도 20일선 아래': (SMH / SPY) < sma(SMH / SPY, 20),
 '출렁임 급증(10일÷60일 1.4배↑)': rv(RM['SPY'], 10) / rv(RM['SPY'], 60) >= 1.4, '신저가>신고가': sma(NHL.astype(float), 3) < 0,
 'QQQ 10일선 아래': QQQ < sma(QQQ, 10), 'QQQ 20일선 아래': QQQ < sma(QQQ, 20), 'QQQ 50일선 아래': QQQ < sma(QQQ, 50),
 '신용: HYG/IEF 10일 −1%': mom(HI, 10) <= -.01, '신용: HYG/IEF 20일선 아래': HI < sma(HI, 20), 'VIX 20일 평균 1.2배↑': VIX >= 1.2 * sma(VIX, 20), 'VIX 20 위': VIX > 20, 'VIX 25 위': VIX > 25,
 '금리: IEF 10일 −1.5%': mom(M['IEF'], 10) <= -.015, '방어주로 이동: 10일 +2%': mom(DEF, 10) >= .02, 'QQQ 과열(50일선 +7%↑)': QQQ / sma(QQQ, 50) >= 1.07}
SIG = {k: np.nan_to_num(v).astype(bool) for k, v in SIG.items()}
A = {'QQQ': QQQ, 'SMH': SMH}; OUT = {}
def fmin(a, n=20): return np.array([a[i+1:i+n+1].min() / a[i] - 1 if i + n < N else np.nan for i in range(N)])
def drops(a, x, n=20):
    """하락 사건: 20일 안 −x를 찍는 고점일(뒤 고점과 겹치지 않게)"""
    out, i = [], F0
    while i < N - 2:
        w = a[i+1:i+n+1]
        if a[i] >= a[max(0, i-10):i+1].max() and len(w) and w.min() / a[i] - 1 <= -x:
            j = i + 1 + int(np.argmax(w / a[i] - 1 <= -x)); k = i + int(np.argmax(a[i:j+1])); out.append((k, j)); i = j + 5
        else: i += 1
    return out
PER = [('고르기', F0, ISPL), ('밖', ISPL, N), ('5년', F5, N), ('1년', IDX[min(x for x in DATES if x >= WIN[2][1])], N), ('3개월', IDX[min(x for x in DATES if x >= WIN[4][1])], N)]
print('사건 수', {f'{n} −{int(x*100)}%': [(str(DATES[a]), str(DATES[b])) for a, b in drops(q, x)] for n, q in A.items() for x in (.10, .15) if n == 'QQQ' or x == .15})
for an, a in A.items():
    for x in (.10, .15):
        y = fmin(a) <= -x; ev = drops(a, x)
        for s, v in SIG.items():
            o = {}
            for pn, i0, i1 in PER:
                w = slice(i0, min(i1, N - 21)); sv, yv = v[w], y[w]; e = [z for z in ev if i0 <= z[0] < i1]
                if sv.sum() < 5: o[pn] = None; continue
                first = [next((d for d in range(p - 5, j) if v[d]), None) for p, j in e]          # 고점 5일 전 ~ −x 도달 전
                lead = [j - f for (p, j), f in zip(e, first) if f is not None]; got = [a[j] / a[min(f + 1, j)] - 1 for (p, j), f in zip(e, first) if f is not None]
                o[pn] = dict(켜진날비율=round(float(sv.mean()) * 100), 적중=round(float(yv[sv].mean()) * 100), 기저=round(float(yv.mean()) * 100), 사건=len(e), 잡음=sum(f is not None for f in first), 앞선일=float(np.median(lead)) if lead else None, 남은하락=round(float(np.median(got)) * 100, 1) if got else None)
            OUT[f'{an}|−{int(x*100)}%|{s}'] = o
for an in A:
    for x in (10, 15):
        print('==', an, f'−{x}%', '신호: 고르기 적중/기저 · 밖 적중/기저 · 1년 | 사건 잡음(5년) 앞선일 남은하락 켜진날')
        for s in SIG:
            o = OUT[f'{an}|−{x}%|{s}']; f = lambda p: f"{o[p]['적중']}/{o[p]['기저']}" if o.get(p) else '–'
            q = o['5년']; print(f'{s:28s}', f('고르기'), f('밖'), f('1년'), f('3개월'), '|', f"{q['잡음']}/{q['사건']} {q['앞선일']}일 {q['남은하락']}% 켜짐{q['켜진날비율']}%" if q else '–')
# ── 3단 규칙
COST = .0005
def run(a, w):  # w[i]: i일 종가에 정한 비중 → i+1 종가부터 적용(다음 장 종가 체결)
    r = np.nan_to_num(rets(a)); ww = np.r_[[1, 1], w[:-2]]; t = np.abs(np.diff(ww, prepend=1)); return ww * r - t * COST, ww, t
def rule_eval(a, w):
    r, ww, t = run(a, w); b = np.nan_to_num(rets(a)); o = {}
    for pn, i0, i1 in PER:
        s, q = curve_stats(r, i0, i1), curve_stats(b, i0, i1); cut = (1 - ww[i0:i1]); up = b[i0:i1]; m = ww[i0:i1].mean()
        z = curve_stats(b * m, i0, i1)     # 같은 평균 비중을 늘 들고 있었을 때
        o[pn] = dict(연수익=s['연수익%'], 낙폭=s['최대낙폭%'], 그냥연수익=q['연수익%'], 그냥낙폭=q['최대낙폭%'], 평균비중=round(float(m) * 100), 같은비중연수익=z['연수익%'], 같은비중낙폭=z['최대낙폭%'], 피한손실=round(float((cut * -up)[up < 0].sum() * 100), 1), 놓친반등=round(float((cut * up)[up > 0].sum() * 100), 1), 바꾼횟수=int((t[i0:i1] > 0).sum()), 샤프=s['샤프'], 그냥샤프=q['샤프'])
    return o
def staged(score, th=(2, 3, 4), rel=1, hold=3):
    w = np.ones(N); cur = 0
    for i in range(1, N):
        s = score[i]; lv = 3 if s >= th[2] else 2 if s >= th[1] else 1 if s >= th[0] else 0
        if lv > cur: cur = lv
        elif s <= rel and max(score[max(0, i-hold+1):i+1]) <= rel: cur = 0
        elif lv < cur - 1: cur = lv + 1
        w[i] = [1, 2/3, 1/3, 0][cur]
    return w
CORE = ['시장 폭: 50일선 위 10일에 −15%p', '반도체 상대강도: SMH/SPY 10일 −4%', '출렁임 급증(10일÷60일 1.4배↑)', 'VIX 20일 평균 1.2배↑', 'QQQ 20일선 아래', '신용: HYG/IEF 10일 −1%']
FAST = ['반도체 상대강도 20일선 아래', 'QQQ 10일선 아래', 'VIX 20일 평균 1.2배↑', '시장 폭: 50일선 위 10일에 −15%p', '신용: HYG/IEF 20일선 아래']
sc = lambda L: sum(SIG[x].astype(int) for x in L)
def selected(a, x=.10, k=5):
    """고르기 기간에서 적중 − 기저가 큰 신호 5개(켜진 날 5~50%)만 골라 점수로"""
    y = fmin(a) <= -x; w = slice(F0, ISPL); L = sorted(SIG, key=lambda s: -(y[w][SIG[s][w]].mean() - y[w].mean()) if .05 <= SIG[s][w].mean() <= .5 else 9); return L[:k]
R = {}
for an, a in A.items():
    S5 = selected(a); print(an, '고르기 기간 상위 5신호:', S5); s20, s50 = sma(a, 20), sma(a, 50)
    RULES = {'핵심6점수(2·3·4)': staged(sc(CORE)), '빠른5점수(3·4·5)': staged(sc(FAST), (3, 4, 5), 1), '고른5점수(2·3·4)': staged(sc(S5)), '20일선 아래면 1/3만': np.where(a < s20, 1/3, 1), '50일선 아래면 1/3만': np.where(a < s50, 1/3, 1), '200일선 아래면 멈춤': np.where(a < sma(a, 200), 0, 1.),
             'VIX 25 위면 1/3만': np.where(VIX > 25, 1/3, 1), '변동성 맞추기(60일 평균÷20일)': np.clip(np.nan_to_num(rv(rets(a), 250) / rv(rets(a), 20), nan=1), .25, 1), '고점 −8%면 1/3 덜고 −12% 2/3, 10일선 위로 돌아오면 다시': None}
    w = np.ones(N); cur = 0; h = rmax(a, 60); s10 = sma(a, 10)
    for i in range(N):
        d = a[i] / h[i] - 1; cur = max(cur, 2 if d <= -.12 else 1 if d <= -.08 else 0); cur = 0 if a[i] > s10[i] and d > -.12 and cur else cur; w[i] = [1, 2/3, 1/3][cur]
    RULES['고점 −8%면 1/3 덜고 −12% 2/3, 10일선 위로 돌아오면 다시'] = w
    for rn, w in RULES.items():
        o = R[f'{an}|{rn}'] = rule_eval(a, np.asarray(w, float))
        print(f'{an} {rn:26s}', ' | '.join(f"{p} {o[p]['연수익']}({o[p]['그냥연수익']}·같은비중 {o[p]['같은비중연수익']}) 낙폭{o[p]['낙폭']:.0f}({o[p]['그냥낙폭']:.0f}·{o[p]['같은비중낙폭']:.0f}) 피{o[p]['피한손실']:.0f}/놓{o[p]['놓친반등']:.0f}" for p in ('고르기', '밖', '1년', '3개월')), '비중', o['5년']['평균비중'])
# ── 개별 대형주: 추세선 이탈 덜기(다음 장), 거래량은 최근 1년만
BIG = [t for t in P if t in set('AAPL MSFT NVDA GOOGL AMZN META AVGO TSLA TSM AMD MU LRCX AMAT KLAC ASML ORCL CRM NFLX PLTR ANET CRWD PANW LLY UNH JPM V MA COST WMT CAT GE XOM ADBE NOW INTC QCOM TXN DELL VRT CEG'.split())]
SR = {'10일선 이탈': lambda a: a < sma(a, 10), '20일선 이탈': lambda a: a < sma(a, 20), '50일선 이탈': lambda a: a < sma(a, 50), '고점 −8%(20일)': lambda a: a < rmax(a, 20) * .92, '하루 −2배변동': lambda a: rets(a) < -2 * rstd(rets(a), 60), 'SPY보다 10일 −6%': lambda a: mom(a / SPY, 10) < -.06}
for s, f in SR.items():
    o = {}
    for pn, i0, i1 in PER:
        d, v5, v20, hit, base = [], [], [], [], []
        for t in BIG:
            a = P[t]; x = np.nan_to_num(f(a)).astype(bool); st = x & ~np.r_[False, x[:-1]]; y = fmin(a) <= -.10; e = min(i1, N - 22)
            b5 = np.nanmean([fwd(a, i, 5) for i in range(i0, e)]); b20 = np.nanmean([fwd(a, i, 20) for i in range(i0, e)]); base.append(np.nanmean(y[i0:e]))
            for i in np.where(st[i0:e])[0] + i0: d.append(i); v5.append((fwd(a, i, 5) - b5) * 100); v20.append((fwd(a, i, 20) - b20) * 100); hit.append(y[i])
        if len(d) < 10: continue
        l, h = boot(d, v20, 800); o[pn] = dict(n=len(d), 뒤5일차=round(float(np.nanmean(v5)), 2), 뒤20일차=round(float(np.nanmean(v20)), 2), 구간20=[round(float(l), 2), round(float(h), 2)], 하락10적중=round(float(np.mean(hit)) * 100), 기저=round(float(np.mean(base)) * 100))
    OUT[f'대형주|{s}'] = o; print('대형주', s, o)
json.dump({'신호': OUT, '규칙': R}, open(os.path.join(os.path.dirname(__file__), 'res_warn.json'), 'w'), ensure_ascii=False, indent=0)
