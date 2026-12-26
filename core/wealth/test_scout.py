#!/usr/bin/env python3
"""scout.py의 '다른 앱의 답' 길 시험 — python3 core/wealth/test_scout.py"""
import datetime as dt, json, os, sys, tempfile
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scout as S  # noqa: E402

NOW = dt.datetime(2026, 12, 25, 9, 0, tzinfo=S.KST)
n = lambda app, on, k, since='2026-12-24', was='앞 답': {'app': app, 'on': on, 'k': k, 'since': since, 'was': was, 'say': k}   # noqa: E731
notes = [n('pb', 'AAA', '사세요', '2026-11-01', None), n('fund', 'AAA', '사세요'), n('pb', 'BBB', '기다리세요'), n('pb', 'OUT', '사세요'),
         n('ta', 'BBB', '사도 됨'), n('ta', 'CCC', '사도 됨', '2026-12-10'), n('ta', 'DDD', '사도 됨', was=None), n('chart', 'EEE', '분할매수'), n('chart', 'FFF', '분할매도'), n('ta', 'HHH', '사도 됨', '2027-01-15'), n('ta', 'JJJ', '사도 됨', 'unknown'), n('chart', 'KKK', '매수', None),
         n('guru', 'GGG', '2026-09-30 inflow'), n('guru', 'HHH', '2026-09-30 outflow'), n('etf', 'III', '늘림 2 줄임 0'), n('etf', 'JJJ', '늘림 2 줄임 1'), n('etf', 'KKK', '늘림 0 줄임 0'), n('radar', 'AAA', '사세요'),
         n('pb', 'HHH', '사세요', '2027-01-15'), n('fund', 'HHH', '사세요', 'unknown'), n('ta', 'KKK', '사도 됨', '2026-12-25T18:00:00+09:00'), n('ta', 'JJJ', '사도 됨', '9999-12-31T23:59:59+00:00')]
SP = {x * 3 for x in 'ABCDEFGHIJK'}
with tempfile.TemporaryDirectory() as d:
    os.makedirs(d + '/core/share')
    put = lambda made: json.dump({'made': made, 'notes': notes}, open(d + '/core/share/board.json', 'w'))   # noqa: E731
    put('2026-12-25T01:00:00+09:00')
    got, st = S.says(d, SP, NOW)
    assert {t: [x['app'] for x in v] for t, v in got.items()} == {'AAA': ['pb', 'fund'], 'BBB': ['ta'], 'EEE': ['chart'], 'GGG': ['guru'], 'III': ['etf']}, got
    assert st['ok'] and st['n']['pb'] == 1 and got['AAA'][0]['name'] == '석스 콜'
    put('2026-12-23T01:00:00+09:00')
    assert S.says(d, SP, NOW)[0] == {} and not S.says(d, SP, NOW)[1]['ok'], '묵은 게시판은 쓰지 않음'
    os.remove(d + '/core/share/board.json')
    assert S.says(d, SP, NOW)[0] == {}, '게시판이 없어도 멈추지 않음'
