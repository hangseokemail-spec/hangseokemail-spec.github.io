# 연구석 1 — 'AI 축 + 상대강도 회전' 혼합판. AI 묶음(인프라·활용 ETF) 중 상대강도 상위 n개를 축(몫 cw)으로,
# 나머지 몫은 넓은 ETF 유니버스 회전(seat1_engine.run과 같은 규칙). 축 몫이 빠지면 회전 자리로 넘기거나(core_free='rot') 갈아탈 곳으로.
import numpy as np
from seat1_engine import *
AI = ['SMH', 'SOXX', 'IGV', 'XLK', 'QQQ', 'CIBR', 'XLC', 'BOTZ', 'ARKK']
def run2(cn=2, cw=.5, crule='sma', cscore='a3612', score_k='k13612', K=6, buf=2, filt='sma', F=5, fb='BIL', core_free='rot', cost=.0005,
         grp=None, fixed=None, uni='dedup'):
    grp = grp or AI
    U = [t for t in (U_LONG if uni == 'long' else U_DEDUP) if t not in grp]
    T = list(dict.fromkeys(grp + U)) + ['BIL', 'SHY', 'DEF']; ti = {t: j for j, t in enumerate(T)}
    Rm = np.vstack([R[t] for t in T[:-3]] + [R['BIL'], R['SHY'], DEF])
    TWm = {t: tw(t, -.03) for t in grp}
    W = np.zeros((len(T), N)); core = []; sel = {}; i0 = D('2006-06-01'); ev = np.zeros(N); cu = {}; pcu = {}; psel = {}; pfb = None
    for i in range(i0, N):
        reb = (i - i0) % F == 0
        if reb:
            if fixed: core = [t for t in fixed if not np.isnan(SMA200[t][i])]
            else:
                ce = sorted([(score(cscore, t, i), t) for t in grp if not np.isnan(M[252][t][i]) and not np.isnan(SMA200[t][i])], reverse=True)
                rk = {t: k for k, (_, t) in enumerate(ce)}; nc = [t for t in core if t in rk and rk[t] < cn + 1]
                for _, t in ce:
                    if len(nc) >= cn: break
                    if t not in nc: nc.append(t)
                core = nc
            elig = []
            for t in U:
                if np.isnan(M[252][t][i]) or np.isnan(SMA200[t][i]): continue
                a = TRI[t][i] > SMA200[t][i]; b = M[252][t][i] > CASH12[i]
                u = {'sma': 1. if a else 0., 'sma12': 1. if (a and b) else 0., 'half': 1. if (a and b) else (.5 if (a or b) else 0.), 'none': 1.}[filt]
                if u > 0: elig.append((score(score_k, t, i), t, u))
            elig.sort(reverse=True); rank = {t: k for k, (_, t, _) in enumerate(elig)}; uu = {t: u for _, t, u in elig}
            new = {t: uu[t] for t in sel if t in rank and rank[t] < K + buf}
            for _, t, u in elig:
                if len(new) >= K: break
                if t not in new: new[t] = u
            sel = new
        w = np.zeros(len(T)); freed = 0.
        per = cw / max(len(core), 1) if core else 0.
        for t in core:
            if crule == 'sma':
                if reb or t not in cu:
                    a = TRI[t][i] > SMA200[t][i]; b = M[252][t][i] > CASH12[i]; cu[t] = 1. if a else (.5 if b else 0.)
                u = cu[t]
            elif crule == 'fast':
                u = TWm[t][i] * (.5 if TRI[t][i] < SMA200[t][i] else 1.)
            elif crule == 'fastsma':  # 빠른 출구는 반 몫만 덜고, 200일선 아래면 나머지 반도
                u = (.5 + .5 * TWm[t][i]) * (1. if TRI[t][i] >= SMA200[t][i] else (TWm[t][i] * .5))
            else: u = 1.
            w[ti[t]] = per * u; freed += per * (1 - u); cu[t] = u
        if not core: freed += cw
        rw = (1 - cw) / K
        for t, u in sel.items(): w[ti[t]] += rw * u
        free_rot = (1 - cw) - sum(rw * u for u in sel.values())
        if core_free == 'rot' and sel:
            n = len(sel);
            for t in sel: w[ti[t]] += freed / n
            freed = 0.
        free = freed + free_rot
        if free > 1e-9:
            if fb == 'BIL': w[ti['BIL']] += free
            elif fb == 'SHY': w[ti['SHY']] += free
            elif fb == 'DEFX': w[ti['DEF'] if DEFI[i] >= DEF200[i] else ti['SHY']] += free
            elif fb == 'DEFC':
                cap = .3 if CRISIS[i] else (.2 if BEAR[i] else 0.); b = min(free, cap); w[ti['SHY']] += b; w[ti['DEF']] += free - b
        # 권고 수(한 종목 전부/절반 바꾸기 = 1): 축 몫 바뀐 종목 수 + 회전 들고남 max(넣음, 뺌) + 몫 크기 바뀜 + 갈아탈 곳 종류 바뀜
        ccur = {t: cu.get(t, 0) for t in core}; e = 0
        keys = set(ccur) | set(pcu); e += sum(1 for t in keys if abs(ccur.get(t, 0) - pcu.get(t, 0)) > 1e-9)
        add = [t for t in sel if t not in psel]; rem = [t for t in psel if t not in sel]; e += max(len(add), len(rem))
        e += sum(1 for t in sel if t in psel and sel[t] != psel[t])
        fk = int(np.argmax(w[-3:])) if w[-3:].sum() > 1e-9 else None
        if fk != pfb and pfb is not None and fk is not None: e += 1
        ev[i] = e; pcu, psel, pfb = ccur, dict(sel), fk
        W[:, i] = w
    Wl = np.c_[np.zeros((len(T), 2)), W[:, :-2]]; d = np.diff(np.c_[np.zeros((len(T), 1)), Wl], axis=1)
    r = (Wl * Rm).sum(0) - np.abs(d).sum(0) * cost
    cnt = ev; cnt[:i0 + 3] = 0
    return r, cnt, W, T
if __name__ == '__main__':
    import time
    for kw in [dict(), dict(crule='fast'), dict(crule='fastsma'), dict(fixed=['SMH', 'QQQ']), dict(cn=1, cw=.4), dict(cw=.6, K=5), dict(core_free='fb', fb='DEFX')]:
        t0 = time.time(); r, c, W, T = run2(**kw); o = report(r, c); print(kw, round(time.time() - t0, 2))
        print('  ', {k: (v['CAGR'], v['MDD'], v['포착'], v['바꿈연']) if isinstance(v, dict) else v for k, v in o.items()})
