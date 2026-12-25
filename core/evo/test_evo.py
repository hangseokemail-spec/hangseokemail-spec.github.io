#!/usr/bin/env python3
"""python3 core/evo/test_evo.py — 지어낸 시세로 적기·채점·세대·판정을 확인한다"""
import datetime as dt
import json
import os
import random
import shutil
import tempfile

import arena as A

APP = dict(name='시험', what='', how='rise', k=5, span=5, late=4)
TIME = dict(APP, how='time', k=1)


def days(n, start='2026-01-01'):
    d, out = dt.date.fromisoformat(start), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def world(cal, skill, seed=1, n=30):
    """재료 good이 그 뒤 수익을 skill만큼 맞히는 세상"""
    r, names = random.Random(seed), [f'T{i}' for i in range(n)]
    good = {(d, t): r.gauss(0, 1) for d in cal for t in names}
    px = {'SPY': {d: 100 * 1.0004 ** i for i, d in enumerate(cal)}}
    for t in names:
        v, px[t] = 100.0, {}
        for i, d in enumerate(cal):
            v *= 1 + r.gauss(0, .015) + (skill * good[(cal[i - 2], t)] if i > 1 else 0)
            px[t][d] = v
    log = [{'asof': d, 'made': d + 'T22:00:00+00:00', 'rows': [{'id': t, 't': [t], 'now': r.random(), 'mem': r.random(), 'good': good[(d, t)]} for t in names]} for d in cal[70:]]
    return log, (lambda t: px.get(t, {}))


def pool(app, log):
    return {'app': 'x', 'generation': 1, 'turned': '', 'genes': A.first(app, log[0]['rows'], log[0]['made']), 'dead': []}


def test_enter():
    cal = days(10)
    assert cal[A.enter(cal, cal[2], cal[2] + 'T23:00:00+00:00')] == cal[3]                 # 마감 뒤에 적으면 다음 날
    assert cal[A.enter(cal, cal[2], cal[3] + 'T00:30:00+00:00')] == cal[3]                 # 한국 아침
    assert cal[A.enter(cal, cal[2], cal[4] + 'T19:00:00+00:00')] == cal[5]                 # 늦게 적으면 늦게 산다
    assert A.enter(cal, cal[-1], cal[-1] + 'T23:00:00+00:00') is None


def test_lost_way_back():
    p, day = {'since': '2027-02-03T15:00:00+09:00'}, lambda asof, made, **r: [{'asof': asof, 'made': made, 'rows': [{'now': 1, **r}]}]
    many = lambda v: [{'asof': '2027-02-03', 'made': '2027-02-04T20:20:00+09:00', 'rows': [{'now': 1, 'prev': x} for x in v]}]  # noqa: E731
    assert A.lost(p, many([1] + [None] * 9)) and A.lost(p, many([1] * 10)) and not A.lost(p, many(range(10)))    # 한 줄뿐이거나 모두 같으면 차례를 못 세운다
    assert A.begun({'since': '2027-02-03'}, many(range(10))) == 0                        # 날짜만 적힌 옛 모양
    new = ('2027-02-03', '2027-02-04T20:20:00+09:00')
    assert A.lost(p, day(*new)) and not A.lost(p, day(*new, prev=0)) and not A.lost({}, day(*new))
    assert not A.lost(p, day('2027-02-02', '2027-02-03T20:20:00+09:00'))                 # 바꾸기 전에 만든 자료를 나중에 적은 것


def test_missing_price():
    """고른 것의 시세가 나중에 없어도 다음 차례로 갈아 끼우지 않는다"""
    cal = days(90)
    log = [{'asof': cal[70], 'made': cal[70] + 'T22:00:00+00:00', 'rows': [{'id': f'T{i}', 't': [f'T{i}'], 'now': 20 - i, 'mem': i} for i in range(20)]}]
    px = {f'T{i}': {d: 1.0 + (.1 if d > cal[71] and i == 5 else 0) for d in cal} for i in range(20)}      # 6등만 오른다
    px['SPY'], full = {d: 1.0 for d in cal}, None
    g = pool(APP, log)['genes']
    for gone in ((), ('T0',), ('T0', 'T1', 'T2')):
        s = list(A.grade(APP, g, log, lambda t: {} if t in gone else px[t], cal)['now'].values())[0]
        full = s if full is None else full
        assert s < 0 and abs(s) <= abs(full) + 1e-12, (gone, s)                          # 6등을 산 셈이 되면 +로 뒤집힌다


