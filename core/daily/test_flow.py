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

C = {c: {'n': 100, 'runs': 9, 'avg': v, 'up': 70, 'dip': 20} for c, v in (('more-fear', 6.8), ('more-calm', 3.4), ('less-fear', 2.6), ('less-calm', -0.7), ('all', 3.1))}


def day(x, y, my, s, m4, big, pos, nxt):
    parts = [{'id': i, 'n': i, 'v': (900 if i == big else 0) * (1 if s > 0 else -1)} for i in ('tga', 'cash', 'abroad', 'fed')]
    return F.words({'map': {'now': {'x': x, 'y': y}, 'month': {'x': 50, 'y': my}, 'cells': C}, 'why': {'sum': s, 'm4': m4, 'parts': parts},
                    'mood': [{'n': '회사채 투자자', 'pos': pos}, {'n': '오름세 종목', 'pos': pos}], 'next': {'from': '2026-12-23', 'v': nxt}})


n = 0
for x, y, my, s, m4, big, pos, nxt in itertools.product((10, 60, 90), (5, 50, 95), (5, 95), (202, -15000), (133, -133), ('tga', 'cash', 'abroad', 'fed'), (10, 50, 90), (414, -414)):
    o = day(x, y, my, s, m4, big, pos, nxt)
    t = ' '.join([o['h'], *o['p'], o['watch']])
    assert '  ' not in t and 'None' not in t and '-' not in t and len(o['p']) == 3, t
    assert ('늘었습니다' if s > 0 else '줄었습니다') in o['p'][0] and ('조심하는' in t) == (y < 50 and pos == 10), t
    n += 1
o = day(60, 11, 78, 202, -133, 'tga', 10, 414)
assert o['h'] == '돈은 조금 늘고, 겁은 한 달 새 걷혔다' and '회사채 투자자와 오름세 종목은' in o['p'][1], o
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
