import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
import lead as L
import newsroom as N
import ruler as R


def world(weeks, skill, seed, per=6, common=.0):
    """skill: 기자마다의 실력(0이면 과거 비율에 잡음만 더함). 뒤로 갈수록 나쁜 기자는 음수(잡음이 큼)"""
    r, out = np.random.default_rng(seed), []
    for w in range(weeks):
        for q in range(per):
            x = r.normal(0, .8)
            y = int(r.random() < 1 / (1 + np.exp(-(x))))
            c = r.normal(0, common)
            for i, s in enumerate(skill):
                l = max(s, 0) * x + r.normal(0, .35 + max(-s, 0)) + c
                out.append(dict(who=f'g{i:02d}', q=f'{w}-{q}', kind='급락', week=w, p=float(1 / (1 + np.exp(-l))), base=.5, y=y))
    return out


def test_ruler():
    r = np.random.default_rng(0)
    base = {i: .5 for i in range(200)}
    a, b = r.normal(0, 1, 200), r.normal(0, 1, 200)
    f = lambda v: {i: float(1 / (1 + np.exp(-x))) for i, x in enumerate(v)}
    rows = {'가': R.forecast_row(f(a), base), '가2': R.forecast_row(f(a + r.normal(0, .1, 200)), base), '나': R.forecast_row(f(b), base)}
    g = R.report(rows)
    assert g['groups'] == [['가', '가2'], ['나']] and 1.5 < g['heads'] < 2.2, g
    u = [f't{i}' for i in range(300)]
    same = {f'c{i}': R.picks_row(u[:9] + [u[20 + i]], u) for i in range(12)}   # 위 10곳 가운데 9곳이 같은 후보 12벌
    h = R.report(same)
    assert h['heads'] < 1.4 and len(h['groups']) == 1, h
    m = {i: x for i, x in enumerate(r.normal(0, .01, 300))}
    q = R.returns_row({i: 1.3 * x for i, x in m.items()}, m)
    assert max(abs(v) for v in q.values()) < 1e-9


def test_same_answer():
    s = {'가': {'1일': '오름', '2일': '오름'}, '나': {'1일': '내림', '2일': '오름'}, '다': {'1일': '내림', '2일': '오름'}}
    assert R.same_answer(s) == {'1일': .333, '2일': 1.}


def test_exam():
    r = np.random.default_rng(1)
    u = {i: float(x) for i, x in enumerate(r.uniform(.3, .7, 40))}
    d = r.normal(0, .06, 40)
    p = {i: u[i] + d[i] for i in u}
    j = {i: v + .004 * (-1) ** i for i, v in p.items()}
    s = {i: u[i] + x for i, x in enumerate(r.normal(0, .06, 40))}     # 다른 자료를 보고 다른 쪽으로 벗어난 답
    stiff = {i: v + .03 * (-1) ** i for i, v in p.items()}               # 되풀이의 두 배 넘게 움직이지만 같은 말을 하는 답
    o = {i: float(x) for i, x in enumerate(r.uniform(.2, .8, 40))}
    assert R.entry_exam(p, j, s, {'남': o}, u)['ok']
    v = R.entry_exam(p, j, stiff, {'남': o}, u)
    assert v['move'] > 2 * max(v['noise'], 1) and not v['reads'] and v['retry'], v
    flip = {i: u[i] - d[i] for i in u}
    assert R.entry_exam(p, j, flip, {'남': o}, u, flipped=True)['ok']
    v = R.entry_exam(p, j, stiff, {'남': o}, u, flipped=True)
    assert not v['reads'] and not v['retry']
    v = R.entry_exam(p, j, s, {'쌍둥이': j}, u, days=1)
    assert not v['distinct'] and v['wait'] and not R.entry_exam(p, j, s, {'쌍둥이': j}, u, days=5)['wait']
    v = R.entry_exam(p, j, s, {'물음 적은 자리': {i: j[i] for i in range(6)}}, u)
    assert v['ok'] and v['near'] is None and v['unmet'] == ['물음 적은 자리']
    assert R.entry_exam(p, j, s, {'남': o}, u, rule=j)['copies'] and not R.entry_exam(p, j, s, {'남': o}, u, rule=j)['ok']
    assert R.entry_exam(p, j, s, {'남': o}, u, rule=s)['ok']
    y = {i: int(r.random() < v) for i, v in p.items()}
    assert R.blind_twin(p, o, y)['n'] == 40


