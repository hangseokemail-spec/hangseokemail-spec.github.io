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
print('통과')
