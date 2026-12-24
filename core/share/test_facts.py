#!/usr/bin/env python3
"""python3 core/share/test_facts.py — 지어낸 원천으로 사실 파일을 확인한다"""
import json
import os
import tempfile

import facts as F

NOW = '2026-12-24T09:30:00+09:00'
COLS = ['date', 'symbol', 'hour', 'epsEstimate', 'revenueEstimate', 'epsActual', 'revenueActual', 'quarter', 'year']


def put(tmp, path, d):
    p = os.path.join(tmp, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False)


def hub(tmp, rows, radar=(), at='2026-12-24 08:00 KST'):
    put(tmp, 'core/share/board.json', {'apps': {}, 'notes': [{'app': 'fund', 'on': t} for t in ('AAA', 'BBB')]})
    put(tmp, 'core/data/earnings_cal.json', {'at': at, 'cols': COLS, 'rows': rows})
    put(tmp, 'radar/latest.json', {'built': '2026-12-24T08:00+09:00', 'items': list(radar)})


def row(day, t='AAA', eps=None, rev=None, q=4, y=2026):
    return [day, t, 'amc', 1.0, 100e6, eps, rev, q, y]


def test_name(tmp):
    """발표일이 옮겨져도 이름은 하나다. 다루지 않는 회사는 넣지 않고, 달력에서 사라진 예정은 거둔다"""
    hub(tmp, [row('2026-12-29'), row('2026-12-29', 'ZZZ')])
    a, _ = F.earnings(tmp, {}, None, NOW)
    assert list(a) == ['earn:AAA:2026Q4'] and a['earn:AAA:2026Q4']['state'] == '예정'
    hub(tmp, [row('2027-01-05', q=1, y=2027)])                       # 원천이 분기 이름까지 바꿔도
    b, _ = F.earnings(tmp, a, None, NOW)
    assert list(b) == ['earn:AAA:2026Q4'] and b['earn:AAA:2026Q4']['day'] == '2027-01-05' and b['earn:AAA:2026Q4']['moved'] == '2026-12-29'
    hub(tmp, [row('2027-01-20', 'BBB')])
    assert list(F.earnings(tmp, b, None, NOW)[0]) == ['earn:BBB:2026Q4']


def test_earn(tmp):
    """원천마다 안 시각과 값을 남기고, 가장 먼저 안 때를 쓴다. 회계 기준과 조정 기준 주당순이익은 다른 칸이다. 갈린 값은 지우지 않는다"""
    r = {'t': 'AAA', 'call_date': '2026-12-23', 'made_at': '2026-12-24T09:00:00+09:00', 'numbers': {'revenue': 120.0, 'eps': 3.0}, 'guide': []}
    hub(tmp, [row('2026-12-23')])
    a, _ = F.earnings(tmp, {}, None, NOW)
    assert a['earn:AAA:2026Q4']['state'] == '늦음', '다음 날 아침 9시가 지나도 값이 없음'
    hub(tmp, [row('2026-12-23', eps=4.0, rev=101e6)], [r])
    f = F.earnings(tmp, a, None, NOW)[0]['earn:AAA:2026Q4']
    assert f['state'] == '발표됨' and f['v'] == {'revenue': 120.0, 'eps_gaap': 3.0, 'eps_adj': 4.0} and f['known_at'].startswith('2026-12-24T08:00') and 'first' not in f
    assert f['differs'] == [{'k': 'revenue', 'src': 'finnhub', 'v': 101.0, 'kept': 120.0}] and '예상' not in F.words(f).split('주당')[0]
    r['numbers']['revenue'] = 101.0                                  # 원천이 스스로 고치면 어긋남이 사라진다
    hub(tmp, [row('2026-12-23', eps=4.0, rev=101e6)], [r])
    assert not F.earnings(tmp, {f['id']: f}, None, NOW)[0][f['id']]['differs']


def fake(ref, last):
    """last 달까지만 있는 지표"""
    return lambda sid, start: {m: 100 * 1.003 ** (20 - k) for k in range(18) for m in [F.back(ref, k)] if m <= last}


