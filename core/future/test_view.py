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

A = {'id': 'a', 'name': '이름', 'where': '어디로', 'money': '돈', 'traces': '흔적',
     'parts': [{'id': 'x', 'claim': '주장', 'p': 70, 'checked': '2026-12-27'}, {'id': 'y', 'claim': '주장', 'p': None, 'why_none': '이해관계', 'checked': '2026-12-27'}],
     'wrong': [{'if': '조건', 'by': '2027-01-10'}]}
OK = {'line': '한 문장', 'axes': [dict(copy.deepcopy(A), id=i) for i in 'abc']}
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
    D = dt.date(2027, 1, 3)
    assert V.revise(t, 'a#x', '75', '새 흔적', None, '시험', D) == (70, 75)
    assert V.revise(t, 'a#y', '그대로', '점검만', None, '시험', D) == (None, None)
    got = V.rows(os.path.join(V.base(t), 'view_log.jsonl'))
    assert [r['to'] for r in got] == [75, None] and V.parts(V.load(t))['a#x']['checked'] == '2027-01-03'
    for bad in (('a#x', '120', '이유'), ('a#x', '60', ' '), ('없음', '60', '이유')):
        try:
            V.revise(t, *bad, None, '시험', D)
        except SystemExit:
            continue
        raise AssertionError(bad)
    assert len(V.rows(os.path.join(V.base(t), 'view_log.jsonl'))) == 2 and V.parts(V.load(t))['a#x']['p'] == 75   # 막힌 줄은 남지 않는다

if '--ledger' in sys.argv:
    L = sys.argv[sys.argv.index('--ledger') + 1]
    assert V.check(V.load(L), V.rows(os.path.join(V.base(L), 'first.jsonl'))) == []
print('모두 통과')
