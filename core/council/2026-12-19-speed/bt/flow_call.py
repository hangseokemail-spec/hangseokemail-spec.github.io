# 5번: 발동 콜 시험 — (1) 조건을 붙이면 감지기가 나아지나 (2) 콜 전략(상위 3종목·테마 통째·ETF 재원) (3) 덜기 콜
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flow_lib import *
from flow_detect import CACHE, once
from flow_pick import panel, rank, feats, mcap
VIX, SPYC, QQQ = M['IDX_VIX'], M['SPY'], M['QQQ']; S200 = sma(SPYC, 200); V10 = sma(VIX, 10)
T200 = {k: sma(TI[k], 200) for k in THEMES}; SD = {k: rstd(TR[k], 60) for k in THEMES}
Z2 = {k: (TI[k] / np.r_[np.nan, np.nan, TI[k][:-2]] - 1) / (SD[k] * 2 ** .5) for k in THEMES}
fire = {n: {k: once(CACHE[k][0][n]) for k in THEMES} for n in ('a_급락뒤반등', 'c_폭뒤집힘', 'a-_급등뒤꺾임', 'c-_폭무너짐', '겹침2+', 'b_상대강도바닥전환')}
wide = {n: sum(np.convolve(fire[n][k].astype(int), [1, 1, 1], 'full')[:N] > 0 for k in THEMES) for n in fire}
COND = {'모두': lambda k, i, n: True, 'VIX 25 초과': lambda k, i, n: VIX[i] > 25, 'VIX 25 이하': lambda k, i, n: VIX[i] <= 25, 'VIX가 10일 평균 아래로': lambda k, i, n: VIX[i] < V10[i],
        'SPY 200일선 위': lambda k, i, n: SPYC[i] > S200[i], 'SPY 200일선 아래': lambda k, i, n: SPYC[i] <= S200[i], '테마 200일선 위': lambda k, i, n: TI[k][i] > T200[k][i], '테마 200일선 아래': lambda k, i, n: TI[k][i] <= T200[k][i],
        '힘 2.5배 이상': lambda k, i, n: abs(Z2[k][i]) >= 2.5, '힘 2.5배 미만': lambda k, i, n: abs(Z2[k][i]) < 2.5, '5개 테마 이상 같이': lambda k, i, n: wide[n][i] >= 5, '혼자(2개 이하)': lambda k, i, n: wide[n][i] <= 2}
PER = [('고르기', F0, ISPL), ('밖', ISPL, N), ('1년', IDX[min(x for x in DATES if x >= WIN[2][1])], N), ('3개월', IDX[min(x for x in DATES if x >= WIN[4][1])], N)]
def cond_table():
    o = {}
    for n in fire:
        for c, f in COND.items():
            for h in (5, 10, 20):
                for pn, i0, i1 in PER:
                    d, v = [], []
                    for k in THEMES:
                        a, b = TI[k], SPYC; e = min(i1, N - h - 1)
                        if e <= i0: continue
                        bs = np.mean((a[i0+h+1:e+h+1] / a[i0+1:e+1] - b[i0+h+1:e+h+1] / b[i0+1:e+1]) * 100)
                        for i in np.where(fire[n][k])[0]:
                            if i0 <= i < i1 and f(k, i, n):
                                x = (fwd(a, i, h) - fwd(b, i, h)) * 100 - bs
                                if not np.isnan(x): d.append(i); v.append(x)
                    if len(v) >= 10:
                        lo, hi = boot(d, v, 1000); o[f'{n}|{c}|h{h}|{pn}'] = [len(v), round(float(np.mean(v)), 2), round(float(lo), 2), round(float(hi), 2)]
    return o
SCORES = {'상방베타': ['상방베타'], '반등4요인': ['상방베타', '직전낙폭(깊을수록+)', '첫2일_상대움직임', '중기모멘텀(120~20일)'], '베타+중기힘': ['상방베타', '중기모멘텀(120~20일)'], '낮은베타(거꾸로)': ['-상방베타']}
def pick(k, i, sc, m=3):
    z = [(t, f) for t in MEM[k] if (f := feats(k, t, i)) is not None]
    if len(z) < 4: return []
    s = np.zeros(len(z))
    for n in SCORES[sc]:
        sg = -1 if n[0] == '-' else 1; v = np.array([f[n.lstrip('-')] for _, f in z], float) * sg; v = np.where(np.isnan(v), np.nanmedian(v), v); s += np.argsort(np.argsort(v)) / (len(z) - 1)
    return [z[j][0] for j in np.argsort(-s)[:m]]
