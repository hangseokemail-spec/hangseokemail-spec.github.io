#!/usr/bin/env python3
"""받지 못한 날에 옛 값을 새것처럼 적지 않는지(12/25) — 네트워크 없이 가짜 원천으로 수집기 일곱 개와 읽기(numfill)·지킴이(app_fresh)를 돌린다."""
import argparse
import datetime as dt
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
TMP = tempfile.mkdtemp()
os.environ['SEOKS_DATA_DIR'] = os.path.join(TMP, 'pool')
for d in ('core/data', 'core/brief/tools', 'core/tools'):
    sys.path.insert(0, os.path.join(HUB, d))
OLD = '2026-12-20 06:00 KST'
N = [0]


def ok(name, cond, got=None):
    N[0] += 1
    assert cond, (name, got)


def put(rel, obj):
    p = os.path.join(TMP, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(obj, f)
    return p


def get(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def boom(*a, **k):
    raise RuntimeError('막힘')


# 매크로 보조판·사건 확률판
import macro_us as U  # noqa: E402
bp, op = put('core/series/us_macro_board.json', {'updated': OLD, 'cards': [1]}), put('core/data/odds.json', {'updated': OLD, 'questions': [{'id': 'x'}], 'hist': {}})
keep = U.BUNDLES
U.BUNDLES = [(n, boom) for n, _ in keep]
U.series(TMP)
b = get(bp)
ok('묶음 모두 실패면 updated 그대로', b['updated'] == OLD and b['tried'] != OLD and len(b['status']['fail']) == len(keep), b['updated'])
U.BUNDLES = [('us_vol', lambda since: {'board': {}})] + [(n, boom) for n, _ in keep[1:]]
U.series(TMP)
ok('하나라도 되면 새 시각', get(bp)['updated'] != OLD)
U.get = boom
U.time.sleep = lambda s: None
r = U.odds(TMP)
o = get(op)
ok('확률판을 빈 판으로 덮지 않음', o['updated'] == OLD and o['questions'] == [{'id': 'x'}] and r.get('kept_old') and o['errors'], (o['updated'], r))

# 재무부 잔고·사건 확률(무료 원천)
import macro_free as M  # noqa: E402
tp = put('core/series/tga_daily.json', {'made': OLD, 'rows': [['2026-12-18', 800.0]]})
ep = put('core/series/event_odds.json', {'made': OLD, 'events': {'fomc_next': 1}, 'history': {}})
M.data_root = lambda *a: os.path.join(TMP, 'raw', *[str(x) for x in a])
M.prune = lambda *a, **k: None
M.tga_rows = lambda since: {}
ok('TGA 0건은 실패', M.tga(TMP) == 1 and get(tp)['made'] == OLD and get(tp)['rows'], get(tp))
M.tga_rows = lambda since: {'2026-12-23': 810.0}
ok('TGA 받으면 새 시각', M.tga(TMP) == 0 and get(tp)['made'] != OLD and get(tp)['last'] == '2026-12-23')
M.get_json = boom
ok('확률 모두 실패면 지난 판 그대로', M.odds(TMP) == 1 and get(ep)['made'] == OLD and get(ep)['events'] == {'fomc_next': 1} and get(ep)['errors'], get(ep))

# 원자재
import macro_cmdty as C  # noqa: E402
cp = put('core/series/us_cmdty.json', {'updated': OLD, 'board': {'wti': {'value': 1}}, 'hist': {}})
C.get = boom
C.time.sleep = lambda s: None
sys.argv = ['macro_cmdty.py', '--hub', TMP]
C.main()
c = get(cp)
ok('원자재 모두 실패면 updated 그대로', c['updated'] == OLD and c['status']['ok'] is False and c['board'], c['updated'])

# 한국은행
import feed_ecos as E  # noqa: E402
out = os.path.join(TMP, 'core', 'series')
sid = next(iter(E.SERIES))
xp = put(f'core/series/ecos_{sid}.json', {'updated': OLD, 'rows': [['2026-12-18', 1.0]]})
kp = put('core/series/ecos_key100.json', {'at': OLD, 'rows': [1]})
E.fetch, E.call, E.time.sleep = lambda *a: [], lambda *a: {'KeyStatisticList': {'row': []}}, lambda s: None
os.environ['ECOS_API_KEY'] = 'test'
sys.argv = ['feed_ecos.py', '--out', out]
ok('ECOS 0건은 실패', E.main() == 1 and get(xp)['updated'] == OLD and get(kp)['at'] == OLD and get(os.path.join(out, 'ecos_status.json'))['ok'] is False)

# 실적 일정
import finnhub as H  # noqa: E402
hp = put('core/data/earnings_cal.json', {'at': OLD, 'rows': [1]})
H.top100, H.call = lambda: [], lambda *a: ({'earningsCalendar': []}, None)
H.do_earnings(TMP, 'k')
ok('실적 일정 0건은 덮지 않음', get(hp) == {'at': OLD, 'rows': [1]})

# 국내 수급 시계열 — 못 받은 날·휴장일
import kiwoom as K  # noqa: E402
fp = put('core/series/kr_flow_daily.json', {'updated': OLD, 'data': {'2026-12-24': {'코스피': {}}}})


class Fake:
    calls, token_info = 0, {'ok': True}

    def has_keys(self):
        return True


class Got:
    ok = True

    def brief(self):
        return {'rows': 1}


K.Client, K.prune, K.etf_all = Fake, lambda *a: None, lambda *a: (Got(), {'n': 1, 'n_nav': 1})
row = {'코스피': {'외국인': 1.0, '기관계': 2.0, '개인': -3.0, '연기금': 0.0}}
for day, fs, want in (('2026-12-25', row, False), ('2026-12-23', {}, False), ('2026-12-23', row, True)):
    K.kst_today, K.kr_flow = lambda day=day: day, lambda c, d, fs=fs: ({'x': {'rows': 1}}, fs)
    K.kr(TMP)
    ok(f'수급 {day} {"값 있음" if fs else "값 없음"}', (day in get(fp)['data']) is want, get(fp)['data'])

# 메모리 현물
import feed_industry as I  # noqa: E402
I.MEM_OUT = put('core/series/mem_spot.json', {'updated': OLD})
I.ledger.get_series = lambda ids, **k: {i: [{'date': '2026-12-18', 'value': 5.0}] for i in ids}
I.mem_public(['dram: 막힘'])
ok('현물 표를 못 받은 날은 updated 그대로', get(I.MEM_OUT)['updated'] == OLD and get(I.MEM_OUT)['board'])
I.mem_public(['taiwan: 다른 원천'])
ok('다른 원천 실패는 상관없음', get(I.MEM_OUT)['updated'] != OLD)

# 앞날을 넘겨도 읽힘(연결 고리 '자료 없음'의 뿌리)
import numfill as F  # noqa: E402
seen = {}
day = dt.date.today().isoformat()
I.ledger.get_series = lambda ids, since=None, asof=None: seen.update(since=since) or {i: [{'date': day, 'value': 4.1, 'known_at': day}] for i in ids if since <= day} or {ids[0]: []}
ok("load_rows('fred:…', '9999-12-31')", F.load_rows('fred:TESTX', '9999-12-31')[0] == [(day, 4.1)], seen)
F._CACHE.clear()
F.load_rows('fred:TESTX', '2026-06-30')
ok('지난날의 창은 전과 같음', seen['since'] == '2025-05-06', seen)

# 금융 앱 마감 지킴이 — 기대 날짜 칸만 보고 통과시키지 않음
import app_fresh as A  # noqa: E402
app = next(a for a in A.APPS if a['app'] == 'Stock 시세')
put('stock/data/meta.json', {'us_expect': 20261224, 'us_stale_n': 0})
ok('묵은 종목 없으면 통과', A.pick(TMP, app, day) == '2026-12-24')
put('stock/data/meta.json', {'us_expect': 20261224, 'us_stale_n': 900})
ok('묵은 종목이 많으면 통과 못 함', A.pick(TMP, app, day) is None)

# 주간 점검이 made·last_week만 쓰는 파일도 본다(EIA가 검사에서 통째로 빠져 있던 것)
import source_audit as S  # noqa: E402
S.ROOT = os.path.join(TMP, 'audit')
for wk, want in (('2026-12-11', 1), ('2026-12-18', 0)):
    put('audit/core/series/us_eia.json', {'made': '2026-12-25T04:05+09:00', 'last_week': wk})
    ok(f'EIA 자료 끝 {wk}', len(S.check_series(dt.date(2026, 12, 25))) == want)
print(f'헛시각 고침 시험 {N[0]}개 통과')
