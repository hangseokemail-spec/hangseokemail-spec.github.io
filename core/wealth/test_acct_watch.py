#!/usr/bin/env python3
"""acct_watch.py 시험 — 가짜 장부·가짜 허브로 신호부터 추천 반영까지. python3 core/wealth/test_acct_watch.py"""
import copy, datetime as dt, glob, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import acct as A  # noqa: E402
import acct_watch as W  # noqa: E402
import wbase as B  # noqa: E402

N = []
SP = {f'X{i}' for i in range(500)} | {'AAA', 'BBB', 'CCC', 'DDD', 'EEE'}
W.PC.sp500_now = lambda: SP


def ok(name, cond, got=''):
    N.append(name)
    if not cond:
        raise SystemExit(f'실패: {name} {got}')


def at(d, h, m=0):
    return dt.datetime(2027, 1, d, h, m, tzinfo=B.KST)


def why(t):
    return {'ticker': t, 'why': {'w': 50, 'change': 'ㄱ', 'moat': 'ㄴ', 'now': 'ㄷ', 'size': 'ㄹ', 'sell': 'ㅁ', 'grade': dict.fromkeys(A.GRADES, '보통'), 'anti': [{'q': '반대', 'a': '답', 'ok': '답이 됨'}]}}


W5 = ['AAA', 'BBB', 'CCC', 'DDD']


def world(open_=True):
    L, H = tempfile.mkdtemp(), tempfile.mkdtemp()

    def wr(root, f, o):
        B.write(os.path.join(root, f), o)
    wr(H, 'core/wealth/acct_gate.json', {'open': open_})
    acc = {k: {'kind': 'us', 'line': '시험', 'items': [{'k': 'goal', 'label': '목표', 'v': '1', 'asked': True}]} for k in ('a1', 'a2')}
    wr(L, 'wealth/acct/purpose.json', {'accounts': acc})
    wr(L, 'wealth/db/accounts.json', {'accounts': [{'id': 'a1'}, {'id': 'a2'}]})
    wr(L, 'wealth/db/holdings.json', {'accounts': {k: {'holdings': [{'ticker': 'AAA', 'qty': 1, 'avg': 10, 'cur': 'USD'}], 'cash': {'KRW': 1000}} for k in acc}})
    wr(L, 'wealth/db/daily/2027-01-02.json', {'date': '2027-01-02', 'accounts': {}})
    r = {'n': 1, 'id': 'a1-x', 'account': 'a1', 'logged': at(4, 12).isoformat(), 'jid': 'a1/20270104-1200.json', 'market': 'US', 'buy_day': '2027-01-04', 'rows': [{'t': t, 'w': 20} for t in W5], 'cause': {'kind': '첫 추천', 'line': ''}, 'prev': ''}
    r['sha'] = A.sha(r)
    B.append_jsonl(os.path.join(L, 'wealth/acct/log.jsonl'), r)
    wr(L, 'wealth/judgments/a1/20270104-1200.json', {'target': [{'ticker': t, 'pct': 20} for t in W5], 'stocks': [why(t) for t in W5]})
    return L, H


def ctx(L, now, fall=None):
    days = [d.isoformat() for d in (dt.date(2026, 1, 2) + dt.timedelta(days=i) for i in range(400)) if A.is_open(d.isoformat(), 'US') and A.close_at(d.isoformat(), 'US') <= now]
    bar = lambda c: {'c': c, 'a': c, 'o': c, 'lo': c, 'hi': c}   # noqa: E731
    br = {t: {d: bar(100.0) for d in days} for t in W5 + ['EEE', 'SPY', 'KRW=X']}
    br['^GSPC'] = {d: bar(5000 + i * 1.0) for i, d in enumerate(days)}
    if fall:
        br[fall][days[-1]] = bar(80.0)
    return A.context(L, B.HUB, [r for r in A.lines(L, 'log.jsonl') if 'rows' in r], now, bars=br)


