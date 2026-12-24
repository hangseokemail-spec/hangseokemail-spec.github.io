#!/usr/bin/env python3
"""pledges.py 시험 — python3 core/wealth/test_pledges.py [--ledger <seoks-ledger>] (장부를 주면 실제 약정 파일의 모양도 확인)"""
import copy, datetime as dt, glob, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pledges as P  # noqa: E402
import wbase as B  # noqa: E402
import acct_watch as W  # noqa: E402

N = 0


def ok(x, what):
    global N
    assert x, what
    N += 1


T = dt.date(2026, 12, 24)
run_of = lambda cs, end=T: [((end - dt.timedelta(days=len(cs) - 1 - i)).isoformat(), c) for i, c in enumerate(cs)]   # noqa: E731
E = lambda **k: {'eps_trend': {'+1y': k}}   # noqa: E731
F = {'today': T, 'est_at': T, 'axes': {'ai': {'indicators': [{'id': 'x', 'status': '근처'}, {'id': 'y', 'status': '자료 없음'}]}}, 'hold': {'a1': {'AAA': 10, 'BBB': 10}, 'a2': {'AAA': 1, '069500': 1}},
     'bars': {'AAA': run_of([100, 90, 80]), 'BBB': run_of([100, 100, 120]), 'OLD': run_of([1, 1], T - dt.timedelta(days=9)), '069500': run_of([5])},
     'est': {'AAA': E(current=-0.42, **{'30daysAgo': 0.14}), 'BBB': E(current=-1, **{'30daysAgo': -2}), 'CCC': E(current=-3, **{'30daysAgo': -2}), 'DDD': E(current=1, **{'30daysAgo': 0}),
             'EEE': {'eps_revisions': {'+1y': {'upLast30days': 2, 'downLast30days': 3}}}}}
eps = lambda t, v=-20, op='<=': {'type': 'eps', 'ticker': t, 'period': '+1y', 'days': 30, 'op': op, 'value': v}   # noqa: E731
br = lambda *g, **k: {'text': '문장', 'verify': [list(x) for x in g], **k}   # noqa: E731
j = lambda *g, f=F, **k: P.judge(br(*g, **k), f)   # noqa: E731
cl = lambda t, op, v, **k: {'type': 'close', 'ticker': t, 'op': op, 'value': v, **k}   # noqa: E731

