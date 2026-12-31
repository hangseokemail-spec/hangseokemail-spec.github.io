#!/usr/bin/env python3
"""python3 core/share/test_moves.py — 답이 바뀐 것만, 한 번만, 계산법이 바뀐 것과 가려서 뽑는지 지어낸 앱으로 확인한다"""
import datetime as dt
import os
import tempfile

import board as B
import moves as M
from test_board import app, world

V0 = {a: {'code': 'c0', 'ver': 'v0'} for a in M.APPS}


class Feed:
    """날마다 앱의 답을 바꿔 넣고 게시판과 바뀜 장부를 차례로 돌린다"""
    def __init__(self, tmp):
        self.tmp, self.out = tmp, os.path.join(tmp, 'core/share')
        self.t = dt.datetime.fromisoformat('2026-12-23T08:00:00+09:00')
        self.ver, self.ans = {a: dict(v) for a, v in V0.items()}, {}

    def step(self, asof, hours=24, **ans):
        self.ans.update(ans)
        world(**{a: app(a, [(on, d, k, k) for on, (d, k) in v.items()], asof=asof, **({'uses': ('fund', 'ta'), 'mix': True} if a == 'pb' else {})) for a, v in self.ans.items()})
        self.t += dt.timedelta(hours=hours)
        B.build(self.tmp, {}, self.t.isoformat(), out=self.out)
        d, new = M.run(self.tmp, out=self.out, ver={a: dict(v) for a, v in self.ver.items()})
        self.d = d
        return new


UP, MID, DOWN = ('up', '사세요'), ('mid', '기다리세요'), ('down', '사지 마세요')


def test_change(tmp):
    f = Feed(tmp)
    assert f.step('2026-12-22', fund={'AAA': UP, 'BBB': MID}, ta={'AAA': UP}, pb={'AAA': UP}) == [], '처음 본 답은 바뀐 것이 아니다'
    assert f.step('2026-12-23') == [], '그대로면 아무것도 없다'
    got = f.step('2026-12-24', fund={'AAA': DOWN, 'BBB': MID}, pb={'AAA': MID})
    assert [(m['app'], m['on'], m['from']['k'], m['to']['k'], m['turn']) for m in got] == [('fund', 'AAA', '사세요', '사지 마세요', True), ('pb', 'AAA', '사세요', '기다리세요', True)]
    assert got[1]['by'] == [got[0]['id']], '합친 답에는 재료가 된 줄이 붙는다'
    assert not any('rule' in m or 'code' in m for m in got)
    n = f.d['seq']
    assert M.run(tmp, out=f.out, ver=f.ver)[1] == [], '같은 게시판을 두 번 읽어도 한 번만'
    back = f.step('2026-12-25', fund={'AAA': UP, 'BBB': MID}, pb={'AAA': UP})
    assert len(back) == 2 and back[0]['n'] == n + 1, '되돌아온 것도 한 줄이고 번호는 이어진다'


def test_crash(tmp):
    """줄은 썼는데 앞서 본 답을 못 적고 멈춰도 같은 줄이 두 번 쌓이지 않는다"""
    f = Feed(tmp)
    f.step('2026-12-22', fund={'AAA': UP})
    keep = open(os.path.join(f.out, 'moves_last.json')).read()
    assert len(f.step('2026-12-23', fund={'AAA': DOWN})) == 1
    open(os.path.join(f.out, 'moves_last.json'), 'w').write(keep)
    d, new = M.run(tmp, out=f.out, ver=f.ver)
    assert new == [] and len(d['moves']) == 1
    keep = open(os.path.join(f.out, 'moves.json')).read()
    assert len(f.step('2026-12-24', fund={'AAA': UP})) == 1
    open(os.path.join(f.out, 'moves.json'), 'w').write(keep)           # 견준 상태는 적었는데 줄을 못 적고 멈춘 때
    f.step('2026-12-25', fund={'AAA': UP})
    assert [(m['n'], m['to']['k']) for m in f.d['moves']] == [(1, '사지 마세요'), (2, '사세요')], '빠진 줄을 되찾는다'
    for day, x in (('2026-12-26', DOWN), ('2026-12-27', UP)):               # 두 번 이어서 못 적어도 첫 줄까지 되찾는다
        if day == '2026-12-26':
            keep = open(os.path.join(f.out, 'moves.json')).read()
        f.step(day, fund={'AAA': x})
        open(os.path.join(f.out, 'moves.json'), 'w').write(keep)
    f.step('2026-12-28')
    assert [m['n'] for m in f.d['moves']] == [1, 2, 3, 4]
    old = M.aged({'made': 'x', 'apps': {'a': {'ok': True, 'state': '정상', 'until': '2026-12-24T06:00+09:00'}}}, '2026-12-25T06:00:00+09:00')
    assert not old['apps']['a']['ok'], '게시판이 멈추면 읽을 때 정상이 아니라고 본다'


def test_words(tmp):
    """방향이 같은 이름 차이는 줄이 되지 않는다"""
    f = Feed(tmp)
    f.step('2026-12-22', chart={'AAA': ('down', '매도')})
    assert f.step('2026-12-23', chart={'AAA': ('down', '분할매도')}) == []


