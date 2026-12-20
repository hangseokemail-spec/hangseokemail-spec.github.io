# 의장 독립 재현 — 연구석 1 추천안 '축60·회전4'를 seat1 코드 없이 다시 짬 (2026-12-20)
# 원칙: 신호 그날 종가 → 다음 장 종가 체결(그다음 날 수익부터), 비용 = 바꾼 양 × COST, 총수익(배당락일 배당 더함).
# 두 가지 몫 처리: (가) 날마다 목표 몫으로 되돌림(seat1 가정) (나) 점검일 사이 몫이 흘러가게 둠(실제 계좌에 가까움).
import json, sys, datetime as dt
import numpy as np
ROOT = '/home/user/hangseokemail-spec.github.io'
COST = float(sys.argv[1]) if len(sys.argv) > 1 else .0005
def load(t):
    d = json.load(open(f'{ROOT}/stock/data/px/{t}.json')); s = str(d['d0']); day = dt.date(int(s[:4]), int(s[4:6]), int(s[6:])); ds = [day]
    for k in d['dd']: ds.append(ds[-1] + dt.timedelta(days=k))
    dv = {}
    for a, v in d.get('dv') or []:
        a = str(a); dv[dt.date(int(a[:4]), int(a[4:6]), int(a[6:]))] = dv.get(a, 0) + v
    return dict(zip(ds, d['c'])), dv
spy, _ = load('SPY'); DATES = [d for d in sorted(spy) if d >= dt.date(2005, 1, 3)]; N = len(DATES); IX = {d: i for i, d in enumerate(DATES)}
def series(t):
    m, dv = load(t); p = np.full(N, np.nan)
    for d, v in m.items():
        if d in IX and v: p[IX[d]] = v
    first = np.argmax(~np.isnan(p))
    for i in range(first + 1, N):
        if np.isnan(p[i]): p[i] = p[i - 1]
    div = np.zeros(N)
    for d, v in dv.items():
        later = [i for i in range(N) if DATES[i] >= d][:1]
        if later and d >= DATES[0]: div[later[0]] += v
    r = np.zeros(N); r[1:] = (p[1:] + div[1:]) / p[:-1] - 1; r[np.isnan(r)] = 0
    tr = np.cumprod(1 + r); tr[np.isnan(p)] = np.nan
    return p, r, tr
AI = 'SMH SOXX IGV XLK QQQ CIBR XLC BOTZ ARKK'.split()
ROT = [t for t in ('SPY DIA IWM XLB XLE XLF XLI XLP XLU XLV XLY EFA EEM VWO VNQ GLD SLV DBC USO ITA TLT IEF LQD TIP HYG COPX URA USMV MTUM QUAL XLRE ICLN GDX').split()]
ALL = sorted(set(ROT + ['SMH', 'QQQ', 'BIL']))
S = {t: series(t) for t in ALL}
def sma(a, n):
    o = np.full(N, np.nan)
    for i in range(n - 1, N):
        w = a[i - n + 1:i + 1]
        if not np.isnan(w).any(): o[i] = w.mean()
    return o
