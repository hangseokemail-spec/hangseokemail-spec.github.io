#!/usr/bin/env python3
"""python3 core/evo/find/test_find.py — 지어낸 자료로 식·시험·주기·검증을 확인한다. 바깥에 나가지 않는다"""
import datetime as dt
import json
import os
import random
import sys
import tempfile
from array import array

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import back  # noqa: E402
import change  # noqa: E402
import data  # noqa: E402
import expr as X  # noqa: E402
import find  # noqa: E402

KST = find.KST


class World:
    """회사 120곳, 14년. 거래량이 많은 회사가 그 뒤 skill만큼 더 오른다"""
    hub = data.HUB

    def __init__(self, skill, seed=1, n=120):
        r, d = random.Random(seed), dt.date(2008, 1, 1)
        self.days = []
        while d.year < 2026:
            if d.weekday() < 5:
                self.days.append(d.isoformat())
            d += dt.timedelta(days=1)
        self.got, self.b = {}, {}
        for t in ['spy'] + [f'T{i}' for i in range(n)]:
            c, v, x, heat = array('d'), array('d'), 100.0, 0.0
            for i in range(len(self.days)):
                if i % 20 == 0:
                    heat, old = r.gauss(0, 1), heat
                x *= 1 + r.gauss(.0003, .015) + (skill * old if t != 'spy' else 0)
                c.append(x)
                v.append(1e6 * (2.7 ** (heat / 2)))
            self.b[t] = (self.days, c, v)
        self.names = [t for t in self.b if t != 'spy']

    def bars(self, t):
        return self.b.get(t)

    fund = lambda self, t: None  # noqa: E731
    day_maker = data.Data.day_maker


def cand(e, track='stock', i=None):
    return {'id': i or e, 'track': track, 'name': e, 'expr': e}


def test_words():
    for e, t in (("last(c,-1)", 'stock'), ("rank(ttm('ni',0),60)", 'stock'), ("rank(rank(c,20),60)", 'stock'), ("__import__('os')", 'stock'), ("last(vix,0)", 'stock'), ("ret(c,5000)", 'stock'), ("3", 'stock'), ("c.x", 'stock'), ("last(spy,0)", 'regime')):
        try:
            X.compile_(e, t)
        except X.Bad:
            continue
        raise AssertionError(e)


def test_no_future():
    """앞날 시세를 바꿔도 그날의 값은 그대로"""
    w = World(0, n=3)
    f = [X.compile_(e, 'stock') for e in ('ret(c,250)-ret(c,20)', 'corr(c,spy,60)', 'ma(dv,20)/ma(dv,60)', 'since_hi(c,252)', 'path(rel(c,spy),60)')]
    day = w.days[1500]
    a = [g(w.day_maker('T0', ['c', 'v', 'spy'])(day)) for g in f]
    for t in ('T0', 'spy'):
        d, c, v = w.b[t]
        w.b[t] = d, array('d', list(c[:1501]) + [x * 3 for x in c[1501:]]), array('d', list(v[:1501]) + [x * 9 for x in v[1501:]])
    assert all(x is not None for x in a) and a == [g(w.day_maker('T0', ['c', 'v', 'spy'])(day)) for g in f]


def test_rank_of():
    """rank 안의 셈: 날마다 따로 셈해 순위를 매긴 것과 같고, 줄 이름만 적으면 오늘 값"""
    w = World(0, n=1)
    at = w.day_maker('T0', ['c', 'v'])
    f, g = X.compile_('rank(sd(c,20),120)', 'move'), X.compile_('sd(c,20)', 'move')
    for i in (900, 905, 1500):
        v = [g(at(d)) for d in w.days[i - 119:i + 1]]
        assert abs(f(at(w.days[i])) - (sum(x < v[-1] for x in v) + .5) / 120) < 1e-9
    assert f(at(w.days[60])) is None
    assert X.compile_('1 if last(c,0) > 0 and last(c,0) < 0 else 2', 'move')(at(w.days[900])) == 2
    a, b = X.compile_('dv/ma(dv,60)', 'move'), X.compile_('last(dv,0)/ma(dv,60)', 'move')
    assert a(at(w.days[900])) == b(at(w.days[900]))