def test_macro(tmp):
    """발표 시각 전에는 예정, 지났는데 새 달 값이 없으면 기다리다 늦음, 오면 앞달과 함께. 못 읽은 것은 '없음'과 다르게 남는다"""
    put(tmp, 'core/share/macro_days.json', {k: {'time': '08:30', 'days': {'2026-12': '2027-01-13'} if k == 'cpi' else {}} for k in F.MACRO})
    run = lambda now, ask, had=None: F.macro(tmp, had or {}, now, ask, None)  # noqa: E731
    i = 'macro:cpi:2026-12'
    a, _ = run('2027-01-13T22:29:00+09:00', None)
    assert a[i]['state'] == '예정' and a[i]['at'] == '2027-01-13T22:30+09:00'
    assert run('2027-01-13T22:40:00+09:00', fake('2026-12', '2026-11'))[0][i]['state'] == '예정', '지난달 값을 새 값으로 알면 안 됨'
    assert run('2027-01-14T00:40:00+09:00', fake('2026-12', '2026-11'))[0][i]['state'] == '늦음'

    def broken(sid, start):
        raise RuntimeError('막힘')
    b, feeds = run('2027-01-13T22:40:00+09:00', broken)
    assert not feeds['macro']['ok'] and b[i]['v'] is None
    c, feeds = run('2027-01-13T22:40:00+09:00', fake('2026-12', '2026-12'), a)
    assert feeds['macro']['ok'] and round(c[i]['v']['mom'], 2) == .3 and round(c[i]['prev']['mom'], 2) == .3 and c[i]['known_at'] == '2027-01-13T22:40:00+09:00' and 'first' not in c[i]
    later, _ = run('2027-01-14T08:00:00+09:00', lambda sid, start: {m: v * (1.001 if m == '2026-12' else 1) for m, v in fake('2026-12', '2026-12')(sid, start).items()}, c)
    assert round(later[i]['v']['mom'], 2) == .4 and later[i]['known_at'] == c[i]['known_at'], '사흘 안에 고쳐진 값은 받는다'
    assert run('2027-01-18T08:00:00+09:00', None, c)[0][i] == c[i], '그 뒤로는 다시 묻지 않는다'
    assert F.kst('2027-07-14', '08:30') == '2027-07-14T21:30+09:00', '여름에는 한 시간 이르다'


def test_fed(tmp):
    """성명 문장에서 금리 범위를 읽는다. 읽지 못하는 글이면 비운다"""
    for text, lo, hi in (('raise the target range for the federal funds rate by 1/4 percentage point to 4-1/4 to 4‑1/2 percent.', 4.25, 4.5), ('maintain the target range for the federal funds rate at 4 to 4-1/4 percent', 4, 4.25), ('lower the <b>target range</b> for the federal funds rate by 1/2 percentage point, to 4-3/4 to 5&nbsp;percent', 4.75, 5)):
        assert F.target(text) == {'lo': lo, 'hi': hi}, text
    assert F.target('inflation at 2 percent') is None


def test_close(tmp):
    """이동평균선 위아래와 며칠째인지. 일봉이 모자라면 앞서 안 것을 두고 못 읽었다고 적는다"""
    days = [f'{2026 + i // 336}-{i // 28 % 12 + 1:02d}-{i % 28 + 1:02d}' for i in range(260)]
    c, feeds = F.closes({}, '2026-10-10T07:00:00+09:00', {k: list(zip(days, [100 + i * .1 for i in range(258)] + [90., 91.])) for k in F.INDEX})
    v = c[f'close:SPX:{days[-1]}']['v']
    assert v['side50'] == v['side200'] == '아래' and v['days50'] == 2 and feeds['close']['ok']
    d, feeds = F.closes(c, '2026-10-10T07:00:00+09:00', {})
    assert d == c and not feeds['close']['ok']


