#!/usr/bin/env python3
"""python3 core/evo/test_plan.py — 계획표가 모든 앱을 채우고, 기록이 자라면 저절로 바뀌는지"""
import datetime as dt
import json
import os
import re
import tempfile

import plan as P

HUB = os.path.dirname(os.path.dirname(P.HERE))
NOW = dt.datetime(2026, 12, 25, 12, 0, tzinfo=P.KST)
APPS = set('radar research chart ta fund top100 etf guru future brief seoko regime wind criteria stance pb ports acct alert'.split())
CAN = {'a1': {'id': 'a1', 'name': '새 재료', 'track': 'market', 'first': {'ok': True}, 'final': {'ok': True}}}


def put(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(d if isinstance(d, str) else json.dumps(d, ensure_ascii=False))


def test_every_app_is_filled():
    t = P.table(HUB, None, NOW)
    assert set(t['apps']) == APPS and not t['bad'], t['bad']
    for k, x in t['apps'].items():
        for f in ('judge', 'find', 'find_by', 'find_at', 'test', 'test_by', 'test_at', 'live', 'swap', 'swap_by', 'back', 'drop'):
            assert x.get(f), f'{k}: {f} 빔'
        assert all(c.get('name') and c.get('state') for c in x['cands']) and x['next'] == sorted(x['next'], key=lambda n: n['d'])
        assert not re.search(r'\b(x_|now|mem)\b|undefined|None', json.dumps([c['name'] for c in x['cands']], ensure_ascii=False)), k      # 코드 이름이 새지 않게
    assert all(t['apps'][k]['ask'] and '석스님' in t['apps'][k]['swap_by'] for k in ('acct', 'criteria', 'alert'))


def test_dates():
    assert P.ahead('2026-12-24', 1, {'2026-12-25'}) == '2026-12-28' and P.sunday('2026-12-25') == '2027-01-03' and P.sunday('2027-01-04', (1, 4, 7, 10)) == '2027-04-04'
    assert P.weekday('2026-12-26', 5) == '2026-12-26' and P.monthly('2026-12-25', 2) == '2027-01-02'


def test_grows_by_itself():
    d = tempfile.mkdtemp()
    gene = lambda blocks, diff: {'id': 'now+x_a1', 'w': {'now': .7, 'x_a1': .3}, 'gen': 1, 'versus': {'blocks': blocks, 'diff': diff, 'need': 4}}  # noqa: E731
    app = {'how': 'time', 'span': 10}
    log = lambda n: ''.join(json.dumps({'asof': f'2026-{1 + i // 28:02d}-{1 + i % 28:02d}', 'made': f'2026-{1 + i // 28:02d}-{1 + i % 28:02d}T10:00'}) + '\n' for i in range(n))  # noqa: E731
    put(f'{d}/log/wind/a.jsonl', log(3))
    put(f'{d}/status.json', {'apps': {'wind': {'graded': 0, 'rows': [{'id': 'now', 'w': {'now': 1}}, gene(0, None)]}}})
    a = P.arena(HUB, d, 'wind', app, CAN, '2026-01-04', set())
    assert [r['name'] for r in a['rows']] == ['지금 방법에 새 재료 섞기'] and a['rows'][0]['say'] == '아직 결과 없음' and a['rows'][0]['need'] == 4
    assert a['grade'] == P.ahead('2026-01-03', 28, set()) and a['first'] == P.sunday(P.ahead(a['grade'], 30, set()))      # 스무 번 쌓인 뒤부터 채점, 네 묶음째가 끝난 뒤 첫 일요일이 바꿀 수 있는 첫날
    put(f'{d}/status.json', {'apps': {'wind': {'graded': 25, 'ready': [], 'rows': [{**gene(3, .01), 'versus': {'blocks': 3, 'diff': .01, 'need': 4, 'last': '2027-03-25'}}]}}})
    put(f'{d}/log/wind/a.jsonl', log(40))
    b, c = (P.arena(HUB, d, 'wind', app, CAN, day, set()) for day in ('2027-04-01', '2027-04-08'))
    assert b['first'] == c['first'] == P.sunday(P.ahead('2027-03-25', 20, set()))                 # 날이 지나도 밀리지 않는다
    assert b['rows'][0]['say'] == '지금보다 나음, 아직 확실하지 않음' and b['rows'][0]['done'] == 3 and b['grade'] is None


def test_broken_is_not_zero():
    """깨진 파일을 후보 0개로 보이지 않는다"""
    d, old = tempfile.mkdtemp(), P.load
    put(f'{d}/log/wind/a.jsonl', json.dumps({'asof': '2026-12-24', 'made': '2026-12-25T10:00'}))
    for body in (None, '{', '{"apps": {}}'):
        if body:
            put(f'{d}/status.json', body)
        try:
            P.arena(HUB, d, 'wind', {'how': 'time', 'span': 10}, CAN, '2026-12-25', set())
            raise AssertionError(body)
        except P.Unread:
            pass

    def torn(*p, **k):
        if p[-1].endswith('book.json') and 'find' in p[-1]:
            raise P.Unread('book.json')
        return old(*p, **k)
    P.load = torn
    try:
        t = P.table(HUB, None, NOW)
    finally:
        P.load = old
    assert t['bad'] == ['book'] and t['sum']['bad'] and t['apps']['brief']['cands'][0]['state'].startswith('기록을 읽지 못함') and len(t['apps']['brief']['cands']) > 1


def test_hand_turns_by_itself():
    d = tempfile.mkdtemp()
    c = {'hand': [{'name': 'ㄱ', 'state': '과거 시험 중', 'next': '2026-12-25', 'what': 'ㄴ', 'done': 'r/a.md'}, {'name': 'ㄷ', 'state': '찾는 중', 'next': '2026-12-25', 'what': 'ㄹ', 'done': 'L:b.json'}]}
    s = lambda day, L=None: [x['state'] for x in P.hands(c, d, L, day)]  # noqa: E731
    assert s('2026-12-25') == ['과거 시험 중', '찾는 중'] and s('2026-12-26') == ['과거 시험 중, 늦음', '찾는 중, 늦음']
    put(f'{d}/r/a.md', 'x'), put(f'{d}/b.json', '{}')
    assert s('2026-12-26', d) == ['결과 나옴, 확인 중'] * 2 and s('2026-12-26')[1].endswith('늦음')


def test_one_broken_app_does_not_stop_the_rest():
    old, P.fund = P.fund, lambda *a: 1 / 0
    try:
        t = P.table(HUB, None, NOW)
    finally:
        P.fund = old
    assert t['bad'] == ['fund'] and t['apps']['chart']['cands']


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'):
            f()
            print('통과', k)
