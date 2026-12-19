# 4번: 감지 뒤 '테마 지수보다 더 오를 종목' 고르기 요인 시험 (사건 안 순위 → 상위 1/5 − 하위 1/5, 다음 장 종가 체결)
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flow_lib import *
from flow_detect import CACHE, once
SH = {}
for t in P:
    s = json.load(open(f'{PX}/{t}.json')).get('sh') or []
    # 주식 수는 분기 말 + 45일(공시 뒤)부터 안 것으로 본다. 2022년 무렵 앞은 자료가 없어 가장 이른 값을 그대로 쓴다(순위에만 쓰는 근사)
    z = [(dt.datetime.strptime(str(a), '%Y%m%d').date() + dt.timedelta(days=45), b) for a, b in s]
    SH[t] = sorted((next((i for i, d in enumerate(DATES) if d >= a), N + 1), b) for a, b in z)
def mcap(t, i):
    s = SH[t]
    if not s: return np.nan
    z = [b for a, b in s if a <= i]; return np.log((z[-1] if z else s[0][1]) * P[t][i])
def beta(x, y):
    ok = ~np.isnan(x) & ~np.isnan(y)
    return np.cov(x[ok], y[ok])[0, 1] / np.var(y[ok], ddof=1) if ok.sum() >= 12 else np.nan
EV = {}
def prior_capture(k, t, i, H=5):
    """지난 급락뒤반등 사건(결과가 이미 나온 것만, 최근 3년)에서 테마보다 얼마나 더 올랐나"""
    key = (k, t)
    if key not in EV:
        EV[key] = [(j, fwd(P[t], j, H) - fwd(TI[k], j, H)) for j in np.where(once(CACHE[k][0]['a_급락뒤반등']))[0]]
    z = [v for j, v in EV[key] if j + H + 1 <= i and j >= i - 756 and not np.isnan(v)]
    return np.mean(z) if len(z) >= 3 else np.nan
def feats(k, t, i):
    a, r, tr, ti = P[t], R[t], TR[k], TI[k]
    if np.isnan(a[i]) or i < 260 or np.isnan(a[i-130]): return None
    w = slice(i-120, i+1); up = tr[w] > 0.005; dn = tr[w] < -0.005
    return {'상방베타': beta(r[w][up], tr[w][up]), '하방베타': beta(r[w][dn], tr[w][dn]), '지난반등_포착': prior_capture(k, t, i),
            '직전낙폭(깊을수록+)': -(a[i] / np.nanmax(a[i-60:i+1]) - 1), '첫2일_상대움직임': (a[i] / a[i-2]) - (ti[i] / ti[i-2]),
            '20일_상대세기': a[i] / a[i-20] - ti[i] / ti[i-20], '중기모멘텀(120~20일)': a[i-20] / a[i-120] - ti[i-20] / ti[i-120],
            '변동성60': np.nanstd(r[i-59:i+1]), '52주고점가까움': a[i] / np.nanmax(a[max(0, i-251):i+1]), '시총(작을수록+)': -mcap(t, i)}
def panel(events):
    rows = []
    for k, i in events:
        z = [(t, f) for t in MEM[k] if (f := feats(k, t, i)) is not None]
        if len(z) < 4: continue
        for t, f in z:
            rows.append(dict(i=i, k=k, t=t, **f, **{f'h{h}': (fwd(P[t], i, h) - fwd(TI[k], i, h)) * 100 for h in (5, 10, 20)}))
    return rows
def rank(rows, names):
    g = {}
    for r in rows: g.setdefault((r['i'], r['k']), []).append(r)
    for z in g.values():
        for n in names:
            v = np.array([r[n] for r in z], float); ok = ~np.isnan(v); m = ok.sum()
            p = np.full(len(z), np.nan)
            if m >= 4: p[ok] = np.argsort(np.argsort(v[ok])) / (m - 1)
            for r, x in zip(z, p): r['p_' + n] = x
    return g
FN = ['상방베타', '하방베타', '지난반등_포착', '직전낙폭(깊을수록+)', '첫2일_상대움직임', '20일_상대세기', '중기모멘텀(120~20일)', '변동성60', '52주고점가까움', '시총(작을수록+)']
def spread(g, n, h, i0, i1):
    d, v, ic = [], [], []
    for (i, k), z in g.items():
        if not i0 <= i < i1: continue
        p = np.array([r['p_' + n] for r in z]); y = np.array([r[f'h{h}'] for r in z]); ok = ~np.isnan(p) & ~np.isnan(y)
        if ok.sum() < 4: continue
        hi, lo = y[ok][p[ok] >= .8], y[ok][p[ok] <= .2]
        if len(hi) and len(lo): d.append(i); v.append(hi.mean() - lo.mean()); ic.append(np.corrcoef(p[ok], np.argsort(np.argsort(y[ok])))[0, 1])
    if len(v) < 5: return None
    lo, hi = boot(d, v); return dict(n=len(v), 차=round(float(np.mean(v)), 2), 구간=[round(float(lo), 2), round(float(hi), 2)], 순위상관=round(float(np.nanmean(ic)), 3), 이긴비율=round(float(np.mean(np.array(v) > 0)) * 100))
PER = [('고르기', F0, ISPL), ('밖', ISPL, N)] + [(n, IDX[min((x for x in DATES if x >= d), default=DATES[-1])], N) for n, d in WIN[2:]]
def evs(names, themes=THEMES): return sorted({(k, int(i)) for k in themes for nm in names for i in np.where(once(CACHE[k][0][nm]))[0] if i >= F0})
SETS = {'급락뒤반등': ['a_급락뒤반등'], '폭뒤집힘': ['c_폭뒤집힘'], '급등뒤꺾임(나감)': ['a-_급등뒤꺾임'], '폭무너짐(나감)': ['c-_폭무너짐']}
if __name__ == '__main__':
    out = {}
    for s, nm in SETS.items():
        for grp, th in (('전체', THEMES), ('기술', TECH)):
            rows = panel(evs(nm, th)); g = rank(rows, FN)
            for n in FN:
                for h in (5, 10, 20):
                    for pn, i0, i1 in PER: out[f'{s}|{grp}|{n}|h{h}|{pn}'] = spread(g, n, h, i0, i1)
    # 사건이 아닌 보통 날(10일마다)과 견줌
    rows = panel([(k, i) for k in THEMES for i in range(F0, N, 10)]); g = rank(rows, FN)
    for n in FN:
        for h in (5, 10, 20):
            for pn, i0, i1 in PER: out[f'보통날|전체|{n}|h{h}|{pn}'] = spread(g, n, h, i0, i1)
    json.dump(out, open(os.path.join(os.path.dirname(__file__), 'flow_pick.json'), 'w'), ensure_ascii=False, indent=0)
    for s in list(SETS) + ['보통날']:
        for h in (10, 20):
            print('==', s, '전체', h)
            for n in FN:
                print(f'{n:16s}', ' | '.join(f"{pn} {v['차']:+.2f}[{v['구간'][0]:+.1f},{v['구간'][1]:+.1f}]ic{v['순위상관']:+.2f}" for pn, _, _ in PER if (v := out.get(f'{s}|전체|{n}|h{h}|{pn}'))))
