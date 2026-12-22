"""SPEC.md만 보고 따로 짠 계좌(느린 쉬운 파이썬). sim.py를 열기 전에 쓴 것이 blind=True(기본 AMB) 판이다.

SPEC에 없어서 짐작해야 했던 곳은 모두 AMB(모호) 사전에 이름을 붙여 모았다. sim.py와 견준 뒤에도
원래 짐작은 지우지 않고, 견줄 때만 값을 바꿔 넣는다(compare.py).
"""
import numpy as np

# SPEC에 적혀 있지 않아 짐작한 것 — 짐작값이 blind 판
AMB = dict(
    size_equity='close',      # 새로 살 때 목표 금액의 바탕: 전날 종가 계좌('close') / 그날 시가 계좌('open')
    cash_rate=True,           # 현금은 단기금리(IRX/252)를 받나
    park_cost=True,           # 둘 곳을 옮길 때도 0.1%를 내나
    tstop='loss',             # tstop일이 지났는데 산 값 아래면 판다
    stop_life='always',       # 첫 손절은 끝까지 산다
    part_rearm=True,          # 되산 뒤에는 다시 일부 팔 수 있다
    add_when_off=False,       # 시장이 꺼지면 더 싣지도 않는다
    sell_day_reentry=False,   # 파는 주문이 걸린 종목은 그날 다시 사지 않는다
    half_once=True,           # hold 1은 꺼지는 동안 한 번만 절반
)
COST = 0.001


def switch(sw, L):
    """날마다 켬(True)/끔. t일 종가까지만 쓴다."""
    g = L['gspc']; br = L['breadth']; T = len(g)
    if sw == 0:
        return np.ones(T, bool)
    ma = np.full(T, np.nan)
    for t in range(199, T):
        ma[t] = g[t - 199:t + 1].mean()
    r12 = np.full(T, np.nan); r1 = np.full(T, np.nan)
    r12[252:] = g[252:] / g[:-252] - 1; r1[21:] = g[21:] / g[:-21] - 1
    raw = {1: g > ma, 2: br > .5, 3: (r12 > 0) | (r1 > .03), 5: (g > ma) & (br > .4),
           6: ~((r12 < 0) & (r1 < 0)), 7: ~(r12 < 0)}
    if sw == 4:
        on = np.ones(T, bool); s = True
        for t in range(T):
            if np.isfinite(ma[t]):
                if s and g[t] < .97 * ma[t]: s = False
                elif not s and g[t] > 1.01 * ma[t]: s = True
            on[t] = s
        return on
    x = raw[sw]
    if sw in (6, 7):
        on = np.ones(T, bool); s = True; run = 0
        for t in range(T):
            run = run + 1 if x[t] != s else 0
            if run >= 5: s = bool(x[t]); run = 0
            on[t] = s
        return on
    return x


