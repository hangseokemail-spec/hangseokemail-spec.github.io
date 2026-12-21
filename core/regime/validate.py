#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""과거 채점 — engine.py 의 판정을 1929년부터 하루씩 그날 자료만으로 다시 내고, 나중에 실제로 어떻게 됐는지와 맞춘다.
  python3 validate.py --csv <긴 자료 폴더> --out <폴더>   → validation.json
정답(미래를 보는 값)은 채점에만 쓴다. 표준 라이브러리만."""
import argparse, json, math, os, random
import engine as E


def outcomes(st, n):
    """하락 국면의 날마다: 1=저점이 먼저 깨짐(반등은 데드캣), 0=회복이 먼저(바닥), None=아직 모름."""
    y, nxt = [None] * n, None
    for i in range(n - 2, -1, -1):
        if st[i][0] == 0:
            nxt = None
        elif st[i + 1][0] == 0:
            nxt = 0
        elif st[i + 1][4] == i + 1:
            nxt = 1
        y[i] = nxt if st[i][0] == 1 else None
    return y


def enter_down(st, n, H=63):
    y = [None] * n
    nxt = 10 ** 9
    for i in range(n - 1, -1, -1):
        if st[i][0] == 0:
            y[i] = 1 if nxt - i <= H else (0 if i + H < n else None)
        if i and st[i][0] == 1 and st[i - 1][0] == 0:
            nxt = i
    return y


def auc(y, q):
    s = sorted(zip(q, y)); r = {}; i = 0
    n1 = sum(y); n0 = len(y) - n1
    tot = 0.0
    while i < len(s):
        j = i
        while j < len(s) and s[j][0] == s[i][0]:
            j += 1
        tot += sum(v for _, v in s[i:j]) * (i + j + 1) / 2
        i = j
    return (tot - n1 * (n1 + 1) / 2) / (n1 * n0) if n1 and n0 else None


def mean(v):
    v = list(v)
    return sum(v) / len(v) if v else None


def rnd(v, k=3):
    return None if v is None else round(v, k)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--csv', required=True); ap.add_argument('--out', required=True); a = ap.parse_args()
    spx, data, _ = E.from_csv(a.csv)
    D, px = [r[0] for r in spx], [r[1] for r in spx]
    n = len(px); ma = E.sma(px, 200); st = E.machine(px, ma)
    y, yt = outcomes(st, n), enter_down(st, n)
    R = [E.judge(D, px, data, i, st, ma) if i >= 250 else None for i in range(n)]
    nm = E.names([R[i]['raw'] for i in range(250, n)], [st[i][0] for i in range(250, n)])
    for i in range(250, n):
        R[i]['id'] = nm[i - 250]
    ep = [0] * n
    for i in range(1, n):
        ep[i] = ep[i - 1] + (1 if st[i][0] == 1 and st[i - 1][0] == 0 else 0)
    out = dict(first=D[250], last=D[-1], episodes=ep[-1])
    reb = [i for i in range(250, n) if st[i][0] == 1 and st[i][5] and y[i] is not None]
    bins = [(0, .2), (.2, .35), (.35, .5), (.5, .65), (.65, .8), (.8, 1.01)]
    out['calib'] = {}
    for lab, lo in (('1929', '1929'), ('1967', '1967'), ('1992', '1992')):
        out['calib'][lab] = [dict(lo=x, hi=min(z, 1), n=len(k), ep=len({ep[i] for i in k}), said=rnd(mean(R[i]['p_low'] for i in k)), was=rnd(mean(y[i] for i in k)))
                             for x, z in bins for k in [[i for i in reb if D[i] >= lo and x <= R[i]['p_low'] < z]]]
    # 날 단위 점수와 견줄 방법들
    def score(k, f):
        c = [i for i in k if f(i) is not None]
        return dict(n=len(c), acc=rnd(mean((f(i) > .5) == bool(y[i]) for i in c)))
    out['compare'] = {}
    for lo in ('1967', '1992'):
        k = [i for i in reb if D[i] >= lo]
        named = [i for i in k if R[i]['id'] in ('bottom', 'deadcat')]
        Q = [R[i]['p_low'] for i in k]; Y = [y[i] for i in k]
        half = lambda i: 0.0 if (px[i] - st[i][2]) >= 0.5 * (st[i][1] - st[i][2]) else 1.0
        out['compare'][lo] = dict(
            days=len(k), base=rnd(mean(Y)), auc=rnd(auc(Y, Q)), brier=rnd(mean((q - v) ** 2 for q, v in zip(Q, Y)), 4),
            brier_pos=rnd(mean((R[i]['p_pos'] - y[i]) ** 2 for i in k), 4), brier_base=rnd(mean((mean(Y) - v) ** 2 for v in Y), 4),
            named=dict(share=rnd(len(named) / len(k)), acc=score(named, lambda i: R[i]['p_low'])['acc'],
                       bottom=dict(n=len([i for i in named if R[i]['id'] == 'bottom']), acc=rnd(mean(1 - y[i] for i in named if R[i]['id'] == 'bottom'))),
                       deadcat=dict(n=len([i for i in named if R[i]['id'] == 'deadcat']), acc=rnd(mean(y[i] for i in named if R[i]['id'] == 'deadcat')))),
            always_bottom=score(k, lambda i: 0.0)['acc'], always_bottom_named=score(named, lambda i: 0.0)['acc'], half_rule=score(k, half)['acc'],
            ma200_rule=score(k, lambda i: 0.0 if px[i] > ma[i] else 1.0)['acc'],
            half_on_named=score(named, half)['acc'], ma200_on_named=score(named, lambda i: 0.0 if px[i] > ma[i] else 1.0)['acc'])
    # 사건 단위: 저점 하나마다 '처음 이름을 붙인 날'이 맞았나
    legs = {}
    for i in range(250, n):
        if st[i][0] == 1 and st[i][5]:
            legs.setdefault(st[i][4], []).append(i)
    L = []
    for t, k in legs.items():
        g = [i for i in k if R[i]['id'] in ('bottom', 'deadcat')]
        fb = next((i for i in k if R[i]['id'] == 'bottom'), None)
        L.append(dict(trough=D[t], first=D[k[0]], dd=rnd(px[t] / st[t][1] - 1), max_up=rnd(max(px[i] for i in k) / px[t] - 1),
                      was=None if y[k[0]] is None else ('deadcat' if y[k[0]] else 'bottom'), call=R[g[0]]['id'] if g else None, call_date=D[g[0]] if g else None,
                      bottom_call=D[fb] if fb else None, lag=(fb - t) if fb else None, missed=rnd(px[fb] / px[t] - 1) if fb else None))
    out['legs'] = [l for l in L if l['first'] >= '1967']
    for lo in ('1929', '1967', '1992'):
        k = [l for l in L if l['first'] >= lo and l['was']]
        b = [l for l in k if l['bottom_call']]
        real = [l for l in k if l['was'] == 'bottom']
        out.setdefault('events', {})[lo] = dict(rallies=len(k), failed=len([l for l in k if l['was'] == 'deadcat']),
            first_call_n=len([l for l in k if l['call']]), always_deadcat=rnd(mean(l['was'] == 'deadcat' for l in k if l['call'])), first_call_acc=rnd(mean(l['call'] == l['was'] for l in k if l['call'])),
            bottom_called=len(b), bottom_true=len([l for l in b if l['was'] == 'bottom']), bottoms=len(real),
            bottoms_caught=len([l for l in real if l['bottom_call']]),
            lag=sorted(l['lag'] for l in b if l['was'] == 'bottom')[len([l for l in b if l['was'] == 'bottom']) // 2],
            missed=rnd(sorted(l['missed'] for l in b if l['was'] == 'bottom')[len([l for l in b if l['was'] == 'bottom']) // 2]))
    # 상승 국면의 고점 경계
    out['top'] = {}
    for lo in ('1967', '1992'):
        k = [i for i in range(250, n) if R[i]['p_top'] is not None and yt[i] is not None and D[i] >= lo]
        g = [i for i in k if R[i]['id'] == 'top']
        out['top'][lo] = dict(base=rnd(mean(yt[i] for i in k)), called=len(g), hit=rnd(mean(yt[i] for i in g)), quiet=rnd(mean(yt[i] for i in k if R[i]['id'] == 'up')),
                              bins=[dict(lo=x, hi=min(z, 1), n=len(q), was=rnd(mean(yt[i] for i in q))) for x, z in ((0, .1), (.1, .25), (.25, .5), (.5, 1.01)) for q in [[i for i in k if x <= R[i]['p_top'] < z]]])
    # 매크로 날씨: 경보 수별로 1년 안에 -20% 이상 더 빠진 비율
    out['storm'] = {}
    lowf = [min(px[i + 1:i + 251]) / px[i] - 1 if i + 250 < n else None for i in range(n)]
    for lo, hi in (('1967', '1992'), ('1992', '2099'), ('1967', '2099')):
        row = []
        for q in ((0, 1), (2, 2), (3, 4)):
            k = [i for i in range(250, n) if lo <= D[i] < hi and lowf[i] is not None and R[i]['n_alarm'] is not None and q[0] <= R[i]['n_alarm'] <= q[1]]
            c = 1 if k else 0
            for u, v in zip(k, k[1:]):
                c += v - u > 125
            starts = [k[0]] + [v for u, v in zip(k, k[1:]) if v - u > 125] if k else []
            row.append(dict(alarms=q, days=len(k), events=c, events_hit=sum(lowf[i] <= -.2 for i in starts), bear=rnd(mean(lowf[i] <= -.20 for i in k))))
        out['storm'][lo + '-' + hi] = row
    # 지금과 닮은 날
    r = R[-1]
    if r['mode'] and r['armed']:
        k = [i for i in reb if D[i] >= '1967' and abs(R[i]['p_low'] - r['p_low']) <= .06]
        out['like_now'] = dict(days=len(k), episodes=len({ep[i] for i in k}), low_broke=rnd(mean(y[i] for i in k)))
    # 이름별 그 뒤 — 매수·매도 신호로 쓸 수 있나(통합 PB용)
    out['after'] = {}
    for lo in ('1967', '1992'):
        t = {}
        for h in (63, 126, 250):
            allk = [i for i in range(250, n - h) if D[i] >= lo]
            row = dict(base=dict(up=rnd(mean(px[i + h] > px[i] for i in allk)), ret=rnd(mean(px[i + h] / px[i] - 1 for i in allk))))
            for g, f in [(x, (lambda i, x=x: R[i]['id'] == x)) for x in E.LABEL] + [('alarm01', lambda i: (R[i]['n_alarm'] or 0) <= 1), ('alarm2', lambda i: R[i]['n_alarm'] == 2), ('alarm34', lambda i: (R[i]['n_alarm'] or 0) >= 3)]:
                k = [i for i in allk if f(i)]
                row[g] = dict(n=len(k), ep=len({ep[i] for i in k}), up=rnd(mean(px[i + h] > px[i] for i in k)), ret=rnd(mean(px[i + h] / px[i] - 1 for i in k)))
            t[h] = row
        def sim(on):
            eq = pk = 1.0; dd = 0; prev = 1; sw = 0; days = 0
            for i in range(251, n):
                if D[i] < lo:
                    continue
                w = 1 if on(i - 1) else 0
                eq *= (1 + w * (px[i] / px[i - 1] - 1)) * (1 - .0005 * abs(w - prev)); sw += w != prev; prev = w; days += 1
                pk = max(pk, eq); dd = min(dd, eq / pk - 1)
            return dict(cagr=rnd(eq ** (252 / days) - 1), mdd=rnd(dd), switches=sw)
        t['hold'] = sim(lambda i: True); t['ma200'] = sim(lambda i: px[i] > ma[i]); t['no_down'] = sim(lambda i: R[i]['id'] not in ('down', 'deadcat'))
        t['alarm<3'] = sim(lambda i: (R[i]['n_alarm'] or 0) < 3); t['alarm<2'] = sim(lambda i: (R[i]['n_alarm'] or 0) < 2)
        out['after'][lo] = t
    # 엔진이 태도와 확신에 쓰는 작은 표: 이름 × 경보 3개 이상 여부 → 석 달 뒤 올라 있던 비율, 석 달 안에 5% 싸게 살 수 있던 비율
    k0 = [i for i in range(250, n - 63) if D[i] >= '1967']
    cell = lambda k: dict(days=len(k), events=len({ep[i] for i in k}), up63=rnd(mean(px[i + 63] > px[i] for i in k), 2), dip63=rnd(mean(min(px[i + 1:i + 64]) < px[i] * .95 for i in k), 2),
                          ret63=rnd(mean(px[i + 63] / px[i] - 1 for i in k)))
    tb = {'all': cell(k0)}
    for g in E.LABEL:
        for lab, big in (('<3', False), ('3+', True)):
            k = [i for i in k0 if R[i]['id'] == g and ((R[i]['n_alarm'] or 0) >= 3) == big]
            if k:
                tb[f'{g}|{lab}'] = cell(k)
    out['table'] = tb
    ch = [i for i in range(251, n) if D[i] >= '1967' and R[i]['id'] != R[i - 1]['id']]
    out['changes_per_year'] = rnd(len(ch) / (len([i for i in range(n) if D[i] >= '1967']) / 252), 1)
    # 표본 흔들림: 하락 국면(사건) 단위로 다시 뽑기
    random.seed(7); g = {}
    for i in reb:
        if D[i] >= '1967' and R[i]['id'] in ('bottom', 'deadcat'):
            g.setdefault(ep[i], []).append((R[i]['p_low'] > .5) == bool(y[i]))
    ks = list(g); b = sorted(mean(v for e in (random.choice(ks) for _ in ks) for v in g[e]) for _ in range(1000))
    out['named_ci'] = [rnd(b[25]), rnd(b[974])]
    # 지도용 역사(주간)
    out['weekly'] = [[D[i], round(px[i], 1), R[i]['id'], R[i]['n_alarm']] for i in range(250, n) if D[i] >= '1967' and (i % 5 == 0 or i == n - 1)]
    with open(os.path.join(a.out, 'history.json'), 'w', encoding='utf-8') as f:      # 화면이 읽는 성적표(지도·보정·비교)
        json.dump({k: out[k] for k in ('last', 'weekly', 'calib', 'compare', 'events', 'top', 'storm', 'table', 'named_ci', 'legs', 'changes_per_year', 'after')}, f, ensure_ascii=False, separators=(',', ':'))
    c, e = out['compare']['1967'], out['events']['1992']
    track = dict(made=D[-1], after=tb, top_hit=out['top']['1967']['hit'], up_hit=out['top']['1967']['quiet'], trust=[
        f"1967년 이후 반등 중이던 날 가운데 바닥·데드캣이라고 이름 붙인 날의 {int(c['named']['acc'] * 100 + .5)}%가 맞았습니다. 무조건 바닥이라고 했을 때는 {c['always_bottom_named']:.0%}입니다.",
        f"반등 하나를 한 번으로 세면 훨씬 어렵습니다. 1992년 이후 처음 붙인 이름은 {e['first_call_n']}번 중 {round(e['first_call_acc'] * e['first_call_n'])}번 맞아, 무조건 데드캣이라고 한 것과 비슷했습니다.",
        '바닥이라고 했다가 저점이 깨진 최근 사례는 ' + ', '.join(f"{l['bottom_call'][:4]}년 {int(l['bottom_call'][5:7])}월 {int(l['bottom_call'][8:])}일" for l in [l for l in out['legs'] if l['was'] == 'deadcat' and l['bottom_call']][-3:]) + '입니다.'])
    with open(os.path.join(a.out, 'track.json'), 'w', encoding='utf-8') as f:
        json.dump(track, f, ensure_ascii=False, indent=1)
    with open(os.path.join(a.out, 'validation.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    print(json.dumps({k: v for k, v in out.items() if k not in ('legs', 'weekly', 'calib', 'storm', 'top')}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