def test_exam():
    """정말 맞히는 재료는 두 시험을 모두 넘고, 거꾸로 적은 것과 이미 쓰는 것은 떨어진다"""
    w = World(.0012)
    C = [cand('last(v,0)'), cand('-last(v,0)'), cand('ret(c,20)*-2')]
    for stage in ('first', 'final'):
        r = back.stock(w, 'stock', C, stage, w.names)
        assert r['last(v,0)']['ok'] and r['last(v,0)']['t'] > 3 and not r['-last(v,0)']['ok'] and not r['ret(c,20)*-2']['ok'], (stage, r)


def test_noise():
    """아무것도 못 맞히는 재료가 두 시험을 모두 넘는 비율. '조금이라도'가 기준이라 0은 아니다"""
    w = World(0, seed=5)
    C = [cand(e) for e in ('last(v,0)', '-last(v,0)', 'last(v,20)', '-last(v,20)', 'last(v,40)', '-last(v,40)', 'last(v,60)', '-last(v,60)', 'last(v,80)', '-last(v,80)', 'last(v,100)', '-last(v,100)')]
    a, b = back.stock(w, 'stock', C, 'first', w.names), back.stock(w, 'stock', C, 'final', w.names)
    n = sum(a[c['id']]['ok'] and b[c['id']]['ok'] for c in C)
    print('  못 맞히는 재료', len(C), '개 가운데 1차를 넘은 것', sum(x['ok'] for x in a.values()), '둘 다 넘은 것', n)
    assert n <= 4


def test_exam_keeps_each_track():
    """갈래 하나가 끝날 때마다 저장한다. 다음 갈래에서 끊겨도 끝난 갈래의 결과는 남는다(12/26 75분 초과로 모두 사라졌던 일)"""
    book = {'cands': {k: {'id': k, 'track': t, 'name': k, 'expr': '-ret(spy,5)'} for k, t in (('a', 'market'), ('b', 'regime'))}}
    seen, m, g = [], back.market, back.regime

    def cut(*_):
        raise KeyboardInterrupt
    back.market, back.regime = lambda D, c, s: {x['id']: {'ok': True, 'why': '보탬이 됨', 'add': 1} for x in c}, cut
    try:
        back.exam(None, book, 'first', keep=lambda: seen.append(sorted(k for k, c in book['cands'].items() if 'first' in c)))
    except KeyboardInterrupt:
        pass
    finally:
        back.market, back.regime = m, g
    assert seen == [['a']], seen


def test_regime_reuses_what_it_counted():
    """rank(셈, n)은 날마다 처음부터 다시 셈하지 않는다. 한 나라의 줄 묶음(S)을 날마다 새로 만들면 250배 느려진다"""
    G = back.regime_arena(data.HUB)
    r, d, x, days, c = random.Random(3), dt.date(2005, 1, 3), 100.0, [], array('d')
    while len(days) < 2600:
        if d.weekday() < 5:
            x *= 1 + r.gauss(.0002, .02)
            days.append(d.isoformat())
            c.append(x)
        d += dt.timedelta(days=1)

    class D:
        hub = data.HUB
        bars = staticmethod(lambda t: (days, c, None) if t == next(iter(G.WORLD)) else None)
    n, sd = [0], X.FN['sd']
    X.FN['sd'] = (sd[0], sd[1], lambda *a: (n.__setitem__(0, n[0] + 1), sd[2](*a))[1])
    try:
        R = back.rebounds(D, [{'expr': 'rank(sd(c,60),250)'}])
    finally:
        X.FN['sd'] = sd
    assert len(R) > 50 and n[0] <= len(days), (len(R), n[0])


def test_cli():
    """답은 일감 통로 결과의 result 칸에 있고, 쓸 후보가 없으면 받은 것으로 치지 않는다"""
    import types
    d, keep = tempfile.mkdtemp(), (sys.modules.get('cli_now'), find.HUB, os.environ.pop('RUNNER_JOB', None))

    def run(req, who):
        with open(os.path.join(d, f"{req['id']}.{who[0]}.json"), 'w', encoding='utf-8') as f:
            json.dump({'id': req['id'], 'model': 'm', 'result': {'ok': True}}, f)
        return {who[0]: '끝'}
    sys.modules['cli_now'] = types.SimpleNamespace(run=run, OUT=d)
    try:
        assert find.cli('gpt', 'x', '물음', '제목') == {'ok': True}
    finally:
        sys.modules.pop('cli_now')
        if keep[0]:
            sys.modules['cli_now'] = keep[0]
        if keep[2]:
            os.environ['RUNNER_JOB'] = keep[2]


