#!/usr/bin/env python3
"""duel.py 시험 — 가짜 장부·가짜 시세로(공개 저장소라 실제 보유 없음). python3 core/wealth/test_duel.py"""
import datetime as dt, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import duel as D  # noqa: E402
import wbase as B  # noqa: E402

US = ['2026-12-09', '2026-12-10', '2026-12-11', '2026-12-14', '2026-12-15', '2026-12-16']
KR = ['2026-12-10', '2026-12-11', '2026-12-14', '2026-12-15', '2026-12-16', '2026-12-17']
NOW = dt.datetime(2026, 12, 17, 16, 30, tzinfo=B.KST)


def bar(c, lo=None, hi=None):
    return {'c': float(c), 'a': float(c), 'o': float(c), 'lo': float(lo or c), 'hi': float(hi or c)}


def bars(**k):
    b = {'KRW=X': {d: bar(1000) for d in US}, 'SPY': {d: bar(100 + i) for i, d in enumerate(US)}, 'QQQ': {d: bar(100) for d in US},
         'AAA': {d: bar(c) for d, c in zip(US, (10, 10, 10, 11, 12, 12))}, 'BBB': {d: bar(c) for d, c in zip(US, (50, 50, 100, 100, 110, 110))},
         '005930': {d: bar(c) for d, c in zip(KR, (100, 100, 100, 100, 110, 110))}}
    b.update(k)
    return b


def ledger(steps=(), now=None, first=None, cur=None, fills=(), judg=None):
    """steps = [(ts, 계좌, {티커: (전, 후)}, {티커: 새 평균단가})]"""
    L = tempfile.mkdtemp()
    first = first or {'a1': {'AAA': (100, 10)}}
    H = {a: dict(v) for a, v in first.items()}

    def wr(p, o):
        p = os.path.join(L, 'wealth', p)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w') as f:
            f.write(o if isinstance(o, str) else json.dumps(o))

    def book():
        return {a: {'holdings': [{'ticker': t, 'qty': q, 'avg': v, 'cur': 'KRW' if t[0].isdigit() else 'USD'} for t, (q, v) in r.items() if q]} for a, r in H.items()}
    wr('db/accounts.json', {'accounts': [{'id': a} for a in first]})
    wr('db/daily/2026-12-10.json', {'date': '2026-12-10', 'accounts': book()})
    lines = []
    for ts, a, mv, avg in steps:
        for t, (_, n) in mv.items():
            H[a][t] = (n, avg.get(t, H[a].get(t, (0, 0))[1]))
        lines.append(json.dumps({'ts': ts, 'account': a, 'fp_after': 'x' if any(q for q, _ in H[a].values()) else '', 'diff': [{'ticker': t, 'before': o, 'after': n} for t, (o, n) in mv.items()]}))
        wr(f'db/daily/{ts[:10]}.json', {'date': ts[:10], 'accounts': book()})
    wr('db/changes.jsonl', '\n'.join(lines))
    wr('db/holdings.json', {'accounts': cur or book()})
    wr('db/fills.jsonl', '\n'.join(json.dumps(f) for f in fills))
    for f, j in (judg or {'20261211-2000.json': J('2026-12-11T20:00+09:00', {'BBB': 100}, '2026-12-11T05:00+09:00')}).items():
        wr(f'judgments/all/{f}', j)
    return L


def J(at, w, fill=None):
    return {'at': at, 'model_ports': [{'direction': '공격', **({'fill_at': fill} if fill else {}), 'holdings': [{'ticker': t, 'weight': x} for t, x in w.items()]}]}


def run(L, b=None, now=NOW):
    return D.build(L, B.HUB, now=now, fetch=False, bars=b or bars())


def ret(a):
    return [round(p / b, 6) if b else 0 for p, b in zip(a['pnl'], a['base'])]


def acc(d, i='a1'):
    return next(a for a in d['acc'] if a['id'] == i)


