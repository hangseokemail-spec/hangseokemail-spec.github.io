#!/usr/bin/env python3
"""python3 core/future/test_view.py [--ledger <seoks-ledger>]   # 장부를 주면 실제 파일도 본다"""
import copy
import datetime as dt
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import view as V

A = {'id': 'a', 'name': '이름', 'where': '어디로', 'say': '풀이', 'why': [{'t': '사실', 'from': '낸 곳', 'day': '2026-12-20'}], 'against': [{'t': '반대', 'from': '낸 곳', 'day': '2026-12-20'}], 'money': '돈', 'traces': '흔적',
     'parts': [{'id': 'x', 'claim': '주장', 'p': 70, 'checked': '2026-12-27'}, {'id': 'y', 'claim': '주장', 'p': None, 'why_none': '이해관계', 'checked': '2026-12-27'}],
     'wrong': [{'if': '조건', 'by': '2027-01-10'}]}
OK = {'line': '한 문장', 'say': '풀이', 'axes': [dict(copy.deepcopy(A), id=i) for i in 'abc']}
F = {'id': 'f1', 'axis': 'a', 'what': '무엇', 'changes': '바꿈', 'known': '이미 나온 글', 'told': '2026-12-25',
     'src': [{'from': '연방 정부', 'day': '2026-10-07', 'url': 'https://a'}, {'from': '은행', 'day': '2026-10-13', 'url': 'https://b'}]}


def has(v, word, f=()):
    got = V.check(v, f)
    assert any(word in x for x in got), (word, got)


def edit(fn):
    v = copy.deepcopy(OK)
    fn(v)
    return v


assert V.check(OK, [F]) == []
has(edit(lambda v: v['axes'].pop()), '셋에서 다섯')
has(edit(lambda v: v['axes'][0]['parts'][0].update(p=100)), '확신은')
has(edit(lambda v: v['axes'][0]['parts'][1].pop('why_none')), 'why_none')
has(edit(lambda v: v['axes'][0]['wrong'][0].update(by='내년')), '날짜(by)')
has(edit(lambda v: v['axes'][0].update(against=[])), 'against 빔')
has(edit(lambda v: v['axes'][0]['why'][0].pop('from')), '낸 곳')
has(edit(lambda v: v['axes'][1].update(id='a')), '겹침')
has(OK, '둘 이상', [dict(F, src=[F['src'][0], dict(F['src'][1], **{'from': '연방 정부'})])])   # 같은 곳 두 번은 하나다
has(OK, 'wide_why', [dict(F, wide='2027-01-10')])

late, near = V.due(OK, dt.date(2027, 1, 4))
assert late == [] and len(near) == 3
late, near = V.due(OK, dt.date(2027, 1, 5))
assert len(late) == 6
assert V.due(edit(lambda v: [a['wrong'][0].update(hit=False) for a in v['axes']]), dt.date(2027, 1, 4))[1] == []

s = V.score([F, dict(F, id='f2', wide='2027-01-10', wide_why='x'), dict(F, id='f3', wide='2026-12-20', wide_why='x'), dict(F, id='f4', told=None)])
assert [x['lead'] for x in s] == [None, 16, -5]

