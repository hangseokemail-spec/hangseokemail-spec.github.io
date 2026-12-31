"""python3 tech/tests/test_sector.py  섹터 화면 자료가 회사 자료와 맞는지 본다."""
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import sector as S

assert [S.light(c, 100) for c in (103, 102.9, 97.1, 97)] == ['up', 'near', 'near', 'down'] and S.light(5, None) is None

def firm(c, b, days):
    return {'d': {'t': days, 'c': c, 'b': b}}, {d: i for i, d in enumerate(days)}
D = ['2026-01-02', '2026-01-05']
two = [firm([10, 12], [11, 11], D), firm([5], [None], D[1:])]      # 뒤 회사는 새 상장이라 세지 않는다
assert S.share(two, D[0]) == (0, 1) and S.share(two, D[1]) == (1, 1)

ix = S.read(S.OUT, 's', 'index.json')
assert ix['asof'] == S.read(S.OUT, 'index.json')['asof'] and not ix['lost'] and len(ix['rows']) == 12
seen = []
for r in ix['rows']:
    rows = S.read(S.OUT, 's', r['k'] + '.json')['rows']
    on = have = 0
    for x in rows:
        d = S.read(S.OUT, 't', x['t'] + '.json')['d']
        m, c = d['b'][-1], d['c'][-1]
        have += bool(m)
        on += bool(m) and c >= m
        assert x['px'] == c and (x['gap'] is None) == (not m) and (not m or abs(x['gap'] - (c / m - 1) * 100) < .06), x['t']
        assert len(x['c']) == len(x['m']) == len(x['r']) == len(x['s']) and x['c'][-1] is not None
    assert (r['all'], r['on'], r['have']) == (len(rows), on, have), r['k']
    if r['k'] != 'big':
        seen += [x['t'] for x in rows]
assert len(seen) == len(set(seen)) and not S.TWIN & set(seen)
print('통과', len(seen), '곳')