def test_part_price():
    """한 줄에 여러 종목이면 시세가 있는 것만으로 부풀리지 않는다"""
    cal = days(90)
    px = {'SPY': {d: 1.0 for d in cal}, 'UP': {d: 1.2 if d > cal[71] else 1.0 for d in cal}, 'FLAT': {d: 1.0 for d in cal}}
    day = {'made': cal[70] + 'T22:00:00+00:00', 'rows': [{'id': 'a', 't': ['UP', 'NONE']}, {'id': 'b', 't': ['FLAT']}, {'id': 'c', 't': ['NONE']}]}
    r = A.outcomes(APP, day, lambda t: px.get(t, {}), cal, 71)
    assert set(r) == {'a', 'b'} and abs(r['a'] - .15) < 1e-9 and r['b'] == 0, r           # .2와 그날 평균 .1의 가운데


def test_idle_after_switch():
    """규칙을 바꾼 직후, 전에 꾸준히 답한 방법을 '한 번도 답하지 못함'으로 지우지 않는다"""
    cal = days(140)
    log = world(cal, 0)[0]
    p = pool(APP, log)
    s = {g['id']: {d: .01 for d in range(75, 135)} for g in p['genes']}
    A.turn(APP, p, s, log[-3:], log[-1]['made'], cal, 135)
    assert not p['dead'], p['dead']


def test_top100_public():
    """공개 기록에 목표 주가의 폭을 그대로 적지 않고, 그날 화면에 있던 곳만 넣는다"""
    import apps
    d = tempfile.mkdtemp()
    put = lambda p, v: (os.makedirs(os.path.dirname(f'{d}/{p}'), exist_ok=True), json.dump(v, open(f'{d}/{p}', 'w')))  # noqa: E731
    put('core/data/analyst_view.json', {'at': '2027-01-04 20:00', 'data': {t: {'all': {'n': 5, 'buy': 3, 'sell': 1, 'pt': pt}} for t, pt in (('A', 110), ('B', 150), ('C', 120), ('Z', 999))}})
    put('fund/index.json', {'price_d': '2027-01-05', 'rows': [{'t': t, 'price': 100} for t in 'ABCZ']})
    assert apps.top100(d, None) is None
    put('core/share/board.json', {'apps': {'top100': {'names': ['A', 'B', 'C']}}})
    assert {r['id']: r['room'] for r in apps.top100(d, None)[1]} == {'A': 0, 'C': .5, 'B': 1}
    assert apps.top100(d, None)[0] == '2027-01-05'                                       # 의견보다 새 주가를 썼으면 주가의 날짜로
    put('fund/index.json', {'price_d': '2027-01-25', 'rows': []})
    assert apps.top100(d, None) is None                                                  # 의견이 묵으면 적지 않는다
    shutil.rmtree(d)


def test_switch():
    """바꾸기 전에 낸 답은 바꾼 뒤의 성적에 들지 않는다"""
    cal = days(140)
    log = world(cal, 0)[0]
    p = {'since': cal[90] + 'T21:00:00+00:00'}                                           # 이날 밤 바꿈. 이날 답(22시)은 바꾸기 전 자료
    for d in log[21:]:
        for r in d['rows']:
            r['prev'] = float(r['id'][1:])
    assert A.begun({}, log) == A.after({}, log, cal) == 0 and A.begun(p, log) == 21 and A.after(p, log, cal) == 92
    assert A.after(p, log[:21], cal) == 92 and A.enter(cal, log[21]['asof'], log[21]['made']) == 92
    for d in log[21:]:
        for r in d['rows']:
            del r['prev']
    assert A.after(p, log[:60], cal) == max(A.enter(cal, d['asof'], d['made']) for d in log[:60]) + 1