ok(j([eps('AAA')])['ok'] is True, '흑자에서 적자로 — 닿음(12/25에 놓친 것)')
ok(j([eps('BBB')])['ok'] is False and j([eps('CCC')])['ok'] is None, '적자가 줄면 아님, 커지면 % 대신 사람이 봄')
ok(j([eps('DDD')])['ok'] is None and j([eps('ZZZ')])['ok'] is None, '앞 값이 0이거나 자료가 없으면 못 잼')
ok(j([eps('AAA')], f={**F, 'est_at': T - dt.timedelta(days=5)})['ok'] is None and j([eps('AAA')], f={**F, 'est_at': None})['ok'] is None, '묵은 추정은 못 잼')
ok(j([cl('AAA', '<', 95, days=2)])['ok'] is True and j([cl('AAA', '<', 85, days=2)])['ok'] is False, '이어진 날 수')
ok(j([cl('AAA', '<', 95, days=5)])['ok'] is None and j([cl('OLD', '<', 5)])['ok'] is None and j([cl('ZZZ', '<', 5)])['ok'] is None, '날이 모자라거나 멈춘 종가는 못 잼')
ok(j([{'type': 'from_high', 'ticker': 'AAA', 'value': 15}])['ok'] is True and j([{'type': 'from_high', 'ticker': 'AAA', 'value': 15, 'days': 2}])['ok'] is False, '고점 대비')
ok('50일선이 아직 없음' in j([{'type': 'ma', 'ticker': 'AAA', 'ma': 50, 'op': '<'}])['now'] and j([{'type': 'ma', 'ticker': 'AAA', 'ma': 3, 'op': '<'}])['ok'] is True, '상장 초기의 이동평균')
lag = {'type': 'lag', 'ticker': 'AAA', 'vs': 'BBB', 'since': '2026-12-22', 'value': -10}
ok(j([lag])['ok'] is True and j([{**lag, 'value': -50}])['ok'] is False and j([{**lag, 'since': '2026-12-01'}])['ok'] is None, '뒤처짐 — 시작 날 종가가 없으면 못 잼')
net = {'type': 'eps_net', 'ticker': 'EEE', 'period': '+1y', 'value': 1}
ok(j([net])['ok'] is True and j([{**net, 'value': 3}])['ok'] is False, '내림이 올림보다 많은 수')
ok(j([{'type': 'thesis', 'axis': 'ai', 'id': 'x', 'is': '닿음'}])['ok'] is False and j([{'type': 'thesis', 'axis': 'ai', 'id': 'y', 'is': '닿음'}])['ok'] is None, '논리 카드')
w = {'type': 'weight', 'account': 'a1', 'tickers': ['AAA'], 'op': '>', 'value': 39}
ok(j([w])['ok'] is True and j([{**w, 'value': 41}])['ok'] is False and j([{**w, 'account': 'a2'}])['ok'] is None and j([{**w, 'account': 'a9'}])['ok'] is None, '비중 — 통화가 섞이거나 계좌가 없으면 못 잼')
ok(j([cl('AAA', '<', 95), cl('ZZZ', '<', 1)])['ok'] is None and j([cl('AAA', '<', 1), cl('ZZZ', '<', 1)])['ok'] is False, '모두 맞아야 — 못 잰 것이 섞이면 못 잼, 하나라도 아니면 아님')
ok(j([cl('AAA', '<', 95)], [cl('ZZZ', '<', 1)])['ok'] is True and j([cl('AAA', '<', 1)], [cl('ZZZ', '<', 1)])['ok'] is None, '하나라도 맞으면')
ok(j([cl('AAA', '<', 95, until='2026-12-23')])['ok'] is None and j([cl('AAA', '<', 95, since='2026-12-25')])['ok'] is False, '뜻이 있는 기간')
hand = lambda d: P.judge({'text': 'x', 'hand': {'when': d}}, F)['ok']   # noqa: E731
ok(hand('2026-12-24') is True and hand('2026-12-25') is False, '직접 볼 날')
for b in ({'text': 'x', 'code': None}, {'text': 'x', 'verify': []}, {'text': 'x', 'verify': [[{'type': '없는것'}]]}, br([cl('AAA', '=', 1)]), br([cl('AAA', '<', '1')]), br([cl('AAA', '<', 1, days=0)]), {'verify': [[cl('AAA', '<', 1)]]},
          br([eps('AAA')], handled={'until': '2027-01-05'}), br([cl('AAA', '<', 1, until='내일')])):
    ok(P.judge(b, F).get('broken'), f'모르는 모양은 못 재는 것으로 드러남: {b}')

