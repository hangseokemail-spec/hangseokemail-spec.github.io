#!/usr/bin/env python3
"""핫이슈 분량 경고 시험: python3 core/brief/tools/test_hot_len.py
나간 판과 대기판으로 재고, 임시 폴더에만 쓴다."""
import copy
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.argv = ['lock.py', '--date', '2026-12-25', '--out', tempfile.mkdtemp()]
sys.path[:0] = [HERE, os.path.join(ROOT, 'core', 'thesis')]
import brain_metrics as B  # noqa: E402
import lock as K  # noqa: E402


def front(d):
    with open(os.path.join(ROOT, 'core', 'brief', 'hold', d, 'front.json'), encoding='utf-8') as f:
        return json.load(f)


def note(f):
    res = {'warns': ['앞선 경고'], 'errors': [], 'stats': {}}
    K.hot_len_note(f, res)
    return res


f = front('2026-12-25')
n = K.hot_len(f)
out = B.hot_chars(B.edition(B.Paths(), '2026-12-25'))
assert abs(n['chars'] / out - 1) < 0.005, (n, out)        # 잠금 전에 잰 값이 나간 판과 같아야 한다
assert n['dev'] == 0.135 and n['base_n'] == 13, n

r = note(f)
assert '+13.5%' in r['warns'][0] and r['warns'][0].count('hot[') == 3 and not r['errors'], r

g = copy.deepcopy(f)
g['hot'] = g['hot'][:7]                                   # 기준 안
r = note(g)
assert r['warns'] == ['앞선 경고'] and abs(r['stats']['hot_len']['dev']) <= 0.10, r

g['hot'] = g['hot'][:5]                                   # 짧은 쪽도 알리되 긴 꼭지는 적지 않는다
r = note(g)
assert '-' in r['warns'][0] and 'hot[' not in r['warns'][0], r

K.ED = '2026-12-16'                                       # 앞선 판이 모자라면 재기만 한다
r = note(f)
assert r['warns'] == ['앞선 경고'] and r['stats']['hot_len']['dev'] is None, r

r = note({'hot': ['글이 아닌 꼴', None]})                  # 깨진 원고에도 검사는 멈추지 않는다
assert not r['errors'], r
assert note(None)['stats']['hot_len']['chars'] == 0
print('통과')