def test_due():
    find.BOX = tempfile.mkdtemp()                       # 실제 받은 답 폴더를 보지 않는다
    at = lambda s: dt.datetime.fromisoformat(s).replace(tzinfo=KST)  # noqa: E731
    assert find.due(at('2026-12-23T09:00')) == ('20261219', '202612') and find.due(at('2026-12-26T12:00'))[0] == '20261226' and find.due(at('2026-12-26T11:59'))[0] == '20261219'
    assert find.due(at('2027-01-03T13:59'))[1] == '202612' and find.due(at('2027-01-03T14:00'))[1] == '202701'
    book = {'cands': {}}
    S = {'since': '20261226', 'since_month': '202701', 'weeks': {}, 'months': {}}
    assert find.jobs(S, book, at('2026-12-23T09:00'))[2] == [] and 'ask' in find.jobs(S, book, at('2026-12-26T12:10'))[2]
    assert 'first' not in find.jobs(S, book, at('2026-12-26T12:10'))[2] and 'first' in find.jobs(S, book, at('2026-12-27T14:10'))[2]
    assert 'first' in find.jobs(S, book, at('2027-01-01T12:10'))[2]                       # 빠진 회차는 끝날 때까지 날마다 다시 나온다


def test_take_and_breed():
    book = {'cands': {}}
    got = find.take(book, '말머리 {"cands": [{"track":"stock","name":"ㄱ","expr":"ret( c, 60 )"},{"track":"stock","expr":"ret(c,60)"},{"track":"stock","expr":"나쁜 식("},{"track":"market","name":"ㄴ","expr":"ret(spy,60)"}]} 꼬리', 'gpt', '20261226')
    assert len(got) == 2 and len(book['takes'][0]['no']) == 2
    for c in book['cands'].values():
        c['first'] = {'ok': True, 'add': .01}
    n = find.breed(book, '20261226')
    mix = [c for c in book['cands'].values() if c['by'] == 'mix']
    assert n == len(mix) >= 3 and all(X.compile_(c['expr'], c['track']) and c['parts'] and c['from'] for c in mix)
    assert find.breed({'cands': {k: dict(v) for k, v in book['cands'].items() if v['by'] != 'mix'}}, '20261226') == n       # 같은 주는 같은 결과


def test_exam_does_not_leak():
    """마지막 시험의 결과가 달라도 섞는 부모와 물음 글은 같다"""
    import ask
    out = []
    for add in (.9, -.9):
        book = {'cands': {}}
        find.take(book, '{"cands": [' + ','.join('{"track":"stock","name":"%d","expr":"ret(c,%d)"}' % (n, n) for n in (30, 60, 90, 120)) + ']}', 'gpt', '20261226')
        for i, c in enumerate(book['cands'].values()):
            c['first'] = {'ok': True, 'add': .01 * (i + 1)}
        c = next(iter(book['cands'].values()))
        c.update(final={'ok': add > 0, 'add': add}, say='마지막 시험 넘음' if add > 0 else '마지막 시험에서 떨어짐')
        find.breed(book, '20261226')
        out.append(([x['expr'] for x in book['cands'].values()], [ask.seen(x) for x in book['cands'].values()]))
    assert out[0] == out[1] and '마지막' not in ' '.join(out[0][1])


def test_seats_by_first():
    """앱을 나누고 자리를 주는 차례도 1차 점수로만"""
    out = []
    for flip in (1, -1):
        c = {str(n): {'id': str(n), 'track': 'stock', 'first': {'ok': True, 'add': .01 * n, 'by': {'20': {'t': n}, '60': {'t': 2}}}, 'final': {'ok': True, 'add': .01 * n * flip, 'by': {'20': {'t': 5 * flip}, '60': {'t': 1}}}} for n in range(1, 5)}
        find.assign({'cands': c})
        out.append({k: v['apps'] for k, v in c.items()})
    assert out[0] == out[1]


