#!/usr/bin/env python3
"""acct.py 시험 — 가짜 장부·가짜 시세로(공개 저장소라 실제 보유 없음). python3 core/wealth/test_acct.py"""
import copy, datetime as dt, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import acct as A  # noqa: E402
import wbase as B  # noqa: E402

NOW = dt.datetime(2026, 12, 14, 12, 0, tzinfo=B.KST)
SP = {'AAA', 'BBB', 'CCC', 'DDD', 'EEE', 'FFF'}
OKN = []


def ok(name, cond, got=''):
    OKN.append(name)
    if not cond:
        raise SystemExit(f'실패: {name} {got}')


def us_days(a, n):
    d, out = dt.date.fromisoformat(a), []
    while len(out) < n:
        if A.is_open(d.isoformat(), 'US'):
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def why():
    return {'change': 'ㄱ', 'moat': 'ㄴ', 'now': 'ㄷ', 'size': 'ㄹ', 'sell': 'ㅁ', 'grade': dict.fromkeys(A.GRADES, '보통'), 'anti': [{'q': '반대', 'a': '답', 'ok': '답이 됨'}]}


def J(w, buy='2026-12-14', **k):
    return {'judge': 'Claude Fable 5.2', 'council': [{'seat': '아스트라', 'model': 'gpt-6.3-astra', 'verdict': '찬성'}], 'split': [], 'headline': '시험',
            'target': [{'ticker': t, 'pct': x} for t, x in w.items()], 'stocks': [{'ticker': t, 'why': why()} for t in w], 'buy_day': buy, 'cash_why': '시험', **k}


def errs(j, last=None, sold=None, kind='us', now=NOW, names=None):
    return A.errors(j, kind, last, sold or {}, now, SP, names or {})


W5 = dict.fromkeys(('AAA', 'BBB', 'CCC', 'DDD', 'EEE'), 20)
base = errs(J(W5))
ok('바른 판단은 막히지 않음', base == [], base)


def blocked(name, word, *a, **k):
    e = errs(*a, **k)
    ok(name, any(word in x for x in e), e)


blocked('Fable이 아니면 막힘', 'Fable', J(W5, judge='Claude Opus 5.6'))
blocked('아스트라가 없으면 막힘', '아스트라', J(W5, council=[{'seat': '네온', 'verdict': '찬성'}]))
blocked('아스트라 불참이면 막힘', '아스트라', J(W5, council=[{'seat': '아스트라', 'verdict': '불참'}]))
blocked('S&P 500 밖은 막힘', 'S&P 500 밖', J({'ZZZ': 20}))
blocked('한 회사 20% 초과는 막힘', '20%를 넘음', J({'AAA': 30}))
blocked('지난 날에 산 것처럼 적으면 막힘', '이미 끝남', J(W5, buy='2026-12-11'))
blocked('사는 날이 없으면 막힘', 'buy_day)이 없음', J(W5, buy=''))
blocked('쉬는 날은 막힘', '열리는 날이 아님', J(W5, buy='2026-12-19'))
blocked('현금 이유가 없으면 막힘', 'cash_why', J({'AAA': 20}, cash_why=''))
blocked('이유가 덜 차면 막힘', '이유 글이 빠짐', J(W5, stocks=[{'ticker': t, 'why': {**why(), 'sell': ''}} for t in W5]))
blocked('이미 나온 종가로 조건을 걸면 막힘', '이미 나옴', J(W5, alt=[{'on': '2026-12-11', 'test': 'below200', 'k': 0.7}]))
blocked('국내 계좌에 미국 종목은 막힘', '살 수 없는', J(W5), kind='pension')
blocked('IRP 위험자산 70% 초과는 막힘', '70%를 넘음', J({'379800': 80, '456600': 20}, safe=['456600']), kind='irp', names={'379800': '가', '456600': '나'})
last = {'rows': [{'t': 'AAA', 'w': 20}, {'t': 'BBB', 'w': 20}]}
cause = {'kind': '실적', 'line': '시험'}
blocked('이유 없이 바꾸면 막힘', 'cause', J({'AAA': 20}), last)
blocked('어중간하게 줄이면 막힘', '전부 또는 절반', J({'AAA': 15, 'BBB': 20}, cause=cause), last)
ok('절반으로 줄이기는 됨', errs(J({'AAA': 10, 'BBB': 20}, cause=cause), last) == [])
blocked('스무 날 안에 뒤집으면 막힘', '뒤집으면서', J({'AAA': 20}, cause=cause), last, {'BBB': (1, '2026-12-10')})
ok('사실로 틀렸다는 글이 있으면 뒤집기 됨', errs(J({'AAA': 20}, cause=cause, wrong_before={'BBB': '계약이 이어진다고 보았으나 회사가 해지를 공시함'}), last, {'BBB': (1, '2026-12-10')}) == [])

