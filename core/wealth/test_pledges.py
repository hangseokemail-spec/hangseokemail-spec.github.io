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
ok(j([{'type': 'from_high', 'listed': '2026-12-22', 'ticker': 'AAA', 'value': 15}])['ok'] is True and j([{'type': 'from_high', 'listed': '2026-12-22', 'ticker': 'AAA', 'value': 15, 'days': 2}])['ok'] is False, '고점 대비')
ok('50일선이 아직 없음' in j([{'type': 'ma', 'ticker': 'AAA', 'ma': 50, 'op': '<', 'listed': '2026-12-22'}])['now'] and j([{'type': 'ma', 'ticker': 'AAA', 'ma': 3, 'op': '<'}])['ok'] is True, '상장 초기의 이동평균')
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
          br([cl('AAA', '<', 1, until='내일')]), {'text': 'x', 'verify': [[{'type': []}]]}, br([cl('AAA', [], 1)]), br([cl('AAA ', '<', 1)]), br([{**w, 'tickers': ['AAA ']}])):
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

    # 한 줄이 틀려도, 파일 하나가 깨져도 나머지는 잼 · 문장이 같아도 재는 것이 다르면 다른 줄
    put({'ticker': 'AAA', 'breaks': [br([{'type': 'ma', 'ticker': 'AAA', 'ma': 0, 'op': '<'}]), br([eps('AAA')]), br([eps('AAA', -500)]), br([eps('AAA')])]})
    json.dump({'ticker': [], 'breaks': []}, open(os.path.join(L, 'wealth/why/ZZ.json'), 'w'))
    rows, bad = P.measure(L, hub, now(24), F)
    ok([r['ok'] for r in rows] == [None, True, False, True] and len({r['id'] for r in rows}) == 4 and {b['ticker'] for b in bad} == {'AAA', 'BBB', 'ZZ'}, '틀린 줄만 떼어 냄')
    os.remove(os.path.join(L, 'wealth/why/ZZ.json'))

    # 다뤘다는 표시가 틀리면 표시만 버리고 조건은 그대로 잼
    for h in ({'until': '2027-01-05'}, {'at': '2026-12-30', 'until': '2027-01-05', 'by': 'x'}, {'at': '2026-12-20', 'until': '2026-12-10', 'by': 'x'}):
        put({**card, 'breaks': [br([eps('AAA')], handled=h)]})
        rows, bad = P.measure(L, hub, now(24), F)
        ok(rows[0]['ok'] is True and 'handled' not in rows[0] and any('handled' in b['why'] for b in bad), f'틀린 표시: {h}')
    # 읽지 못하는 약정은 그 종목을 든 계좌를 멈춤. 처음부터 없는 것은 편지로만, 재던 것이 사라지면 멈춤
    for c in ({'ticker': 'AAA', 'breaks': []}, {'ticker': 'AAA', 'breaks': 1}, []):
        put(c)
        P.tickers([j_ for _, j_ in P.cards(L, {'AAA': ['a1']})], {})
        ok([b['accounts'] for b in P.measure(L, hub, now(24), F)[1] if b.get('blind') and b['ticker'] == 'AAA'] == [['a1']], f'깨진 약정 파일: {c}')
    sp0 = os.path.join(L, 'wealth/turn/pledge_state.json')
    os.path.exists(sp0) and os.remove(sp0)
    put(card)
    P.run(L, hub, now(24, 15), F=F)
    os.remove(os.path.join(L, 'wealth/why/AAA.json'))
    for h in (16, 17):
        P.run(L, hub, now(24, h), F=F)
        ok([b['ticker'] for b in json.load(open(sp0))['bad'] if b.get('blind') and b['why'] == P.GONE] == ['AAA'], '재던 약정이 사라짐')
    os.remove(sp0)

    # 재지 못한 것도 알림에 셈
    put(card)
    ok(any('묵음' in b['why'] for b in P.run(L, hub, now(27), F=blind)[1]) and mail('약정자료없음') == 2, '자료가 없어 못 잰 약정을 알림(24일과 27일에 한 장씩)')

    # 편지를 못 쓰면 다음 회차에 다시 씀
    os.remove(os.path.join(L, 'wealth/turn/pledge_state.json'))
    hf = os.path.join(L, *P.HITS)
    os.path.exists(hf) and os.remove(hf)
    real = B.task_file

    def broke(*a, **k):
        raise OSError
    B.task_file = broke
    try:
        P.run(L, hub, now(24, 20), F=F)
        ok(False, '편지 실패가 드러나야 함')
    except OSError:
        pass
    finally:
        B.task_file = real
    ok(len(P.run(L, hub, now(24, 21), F={**F, 'est': {'AAA': E(current=1, **{'30daysAgo': 1})}})[0]) == 1 and not P.run(L, hub, now(24, 22), F={**F, 'est': {'AAA': E(current=1, **{'30daysAgo': 1})}})[0], '편지를 쓸 때까지 다시. 그사이 풀려도')

    # 계좌별 추천의 회의로 이어짐 — 재는 코드의 상태를 그대로 넘김
    rec = {'a1': {'logged': '2026-12-24T23:00+09:00', 'rows': [{'t': 'AAA'}], 'market': 'US', 'buy_day': '2027-01-01', 'id': 'r'}}
    hit, calm = F, {**F, 'est': {'AAA': E(current=1, **{'30daysAgo': 1})}}
    H = [0]
    sp = os.path.join(L, 'wealth/turn/pledge_state.json')

    def step(*fs, see=True, q=None):
        for f in fs:
            H[0] += 1
            P.run(L, hub, now(24) + dt.timedelta(minutes=30 * H[0]), F=f)
        if see:
            W.signals(q, now(25), {}, rec, {'ma': {}, 'names': {}, 'bars': {}, 'alts': {}}, {}, {}, set(), {'a1': set()}, (), P.hits(L)[0])
        return sorted(v['state'] for x, v in q.items() if '|pledge:' in x)

    def wipe():
        for x in (sp, hf):
            os.path.exists(x) and os.remove(x)
    for fs, want, why in (((calm,), [], '닿지 않으면 없음'), ((hit,), ['대기'], '추천을 정하기 전에 닿은 것도 회의가 봐야 함'), ((hit, calm), ['대기'], '두 검사 사이에 닿았다 풀려도 남음'), ((hit, blind), ['대기'], '닿은 뒤 못 재도 남음'), ((hit, calm, hit), ['대기'] * 2, '두 번 닿으면 둘 다 남음')):
        wipe()
        ok(step(*fs, q={}) == want, why)
    wipe()
    q, end = {}, lambda q: [v.update(state='끝') for v in q.values()]
    step(hit, q=q)
    end(q)
    ok(step(hit, hit, blind, hit, q=q) == ['끝'], '회의가 끝났고 그대로 닿아 있으면 다시 열지 않음')
    ok(step(calm, hit, q=q) == ['끝', '대기'], '풀렸다가 다시 닿으면 회의도 다시')
    end(q)
    step(calm, q=q)
    os.remove(sp)
    ok(step(hit, q=q) == ['끝', '끝', '대기'], '상태 파일이 새로 만들어져도 새로 닿은 것은 새 일')
    wipe()
    P.run(L, hub, now(24, 1), F=hit)
    put({**card, 'breaks': [br([eps('AAA', -500)])]})
    ok(step(calm, q={}) == ['대기'], '회의가 보기 전에 약정 문장을 고쳐도 앞서 닿은 것은 남음')
    json.dump({'accounts': {'a1': {'rows': [{'ticker': 'AAA', 'qty': 10}]}, 'a2': {'rows': [{'ticker': 'AAA', 'qty': 1}]}}}, open(os.path.join(L, 'wealth/db/holdings.json'), 'w'))
    P.run(L, hub, now(24, 2), F=calm)
    ok([x['accounts'] for x in P.hits(L)[0]] == [['a1']], '뒤에 그 종목을 산 계좌에는 앞의 일을 묻지 않음')
    wipe()
    put(card)
    P.run(L, hub, now(24, 1), F=hit)
    put({**card, 'breaks': [br([eps('AAA')], handled={'at': '2026-12-24T01:10:00+09:00', 'until': '2027-01-05', 'by': '협의체'})]})
    ok(step(hit, q={}) == [] and P.hits(L)[0][0]['done'], '협의체가 다뤘다고 적은 것은 뒤에 추천이 생겨도 다시 열지 않음')
    wipe()
    put(card)
    old_ = {'id': 'x', 'ticker': 'AAA', 'accounts': ['a1'], 'text': '앞 문장', 'ok': True, 'now': '-25%'}
    json.dump({'at': '2026-12-24T00:00:00+09:00', 'rows': [old_, {**old_, 'id': 'y', 'ok': False}]}, open(sp, 'w'))
    try:
        P.run(L, hub, now(24, 3), F=calm)
        ok(False, '앞 모양이면 멈춰야 함')
    except RuntimeError:
        ok('v' not in json.load(open(sp)), '앞 모양의 상태는 짐작해 옮기지 않고 멈춤')
    os.remove(sp)
    P.run(L, hub, now(24, 3), F=calm)
    with open(hf, 'a') as f:
        f.write('{\n')
    ok(not P.hits(L)[1] and any('pledge_hits' in b['why'] for b in P.run(L, hub, now(24, 4), F=calm)[1]), '기록이 깨지면 드러남')

