"""매매기록 셈 시험 — 가짜 장부와 가짜 시세만 쓴다. python3 core/wealth/test_trades.py"""
import datetime as dt
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import trades as T  # noqa: E402

DAYS = [(dt.date(2026, 10, 1) + dt.timedelta(days=i)).isoformat() for i in range(75)]
DAYS = [d for d in DAYS if dt.date.fromisoformat(d).weekday() < 5]


def line(a, step, div=None):
    out, adj = {}, 1.0
    for i, d in reversed(list(enumerate(DAYS))):
        c = a + step * i
        out[d] = {'c': c, 'a': c * adj, 'lo': c - 1, 'hi': c + 1, 'o': c}
        if d == div:
            adj *= .99
    return dict(sorted(out.items()))


BARS = {'AAA': line(100, 1), 'BBB': line(200, -1), 'CCC': line(50, .5, DAYS[25]), 'SPY': line(700, 1), 'QQQ': line(600, 1), 'KRW=X': line(1300, .5)}


def ledger(changes, now, avgs=(), notes=(), fills=()):
    L = tempfile.mkdtemp()
    for p in ('wealth/db/daily', 'wealth/review'):
        os.makedirs(os.path.join(L, p))
    w = lambda p, o: open(os.path.join(L, p), 'w', encoding='utf-8').write(o if isinstance(o, str) else json.dumps(o))
    w('wealth/db/accounts.json', {'accounts': [{'id': 'a1', 'name': '시험'}]})
    w('wealth/db/changes.jsonl', '\n'.join(map(json.dumps, changes)))
    w('wealth/db/trade_notes.jsonl', '\n'.join(map(json.dumps, notes)))
    w('wealth/db/fills.jsonl', '\n'.join(map(json.dumps, fills)))
    row = lambda q: {'holdings': [{'ticker': t, 'qty': n, 'avg': a, 'cur': 'USD', 'name': t} for t, (n, a) in q.items()], 'cash': {}}
    w('wealth/db/holdings.json', {'accounts': {'a1': row(now)}})
    for i, q in enumerate(avgs):
        w(f'wealth/db/daily/2026-10-{i + 1:02d}.json', {'date': f'2026-10-{i + 1:02d}', 'accounts': {'a1': row(q)}})
    return L


def ch(ts, diff, **k):
    return {'ts': ts + '+09:00', 'account': 'a1', 'source': 'capture', 'kind': 'replace', 'note': '', 'diff': [{'ticker': t, 'before': a, 'after': b} for t, (a, b) in diff.items()], **k}


FIRST = ch('2026-10-01T09:00:00', {})
NOW = dt.datetime(2026, 12, 1, 9, tzinfo=T.B.KST)


def run(L, now=NOW):
    T.build(L, L, bars=BARS)
    return {r['ticker'] + ('+' if r['side'] == 'buy' else '-') + r['at'][8:10]: r for r in T.B.read_jsonl(os.path.join(L, 'wealth/db/trades.jsonl'))}, T.month(L, L, '2026-11', bars=BARS, now=now)


def test_price_and_sum():
    L = ledger([FIRST, ch('2026-11-10T20:00:00', {'AAA': (10, 0), 'BBB': (4, 9)})], {'BBB': (9, 187.0), 'CCC': (20, 50)}, [{'AAA': (10, 90), 'BBB': (4, 199), 'CCC': (20, 50)}])
    r, d = run(L)
    assert r['BBB+10']['price_kind'] == '되짚음' and abs(r['BBB+10']['price'] - (9 * 187 - 4 * 199) / 5) < 1e-3
    s = r['AAA-10']
    assert s['price_kind'] == '어림' and s['status'] == '사라짐' and s['lo'] < s['price'] < s['hi']
    a = d['accounts']['a1']
    # 다른 길로: 달 끝 값 − 달 첫날 값 − 넣은 돈(배당은 CCC만, 매매한 두 종목에는 없음)
    u0, u1 = d['us']
    fx = {k: BARS['KRW=X'][k]['c'] for k in BARS['KRW=X']}
    v = lambda q, u, f='c': sum(n * BARS[t][u][f] for t, n in q.items()) * fx[u]
    flow = (5 * r['BBB+10']['price'] - 10 * s['price']) * fx['2026-11-09']
    want = v({'BBB': 9}, u1) - v({'AAA': 10, 'BBB': 4}, u0) - flow + v({'CCC': 20}, u1, 'a') - v({'CCC': 20}, u0, 'a')
    assert abs(a['real'] + a['cost'] - want) < 5, (a, want)
    assert abs(a['stay'] + a['trade'] - a['real']) <= 1 and a['trade_lo'] < a['trade'] < a['trade_hi']
    assert d['whole'] and d['total']['n'] == 2


def test_fix_is_not_trade():
    L = ledger([FIRST, ch('2026-11-10T20:00:00', {'AAA': (10, 12)}, note='늦은 반영 바로잡음')], {'AAA': (12, 100)})
    r, d = run(L)
    assert r['AAA+10']['status'] == '바로잡음' and d['total']['n'] == 0 and d['accounts']['a1']['trade'] == 0 and len(d['fixed']) == 1
    assert d['accounts']['a1']['start'] == round(12 * BARS['AAA'][d['us'][0]]['c'] * BARS['KRW=X'][d['us'][0]]['c'])