def test_switch_time():
    """시장 앱: 규칙이 바뀌면 지금 답의 버릇을 새로 재고, 다른 재료는 그대로 잰다"""
    cal = days(200)
    r, px = random.Random(3), {d: 100 * 1.001 ** i for i, d in enumerate(cal)}
    log = [{'asof': d, 'made': d + 'T22:00:00+00:00', 'rows': [{'id': 'market', 't': ['SPY'], 'now': r.random() * .1 + (.9 if i >= 60 else 0), 'mem': r.random()}]} for i, d in enumerate(cal[70:])]
    s = A.grade(TIME, pool(TIME, log)['genes'], log, lambda t: px, cal, 60)
    assert not any(131 <= i < 131 + A.SLOW for i in s['now']) and 131 + A.SLOW in s['now'] and 140 in s['mem']


def test_ties():
    rows = [{'id': str(i), 'now': 1 if i < 3 else 0} for i in range(10)]
    p = A.pick({'now': 1}, rows, 5)
    assert all(p[str(i)] == 1 for i in range(3)) and abs(sum(p.values()) - 5) < 1e-9 and abs(p['9'] - 2 / 7) < 1e-9
    assert A.pick({'x': 1}, rows, 5) is None and A.pick({'now': 1}, [{'id': 'a', 'now': 1}, {'id': 'b', 'now': 1}], 1) is None


def test_no_future():
    """앞날 시세를 바꿔도 이미 끝난 채점은 그대로"""
    cal = days(140)
    log, px = world(cal, .003)
    g = pool(APP, log)['genes']
    a = A.grade(APP, g, log, px, cal[:120])['good']
    cut = lambda t: {d: (v if d <= cal[119] else v * 9) for d, v in px(t).items()}  # noqa: E731
    b = A.grade(APP, g, log, cut, cal)['good']
    assert a and all(abs(a[i] - b[i]) < 1e-12 for i in a)


def test_born():
    cal = days(140)
    log, px = world(cal, 0)
    late = {'id': 'late', 'w': {'good': 1}, 'born': log[30]['made'], 'gen': 2}
    s = A.grade(APP, pool(APP, log)['genes'] + [late], log, px, cal)
    assert min(s['late']) > min(s['good']) and len(s['late']) == len(s['good']) - 30


def test_select():
    """실력이 있으면 확실히 나음으로 뜨고, 없으면 거의 안 뜬다"""
    cal = days(230)
    log, px = world(cal, .006)
    g = pool(APP, log)['genes']
    v = A.compare(APP, A.grade(APP, g, log, px, cal), g)
    assert v['good']['better'] and v['good']['sure'] and not v['mem']['sure'], v
    A.DRAWS, false = 400, 0
    for seed in range(20):
        log, px = world(cal, 0, seed + 10, 20)
        g = pool(APP, log)['genes']
        false += any(x['sure'] for x in A.compare(APP, A.grade(APP, g, log, px, cal), g).values())
    A.DRAWS = 4000
    print('  실력 없는 세상 20번 가운데 잘못 뜬 것', false)
    assert false <= 4


def test_slow():
    """재료가 천천히 바뀌는 세상(주간 판정, 포트 비중)에서도 우연이 실력으로 보이지 않는다"""
    cal, false, runs = days(230), 0, 40
    A.DRAWS = 400
    for seed in range(runs):
        log, px = world(cal, 0, seed + 100, 20)
        for i, d in enumerate(log):
            for a, b in zip(d['rows'], log[i - i % 20]['rows']):
                a.update(now=b['now'], mem=b['mem'], good=b['good'])
        g = pool(APP, log)['genes']
        false += any(x['sure'] for x in A.compare(APP, A.grade(APP, g, log, px, cal), g).values())
    A.DRAWS = 4000
    print('  천천히 바뀌는 실력 없는 세상', runs, '번 가운데 한 번이라도 넘은 것', false)
    assert false <= 5