def facts(now, *f):
    return {'feeds': {k: {'ok': True, 'at': now.isoformat(), 'why': ''} for k in ('calendar', 'radar', 'press', 'macro', 'fed', 'close')}, 'facts': list(f)}


def earn(t, day, seen, **v):
    return {'id': f'earn:{t}:2026Q4', 'kind': 'earn', 'on': t, 'day': day, 'state': '발표됨', 'v': v, 'in_at': seen.isoformat(), 'known_at': seen.isoformat()}


def scan(L, H, now, f=(), board=None, fall=None):
    return W.scan(L, H, now, ctx=ctx(L, now, fall), facts=facts(now, *f), board=board or {}, inside=SP)


T0 = at(12, 9)          # 화요일
E1 = earn('AAA', '2027-01-11', at(12, 8), revenue=100.0, rev_yoy=10.0)

L, H = world(open_=False)
ok('문이 닫혀 있으면 회의를 열지 않음', scan(L, H, T0, [E1]) is None and not A.meetings(L))
ok('닫혀 있어도 찾은 신호는 적어 둠', len(B.load(W.p(L, 'status.json'))['waiting']) == 1)

L, H = world()
ok('담지 않은 종목의 실적에는 열지 않음', scan(L, H, T0, [earn('EEE', '2027-01-11', at(12, 8), revenue=1.0)]) is None)
ok('추천을 기록하기 전에 나온 실적에는 열지 않음', scan(L, H, T0, [earn('AAA', '2027-01-03', at(4, 9), revenue=1.0)]) is None)
ok('매크로 발표는 평일에 열지 않음', scan(L, H, T0, [{'id': 'macro:cpi:2026-12', 'kind': 'macro', 'on': 'CPI', 'ref': '2026-12', 'day': '2027-01-11', 'state': '발표됨', 'v': {'yoy': 3.0}, 'in_at': at(12, 8).isoformat()}]) is None)
key = scan(L, H, T0, [E1])
ok('담긴 종목의 실적이 나오면 바로 열림', key and A.meetings(L)[0]['accounts'] == ['a1'])
ok('같은 실적으로 두 번 열지 않음', scan(L, H, at(12, 10), [E1]) is None and len(A.meetings(L)) == 1)
q = [B.load(f) for f in glob.glob(L + '/wealth/council-req/*.json')]
ok('아스트라와 네온에게 물음', sorted(x['to'] for x in q) == ['gemini', 'gpt'])

ask = lambda: A.meetings(L)[0]   # noqa: E731


def say(who, sha, rows, rid=None):
    m = ask()
    rid = rid or m['ids'][who]
    B.write(f'{L}/wealth/council-out/{rid}.{who}.json', {'id': rid, 'result': json.dumps({'sha': sha, 'accounts': rows})})


ok('답이 없으면 기다림', W.tick(L, H, at(12, 11)) == ['의견'])
say('gpt', '옛 자료', [{'account': 'a1', 'result': '그대로'}])
ok('다른 자료를 보고 한 답은 받지 않음', W.tick(L, H, at(12, 12, 30)) == ['의견'])
first = ask()['ids']['gpt']
W.tick(L, H, at(12, 13, 30))
ok('네 시간 답이 없으면 새 번호로 다시 물음', ask()['ids']['gpt'] != first)
say('gpt', ask()['sha'], [{'account': 'a1', 'result': '바꿈', 'p_not_hold': {'AAA': 70}}], rid=first)
ok('늦게 온 첫 답도 같은 자료면 받음', W.tick(L, H, at(12, 14)) == ['초안'])
inbox = lambda: sorted(glob.glob(H + '/core/b/inbox/*.md'))   # noqa: E731
txt = ''.join(open(f).read() for f in inbox())
ok('공개 일감에 종목·계좌가 없음', len(inbox()) == 1 and not any(x in txt for x in W5 + ['a1', 'EEE']), txt)

new = [('BBB', 20), ('CCC', 20), ('DDD', 20), ('EEE', 20)]


