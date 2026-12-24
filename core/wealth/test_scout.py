#!/usr/bin/env python3
"""scout.py의 '다른 앱의 답' 길 시험 — python3 core/wealth/test_scout.py"""
import datetime as dt, json, os, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scout as S  # noqa: E402

NOW = dt.datetime(2026, 12, 25, 9, 0, tzinfo=S.KST)
n = lambda app, on, k, since='2026-12-24', was='앞 답': {'app': app, 'on': on, 'k': k, 'since': since, 'was': was, 'say': k}   # noqa: E731
notes = [n('pb', 'AAA', '사세요', '2026-11-01', None), n('fund', 'AAA', '사세요'), n('pb', 'BBB', '기다리세요'), n('pb', 'OUT', '사세요'),
         n('ta', 'BBB', '사도 됨'), n('ta', 'CCC', '사도 됨', '2026-12-10'), n('ta', 'DDD', '사도 됨', was=None), n('chart', 'EEE', '분할매수'), n('chart', 'FFF', '분할매도'),
         n('guru', 'GGG', '2026-09-30 inflow'), n('guru', 'HHH', '2026-09-30 outflow'), n('etf', 'III', '늘림 2 줄임 0'), n('etf', 'JJJ', '늘림 2 줄임 1'), n('etf', 'KKK', '늘림 0 줄임 0'), n('radar', 'AAA', '사세요')]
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
# 글 자료는 회사의 상세 줄까지 실려야 함(12/25 아스트라 — 무게를 흔드는 변수가 글 자료를 덮어써 사라지던 것)
with tempfile.TemporaryDirectory() as d:
    os.makedirs(d + '/wealth/acct')
    json.dump({'made': NOW.isoformat(), 'up': ['AAA'], 'names': {'AAA': {'n': 7}}}, open(d + '/wealth/acct/words.json', 'w'))
    rows = {t: {c: float(i + 1) for c in S.COLS} for i, t in enumerate(sorted(SP))}
    S.load = lambda hub, L: (rows, {'est': {'at': None, 'n': 1, 'ok': True}})
    S.grows = lambda row, bar: set(row)
    S.index_growth = lambda row: 0
    got = S.build(d, d, now=NOW)
    assert got['rows']['AAA']['words'] == {'n': 7} and got['words']['names'][0]['n'] == 7, got['rows']['AAA']
    h = S.build(d, d, held=('AAA', 'BBB'), now=NOW)['held']['core']
    assert h['AAA']['rank'] != h['BBB']['rank']
print('통과')