def test_undone_edit():
    L = ledger([('2026-12-11T10:00+09:00', 'a1', {'AAA': (100, 0)}, {}),
                ('2026-12-12T10:00+09:00', 'a1', {'BBB': (0, 2)}, {'BBB': 3}),
                ('2026-12-13T10:00+09:00', 'a1', {'AAA': (0, 100)}, {'AAA': 10})])
    p = os.path.join(L, 'wealth', 'db', 'changes.jsonl')
    lines = B.read_jsonl(p)
    lines[0].update(kind='edit', eid='a')
    lines[2].update(kind='edit', eid='b', undo_of='a')
    with open(p, 'w', encoding='utf-8') as f:
        for c in lines:
            print(json.dumps(c), file=f)
    books, bad = D.load_books(L)
    assert not bad and [s[2] for s in books['a1']['steps']] == [{'BBB': (0, 2)}]


def test_port_starts_after_publish():
    d = run(ledger())
    p = d['ports'][0]
    assert d['days'] == ['2026-12-14', '2026-12-15', '2026-12-16', '2026-12-17'], d['days']   # 공개 뒤 첫 미국 종가(12/11) = 한국 12/14
    # BBB는 공개 전 종가 50 → 공개 뒤 종가 100: 이 두 배는 추천 성적에 들어가면 안 된다. 그 뒤 100→110과 처음 산 비용만
    assert p['v'][0] == 100 and abs(p['v'][1] - 99.9) < 1e-6 and abs(p['v'][-1] - 110 * 0.999) < 1e-6, p


def test_same_clock():
    d = run(ledger(first={'a1': {'AAA': (100, 10)}, 'a2': {'005930': (10, 100)}}))
    assert ret(acc(d)) == [0.1, round(1 / 11, 6), 0]        # 미국 12/14 종가는 한국 12/15 칸
    assert ret(acc(d, 'a2')) == [0, 0.1, 0]                 # 국내 12/16 종가는 12/16 칸


def test_kr_waits_for_close():
    L = ledger(first={'a1': {'AAA': (100, 10)}, 'a2': {'005930': (10, 100)}})
    d = run(L, now=dt.datetime(2026, 12, 17, 9, 0, tzinfo=B.KST))
    assert len(acc(d)['pnl']) == 3 and len(acc(d, 'a2')['pnl']) == 2   # 장중 국내 값은 쓰지 않는다


def test_deposit_and_transfer():
    # 12/16 새벽(미국 12/15장) 넣은 돈으로 AAA 100주를 12에 더 삼. 산 값 = 그날 종가라 벌어들인 것은 옛 100주 몫뿐
    L = ledger([('2026-12-16T05:00:00+09:00', 'a1', {'AAA': (100, 200)}, {'AAA': 11})])
    d = run(L)
    a = acc(d)
    assert not d['ask'] and a['pnl'][1] == 100 * 1000 - 100 * 12 * 1000 * D.COST, a
    # 계좌 사이로 옮기기(a1 → a2): 둘을 모은 수익은 옮기지 않은 것과 비용만 다르다
    L = ledger([('2026-12-16T05:00:00+09:00', 'a1', {'AAA': (100, 0)}, {}), ('2026-12-16T05:01:00+09:00', 'a2', {'AAA': (0, 100)}, {'AAA': 12})],
               first={'a1': {'AAA': (100, 10)}, 'a2': {'BBB': (1, 50)}})
    d = run(L)
    pnl = [sum(x) for x in zip(*[a['pnl'] + [0] * (3 - len(a['pnl'])) for a in d['acc']])]
    assert pnl[1] == 110000 - 2400, pnl      # AAA 100주 + BBB 1주 − 양쪽 0.1%


def test_bought_price():
    # 하루 안에 11.5에 샀으면 종가 12까지 0.5만 번다
    b = bars()
    b['AAA']['2026-12-15'] = bar(12, 11, 12)
    d = run(ledger([('2026-12-16T05:00:00+09:00', 'a1', {'AAA': (100, 200)}, {'AAA': 10.75})]), b)
    assert acc(d)['pnl'][1] == round(100000 + 100 * 500 - 100 * 11500 * D.COST)