def test_halves():
    team = [f'g{i:02d}' for i in range(8)]
    assert N.halves(N.table(world(60, [1.5, 1.2, .9, .6, .3, 0, -.6, -1.2], 4)), team) > .6
    v = [N.halves(N.table(world(40, [.4] * 8, i)), team) for i in range(12)]
    assert abs(np.mean(v)) < .3, v


def test_review_catches_bad():
    recs = world(80, [.4] * 7 + [-1.5] + [.4] * 3, 3)
    t = N.table(recs)
    team, bench = [f'g{i:02d}' for i in range(8)], [f'g{i:02d}' for i in range(8, 11)]
    x = N.review(t, team, bench, 80)
    assert x['weak'] == 'g07' and x['nominee'] in bench, x
    assert N.review(t, team, bench, 80, last_fire=70)['weak'] is None      # 석 달이 안 됐으면 기다림
    assert N.review(t, team, bench, 80, last_fire=70, cheats=['g01'])['rest'] == ['g01']
    v = N.trial(t, [k for k in team if k != 'g07'], 'g07', 'g08', 60)
    assert v['done'] and v['seat'] == 'g08', v
    same = N.table(world(80, [.4] * 8, 9))
    assert N.review(same, team, [], 80)['weak'] is None
    assert N.fire_line(N.weekly(same, team)[1], runs=30) <= N.RULE['line']


def test_shares():
    t = N.table(world(80, [.8, .8, 0, 0, 0], 5))
    team = [f'g{i:02d}' for i in range(5)]
    seats = dict(zip(team, 'AABCD'))
    s = N.shares(t, 10, team)
    assert abs(sum(s.values()) - 1) < 1e-3
    for w in range(28, 80, 4):
        s = N.shares(t, w, team, s, seats)
    assert s['g00'] > s['g02'] and s['g01'] > s['g03'] and abs(sum(s.values()) - 1) < 1e-3, s
    assert min(s['g02'], s['g03'], s['g04']) >= .028, s


def test_lone():
    pr = {'가': .5, '나': .55, '다': .2}
    s = {'가': .3, '나': .3, '다': .3, 'base': .1}
    ok = dict(why='재고가 줄었다', flip='수출이 두 번 늘면', by='2027-02-11', then=.45)
    assert [v['who'] for v in N.lone_voices(pr, .5, {'다': ok}, s, .1)] == ['다']
    assert N.lone_voices(pr, .5, {}, s, .1) == []


def test_early():
    d = ['2026-01-05', '2026-01-12', '2026-01-19', '2026-01-26', '2026-02-02']
    tr = {'먼저': [.3, .7, .7, .8, .8], '나중1': [.3, .3, .3, .7, .8], '나중2': [.3, .3, .3, .7, .8], '번복': [.8, .1, .3, .3, .8]}
    v = L.early({k: dict(zip(d, p)) for k, p in tr.items()}, .3, 1)
    assert v['먼저']['lead'] == 14 and v['먼저']['gain'] > 0 > v['나중1']['gain'] and v['번복']['knew'] == d[-1], v
    w = L.early({k: dict(zip(d, p)) for k, p in tr.items()}, .3, 0)
    assert w['먼저']['gain'] < 0 and w['먼저']['lead'] is None       # 먼저 틀리면 깎인다


def test_followed():
    r = np.random.default_rng(2)
    a = np.zeros((400, 5))
    for i in range(1, 400):
        a[i, 0] = .8 * a[i - 1, 0] + r.normal(0, 1)
        a[i, 1:] = .5 * a[i - 1, 1:] + .4 * a[i - 1, 0] + r.normal(0, .5, 4)
    assert L.followed(a, 0)[1] > 4 and L.followed(a, 1)[1] < 3


def test_alarms():
    mv = list(range(100, 3000, 145))
    v = L.alarms([m - 7 for m in mv], mv, 3000, 10)
    assert v['hit'] == 1 and v['lead'] == 7 and v['p'] < .05 and v['caught'] == 1, v
    r = np.random.default_rng(4)
    assert L.alarms(r.choice(3000, 40, replace=False).tolist(), mv, 3000, 10)['p'] > .01


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'):
            f()
            print('통과', k)