# 기록
log, prev = [], ''
for i in range(3):
    r = {'n': i + 1, 'x': i, 'prev': prev}
    r['sha'] = prev = A.sha(r)
    log.append(r)
ok('온전한 기록', A.verify(log) == 3)
bad = copy.deepcopy(log); bad[1]['x'] = 9
ok('고친 줄부터 멈춤', A.verify(bad) == 1)
ok('빠진 줄부터 멈춤', A.verify([log[0], log[2]]) == 1)

# 따라가기
T = us_days('2026-12-14', 5)
flat = dict.fromkeys(T, 1.0)


def go(evs, raw, fx=flat):
    return A.walk(evs, T, raw, raw, fx)


P = {'AAA': dict(zip(T, (10, 11, 12, 12, 12))), 'BBB': dict(zip(T, (100, 100, 100, 110, 121)))}
n = go([(T[0], {'AAA': 1.0})], P)
ok('사고 오른 만큼 번다', abs(n[T[2]][0] - 0.999 * 1.2) < 1e-9, n[T[2]][0])
n = go([(T[0], {'AAA': 0.7})], P)
ok('70%만 사면 나머지는 현금', abs(n[T[2]][0] - (0.3 + 0.7 * 0.999 * 1.2)) < 1e-9, n[T[2]][0])
J3 = {'AAA': dict(zip(T, (10, 11, 11.1, 12, 12)))}
n = go([(T[1], {'AAA': 1.0})], J3)
ok('종가가 3% 넘게 뛰면 다음 장에 삼', abs(n[T[1]][0] - 1) < 1e-12 and abs(n[T[3]][0] - 0.999 * 12 / 11.1) < 1e-9, n)
n = go([(T[0], {'AAA': 0.5, 'BBB': 0.5}), (T[2], {'BBB': 1.0})], P)
a = 0.5 * 0.999 * 1.2 * 0.999      # AAA를 판 돈
b = 0.5 * 0.999
ok('판 돈으로 바꿔 삼', abs(n[T[4]][0] - (b * 1.21 + a * 0.999 * 1.21)) < 1e-9, n[T[4]][0])
ok('날마다 번 돈의 합 = 가치의 변화', all(abs(n[y][0] - n[x][0] - sum(n[y][1].values())) < 1e-12 for x, y in zip(T, T[1:])))
n = go([(T[0], {'AAA': 1.0}), (T[2], {'AAA': 0.5})], P)
ok('절반 팔면 절반이 현금', abs(n[T[2]][0] - 0.999 * 1.2 * (1 - 0.0005)) < 1e-9, n[T[2]][0])
n = go([(T[0], {'AAA': 0.5})], P, dict(zip(T, (1000, 1100, 1100, 1100, 1100))))
ok('환율이 오르면 달러 현금도 오름', n[T[1]][1][A.CASH] > 0 and abs(n[T[1]][0] - 1.1 * (0.5 + 0.5 * 0.999 * 1.1)) < 1e-9)
ok('시세가 빈 날에서 멈춤', max(go([(T[0], {'AAA': 1.0})], {'AAA': {T[0]: 10, T[1]: 11}})) == T[1])
v, by = A.chain([(0.1, {'x': 0.06, 'y': 0.04}), (-0.05, {'x': -0.05})])
ok('몫을 더하면 전체 수익률', abs(sum(by.values()) - (v[-1] - 100)) < 1e-9)
ok('가장 깊은 하락', A.drop([100, 120, 90, 130]) == -25.0)

# 현금 30% 신호
D260 = us_days('2025-10-01', 300)
up = [(d, 100 + i * .1) for i, d in enumerate(D260[:260])]
ok('오르는 시장에서는 꺼짐', A.risk_off(A.averages(up)) == [])
dn = up + [(d, 90 - i * .5) for i, d in enumerate(D260[260:])]
sw = A.risk_off(A.averages(dn))
ok('두 주 연속 아래면 켜짐', len(sw) == 1 and sw[0][1] is True, sw)