def test_mended_answer_is_read_again():
    import tempfile
    old, find.BOX = find.BOX, tempfile.mkdtemp()
    put = lambda s: open(f'{find.BOX}/gpt-20261226.json', 'w').write(s)  # noqa: E731
    try:
        book = {'cands': {}}
        put('{"cands": [')
        assert find.unread(book) and find.collect(book, '20261226') == 0 and not find.unread(book)          # 깨진 채로는 한 번만
        put('{"cands": [{"track": "stock", "name": "a", "expr": "ret(c,33)"}]}')
        assert find.collect(book, '20261226') == 1 and not find.unread(book) and not book['broken']
    finally:
        find.BOX = old


def test_late_tells_empty_week_and_broken_file():
    import tempfile
    d, old = tempfile.mkdtemp(), (find.STATE, find.BOOK, find.BOX)
    find.STATE, find.BOOK, find.BOX = f'{d}/s.json', f'{d}/b.json', d
    now = dt.datetime(2026, 12, 30, 19, tzinfo=find.KST)
    week, month = find.due(now - dt.timedelta(days=3))
    try:
        for tested, broken, n in ((3, {}, 0), (0, {}, 1), (3, {'gpt.json': 'x'}, 1), (3, {'gone.json': 'x'}, 0)):
            find.save(find.STATE, {'since': '20261219', 'since_month': '202612', 'at': now.isoformat(), 'weeks': {week: {'done': 'x', 'tested': tested}}, 'months': {month: {'done': 'x'}}})
            find.save(find.BOOK, {'cands': {}, 'broken': broken})
            open(f'{d}/gpt.json', 'w').close()
            assert len(find.late(now)) == n, find.late(now)
    finally:
        find.STATE, find.BOOK, find.BOX = old


def test_unlisted():
    import tempfile
    at, d = lambda t: dt.datetime.fromisoformat(t + '+09:00'), tempfile.mkdtemp()  # noqa: E731
    assert find.unlisted(at('2027-01-02T10:00'), d) is None and find.unlisted(at('2027-01-02T19:10'), d) == 'chart/db/xsig/prereg/2027-01.json' and find.unlisted(at('2026-12-25T19:10'), d) is None
    os.makedirs(f'{d}/chart/db/xsig/prereg')
    f = f'{d}/chart/db/xsig/prereg/2027-01.json'
    for body, ok in (('', False), ('{}', False), ('{"candidates": []}', True)):          # 0바이트 파일은 등록한 것이 아니다
        with open(f, 'w', encoding='utf-8') as h:
            h.write(body)
        assert (find.unlisted(at('2027-01-03T10:00'), d) is None) == ok
    assert find.sent(f) and not find.sent(f + 'x')
    os.makedirs(f'{d}/chart/db/xsig/prereg/done')
    os.replace(f, f'{d}/chart/db/xsig/prereg/done/2027-01.json')
    assert find.sent(f)


def test_change():
    """아스트라가 답하지 않으면 바뀌지 않고, 막으면 끝나고, 맞다고 하면 다음 사람에게 간다. 지켜야 할 앱은 석스님께 여쭙는 편지까지만"""
    hub, led, now = tempfile.mkdtemp(), tempfile.mkdtemp(), dt.datetime(2027, 1, 3, 14, tzinfo=KST)
    row = {'id': 'x_a', 'w': {'now': .7, 'x_a': .3}, 'versus': {'blocks': 3, 'diff': .1, 'every': .1}}
    for home, key, g in ((hub + '/core/evo', 'etf', {}), (hub + '/core/evo', 'chart', {}), (hub + '/core/evo', 'criteria', {'guard': 'ㄱ'}), (led + '/wealth/evo', 'wealth', {'guard': 'ㄱ'})):
        s = change.load(home + '/status.json', {'apps': {}})
        s['apps'][key] = {'name': key, 'what': '', 'ready': ['x_a'], 'rows': [dict(row, w={'now': .7, 'x_a' if key in ('etf', 'chart') else 'x_' + key: .3})], **g}       # 차트는 ETF와 같은 재료라 제안되지 않는다
        change.save(home + '/status.json', s)
    assert change.propose(hub, led, '202703', now).count('비공개') == 1 and len(change.waiting(hub, led)) == 3

    def dead(*a):
        raise RuntimeError('한도')
    assert len(change.verify(hub, led, now, dead)) == 3 and len(change.waiting(hub, led)) == 3 and not os.path.exists(hub + '/core/b')
    assert not change.verify(hub, led, now, lambda who, rid, p, t: {'ok': 'evo-change-criteria' not in rid, 'why': 'ㄱ'})
    assert len(os.listdir(hub + '/core/b/inbox')) == 1 and not os.path.exists(hub + '/core/signal') and len(os.listdir(led + '/mail/finance/in')) == 1
    assert '석스님께 한 번 여쭙는다' in open(led + '/mail/finance/in/' + os.listdir(led + '/mail/finance/in')[0], encoding='utf-8').read()
    assert not change.waiting(hub, led) and change.propose(hub, led, '202703', now) == []                                    # 새 결과가 없으면 다시 묻지 않는다
    s = change.load(hub + '/core/evo/status.json')
    s['apps']['criteria']['rows'][0]['versus']['blocks'] = 4
    change.save(hub + '/core/evo/status.json', s)
    assert change.propose(hub, led, '202703', now) == ['criteria:x_a']


