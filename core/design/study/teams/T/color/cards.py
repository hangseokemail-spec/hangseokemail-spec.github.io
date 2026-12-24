#!/usr/bin/env python3
"""색 카드의 card.json을 쓴다. 넓이는 area.json(그림의 화소를 가장 가까운 색에 붙여 센 값)에서 읽는다.
  cards.py            모두"""
import json, os
H = os.path.dirname(os.path.abspath(__file__)); EL = os.path.join(H, '..', '..', '..', 'elements')
D = json.load(open(os.path.join(H, 'cards.json'), encoding='utf-8')); A = json.load(open(os.path.join(H, 'area.json')))
N = json.load(open(os.path.join(H, 'notes.json'), encoding='utf-8'))
C = 'https://www.thisiscolossal.com/2026/'


def lum(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    v = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def contrast(a, b):
    a, b = sorted((lum(a), lum(b)), reverse=True); return round((a + .05) / (b + .05), 1)


for k, n in N.items():
    got = dict(A[k]['area'][0]); roles = [{'hex': h, 'role': r, 'area': got.get(h, 0)} for h, r in n['roles']]
    pairs = [{'a': a, 'b': b, 'for': w, 'contrast': contrast(a, b)} for a, b, w in n['pairs']]
    c = {'id': 't-color-' + k, 'name': D[k]['name'], 'date': '2026-12-24', 'made': {'at': n['at'], 'how': n['how']}, 'site': n['site'], 'url': n['url'], 'art': '색', 'field': n['field'], 'work': n['work'],
         'saw': n['saw'], 'why': n['why'], 'use': n['use'], 'avoid': n['avoid'], 'sk': 't-color-' + k, 'seen': True, 'first': n['first'], 'again': n['again'], 'sit': n['sit'], 'con': n['con'],
         'values': {'색값': ', '.join(f"{r['hex']} {r['role']}" for r in roles), '넓이비': ', '.join(f"{r['role']} {r['area']:g}%" for r in roles if r['area']), '맡은뜻': n['mean'], '환경': n['env'], '맥락': n['ctx']},
         'colors': [r['hex'] for r in roles], 'roles': roles, 'pairs': pairs, 'swap': n['swap'],
         'measured': '본 작품에서 잰 값: ' + n['src'] + '. 견본의 넓이는 그림의 화소를 가장 가까운 색에 붙여 센 값이다. 왜 통하는지는 우리 풀이다.',
         'versus': {'work': n['site'], 'url': n['url'], 'win': n['win'], 'lose': n['lose'], 'judged': n['judged']},
         'demo': 'demo.html', 'shot': 'demo.jpg', 'make': 'teams/T/color/build.py', 'by': 'T팀', 'rebuild': None}
    json.dump(c, open(os.path.join(EL, c['id'], 'card.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(k, ' '.join(f"{p['for']} {p['contrast']}" for p in pairs))
