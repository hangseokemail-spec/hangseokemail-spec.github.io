#!/usr/bin/env python3
"""flow.py의 시험(네트워크 없음): python3 core/daily/test_flow.py"""
import argparse
import itertools
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flow as F  # noqa: E402

C = {c: {'rest': 3.1, 'n': 100, 'runs': 9, 'avg': v, 'up': 70, 'dip': 20} for c, v in (('more-fear', 6.8), ('more-calm', 3.4), ('less-fear', 2.6), ('less-calm', -0.7), ('all', 3.1))}


def day(x, y, my, s, m4, big, moves, nxt, wk=-25, wy=None):
    parts = [{'id': i, 'n': i, 'v': (900 if i == big else 0) * (1 if s > 0 else -1)} for i in ('tga', 'cash', 'abroad', 'fed')]
    mood = [{'id': i, 'n': n, 'pos': p, 'pwas': w, 'v': str(p), 'was': str(w)} for (i, n), (p, w) in zip((('credit', '회사채 투자자'), ('survey', '개인 투자자 설문'), ('breadth', '오름세 종목 수')), moves)]
    trail = [{'d': '2026-12-04', 'x': 50, 'y': my}, {'d': '2026-12-18', 'x': 50, 'y': my}, {'d': '2026-12-25', 'x': x, 'y': y}]
    return F.words({'map': {'trail': trail, 'now': trail[-1], 'month': trail[0], 'week': {'y': y if wy is None else wy}, 'cells': C}, 'why': {'sum': s, 'm4': m4, 'parts': parts}, 'mood': mood, 'next': {'from': '2026-12-23', 'to': '2026-12-29', 'level': 9139, 'v': nxt, 'week': wk}})


n = 0
P = ((10, 10), (20, 70), (45, 30), (80, 30), (80, 80))
seen = set()
for x, y, my, s, big, nxt in itertools.product((10, 60, 90), (5, 50, 95), (5, 95), (202, -15000), ('tga', 'cash', 'abroad', 'fed'), (414, -414)):
    for k in itertools.product(P, P, P):
        o = day(x, y, my, s, 133, big, k, nxt)
        t = ' '.join([o['h'], *o['p'], o['watch']])
        assert '  ' not in t and 'None' not in t and '-' not in t and len(o['p']) == 3 and all(q.endswith('.') for q in o['p']), t
        assert ('늘었다' if s > 0 else '줄었다') in o['p'][0] and ('여윳돈은 늘고' in o['here']) == (s > 0 and x >= 50), t
        L = F.mind(o)
        less, more = sum(r['d'] >= F.MOVE for r in L), sum(r['d'] <= -F.MOVE for r in L)
        # 제목은 몇이 움직였는지를 넘어서 말하지 않는다
        part, calm = any(r['d'] >= F.MOVE and r['pos'] < 50 for r in L), sum(r['pos'] >= 50 for r in L)
        assert not ('걷혔다' in o['h'] and part) and not ('겁은 걷혔다' in o['h'] and calm < 4) and not ('마음을 놓았고' in o['p'][1] and L[1]['pos'] < 50), o
        assert ('반만' in o['h']) == (less == 2 and more < 2 and not part) and ('겁은 걷혔다' in o['h']) == (less == 4 and not part) and ('겁은 다시 커졌다' in o['h']) == (more >= 2 and more > less and calm <= 2), (o['h'], less, more)
        seen.update(o['p'][1:])
        n += 1