def test_tell(tmp):
    """늦게 들어온 사실도 지난번에 읽은 뒤에 들어왔으면 새것으로 준다. 못 읽은 원천은 '새 소식 없음'으로 넘어가지 않는다"""
    f = {'id': 'earn:AAA:2026Q4', 'kind': 'earn', 'on': 'AAA', 'day': '2026-12-22', 'state': '발표됨', 'v': {'revenue': 100.0}, 'known_at': '2026-12-23T06:00:00+09:00', 'in_at': '2026-12-24T09:00:00+09:00'}
    feeds = {k: {'ok': True, 'at': NOW, 'why': ''} for k in F.STALE}
    text, ids, _ = F.brief({'facts': [f], 'feeds': feeds}, NOW, since='2026-12-24T08:00:00+09:00')
    assert ids == [f['id']] and not any('못 읽은 원천' in x for x in text)
    feeds['macro'] = {'ok': False, 'at': NOW, 'why': '막힘'}
    del feeds['fed']
    text = '\n'.join(F.brief({'facts': [f], 'feeds': feeds}, NOW)[0])
    assert 'macro: 못 읽음(막힘)' in text and 'fed: 아직 한 번도 못 읽음' in text
    assert {x['product'] for x in F.problems({'facts': [], 'feeds': feeds}, NOW)} == {'macro', 'fed'}


def test_reach(tmp):
    """받았다는 증거가 있을 때만 받은 것으로 친다. 자료 날짜가 같다는 것만으로는 안 된다. 고쳐진 판은 다시 받아야 한다"""
    put(tmp, 'core/share/board.json', {'apps': {'chart': {'asof': '2026-12-23'}}, 'notes': []})
    put(tmp, 'regime/verdict.json', {'asof': '2026-12-23', 'price': {'close': 7000.0}})
    put(tmp, 'fund/g1.json', {'AAA': {'filed': '2026-12-19', 'end': '2026-05-31'}, 'BBB': {'filed': '2026-12-19', 'end': '2026-11-30'}})
    os.makedirs(os.path.join(tmp, 'core/share/seen'))
    open(os.path.join(tmp, 'core/share/seen/brief.jsonl'), 'w').write('{"at": "2026-12-24T08:21:00+09:00", "facts": ["close:SPX:2026-12-23"]}\n{잘린 줄')
    mk = lambda i, kind, on, day, v, **k: {'id': i, 'kind': kind, 'on': on, 'day': day, 'state': '발표됨', 'v': v, **k}  # noqa: E731
    f = {x['id']: x for x in (mk('close:SPX:2026-12-23', 'close', 'SPX', '2026-12-23', {'close': 7378.44}), mk('earn:AAA:2026Q4', 'earn', 'AAA', '2026-12-18', {}), mk('earn:BBB:2026Q4', 'earn', 'BBB', '2026-12-18', {}))}
    F.reached(tmp, f, NOW)
    assert [f[i]['got'] for i in f] == [{'brief': '2026-12-24T08:21:00+09:00'}, {}, {'fund': NOW}]
    put(tmp, 'regime/verdict.json', {'asof': '2026-12-22', 'price': {'close': 7378.44}})
    F.reached(tmp, f, NOW)
    assert 'regime' not in f['close:SPX:2026-12-23']['got'], '다른 날의 같은 값'
    put(tmp, 'regime/verdict.json', {'asof': '2026-12-23', 'price': {'close': 7378.44}})
    F.reached(tmp, f, NOW)
    assert f['close:SPX:2026-12-23']['got']['regime'] == NOW
    f['close:SPX:2026-12-23'].update(rev=2, got={})
    F.reached(tmp, f, NOW)
    assert 'brief' not in f['close:SPX:2026-12-23']['got'], '옛 판을 받은 기록은 새 판을 받은 것이 아니다'


def test_quarter(tmp):
    """서로 다른 분기는 45일 안이어도 합치지 않고, 원천마다 회계 연도를 다르게 세도 열흘 안이면 한 발표다. 넣는 차례가 달라도 결과가 같다"""
    q3, q4 = row('2026-11-01', eps=1., q=3), row('2026-12-16', eps=2., q=4)
    for rows in ([q3, q4], [q4, q3]):
        hub(tmp, rows)
        got = F.earnings(tmp, {}, None, NOW)[0]
        assert {i: f['v']['eps_adj'] for i, f in got.items()} == {'earn:AAA:2026Q3': 1., 'earn:AAA:2026Q4': 2.}
    call = {'t': 'AAA', 'call_date': '2026-12-22', 'fq': 'FY2027Q1', 'numbers': {'eps': 1.9}}
    hub(tmp, [q4], [call])
    assert list(F.earnings(tmp, {}, None, NOW)[0]) == ['earn:AAA:2026Q4']
    hub(tmp, [row('2026-10-01', q=None, y=None), row('2026-11-10', q=None, y=None), row('2026-12-20', q=None, y=None)])
    assert len(F.earnings(tmp, {}, None, NOW)[0]) == 3, '사십 일씩 떨어진 셋이 이어 붙지 않는다'