COST = 0.001
def sim(n, sc, H, fund, cond='모두', stop=None, size=(.10, .15, .20), cap=.6, themes=THEMES, sign=1):
    """바탕은 fund 100%. 감지 다음 장 종가에 상위 3종목(또는 테마 통째)을 사고 H일 뒤(또는 손절) 되돌림. 하루 수익률과 회전율"""
    base = RM[fund]; pos = []; r = np.zeros(N); turn = np.zeros(N); ncall = np.zeros(N, int)
    for i in range(F0, N):
        new = []
        for p in pos:                                  # i일 하루 수익: 전날 종가까지 든 것
            q = np.nanmean([R[t][i] for t in p['t']]) - base[i]; r[i] += p['w'] * np.nan_to_num(q); p['v'] *= 1 + np.nan_to_num(np.nanmean([R[t][i] for t in p['t']])); p['n'] += 1
            if p.get('out') or p['n'] >= H: r[i] -= 2 * COST * p['w']; turn[i] += 2 * p['w']; continue
            if stop and p['v'] < 1 - stop: p['out'] = True            # 종가로 보고 다음 종가에 나감
            new.append(p)
        pos = new
        if i - 1 >= F0:
            for k in themes:                           # 전날 신호 → 오늘 종가 체결
                if fire[n][k][i-1] and COND[cond](k, i-1, n):
                    z = abs(Z2[k][i-1]); w = size[0] if z < 2 else size[1] if z < 3 else size[2]; w = min(w, cap - sum(p['w'] for p in pos))
                    if w < .03: continue
                    t = MEM[k] if sc == '테마통째' else pick(k, i-1, sc)
                    t = [x for x in t if not np.isnan(P[x][i])]
                    if not t: continue
                    pos.append(dict(t=t, w=w, v=1., n=0)); r[i] -= 2 * COST * w; turn[i] += 2 * w; ncall[i] += 1
    return np.nan_to_num(base) + r, turn, ncall
def trim(n, frac, H, themes=TECH, cond='모두', who='테마통째'):
    """덜기 콜: 테마마다 같은 몫으로 들고 있다가 나감 감지 다음 장 종가에 frac만큼 SPY로, H일 뒤 되돌림. (덜기 − 그냥 들기)"""
    d = []; tot = np.zeros(N)
    for k in themes:
        until = -1; w = 0.
        for i in range(F0 + 1, N):
            if i <= until: tot[i] += frac * (RM['SPY'][i] - np.nan_to_num(TR[k][i])) / len(themes)
            if i == until: tot[i] -= 2 * COST * frac / len(themes)
            if fire[n][k][i-1] and COND[cond](k, i-1, n) and i > until: until = i + H; tot[i] -= 2 * COST * frac / len(themes)
    hold = np.nanmean([TR[k] for k in themes], axis=0); return np.nan_to_num(hold) + tot, np.nan_to_num(hold)
PW = [('고르기 2021~24', F0, ISPL), ('밖 2025~26', ISPL, N)] + [(n, IDX[min(x for x in DATES if x >= d)], N) for n, d in WIN]
def rep(r, b, turn, nc):
    o = {}
    for pn, i0, i1 in PW:
        s, q = curve_stats(r, i0, i1), curve_stats(b, i0, i1); x = (r - np.nan_to_num(b))[i0:i1]
        o[pn] = {'전략': s, '재원만': q, '연초과%p': round(float(x.mean() * 252 * 100), 2), '정보비율': round(float(x.mean() / (x.std() + 1e-12) * 252 ** .5), 2), '콜수': int(nc[i0:i1].sum()) if nc is not None else None, '연회전율%': round(float(turn[i0:i1].sum() / (i1 - i0) * 252 * 100)) if turn is not None else None}
    return o
if __name__ == '__main__':
    out = {'조건': cond_table(), '콜': {}, '덜기': {}}
    for n in ('a_급락뒤반등', 'c_폭뒤집힘'):
        for sc in ('테마통째', '상방베타', '반등4요인', '베타+중기힘', '낮은베타(거꾸로)'):
            for H in (5, 10, 20):
                for fund in ('QQQ', 'SMH'):
                    th = THEMES if fund == 'QQQ' else {k: THEMES[k] for k in SEMI}
                    for st in (None, .08):
                        r, t, c = sim(n, sc, H, fund, stop=st, themes=th); out['콜'][f'{n}|{sc}|{H}일|재원{fund}|손절{st}'] = rep(r, RM[fund], t, c)
    for n in ('a-_급등뒤꺾임', 'c-_폭무너짐'):
        for fr in (1/3, 2/3):
            for H in (5, 10, 20):
                r, b = trim(n, fr, H); out['덜기'][f'{n}|{fr:.2f}|{H}일'] = rep(r, b, None, None)
    json.dump(out, open(os.path.join(os.path.dirname(__file__), 'flow_call.json'), 'w'), ensure_ascii=False, indent=0)
    print('== 조건(고르기·밖 h10)')
    for n in fire:
        for c in COND: print(f'{n:14s}{c:16s}', ' | '.join(f"{pn}h{h} n{v[0]} {v[1]:+.1f}[{v[2]:+.1f},{v[3]:+.1f}]" for h in (5, 10) for pn in ('고르기', '밖', '1년') if (v := out['조건'].get(f'{n}|{c}|h{h}|{pn}'))))
    print('== 콜 (연초과%p / 정보비율 / 낙폭 전략·재원)')
    for k, v in out['콜'].items(): print(f'{k:50s}', ' | '.join(f"{pn[:4]} {v[pn]['연초과%p']:+.1f}/{v[pn]['정보비율']:+.2f} {v[pn]['전략']['최대낙폭%']:.0f}·{v[pn]['재원만']['최대낙폭%']:.0f}" for pn in ('고르기 2021~24', '밖 2025~26', '1년', '3개월')), v['5년']['콜수'], v['5년']['연회전율%'])
    print('== 덜기')
    for k, v in out['덜기'].items(): print(f'{k:30s}', ' | '.join(f"{pn[:4]} {v[pn]['연초과%p']:+.1f}/{v[pn]['정보비율']:+.2f} {v[pn]['전략']['최대낙폭%']:.0f}·{v[pn]['재원만']['최대낙폭%']:.0f}" for pn in ('고르기 2021~24', '밖 2025~26', '1년', '3개월')))
