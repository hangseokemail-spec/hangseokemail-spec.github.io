#!/usr/bin/env python3
"""윤문 숫자 검사 시험: python3 core/brief/tools/test_polish_guard.py
12/23 판에서 묵은 날짜 안내를 지운 네 칸이 '숫자 달라짐'으로 막힌 일을 그 판의 기록으로 되풀이해 본다."""
import json
import os

import polish as P

ROOT = P.ROOT
log = json.load(open(os.path.join(ROOT, 'core/brief/polish/20261223-gem-polish-judge.json'), encoding='utf-8'))
dec = {x['path']: x['final'] for x in json.load(open(os.path.join(ROOT, 'core/brief/draft/2026-12-23/polish-judge-decisions.json'), encoding='utf-8')) if x.get('final')}
was = {x['path']: x['before'] for x in log['items']}
real = [x['path'] for x in log['blocked']]
assert len(real) == 4
for p in real:
    assert P.guard(was[p], dec[p]) == (False, '숫자 달라짐'), p
    assert P.guard(was[p], dec[p], True)[0], (p, P.guard(was[p], dec[p], True))

B = '자료는 12/21까지다. 금리는 4.5%, 유가는 -2.4% 내렸다. ⟦a⟧'
for after, ok in [
    ('금리는 4.5%, 유가는 -2.4% 내렸다. ⟦a⟧', True),
    (B, True),
    ('금리는 4.6%, 유가는 -2.4% 내렸다. ⟦a⟧', False),      # 다른 숫자 바뀜
    ('금리는 4.5%, 유가는 2.4% 내렸다. ⟦a⟧', False),       # 부호 바뀜
    ('유가는 -2.4% 내렸다. ⟦a⟧', False),                  # 다른 숫자 빠짐
    ('자료는 12/22까지다. 금리는 4.5%, 유가는 -2.4% 내렸다. ⟦a⟧', False),   # 날짜를 바꿈
    ('금리는 4.5%, 유가는 -2.4% 내렸다.', False),            # 자리표 빠짐
]:
    assert P.guard(B, after, True)[0] is ok, after
assert P.guard('12월 21일 종가 기준 3곳', '3곳', True)[0]
assert P.guard('2026-12-21 기준 3곳', '3곳', True)[0]
assert not P.guard('24/7 거래 3곳', '거래 3곳', True)[0]
print('통과')