def test_again(tmp):
    """값이 뒤늦게 오거나 고쳐지면 번호와 판이 올라 이미 읽은 앱에도 다시 간다. 한꺼번에 몰려도 다음에 이어서 모두 간다"""
    led = os.path.join(tmp, 'ledger')
    hub(tmp, [])
    put(tmp, 'core/share/macro_days.json', {k: {'time': '08:30', 'days': {}} for k in F.MACRO})
    press = {'got_at': '2026-12-24T00:00:00+00:00', 'key': {}, 'url': 'u'}
    put(led, 'digest/calls/live/2026-12-23-AAA/press.json', press)
    d = F.collect(tmp, led, NOW, server=False)
    f = d['facts'][0]
    assert f['state'] == '발표됨' and F.bare(f) and F.due(d, NOW), '숫자가 없으면 계속 찾는다'
    _, ids, end = F.brief(d, NOW)
    assert ids == ['earn:AAA:2026-12'] and not F.brief(d, NOW, upto=end)[1]
    put(led, 'digest/calls/live/2026-12-23-AAA/press.json', {**press, 'key': {'revenue': '$2.5 Billion', 'eps': {'gaap': 1.2}}})
    d = F.collect(tmp, led, '2026-12-24T09:40:00+09:00', server=False)
    text, ids, end = F.brief(d, NOW, upto=end)
    assert ids == ['earn:AAA:2026-12#2'] and d['facts'][0]['v']['revenue'] == 2500 and any('고쳐지거나' in x for x in text)
    many = {'facts': [{**f, 'id': f'earn:X{i}:2026Q4', 'on': f'X{i}', 'n': i + 1, 'v': {}} for i in range(601)], 'feeds': {}}
    got, upto = [], 0
    while (x := F.brief(many, NOW, upto=upto))[1]:
        got, upto = got + x[1], x[2]
    assert len(set(got)) == len(got) == 601


