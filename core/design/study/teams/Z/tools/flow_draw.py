#!/usr/bin/env python3
"""호마다 박자 그림 한 장.  python3 flow_draw.py <쪽값 폴더> <나갈.svg>"""
import json, sys
from flow_rhythm import M, R, load
d, out = sys.argv[1:3]; S = json.load(open(d + '/rhythm.json')); W, L, X, U = 1760, 210, 232, 6.75
o = []; y = 214; T = lambda x, y, t, s=15, w=400, c='#1b1a17', a='start': o.append(f'<text x="{x}" y="{y}" font-size="{s}" font-weight="{w}" fill="{c}" text-anchor="{a}">{t}</text>')
T(40, 62, '잡지는 비우는 쪽과 빽빽한 쪽을 다 쓴다. AI 발표 자료는 가운데에만 머문다', 34, 800)
T(40, 98, '위로 선 막대는 그림 몫, 아래로 내린 막대는 글 몫이다. 위 막대의 회색은 그 쪽의 실제 밝기다. 파란 막대는 광고, 붉은 세모는 표지가 첫째로 약속한 기사가 나오는 쪽.', 17, 400, '#4a4740')
T(40, 124, '일거리는 글 몫에 자잘한 그림 몫을 더한 값(%)이고, 폭은 일거리 상위 10%와 하위 10%의 경계값 차이다. 오른쪽 네 숫자는 광고를 뺀 쪽으로 셌다.', 17, 400, '#4a4740')
RX = 1500
for x, t in ((RX, '큰 사진'), (RX + 70, '글'), (RX + 130, '빈자리'), (RX + 200, '일거리 폭')): T(x, 160, t, 14, 700, '#4a4740', 'middle')
order = sorted(M, key=lambda k: -S['mag'][k]['일거리폭'])


def row(P, ad, x0, y, u, h=40):
    for i, p in enumerate(P):
        x = x0 + i * u; a = p['p'] in ad; v = int(28 + 200 * p['밝기']); g = '#8fb4e6' if a else f'rgb({v},{v},{v - 6})'
        o.append(f'<rect x="{x:.1f}" y="{y - p["그림"] * h / 100:.1f}" width="{u - 1:.1f}" height="{p["그림"] * h / 100:.1f}" fill="{g}"/><rect x="{x:.1f}" y="{y + 1}" width="{u - 1:.1f}" height="{p["글"] * h * .8 / 100:.1f}" fill="{"#8fb4e6" if a else "#1b1a17"}"/>')


for k in order:
    m, s = M[k], S['mag'][k]; P = load(d, k, m['n']); row(P, R(m['ad']), X, y, U)
    T(40, y - 14, m['t'], 18, 800); T(40, y + 6, f"{m['d'].replace('-0', '-').replace('-', '년 ')}월 {m['kind']} {m['n']}쪽", 14, 400, '#4a4740')
    x = X + (m['lead'] - .5) * U; o.append(f'<path d="M{x - 6} {y - 53}h11l-5.500 9z" fill="#d6301f"/>')
    for q, t in ((RX, s['큰사진몫']), (RX + 70, round(s['글'])), (RX + 130, round(s['빈']))): T(q, y + 4, f'{t}%', 17, 500, '#1b1a17', 'middle')
    T(RX + 200, y + 6, round(s['일거리폭']), 25, 800, '#1b1a17', 'middle'); y += 94
o.append(f'<rect x="0" y="{y - 46}" width="{W}" height="196" fill="#f3d84b"/>')
T(40, y - 14, '지침 없는 클로드', 18, 800); T(40, y + 6, '발표 자료 열두 벌, 96장', 14)
for i in range(12): row(load(d + '/decks', f'd{i + 1}'), set(), X + (i % 6) * 203, y + (i // 6) * 84 + 4, 23)
A = S['ai']; md = lambda k: sorted(a[k] for a in A)[6]
for q, k in ((RX, '큰사진몫'), (RX + 70, '글'), (RX + 130, '빈')): T(q, y + 44, f'{round(md(k))}%', 17, 500, '#1b1a17', 'middle')
T(RX + 200, y + 50, round(sum(sorted(a['일거리폭'] for a in A)[5:7]) / 2), 34, 800, '#1b1a17', 'middle')
y += 178; T(40, y, '나라경제는 PDF에서 제목 글자가 빠진 채로 재어 글 몫이 실제보다 적다. Popular Mechanics와 New York은 반쪽 광고를 빼지 못했다. 발표 자료는 일곱 장(표지 뺌)이라 잡지도 일곱 쪽씩 끊어 재 보았고, 그래도 가운데값이 31이다. 쪽 1,454장을 잼.', 14, 400, '#4a4740')
H = y + 30; open(out, 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Pretendard,sans-serif"><rect width="{W}" height="{H}" fill="#e9e7e0"/>' + ''.join(o) + '</svg>')
print(H, sum(m['n'] for m in M.values()))
