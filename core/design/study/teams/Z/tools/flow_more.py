#!/usr/bin/env python3
"""박자를 더 묻는다: 일곱 쪽 토막끼리 공평하게 견주기, 펼침면으로 견주기, 큰 사진 앞뒤, 토막의 길이.  python3 flow_more.py <쪽값 폴더>"""
import sys, numpy as np
from flow_rhythm import M, R, load
d = sys.argv[1]; W = lambda x: float(np.percentile(x, 90) - np.percentile(x, 10)); H = lambda x: float(np.abs(np.diff(x)).mean())
A = [[p['일'] for p in load(d + '/decks', f'd{i}')[1:]] for i in range(1, 13)]; aw = [W(a) for a in A]; ah = [H(a) for a in A]; print('AI 일곱 장 폭', sorted(round(x, 1) for x in aw), '최대-최소', sorted(round(max(a) - min(a), 1) for a in A))
rows = []; O = {k: [] for k in range(-3, 8)}; segs = {'큰': [], '글': []}
for k, m in M.items():
    P = load(d, k, m['n']); ad = R(m['ad']); E = [p for p in P if p['p'] not in ad and 1 < p['p'] < m['n']]; w = [p['일'] for p in E]
    win = [W(w[i:i + 7]) for i in range(len(w) - 6)]; rng_ = [max(w[i:i + 7]) - min(w[i:i + 7]) for i in range(len(w) - 6)]; low = [min(w[i:i + 7]) for i in range(len(w) - 6)]
    sp = [(P[i - 1]['일'] + P[i]['일']) / 2 for i in range(2, m['n'] - 1, 2) if not {i, i + 1} & ad]
    sw = [W(sp[i:i + 7]) for i in range(max(1, len(sp) - 6))]
    print(m['t'], '일곱 쪽 토막 폭 가운데값 %.1f · AI 최댓값(%.0f)을 넘는 토막 %.0f%% · 토막 안 가장 조용한 쪽 %.1f | 펼침면 %d개 일곱 폭 %.1f 펼침 옆차 %.1f' % (np.median(win), max(aw), 100 * np.mean([x > max(aw) for x in win]), np.median(low), len(sp), np.median(sw), H(sp)))
    rows.append((np.median(win), np.median(rng_), np.median(sw), H(sp)))
    big = [p['큰그림'] >= 60 for p in E]; mu, sd = np.mean(w), np.std(w)
    for i in range(1, len(E)):
        if big[i] and not big[i - 1]:
            for o in O:
                if 0 <= i + o < len(E): O[o].append((w[i + o] - mu) / sd)
    for nm, q in (('큰', big), ('글', [p['글'] >= 45 and p['큰그림'] < 25 for p in E])):
        c = 0
        for v in q + [False]:
            if v: c += 1
            elif c: segs[nm].append(c); c = 0
print('가운데값: 일곱 쪽 폭 %.1f, 최대-최소 %.1f, 펼침 일곱 폭 %.1f, 펼침 옆차 %.1f' % tuple(np.median(np.array(rows), 0)))
print('큰 사진이 시작되는 쪽에서 본 일거리(그 호 평균 0, 표준편차 1):', {o: (round(float(np.mean(v)), 2), len(v)) for o, v in O.items()})
for a, s in segs.items(): print(a, '토막', len(s), '한 쪽짜리 %.0f%% 두 쪽 %.0f%% 셋 이상 %.0f%%' % tuple(100 * np.mean(x) for x in ([v == 1 for v in s], [v == 2 for v in s], [v > 2 for v in s])), '가장 긴', max(s))
P = load(d, 'ikea', 232); one = [81, 91, 97, 109, 113, 125, 133, 139, 149, 155, 161, 167, 171, 179, 189, 205, 209, 219, 231]; print('IKEA 물건 하나 면 사이', np.diff(one), np.median(np.diff(one)), '일거리', np.mean([P[i - 1]['일'] for i in one]).round(1), '나머지', np.mean([p['일'] for p in P[80:220] if p['p'] not in one]).round(1), '왼오', [i % 2 for i in one].count(1))
B = lambda w: [100 * np.mean([lo <= x < hi for x in w]) for lo, hi in ((0, 10), (10, 25), (25, 45), (45, 101))]; Q = []; Z = []; od = []
for k, m in M.items():
    P = load(d, k, m['n']); ad = R(m['ad']); E = [p for p in P if p['p'] not in ad and 1 < p['p'] < m['n']]; w = [p['일'] for p in E]; Q.append(B(w)); print(m['t'], '일거리 10아래/25/45/위 몫', [round(x) for x in Q[-1]], '진한색 %.0f' % np.mean([p['진한색'] for p in E]))
    mu, sd = np.mean(w), np.std(w); Z += [(p['일'] - mu) / sd for p in E if p['큰그림'] < 60]; od.append((m['t'], sum(a % 2 for a in ad), len(ad)))
print('열네 호 평균', np.mean(Q, 0).round(), '가운데값', np.median(Q, 0).round(), '| AI', np.mean([B(a) for a in A], 0).round()); print('큰 사진 아닌 쪽의 평균 z', round(float(np.mean(Z)), 2)); print('광고 홀수쪽', od)