with tempfile.TemporaryDirectory() as d:
    L, hub = os.path.join(d, 'L'), os.path.join(d, 'hub')
    for x in ('wealth/why', 'wealth/db'):
        os.makedirs(os.path.join(L, x))
    json.dump({'accounts': {'a1': {'rows': [{'ticker': 'AAA', 'qty': 10}, {'ticker': 'BBB', 'qty': 10}]}}}, open(os.path.join(L, 'wealth/db/holdings.json'), 'w'))
    card = {'ticker': 'AAA', 'state': '확정', 'breaks': [br([eps('AAA')])]}
    put = lambda c: json.dump(c, open(os.path.join(L, 'wealth/why/AAA.json'), 'w'))   # noqa: E731
    now = lambda day, h=9: dt.datetime(2026, 12, day, h, tzinfo=B.now().tzinfo)   # noqa: E731
    mail = lambda k: sum(k in f for f in os.listdir(os.path.join(hub, 'core/signal/hq/inbox')))   # noqa: E731
    put(card)
    new, bad = P.run(L, hub, now(24), F=F)
    ok(len(new) == 1 and [b['ticker'] for b in bad] == ['BBB'] and mail('약정닿음') == 1 and mail('약정못잼') == 1, '새로 닿음과 약정 없는 보유를 알림')
    ok(not any('AAA' in open(f, encoding='utf-8').read() + f for f in glob.glob(os.path.join(hub, 'core/signal/hq/inbox/*'))), '공개 편지에 티커 없음')
    ok(not P.run(L, hub, now(24, 10), F=F)[0], '한 번만 알림')
    blind = {**F, 'est_at': None}
    P.run(L, hub, now(24, 11), F=blind)
    ok(not P.run(L, hub, now(24, 12), F=F)[0], '잠깐 못 쟀다가 다시 재도 새로 닿은 것이 아님')
    P.run(L, hub, now(24, 13), F={**F, 'est': {'AAA': E(current=1, **{'30daysAgo': 1})}})
    ok(len(P.run(L, hub, now(24, 14), F=F)[0]) == 1, '풀렸다가 다시 닿으면 다시 알림')
    c2 = copy.deepcopy(card)
    c2['breaks'][0]['handled'] = {'at': '2026-12-23', 'until': '2026-12-25', 'by': '판단'}
    put(c2)
    ok(not P.run(L, hub, now(25), F=F)[0] and len(P.run(L, hub, now(26), F={**F, 'today': dt.date(2026, 12, 26)})[0]) == 1, '이미 다룬 것은 조용하고, 다룬 기한이 지나도 닿아 있으면 다시 알림')
    put({'ticker': 'AAA', 'status': '확정', 'conditions': [{'kind': 'eps_cut', 'value': 5}]})
    ok({b['ticker'] for b in P.measure(L, hub, now(26), F)[1]} == {'AAA', 'BBB'}, '옛 칸으로 적힌 약정은 조용히 넘어가지 않음')

    # 계좌별 추천의 회의로 이어짐
    q, rec = {}, {'a1': {'logged': '2026-12-24T09:00+09:00', 'rows': [{'t': 'AAA'}], 'market': 'US', 'buy_day': '2027-01-01', 'id': 'r'}}
    row = {'id': 'p1', 'ticker': 'AAA', 'accounts': ['a1', 'a9'], 'text': '문장', 'now': '값', 'since': '2026-12-24T10:00+09:00'}
    sig = lambda r: W.signals(q, now(24, 12), {}, rec, {'ma': {}, 'names': {}, 'bars': {}, 'alts': {}}, {}, {}, set(), {'a1': set()}, (), [r])   # noqa: E731
    sig({**row, 'ok': True})
    ok([k for k in q if 'pledge' in k] == ['a1|pledge:p1'] and q['a1|pledge:p1']['state'] == '대기' and q['a1|pledge:p1']['when'] == 'now', '추천 뒤에 닿은 약정 → 바로 회의')
    sig({**row, 'ok': None})
    ok(q['a1|pledge:p1']['state'] == '대기', '못 잰 회차는 그대로 둠')
    q.clear()
    sig({**row, 'ok': True, 'since': '2026-12-24T08:00+09:00'})
    ok(q['a1|pledge:p1']['state'] == '끝', '추천을 정할 때 이미 닿아 있던 것은 기준으로만')

if '--ledger' in sys.argv:
    for f in glob.glob(os.path.join(sys.argv[sys.argv.index('--ledger') + 1], 'wealth/why/*.json')):
        c = json.load(open(f, encoding='utf-8'))
        if not os.path.basename(f).startswith(('_', 'MU', 'SOXX')):      # 판 종목
            ok(c['breaks'] and not any(P.shape(b) for b in c['breaks']), f'실제 약정의 모양: {f}')
print(f'통과 {N}')
