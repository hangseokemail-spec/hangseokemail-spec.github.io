#!/usr/bin/env python3
"""words.py 시험: 임시 장부에서만 돈다. python3 core/wealth/test_words.py"""
import datetime as dt
import json
import os
import sys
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
    assert d['names']['VST']['texts_3d'] == 1 and d['names']['VST']['surged']        # 다섯 방이 옮긴 한 글

# 12/25 아스트라가 짚은 곳
g = words.finder({**N, 'BRK-B': ('버크셔 해서웨이', 'Berkshire Hathaway Inc.'), 'V': ('비자', 'Visa Inc.')})
assert g('I like LLY.') == {'LLY'} and g('$LLY.') == {'LLY'} and g('LLY, VST') == {'LLY', 'VST'} and g('VST-AI') == {'VST'}
assert g('Metaverse') == set() and g('Visas') == set() and g('Meta가 투자') == {'META'} and g('Visa는') == {'V'}
assert g('BRK.B') == g('$BRK.B') == g('BRK-B') == {'BRK-B'}


def book(L, rows, cards=()):
    by = {}
    for day, ch, text in rows:
        by.setdefault(day, []).append({'src': 'tg', 'ch': ch, 'text': text})
    for day, it in by.items():
        os.makedirs(f'{L}/digest/clean/{day}-am')
        json.dump(dict(enumerate(it)), open(f'{L}/digest/clean/{day}-am/index.json', 'w'))
    for day, c in cards:
        os.makedirs(f'{L}/digest/day/{day}')
        json.dump({'cards': [c]}, open(f'{L}/digest/day/{day}/am.json', 'w'))


D = lambda i: (now - dt.timedelta(days=i)).strftime('%Y-%m-%d')   # noqa: E731
long = '일라이 릴리 ' + '내용 ' * 40
with tempfile.TemporaryDirectory() as L:      # 앞날과 서른 날 밖의 글은 빼고, 비자(티커 V)·BRK.B 카드는 살린다
    book(L, [(D(i), '방', '글') for i in (-1, 0, 29, 30)], [(D(1), {'syms': ['BRK.B', '000660.KS'], 'stance': 'bull'})])
    d, _, cs = words.build(L, {'BRK-B': ('버크셔', 'Berkshire Hathaway')}, now)
    assert d['days'] == [D(29), D(0)] and list(cs) == ['BRK-B']
with tempfile.TemporaryDirectory() as L:      # 한 달 전 글만 있으면 '요 며칠'은 없다
    book(L, [(D(25 - i), f'방{k}', '비스트라 계약') for i in range(5) for k in range(5)])
    d, _, _ = words.build(L, N, now)
    assert d['new'] == [] and d['up'] == []
with tempfile.TemporaryDirectory() as L:      # 갑절은 3→6도 되고 10→19는 안 된다. 지정 방은 방마다 처음을 센다(소몽은 소수의견)
    rows = [(D(i), f'가{k}', '비스트라') for i in range(9) for k in range(6 if i < 3 else 3)]
    rows += [(D(i), f'나{k}', '마스터카드') for i in range(9) for k in range(19 if i < 3 else 10)]
    rows += [(D(8), '루팡', long), (D(0), '소수의견', long), (D(8), '소몽', '서비스나우 ' + long[7:]), (D(0), '소수의견', '서비스나우 ' + long[7:])]
    book(L, rows)
    d, _, _ = words.build(L, N, now)
    assert set(d['up']) == {'VST', 'LLY'} and d['names']['LLY']['picks'] == ['소수의견'], d['up']
f = words.finder({'LLY': ('릴리', ''), 'VST': ('비스트라', '')})
assert f('LLY-VST') == {'LLY', 'VST'} and f('AI-LLY') == {'LLY'} and f('LLY-AI') == {'LLY'}
assert f('설계 양식 파일 PLAN.VST') == set()
f = words.finder({'LLY': ('릴리', ''), 'BRK-B': ('버크셔 해서웨이', '')})
assert f('LLY-BRK-B') == f('LLY-BRK.B') == f('$LLY-$BRK-B') == f('BRK-B-LLY') == {'LLY', 'BRK-B'}
assert words.same('LLY 실적 전망 +10%') != words.same('LLY 실적 전망 -10%') and words.same('가 - 나, 다') == words.same('가나다')
# 회의 자료에 붙일 글: 여러 회사를 다룬 글은 그 회사가 나오는 줄부터, 요 며칠의 지정 방 글이 먼저, 옮긴 글은 하나, 기한이 지난 카드는 뺌
with tempfile.TemporaryDirectory() as L:
    many = '아침 요약\n' + '다른 회사 이야기 ' * 60 + '\n비스트라가 1GW 전력 계약을 맺음'
    book(L, [(D(i), '방', '글') for i in range(3, 9)] + [(D(0), '방', many), (D(0), '다른 방', many), (D(1), '루팡', '비스트라 목표가 올림'), (D(8), '루팡', '비스트라 옛글')],
         [(D(1), {'syms': ['VST'], 'stance': 'bull', 'claim': '새 주장'}), (D(2), {'syms': ['VST'], 'stance': 'bear', 'claim': '지난 주장', 'valid_until': D(1)})])
    got = words.said(*words.build(L, N, now), N, ['VST', 'LLY'])
    assert [x[2] for x in got['VST']['texts']] == ['비스트라 목표가 올림', '비스트라가 1GW 전력 계약을 맺음', '비스트라 옛글'], got
    assert [x[2] for x in got['VST']['cards']] == ['새 주장'] and 'LLY' not in got
long_ = '가나 회사 이야기 ' * 45 + 'BBBCORP 매출이 늘었다'
assert 'BBBCORP' in words.around(long_, 'BBB', lambda x: {'BBB'} if 'BBBCORP' in x else set()), '문장이 나뉘지 않는 긴 줄에서도 그 회사가 나오는 자리를 옮김'
# 새 글이 없는 날: 앞 결과를 덮지 않고, 실패로 끝내지 않아 뒤의 후보 찾기(scout.py)가 돈다
with tempfile.TemporaryDirectory() as L:
    import subprocess
    keep = os.path.join(L, 'wealth', 'acct', 'words.json')
    os.makedirs(os.path.dirname(keep))
    with open(keep, 'w', encoding='utf-8') as f_:
        f_.write('{"made": "옛것"}')
    r_ = subprocess.run([sys.executable, words.__file__, 'run', '--ledger', L], capture_output=True, text=True)
    assert r_.returncode == 0 and '모자라' in r_.stdout, (r_.returncode, r_.stdout, r_.stderr)
    assert open(keep, encoding='utf-8').read() == '{"made": "옛것"}'
print('글 자료 시험 통과')