def mom(a, n): o = np.full(N, np.nan); o[n:] = a[n:] / a[:-n] - 1; return o
TR = {t: S[t][2] for t in ALL}; A200 = {t: sma(TR[t], 200) for t in ALL}
M = {n: {t: mom(TR[t], n) for t in ALL} for n in (63, 126, 252)}
FRI = [i == N - 1 or DATES[i + 1].isocalendar()[:2] != DATES[i].isocalendar()[:2] for i in range(N)]   # 그 주 마지막 거래일(보통 금요일)
def run(K=4, hold_rank=8, F=10, axis=('SMH', 'QQQ'), axw=.6, drift=False, cost=COST, start='2006-06-01', fri=False, split=None, only_change=False):
    split = split or {t: 1 / len(axis) for t in axis}
    i0 = next(i for i, d in enumerate(DATES) if d >= dt.date.fromisoformat(start))
    tgt = {'BIL': 1.0}; held = []; W = {}; rets = np.zeros(N); n_chg = np.zeros(N); cur = dict(tgt); pend = None
    hist = []
    for i in range(i0, N):
        # 수익: 오늘 들고 있는 몫(cur)
        rr = sum(w * S[t][1][i] for t, w in cur.items())
        rets[i] = rr
        if drift and rr > -1:
            cur = {t: w * (1 + S[t][1][i]) / (1 + rr) for t, w in cur.items()}
        if pend is not None:   # 어제 신호 → 오늘 종가 체결
            new, k = pend
            turn = sum(abs(new.get(t, 0) - cur.get(t, 0)) for t in set(new) | set(cur))
            rets[i] -= turn * cost; cur = dict(new); n_chg[i] = k; pend = None
        elif not drift:
            pass  # 날마다 목표 몫(cur 그대로 = 되돌림 가정, 비용 0)
        if (not FRI[i]) if fri else ((i - i0) % F): continue
        # 점검일 신호(오늘 종가까지)
        bil12 = M[252]['BIL'][i] if not np.isnan(M[252]['BIL'][i]) else 0
        ax = {}
        for t in axis:
            if np.isnan(A200[t][i]) or np.isnan(M[252][t][i]): ax[t] = 0; continue
            ax[t] = 1. if TR[t][i] > A200[t][i] else (.5 if M[252][t][i] > bil12 else 0.)
        elig = []
        for t in ROT:
            if np.isnan(M[252][t][i]) or np.isnan(A200[t][i]) or np.isnan(M[63][t][i]) or np.isnan(M[126][t][i]): continue
            elig.append(((M[63][t][i] + M[126][t][i] + M[252][t][i]) / 3, t))
        elig.sort(reverse=True); rank = {t: k for k, (_, t) in enumerate(elig)}
        up = {t for t in rank if TR[t][i] > A200[t][i]}
        keep = [t for t in held if t in rank and rank[t] < hold_rank and t in up]
        for _, t in elig:
            if len(keep) >= K: break
            if t in up and t not in keep: keep.append(t)
        k = len(set(keep) ^ set(held)) // 1
        k = max(len([t for t in keep if t not in held]), len([t for t in held if t not in keep]))
        axs = sum(axw * split[t] * ax[t] for t in axis)
        slot = (1 - axs) / K
        new = {}
        for t in axis:
            if ax[t]: new[t] = axw * split[t] * ax[t]
        for t in keep: new[t] = new.get(t, 0) + slot
        if len(keep) < K: new['BIL'] = new.get('BIL', 0) + slot * (K - len(keep))
        k += sum(1 for t in axis if round(ax[t] * 2) != round(W.get(t, -1) * 2))
        W = dict(ax); held = keep
        if (drift and not only_change) or any(abs(new.get(t, 0) - tgt.get(t, 0)) > 1e-9 for t in set(new) | set(tgt)):
            pend = (new, k); tgt = new
        hist.append((DATES[i].isoformat(), {t: round(w, 3) for t, w in new.items()}))
    return rets, n_chg, hist
def st(r, a, z=None):
    i0 = next(i for i, d in enumerate(DATES) if d >= dt.date.fromisoformat(a)); i1 = N if z is None else next(i for i, d in enumerate(DATES) if d > dt.date.fromisoformat(z))
    c = np.cumprod(1 + r[i0:i1]); dd = c / np.maximum.accumulate(np.r_[1, c])[1:] - 1; y = (i1 - i0) / 252
    return round((c[-1] ** (1 / y) - 1) * 100, 1), round(dd.min() * 100, 1)
PER = [('5년', '2021-12-17', None), ('2년', '2024-12-17', None), ('1년', '2025-12-17', None), ('2007~26', '2007-01-03', None),
       ('고르기21~24', '2021-01-04', '2024-12-31'), ('검증25~26', '2025-01-02', None), ('2008', '2007-10-09', '2009-03-09'), ('2020', '2020-02-19', '2020-03-23'), ('2022', '2022-01-03', '2022-10-14')]
if __name__ == '__main__':
    out = {}
    for nm, kw in (('추천 축60·회전4 되돌림', dict()), ('추천 축60·회전4 흘러감', dict(drift=True)), ('예비 축60·회전6 되돌림', dict(K=6)),
                   ('예비 축60·회전6 흘러감', dict(K=6, drift=True)), ('그냥 SPY', None), ('그냥 QQQ', 'QQQ')):
        if kw is None or isinstance(kw, str):
            r = S['SPY' if kw is None else kw][1].copy(); c = np.zeros(N); h = []
        else:
            r, c, h = run(**kw)
        o = {p: st(r, a, z) for p, a, z in PER}
        i7 = next(i for i, d in enumerate(DATES) if d >= dt.date(2007, 1, 3)); o['연 바꿈(2007~26)'] = round(c[i7:].sum() / ((N - i7) / 252), 1)
        if h: o['12/18 목표'] = h[-1]
        out[nm] = o; print(nm, json.dumps(o, ensure_ascii=False))
    json.dump(out, open(f'{ROOT}/core/council/2026-12-20-port-v2/bt/chair_verify{"" if COST == .0005 else "_c15"}.json', 'w'), ensure_ascii=False, indent=1)