def dec(rows=new, result='바꿈', **k):
    return {'sha': ask()['sha'], 'by': 'fable', 'accounts': [{'account': 'a1', 'result': result, 'cause': {'kind': '실적', 'line': '매출 전망을 낮춤', 'num': '10%', 'src': '', 'ids': []}, 'means': '뜻', 'why': '이유', 'cash_why': '시험',
            'target': [{'ticker': t, 'pct': w} for t, w in rows], 'stocks': [why(t) for t, _ in rows], 'split': [], 'fit': {'ok': '모름', 'line': 'ㅎ'}, 'confidence': 60, **k}]}


mp = lambda n: W.p(L, 'meet', key, n)   # noqa: E731
B.write(mp('draft.json'), {**dec(), 'by': 'opus'})
ok('Fable이 쓰지 않은 초안은 멈춤', W.tick(L, H, at(12, 15)) == ['멈춤'] and B.load(mp('errors.json'))['errors'] == ['Fable이 정한 것이 아님'], B.load(mp('errors.json')))
B.write(mp('draft.json'), dec())
ok('산 지 스무 거래일 안에 뒤집는 초안도 미리 걸림', W.tick(L, H, at(12, 15, 5)) == ['멈춤'] and any('뒤집으면서' in x for x in B.load(mp('errors.json'))['errors']))
n0 = len(inbox())
W.tick(L, H, at(12, 15, 6))
ok('같은 초안으로 두 번 부탁하지 않음', len(inbox()) == n0)
SPLIT = [{'who': '아스트라', 'on': 'AAA를 파는 것', 'ours': '전부 판다', 'say': '한 분기 더 본다', 'why': '재고가 줄면 다음 분기에 돌아설 수 있다고 봤습니다.', 'not_taken': '회사가 스스로 한 해 전망을 낮춰 기다릴 이유가 사라졌습니다.'}]
dec0 = dec
dec = lambda *a, **k: dec0(*a, **{'split': SPLIT, 'wrong_before': {'AAA': '회사가 낮추지 않겠다던 한 해 매출 전망을 스스로 낮춤'}, **k})   # noqa: E731
B.write(mp('draft.json'), dec())
ok('바꾸는 초안은 아스트라의 검토를 받음', W.tick(L, H, at(12, 15, 10)) == ['검토'] and ask()['ids']['gpt'].endswith('review1'), B.load(mp('errors.json')))
say('gpt', ask()['review_sha'], [{'account': 'a1', 'ok': '반대', 'against': '너무 이르다', 'why': '숫자'}])
ok('반대하면 Fable이 다시 정함', W.tick(L, H, at(12, 15, 20)) == ['결정'])
B.write(mp('decision.json'), dec(split=[]))
ok('반대를 받아들이지 않고 적지도 않으면 멈춤', W.tick(L, H, at(12, 15, 30)) == ['멈춤'])
B.write(mp('decision.json'), dec([('BBB', 20), ('CCC', 20), ('DDD', 20)]))
ok('검토받지 않은 비중으로 바꾸면 다시 검토', W.tick(L, H, at(12, 15, 40)) == ['검토'] and ask()['round'] == 2)
say('gpt', ask()['review_sha'], [{'account': 'a1', 'ok': '찬성', 'against': '걱정', 'why': '숫자'}])
ok('찬성하면 반영으로', W.tick(L, H, at(12, 15, 50)) == ['반영'], ask())
sk = B.load(mp('new_a1.json'))
ok('사는 날은 코드가 정함(여섯 시간 뒤 끝나는 첫 장)', sk['buy_day'] == '2027-01-12', sk['buy_day'])
ok('아직 추천은 바뀌지 않음', len(A.lines(L, 'log.jsonl')) == 1)
bad = copy.deepcopy(sk)
bad['target'][0]['pct'] = 10
B.write(f'{L}/wealth/judgments/a1/20270112-1600.json', bad)
W.tick(L, H, at(12, 16))
ok('결정과 다른 판단 파일은 막힘', len(A.lines(L, 'log.jsonl')) == 1 and any('다름' in x for x in B.load(W.p(L, 'held.json'))['a1']['why']), B.load(W.p(L, 'held.json')))
B.write(f'{L}/wealth/judgments/a1/20270112-1600.json', {**sk, 'headline': '팔고 옮깁니다'})
W.tick(L, H, at(12, 16, 10))
log = A.lines(L, 'log.jsonl')
ok('결정대로면 추천이 바뀌고 회의가 끝남', len(log) == 2 and log[1]['rows'][0]['t'] == 'BBB' and not A.meetings(L) and not B.load(W.p(L, 'held.json')), B.load(W.p(L, 'held.json')))
v = A.build(L, B.HUB, now=at(12, 16, 20), bars=ctx(L, at(12, 16, 20))['bars'])['accounts']['a1']
ok('화면에 바뀐 이유가 나옴', v['changes'][0]['result'] == '바꿈' and v['changes'][0]['cause']['line'] == '매출 전망을 낮춤' and v['rec']['state'] == '추천')

