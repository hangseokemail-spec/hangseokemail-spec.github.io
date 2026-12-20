# 의장 시험 5: 수량 원장판 — 아스트라 반론 ③ 반영(목표 몫으로 되돌리는 숨은 거래 금지, 전부/절반만)
# 자리(slot)마다 금액을 들고 가격대로 흘러간다. 점검일(그 주 마지막 거래일) 종가로 판정 → 다음 거래일 종가 체결.
#  - 축 SMH·QQQ: 상태 전부(1)·절반(.5)·0. 1→.5 는 그 자리 절반 팔기, →0 은 전부 팔기. 판 돈은 그 축의 '대체 자리'로(회전 다음 후보 하나, 이미 있으면 그 자산에 더 사기).
#    0→.5·.5→1 은 대체 자리를 절반(0→.5)·전부(→1) 팔아 축을 다시 산다. 대체 자리가 비어 있으면(처음) 다른 자리 손대지 않고 넘어감.
#  - 회전 자리: 순위가 유지선 밖이거나 200일선 아래면 그 자리를 전부 팔고 다음 후보를 전부 산다. 후보가 없으면 BIL.
#    대체 자리가 비어 있으면 가장 큰 축 밖 자리의 절반(BIL이면 전부)으로 축을 산다.
#  - 그 밖에는 수량을 그대로 둔다(되돌리기 없음). 권고 수 = 한 번의 '팔고 사기' 짝 하나.
import chair_verify as c, numpy as np, json, datetime as dt, sys
N = c.N; S = c.S; TR = c.TR; A200 = c.A200; M = c.M; DATES = c.DATES; FRI = c.FRI
def ok(t, i): return not (np.isnan(M[252][t][i]) or np.isnan(A200[t][i]) or np.isnan(M[63][t][i]) or np.isnan(M[126][t][i]))
def run(K=3, hold_rank=6, axw=.8, cost=.0005, start='2006-06-01', axis=('SMH', 'QQQ'), reset=None, fill=False, nosub=False):
    # fill: 네온 ③ — 축이 다시 오를 때 그 축 실제 몫이 규칙 몫보다 10%p 넘게 작으면 가장 큰 축 밖 자리 절반을 떼어 보충
    # nosub: 아스트라 2×2 — 대체 자리 없이 축에서 판 돈을 지금 가장 작은 회전 자리에 더함
    # reset: None(맞추기 없음) | 'q'(분기 첫 점검일) | 'm'(달 첫 점검일) — 모든 자리를 규칙 몫으로 한 번에 맞춤(권고 1로 셈)
    i0 = next(i for i, d in enumerate(DATES) if d >= dt.date.fromisoformat(start))
    slots = None; state = {}; rets = np.zeros(N); n = np.zeros(N); pend = None; eq = 1.0; log = []
    for i in range(i0, N):
        if slots is not None:
            v0 = sum(s['v'] for s in slots.values())
            for s in slots.values():
                if s['a']: s['v'] *= 1 + S[s['a']][1][i]
            v1 = sum(s['v'] for s in slots.values()); rets[i] = v1 / v0 - 1
        if pend:   # 체결: 어제 낸 주문(팔고 사기 짝)
            v = sum(s['v'] for s in slots.values()); traded = 0
            for op in pend:
                kind = op[0]
                if kind == 'swap':     # 자리 전부 바꾸기
                    _, k, new = op; traded += 2 * slots[k]['v']; slots[k]['a'] = new
                elif kind == 'move':   # 자리 k에서 frac 만큼 떼어 자리 j로(j 자산이 없으면 new로 채움)
                    _, k, frac, j, new = op; amt = slots[k]['v'] * frac; slots[k]['v'] -= amt
                    if slots[j]['a'] is None or slots[j]['v'] < 1e-12: slots[j]['a'] = new
                    slots[j]['v'] += amt; traded += 2 * amt
                    if slots[k]['v'] < 1e-12: slots[k]['a'] = None; slots[k]['v'] = 0.
                if kind == 'reset':
                    _, aw, stt = op; tot = sum(s['v'] for s in slots.values()); old = {k: s['v'] for k, s in slots.items()}
                    for t in axis:
                        if stt[t] > 0: slots[t]['a'] = t
                        slots[t]['v'] = aw / len(axis) * stt[t] * tot
                    rest = tot - sum(slots[t]['v'] for t in axis)
                    others = [k for k in slots if k not in axis and slots[k]['a']]
                    for k in slots:
                        if k not in axis: slots[k]['v'] = rest / len(others) if k in others else 0.
                    traded += sum(abs(slots[k]['v'] - old[k]) for k in slots)
                n[i] += 1
            cst = traded * cost / 2 / v   # 편도 거래액 × 비용(바꾼 양 × 0.05%와 같은 뜻)
            for s in slots.values(): s['v'] *= 1 - cst
            rets[i] = (1 + rets[i]) * (1 - cst) - 1; pend = None
        if not FRI[i]: continue
        bil12 = M[252]['BIL'][i] if not np.isnan(M[252]['BIL'][i]) else 0
        elig = sorted([((M[63][t][i] + M[126][t][i] + M[252][t][i]) / 3, t) for t in c.ROT if ok(t, i)], reverse=True)
        rank = {t: k for k, (_, t) in enumerate(elig)}; up = [t for _, t in elig if TR[t][i] > A200[t][i]]
        ax = {}
        for t in axis:
            ax[t] = 0. if not ok(t, i) else (1. if TR[t][i] > A200[t][i] else (.5 if M[252][t][i] > bil12 else 0.))
        if slots is None:   # 첫 판
            slots = {}
            pick = up[:K]
            for t in axis: slots[t] = {'a': t if ax[t] else None, 'v': axw / len(axis) * ax[t]}
            free = 1 - sum(s['v'] for s in slots.values())
            for k in range(K): slots[f'r{k}'] = {'a': pick[k] if k < len(pick) else 'BIL', 'v': free / K}
            for t in axis: slots[f'x{t}'] = {'a': None, 'v': 0.}
            state = dict(ax); continue
        held = {s['a'] for s in slots.values() if s['a']}
        nxt = [t for t in up if t not in held]; ops = []
        def take():
            return nxt.pop(0) if nxt else 'BIL'
        # 회전·대체 자리 교체
        for k, s in slots.items():
            if k in axis or not s['a'] or s['v'] < 1e-12: continue
            a = s['a']
            bad = (a == 'BIL' and nxt) or (a != 'BIL' and (a not in rank or rank[a] >= hold_rank or TR[a][i] <= A200[a][i]))
            if bad:
                new = take()
                if new != a: ops.append(('swap', k, new))
        # 축 상태 변화
        for t in axis:
            o, nw = state[t], ax[t]
            if nw < o:
                frac = 1. if nw == 0 else .5
                if slots[t]['v'] > 1e-12:
                    if nosub:
                        small = min((k for k in slots if k.startswith('r') and slots[k]['a']), key=lambda k: slots[k]['v'])
                        ops.append(('move', t, frac, small, slots[small]['a']))
                    else: ops.append(('move', t, frac, f'x{t}', slots[f'x{t}']['a'] or take()))
            elif nw > o:
                sub = f'x{t}'
                if fill and slots[sub]['v'] > 1e-12:   # 대체 자리를 쓰는 경우에만(비었으면 아래 '가장 큰 자리 절반'이 이미 보충함 — 같은 자리 두 번 덜기 금지)
                    tot = sum(s['v'] for s in slots.values()); proj = slots[t]['v'] + slots[sub]['v'] * (1. if nw == 1 else .5)
                    if proj / tot < axw / len(axis) * nw - .10:
                        big = max((k for k in slots if k not in axis and k != sub and slots[k]['v'] > 1e-12), key=lambda k: slots[k]['v'], default=None)
                        if big: ops.append(('move', big, .5, t, t))
                if slots[sub]['v'] > 1e-12:
                    frac = 1. if nw == 1 else .5
                    ops.append(('move', sub, frac, t, t))
                else:   # 대체 자리가 비었으면(처음·이미 씀) 가장 큰 축 밖 자리에서 절반을 떼어 축을 산다
                    big = max((k for k in slots if k not in axis and slots[k]['v'] > 1e-12), key=lambda k: slots[k]['v'], default=None)
                    if big: ops.append(('move', big, 1. if slots[big]['a'] == 'BIL' else .5, t, t))
            state[t] = nw
        first = DATES[i].month != DATES[max(0, i - 5)].month and (reset == 'm' or (reset == 'q' and DATES[i].month in (1, 4, 7, 10)))
        if reset and first:
            ops.append(('reset', axw, dict(state)))
        if ops: pend = ops; log.append((DATES[i].isoformat(), ops))
    return rets, n, slots, log