# 아스트라 5차에서 드러난 길
with tempfile.TemporaryDirectory() as d:
    L, hub = os.path.join(d, 'L'), os.path.join(d, 'hub')
    for x in ('wealth/why', 'wealth/db'):
        os.makedirs(os.path.join(L, x))
    sp, hf = os.path.join(L, 'wealth/turn/pledge_state.json'), os.path.join(L, *P.HITS)
    own = lambda **k: json.dump({'accounts': {a: {'rows': [{'ticker': t, 'qty': 1} for t in ts]} for a, ts in k.items()}}, open(os.path.join(L, 'wealth/db/holdings.json'), 'w'))   # noqa: E731
    put = lambda c, n='AAA': json.dump(c, open(os.path.join(L, f'wealth/why/{n}.json'), 'w'))   # noqa: E731
    go = lambda day, h=9, f=F: P.run(L, hub, dt.datetime(2026, 12, day, h, tzinfo=B.KST), F=f)   # noqa: E731
    state = lambda: json.load(open(sp))   # noqa: E731
    blind = lambda: {(b['ticker'], a) for b in state()['bad'] if b.get('blind') for a in b['accounts']}   # noqa: E731
    calm = {**F, 'est': {'AAA': E(current=1, **{'30daysAgo': 1})}}
    card = {'ticker': 'AAA', 'breaks': [br([eps('AAA')])]}
    own(a1=['AAA'])
    put(card)
    os.makedirs(os.path.dirname(sp))
    go(20)
    own(a1=['AAA'], a2=['AAA'])
    go(20, 11)
    go(20, 12)
    ok([x['accounts'] for x in P.hits(L)[0]] == [['a1'], ['a2']] and len({x['hit'] for x in P.hits(L)[0]}) == 2, '닿아 있는 동안 새로 산 계좌에도 한 번 따로 적음')
    keep = open(hf).read()
    os.remove(hf)
    ok(not P.hits(L)[1], '닿은 기록이 사라지면 온전하지 않음')
    go(20, 13)
    go(20, 14)
    ok(not P.hits(L)[1] and any('기록깨짐' in f for f in os.listdir(os.path.join(hub, 'core/signal/hq/inbox'))), '다음 회차가 돌아도 저절로 정상이 되지 않고 알림')
    open(hf, 'w').write(keep)
    ok(P.hits(L)[1], '되살리면 풀림')
    for ln in ('{"hit":"h","id":"P","ticker":"AAA","at":"2026-12-20","accounts":["a1"],"done":"false"}', '{"hit":"h","id":"P","ticker":"AAA","at":"2026-12-20","accounts":[]}', '{"done":"h"}', '{"hit":"h","id":"P","ticker":"AAA","at":"2026-12-20","accounts":"a1"}', keep.splitlines()[0]):
        open(hf, 'w').write(keep + ln + '\n')
        ok(not P.hits(L)[1], '계좌가 목록이 아니거나 번호가 겹치면 온전하지 않음')
    id_, at_ = P.hits(L)[0][0]['hit'], P.hits(L)[0][0]['at']
    for at in ('"깨진 시각"', 'null', '20261225', '"2026-12-25T깨짐"', '"2027-01-01"', '"2000-01-01T00:00:00+09:00"', None):
        open(hf, 'w').write(keep + f'{{"done":["{id_}"]' + (f',"at":{at}' if at else '') + '}\n')
        ok(not P.hits(L)[1], f'처리 표시의 때가 깨졌거나 닿기 전이면 온전하지 않음 {at}')
    open(hf, 'w').write(keep + '{"done":[],"at":"2027-01-01T00:00:00+09:00"}\n')
    ok(not P.hits(L)[1], '빈 목록을 다뤘다는 표시')
    open(hf, 'w').write(keep + '{"at":"2026-12-25T10:00:00+09:00"}\n')
    ok(not P.hits(L)[1], '무엇을 다뤘는지 없는 표시')
    open(hf, 'w').write(keep + f'{{"done":["{id_}"],"at":"2027-01-01T00:00:00+09:00"}}\n')
    ok(P.hits(L)[1] and P.hits(L)[0][0]['done'], '바른 표시는 받음')
    open(hf, 'w').write(keep)

    # 약정이 없는 종목 — 처음부터 있던 것은 멈추고, 새로 산 것이 확인된 계좌만 말미를 줌
    os.remove(sp)
    own(a1=['AAA', 'BBB'])
    go(20, 15, calm)
    ok(blind() == {('BBB', 'a1')}, '재기 시작할 때부터 약정이 없으면 멈춤')
    own(a1=['AAA', 'BBB'], a2=['BBB', 'CCC'])
    go(20, 16, calm)
    ok(blind() == {('BBB', 'a1')} and any('새로 산' in b['why'] and b['accounts'] == ['a2'] for b in state()['bad']), '새로 산 계좌는 말미 안에는 편지로만')
    go(28, 9, {**calm, 'today': dt.date(2026, 12, 28)})
    ok(blind() >= {('BBB', 'a2'), ('CCC', 'a2')}, '말미가 지나면 멈춤')
    own(a1=['AAA'], a2=[])
    put([])
    go(28, 10, calm)
    os.remove(os.path.join(L, 'wealth/why/AAA.json'))
    go(28, 11, calm)
    ok(blind() == {('AAA', 'a1')} and P.GONE in str(state()['bad']), '깨진 약정 파일을 지워도 풀리지 않음')
    put({**card, 'ticker': 'AAB'})
    go(28, 12, calm)
    ok(blind() == {('AAA', 'a1')}, '파일 이름과 다른 티커가 적힌 약정')
    os.remove(os.path.join(L, 'wealth/why/AAA.json'))

    own(a1=['BRK-B'])
    put({'ticker': 'BRK.B', 'breaks': [br([cl('AAA', '<', 1)])]}, 'BRK-B')
    os.remove(sp)
    go(20, 9, calm)
    ok(not blind() and [r['ticker'] for r in state()['rows']] == ['BRK-B'], '점과 붙임표는 같은 회사')
    os.remove(os.path.join(L, 'wealth/why/BRK-B.json'))

    # 앞날이 적힌 표시는 그날이 와도 저절로 살아나지 않음 · 시각까지 견줌
    own(a1=['AAA'])
    os.remove(sp)
    mark = lambda at: put({**card, 'breaks': [br([eps('AAA')], handled={'at': at, 'until': '2027-01-05', 'by': 'x'})]})   # noqa: E731
    mark('2026-12-23')
    go(22, 9)
    go(23, 9)
    ok('handled' not in state()['rows'][0], '앞날로 잘못 적은 표시')
    mark('2026-12-23T20:00:00+09:00')
    go(23, 10)
    ok('handled' not in state()['rows'][0], '같은 날 뒤 시각도 앞날')
    mark('2026-12-23T09:30:00+09:00')
    go(23, 11)
    ok(state()['rows'][0].get('handled') and all(h.get('done') == (h['at'] <= '2026-12-23T09:30') or not h.get('done') for h in P.hits(L)[0]), '바로 적으면 받아들임')
    ok(not P.answered({'at': '2026-12-20T10:00:00+09:00'}, {'hit': 'h', 'at': '2026-12-20T10:00:00+09:00'}) and P.answered({'at': '2026-12-20T10:00:01+09:00'}, {'hit': 'h', 'at': '2026-12-20T10:00:00+09:00'}) and not P.answered({'at': '2026-12-21T10:00:00+09:00', 'hits': []}, {'hit': 'h', 'at': '2026-12-20'}), '같은 시각이거나 번호를 비워 적었으면 끝내지 않음')
    # 회의보다 뒤에 닿은 것은 앞 회의의 표시로 끝나지 않음
    os.remove(hf)
    os.remove(sp)
    put(card)
    go(23, 9)
    go(23, 10, calm)
    go(23, 11)
    mark('2026-12-23T09:20:00+09:00')
    go(23, 12)
    ok([bool(h.get('done')) for h in P.hits(L)[0]] == [True, False], '앞 회의가 본 것만 끝남')
    put({**card, 'breaks': [br([eps('AAA')], handled={'at': '2026-12-23', 'until': '2027-01-05', 'by': 'x', 'hits': [P.hits(L)[0][1]['hit']]})]})
    go(23, 13)
    ok(all(h.get('done') for h in P.hits(L)[0]), '기록 번호를 적으면 그것이 끝남')
    young = {**F, 'bars': {'AAA': run_of([100, 90, 80])}}
    put({'ticker': 'AAA', 'breaks': [br([{'type': 'ma', 'ticker': 'AAA', 'ma': 50, 'op': '<', 'listed': '2026-12-17'}])]})
    go(24, 9, young)
    a_ = state()['rows'][0].get('blind')
    go(24, 10, {**F, 'bars': {'AAA': run_of([80], T)}})
    ok(not a_ and state()['rows'][0].get('blind'), '종가 앞부분이 사라진 것은 새로 상장한 것이 아님')