E2 = earn('BBB', '2027-01-12', at(13, 8), revenue=100.0)
ok('다른 종목의 실적', scan(L, H, at(13, 9), [E2]))
key = ask()['key']
say('gpt', ask()['sha'], [{'account': 'a1', 'result': '그대로'}])
v = A.build(L, B.HUB, now=at(13, 9, 10), bars=ctx(L, at(13, 9, 10))['bars'])['accounts']['a1']
ok('회의 중에는 그 종목이 다시 보는 중', v['rec']['state'] == '다시 보는 중' and next(x for x in v['rec']['rows'] if x['t'] == 'BBB')['hit'] and v['changes'][0]['result'] == '보는 중')
W.tick(L, H, at(13, 13))
B.write(mp('draft.json'), dec(result='그대로'))
W.tick(L, H, at(13, 14))
ok('그대로 두기로 하면 기록만 남고 끝남', not A.meetings(L) and len(A.lines(L, 'log.jsonl')) == 2 and A.lines(L, 'decisions.jsonl')[0]['kind'] == '실적')
fixed = earn('BBB', '2027-01-12', at(13, 8), revenue=90.0)
ok('고쳐진 실적은 새 신호', scan(L, H, at(14, 9), [fixed]) and '고쳐짐' in ask()['signals'][0]['line'])

L, H = world()
ok('하루 20% 떨어지면 사실을 확인하는 회의', scan(L, H, T0, fall='CCC') and ask()['signals'][0]['t'] == 'CCC')
L, H = world()
key = scan(L, H, at(16, 8, 30), [{'id': 'macro:cpi:2026-12', 'kind': 'macro', 'on': 'CPI', 'ref': '2026-12', 'day': '2027-01-13', 'state': '발표됨', 'v': {'yoy': 3.0}, 'in_at': at(14, 8).isoformat()}])
ok('토요일에는 모든 계좌와 모인 매크로를 함께 봄', key == '2027-W02' and ask()['accounts'] == ['a1', 'a2'] and ask()['signals'][0]['kind'] == '매크로')
ok('토요일 회의는 한 번만', scan(L, H, at(16, 12)) is None)
L, H = world()
f = facts(T0)
f['feeds']['radar'] = {'ok': False, 'at': None, 'why': '시험'}
W.scan(L, H, T0, ctx=ctx(L, T0), facts=f, board={}, inside=SP)
v = A.build(L, B.HUB, now=T0, bars=ctx(L, T0)['bars'])['accounts']['a1']
ok('실적 원천을 못 읽으면 모름으로 보임', all(x['state'] == '모름' for x in v['watch'] if x['kind'] == '실적'))
B.append_jsonl(W.p(L, 'log.jsonl'), {'n': 2, 'x': 1})
ok('기록이 깨지면 회의를 열지 않고 고장 편지', scan(L, H, T0, [E1]) is None and glob.glob(H + '/core/signal/hq/inbox/*기록어긋남*'))
print(f'신호와 회의 시험 {len(N)}개 통과')