if __name__ == '__main__':
    OUT = {}
    for nm, K, hr in (('추천 축80·회전3', 3, 6), ('예비 축80·회전4', 4, 8)):
      for rs in (None, 'q', 'm'):
        for cost in (.0005, .0015):
            nm2 = nm
            axw = .6 if '60' in nm else .8
            r, n, slots, log = run(K=K, hold_rank=hr, axw=axw, cost=cost, reset=rs)
            o = {p: [float(x) for x in c.st(r, a, z)] for p, a, z in c.PER}; o['밖07~20'] = [float(x) for x in c.st(r, '2007-01-03', '2020-12-31')]
            i7 = DATES.index(dt.date(2007, 1, 3)); o['연권고'] = round(float(n[i7:].sum() / ((N - i7) / 252)), 1)
            tot = sum(s['v'] for s in slots.values()); o['12/18 판'] = {k: (s['a'], round(s['v'] / tot * 100, 1)) for k, s in slots.items() if s['v'] > 1e-9}
            o['최대 자산 수'] = None
            OUT[f'{nm}·맞추기{rs or "없음"}·비용{cost*100:.2f}%'] = o
            print(nm, rs, cost, ' | '.join(f'{p} {v[0]}/{v[1]}' for p, v in o.items() if isinstance(v, list)), '권고', o['연권고'], o['12/18 판'] if cost == .0005 else '')
    json.dump(OUT, open('chair_ledger.json', 'w'), ensure_ascii=False, indent=1)
