#!/usr/bin/env python3
"""두 자리가 센 것과 기계가 잰 것을 합쳐 판정한다: 판정.py <count-a> <count-b> <기계.json> <key.json> <나갈 tells.json>"""
import json, sys, re, os
from math import comb
A, B, M, K, O = sys.argv[1:]
rd = lambda p: {d['g']: d for d in map(json.loads, open(p))}
a, b, m, key = rd(A), rd(B), json.load(open(M)), json.load(open(K))
G = {'c': 'claude', 'p': 'public_ai', 'h': 'human_good', 'n': 'human_plain'}
rule = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '규칙.md'), encoding='utf-8').read()
T = re.findall(r'^\| ([a-z-]+) \| ([^|]+) \| ([^|]+) \| (눈|기계) \|$', rule, re.M)
NOT = {'n04', 'n12'}  # 첫 화면에 제목이 없는 두 편
def fisher(x, n, y, k):  # 한쪽: AI가 더 많다
    N, s = n + k, x + y
    return sum(comb(n, i) * comb(k, s - i) for i in range(x, min(n, s) + 1) if s - i <= k) / comb(N, s)
out = []
for t, name, cond, how in T:
    cnt = {g: [0, 0] for g in G.values()}; hit = {g: [] for g in G.values()}; same = tot = 0
    for g, i in key.items():
        if how == '기계': v = m[i][t]
        else:
            if a[g][t] is None or b[g][t] is None: continue
            if i in NOT and t in ('tagline', 'plain-title', 'title-fx'): continue
            tot += 1; same += a[g][t] == b[g][t]; v = bool(a[g][t] and b[g][t])
        k = G[i[0]]; cnt[k][1] += 1; cnt[k][0] += bool(v)
        if v: hit[k].append(i)
    r = {k: round(x / n, 2) if n else None for k, (x, n) in cnt.items()}
    ai = [cnt['claude'][0] + cnt['public_ai'][0], cnt['claude'][1] + cnt['public_ai'][1]]
    p = fisher(*ai, *cnt['human_good']); ar = ai[0] / ai[1]
    out.append({'id': t, '이름': name.strip(), '수': cnt | {'ai': ai}, '비율': r | {'ai': round(ar, 2)}, 'p': round(p, 4), '걸린편': hit, '일치': round(same / tot, 2) if tot else None})
ps = sorted((d['p'], d['id']) for d in out); cut = 0
for i, (p, _) in enumerate(ps, 1):
    if p <= .1 * i / len(ps): cut = p
for d in out:
    r = d['비율']; ai, h, n = r['ai'], r['human_good'], r['human_plain']
    if d['일치'] is not None and d['일치'] < .7: v = '모른다'
    elif ai >= .5 and h <= .2 and n <= .2 and d['p'] <= cut: v = '빼기'
    elif ai >= .5 and n >= .5 and h <= .2: v = '못 만든 티'
    elif ai >= .5 and h < .5 and ai - h >= .25: v = '줄이기'
    elif h >= .5: v = '둬도 된다'
    elif r['claude'] >= .6 and r['public_ai'] <= .3 and h <= .3: v = '클로드 버릇'
    else: v = '모른다'
    d['판정'] = v
json.dump(out, open(O, 'w'), ensure_ascii=False, indent=1)
print('거짓 발견 10% 문턱 p <=', cut)
for d in sorted(out, key=lambda d: -d['비율']['ai']): print(d['id'].ljust(17), {k: f'{x}/{n}' for k, (x, n) in d['수'].items()}, d['p'], d['일치'], d['판정'])