def test_rule(tmp):
    f = Feed(tmp)
    many = {f'T{i}': UP for i in range(40)}
    f.step('2026-12-22', ta=many, fund=many, pb=many)
    f.ver['ta']['code'] = 'c1'
    got = f.step('2026-12-22', 1, ta={**many, 'T1': DOWN})
    assert got[0].get('rule'), '같은 날짜의 종가인데 코드가 바뀐 뒤 달라진 답'
    got = f.step('2026-12-22', 1, ta={**many, 'T1': DOWN, 'T2': DOWN})
    assert 'rule' not in got[0] and got[0]['fix'], '코드가 그대로면 자료를 고친 것이라 새 답으로 친다'
    f.ver['fund']['code'] = 'c1'
    got = f.step('2026-12-23', fund={**many, 'T3': DOWN})
    assert 'rule' not in got[0] and got[0]['code'], '코드가 바뀌었어도 몇 곳뿐이면 지우지 않고 표시만 한다'
    f.ver['fund']['code'] = 'c2'
    got = f.step('2026-12-24', fund={k: MID for k in many}, pb={**many, 'T5': MID})
    assert all(m.get('rule') for m in got if m['app'] == 'fund')
    assert next(m for m in got if m['app'] == 'pb').get('rule'), '재료의 계산법이 바뀐 것이면 합친 답도 그렇다'
    B.write(os.path.join(f.out, 'facts.json'), {'facts': [{'id': 'earn:T2:x', 'kind': 'earn', 'on': 'T2', 'day': '2026-12-24', 'state': '발표됨'}]})
    f.ver['fund']['ver'] = 'v2'
    got = f.step('2026-12-24', 1, fund={**{k: MID for k in many}, 'T2': UP})
    assert 'rule' not in got[0] and got[0]['mixed'], '막 실적을 낸 회사는 지우지 않는다'
    f.ans['fund']['T2'] = UP
    f.ver['fund']['ver'] = 'v1'
    assert f.step('2026-12-25', fund={**{k: MID for k in many}, 'T2': UP, 'T1': UP})[0]['rule'] == '앱이 적은 규칙 판이 바뀜'


def test_gone(tmp):
    """답을 거둔 것은 따로 적고, 같은 답으로 돌아오면 조용하고, 다른 답으로 돌아오면 바뀐 것이다"""
    f = Feed(tmp)
    f.step('2026-12-22', fund={'AAA': UP, 'BBB': UP, 'CCC': UP})
    got = f.step('2026-12-23', fund={'CCC': UP})
    assert [(m['on'], m['to'], m['gone']) for m in got] == [('AAA', None, True), ('BBB', None, True)]
    assert f.step('2026-12-24') == [], '거둔 것은 한 번만 알린다'
    got = f.step('2026-12-25', fund={'AAA': UP, 'BBB': DOWN, 'CCC': UP})
    assert [(m['on'], m['from']['k'], m['to']['k'], m['turn']) for m in got] == [('BBB', '사세요', '사지 마세요', True)]


def test_broken(tmp):
    """못 읽은 날에는 바뀌었다고 하지 않고, 멈췄다는 것을 적고, 다시 읽히면 그사이 바뀐 것을 잡는다"""
    f = Feed(tmp)
    f.step('2026-12-22', fund={'AAA': UP})
    B.GIVERS['fund']['read'] = lambda h, x: {}['x']
    t = '2026-12-25T00:00:00+09:00'
    B.build(tmp, {}, t, out=f.out)
    d, new = M.run(tmp, out=f.out, ver=f.ver)
    assert new == [] and not d['apps']['fund']['ok'] and d['apps']['fund']['bad'].startswith('읽기 실패')
    assert [m['to']['k'] for m in f.step('2026-12-25', fund={'AAA': DOWN})] == ['사지 마세요']


def test_radar(tmp):
    """새 실적 콜만. 묵은 콜이 뒤늦게 들어온 것은 세지 않는다"""
    f = Feed(tmp)
    f.step('2026-12-23', radar={'AAA': (None, '2026-09-20')})
    B.write(os.path.join(f.out, 'facts.json'), {'facts': [{'id': 'earn:CCC:FY27Q1', 'kind': 'earn', 'on': 'CCC', 'state': '발표됨', 'day': '2026-12-24'}, {'id': 'earn:CCC:FY26Q4', 'kind': 'earn', 'on': 'CCC', 'state': '발표됨', 'day': '2026-09-24'}, {'id': 'earn:CCC:FY27Q2', 'kind': 'earn', 'on': 'CCC', 'state': '예정', 'day': '2026-12-24'}]})
    got = f.step('2026-12-25', radar={'AAA': (None, '2026-09-20'), 'BBB': (None, '2026-08-01'), 'CCC': (None, '2026-12-24')})
    assert [(m['on'], m['from'], m['fact']) for m in got] == [('CCC', None, 'earn:CCC:FY27Q1')]


def test_real():
    """진짜 게시판에서 앱 이름과 계산 코드 자리가 맞는지"""
    import importlib
    import givers
    G = importlib.reload(givers).GIVERS
    for a, x in M.APPS.items():
        assert a in G, a
        v = M.version(B.HUB, a)
        assert not x.get('code') or v['code'], f'{a} 계산 코드를 못 찾음'
        assert not x.get('ver') or (v['ver'] and 'None' not in v['ver']), f'{a} 규칙 판 칸을 못 찾음'
        for p in x.get('code', ()):
            assert '*' in p or os.path.exists(os.path.join(B.HUB, p)), p


if __name__ == '__main__':
    for name, t in list(globals().items()):
        if name.startswith('test_'):
            if t.__code__.co_argcount:
                with tempfile.TemporaryDirectory() as d:
                    t(d)
            else:
                t()
            print('통과', name)