def test_sold_price():
    b = bars()
    b['AAA']['2026-12-15'] = bar(12, 11, 13)
    st = [('2026-12-16T05:00:00+09:00', 'a1', {'AAA': (100, 50)}, {})]
    d = run(ledger(st), b)
    a = acc(d)
    assert len(d['ask']) == 1 and (a['lo'][1], a['hi'][1]) == (-100000, 50000), a      # 앞 확인 뒤 가장 낮은 10 ~ 가장 높은 13 가운데 어디서 팔았는지 모름
    d = run(ledger(st, fills=[{'account': 'a1', 'ticker': 'AAA', 'side': 'sell', 'qty': 50, 'price': 13, 'capture': st[0][0]}]), b)
    a = acc(d)
    assert not d['ask'] and a['lo'][1] == a['hi'][1] == 0 and a['pnl'][1] == 100000 + 50000 - 650, a


def test_port_missing_price_stops():
    b = bars()
    del b['BBB']['2026-12-15']
    p = run(ledger(), b)['ports'][0]
    assert len(p['v']) == 2, p                                # 빈 날을 0%로 메우지 않는다


def test_ahead():
    a = D.ahead('2026-12-22', 57)
    assert a[:4] == ['2026-12-23', '2026-12-24', '2026-12-28', '2026-12-29'] and a[-1] == '2027-03-19', a[-1]      # 성탄절·연말·설·삼일절은 세지 않는다


def test_new_account():
    L = ledger([('2026-12-16T05:00:00+09:00', 'a2', {'AAA': (0, 50)}, {'AAA': 12})], first={'a1': {'AAA': (100, 10)}, 'a2': {}})
    d = run(L)
    a = acc(d, 'a2')
    assert not d['bad'] and a['base'] == [0, 0, 600000] and a['flow'] == [0, 600000, 0], a   # 나중에 생긴 계좌는 산 날부터


def test_sold_all_then_bought_again():
    # 진짜 장부처럼 다 판 줄의 지문은 빈 글자. 다 팔아도 기록은 이어지고, 빈 날의 손익은 0
    out = ('2026-12-15T05:00:00+09:00', 'a1', {'AAA': (100, 0)}, {})
    d = run(ledger([out]))
    assert not d['bad'] and acc(d)['pnl'][2] == 0, d['bad']
    d = run(ledger([out, ('2026-12-16T05:00:00+09:00', 'a1', {'BBB': (0, 5)}, {'BBB': 105})]))
    a = acc(d)
    assert not d['bad'] and len(a['pnl']) == 3 and a['base'][1] == 0 and a['base'][2] > 0, a


def test_no_high_low_is_wide():
    b = D.load_bars(B.HUB, {'SPY'}, '2026-11-20', fetch=False).get('SPY') or {}
    assert all(x['lo'] <= x['c'] <= x['hi'] for x in b.values())


def test_contributions_add_up():
    js = {'20261211-2000.json': J('2026-12-11T20:00+09:00', {'BBB': 60, 'AAA': 40}), '20261215-2000.json': J('2026-12-15T20:00+09:00', {'AAA': 100})}
    b = bars(**{'KRW=X': {d: bar(1000 + 10 * i) for i, d in enumerate(US)}})
    d = run(ledger([('2026-12-16T05:00:00+09:00', 'a1', {'AAA': (100, 50), 'BBB': (0, 5)}, {'BBB': 105})], judg=js), b)
    a, p = acc(d), d['ports'][0]
    for i in range(3):
        assert abs(sum(x[i] for x in a['by'].values()) - a['pnl'][i]) <= 3, (i, a)
        assert abs(sum(x[i] for x in p['by'].values()) - (p['v'][i + 1] / p['v'][i] - 1)) < 1e-4, (i, p)   # 종목 몫을 더하면 그날 수익


def test_broken_book_is_left_out():
    L = ledger(cur={'a1': {'holdings': [{'ticker': 'AAA', 'qty': 77, 'avg': 10}]}})
    d = run(L)
    assert d['bad'] == ['a1'] and not d['acc']