# 판정
p = lambda rec, mine, state='판정 가능', bd=3, cash=True, dd=(-5, -9): {'rec': rec, 'mine': mine, 'state': state, 'band': {'mine': bd}, 'cash_known': cash, 'dd': {'rec': dd[0], 'mine': dd[1]}}   # noqa: E731
L1, L2 = [100.0] * 253, [100.0] * 253
L1[62], L1[63], L1[252] = 120, 120, 120
ok('석 달 전에는 모름', A.verdict(p(L1, L2), 62) == '모름')
ok('석 달 뒤에는 앞섬까지만', A.verdict(p(L1, L2), 63) == '추천이 앞섬')
ok('일 년 뒤에야 나음', A.verdict(p(L1, L2), 252) == '추천이 나음')
ok('내가 이기면 그렇게 말함', A.verdict(p(L2, L1, dd=(-9, -5)), 252) == '내가 나음', A.verdict(p(L2, L1), 252))
ok('우연의 폭 안이면 비슷함', A.verdict(p(L1, L2, bd=25), 252) == '비슷함')
ok('더 깊이 떨어졌으면 나음이라 하지 않음', A.verdict(p(L1, L2, dd=(-20, -5)), 252) == '추천이 앞섬')
ok('현금을 모르면 나음이라 하지 않음', A.verdict(p(L1, L2, cash=False), 252) == '추천이 앞섬')

# 처음부터 끝까지: 전액 현금 계좌가 추천대로 산 경우 → 같이 가는 중
L = tempfile.mkdtemp()


def wr(f, o):
    f = os.path.join(L, 'wealth', f)
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, 'w') as h:
        h.write(o if isinstance(o, str) else json.dumps(o, ensure_ascii=False))


days = us_days('2026-12-01', 22)
bar = lambda c: {'c': float(c), 'a': float(c), 'o': float(c), 'lo': float(c), 'hi': float(c)}   # noqa: E731
BR = {'KRW=X': {d: bar(1000) for d in days}, 'SPY': {d: bar(100 + i * .1) for i, d in enumerate(days)}, 'AAA': {d: bar(10 * 1.01 ** i) for i, d in enumerate(days)}, 'BBB': {d: bar(20 * 0.995 ** i) for i, d in enumerate(days)}}
END = dt.datetime(2026, 12, 29, 16, 0, tzinfo=B.KST)
buy = '2026-12-14'


def world(trade, paid=1.0):
    """12/14 종가로 trade {티커: 원}만큼 산 계좌. 처음엔 원화 1천만 원."""
    c0 = 10_000_000
    held = {t: w / (BR[t][buy]['c'] * 1000) for t, w in trade.items()}
    left = c0 - sum(trade.values())
    wr('db/accounts.json', {'accounts': [{'id': 'a1'}]})
    wr('db/daily/2026-12-10.json', {'date': '2026-12-10', 'accounts': {'a1': {'holdings': [], 'cash': {'KRW': c0}, 'updated': '2026-12-10T09:00+09:00'}}})
    wr('db/changes.jsonl', json.dumps({'ts': '2026-12-15T08:00+09:00', 'account': 'a1', 'fp_after': 'x', 'diff': [{'ticker': t, 'before': 0, 'after': q} for t, q in held.items()]}))
    after = {'a1': {'holdings': [{'ticker': t, 'qty': q, 'avg': BR[t][buy]['c'] * paid, 'cur': 'USD'} for t, q in held.items()], 'cash': {'KRW': left}, 'updated': '2026-12-15T08:00+09:00'}}
    wr('db/daily/2026-12-15.json', {'date': '2026-12-15', 'accounts': after})
    wr('db/holdings.json', {'accounts': after})
    wr('db/fills.jsonl', '')
    wr('acct/purpose.json', {'accounts': {'a1': {'kind': 'us', 'line': '시험', 'items': []}}})
    r = {'n': 1, 'id': 'a1-x', 'account': 'a1', 'logged': '2026-12-14T12:00:00+09:00', 'jid': 'a1/20261214-1200.json', 'market': 'US', 'buy_day': buy,
         'rows': [{'t': 'AAA', 'w': 50}, {'t': 'BBB', 'w': 50}], 'cause': {'kind': '첫 추천', 'line': ''}, 'prev': ''}
    r['sha'] = A.sha(r)
    wr('acct/log.jsonl', json.dumps(r, ensure_ascii=False) + '\n')
    wr('judgments/' + r['jid'], J({'AAA': 50, 'BBB': 50}))
    return A.build(L, B.HUB, now=END, bars=BR)['accounts']['a1']