# 1.0 → 0.8은 정확히 −20%, 100 → 80도
edge = {**F, 'est': {'AAA': E(current=.8, **{'30daysAgo': 1.0})}, 'bars': {'AAA': run_of([100, 80])}}
ok(j([eps('AAA')], f=edge)['ok'] is True and j([{'type': 'from_high', 'listed': '2026-12-22', 'ticker': 'AAA', 'value': 20}], f=edge)['ok'] is True, '문턱에 꼭 맞으면 닿음')
ok(j([eps('BBB', -20, '>=')])['ok'] is True and j([eps('CCC', -20, '>=')])['ok'] is None and j([eps('CCC', 0, '<')])['ok'] is None, '적자에서의 방향')
ok(j([{**w, 'tickers': ['AAA'], 'value': 33.333333333}], f={**F, 'bars': {'AAA': run_of([5]), 'BBB': run_of([5])}, 'hold': {'a1': {'AAA': 1, 'BBB': 2}}})['ok'] is True, '문턱을 조금이라도 넘으면 넘은 것')
gone = {**F, 'open': lambda t, d: d != '2026-12-23', 'bars': {'AAA': [('2026-12-21', 90), ('2026-12-24', 80)]}}
ok(j([cl('AAA', '<', 95, days=2)], f=gone)['ok'] is None and j([cl('AAA', '<', 95, days=2)], f={**gone, 'open': lambda t, d: d not in ('2026-12-22', '2026-12-23')})['ok'] is True, '거래일이 빠지면 못 잼, 쉬는 날이면 이어진 것')
miss = j([{'type': 'ma', 'ticker': 'AAA', 'ma': 3, 'op': '<'}], f={**F, 'open': lambda t, d: d != '2026-12-24', 'bars': {'AAA': [('2026-12-21', 100), ('2026-12-23', 80)]}})
ok(miss['ok'] is None and miss.get('blind'), '가운데 종가가 빠진 것은 새로 상장한 것이 아님')
ok(j([cl('AAA', '<', 95)], f={**F, 'last': lambda t: '2026-12-25'}).get('blind') and j([cl('AAA', '<', 95)], f={**F, 'last': lambda t: '2026-12-24'})['ok'] is True, '어제 종가가 빠지면 못 잼')
ok(j([{**lag, 'since': '2026-12-08'}], f={**F, 'bars': {k: run_of([1, 2], T - dt.timedelta(days=15)) + ([(T.isoformat(), 1)] if k == 'AAA' else [('2026-12-23', 1)]) for k in ('AAA', 'BBB')}})['ok'] is None, '함께 있는 마지막 날이 오래되면 못 잼')
for b in (br([{**w, 'tickers': 'AAA'}]), br([{**w, 'tickers': ['AAA', 'AAA']}]), br([cl('AAA', '<', 1, days=1.9)])):
    ok(P.judge(b, F).get('broken'), f'모양이 틀림: {b}')
ok(j([eps('ZZZ')]).get('blind') and not j([{'type': 'ma', 'ticker': 'AAA', 'ma': 50, 'op': '<', 'listed': '2026-12-22'}]).get('blind') and j([{'type': 'ma', 'ticker': 'AAA', 'ma': 50, 'op': '<', 'listed': '2026-11-01'}]).get('blind') and j([{'type': 'ma', 'ticker': 'AAA', 'ma': 50, 'op': '<'}]).get('blind'), '자료가 없는 것은 안내를 멈출 일, 상장 초기의 이동평균은 아님')

if '--ledger' in sys.argv:
    for f in glob.glob(os.path.join(sys.argv[sys.argv.index('--ledger') + 1], 'wealth/why/*.json')):
        c = json.load(open(f, encoding='utf-8'))
        if not os.path.basename(f).startswith(('_', 'MU', 'SOXX')):      # 판 종목
            ok(c['breaks'] and not any(P.shape(b) or P.handled_error(b) for b in c['breaks']), f'실제 약정의 모양: {f}')
print(f'통과 {N}')