with tempfile.TemporaryDirectory() as t:
    os.makedirs(V.base(t))
    with open(os.path.join(V.base(t), 'view.json'), 'w') as f:
        json.dump(OK, f)
    D, S = dt.datetime(2027, 1, 3, 22, 30, tzinfo=V.KST), {'from': '석스 브리프', 'day': '2027-01-03'}
    assert V.revise(t, 'a#x', '75', '새 흔적', S, '시험', D) == (70, 75)
    assert V.revise(t, 'a#y', '그대로', '점검만', None, '시험', D) == (None, None)
    got = V.rows(os.path.join(V.base(t), 'view_log.jsonl'))
    assert [r['to'] for r in got] == [75, None] and V.parts(V.load(t))['a#x']['checked'] == '2027-01-03'
    for bad in (('a#x', '120', '이유', S), ('a#x', '60', ' ', S), ('없음', '60', '이유', S), ('a#x', '60', '이유', None), ('a#x', '60', '이유', {'from': '브리프'})):
        try:
            V.revise(t, *bad, '시험', D)
        except SystemExit:
            continue
        raise AssertionError(bad)
    assert len(V.rows(os.path.join(V.base(t), 'view_log.jsonl'))) == 2 and V.parts(V.load(t))['a#x']['p'] == 75   # 막힌 줄은 남지 않는다

    # 문장 바꾸기, 날마다의 상태
    assert V.reword(t, 'a#x.claim', '새 주장', '이유', S, '시험', D) == ('주장', '새 주장') and V.reword(t, 'line', '새 문장', '이유', S, '시험', D)[1] == '새 문장'
    for k in ('a.id', 'a#x.p', '없음.where'):
        try:
            V.reword(t, k, '글', '이유', S, '시험', D)
        except SystemExit:
            continue
        raise AssertionError(k)
    os.makedirs(os.path.join(V.base(t), 'look'))
    hit = {'key': 'a#x', 'dir': '약하게', 'big': True, 'what': '무엇', 'why': '이유', 'from': '석스 브리프', 'day': '2027-01-04'}
    J = {'day': '2027-01-04', 'round': 'am', 'line': '본 것', 'read': [{'from': '석스 브리프', 'n': 1}], 'hits': [hit]}
    src = [{'from': '석스 브리프', 'n': 1}, {'from': '석코노미', 'n': 0}]
    assert V.look_bad(J, OK, src) == []
    assert any('소화 카드' in x for x in V.look_bad(J, OK, src + [{'from': '소화 카드', 'n': 3}]))
    assert any('읽지 못함' in x for x in V.look_bad(J, OK, src + [{'from': '소화 카드', 'n': None}]))       # 못 읽은 원천을 '없음'으로 넘기지 않는다
    assert V.look_bad(dict(J, skip=[{'from': '소화 카드', 'why': '깨짐'}]), OK, src + [{'from': '소화 카드', 'n': None}]) == []
    assert V.look_bad(dict(J, hits=[]), OK, src) and V.look_bad(dict(J, hits=[dict(hit, key='z')]), OK, src) and V.look_bad([], OK, src)
    M = lambda h, d=4: dt.datetime(2027, 1, d, h, 0, tzinfo=V.KST)
    st = lambda h, d=4: [x['state'] for x in V.feed(t, M(h, d))['days']][:3]
    assert st(10) == ['아직', '바뀜', '빠짐']
    with open(os.path.join(V.base(t), 'look', '2027-01-04-am.json'), 'w') as f:
        json.dump(J, f)
    assert st(10)[0] == '확인 중' and V.health(t, M(13)) == ['2027-01-03 뷰 점검을 맺지 않음', '매주 점검이 밀린 갈래: b#x, b#y, c#x, c#y'][:1] and '오늘 저녁 점검이 없음' in V.health(t, M(22))
    hub = tempfile.mkdtemp()   # 계정 B가 쉬는 동안: 아침·저녁 점검은 늦음이 아니고, 끝나면 다시 본다. 맺음은 계속 본다
    os.makedirs(os.path.join(hub, 'core/a'))
    with open(os.path.join(hub, 'core/a/LIMIT.json'), 'w', encoding='utf-8') as f:
        json.dump({'b_hold': {'since': '2027-01-04T08:00+09:00', 'until': '2027-01-04T22:30+09:00'}}, f)
    assert '오늘 저녁 점검이 없음' not in V.health(t, M(22), hub) and '오늘 저녁 점검이 없음' in V.health(t, M(23), hub)
    with open(os.path.join(V.base(t), 'day.jsonl'), 'w') as f:
        f.write(json.dumps({'day': '2027-01-04', 'line': '그대로'}) + '\n')
    assert st(23)[0] == '그대로' and '2027-01-04' not in ' '.join(V.health(t, M(10, 5)))
    # 원천 세기: 없는 파일은 0이 아니라 '읽지 못함'
    assert {x['from']: x['n'] for x in V.sources(t, t, M(10), 'am')}['소화 카드'] == 0 and {x['from']: x['n'] for x in V.sources(t, t, M(10), 'am')}['회사 소식'] is None

if '--ledger' in sys.argv:
    L = sys.argv[sys.argv.index('--ledger') + 1]
    assert V.check(V.load(L), V.rows(os.path.join(V.base(L), 'first.jsonl'))) == []
print('모두 통과')