def test_weight():
    """포트: 지금 방법은 지금 비중 그대로, 고른 비중보다 나으면 +"""
    cal, app = days(100), dict(APP, how='weight', k=2, span=5)
    px = {'SPY': {d: 100 for d in cal}, 'UP': {d: 1.01 ** i for i, d in enumerate(cal)}, 'FLAT': {d: 1 for d in cal}}
    log = [{'asof': cal[70], 'made': cal[70] + 'T22:00:00+00:00', 'rows': [{'id': 'p|' + t, 't': [t], 'group': 'p', 'now': w, 'mem': m} for t, w, m in (('UP', 80, 0), ('FLAT', 20, 5))]}]
    g = pool(app, log)['genes']
    s = {k: list(v.values())[0] for k, v in A.grade(app, g, log, lambda t: px[t], cal).items() if v}
    up = 1.01 ** 5 - 1
    assert abs(s['now'] - .3 * up) < 1e-9 and abs(s['mem'] + .25 * up) < 1e-9, s


def test_korean():
    cal = days(30)
    b = {d: float(i + 1) for i, d in enumerate(cal)}
    made = cal[3] + 'T07:00:00+00:00'                                                    # 한국 오후 4시, 국내 장은 이미 끝남
    i = A.enter(cal, cal[2], made)
    assert cal[i] == cal[3] and abs(A.gain(lambda t: b, cal, '379810', i, 5, made) - (b[cal[8]] / b[cal[4]] - 1)) < 1e-12
    assert A.gain(lambda t: {k: v for k, v in b.items() if k != cal[3]}, cal, 'AAPL', i, 5, made) is None      # 살 값이 그날 없으면 뺀다