def simulate(L, g, a, b, mask=None, amb=None):
    """a일부터 b일 앞까지. 돌려주는 것: 날마다 계좌, 거래 목록[(산 날, 판 날, 종목, 손익, 넣은 돈)]"""
    A = dict(AMB); A.update(amb or {})
    O, C, P, E, vr = L['O'], L['C'], L['P'], L['E'], L['vr']
    on = switch(g['sw'], L)
    # 둘 곳의 날마다 수익(종가에서 종가)
    park_ret = [L['irx'] / 100 / 252 if A['cash_rate'] else np.zeros(C.shape[1]), L['r_spy'], L['r_ief'], L['r_gld']]
    cash = 1.0; where = 0; want = 0
    pos = {}; orders_sell = {}; orders_buy = []   # orders_sell[s] = 팔 몫(지금 주식 수의), orders_buy = [(s, 목표 비중 몫, 새것?)]
    eq = np.full(C.shape[1], np.nan); trades = []; prev_eq = 1.0

    def mark(p, s, t):
        return p['sh'] * p['last']

    def close_(s, px, t):
        nonlocal cash
        p = pos.pop(s); v = p['sh'] * px * (1 - COST); cash += v; p['got'] += v
        trades.append((p['day'], t, s, p['got'] - p['paid'], p['paid']))

    for t in range(a, b):
        # ── 시가: 어제 종가에서 정한 주문
        base = prev_eq
        for s in list(orders_sell):
            if s not in pos: orders_sell.pop(s); continue
            if np.isfinite(O[s, t]):
                fr = orders_sell.pop(s); p = pos[s]
                if fr >= 1: close_(s, float(O[s, t]), t)
                else:
                    q = p['sh'] * fr; v = q * O[s, t] * (1 - COST); cash += v; p['got'] += v; p['sh'] -= q; p['sold'] = q
        for s, fr, new, tw in orders_buy:
            if not np.isfinite(O[s, t]): continue
            if new and (s in pos or len(pos) >= g['slots']): continue
            if not new and s not in pos: continue
            px = float(O[s, t])
            if fr == 're':
                money = pos[s]['sold'] * px * (1 + COST)
            else:
                money = base * tw * fr
            money = min(money, cash)
            if money <= 1e-9: continue
            sh = money / (px * (1 + COST)); cash -= money
            if new:
                at = float(P[0, s, t - 1])
                pos[s] = dict(sh=sh, paid=money, got=0., day=t, buy=px, lastbuy=px, lastday=t, stop=px - g['stop'] * at, top=px,
                              tw=tw, filled=fr, above=False, parted=False, sold=0., last=px, miss=0, halved=False)
            else:
                p = pos[s]; p['sh'] += sh; p['paid'] += money
                if fr == 're': p['sold'] = 0.; p['parted'] = not A['part_rearm']
                else: p['filled'] += fr; p['lastbuy'] = px; p['lastday'] = t
        orders_buy = []
        # ── 종가: 값 매기기, 둘 곳
        r = park_ret[where][t]; cash *= 1 + (r if np.isfinite(r) else 0.)
        if want != where:
            if A['park_cost']: cash *= 1 - COST
            where = want
        for s in list(pos):
            p = pos[s]
            if np.isfinite(C[s, t]): p['last'] = float(C[s, t]); p['miss'] = 0
            else:
                p['miss'] += 1
                if p['miss'] > 5: orders_sell.pop(s, None); close_(s, p['last'], t)
        eq[t] = cash + sum(p['sh'] * p['last'] for p in pos.values()); prev_eq = eq[t]
        # ── 판단
        want = g['pon'] if on[t] else g['poff']
        for s, p in pos.items():
            c = C[s, t]
            if not np.isfinite(c) or s in orders_sell: continue
            at, m50, m100, m200, hh, h20, l20, l50 = [P[k, s, t] for k in range(8)]
            newhigh = c > p['top']; p['top'] = max(p['top'], c); top = p['top']; n = t - p['day']
            x = g['exit']; out = c < p['stop']
            if x <= 3:
                line = [.97 * m200, m200, m100, m50][x]
                if c > line: p['above'] = True
                hit = c < line and (x != 1 or m200 < P[3, s, t - 20])
                if hit and (p['above'] or n > 60): out = True
            elif x in (4, 5, 6): out |= c < top * (1 - {4: .25, 5: .20, 6: .30}[x])
            elif x in (7, 8, 10): out |= c < top - {7: 5, 8: 8, 10: 10}[x] * at
            else: out |= c <= l50
            if g['tstop'] and n >= g['tstop'] and c < p['buy']: out = True
            if not on[t] and g['hold'] == 2: out = True
            if out: orders_sell[s] = 1.; continue
            if on[t]: p['halved'] = False
            elif g['hold'] == 1 and not p['halved']:
                orders_sell[s] = .5; p['halved'] = True; continue
            if g['part'] and not p['parted'] and n > 5 and c > p['buy']:
                k = g['part']
                h = {1: c < m50, 2: c < top - 3 * at, 3: c <= l20, 4: newhigh and c > p['buy'] + 9 * at, 5: c < top * .88}[k]
                if h: orders_sell[s] = g['pfrac']; p['parted'] = True; continue
            if g['rebuy'] and p['parted'] and p['sold'] > 0 and newhigh and (on[t] or A['add_when_off']):
                orders_buy.append((s, 're', False, p['tw'])); continue
            lim = 1.8 if g['add'] == 3 else 1.
            if g['add'] and p['filled'] < lim - 1e-9 and (on[t] or A['add_when_off']):
                k = g['add']; d = t - p['lastday']
                h = c > p['lastbuy'] + g['addk'] * at if k in (1, 3) else (d >= 5 * g['addk'] and (newhigh or k == 4))
                if h: orders_buy.append((s, min(g['f0'], lim - p['filled']), False, p['tw']))
        # 새로 살 것
        free = g['slots'] - len(pos) + sum(1 for v in orders_sell.values() if v >= 1)
        if on[t] and free > 0 and t + 1 < b:
            sig = E[g['door'], :, t].copy()
            if g['door2'] >= 0: sig |= E[g['door2'], :, t]
            cand = [s for s in np.where(sig)[0] if s not in pos and P[8, s, t] >= g['rs'] and (not g['cl'] or P[9, s, t] >= g['cl'])
                    and (mask is None or mask[s])]
            k = {0: lambda s: -P[8, s, t], 1: lambda s: vr[s, t], 3: lambda s: -P[9, s, t]}[g['key']]
            for s in sorted(cand, key=k)[:free]:
                v = P[0, s, t] / C[s, t]
                w = (min(1.6, max(.4, .025 / v)) if g['vol'] else 1.) / g['slots']
                orders_buy.append((s, g['f0'], True, float(w)))
    return eq, trades
