#!/usr/bin/env python3
"""연결 고리 카드에 적힌 깨짐 조건이 실제로 '닿음'이 되는지. 지어낸 숫자, 네트워크 없음.  python3 core/thesis/test_cards_break.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cards as C  # noqa: E402

M = [f'{y}-{m:02d}-01' for y in (2025, 2026) for m in range(1, 13)]
Q = [f'{y}-{d}' for y in (2024, 2025, 2026) for d in ('03-31', '06-30', '09-30', '12-31')]
DATA = {}
C.S = lambda k: DATA.get(k, [])


def card(f, i):
    return next(x for x in f()['indicators'] if x['id'] == i)['status']


def rows(ks, vs):
    return [{'date': k, 'value': float(v)} for k, v in zip(ks, vs)]


assert C.run_below([-1, -2], 2) and not C.run_below([None, -2], 2) and not C.run_below([-2], 2) and not C.run_below([1, -2], 2)
for last, want in (([5, -1, -1, -1], '닿음'), ([5, 1, -1, -1], '근처'), ([-1, -1, -1, 2], '멀음')):
    DATA['twse:rev_watch_yoy'] = rows(M[-4:], last)
    assert card(C.card_semi, 'tw_rev') == want, last
for tail, want in (([90, 90], '닿음'), ([110, 90], '근처'), ([90, 110], '멀음')):
    DATA['customs:exp_hs8542'] = rows(M, [100] * 12 + [110] * 10 + tail)
    assert card(C.card_semi, 'kr_exp') == want, tail
cy = C.AXES['cyber']['watch'][:3]
for tail, want in (([105, 105], '닿음'), ([130, 105], '근처'), ([105, 130], '멀음')):
    for s in cy:
        DATA[f'sec:{s}.revenue'] = rows(Q, [100] * 8 + [120] * 4)
        DATA[f'sec:{s}.rpo'] = rows(Q, [100] * 8 + [130, 130] + tail)
    assert card(C.card_cyber, 'rpo_gap') == want, tail
print('통과')
