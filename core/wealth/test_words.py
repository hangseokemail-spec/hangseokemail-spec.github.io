#!/usr/bin/env python3
"""words.py 시험: 임시 장부에서만 돈다. python3 core/wealth/test_words.py"""
import datetime as dt
import json
import os
import tempfile

import words

N = {'META': ('메타 플랫폼스', 'Meta Platforms, Inc.'), 'NOW': ('서비스나우', 'ServiceNow, Inc.'), 'LLY': ('일라이 릴리', 'Eli Lilly and Company'),
     'VST': ('비스트라', 'Vistra Corp.'), 'GOOGL': ('알파벳 A', 'Alphabet Inc.'), 'MA': ('마스터카드', 'Mastercard Incorporated'), 'SPGI': ('S&P 글로벌', 'S&P Global Inc.')}
f = words.finder(N)
assert f('$NOW 실적') == {'NOW'} and f('NOW is the time') == set()
assert f('서비스나우 급등') == {'NOW'} and f('구글과 메타가 투자') == {'GOOGL', 'META'}
assert f('메타버스 관련주') == set() and f('비스트라(VST) 원전') == {'VST'} and f('AVST') == set()
assert f('Eli Lilly wins') == {'LLY'} and f('MA 200일선') == set() and f('$MA') == {'MA'}

now = dt.datetime(2026, 12, 25, 8, 0, tzinfo=words.KST)
with tempfile.TemporaryDirectory() as L:
    for i in range(10):
        day = (now - dt.timedelta(days=9 - i)).strftime('%Y-%m-%d')
        d = f'{L}/digest/clean/{day}-am'
        os.makedirs(d)
        it = [('방1', '$MA 이야기')] + ([(f'방{k}', '비스트라 원전 계약') for k in range(5)] if i >= 7 else [])
        it += [('루팡', '일라이 릴리 새 약 ' + '내용 ' * 40)] if i == 9 else []
        it += [('목록방', 'META $NOW LLY VST 구글 $MA SPGI')]
        json.dump({str(k): {'src': 'tg', 'ch': c, 'text': t} for k, (c, t) in enumerate(it)}, open(f'{d}/index.json', 'w'))
    os.makedirs(f'{L}/digest/day/2026-12-24')
    json.dump({'cards': [{'syms': ['VST', 'ZZZ'], 'stance': 'bull', 'claim': '계약', 'nums': [{'what': '용량', 'v': 1, 'u': 'GW'}], 'src': [{'name': '방1'}]}]}, open(f'{L}/digest/day/2026-12-24/am.json', 'w'))
    words.MANY = 6
    d, seen, cs = words.build(L, N, now)
    assert d['names']['VST']['rooms_3d'] == 5 and d['names']['VST']['rooms_before'] == 0 and d['names']['VST']['bull'] == 1
    assert d['names']['LLY']['pick_new'] and set(d['up']) == {'VST', 'LLY'}, d['up']        # 늘 같은 만큼 나오는 MA는 오르지 않는다
    assert 'SPGI' not in d['names'] and cs['VST'][0]['nums'] == ['용량 1GW'] and 'ZZZ' not in cs
print('글 자료 시험 통과')