def test_undo_and_later_month():
    c = ch('2026-11-10T20:00:00', {'AAA': (10, 3)}, kind='edit', source='edit', eid='x')
    u = ch('2026-11-10T20:05:00', {'AAA': (3, 10)}, kind='edit', source='edit', eid='y', undo_of='x')
    L = ledger([FIRST, c, u, ch('2026-12-01T20:00:00', {'AAA': (10, 0)})], {})
    r, d = run(L, dt.datetime(2026, 12, 2, 9, tzinfo=T.B.KST))
    assert list(r) == ['AAA-01'] and d['total']['n'] == 0 and d['accounts']['a1']['start'] > 0


def test_fill_note_and_keep():
    c = ch('2026-11-10T20:00:00', {'AAA': (10, 0)})
    L = ledger([FIRST, c], {}, notes=[{'capture': c['ts'], 'account': 'a1', 'status': '말씀', 'said': '다 팔았어'}], fills=[{'capture': c['ts'], 'account': 'a1', 'ticker': 'AAA', 'price': 131.5}])
    r, _ = run(L)
    assert r['AAA-10']['price'] == 131.5 and r['AAA-10']['price_kind'] == '확인' and r['AAA-10']['status'] == '말씀'
    p = os.path.join(L, 'wealth/db/trades.jsonl')
    x = json.loads(open(p).read())
    x['apps'] = [{'app': '그날 뜬 말'}]
    open(p, 'w').write(json.dumps(x))
    open(os.path.join(L, 'wealth/db/fills.jsonl'), 'w').close()
    r, _ = run(L)      # 다시 만들어도 그날 떠 둔 말과 더 확실한 값은 남는다
    assert r['AAA-10']['apps'] == [{'app': '그날 뜬 말'}] and r['AAA-10']['price'] == 131.5


def test_loops():
    L = ledger([FIRST, ch('2026-11-03T20:00:00', {'AAA': (10, 0)}), ch('2026-11-12T20:00:00', {'AAA': (0, 6)}), ch('2026-11-16T20:00:00', {'AAA': (6, 0)})], {})
    _, d = run(L)
    assert len(d['rebuy']) == 1 and d['rebuy'][0]['pct'] > 0 and d['rebuy'][0]['qty'] == 6 and len(d['quick_sell']) == 1 and not d['habit']['rebuy']['enough']


def test_rebuy_is_capped():
    L = ledger([FIRST, ch('2026-11-03T20:00:00', {'AAA': (10, 0)}), ch('2026-11-05T20:00:00', {'AAA': (0, 8)}), ch('2026-11-06T20:00:00', {'AAA': (8, 16)})], {'AAA': (16, 100)})
    _, d = run(L)
    assert [x['qty'] for x in d['rebuy']] == [8, 2]


def test_missed_trade_is_told():
    L = ledger([FIRST, ch('2026-11-03T20:00:00', {'AAA': (10, 5)}), ch('2026-11-12T20:00:00', {'AAA': (8, 4)})], {'AAA': (4, 100)})      # 5주가 8주로, 그 사이를 못 봄
    _, d = run(L)
    assert d['bad'] == ['a1'] and d['accounts']['a1'].get('bad') and d['total']['n'] == 0


def test_first_minute_of_month():
    L = ledger([FIRST, ch('2026-11-01T08:00:00', {'AAA': (10, 5)}), ch('2026-12-01T08:00:00', {'AAA': (5, 0)})], {})
    _, d = run(L)
    assert [x['at'][:10] for x in d['trades']] == ['2026-11-01']


def test_known_price_and_cash():
    c = ch('2026-11-10T20:00:00', {'005930': (1, 0), '000660': (10, 0)})
    b = {**BARS, '005930': line(30000, 0), '000660': line(100000, 0)}
    L = ledger([FIRST, c], {}, notes=[{'capture': c['ts'], 'account': 'a1', 'proceeds': 1031000}], fills=[{'capture': c['ts'], 'account': 'a1', 'ticker': '005930', 'price': 30000}])
    r = {x['ticker']: x for x in T.build(L, L, bars=b)}
    assert r['005930']['price'] == 30000 and abs(r['000660']['price'] - 100100) < 1e-6 and r['000660']['price_kind'] == '맞춤'


def test_broken_source_keeps_old():
    L = ledger([FIRST, ch('2026-11-03T20:00:00', {'AAA': (10, 5)}), ch('2026-11-12T20:00:00', {'AAA': (5, 0)})], {})
    run(L)
    p, q = (os.path.join(L, 'wealth/db', x) for x in ('trades.jsonl', 'changes.jsonl'))
    was, rows = open(p).read(), open(q).read().splitlines()
    no = {k: v for k, v in BARS.items() if k != 'AAA'}
    T.build(L, L, bars=no)      # 시세가 끊겨도 앞서 센 값과 폭은 남는다
    assert [json.loads(x) for x in open(p)] == [json.loads(x) for x in was.splitlines()]
    was = open(p).read()
    for keep in (rows[:1], rows[:2]):
        open(q, 'w').write('\n'.join(keep))
        try:
            T.build(L, L, bars=BARS)
            raise AssertionError('줄어든 기록을 덮어씀')
        except SystemExit:
            assert open(p).read() == was


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'):
            f()
            print('통과', k)
