"""쉬운 파이썬 계좌(느림). SPEC.md의 글을 기본으로 하고, sim.py가 SPEC과 다르거나 SPEC에 없는 곳은 DEV 스위치로 뺐다.

  DEV 값이 모두 'spec' 쪽이면 SPEC대로, 모두 'sim' 쪽이면 sim.py와 거래 하나하나가 같아야 한다(compare.py).
  sim.py를 열기 전에 쓴 원래 판은 sim_blind.py(고치지 않음).
"""
import numpy as np
COST = .001
# 이름: (SPEC대로, sim.py대로, 설명)
DEV = dict(
    sw_run=('sign', 'state', '스위치 7·6의 5거래일: 12개월 부호가 5일 이어짐 / 네 국면 번호가 5일 이어짐(1개월 부호가 바뀌면 다시 셈)'),
    above=('ever', 'top', '선 위에 선 적: 어느 날이든 종가>그날 선 / 최고 종가>오늘의 200일선(exit 0도 97%가 아닌 200일선 자체)'),
    delist=('wait', 'peek', '값이 끊김: 5일 넘게 없으면 정리 / 끊긴 첫날 앞날 4일을 미리 보고 정리'),
    delist_cost=(True, False, '정리할 때 0.1%'),
    half_flag=('own', 'part', 'hold 1의 절반 표시: 따로 / 일부 팔기와 같은 표시(일부 판 자리는 안 줄이고, 줄인 자리는 일부 팔기를 안 함)'),
    off_buy=('no', 'no', '꺼지면 사지 않음'),
    rebuy_amt=('sold', 'target', '되사는 양: 판 만큼 / 목표 비중×pfrac×0.9'),
    add_last=('fill', 'decide', '더 싣기의 기준값: 산 값 / 정한 날 종가로도 갱신(못 사도)'),
    tstop=('after', 'window', 'tstop: SPEC에 없음. 그 뒤 늘 / 그날부터 3일만 봄'),
    free=('plus', 'now', '빈자리: 내일 팔 자리도 셈 / 지금 빈 자리만'),
    warm=(260, 260, '처음 260일은 쉼'),
    cap=(1., .999, '한 번에 쓰는 돈은 현금의 99.9%까지'),
    small=(0., 1., '너무 작은 주문(새것 0.4%, 더 싣기 0.2%)은 버림'),
)
SPEC = {k: v[0] for k, v in DEV.items()}; SIM = {k: v[1] for k, v in DEV.items()}


def switches(L, sw, D):
    """지수 자신의 날짜로 계산해 자료 날짜로 옮긴다(뒤로 채움만)."""
    q = L['q']; T = len(L['d']); br = L['breadth']
    f = lambda x: x.reindex(L['d']).ffill().values
    ma = q.rolling(200).mean(); r12 = f(q / q.shift(252) - 1); r1 = f(q / q.shift(21) - 1); up = f((q > ma).astype(float)) > 0; gap = f(q / ma - 1)
    if sw == 0: return np.ones(T, bool)
    if sw == 1: return up
    if sw == 2: return br > .5
    if sw == 3: return (r12 > 0) | (r1 > .03)
    if sw == 5: return up & (br > .4)
    on = np.ones(T, bool)
    if sw == 4:
        s = True
        for t in range(T):
            if gap[t] < -.03: s = False
            elif gap[t] > .01: s = True
            on[t] = s
        return on
    A = f((q / q.shift(252) - 1 > 0).astype(float)) > 0; B = f((q / q.shift(21) - 1 > 0).astype(float)) > 0
    if D['sw_run'] == 'sign':
        A = ~(r12 < 0) if sw == 7 else ~((r12 < 0) & (r1 < 0)); s = True; run = 1
        for t in range(1, T):
            run = run + 1 if A[t] == A[t - 1] else 1
            if run >= 5: s = bool(A[t])
            on[t] = s
        return on
    name = [(bool(x), bool(y)) for x, y in zip(A, B)]; s = (True, True); run = 0
    for t in range(1, T):
        run = run + 1 if name[t] == name[t - 1] else 1
        if run >= 5: s = name[t]
        on[t] = s != (False, False) if sw == 6 else s[0]
    return on