def test_order(tmp):
    """번호는 거꾸로 가지 않고, 옛 표가 새 값을 되돌리지 않으며, 오래된 발표도 고쳐지면 다시 전한다. 보여 준 것만 받은 것으로 적는다"""
    feeds = {k: {'ok': True, 'at': NOW, 'why': ''} for k in F.STALE}
    mk = lambda i, day, **k: {'id': i, 'kind': i.split(':')[0], 'on': i.split(':')[1], 'day': day, 'state': '발표됨', 'v': {}, 'known_at': NOW, 'in_at': NOW, **k}  # noqa: E731
    new = {'earn:B:2026Q4': mk('earn:B:2026Q4', '2026-12-23')}
    assert F.number({'facts': [mk('earn:A:2026Q4', '2026-12-01', n=900)], 'seq': 1000}, new, NOW) == 1001
    put(tmp, 'x', 0)
    hub(tmp, [row('2026-12-23', eps=1.0)], at='2026-12-24 08:00 KST')
    fh = {'at': '2026-12-24T09:00:00+09:00', 'cols': COLS, 'rows': [row('2026-12-23', eps=1.2)]}
    a = F.earnings(tmp, {}, None, NOW, fh)[0]
    assert a['earn:AAA:2026Q4']['v']['eps_adj'] == 1.2 and F.earnings(tmp, a, None, NOW)[0]['earn:AAA:2026Q4']['v']['eps_adj'] == 1.2
    hub(tmp, [row('2026-12-23', eps=1.3)], at='2026-12-24 09:20 KST')
    assert F.earnings(tmp, a, None, NOW)[0]['earn:AAA:2026Q4']['v']['eps_adj'] == 1.3
    was = mk('earn:C:2026Q4', '2026-12-01', n=100, rev=1, v={'eps_adj': 2.}, eps_basis='실적표')
    now = {'earn:C:2026Q4': {**was, 'eps_basis': '회사 발표'}}
    F.number({'facts': [was], 'seq': 100}, now, NOW)
    assert F.brief({'facts': list(now.values()), 'feeds': feeds}, NOW, upto=100)[1] == ['earn:C:2026Q4#2']
    c = lambda day, n, x, **k: mk(f'close:SPX:{day}', day, n=n, v={'close': x, 'chg': 1., 'ma50': 1., 'ma200': 1., 'side50': '위', 'side200': '위', 'days50': 1, 'days200': 1}, **k)  # noqa: E731
    text, ids, _ = F.brief({'facts': [c('2026-12-22', 11, 7001., rev=2), c('2026-12-23', 12, 7002.)], 'feeds': feeds}, NOW, upto=10)
    assert len(ids) == 2 and '7,001' in str(text) and '7,002' in str(text)
    text, ids, _ = F.brief({'facts': [{**was, 'v': {'eps_adj': '-'}, 'n': 101, 'day': '2026-12-23'}], 'feeds': feeds}, NOW, upto=100)
    assert '값을 읽지 못함' in str(text)
    hub(tmp, [row('2026-12-23', eps='-')])
    assert F.earnings(tmp, {}, None, NOW)[0] == {}, '글자가 섞인 줄은 버린다'
    late = {'earn:AAA:2026Q4': {'id': 'earn:AAA:2026Q4', 'kind': 'earn', 'on': 'AAA', 'day': '2026-12-20', 'state': '늦음', 'v': None}}
    hub(tmp, [row('2026-12-30')])
    f = F.earnings(tmp, late, None, NOW)[0]['earn:AAA:2026Q4']
    assert f['day'] == '2026-12-30' and f['state'] == '예정'
    many = {f'earn:AAA:{y}Q1': {**late['earn:AAA:2026Q4'], 'id': f'earn:AAA:{y}Q1'} for y in range(2000, 2030)}
    for d in ({'at': NOW, 'rows': [[1]]}, {'at': NOW, 'cols': COLS, 'rows': [row('2026-12-30', 'BBB')]}):
        put(tmp, 'core/data/earnings_cal.json', d)
        got, feeds = F.earnings(tmp, many, None, NOW)
        assert set(many) <= set(got) and not feeds['calendar']['ok']


def test_day(tmp):
    """나온 날을 예정일보다 먼저 치고, 오늘 나올 회사가 달력에서 사라져도 지우지 않으며, 나중에 일부 칸만 와도 앞 숫자가 남는다. 일정은 미국 날짜로 센다"""
    led = os.path.join(tmp, 'l')
    hub(tmp, [row('2026-12-24')])
    a = F.earnings(tmp, {}, None, NOW)[0]
    hub(tmp, [row('2027-01-20', 'BBB')])
    assert 'earn:AAA:2026Q4' in F.earnings(tmp, a, None, NOW)[0]
    put(led, 'digest/calls/live/2026-12-22-AAA/press.json', {'got_at': '2026-12-22T21:10:00+00:00', 'key': {}, 'url': 'u'})
    assert F.earnings(tmp, a, led, NOW)[0]['earn:AAA:2026Q4']['day'] == '2026-12-22'
    f = {}
    F.learn(f, 'finnhub', '2026-12-24T06:00:00+09:00', {'eps_adj': 1.2})
    F.learn(f, 'finnhub', '2026-12-24T06:10:00+09:00', {'eps_adj': None, 'revenue': 500})
    F.settle(f)
    assert f['v'] == {'eps_adj': 1.2, 'revenue': 500}
    fomc = {'id': 'macro:fomc:2026-12', 'kind': 'macro', 'on': 'FOMC', 'ref': '2026-12', 'day': '2026-12-16', 'at': '2026-12-17T04:00+09:00', 'state': '예정', 'v': None}
    assert 'FOMC' in str(F.brief({'facts': [fomc], 'feeds': {}}, '2026-12-17T01:00:00+09:00')[0])
    cpi = {'id': 'x', 'kind': 'macro', 'on': 'CPI', 'ref': '2026-12', 'state': '발표됨', 'v': {'mom': F.pct({'a': 100.251, 'b': 100}, 'a', 'b')}}
    assert '0.3%' in F.words(cpi)
    c, _ = F.closes({}, '2026-10-10T07:00:00+09:00', {k: [(f'{2026 + i // 336}-{i // 28 % 12 + 1:02d}-{i % 28 + 1:02d}', 100. + i) for i in range(252)] for k in F.INDEX})
    assert list(c.values())[-1]['v']['days200'] == 53