def test_time():
    """늘 다 드는 방법은 0점, 미리 피한 방법은 +"""
    cal = days(200)
    v, spy, good = 100, {}, []
    for i, d in enumerate(cal):
        v *= 1 + (.01 if (i // 10) % 2 else -.01)
        spy[d] = v
    log = [{'asof': d, 'made': d + 'T22:00:00+00:00', 'rows': [{'id': 'market', 't': ['SPY'], 'now': 1, 'mem': .5, 'good': float(((i + 73) // 10) % 2)}]} for i, d in enumerate(cal[70:])]
    g = pool(TIME, log)['genes']
    s = A.grade(TIME, g, log, lambda t: spy, cal)
    own = {i: sum(s[i].values()) for i in ('now', 'good')}
    assert abs(own['now']) < 1e-9 and own['good'] > 0, own


def test_generation():
    cal = days(260)
    log, px = world(cal, .004)
    p = pool(APP, log)
    for k, w in (('bad', .1), ('bad2', .2)):
        p['genes'].append({'id': k, 'w': {'good': -1, 'now': w}, 'born': log[0]['made'], 'gen': 1})
    p['genes'].append({'id': 'empty', 'w': {'none': 1}, 'born': log[0]['made'], 'gen': 1})
    turns = 0
    for end in range(80, 260, 3):
        L = [d for d in log if d['asof'] <= cal[end - 1]]
        go = lambda: A.turn(APP, p, A.grade(APP, p['genes'], L, px, cal[:end]), L[-20:], L[-1]['made'], cal[:end])  # noqa: E731
        if L and go():
            turns += 1
            assert not go()                                                              # 같은 날 두 번 나아가지 않음
    ids, dead = [g['id'] for g in p['genes']], [g['id'] for g in p['dead']]
    assert turns >= 5 and any(x.startswith('bad') for x in dead) and 'empty' in dead and any(g['w'].get('good', 0) > .3 * sum(map(abs, g['w'].values())) for g in p['genes']) and set(A.KEEP) - {'prev'} <= set(ids), (turns, dead, ids)
    kids = [g for g in p['genes'] if g['gen'] > 1]
    print('  세대', turns, '살아 있는 것', len(ids), '무리', len({A.niche(g) for g in p['genes']}))
    assert kids and len(ids) <= A.CAP and len({A.niche(g) for g in p['genes']}) >= 3


def test_read():
    """실제 파일에서 읽은 지금 답이 그 앱의 답과 같은가"""
    import apps
    d = apps.load(A.HUB, sorted(__import__('glob').glob(os.path.join(A.HUB, 'core/brief/vault/slate/*.json')))[-1])
    rows = apps.brief(A.HUB, None)[1]
    put = [p['card'] for p in d['picked']]
    top = [r['id'] for r in sorted(rows, key=lambda r: -(r['now'] or 0))]
    assert top[:3] == [x for x in put if x in top][:3]
    assert apps.lean('상승 초입·중립 61') == .5 and apps.lean('중간(반등/조정)·수비 65') == 0 and apps.lean('상승 초입') == .75
    s = apps.seokonomy(A.HUB, None)[1]
    n = apps.load(A.HUB, sorted(__import__('glob').glob(os.path.join(A.HUB, 'core/seokonomy/next/20*.json')))[-1])
    assert [r['id'] for r in sorted(s, key=lambda r: -r['now'])][:3] == [c['sub'] for c in n['cards']]


def test_log_once():
    d = tempfile.mkdtemp()
    rows = [{'id': str(i), 't': ['A'], 'now': i} for i in range(12)]
    now = '2026-12-22T22:00:00+09:00'
    assert A.note(APP, d, ('2026-12-21', rows), now)[1] == '적음'
    assert A.note(APP, d, ('2026-12-21', rows[::-1]), now)[1] == '이미 적음'
    assert A.note(APP, d, ('2026-12-10', rows), now)[1] == '이미 적음'
    assert A.note(APP, d + '/b', ('2026-12-10', rows), now)[1].startswith('재료가 늦음')
    assert A.note(APP, d, None, now)[1] == '재료 없음'
    shutil.rmtree(d)


def test_private():
    """비공개 앱은 공개 회차에서 돌지 않는다"""
    from apps import APPS
    assert APPS['wealth']['private'] and APPS['wealth']['guard'] and APPS['criteria']['guard']
    d = json.load(open(os.path.join(A.HERE, 'status.json'))) if os.path.exists(os.path.join(A.HERE, 'status.json')) else {'apps': {}}
    assert 'wealth' not in d['apps'] and not os.path.exists(os.path.join(A.HERE, 'log', 'wealth'))


def test_tell():
    """새로 한 일이 있는 회차만 노선도에 한 장. 막힌 앱은 처음 막힌 날에만 알린다"""
    import tell
    d, now = tempfile.mkdtemp(), '2026-12-25T19:10:05+09:00'
    s = lambda today, graded=0, ready=(): {'name': '브리프', 'today': today, 'graded': graded, 'ready': list(ready)}  # noqa: E731
    assert not tell.daily(d, now, {'a': s('이미 적음')}, {'a': s('이미 적음')})
    assert not tell.daily(d, now, {'a': s('재료 없음')}, {'a': s('재료 없음')})
    assert tell.daily(d, now, {'a': s('적음')}, {'a': s('재료 없음')}) and tell.daily(d, now, {'a': s('이미 적음', 1)}, {'a': s('이미 적음', 2)})
    assert tell.daily(d, now, {}, {'a': s('적음', 3, ['mem'])})
    x = json.load(open(os.path.join(d, 'core/map/inbox/20261225-1910-겨루기-채점.json')))
    assert x['kind'] == '점검' and x['at'] == '2026-12-25T19:10+09:00' and '3건' in x['res'] and '앞선 후보' in x['res']
    for n, stage in ((33, 'first'), (0, 'final')):
        tell.trial(d, now, stage, {'tested': n, 'passed': n // 3})
    assert len(os.listdir(os.path.join(d, 'core/map/inbox'))) == 3
    shutil.rmtree(d)


def test_pb_pool():
    """석스 콜은 '사세요'가 적은 날에도 순위를 매기는 회사로 겨룬다"""
    assert len(A.apps.pb(A.HUB, None)[1]) >= 2 * A.apps.APPS['pb']['k']


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'):
            f()
            print('통과', k)