def simulate(L, g, dev=None, b=None, a=0, mask=None, log=None):
    D = dict(SIM); D.update(dev or {})
    O, C, P, E, vr = L['O'], L['C'], L['P'], L['E'], L['vr']; T = C.shape[1]; b = b or T
    on = switches(L, g['sw'], D); irx = L['irx'] / 100 / 252
    R = [irx] + [np.where(np.isfinite(L[k]), L[k], irx) for k in ('r_spy', 'r_ief', 'r_gld')]
    cash = 1.; where = want = 0; pos = []; plan_new = []; trades = []; Eq = 1.; eq = np.ones(b - a)
    # pos는 자리(칸) 목록: 비면 None
    pos = [None] * int(g['slots'])

    def finish(k, t, px, cost):
        nonlocal cash
        p = pos[k]; v = p['sh'] * px * (1 - cost); cash += v; p['back'] += v
        trades.append((p['ent'], t, p['s'], p['back'] / p['inv'] - 1, p['inv'])); pos[k] = None

    for t in range(a + D['warm'], b):
        # 시가 — 팔기, 그다음 더 싣기·되사기, 그다음 새로 사기
        for k, p in enumerate(pos):
            if p is None or p['order'] >= 0 or not np.isfinite(O[p['s'], t]): continue
            o = float(O[p['s'], t]); fr = -p['order']; p['order'] = 0.
            if fr >= 1: finish(k, t, o, COST)
            else:
                q = p['sh'] * fr; cash += q * o * (1 - COST); p['back'] += q * o * (1 - COST); p['sh'] -= q; p['sold'] = q
        for p in pos:
            if p is None or not p['order']  or p['order'] < 0 or not np.isfinite(O[p['s'], t]): continue
            o = float(O[p['s'], t]); w = p['sold'] * o * (1 + COST) if p['re'] and D['rebuy_amt'] == 'sold' else p['order'] * Eq
            w = min(w, cash * D['cap'])
            if w > .002 * Eq * D['small'] and w > 0:
                p['sh'] += w / o / (1 + COST); cash -= w; p['inv'] += w; p['last'] = o; p['part'] = False
            p['order'] = 0.; p['re'] = False
        for s in plan_new:
            if not np.isfinite(O[s, t]) or None not in pos: continue
            atr = float(P[0, s, t - 1]); w = min(1.6, max(.4, .025 / (atr / float(C[s, t - 1])))) / int(g['slots'])
            u = min(w * g['f0'] * Eq, cash * D['cap'])
            if u < .004 * Eq * D['small'] or u <= 1e-9: continue
            o = float(O[s, t]); cash -= u
            pos[pos.index(None)] = dict(s=s, sh=u / o / (1 + COST), inv=u, back=0., px=o, atr=atr, top=o, last=o, unit=w * g['f0'], full=w, age=0,
                                        part=False, half=False, ent=t, order=0., lp=o, above=False, gone=0, sold=0., re=False)
        plan_new = []
        # 종가 — 둘 곳의 하루 수익을 붙인 뒤, 어제 정한 곳으로 옮긴다
        cash *= 1 + R[where][t]; v = 0.
        for p in pos:
            if p is None: continue
            if np.isfinite(C[p['s'], t]): p['lp'] = float(C[p['s'], t]); p['age'] += 1; p['gone'] = 0
            else: p['gone'] += 1
            v += p['sh'] * p['lp']
            if log is not None: log.append((t, p['s'], p['ent'], p['sh'], p['px']))   # 그날 종가에 들고 있는 주식 수
        Eq = cash + v; eq[t - a] = Eq
        if want != where: cash *= 1 - COST
        where = want; want = (1 if g['pon'] == 1 else 0) if on[t] else int(g['poff'])
        # 판단 — 여기부터는 t일까지의 값만
        free = 0
        for k, p in enumerate(pos):
            if p is None: free += 1; continue
            s = p['s']; c = float(C[s, t])
            if not np.isfinite(c):
                dead = (t + 5 < T and not np.isfinite(C[s, t:t + 5]).any()) if D['delist'] == 'peek' else p['gone'] > 5
                if dead: finish(k, t, p['lp'], COST if D['delist_cost'] else 0.)
                continue
            nh = c > p['top']; p['top'] = top = max(p['top'], c)
            atr, m50, m100, m200, _, _, l20, l50 = (float(P[j, s, t]) for j in range(8)); x = int(g['exit'])
            q = c < p['px'] - g['stop'] * p['atr']
            if x <= 3:
                line = (.97 * m200, m200, m100, m50)[x]; p['above'] |= c > line
                hit = c < line and (x != 1 or m200 < float(P[3, s, t - 20]))
                stood = p['above'] if D['above'] == 'ever' else top > (m200, m200, m100, m50)[x]
                q = q or (hit and (stood or p['age'] > 60))
            elif x in (4, 5, 6): q = q or c < {4: .75, 5: .8, 6: .7}[x] * top
            elif x in (7, 8, 10): q = q or c < top - {7: 5, 8: 8, 10: 10}[x] * atr
            else: q = q or c <= l50
            if g['tstop'] and p['age'] >= g['tstop'] and (D['tstop'] == 'after' or p['age'] < g['tstop'] + 3) and c < p['px']: q = True
            if g['hold'] == 2 and not on[t]: q = True
            if q: p['order'] = -1.; continue
            if on[t]: p['half'] = False
            fl = 'half' if D['half_flag'] == 'own' else 'part'
            if g['hold'] == 1 and not on[t] and not p[fl]:
                p['order'] = -.5; p[fl] = True; continue
            if g['part'] and not p['part'] and p['age'] > 5 and c > p['px']:
                hit = {1: c < m50, 2: c < top - 3 * atr, 3: c <= l20, 4: c > p['px'] + 9 * p['atr'] and top == c, 5: c < .88 * top}[int(g['part'])]
                if hit: p['order'] = -g['pfrac']; p['part'] = True; continue
            if p['part'] and g['rebuy'] == 1 and g['part'] != 4 and nh and on[t]:
                p['order'] = g['pfrac'] * p['full'] * .9; p['re'] = True; continue
            have = p['inv'] / Eq; ad = int(g['add'])
            if ad == 4:
                if p['age'] % (5 * g['addk']) == 0 and on[t] and have < p['full'] - .0005: p['order'] = min(p['unit'], p['full'] - have)
            elif ad and not p['part'] and on[t]:
                mx = p['full'] * (1.8 if ad == 3 else 1)
                go = c > p['last'] + g['addk'] * p['atr'] if ad in (1, 3) else (nh and p['age'] >= 5 * g['addk'])
                if go and have < mx - .0005 and p['sh'] * c / Eq < 2 * mx:
                    p['order'] = min(p['unit'], mx - have)
                    if D['add_last'] == 'decide': p['last'] = c
        if D['free'] == 'plus': free += sum(1 for p in pos if p and p['order'] <= -1)
        if on[t] and free:
            sig = E[int(g['door']), :, t].copy()
            if g['door2'] >= 0: sig |= E[int(g['door2']), :, t]
            have = {p['s'] for p in pos if p}
            ok = [int(s) for s in np.where(sig)[0] if s not in have and (mask is None or mask[s]) and float(P[8, s, t]) >= g['rs'] and float(P[9, s, t]) >= g['cl'] and float(vr[s, t]) <= g['vol']]
            key = {0: lambda s: -P[8, s, t], 1: lambda s: vr[s, t], 3: lambda s: -P[9, s, t]}[int(g['key'])]
            plan_new = sorted(ok, key=key)[:free]     # 같은 값이면 번호가 앞선 것
    return eq, trades