assert not S.young('2026-12-26T09:00+09:00', NOW, 48) and S.young('2026-12-24T09:00+09:00', NOW, 48) and not S.young(None, NOW, 48) and not S.young('2026-12-24T09:00', NOW, 48)
# 지수 성장률은 150%에서 자르지 않은 값으로(아스트라 예: 100→300, 100→100, 100→190이면 96.7%)
row = {t: {'epsg': min(1.5, g), '_': {'epsg_raw': g, 'mcap': e, 'fpe': 1}} for t, g, e in (('A', 2.0, 300), ('B', 0.0, 100), ('C', .9, 190))}
assert abs(S.index_growth(row)['epsg'] - 590 / 300 + 1) < 1e-9
row = {'A': {'epsg': 1.5, '_': {'epsg_raw': 2.0}}, 'B': {'epsg': 1.5, '_': {'epsg_raw': 1.55}}, 'C': {'salesg': .3}}
assert S.grows(row, {'epsg': 1.6, 'salesg': .2}) == {'A', 'C'}, '지수가 150%를 넘게 늘면 회사도 자르지 않은 값으로 견줌'
# 원천을 빼면 성장 문턱도 그 원천 없이 다시 재야 한다
row = {t: {'salesg': g, 'half': 1.0, '_': {'rev': 120, 'mcap': 1, 'fpe': 1}} for t, g in (('A', .2), ('B', 0), ('C', 0))}
assert S.grows(row, S.index_growth(row)) == {'A'}
less = S.without(row, 'fund')
assert S.grows(less, S.index_growth(less)) == set() and less['A'] == {'half': 1.0, '_': {'mcap': 1, 'fpe': 1}} and row['A']['salesg'] == .2
# 추정: 두 파일에 다 있으면 늦게 받은 쪽만, 수정 기록이 없으면 0이 아니라 빈칸
with tempfile.TemporaryDirectory() as d:
    os.makedirs(d + '/core/data')
    est = lambda now, got, rev: {'got': got, 'eps_trend': {'+1y': {'current': now, '90daysAgo': 10}}, 'eps_revisions': {'+1y': rev}, 'earnings_estimate': {'+1y': {'numberOfAnalysts': 10}}}   # noqa: E731
    w = lambda name, x: json.dump(x, open(f'{d}/core/data/{name}.json', 'w'))   # noqa: E731
    w('index_members', {'sp500': ['A', 'B']})
    w('yf_est_sp500', {'at': '2026-12-24', 'data': {'A': est(12, '2026-12-24', {}), 'B': est(10, '2026-12-24', {'upLast30days': 4, 'downLast30days': 0})}})
    w('yf_est', {'at': '2026-12-20', 'data': {'A': est(9, '2026-12-20', {'upLast30days': 4})}})
    row, src = S.load(d, d)
    assert round(row['A']['est90']) == 20 and 'rev30' not in row['A'] and row['B']['rev30'] == .4 and src['est']['n'] == 2, row
    for (g1, a1), (g2, a2) in ((('2026-12-24T23:00:00+00:00', None), ('2026-12-25T07:00:00+09:00', None)), ((None, '2026-12-24 12:09 KST'), ('2026-12-20', '2026-12-25 11:10 KST'))):      # 앞의 것이 더 늦게 받은 값
        w('yf_est_sp500', {'at': a1, 'data': {'A': est(12, g1, {}), 'OUT': None}})
        w('yf_est', {'at': a2, 'data': {'A': est(9, g2, {}), 'B': None}})
        assert round(S.load(d, d)[0]['A']['est90']) == 20, (g1, a1)
# 글 자료는 회사의 상세 줄까지 실려야 함(12/25 아스트라 — 무게를 흔드는 변수가 글 자료를 덮어써 사라지던 것)
with tempfile.TemporaryDirectory() as d:
    os.makedirs(d + '/wealth/acct')
    json.dump({'made': NOW.isoformat(), 'up': ['AAA'], 'names': {'AAA': {'n': 7}}}, open(d + '/wealth/acct/words.json', 'w'))
    rows = {t: {c: float(i + 1) for c in S.COLS} for i, t in enumerate(sorted(SP))}
    with mock.patch.object(S, 'load', lambda hub, L: (rows, {'est': {'at': None, 'n': 1, 'ok': True}})), mock.patch.object(S, 'grows', lambda row, bar: set(row)), mock.patch.object(S, 'index_growth', lambda row: 0):
        got = S.build(d, d, now=NOW)
        assert got['rows']['AAA']['words'] == {'n': 7} and got['words']['names'][0]['n'] == 7, got['rows']['AAA']
        for t in rows:
            rows[t] = {c: 1.0 for c in S.COLS}
        h = S.build(d, d, held=('BBB', 'AAA'), now=NOW)['held']['core']
        assert (h['AAA']['rank'], h['BBB']['rank']) == (1, 2), '점수가 같으면 이름 순서'