x = world({'AAA': 5_000_000, 'BBB': 5_000_000})
q = x['perf']
ok('추천대로 사면 같이 가는 중', q['state'] == '같이 가는 중', (q['state'], q['rec'][-3:], q['mine'][-3:]))
want = 100 * 0.999 * (0.5 * BR['AAA'][q_d := max(d for d in days if d < '2026-12-29')]['c'] / BR['AAA'][buy]['c'] + 0.5 * BR['BBB'][q_d]['c'] / BR['BBB'][buy]['c'])
ok('추천의 수익률이 손으로 센 값과 같음', abs(q['rec'][-1] - want) < 0.01, (q['rec'][-1], want))
x = world({'AAA': 2_000_000})
q = x['perf']
ok('덜 사면 현금까지 넣어 셈', abs(q['mine'][-1] - 100 * (0.8 + 0.2 * BR['AAA'][q_d]['c'] / BR['AAA'][buy]['c'])) < 0.05, q['mine'][-1])
ok('종목별 몫의 합 = 추천과 실제의 차이', abs(sum(y['diff'] for y in q['by']) - (q['rec'][-1] - q['mine'][-1])) < 0.05, (q['by'], q['rec'][-1], q['mine'][-1]))
ok('기록이 짧으면 앞뒤를 말하지 않음', q['state'] == '기록 짧음' and q['ahead'] == '모름', (q['state'], q['n'], q['rec'], q['mine']))
ok('처음 그대로 두었다면(전액 현금)은 제자리', set(q['keep']) == {100.0}, q['keep'])
ok('지금 비중과의 차이', next(y for y in x['gap']['rows'] if y['t'] == 'BBB')['diff'] == -50.0)
ok('다르게 든 기간이 나옴', {(y['t'], y['side'], y['to']) for y in q['apart']} == {('AAA', '덜 담음', None), ('BBB', '덜 담음', None), (A.CASH, '더 담음', None)}, q['apart'])
ok('종가에 샀으면 산 값의 차이는 0', q['fill'] == {'day1': 0.0, 'after': 0.0}, q.get('fill'))
q2 = world({'AAA': 2_000_000}, 1.01)['perf']
ok('종가보다 1% 비싸게 산 것은 따로 적고 내 수익률은 그대로', abs(q2['fill']['day1'] + 1.0) < 0.03 and q2['mine'] == q['mine'], q2['fill'])
wr('acct/purpose.json', {'accounts': {a: {'kind': 'us', 'line': '시험', 'items': [{'k': 'years', 'label': '기간', 'v': '10년', 'asked': False}]} for a in ('a1', 'a2')}})
wr('acct/answers.jsonl', json.dumps({'id': 'x1', 'at': '2026-12-25T09:00+09:00', 'k': 'years', 'v': '20년', 'text': '20년', 'accounts': ['a1', 'a2']}, ensure_ascii=False))
ok('한 번의 답이 여러 계좌에 들어가고 한 번만 반영', A.take_answers(L) == 1 and A.take_answers(L) == 0 and all(x['items'][0]['v'] == '20년' and x['items'][0]['asked'] for x in B.load(A.pj(L, 'purpose.json'))['accounts'].values()))
v = A.build(L, B.HUB, now=END, bars={})
ok('시세가 없어도 화면 자료는 나옴', v['accounts']['a1']['gap']['rows'] == [] and v['accounts']['a1']['perf']['state'] == '시작 전')
wr('acct/log.jsonl', open(os.path.join(L, 'wealth/acct/log.jsonl')).read().replace('"w": 50', '"w": 40'))
v = A.build(L, B.HUB, now=END, bars=BR)
ok('기록이 고쳐지면 알리고 멈춤', v.get('broken') and v['accounts']['a1']['rec']['state'] == '준비 중')
import subprocess  # noqa: E402
G = tempfile.mkdtemp()
os.makedirs(G + '/wealth/acct')
g = lambda *a: subprocess.run(['git', '-C', G, '-c', 'user.name=t', '-c', 'user.email=t@t', *a], check=True, capture_output=True)   # noqa: E731
with open(G + '/wealth/acct/log.jsonl', 'w') as h:
    h.writelines(json.dumps(r) + '\n' for r in log)
g('init'), g('add', '-A'), g('commit', '-m', 'x')
ok('마지막 줄을 지우면 찾아냄', A.rewound(G, log[:2]) and not A.rewound(G, log) and not A.rewound(G, log + [{'sha': 'y'}]))
print(f'계좌별 추천 시험 {len(OKN)}개 통과')