def test_own():
    """앱마다 다른 재료를 받고, 앱의 고유한 방식이 절반보다 적게 남는 방법은 제안하지 않는다"""
    good = lambda i, a, b: {'id': f'c{i}', 'track': 'stock', 'final': {'ok': True, 'add': 1 / (i + 1), 'by': {'20': {'t': a}, '60': {'t': b}}}}  # noqa: E731
    book = {'cands': {f'c{i}': good(i, i % 2, .5) for i in range(8)}}
    find.assign(book)
    A = {k: set(c['apps']) for k, c in book['cands'].items()}
    seat = {a: [k for k in A if a in A[k]] for a, t in find.APPS.items() if t == 'stock'}
    assert all(len(v) == 2 for v in A.values()) and A['c1'] == {'chart', 'etf'} and not A['c0'] & {'chart', 'etf'} and max(map(len, seat.values())) <= find.SEATS, A
    book['cands']['c9'] = good(0, 9, 0)
    find.assign(book)
    assert {k: set(book['cands'][k]['apps']) for k in A} == A
    assert change.own({'x_a': 1}) == 0 and change.own({'now': .7, 'x_a': .3}) == .7 and change.own({'now': .3, 'mem': .7}) == .3


def test_same_value():
    """과거 시험과 날마다의 기록이 같은 값을 낸다"""
    w = World(0, n=2)
    e = 'ret(spy,60)'
    v = X.compile_(e, 'market')
    i = 2000
    got = data.pct_now(v, w.day_maker('spy', v.used, stock=False), w.days, w.days[i])
    raw = [v(w.day_maker('spy', v.used, stock=False)(w.days[j])) for j in range(i - 755, i + 1, 5)]
    assert abs(got - (sum(x < raw[-1] for x in raw[:-1]) / len(raw[:-1]))) < .01



def test_heard():
    """여섯 앱 몫을 한 번에 받고, 쓴 것만 그대로 나머지는 안씀으로 답한다. 받지 않은 것을 적으면 아무것도 남기지 않는다"""
    import tempfile
    from unittest import mock
    import heard as H
    t = '2026-12-25T15:00:00+09:00'
    it = [{'id': f'rep{i}', 'from': 'reports', 'rev': 1, 'kind': '리포트', 'about': '업종', 'on': ['x'], 'line': f'내용 {i}', 'day': '2026-12-25'} for i in (1, 2)]
    with tempfile.TemporaryDirectory() as L, mock.patch.object(H.lane, 'items', lambda *a, **k: it), mock.patch.object(H.lane, 'matched', lambda *a: True):
        os.mkdir(os.path.join(L, 'wealth'))
        got = H.read(L, t)
        assert len(got) == 2 and got[0]['apps'] == H.APPS and len(H.APPS) == 6
        for bad in ({'name': 'reports/none', 'app': 'wind', 'did': '참고', 'why': 'x'}, {'name': 'reports/rep1', 'app': 'wind', 'did': '반영', 'why': 'x'}):
            try:
                H.done(L, [bad], t)
                raise SystemExit('막지 못함')
            except ValueError:
                assert not H.lane.log(L, 'wind', 'used')
        assert H.done(L, [{'name': 'reports/rep1', 'app': 'wind', 'did': '참고', 'why': '떠올림'}], t) == 12 and H.done(L, [], t) == 0


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'):
            f()
            print('통과', k)