# 국내 ETF 명단: 같은 상품은 큰 하나만, 채권·레버리지·배당은 빼고, 가진 것은 늘 넣고, 섞은 것은 따로
import scout_kr as K  # noqa: E402
base = [['379810', 'KODEX 미국나스닥100', 1, 5e12], ['133690', 'TIGER 미국나스닥100', 1, 9e12], ['381180', 'TIGER 미국필라델피아반도체나스닥', 1, 4e12], ['448300', 'TIGER 미국나스닥100(H)', 1, 1e12], ['409820', 'KODEX 미국나스닥100레버리지(합성 H)', 1, 1e12],
        ['458730', 'TIGER 미국배당다우존스', 1, 3e12], ['305080', 'TIGER 미국채10년선물', 1, 1e12], ['0104H0', 'KoAct 미국나스닥채권혼합50액티브', 1, 9e10], ['435420', 'TIGER 미국나스닥100채권혼합50', 1, 2e11], ['203780', 'TIGER 미국나스닥바이오', 1, 9e10],
        ['418670', 'TIGER 글로벌AI사이버보안', 1, 1e10], ['069500', 'KODEX 200', 1, 9e13], ['487230', 'KODEX 미국AI전력핵심인프라', 1, 1e12], ['999991', 'SOL 미국AI전력인프라', 1, 9e11], ['999992', 'RISE 글로벌원자력', 1, 8e11], ['999993', 'SOL 미국양자컴퓨팅TOP10', 1, 8e11]]
got = K.pick(base, ['418670'])
assert set(got) == {'379810', '133690', '381180', '0104H0', '435420', '203780', '418670', '487230', '999991', '999992', '999993'} and got['0104H0'][2] and not got['203780'][2], got
bad_ = [['111111', 'TEST 미국나스닥100레버리지(합성)', 1, 1e12], ['222222', 'TEST 미국반도체고배당', 1, 9e10], ['333333', 'TEST 미국원유선물', 1, 9e10], ['444444', 'TEST 미국배당채권혼합', 1, 9e10], ['555555', 'TEST 글로벌천연가스밸류체인', 1, 9e10], ['666666', 'TEST 미국S&P500선물(H)', 1, 9e10]]
got = K.pick(bad_, ['111111'])
assert set(got) == {'111111', '555555', '666666'} and not got['111111'][3], '가진 레버리지는 재기만 하고, 배당·원자재는 이름 어디에 있어도 빠짐'
day = lambda n: [(dt.date(2025, 12, 1) + dt.timedelta(days=i)).isoformat() for i in range(n)]   # noqa: E731
wave = lambda n, up, k=1: [(d, 100 * (1 + up * i / n) * (1 + .01 * k * (i % 2))) for i, d in enumerate(day(n))]   # noqa: E731
m = K.measure(wave(300, .5), wave(300, .2), wave(300, .2, -1))
assert m['with_ndx'] > .99 and m['with_semi'] < -.99 and m['year'] and -2 < m['fall'] < 0, m
short_ = K.measure(wave(200, .5), wave(300, .2), wave(300, .2))
assert short_['fall'] is None and short_['fall_short'] < 0, '1년이 안 된 상품의 낙폭을 1년 낙폭이라고 하지 않음'
assert short_['year'] is None and K.measure(wave(50, .5), wave(300, .2), wave(300, .2))['half'] is None
fall = [(d, v) for d, v in zip(day(300), [100] * 200 + [200] * 50 + [100] * 50)]
assert K.measure(fall, fall, fall)['fall'] == -50 and K.measure(fall, fall, fall)['year'] == 0
with tempfile.TemporaryDirectory() as d:
    os.makedirs(d + '/stock/data')
    def kr(up='2026-12-24T23:43:41Z', fill=900):      # noqa: E301
        json.dump({'updated': up, 'etfs': base + [[f'X{i}', '채움', 1, 1] for i in range(fill)]}, open(d + '/stock/data/kr_all.json', 'w'))
    kr()
    gain = {'487230': .1, '999991': .9, '999992': .5, '133690': .2, '999993': .4}
    read = lambda codes, now: {c: wave(50 if c == '999993' else 300, gain.get(c, .3)) for c in codes}   # noqa: E731
    e, src = K.build(d, ['418670'], NOW, read)
    names = [x['t'] for x in e['names']]
    assert src['ok'] and names[0] == '999991' and '487230' not in names and '999992' in names, '갈래마다 앞선 둘까지'
    assert not {'0104H0', '435420'} & set(names) and {x['t'] for x in e['mix']} == {'0104H0', '435420'} and e['held']['418670']['group'] == 'AI·소프트웨어' and e['young'] == [['999993', 'SOL 미국양자컴퓨팅TOP10']], e
    assert e['names'][0]['won'] == 9000
    miss = lambda *gone: lambda codes, now: {c: v for c, v in read(codes, now).items() if c not in gone}   # noqa: E731
    few = lambda codes, now: {c: wave(50, .3) for c in codes}   # noqa: E731
    e, src = K.build(d, [], NOW, few)
    assert e is None and not src['ok'], '후보가 하나도 없으면 정상이 아님'
    e, src = K.build(d, ['418670'], NOW, miss('418670'))
    assert e['names'] and not src['ok'] and e['held']['418670'] is None, '가진 것의 값을 못 받으면 명단은 두고 못 받았다고 적음'
    assert K.build(d, [], NOW, miss('379810'))[0] is None and K.build(d, [], NOW, lambda c, n: {})[0] is None
    for a in (('2026-12-10T00:00:00Z',), ('2027-01-10T00:00:00Z',), ('2026-12-24T23:43:41Z', 10)):
        kr(*a)
        assert K.build(d, [], NOW, read)[0] is None, a