def test_missing_price_stops():
    b = bars()
    del b['AAA']['2026-12-15']
    assert len(acc(run(ledger(), b))['pnl']) == 1            # 빈 날을 앞 값으로 메우지 않고 거기서 끊는다


def test_history_not_rewritten():
    js = {'20261211-2000.json': J('2026-12-11T20:00+09:00', {'BBB': 100}), '20261215-2000.json': J('2026-12-15T20:00+09:00', {'AAA': 100})}
    p = run(ledger(judg=js))['ports'][0]
    k = 1 - D.COST
    assert p['chg'] == ['2026-12-16'], p
    assert abs(p['v'][2] - round(110 * k * (1 - 2 * D.COST), 4)) < 2e-3 and abs(p['v'][3] - p['v'][2]) < 1e-6, p   # 바꾼 뒤에만 AAA, 갈아타는 비용은 판 것과 산 것 둘


def test_changes_show_at_once():
    def at(now, js):
        L = ledger(judg=js)
        return D.changes(L, B.HUB, now=dt.datetime.fromisoformat(now))
    a = J('2026-12-11T20:00+09:00', {'BBB': 60, 'AAA': 40})
    b = {**J('2026-12-23T15:00+09:00', {'BBB': 100}), 'port_changes': [{'port': '공격', 'summary': '이유 한 줄', 'out': [{'ticker': 'AAA', 'why': '뺀 이유'}]}]}
    js = {'20261211-2000.json': a, '20261223-1500.json': b}
    r = at('2026-12-23T15:01:00+09:00', js)                      # 정한 지 1분 — 시세 없이도 바로 보인다
    assert len(r) == 1 and r[0]['from'] == '20261223-1500.json' and r[0]['why'] == '이유 한 줄' and r[0]['now'] == {'BBB': 100}, r
    assert r[0]['moves'] == [{'t': 'AAA', 'a': 40, 'b': 0, 'why': '뺀 이유'}, {'t': 'BBB', 'a': 60, 'b': 100, 'why': ''}] or r[0]['moves'][-1]['t'] == 'AAA'
    assert r[0]['d'] == '2026-12-23' and r[0]['close'] == '2026-12-24T06:00+09:00' and r[0]['day'] == '2026-12-24', r
    # 금요일 새벽 마감이 성탄절이면 그 종가가 들어가는 칸은 다음 거래일
    c = {**js, '20261224-1500.json': J('2026-12-24T15:00+09:00', {'AAA': 100})}
    r = at('2026-12-24T15:01:00+09:00', c)
    assert [x['d'] for x in r] == ['2026-12-24', '2026-12-23'] and r[0]['day'] == '2026-12-28', r
    # 종가를 받기 전에 되돌리면 바뀐 것이 없다
    assert at('2026-12-23T17:00:00+09:00', {**js, '20261223-1600.json': J('2026-12-23T16:00+09:00', {'BBB': 60, 'AAA': 40})}) == []
    assert at('2027-01-20T15:00:00+09:00', js) == []


def test_kr_codes_ask_pool_by_market():
    asked, old = [], D.PR.get_daily
    def fake(ts, **k):
        asked.append(list(ts))
        return {t: [{'date': '2026-12-30', 'close': 10.0}] for t in ts if t in ('123450.KS', '0999Z0.KQ', 'AAA')}
    D.PR.get_daily = fake
    try:
        b = D.load_bars('/없음', {'123450', '0999Z0', 'AAA'}, '2026-12-01')
    finally:
        D.PR.get_daily = old
    assert set(b) == {'123450', '0999Z0', 'AAA'} and b['0999Z0']['2026-12-30']['c'] == 10.0, b
    assert asked == [['AAA'], ['0999Z0.KS', '123450.KS'], ['0999Z0.KQ']], asked


if __name__ == '__main__':
    n = 0
    for k, f in list(globals().items()):
        if k.startswith('test_'):
            f()
            n += 1
    print(f'수익률 비교 시험 {n}개 통과')