def test_broken(tmp):
    """원천이 비거나 깨지면 '못 읽음'이고, 있던 예정을 지우지 않는다. 한 줄이 깨지면 그 줄만 버린다"""
    hub(tmp, [row('2026-12-29'), row('2026-12-29', 'BBB')])
    a, _ = F.earnings(tmp, {}, None, NOW)
    hub(tmp, [])
    b, feeds = F.earnings(tmp, a, None, NOW)
    assert set(b) == set(a) and not feeds['calendar']['ok'] and not feeds['radar']['ok']
    hub(tmp, [row('날짜 아님'), row('2026-12-29', 'BBB')], [{'t': 'AAA', 'call_date': None}, {'t': 'BBB', 'call_date': '2026-10-20', 'numbers': {'revenue': 5.}}])
    c, feeds = F.earnings(tmp, {}, None, NOW)
    assert len(c) == 2 and feeds['calendar']['ok'] and not feeds['radar']['ok']
    d = F.load(tmp, 'core/data/earnings_cal.json')
    k = [i for i, x in enumerate(d['cols']) if x not in ('epsActual', 'revenueActual')]
    put(tmp, 'core/data/earnings_cal_ahead.json', {**d, 'cols': [d['cols'][i] for i in k], 'rows': [[row('2027-01-20', 'BBB', q=1, y=2027)[i] for i in k]]})
    c, feeds = F.earnings(tmp, {}, None, NOW)
    assert feeds['calendar']['ok'] and any(f['day'] == '2027-01-20' for f in c.values()), '앞날 표에는 나온 값 칸이 없어도 정상이다'
    os.makedirs(os.path.join(tmp, 'l/digest/calls/live/2026-12-23-AAA'))
    open(os.path.join(tmp, 'l/digest/calls/live/2026-12-23-AAA/press.json'), 'w').write('{깨짐')
    assert 'AAA' in F.earnings(tmp, {}, os.path.join(tmp, 'l'), NOW)[1]['press']['why']
    assert F.reckon('pce', '2026-11', {x: {'2026-11': 1.} for x in F.SERIES['pce']}) is None, '앞달이 없어 셈할 수 없으면 발표됨이 아니다'
    assert F.num('NT$100 billion (US$3.1 billion)') == 3100
    assert (F.num('$2.5 Billion'), F.num('US$731 million'), F.num('$63.6'), F.num('€1.2 billion'), F.num('KRW 3 trillion'), F.num('HK$3 billion')) == (2500, 731, None, None, None, None)


def test_quiet(tmp):
    """새로 안 것이 없으면 한 시간 안에는 파일을 다시 쓰지 않는다. 할 일이 있을 때만 돈다"""
    hub(tmp, [row('2026-12-29')])
    put(tmp, 'core/share/macro_days.json', {k: {'time': '08:30', 'days': {}} for k in F.MACRO})
    p = os.path.join(tmp, 'core/share/facts.json')
    F.collect(tmp, None, NOW, server=False)
    F.collect(tmp, None, '2026-12-24T09:40:00+09:00', server=False)
    assert F.load(p)['made'] == NOW
    d = F.load(p)
    assert not F.due(d, '2026-12-24T10:00:00+09:00') and F.due(d, '2026-12-24T13:00:00+09:00')
    F.collect(tmp, None, '2026-12-30T06:20:00+09:00', server=False)
    assert F.due(F.load(p), '2026-12-30T06:30:00+09:00'), '어제 장 뒤 발표인데 값이 없음'


if __name__ == '__main__':
    for name, f in [(k, v) for k, v in globals().copy().items() if k.startswith('test_')]:
        with tempfile.TemporaryDirectory() as tmp:
            f(tmp)
        print('통과', name, '·', (f.__doc__ or '').split('\n')[0])
