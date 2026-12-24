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
    hub(tmp, [])
    assert not F.earnings(tmp, b, None, NOW)[0]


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
    assert feeds['macro']['ok'] and c[i]['v']['mom'] == .3 and c[i]['prev']['mom'] == .3 and c[i]['known_at'] == '2027-01-13T22:40:00+09:00' and 'first' not in c[i]
    assert run('2027-01-14T08:00:00+09:00', None, c)[0][i] == c[i], '한 번 받은 값은 다시 묻지 않는다'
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
    text, ids = F.brief({'facts': [f], 'feeds': feeds}, NOW, since='2026-12-24T08:00:00+09:00')
    assert ids == [f['id']] and not any('못 읽은 원천' in x for x in text)
    feeds['macro'] = {'ok': False, 'at': NOW, 'why': '막힘'}
    del feeds['fed']
    text = '\n'.join(F.brief({'facts': [f], 'feeds': feeds}, NOW)[0])
    assert 'macro: 못 읽음(막힘)' in text and 'fed: 아직 한 번도 못 읽음' in text
    assert {x['product'] for x in F.problems({'facts': [], 'feeds': feeds}, NOW)} == {'macro', 'fed'}


def test_reach(tmp):
    """앱 파일에 그 사실이 들어간 것을 처음 본 때만 남긴다"""
    put(tmp, 'core/share/board.json', {'apps': {'chart': {'asof': '2026-12-23'}, 'ta': {'asof': '2026-12-22'}}, 'notes': []})
    os.makedirs(os.path.join(tmp, 'core/share/seen'))
    open(os.path.join(tmp, 'core/share/seen/brief.jsonl'), 'w').write('{"at": "2026-12-24T08:21:00+09:00", "facts": ["close:SPX:2026-12-23"]}\n{잘린 줄')
    f = {'close:SPX:2026-12-23': {'id': 'close:SPX:2026-12-23', 'kind': 'close', 'day': '2026-12-23', 'state': '발표됨'}}
    F.reached(tmp, f, NOW)
    F.reached(tmp, f, '2026-12-24T19:00:00+09:00')
    assert f['close:SPX:2026-12-23']['got'] == {'brief': '2026-12-24T08:21:00+09:00', 'chart': NOW}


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