o = day(60, 11, 78, 202, -133, 'tga', ((10, 10), (64, 27), (18, 66)), 414)
assert o['h'] == '은행 여윳돈은 조금 늘고, 겁은 반만 걷혔다' and '12월 18일 뒤 한 주' in o['p'][1] and '하이일드 스프레드가 내려오고 오름세 종목이 다시 늘어야' in o['p'][2], o
# 통장이 늘어도 다음 주 평균이 아직 낮으면 다음 발표를 말하지 않는다
assert '이어지면 그다음부터' in o['watch'] and '다음 발표에서 은행 여윳돈' in day(60, 11, 78, 202, -133, 'tga', ((10, 10), (64, 27), (18, 66)), 414, 300)['watch'], o['watch']
# 한 달은 줄었어도 이번 주에 다시 커졌으면 말하고, 조금이거나 한 달과 같은 쪽이면 말하지 않는다
for y, my, wy, want in ((22, 78, 12, '다시 커졌다'), (20, 78, 12, ''), (22, 78, 40, ''), (80, 20, 95, '다시 줄었다'), (50, 50, 30, '최근 한 주는 커졌다'), (50, 50, 70, '최근 한 주는 줄었다')):
    q = day(60, y, my, 202, -133, 'tga', ((10, 10), (64, 27), (18, 66)), 414, wy=wy)['p'][1]
    assert want in q if want else '최근 한 주' not in q, (q, want)
# 자리의 뜻과 움직일 방향: 기록이 뚜렷할 때만 사는 속도를 말하고, 어느 때도 팔라고 하지 않는다
for c, up, G in itertools.product(F.SPOT, (True, False), itertools.product((1, 0, -1), repeat=4)):
    q = F.act(c, {**{k: dict(C[k], gap=g, rest=3.1) for k, g in zip(F.SPOT, G)}, 'all': C['all']}, up)
    g, t = dict(zip(F.SPOT, G))[c], q['mean'] + ' ' + q['do']
    assert '  ' not in t and 'None' not in t and '-' not in t and t.endswith('.') and ('뚜렷한 차이는 없었다' in t) == (g == 0) and '생각한다' in q['do'] and '파는 것이 좋' not in t, t
    assert ('이 느는 쪽' in q['mean']) == (up and c[0] == 'm') and ('덜 느는 쪽' in q['mean']) == (up and c[0] == 'l') and '은행 돈' not in t and ('줄어드는' in q['mean']) != up, t
# 차이를 가르는 셈: 섞은 자료에서는 없다고 하고, 정말 다르면 찾는다
mix = [('ab'[i // 7 % 2], (i * 37 % 11) - 5) for i in range(700)]
assert set(F.gap(mix).values()) == {0} and F.gap([(c, v + 6 * (c == 'a')) for c, v in mix]) == {'a': 1, 'b': -1}, F.gap(mix)
# 막대 이름이 부호와 같은 쪽을 말한다: 통장이나 현금이 늘면 은행 돈에서 빠진다
with tempfile.TemporaryDirectory() as t:
    for i, (a, b) in {'WRESBAL': (100, 90), 'WTREGEN': (50, 70), 'WCURCIR': (30, 25), 'WREPOFOR': (9, 9)}.items():
        open(f'{t}/{i}.csv', 'w').write(f'd,v\n2026-09-23,{a}00\n2026-11-25,{a}00\n2026-12-23,{b}00\n')
    w = F.why(t)
    assert [(q['n'], q['v']) for q in w['parts'][:2]] == [('재무부가 통장에 쌓은 돈', -20), ('시중 현금에서 돌아온 돈', 5)] and sum(q['v'] for q in w['parts']) == w['sum'] == -10, w
if '--show' in sys.argv:
    print(*sorted(seen, key=len)[-12:], *sorted({q for q in seen if 'S&P' in q or '없다' in q})[:8], sep='\n')
# 자리는 앞날을 보지 않는다
a, _ = F.spots(lambda d: d, list(range(150)))
b, _ = F.spots(lambda d: d if d < 150 else -1, list(range(160)))
assert a == b[:150] and a[103] is None and a[149] == 100
# 쓴 글은 같은 자료일 때만 산다
with tempfile.TemporaryDirectory() as t:
    for key, want in (('k1', '손글'), ('k0', '코드글')):
        json.dump({'flow': {'say': {'key': key, 'h': '손글'}}}, open(f'{t}/d', 'w'))
        json.dump({'key': 'k1', 'h': '코드글', 'p': []}, open(f'{t}/f', 'w'))
        assert F.merge(argparse.Namespace(merge=f'{t}/d', flow=f'{t}/f'))['flow']['h'] == want
print('통과', n)
