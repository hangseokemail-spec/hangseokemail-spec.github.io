#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""과거 채점 — engine.py 의 판정을 1929년부터 하루씩 그날 알 수 있던 자료로 다시 내고, 나중에 실제로 어떻게 됐는지와 맞춘다.
  python3 core/regime/validate.py --csv <긴 자료 폴더> --out <폴더>
  → history.json(화면의 성적표)·track.json(엔진이 확신에 쓰는 표. 해마다 '그때까지 결과가 나온 것만'으로 만든 판을 따로 둔다)
정답(미래를 보는 값)은 채점에만 쓴다. 표준 라이브러리만."""
import argparse, json, os, random
import engine as E


def outcomes(st, n):
    """하락 국면의 날마다 (결과, 결과가 정해진 날): 1=저점이 먼저 깨짐(반등은 데드캣), 0=회복이 먼저(바닥), None=아직 모름."""
    y, nxt = [(None, None)] * n, (None, None)
    for i in range(n - 2, -1, -1):
        if st[i][0] == 0:
            nxt = (None, None)
        elif st[i + 1][0] == 0:
            nxt = (0, i + 1)
        elif st[i + 1][4] == i + 1:
            nxt = (1, i + 1)
        y[i] = nxt if st[i][0] == 1 else (None, None)
    return y


def enter_down(st, n, H=63):
    """상승 국면의 날마다: H거래일 안에 하락 국면으로 넘어갔나."""
    y, nxt = [None] * n, 10 ** 9
    for i in range(n - 1, -1, -1):
        if st[i][0] == 0:
            y[i] = 1 if nxt - i <= H else (0 if i + H < n else None)
        if i and st[i][0] == 1 and st[i - 1][0] == 0:
            nxt = i
    return y


def mean(v):
    v = list(v)
    return sum(v) / len(v) if v else None


def rnd(v, k=3):
    return None if v is None else round(v, k)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--csv', required=True); ap.add_argument('--out', required=True); a = ap.parse_args()
    spx, data, _ = E.from_csv(a.csv)
    spx, data = E.clean(spx), {k: E.clean(v, k != 'T10Y3M') for k, v in data.items()}
    D, px = [r[0] for r in spx], [r[1] for r in spx]
    n = len(px); ma = E.sma(px, 200); st = E.machine(px, ma)
    O, yt = outcomes(st, n), enter_down(st, n)
    y = [o[0] for o in O]
    R = [None] * 250 + [E.judge(D, px, data, i, st, ma) for i in range(250, n)]
    ID = [None] * 250 + E.names([R[i]['raw'] for i in range(250, n)], [st[i][0] for i in range(250, n)])
    NA = [r and r['n_alarm'] for r in R]
    ep = [0] * n
    for i in range(1, n):
        ep[i] = ep[i - 1] + (st[i][0] == 1 and st[i - 1][0] == 0)
    since = lambda lo: next(i for i in range(250, n) if D[i] >= lo)
    CALL = ('bottom', 'deadcat')
    right = lambda i: (ID[i] == 'deadcat') == bool(y[i])      # 화면에 실제로 붙었을 이름으로 채점한다
    reb = [i for i in range(250, n) if st[i][0] == 1 and st[i][5] and y[i] is not None]

    # 반등 하나(저점 하나)를 한 번으로 센 기록
    legs = {}
    for i in range(250, n):
        if st[i][0] == 1 and st[i][5]:
            legs.setdefault(st[i][4], []).append(i)
    L = []
    for t, k in legs.items():
        g = next((i for i in k if ID[i] in CALL), None)
        b = next((i for i in k if ID[i] == 'bottom'), None)
        L.append(dict(t=t, first=k[0], done=O[k[0]][1], was=None if y[k[0]] is None else CALL[y[k[0]]], g=g, call=g and ID[g], b=b,
                      lag=b and b - t, missed=b and px[b] / px[t] - 1))

    def rallies(lo, cut=n):
        k = [l for l in L if D[l['first']] >= lo and l['was'] and l['done'] < cut]
        c = [l for l in k if l['g']]
        b = [l for l in k if l['b']]
        ok = sorted((l for l in b if l['was'] == 'bottom'), key=lambda l: l['lag'])
        return dict(rallies=len(k), failed=sum(l['was'] == 'deadcat' for l in k), first=len(c), first_right=sum(l['call'] == l['was'] for l in c),
                    always_deadcat=sum(l['was'] == 'deadcat' for l in c), bottom_called=len(b), bottom_right=len(ok),
                    lag=ok[len(ok) // 2]['lag'] if ok else None, missed=rnd(sorted(l['missed'] for l in ok)[len(ok) // 2]) if ok else None)

    # 다시 '사도 되는 장'이 된 날의 값 ÷ 지금 값 - 1 : 기다린 보람
    again, nx = [None] * n, None
    for i in range(n - 1, 249, -1):
        if E.stance(ID[i], NA[i])[0] == 'buy':
            nx = i
        elif nx and NA[i] is not None:
            again[i] = (px[nx] / px[i] - 1, nx)

    def cell(k, cut=n):
        w = [again[i][0] for i in k if again[i] and again[i][1] < cut]
        return dict(days=len(k), events=len({ep[i] for i in k}), up63=rnd(mean(px[i + 63] > px[i] for i in k), 2), dip63=rnd(mean(min(px[i + 1:i + 64]) < px[i] * .95 for i in k), 2),
                    ret63=rnd(mean(px[i + 63] / px[i] - 1 for i in k)), wait=rnd(mean(w)), wait_cheaper=rnd(mean(v < 0 for v in w), 2))

    def table(cut=n):
        k0 = [i for i in range(since('1967'), cut - 63) if NA[i] is not None]
        t = {'all': cell(k0, cut)}
        for g in E.LABEL:
            for lab, big in (('<3', False), ('3+', True)):
                k = [i for i in k0 if ID[i] == g and (NA[i] >= E.STORM) == big]
                if k:
                    t[f'{g}|{lab}'] = cell(k, cut)
        return t

    def top(lo, cut=n):
        k = [i for i in range(since(lo), cut - 63) if st[i][0] == 0 and yt[i] is not None]
        g = [i for i in k if ID[i] == 'top']
        return dict(base=rnd(mean(yt[i] for i in k)), called=len(g), hit=rnd(mean(yt[i] for i in g)), quiet=rnd(mean(yt[i] for i in k if ID[i] == 'up')))

    # 한 달(21거래일) 뒤 이름: 같은 이름이던 날들의 실제 비율(그때까지 결과가 난 것만)
    def trans(cut):
        c = {k: dict.fromkeys(E.LABEL, 1.0) for k in E.LABEL}
        for i in range(250, cut - 21):
            c[ID[i]][ID[i + 21]] += 1
        return {k: {q: round(v / sum(c[k].values()), 4) for q, v in c[k].items()} for k in c}

    def grid(cut):
        g = {}
        for j, a in enumerate(R[250]['alarms']):
            v = sorted(R[i]['alarms'][j]['value'] for i in range(since('1967'), cut) if R[i]['alarms'][j]['value'] is not None)
            g[a['id']] = [v[round(q * (len(v) - 1) / 20)] for q in range(21)] if len(v) > 750 else None
        return g

    def score_at(i, tr):
        r = R[i]
        p = dict(close=px[i], peak=r['peak'], **(dict(trough=r['trough'], recovery_line=r['line']) if r['mode'] else {}))
        return E.scores(dict(price=p, verdict=ID[i], armed=r['armed'], vol20=E.vol20(px, i), vol_day=E.vol_mix(px, i)), tr)

    SC, tr, yr = [], None, None      # 해마다 그 전 해까지의 비율만 알고 매긴 점수(사흘에 하루씩)
    for i in range(since('1967'), n - 21, 3):
        if D[i][:4] != yr:
            yr, tr = D[i][:4], trans(i)
        s = score_at(i, tr)
        SC.append((i, st[i][0], s[0]['score'], s[0]['id'] == ID[i + 21], sum((x['score'] / 100 - (x['id'] == ID[i + 21])) ** 2 for x in s), ID[i] == ID[i + 21]))

    def score_test(lo, cut=n):
        f = lambda k: dict(n=len(k), said=rnd(mean(x[2] / 100 for x in k)), hit=rnd(mean(x[3] for x in k)), brier=rnd(mean(x[4] for x in k), 4), stay=rnd(mean(x[5] for x in k)))
        k = [x for x in SC if D[x[0]] >= lo and x[0] + 21 < cut]
        return dict(all=f(k), bear=f([x for x in k if x[1] == 1]))

    day = lambda i: f"{D[i][:4]}년 {int(D[i][5:7])}월 {int(D[i][8:])}일"
    def SN(cut):
        x = score_test('1967', cut)
        return f"1위로 꼽은 국면이 한 달 뒤 맞은 비율은 {x['all']['hit']:.0%}, 하락 국면에서는 {x['bear']['hit']:.0%}입니다(1967년부터)."

    def vintage(cut):
        """cut 바로 앞 거래일까지 결과가 나온 것만으로 만든 성적표."""
        e, tp = rallies('1967', cut), top('1967', cut)
        bad = [day(l['b']) for l in L if l['b'] and l['was'] == 'deadcat' and l['done'] < cut and D[l['b']] >= '1967'][-3:]
        return dict(made=D[cut - 1], after=table(cut), trans=trans(cut), grid=grid(cut), score_note=SN(cut), top_hit=tp['hit'], up_hit=tp['quiet'], trust=[
            f"1967년 이후 끝난 반등에서 처음 붙인 이름은 {e['first']}번 중 {e['first_right']}번 맞았습니다. 무조건 데드캣이라고 했으면 {e['always_deadcat']}번입니다.",
            f"바닥이라고 부른 {e['bottom_called']}번 가운데 {e['bottom_called'] - e['bottom_right']}번은 저점이 다시 깨졌습니다."] + ([f"가장 최근에 틀린 때는 {', '.join(bad)}입니다."] if bad else []))

    out = dict(first=D[250], last=D[-1], rallies={lo: rallies(lo) for lo in ('1929', '1967', '1992')}, top={lo: top(lo) for lo in ('1967', '1992')}, table=table(), score={lo: score_test(lo) for lo in ('1967', '1992')})
    out['calib'] = {lo: [dict(lo=x, hi=min(z, 1), n=len(k), said=rnd(mean(R[i]['p_low'] for i in k)), was=rnd(mean(y[i] for i in k)))
                         for x, z in ((0, .2), (.2, .35), (.35, .5), (.5, .65), (.65, .8), (.8, 1.01)) for k in [[i for i in reb if D[i] >= lo and x <= R[i]['p_low'] < z]]] for lo in ('1967', '1992')}
    # 같은 자리에서 다른 규칙이라면: 날마다가 아니라 반등마다 — 이름을 처음 붙인 그날 다른 규칙은 뭐라고 했나
    out['compare'] = {}
    for lo in ('1967', '1992'):
        c = [l for l in L if D[l['first']] >= lo and l['was'] and l['g']]
        rule = lambda f: sum(f(l['g']) == l['was'] for l in c)
        k = [i for i in reb if D[i] >= lo and ID[i] in CALL]
        out['compare'][lo] = dict(n=len(c), app=rule(lambda i: ID[i]), ma200=rule(lambda i: 'bottom' if px[i] > ma[i] else 'deadcat'),
                                  half=rule(lambda i: 'bottom' if px[i] - st[i][2] >= .5 * (st[i][1] - st[i][2]) else 'deadcat'), deadcat=rule(lambda i: 'deadcat'),
                                  days=len(k), day_acc=rnd(mean(right(i) for i in k)), brier=rnd(mean((R[i]['p_low'] - y[i]) ** 2 for i in reb if D[i] >= lo), 4))
        random.seed(7)
        b = sorted(mean(v['call'] == v['was'] for v in random.choices(c, k=len(c))) for _ in range(2000))
        out['compare'][lo]['ci'] = [rnd(b[50], 2), rnd(b[1949], 2)]
    # 경보 수별로 1년 안에 -20% 이상 더 빠진 비율: 날마다, 그리고 새로 시작한 때마다(125거래일 넘게 끊긴 뒤)
    low = [min(px[i + 1:i + 251]) / px[i] - 1 if i + 250 < n else None for i in range(n)]
    out['storm'] = []
    for q in ((0, 1), (2, 2), (3, 4)):
        k = [i for i in range(since('1967'), n) if low[i] is not None and NA[i] is not None and q[0] <= NA[i] <= q[1]]
        s0 = [v for u, v in zip([-999] + k, k) if v - u > 125]
        out['storm'].append(dict(alarms=q, days=len(k), bear=rnd(mean(low[i] <= -.2 for i in k)), starts=len(s0), starts_hit=sum(low[i] <= -.2 for i in s0)))
    # 태도를 그대로 따랐다면(배당·이자 없음, 다음 날 종가, 편도 0.05%)
    out['sim'] = {}
    for lo in ('1967', '1992'):
        i0 = since(lo) + 1
        def sim(w):
            eq = pk = pv = 1.0; dd = 0
            for i in range(i0, n):
                v = w(E.stance(ID[i - 1], NA[i - 1]))
                eq *= (1 + v * (px[i] / px[i - 1] - 1)) * (1 - .0005 * abs(v - pv)); pv = v
                pk = max(pk, eq); dd = min(dd, eq / pk - 1)
            return dict(cagr=rnd(eq ** (252 / (n - i0)) - 1, 4), mdd=rnd(dd))
        out['sim'][lo] = dict(hold=sim(lambda s: 1), trim_half=sim(lambda s: .5 if s[1] == 'trim' else 1), only_buy=sim(lambda s: 1 if s[0] == 'buy' else 0))
    i0 = since('1967')
    out['changes_per_year'] = rnd(sum(ID[i] != ID[i - 1] for i in range(i0 + 1, n)) / ((n - i0) / 252), 1)
    out['wrong'] = [dict(call=D[l['b']], trough=D[l['t']], up=rnd(l['missed'])) for l in L if l['b'] and l['was'] == 'deadcat' and D[l['b']] >= '1967']
    out['weekly'] = [[D[i], round(px[i], 1), ID[i], NA[i]] for i in range(i0, n) if i % 5 == 0 or i == n - 1]
    cuts = [i for i in range(since('1980'), n) if D[i][:4] != D[i - 1][:4]] + [n]
    for name, v in (('history', out), ('track', dict(vintages=[vintage(c) for c in cuts]))):
        with open(os.path.join(a.out, name + '.json'), 'w', encoding='utf-8') as f:
            json.dump(v, f, ensure_ascii=False, separators=(',', ':'))
    print(json.dumps({k: v for k, v in out.items() if k not in ('weekly', 'calib')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