# 판을 바꿀 변화의 회사: 밀려나는 자리와 S&P 500 밖은 빼고, 못 읽으면 못 읽었다고 적음
with tempfile.TemporaryDirectory() as d:
    os.makedirs(d + '/future')
    sys.path.insert(0, S.HUB + '/core/future')
    import firms as F
    ids = list(F.pieces())
    keen = next(i for i, x in F.pieces().items() if x['kind'] != '관심이 없는 것')
    one = lambda t, role: {'t': t, 'name': t, 'role': role, 'src': ['https://a.b'], 'against': '반대'}   # noqa: E731
    pc = {i: {'none': '없음'} for i in ids}
    pc[keen] = {'seats': [{'seat': '자리', 'how': '법', 'keep': '힘', 'firms': [one('AAA', '주인'), one('BBB', '밀려남'), one('OUT', '공급')]}]}
    json.dump({'made': '2026-12-25', 'pieces': pc}, open(d + '/future/firms.json', 'w'))
    got, st = S.ahead(S.HUB, d, {'AAA', 'BBB'})
    assert set(got) == {'AAA'} and got['AAA'][0]['against'] == '반대' and st['ok'] and st['outside'] == 1, (got, st)
    json.dump({'made': '2026-12-25', 'pieces': {keen: pc[keen]}}, open(d + '/future/firms.json', 'w'))
    assert S.ahead(S.HUB, d, {'AAA'})[0] == {} and not S.ahead(S.HUB, d, {'AAA'})[1]['ok'], '변화가 빠진 파일은 쓰지 않음'
    os.remove(d + '/future/firms.json')
    assert S.ahead(S.HUB, d, {'AAA'})[0] == {} and not S.ahead(S.HUB, d, {'AAA'})[1]['ok'], '없어도 멈추지 않음'
# 장기기억: 그 티커가 적힌 지난 일만, 결과가 정해진 것만, 사후 교훈 없이
got = S.memory(S.HUB, {'NVDA': ['NVDA'], 'MU': ['MU'], '381180': ['SMH'], 'ZZZZ': ['ZZZZ'], '379810': []}, NOW)
assert set(got) == {'NVDA', 'MU', '381180'} and all(len(v) <= 4 for v in got.values()), got
assert S.memory(S.HUB, {'NVDA': ['NVDA']}, dt.datetime(2020, 1, 1, tzinfo=S.KST)) == {} and 'lesson' not in str(got)
with tempfile.TemporaryDirectory() as d:
    os.makedirs(d + '/wealth/acct')
    json.dump({'accounts': {'a5': {'gap': {'rows': [{'t': '0271B0'}, {'t': '379810'}, {'t': '현금'}]}}, 'a1': {'gap': {'rows': [{'t': 'LLY'}]}}}}, open(d + '/wealth/acct/view.json', 'w'))
    assert S.held_kr(d) == ['0271B0', '379810']
print('통과')
