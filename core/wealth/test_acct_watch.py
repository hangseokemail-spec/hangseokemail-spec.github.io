#!/usr/bin/env python3
"""acct_watch.py 시험 — 가짜 장부·가짜 허브로 신호부터 추천 반영까지. python3 core/wealth/test_acct_watch.py"""
import copy, datetime as dt, glob, json, os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import acct as A  # noqa: E402
import acct_watch as W  # noqa: E402
import wbase as B  # noqa: E402

N = []
SP = {f'X{i}' for i in range(500)} | {'AAA', 'BBB', 'CCC', 'DDD', 'EEE', 'FFF', 'GGG'}
W.F.universe = lambda hub: SP      # 공용 사실 파일이 다루는 회사
W.A.SPX_MIN = 0
W.PC.sp500_now = lambda: SP


def ok(name, cond, got=''):
    N.append(name)
    if not cond:
        raise SystemExit(f'실패: {name} {got}')


def at(d, h, m=0):
    return dt.datetime(2027, 1, d, h, m, tzinfo=B.KST)


def why(t):
    return {'ticker': t, 'why': {'w': 50, 'change': 'ㄱ', 'moat': 'ㄴ', 'now': 'ㄷ', 'size': 'ㄹ', 'sell': 'ㅁ', 'grade': dict.fromkeys(A.GRADES, '보통'), 'anti': [{'q': '반대', 'a': '답', 'ok': '답이 됨'}]}}


W5 = ['AAA', 'BBB', 'CCC', 'DDD', 'EEE']
FIT = '이 계좌의 목적에 맞는 이유 한 줄입니다'


REV = {'verdict': '총평 한 문장', 'body': '두세 문장으로', 'good': [], 'weak': [{'t': '아쉬움'}], 'caution': [{'t': '주의'}], 'check': [], 'do': []}


A.PLEDGE_H = 24 * 400      # 약정을 잰 때는 test_acct·test_pledges에서 봄
PLEDGED = {'v': 2, 'at': at(1, 0).isoformat(), 'rows': [], 'bad': []}


def world(open_=True):
    L, H = tempfile.mkdtemp(), tempfile.mkdtemp()

    def wr(root, f, o):
        B.write(os.path.join(root, f), o)
    wr(H, 'core/wealth/acct_gate.json', {'open': open_, 'paused': False})
    acc = {k: {'kind': 'us', 'line': '시험', 'items': [{'k': k, 'label': k, 'v': '1', 'asked': True} for k in ('goal', 'years', 'fall', 'products')]} for k in ('a1', 'a2')}
    wr(L, 'wealth/acct/purpose.json', {'accounts': acc})
    wr(L, 'wealth/turn/pledge_state.json', PLEDGED)
    wr(L, 'wealth/db/accounts.json', {'accounts': [{'id': 'a1'}, {'id': 'a2'}]})
    wr(L, 'wealth/db/holdings.json', {'accounts': {k: {'holdings': [{'ticker': 'AAA', 'qty': 1, 'avg': 10, 'cur': 'USD'}], 'cash': {'KRW': 1000}} for k in acc}})
    wr(L, 'wealth/db/daily/2027-01-02.json', {'date': '2027-01-02', 'accounts': {}})
    j = {'at': at(4, 12).isoformat(), 'judge': 'Claude Fable', 'council': [{'seat': '아스트라', 'model': '아스트라', 'verdict': '찬성', 'answered': at(4, 11).isoformat()}, {'seat': '네온', 'model': '네온', 'verdict': '찬성', 'answered': at(4, 11).isoformat()}], 'target': [{'ticker': t, 'pct': 20, 'fit': FIT} for t in W5], 'stocks': [why(t) for t in W5]}
    r = {'n': 1, 'jsha': A.digest(j), 'id': 'a1-x', 'account': 'a1', 'logged': at(4, 12).isoformat(), 'jid': 'a1/20270104-1200.json', 'market': 'US', 'buy_day': '2027-01-04', 'rows': [{'t': t, 'w': 20} for t in W5], 'cause': {'kind': '첫 추천', 'line': ''}, 'prev': ''}
    r['sha'] = A.sha(r)
    B.append_jsonl(os.path.join(L, 'wealth/acct/log.jsonl'), r)
    wr(L, 'wealth/judgments/a1/20270104-1200.json', j)
    wr(L, 'wealth/acct/judged/a1-x.json', j)
    return L, H


def ctx(L, now, fall=None):
    days = [d.isoformat() for d in (dt.date(2026, 1, 2) + dt.timedelta(days=i) for i in range(400)) if A.is_open(d.isoformat(), 'US') and A.close_at(d.isoformat(), 'US') <= now]
    bar = lambda c: {'c': c, 'a': c, 'o': c, 'lo': c, 'hi': c}   # noqa: E731
    br = {t: {d: bar(100.0) for d in days} for t in W5 + ['FFF', 'SPY', 'KRW=X']}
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
ok('닫혀 있어도 찾은 신호는 줄에 섬', B.load(W.p(L, 'status.json'))['waiting'] == 1)

L, H = world()
ok('담지 않은 종목의 실적에는 열지 않음', scan(L, H, T0, [earn('FFF', '2027-01-11', at(12, 8), revenue=1.0)]) is None)
ok('추천을 기록하기 전에 나온 실적에는 열지 않음', scan(L, H, T0, [earn('AAA', '2027-01-03', at(4, 9), revenue=1.0)]) is None)
ok('매크로 발표는 평일에 열지 않음', scan(L, H, T0, [{'id': 'macro:cpi:2026-12', 'kind': 'macro', 'on': 'CPI', 'ref': '2026-12', 'day': '2027-01-11', 'state': '발표됨', 'v': {'yoy': 3.0}, 'in_at': at(12, 8).isoformat()}]) is None)
key = scan(L, H, T0, [E1])
ok('담긴 종목의 실적이 나오면 바로 열림', key and A.meetings(L)[0]['accounts'] == ['a1'])
ok('같은 실적으로 두 번 열지 않음', scan(L, H, at(12, 10), [E1]) is None and len(A.meetings(L)) == 1)
q = [B.load(f) for f in glob.glob(L + '/wealth/council-req/*.json')]
ok('아스트라와 네온에게 물음', sorted(x['to'] for x in q) == ['gemini', 'gpt'])

Ls, Hs = world()
sc_ = {'made': at(12, 8).isoformat(), 'src': {'finviz': {'ok': True}, 'fund': {'ok': False}}, 'profiles': {'core': {'name': '시험', 'accounts': ['a1'], 'names': [{'t': f'X{i}', 's': 90 - i, 'steady': 1.0} for i in range(20)]}}, 'rows': {f'X{i}': {'ko': '회사', 'axes': {'moat': 1}, 'words': None} for i in range(20)}, 'held': {'core': {'AAA': {'rank': 8}}}, 'words': {'names': [{'t': 'YYY', 'rooms_3d': 4.0}]}, 'said': {t_: {'cards': [], 'texts': [['2027-01-12', 'tg/방', '글']]} for t_ in ('YYY', 'AAA', 'X1', 'X19')}, 'apps': {'names': [{'t': 'X3', 'said': [{'app': 'ta', 'say': '사도 됨'}]}]}}
B.write(W.p(Ls, 'scout.json'), sc_)
scan(Ls, Hs, T0, [E1])
d_ = B.load(W.p(Ls, 'meet', A.meetings(Ls)[0]['key'], 'dossier.json'))
ok('회의 자료에 그 계좌의 후보 명단이 저절로 붙음', [x['t'] for x in d_['scout']['accounts']['a1']['names']] == [f'X{i}' for i in range(W.SCOUT_N)] and d_['scout']['accounts']['a1']['held']['AAA']['rank'] == 8 and d_['scout']['apps'] == [['X3', [['ta', '사도 됨']]]] and any('fund' in x for x in d_['bad']), d_['scout'])
ok('글에서 갑자기 많이 나온 회사는 숫자 순위에 없어도 글과 함께 붙음', d_['scout']['words'][0]['t'] == 'YYY' and sorted(d_['scout']['said']) == ['AAA', 'X1', 'YYY'], d_['scout'])
sc_['future'] = {'names': [{'t': 'FFF', 'grows': False, 'seats': [{'piece': '로봇', 'share': None, 'against': '반대'}]}]}
sc_['rows']['FFF'] = {'ko': '앞날', 'fund': '사지 마세요', 'er': 5.0, 'pb': '사지 마세요'}
B.write(W.p(Ls, 'scout.json'), sc_)
f_ = W.scouted(Ls, ['a1'], T0)[0]['future']
ok('판을 바꿀 변화의 회사는 순위에 없어도 저울·석스 콜의 답과 함께 붙음', [(x['t'], x['er'], x['pb'], x['seats'][0]['against']) for x in f_] == [('FFF', 5.0, '사지 마세요', '반대')], f_)
sc_['etf'] = {'name': '은퇴', 'note': '참고', 'names': [{'t': '379810'}], 'mix': [{'t': '0104H0'}], 'held': {'381180': None}}
sc_['memory'] = {'note': '근거로 세지 않음', 'on': {'379810': ['지난 일'], 'AAA': ['지난 일'], 'ZZZ': ['남의 일']}}
Lk = world()[0]
B.write(W.p(Lk, 'scout.json'), sc_)
k5, l5 = W.scouted(Lk, ['a5'], T0)
k9, _ = W.scouted(Lk, ['a9', 'a1'], T0)
ok('연금 계좌에는 국내 ETF 명단이 붙고, 섞은 상품은 IRP에만', k5['accounts']['a5']['names'] == [{'t': '379810'}] and 'mix' not in k5['accounts']['a5'] and k9['accounts']['a9']['mix'] and not k5['words'] and not k5['future'] and l5 == [], (k5, l5))
ok('장기기억은 이름이 오른 것만, 근거로 세지 말라는 말과 함께', k5['memory'] == {'note': '근거로 세지 않음', 'on': {'379810': ['지난 일']}} and sorted(k9['memory']['on']) == ['379810', 'AAA'], k9['memory'])
sc_['etf'], sc_['src']['kr_etf'] = None, {'ok': False}
B.write(W.p(Lk, 'scout.json'), sc_)
ok('국내 ETF 명단을 못 만들었으면 그 계좌의 자료에 못 읽었다고 적고 미국 계좌에는 적지 않음', any('kr_etf' in x for x in W.scouted(Lk, ['a5'], T0)[1]) and not any('kr_etf' in x for x in W.scouted(Lk, ['a1'], T0)[1]))
ok('명단이 없는 계좌에는 붙이지 않고 없다고도 하지 않음', W.scouted(Ls, ['a2'], T0) == (None, []))
ok('낡았거나 깨진 명단은 붙이지 않고 못 읽었다고 적음', all(x is None and y for x, y in (W.scouted(Ls, ['a1'], at(15, 8)), W.scouted(L, ['a1'], T0))))

Lw, Hw = world()
pw_ = B.load(W.p(Lw, 'purpose.json'))
pw_['accounts']['a1']['watch'] = '지켜보기만 합니다'
pw_['accounts']['a2']['watch'] = '새로 넣을 돈이 없어 지켜봅니다'
B.write(W.p(Lw, 'purpose.json'), pw_)
B.write(Lw + '/wealth/judgments/a2/20270112-0900.json', {'target': [{'ticker': 'AAA', 'pct': 100}]})
A.sync(Lw, Hw, T0)
r_ = A.build(Lw, B.HUB, now=T0, bars=ctx(Lw, T0)['bars'])['accounts']['a2']['rec']
ok('지켜보기만 하는 계좌는 회의도 추천도 없고 이유가 보임', scan(Lw, Hw, T0, [E1]) is None and 'a2' not in (B.load(W.p(Lw, 'held.json')) or {}) and r_['stop'] and r_['watch'] is True and r_['stop_why'] == '새로 넣을 돈이 없어 지켜봅니다', r_)

Ld, Hd = world()
hd_ = B.load(Ld + '/wealth/db/holdings.json')
B.write(Ld + '/wealth/db/holdings.json', {'accounts': {**hd_['accounts'], 'a1': {'holdings': [{'ticker': 'AAA'}], 'cash': {}}}})
ok('보유를 못 읽은 계좌는 회의를 열지 않고 소식을 줄에 둠', scan(Ld, Hd, T0, [E1]) is None and not A.meetings(Ld) and '읽지 못한 계좌 1개' in str(B.load(W.p(Ld, 'status.json'))['bad']) and B.load(W.p(Ld, 'queue.json'))['items']['a1|earn:AAA:2026Q4']['state'] == '대기')
B.write(Ld + '/wealth/db/holdings.json', hd_)
ok('보유를 다시 읽으면 바로 열림', scan(Ld, Hd, at(12, 9, 30), [E1]) and A.meetings(Ld)[0]['own']['a1'] == {'AAA': 1.0})

L0, H0 = world()
own = lambda **v: B.write(L0 + '/wealth/db/holdings.json', {'accounts': {'a1': {'holdings': [{'ticker': t, 'qty': n, 'avg': 10, 'cur': 'USD'} for t, n in v.items()], 'cash': {'KRW': 0}}}})   # noqa: E731
own(**dict.fromkeys(W5, 1))
scan(L0, H0, T0)
own(**dict.fromkeys(W5, 1), FFF=1)
ok('추천과 다르게 산 것을 찾아도 이어서 고치시는 동안은 기다림', scan(L0, H0, at(12, 9, 5)) is None and scan(L0, H0, at(12, 9, 20)) is None and B.load(W.p(L0, 'queue.json'))['items']['a1|hold']['state'] == '대기')
ok('스무 분 뒤 회의가 열리고 이유가 적힘', scan(L0, H0, at(12, 9, 26)) and '사고파셨습니다' in str(A.meetings(L0)[0]) and '보유 변화' in str(A.meetings(L0)[0]))
L1, H1 = world(open_=False)
B.write(L1 + '/wealth/db/holdings.json', {'accounts': {'a1': {'holdings': [], 'cash': {'KRW': 0}}}})
scan(L1, H1, T0)
B.write(L1 + '/wealth/db/holdings.json', {'accounts': {'a1': {'holdings': [{'ticker': 'FFF', 'qty': 1, 'avg': 10, 'cur': 'USD'}], 'cash': {'KRW': 0}}}})
scan(L1, H1, at(12, 9, 5))
ok('회의 문이 닫혀 있으면 새 신호가 줄에 서지 않아 매수 안내도 그대로', not any('hold' in k or '|seen:' in k and not k.endswith('|seen:spx') for k in B.load(W.p(L1, 'queue.json'))['items']))
L1, H1 = world()
own1 = lambda **v: B.write(L1 + '/wealth/db/holdings.json', {'accounts': {'a1': {'holdings': [{'ticker': t, 'qty': n, 'avg': 10, 'cur': 'USD'} for t, n in v.items()], 'cash': {'KRW': 0}}}})   # noqa: E731
own1(**dict.fromkeys(W5, 1))
scan(L1, H1, T0)
own1(**dict.fromkeys(W5, 1), FFF=1)
ok('보유를 고치시는 동안에도 실적 회의는 바로 열림', scan(L1, H1, at(12, 9, 5), [E1]) and '실적' in str(A.meetings(L1)[0]['signals']))
L1, H1 = world()
B.write(L1 + '/wealth/db/holdings.json', {'accounts': {}})
scan(L1, H1, T0)
ok('장부에서 계좌가 사라지면 다 판 것으로 보지 않고 알림', any('보유 장부' in x for x in B.load(W.p(L1, 'status.json'))['bad']) and 'a1|hold' not in B.load(W.p(L1, 'queue.json'))['items'])
d0 = W.dossier(L0, H0, ['a1'], {'a1': []}, T0, ctx(L0, T0), ['확인되지 않은 것'])
ok('확인되지 않은 자료가 회의 자료 맨 위에 옴', list(d0)[0] == 'bad' and '확인되지 않은 것' in d0['bad'] and any('news.json' in x for x in d0['bad']))
B.write(L0 + '/share/news.json', {'made': T0.isoformat(), 'stories': [{'id': 'n1', 'on': ['AAA'], 'line': '큰 고객이 떠남', 'sure': '소문', 'big': '토요일'}, {'id': 'n2', 'on': ['ZZZ'], 'line': '남의 소식'}]})
ok('그 계좌 종목의 소식만 회의 자료에 넣음', [x['line'] for x in W.dossier(L0, H0, ['a1'], {'a1': []}, T0, ctx(L0, T0), [])['news']] == ['큰 고객이 떠남'])
ok('큰 뷰와 밀려날 조짐 표를 못 읽으면 알림', sum('읽지 못함' in x and ('방향 축' in x or '밀려날' in x) for x in d0['bad']) == 2 and d0['view'] is None and d0['fade'] == {}, d0['bad'])
B.write(L0 + '/wealth/bigview/view.json', {'state': '초안', 'axes': [{'id': 'work'}]})
B.write(L0 + '/wealth/acct/fade.json', {'rows': {'AAA': {'ask': '대신할 수 있나'}, 'ZZZ': {'ask': '남의 회사'}}})
d1 = W.dossier(L0, H0, ['a1'], {'a1': []}, T0, ctx(L0, T0), [])
ok('큰 뷰와 담긴 회사의 조짐만 회의 자료에 실림', d1['view']['state'] == '초안' and list(d1['fade']) == ['AAA'] and not any('방향 축' in x or '밀려날' in x for x in d1['bad']), d1['fade'])

ask = lambda: A.meetings(L)[0]   # noqa: E731


def say(who, sha, rows, rid=None):
    m = ask()
    rid = rid or m['ids'][who]
    B.write(f'{L}/wealth/council-out/{rid}.{who}.json', {'id': rid, 'result': json.dumps({'sha': sha, 'accounts': rows})})


LONG = '1 | 어떤 회사 | 이익 전망이 올라가고 있습니다 | 전망이 내려가면 틀림 | https://x.y'


def mine(rows, by='Claude Fable 5.2', mail=True, **k):
    """Fable이 먼저 적은 의견과 뮤즈·피클의 메일 답."""
    m = ask()
    B.write(W.p(L, 'meet', m['key'], 'seat_fable.json'), {'who': 'fable', 'by': by, 'at': m['at'], 'sha': m['sha'], 'accounts': rows, **k})
    for w in W.O.MAIL if mail else ():
        B.write(W.p(L, 'meet', m['key'], f'in_{w}.json'), {'who': w, 'id': m['out'][w], 'at': m['at'], 'raw': LONG})


STAY = [{'account': 'a1', 'result': '그대로', 'why': '아직 이유가 살아 있음'}]
ok('답이 없으면 기다림', W.tick(L, H, at(12, 11)) == ['의견'])
say('gpt', '옛 자료', [{'account': 'a1', 'result': '그대로', 'why': '이유 한 줄'}])
ok('다른 자료를 보고 한 답은 받지 않음', W.tick(L, H, at(12, 12, 30)) == ['의견'])
first = ask()['ids']['gpt']
W.tick(L, H, at(12, 13, 30))
ok('네 시간 답이 없으면 새 번호로 다시 물음', ask()['ids']['gpt'] != first)
for bad, rows in {'다른 계좌': [{'account': 'a2', 'result': '바꿈', 'why': '이유 한 줄'}], '겹친 계좌': [{'account': 'a1', 'result': '바꿈', 'why': '이유 한 줄'}] * 2, '남의 계좌를 더함': [{'account': a, 'result': '바꿈', 'why': '이유 한 줄'} for a in ('a1', 'a3')], '정해지지 않은 말': [{'account': 'a1', 'result': '글쎄', 'why': '이유 한 줄'}]}.items():
    say('gpt', ask()['sha'], rows, rid=first)
    ok(f'아스트라의 답이 물은 것과 다르면 받지 않음: {bad}', W.tick(L, H, at(12, 13, 40)) == ['의견'])
say('gpt', ask()['sha'], [{'account': 'a1', 'result': '바꿈', 'why': '이유', 'target': [{'ticker': 'BBB', 'pct': 20}], 'p_not_hold': {'AAA': 70}}], rid=first)
ok('네온이 답하지 않으면 초안으로 가지 않음', W.tick(L, H, at(12, 18)) == ['의견'])
neon = [{'account': 'a1', 'result': '그대로', 'why': '더 지켜봄'}]
B.write(f"{L}/wealth/council-out/{ask()['ids']['gemini']}.sub.json", {'result': json.dumps({'sha': ask()['sha'], 'accounts': neon})})
ok('누가 대신했는지 모르는 답은 받지 않음', W.tick(L, H, at(12, 14)) == ['의견'])
QUOTA = {'reason': 'Individual quota reached. Resets in 68h', 'result': json.dumps({'sha': ask()['sha'], 'accounts': neon})}
for name, x in {'아스트라가 네온 자리까지': {**QUOTA, 'model': '아스트라'}, '모르는 이름': {**QUOTA, 'model': '아무개'}, '못 부른 이유가 없음': {**QUOTA, 'model': '뮤즈', 'reason': ''}, '이름을 흉내 냄': {**QUOTA, 'model': 'gemini-fake'}, '한도와 상관없는 이유': {**QUOTA, 'model': '뮤즈', 'reason': '그냥 다른 곳에 물었음'}}.items():
    B.write(f"{L}/wealth/council-out/{ask()['ids']['gemini']}.sub.json", x)
    ok(f'네온을 대신한 답을 받지 않음: {name}', W.tick(L, H, at(12, 14)) == ['의견'])
B.write(f"{L}/wealth/council-out/{ask()['ids']['gemini']}.sub.json", {**QUOTA, 'model': '제미나이 채팅'})
ok('Fable이 먼저 의견을 적지 않으면 초안으로 가지 않음', W.tick(L, H, at(12, 14)) == ['의견'])
mine(STAY, by='Claude Opus 5.6', mail=False)
ok('Fable이 아닌 의견은 돌려보냄', W.tick(L, H, at(12, 14)) == ['멈춤'] and ask()['step'] == '의견')
mine(STAY, sha='옛 자료', mail=False)
ok('다른 자료를 보고 쓴 의견도 돌려보냄', W.tick(L, H, at(12, 14)) == ['멈춤'])
mine(STAY, mail=False)
B.write(W.p(L, 'meet', key, 'in_muse.json'), {'who': 'muse', 'id': ask()['out']['muse'], 'at': at(12, 11).isoformat(), 'raw': LONG})
t9 = W.ts(ask()['at'])
with tempfile.TemporaryDirectory() as h_:
    W.O.ask(h_, h_, 'k1', 'meet/k1', {'muse': 'k1-muse', 'pickle': 'k1-pickle'}, None, at(12, 11), ['a5'])
    b_ = ''.join(open(os.path.join(r_, f_), encoding='utf-8').read() for r_, _, fs_ in os.walk(h_) for f_ in fs_ if f_.endswith('.md'))
ok('메일은 차례를 잡은 실행기만 보내고 보낸 기록을 남김', all(x_ in b_ for x_ in ('claim.py take <일감 번호>', '끝 코드가 0일 때만', '`meet/k1/sent_<자리>.json`의 id가', '`ask_*.json`과 `sent_*.json` 말고')) and '{rel}' not in b_)
ok('다른 AI의 답은 세 시간까지만 기다림', W.O.wait(W.O.heard(L, H, f'wealth/acct/meet/{key}', ask()['out'], t9), t9, t9 + dt.timedelta(hours=2.9)) and not W.O.wait(W.O.heard(L, H, f'wealth/acct/meet/{key}', ask()['out'], t9), t9, t9 + dt.timedelta(hours=3)))
ok('늦게 온 첫 답도 같은 자료면 받고, 네온을 대신한 답은 이름을 남김', W.tick(L, H, at(12, 14)) == ['초안'] and B.load(W.p(L, 'meet', key, 'seat_neon.json'))['instead'] == '제미나이 채팅')
ok('Fable의 처음 의견을 굳히고, 안 온 의견은 답 없음으로 적음', B.load(W.p(L, 'meet', key, 'first_fable.json'))['accounts'] == STAY and {w: x['state'] for w, x in B.load(W.p(L, 'meet', key, 'outside.json')).items()} == {'muse': '답함', 'pickle': '답 없음', 'grok': '답 없음'})
inbox = lambda: sorted(glob.glob(H + '/core/b/inbox/*.md'))   # noqa: E731
txt = ''.join(open(f).read() for f in inbox())
ok('공개 일감에 종목·계좌가 없음', len([y for y in inbox() if '번째' not in open(y).read()]) == 5 and txt.count('페이블 의견 2번째') == 1 and len(inbox()) <= 7 and all('- 바로 B: 예' in open(f).read() for f in inbox()) and not any(x in __import__('re').sub(r'"sha": "[0-9a-f]+"', '', txt) for x in W5 + ['a1', 'FFF']), txt)  # sha는 아무 글자나 나와 a1이 우연히 든다(12/30)

new = [('BBB', 20), ('CCC', 20), ('DDD', 20), ('EEE', 20), ('FFF', 20)]


PITCH = {'need': '이 계좌의 목표에 닿으려면 이익이 빨리 느는 회사가 필요합니다', 'points': ['매출이 한 해 30% 늘었습니다', '빚보다 현금이 많아 버틸 힘이 있습니다'], 'cost': '한 해에 30% 넘게 빠질 수 있습니다'}


NEON_NO = {'who': '네온(제미나이 채팅)', 'on': 'AAA를 파는 것', 'ours': '전부 판다', 'say': '더 지켜본다', 'why': '한 번의 실적으로는 부족하다고 봤습니다.', 'not_taken': '회사가 스스로 한 해 전망을 낮춰 기다릴 이유가 사라졌습니다.'}
ASTRA_NO = {**NEON_NO, 'who': '아스트라'}
HEARD = [{'who': w, 'say': '이익 전망이 올라간다고 봄', 'took': '받아들이지 않음', 'why': '원문에서 확인하지 못했습니다.'} for w in ('뮤즈', '피클')]


def dec(rows=new, result='바꿈', **k):
    return {'sha': ask()['sha'], 'by': 'fable', 'heard': HEARD, 'accounts': [{'account': 'a1', 'result': result, 'cause': {'kind': '실적', 'line': '매출 전망을 낮춤', 'num': '10%', 'src': '', 'ids': []}, 'means': '뜻', 'why': '이유', 'review': REV, 'pitch': PITCH,
            'target': [{'ticker': t, 'pct': w, 'fit': FIT} for t, w in rows], 'stocks': [why(t) for t, _ in rows], 'split': [ASTRA_NO, NEON_NO], 'turned': '회사가 한 해 전망을 낮춘 것을 듣고 바꿨습니다.', 'fit': {'ok': '모름', 'line': 'ㅎ'}, 'confidence': 60, **k}]}


mp = lambda n: W.p(L, 'meet', key, n)   # noqa: E731
B.write(mp('draft.json'), {**dec(), 'by': 'opus'})
ok('Fable이 쓰지 않은 초안은 멈춤', W.tick(L, H, at(12, 15)) == ['멈춤'] and B.load(mp('errors.json'))['errors'] == ['Fable이 정한 것이 아님'], B.load(mp('errors.json')))
B.write(mp('draft.json'), dec())
ok('산 지 스무 거래일 안에 뒤집는 초안도 미리 걸림', W.tick(L, H, at(12, 15, 5)) == ['멈춤'] and any('뒤집으면서' in x for x in B.load(mp('errors.json'))['errors']))
n0 = len(inbox())
W.tick(L, H, at(12, 15, 6))
ok('같은 초안으로 두 번 부탁하지 않음', len(inbox()) == n0)
SPLIT = [{'who': '아스트라', 'on': 'AAA를 파는 것', 'ours': '전부 판다', 'say': '한 분기 더 본다', 'why': '재고가 줄면 다음 분기에 돌아설 수 있다고 봤습니다.', 'not_taken': '회사가 스스로 한 해 전망을 낮춰 기다릴 이유가 사라졌습니다.'}, NEON_NO]
dec0 = dec
dec = lambda *a, **k: dec0(*a, **{'split': SPLIT, 'wrong_before': {'AAA': {'was': '한 해 매출 전망이 지켜진다고 봄', 'fact': '회사가 한 해 매출 전망을 스스로 낮춤', 'src': 'https://x.y'}}, **k})   # noqa: E731
for name, bad in {'네온이 반대했는데 적지 않음': dec(split=[SPLIT[0]]), '처음 의견을 바꾼 이유가 없음': dec(turned=''), '뮤즈의 의견을 어떻게 했는지 없음': {**dec(), 'heard': []}}.items():
    B.write(mp('draft.json'), bad)
    ok(f'돌려보냄: {name}', W.tick(L, H, at(12, 15, 8)) == ['멈춤'] and len(B.load(mp('errors.json'))['errors']) == 1, B.load(mp('errors.json')))
B.write(mp('draft.json'), dec())
ok('바꾸는 초안은 아스트라의 검토를 받음', W.tick(L, H, at(12, 15, 10)) == ['검토'] and ask()['ids']['gpt'].endswith('review1'), B.load(mp('errors.json')))
B.write(mp('draft.json'), dec([('BBB', 20), ('CCC', 20), ('DDD', 20), ('EEE', 20), ('GGG', 20)]))
say('gpt', ask()['review_sha'], [{'account': 'a1', 'ok': '반대', 'against': '너무 이르다', 'why': '숫자'}])
ok('반대하면 Fable이 다시 정함', W.tick(L, H, at(12, 15, 20)) == ['결정'])
ok('검토 중에 초안을 바꿔도 검토받은 것은 그대로', B.load(mp('draft-r1.json'))['accounts'][0]['target'][-1]['ticker'] == 'FFF')
B.write(mp('decision-r1.json'), dec(split=[]))
ok('반대를 받아들이지 않고 적지도 않으면 멈춤', W.tick(L, H, at(12, 15, 30)) == ['멈춤'])
CASH = [('BBB', 20), ('CCC', 20), ('DDD', 20), ('EEE', 10)]
W30 = {**dec()['accounts'][0], **dec(CASH)['accounts'][0], 'cash_kind': '대세 하락', 'cash_why': '신호가 켜짐'}
W30['wrong_before'] = {**W30['wrong_before'], 'EEE': W30['wrong_before']['AAA']}
B.write(mp('decision-r1.json'), {**dec(), 'accounts': [{**dec()['accounts'][0], 'alt': [{'on': '2027-01-13', 'test': 'below200', 'k': 0.1}]}]})
ok('조건부 주문을 끼워 넣으면 멈춤', W.tick(L, H, at(12, 15, 35)) == ['멈춤'] and '조건부' in B.load(mp('errors.json'))['errors'][0], B.load(mp('errors.json')))
B.write(mp('decision-r1.json'), {**dec(), 'accounts': [W30]})
ok('검토받지 않은 비중으로 바꾸면 다시 검토', W.tick(L, H, at(12, 15, 40)) == ['검토'] and ask()['round'] == 2, B.load(mp('errors.json')))
back = copy.deepcopy(ask())
ok('다시 검토를 기다리는 동안은 앞의 결정으로 넘어가지 않음', W.tick(L, H, at(12, 15, 41)) == ['검토'] and not os.path.exists(mp('new_a1.json')))
say('gpt', ask()['review_sha'], [{'account': 'a1', 'ok': '찬성', 'against': '걱정', 'why': '숫자'}])
ok('찬성하면 반영으로', W.tick(L, H, at(12, 15, 50)) == ['반영'], ask())
sk = B.load(mp('new_a1.json'))
ok('검토한 비중이 그대로 넘어감', [(x['ticker'], x['pct']) for x in sk['target']] == CASH and '찬성' in sk['council'][0]['verdict'] and sk['council'][1]['model'] == '제미나이 채팅(네온 대신)')
ok('Fable의 처음 의견과 다른 AI의 의견이 판단 파일에 남음', '아직 이유가' in sk['council'][2]['first'] and sk['council'][2]['turned'] and [(x['who'], x['state'], x.get('took')) for x in sk['heard']] == [('뮤즈', '답함', '받아들이지 않음'), ('피클', '답 없음', '받아들이지 않음'), ('그록', '답 없음', None)], sk['heard'])
W.step(L, back, '검토', at(12, 15, 50))
ok('반영 단계를 적기 전에 멈췄어도 같은 자리에서 이어짐', W.tick(L, H, at(12, 15, 51)) == ['반영'] and [(x['ticker'], x['pct']) for x in B.load(mp('new_a1.json'))['target']] == CASH)
sk = B.load(mp('new_a1.json'))
ok('아직 추천은 바뀌지 않음', len(A.lines(L, 'log.jsonl')) == 1)
J2 = f'{L}/wealth/judgments/a1/20270112-1600.json'


def tries(name, word, j):
    B.write(J2, j)
    W.tick(L, H, at(12, 16))
    h = B.load(W.p(L, 'held.json'))
    ok(name, len(A.lines(L, 'log.jsonl')) == 1 and any(word in x for x in h['a1']['why']), h)


bad = copy.deepcopy(sk)
bad['target'][0]['pct'] = 10
tries('결정과 다른 비중은 막힘', '다름', bad)
tries('결정에 없는 조건을 더하면 막힘', '다름', {**sk, 'alt': [{'on': '2027-01-13', 'test': 'below200', 'k': 0.1}]})
tries('회의 이름을 빼면 막힘', '거치지 않은', {k: v for k, v in sk.items() if k != 'meet'})
tries('없는 회의를 대면 막힘', '회의가 아님', {**sk, 'meet': '20270101-000000'})
v = A.build(L, B.HUB, now=at(12, 16, 5), bars=ctx(L, at(12, 16, 5))['bars'])['accounts']['a1']['rec']
ok('회의 중에는 매수 안내를 멈춤', v['stop'] and v['state'] == '다시 보는 중')
fin = {**sk, 'headline': '팔고 옮깁니다'}
B.write(J2, fin)
with open(H + '/core/wealth/acct_gate.json', 'w') as f:
    json.dump({'open': True, 'paused': True}, f)
W.tick(L, H, at(12, 16, 6))
ok('멈춤 칸이 켜지면 반영도 멈춤', len(A.lines(L, 'log.jsonl')) == 1)
B.write(H + '/core/wealth/acct_gate.json', {'open': True, 'paused': False})
for name_, was_, now_ in (('더 샀으면', {'AAA': 10}, 15), ('없던 것을 샀으면', {}, 5), ('회의를 연 때를 못 읽었으면', None, 5)):
    Lc = tempfile.mkdtemp() + '/L'
    shutil.copytree(L, Lc)
    ask_ = W.p(Lc, 'meet', fin['meet'], 'ask.json')
    B.write(ask_, {**B.load(ask_), 'own': {'a1': was_}})
    B.write(Lc + '/wealth/db/holdings.json', {'accounts': {k_: {'holdings': [{'ticker': 'AAA', 'qty': now_, 'avg': 10, 'cur': 'USD'}], 'cash': {'KRW': 1000}} for k_ in ('a1', 'a2')}})
    A.sync(Lc, H, at(12, 16, 10))
    n_, held_ = len(A.lines(Lc, 'log.jsonl')), B.load(W.p(Lc, 'held.json')) or {}
    if was_ is None:
        ok(name_ + ' 기록하지 않음', n_ == 1 and '회의를 연 때의 보유' in str(held_['a1']['why']), held_)
        W.tick(Lc, H, at(12, 16, 12))
        scan(Lc, H, at(12, 16, 13))
        it_ = B.load(W.p(Lc, 'queue.json'))['items']['a1|earn:AAA:2026Q4']
        ok(name_ + ' 회의를 보류로 닫고 소식을 줄로 돌려놓음', not A.meetings(Lc) and it_['state'] == '대기' and it_['tries'] == 1, it_)
        continue
    ok(name_ + ' 회의를 연 때의 수량으로 적음', n_ == 2 and A.lines(Lc, 'log.jsonl')[1]['own'] == was_, held_)
    scan(Lc, H, at(12, 16, 12))
    it_ = B.load(W.p(Lc, 'queue.json'))['items']
    ok(name_ + ' 새 추천에서도 변화가 섬', [k_ for k_ in ('hold', 'share') if it_.get(f'a1|{k_}', {}).get('state') == '대기'] == ['hold'], it_)
W.tick(L, H, at(12, 16, 10))
log = A.lines(L, 'log.jsonl')
ok('결정대로면 추천이 바뀌고 회의가 끝남', len(log) == 2 and log[1]['rows'][0]['t'] == 'BBB' and not A.meetings(L) and not B.load(W.p(L, 'held.json')), B.load(W.p(L, 'held.json')))
ok('사는 날은 기록하는 시각에서 코드가 정함', log[1]['buy_day'] == '2027-01-12' and log[1]['cut'].startswith('2027-01-12T09:00'), log[1])
B.write(f'{L}/wealth/judgments/a1/20270112-1700.json', {**fin, 'headline': '이름만 바꿔 다시'})
A.sync(L, H, at(12, 17))
ok('같은 회의의 결정은 한 번만 반영', len(A.lines(L, 'log.jsonl')) == 2)
v = A.build(L, B.HUB, now=at(12, 17), bars=ctx(L, at(12, 17))['bars'])['accounts']['a1']
ok('막힌 판단이 있으면 보류로 보이고 안내를 멈춤', v['rec']['state'] == '보류' and v['rec']['stop'])
os.remove(f'{L}/wealth/judgments/a1/20270112-1700.json')
A.sync(L, H, at(12, 17))
v = A.build(L, B.HUB, now=at(12, 17), bars=ctx(L, at(12, 17))['bars'])['accounts']['a1']
ok('회의를 연 때의 보유가 추천과 함께 적힘', A.lines(L, 'log.jsonl')[-1].get('meet') and A.lines(L, 'log.jsonl')[-1]['own'] == B.load(W.p(L, 'meet', A.lines(L, 'log.jsonl')[-1]['meet'], 'ask.json'))['own']['a1'], A.lines(L, 'log.jsonl')[-1])
ok('화면에 바뀐 이유가 나옴', v['changes'][0]['result'] == '바꿈' and v['changes'][0]['cause']['line'] == '매출 전망을 낮춤' and v['rec']['state'] == '추천' and v['rec']['cash'] == 30.0, v['rec'])

E2 = earn('BBB', '2027-01-12', at(13, 8), revenue=100.0)
ok('다른 종목의 실적', scan(L, H, at(13, 9), [E2]))
key = ask()['key']
say('gpt', ask()['sha'], [{'account': 'a1', 'result': '그대로', 'why': '이유 한 줄'}])
v = A.build(L, B.HUB, now=at(13, 9, 10), bars=ctx(L, at(13, 9, 10))['bars'])['accounts']['a1']
ok('회의 중에는 그 종목이 다시 보는 중', v['rec']['state'] == '다시 보는 중' and next(x for x in v['rec']['rows'] if x['t'] == 'BBB')['hit'] and v['changes'][0]['result'] == '보는 중')
say('gemini', ask()['sha'], neon)
mine(STAY)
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
ok('토요일에는 모든 계좌와 모인 매크로를 함께 봄', key == '2027-W02' and ask()['accounts'] == ['a1', 'a2'] and '매크로' in [x['kind'] for x in ask()['signals']], ask())
ok('토요일 회의는 한 번만', scan(L, H, at(16, 12)) is None)
L, H = world()
f = facts(T0)
f['feeds']['radar'] = {'ok': False, 'at': None, 'why': '시험'}
W.scan(L, H, T0, ctx=ctx(L, T0), facts=f, board={}, inside=SP)
v = A.build(L, B.HUB, now=T0, bars=ctx(L, T0)['bars'])['accounts']['a1']
ok('실적 원천을 못 읽으면 모름으로 보임', all(x['state'] == '모름' for x in v['watch'] if x['kind'] == '실적'))

# 신호가 사라지거나 겹치지 않나
q = lambda L: B.load(W.p(L, 'queue.json'))['items']   # noqa: E731
CPI = lambda **v: {'id': 'macro:cpi:2026-12', 'kind': 'macro', 'on': 'CPI', 'ref': '2026-12', 'day': '2027-01-13', 'state': '발표됨', 'v': v, 'in_at': at(14, 8).isoformat()}   # noqa: E731


def end(L, now, **res):
    """열린 회의를 그 결과로 끝냄(회의 절차는 위에서 시험함)."""
    m = A.meetings(L)[0]
    m['results'] = {a: res.get(a, '그대로') for a in m['accounts']}
    W.close(L, m, now)
    return m['key']


def rerec(L, now, cut, acct='a1', **k):
    """추천이 now에 바뀜(회의가 자료를 본 때는 cut)."""
    log = A.lines(L, 'log.jsonl')
    r = {**log[0], 'n': len(log) + 1, 'id': f'{acct}-y{len(log)}', 'account': acct, 'logged': now.isoformat(), 'cut': cut.isoformat(), 'buy_day': now.date().isoformat(), 'prev': log[-1]['sha'], **k}
    r['sha'] = A.sha(r)
    B.append_jsonl(W.p(L, 'log.jsonl'), r)


L, H = world()
scan(L, H, T0, [E1])
rerec(L, at(12, 16), at(12, 9))
end(L, at(12, 16))
E1b = {**E1, 'v': {'revenue': 70.0, 'rev_yoy': -23.0}}
ok('추천을 바꾼 뒤의 정정 공시도 회의를 엶(처음 발표 시각이 추천보다 앞이어도)', scan(L, H, at(13, 9), [E1b]) and '고쳐짐' in ask()['signals'][0]['line'])
late = earn('BBB', '2027-01-13', at(13, 10), revenue=5.0)
ok('회의 중에 나온 실적은 줄에서 기다림', scan(L, H, at(13, 10, 10), [E1b, late]) is None and q(L)['a1|earn:BBB:2026Q4']['state'] == '대기')
rerec(L, at(13, 11), at(13, 9))
end(L, at(13, 11))
ok('회의가 끝나면 그 실적으로 이어서 엶', scan(L, H, at(13, 11, 10), [E1b, late]) and ask()['signals'][0]['t'] == 'BBB')
k1 = end(L, at(13, 12), a1='보류')
ok('보류로 끝난 신호는 처리한 것으로 치지 않고 다음 날 다시', scan(L, H, at(13, 13), [E1b, late]) is None and q(L)['a1|earn:BBB:2026Q4']['state'] == '대기' and scan(L, H, at(14, 9), [E1b, late]) not in (None, k1))

L, H = world()
scan(L, H, at(14, 9), [CPI(yoy=3.0)])
rerec(L, at(14, 15), at(14, 9, 30))
ok('주중에 추천이 바뀌어도 토요일에 볼 매크로는 남음', scan(L, H, at(16, 9), [CPI(yoy=3.0)]) == '2027-W02' and any(x['key'].startswith('macro') for x in ask()['signals']))

L, H = world()
empty = earn('AAA', '2027-01-11', at(12, 8))
scan(L, H, T0, [empty])
end(L, at(12, 10))
ok('숫자 없이 나온 실적에 숫자가 붙으면 다시 봄', scan(L, H, at(12, 11), [E1]) and '빠져 있던' in ask()['signals'][0]['line'])
end(L, at(12, 12))
ok('딸린 숫자가 늘기만 한 것은 다시 열지 않음', scan(L, H, at(12, 13), [{**E1, 'v': {**E1['v'], 'gm': 40.0}}]) is None)
ok('원천끼리 숫자가 다르면 다시 봄', scan(L, H, at(12, 14), [{**E1, 'differs': [{'k': 'revenue'}]}]))

L, H = world()
keep_w, W.B.write = W.B.write, None


def cut_power(p, o, mode=0o660):
    if p.endswith('queue.json') and any(e['state'] == '회의' for e in o['items'].values()):
        raise KeyboardInterrupt
    keep_w(p, o, mode)


W.B.write = cut_power
try:
    scan(L, H, T0, [E1])
except KeyboardInterrupt:
    pass
W.B.write = keep_w
ok('회의를 연 바로 뒤에 멈춰도 두 번 열지 않음', len(A.meetings(L)) == 1 and scan(L, H, at(12, 10), [E1]) is None and q(L)['a1|earn:AAA:2026Q4']['state'] == '회의')
end(L, at(12, 11))
ok('그 뒤에도 같은 신호로 다시 열지 않음', scan(L, H, at(12, 12), [E1]) is None and q(L)['a1|earn:AAA:2026Q4']['state'] == '끝')

L, H = world()
rerec(L, at(4, 13), at(4, 12), 'a2')
scan(L, H, T0, [E1])
only = A.meetings(L)[0]
only['accounts'] = ['a1']
for x in only['signals']:
    x['accounts'] = ['a1']
B.write(W.p(L, 'meet', only['key'], 'ask.json'), only)
box = B.load(W.p(L, 'queue.json'))
B.write(W.p(L, 'queue.json'), {'items': {k: e for k, e in box['items'].items() if k.endswith('|purpose')}, 'weeks': box['weeks']})
key = scan(L, H, at(12, 10), [E1], fall='CCC')
ok('한 계좌가 회의 중이어도 다른 계좌의 급한 신호는 바로 엶', key and B.load(W.p(L, 'meet', key, 'ask.json'))['accounts'] == ['a2'], key)

L, H = world()
out = SP - {'AAA'}
go = lambda now, s: W.scan(L, H, now, ctx=ctx(L, now), facts=facts(now), board={}, inside=s)   # noqa: E731
ok('S&P 500에서 빠지면 엶', go(T0, out))
end(L, at(12, 10))
ok('빠진 채로는 다시 열지 않음', go(at(12, 11), out) is None and go(at(12, 12), SP) is None)
ok('다시 들어왔다가 또 빠지면 엶', go(at(12, 13), out))

L, H = world()
c = ctx(L, at(15, 9), None)
ds = sorted(c['bars']['CCC'])
c['bars']['CCC'][ds[-6]]['a'] = 125.0
W.scan(L, H, at(15, 9), ctx=c, facts=facts(at(15, 9)), board={}, inside=SP)
ok('며칠 쉰 뒤에도 그 사이의 급락을 찾음', A.meetings(L) and ask()['signals'][0]['t'] == 'CCC')
L, H = world()
c = ctx(L, at(15, 9), None)
for i, x in ((-3, 100.0), (-1, 81.0)):
    c['bars']['CCC'][ds[i]]['a'] = x
c['bars']['CCC'].pop(ds[-2])
ok('빠진 날을 사이에 둔 하락은 하루 급락으로 치지 않고 못 읽었다고 적음', W.scan(L, H, at(15, 9), ctx=c, facts=facts(at(15, 9)), board={}, inside=SP) is None and any('시세가 빠진' in x for x in B.load(W.p(L, 'status.json'))['bad']))

L, H = world()
mk = lambda k: {'notes': [{'on': 'MARKET', 'app': 'stance', 'k': k, 'at': 'x', 'since': '2027-01-04'}]}   # noqa: E731
scan(L, H, T0, board=mk('조심'))
ok('같은 날 바뀐 대세 답도 놓치지 않음', not A.meetings(L) and scan(L, H, at(12, 15), board=mk('사기')))
L, H = world()
scan(L, H, T0)
P = B.load(W.p(L, 'purpose.json'))
P['accounts']['a1']['items'][0]['v'] = '2'
B.write(W.p(L, 'purpose.json'), P)
ok('답이 바뀌면 목적이 바뀐 것', scan(L, H, at(12, 10)) and ask()['signals'][0]['kind'] == '석스님 말씀')
L, H = world()
scan(L, H, T0)
ok('토요일에 서버가 쉬었으면 일요일에라도 정기 회의', scan(L, H, at(17, 10)) == '2027-W02' and ask()['accounts'] == ['a1', 'a2'])
W.F.universe = lambda hub: SP - {'AAA'}
L, H = world()
scan(L, H, T0)
ok('공용 자료가 다루지 않는 추천 종목은 못 읽었다고 적음', any('발표 일정이 없는' in x for x in B.load(W.p(L, 'status.json'))['bad']))
W.F.universe = lambda hub: SP

B.append_jsonl(W.p(L, 'log.jsonl'), {'n': 2, 'x': 1})
ok('기록이 깨지면 회의를 열지 않고 고장 편지', scan(L, H, T0, [E1]) is None and glob.glob(H + '/core/signal/hq/inbox/*기록어긋남*'))

L, H = world()
scan(L, H, T0, [E1])
k1 = end(L, at(12, 10), a1='보류')
scan(L, H, at(13, 7), [E1])
k2 = ask()['key']
end(L, at(13, 8), a1='보류')
scan(L, H, at(13, 10), [E1])
e = q(L)['a1|earn:AAA:2026Q4']
ok('두 번 보류해도 옛 회의가 되살아나지 않음', e['tries'] == 2 and e['past'] == [k1, k2] and e['state'] == '대기' and e['again'].startswith('2027-01-14T04'), e)
L, H = world()
key = scan(L, H, at(16, 9))
end(L, at(16, 12), a1='보류')
ok('신호 없는 정기 회의의 보류도 다음 날 다시', scan(L, H, at(16, 13)) is None and scan(L, H, at(17, 9)) and ask()['accounts'] == ['a1'] and '미룬 답' in ask()['signals'][0]['line'])
L, H = world()
rerec(L, at(12, 2), at(12, 2))
c = ctx(L, T0)
c['bars']['AAA'][max(c['bars']['AAA'])]['a'] = 80.0
W.scan(L, H, T0, ctx=c, facts=facts(T0), board={}, inside=SP)
ok('새벽에 기록한 추천도 그날 아침의 첫 급락을 봄', A.meetings(L) and '떨어졌습니다' in ask()['signals'][0]['line'])
L, H = world()
log = A.lines(L, 'log.jsonl')
x = {**log[0], 'n': 2, 'id': 'a1-z', 'logged': at(12, 9).isoformat(), 'cut': at(12, 9).isoformat(), 'buy_day': '2027-01-15', 'rows': [{'t': t, 'w': 20} for t in W5[1:] + ['FFF']], 'prev': log[-1]['sha']}
B.append_jsonl(W.p(L, 'log.jsonl'), {**x, 'sha': A.sha(x)})
ok('팔기로 했어도 파는 날 전까지는 지켜봄', scan(L, H, at(13, 9), [earn('AAA', '2027-01-12', at(13, 8), revenue=60.0)]) and ask()['signals'][0]['t'] == 'AAA')
L, H = world(open_=False)
scan(L, H, T0, [E1])
ok('문이 닫힌 채 급한 소식이 오면 편지', glob.glob(H + '/core/signal/hq/inbox/*급한소식*'))
v = A.build(L, H, now=T0, bars=ctx(L, T0)['bars'])['accounts']['a1']['rec']
ok('그동안 매수 안내는 멈춤', v['stop'] and v['state'] == '다시 보는 중')
key = W.by_hand(L, H, ['a1'], '실적이 나와 손으로 엶', '실적', at(12, 10), ctx(L, at(12, 10)), [])
ok('손으로 연 회의에 기다리던 소식이 실림', q(L)['a1|earn:AAA:2026Q4']['state'] == '회의' and len(ask()['signals']) == 2)
end(L, at(12, 12))
v = A.build(L, H, now=at(12, 13), bars=ctx(L, at(12, 13))['bars'])['accounts']['a1']['rec']
ok('답이 나오면 매수 안내가 풀림', not v['stop'], v['stop_why'])
scan(L, H, at(13, 9), [E1])
ok('답한 소식은 다시 오르지 않음', q(L)['a1|earn:AAA:2026Q4']['state'] == '끝')
L, H = world()
scan(L, H, T0, [E1])
m = ask()
m.update(ids={**m['ids'], 'gpt': 'r1'}, asked={'gpt': B.stamp(T0)}, round=0)
key = m['key']
W.ask_review(L, H, m, dec(), T0)
fz = B.load(mp('draft-r1.json'))
m['review'] = A.digest({'sha': m['review_sha'], 'accounts': [{'account': 'a1', 'ok': '찬성'}]})
ok('굳힌 초안 그대로면 통과', W.B.write(mp('review.json'), {'sha': m['review_sha'], 'accounts': [{'account': 'a1', 'ok': '찬성'}]}) is None and W.approved(L, m, fz))
B.write(mp('review.json'), {'sha': m['review_sha'], 'accounts': [{'account': 'a1', 'ok': '찬성', 'why': '고침'}]})
ok('받은 검토를 나중에 고치면 통과시키지 않음', not W.approved(L, m, fz))
B.write(mp('review.json'), {'sha': m['review_sha'], 'accounts': [{'account': 'a1', 'ok': '찬성'}]})
other = copy.deepcopy(fz)
other['accounts'][0]['stocks'][0]['why']['sell'] = '다른 조건'
ok('파는 때만 고쳐도 다시 검토', not W.approved(L, m, other))
B.write(mp('draft-r1.json'), other)
ok('굳힌 초안을 나중에 고치면 통과시키지 않음', not W.approved(L, m, other))
r0 = W.last_recs(A.read_log(L)[0])
stay = {**dec(result='그대로')}
ok('담을 수 있는 것이면 그대로 둘 수 있음', W.rule_errors(L, H, m, stay, T0) == [])
W.PC.sp500_now = lambda: SP - {'AAA'}
ok('S&P 500에서 빠진 종목을 둔 채 그대로라고 할 수 없음', 'S&P 500 밖' in W.rule_errors(L, H, m, stay, T0)[0])
W.PC.sp500_now = lambda: SP
ok('Fable이 아닌 이름은 받지 않음', 'Fable이 정한 것이 아님' in W.plan_errors(m, {**stay, 'by': 'not-fable'}, r0) and 'Fable이 정한 것이 아님' not in W.plan_errors(m, {**stay, 'by': 'Claude Fable 5.2'}, r0))
old_L = L
L, H = world()
scan(L, H, at(16, 9), [CPI(yoy=3.0)])
end(L, at(16, 12), a1='보류', a2='그대로')
scan(L, H, at(16, 13), [CPI(yoy=3.0)])
ok('토요일에 미룬 매크로도 다음 날 다시', scan(L, H, at(17, 9), [CPI(yoy=3.0)]) and any(x['key'].startswith('macro') for x in ask()['signals']))
qq, rr = {}, {'a1': {**A.lines(L, 'log.jsonl')[0]}}
MA = lambda *d: {x: (90, 95, 100) for x in d}   # noqa: E731
sig2 = lambda now, ma: W.signals(qq, now, {}, rr, {'ma': ma, 'names': {}, 'bars': {}, 'alts': {}}, {}, {}, set())   # noqa: E731
sig2(at(16, 9), MA('2027-01-08', '2027-01-15'))
qq['a1|cash30']['state'] = '끝'
sig2(at(23, 9), {**MA('2027-01-15'), '2027-01-22': (90, 95, 100)})
ok('같은 상태에서 바뀐 날만 밀리면 새 신호가 아님', qq['a1|cash30']['state'] == '끝' and qq['a1|cash30']['val'][0] == '2027-01-15', qq['a1|cash30'])
up3 = {x: (110, 105, 100) for x in ('2027-01-22', '2027-01-29')}
sig2(at(28, 9), {**MA('2027-01-08', '2027-01-15'), **up3, **MA('2027-02-05', '2027-02-12')})
ok('꺼졌다가 다시 켜진 것은 새 신호', qq['a1|cash30']['state'] == '대기' and qq['a1|cash30']['val'][0] == '2027-02-12', qq['a1|cash30'])
L = old_L
B.write(W.p(L, 'queue.json'), {})
qq = {}
PU = lambda v: {'accounts': {'a1': {'kind': 'x', 'line': v, 'items': []}}}   # noqa: E731
sig3 = lambda now, pu, recs, inside=frozenset(), **k: W.signals(qq, now, {}, recs, {'ma': {}, 'names': {}, 'bars': {}, 'alts': {}}, pu, {}, set(inside), **k)   # noqa: E731
sig3(at(12, 9), PU('앞'), {})
sig3(at(12, 10), PU('뒤'), {})
ok('추천도 회의도 없을 때 바뀐 목적은 기준만 바꿈', qq['a1|purpose']['state'] == '끝')
sig3(at(12, 11), PU('또'), {}, busy={'a1'})
ok('첫 추천을 정하는 회의 중에 바뀐 목적은 신호', qq['a1|purpose']['state'] == '대기')
PI = lambda v, asked: {'accounts': {'a1': {'kind': 'x', 'line': 'ㄱ', 'items': [{'k': 'fall', 'v': v, 'asked': asked}]}}}   # noqa: E731
qq['a1|purpose'] = {'val': A.digest(['x', 'ㄱ', [['fall', '40%', False]]]), 'state': '끝', 'when': 'now', 'found': 'x'}
sig3(at(12, 11), PI('40%', False), rr)
sig3(at(12, 12), PI('40%', True), rr)
ok('옛 기준을 조용히 바꾸고, 짐작을 확인만 하신 것은 신호가 아님', qq['a1|purpose']['state'] == '끝')
sig3(at(12, 13), PI('50%', True), rr)
ok('답이 달라지면 신호', qq['a1|purpose']['state'] == '대기')
qq['a1|purpose'] = {'val': 'x', 'state': '끝', 'when': 'now', 'found': 'x'}
t0 = rr['a1']['rows'][0]['t']
sig3(at(12, 12), PU('또'), rr, {'ZZZ'})
sig3(at(12, 13), PU('또'), rr, {'ZZZ'} | {x['t'] for x in rr['a1']['rows']})
ok('답하기 전에 되돌아온 신호도 회의에서 답할 때까지 남음', qq[f'a1|sp500:{t0}']['state'] == '대기' and qq[f'a1|sp500:{t0}']['val'] == 'in', qq[f'a1|sp500:{t0}'])
with open(W.p(L, 'queue.json'), 'w') as f:
    f.write('{"items"')
ok('신호 줄이 깨지면 비운 것으로 치지 않고 멈춤', scan(L, H, at(12, 10), [E1]) is None and open(W.p(L, 'queue.json')).read() == '{"items"')
L, H = world()
B.write(W.p(L, 'view.json'), {'v': 2, 'made': 'x', 'accounts': {'a1': {'rec': {'state': '추천', 'stop': False}}}})
for name in ('sync', 'context', 'build', 'sp500'):
    keep_f = getattr(A, name)
    B.write(W.p(L, 'view.json'), {'v': 2, 'made': 'x', 'accounts': {'a1': {'rec': {'state': '추천', 'stop': False}}}})
    setattr(A, name, lambda *a, **k: 1 / 0)
    W.run(L, H, False)
    setattr(A, name, keep_f)
    ok(f'어디서 고장 나든 앞 화면의 안내를 멈춤({name})', B.load(W.p(L, 'view.json'))['accounts']['a1']['rec']['stop'] is True)
T9 = at(12, 9)
GOOD = {'made': T9.isoformat(), 'notes': [{'on': 'MARKET', 'app': 'stance', 'k': '중립'}]}
ok('다 읽었으면 막지 않음', W.unread(facts(T9), GOOD, T9) == [])
old_f = facts(T9)
old_f['feeds']['radar']['at'] = at(4, 9).isoformat()
old_m = facts(T9)
old_m['feeds']['macro']['ok'] = False
ok('실적이나 대세 답을 못 읽었으면 막음', W.unread(None, GOOD, T9) and W.unread({}, GOOD, T9) and W.unread(old_f, GOOD, T9) and W.unread(facts(T9), None, T9) and W.unread(facts(T9), {'notes': []}, T9))
ok('게시판이 하루 넘게 묵었거나 만든 때를 모르면 막음', W.unread(facts(T9), {**GOOD, 'made': at(11, 6).isoformat()}, T9) and W.unread(facts(T9), {'notes': GOOD['notes']}, T9))
ok('토요일에 볼 매크로는 막지 않음', W.unread(old_m, GOOD, T9) == [])
PB_, NEWS_ = {**GOOD, 'notes': [*GOOD['notes'], {'on': 'AAA', 'app': 'pb', 'd': 'up', 'k': '사도 돼요'}]}, {'made': T9.isoformat(), 'stories': [], 'apps': {'tg': {'stop': True}}}
ok('문이 열렸으면 석스 콜이나 글 소식이 통째로 없어도 막음', W.unread(facts(T9), GOOD, T9, True, NEWS_) and W.unread(facts(T9), PB_, T9, True, None) and W.unread(facts(T9), PB_, T9, True, {**NEWS_, 'made': at(4, 9).isoformat()}))
ok('글 소식의 원천 하나가 빠진 것만으로는 막지 않음', W.unread(facts(T9), PB_, T9, True, NEWS_) == [], W.unread(facts(T9), PB_, T9, True, NEWS_))
# 회의 도중에 지켜보기로 바뀌거나 일부만 기록될 때, 깨진 의견 파일
def two_(step_, put=()):
    L, H = world()
    m = {'key': 'k', 'sha': 's', 'at': T0.isoformat(), 'since': T0.isoformat(), 'step': step_, 'accounts': ['a1', 'a2'], 'change': ['a1', 'a2'], 'results': dict.fromkeys(('a1', 'a2'), '바꿈'), 'own': {'a1': {}, 'a2': {}}, 'signals': [], 'ids': {'gpt': 'g', 'gemini': 'n'}, 'old': {}, 'again': {}, 'asked': dict.fromkeys(('gpt', 'gemini'), T0.isoformat())}
    B.write(W.p(L, 'meet', 'k', 'ask.json'), m)
    for a in put:
        rerec(L, T0, T0, a, meet='k')
    return L, H, m


def watching(L, a='a2'):
    P = B.load(W.p(L, 'purpose.json'))
    P['accounts'][a]['watch'] = '지켜보기만 합니다'
    B.write(W.p(L, 'purpose.json'), P)


end_ = lambda L: (B.load(W.p(L, 'meet', 'k', 'applied.json')) or {}).get('results')      # noqa: E731
sync_, A.sync = A.sync, lambda *a, **k: ([], {})
L, H, m_ = two_('의견')
watching(L)
W.tick(L, H, at(12, 9))
ok('회의 도중에 지켜보기로 한 계좌가 생기면 보류로 닫음', not A.meetings(L) and end_(L) == {'a1': '보류', 'a2': '보류'}, end_(L))
L, H, m_ = two_('반영', ['a1'])
watching(L)
W.tick(L, H, T0)
ok('기록된 계좌는 지켜보기로 한 계좌 때문에 멈추지 않음', not A.meetings(L) and end_(L) == {'a1': '바꿈', 'a2': '보류'}, end_(L))
L, H, m_ = two_('반영', ['a1'])
W.tick(L, H, T0 + dt.timedelta(minutes=30))
ok('막 기록하는 중이면 기다림', len(A.meetings(L)) == 1)
W.tick(L, H, T0 + dt.timedelta(hours=3))
ok('한 계좌가 끝내 기록되지 못하면 기록된 계좌는 풀리고 그 계좌는 보류', not A.meetings(L) and end_(L) == {'a1': '바꿈', 'a2': '보류'} and B.load(W.p(L, 'meet', 'k', 'applied.json'))['change'] == ['a1'], end_(L))
A.sync = sync_
L, H, m_ = two_('의견')
os.makedirs(W.p(L, 'meet', 'k'), exist_ok=True)
ok('페이블의 의견이 아직 없으면 기다림', W.fable_seat(L, m_) is None)
open(W.p(L, 'meet', 'k', 'seat_fable.json'), 'w').write('{"sha": ')
ok('깨진 의견 파일은 기다리지 않고 돌려보냄', isinstance(W.fable_seat(L, m_), str))
t_ = lambda *w, n=20: {'result': '바꿈', 'target': [{'ticker': x, 'pct': n} for x in w]}      # noqa: E731
ok('종목은 같고 현금이 크게 다르면 다른 의견', W.apart(t_('AAA', 'BBB', 'CCC', 'DDD', 'EEE'), t_('AAA', 'BBB', 'CCC', 'DDD', 'EEE', n=14)) and not W.apart(t_('AAA', 'BBB'), t_('AAA', 'BBB', n=19)))
B.write(os.path.join(H, 'core/grok/inbox/2026-13-40.json'), {'growth_picks': [1]})
ok('그록의 틀린 파일 이름 하나에 멈추지 않음', W.O.grok(H, T9) is None)
L, H = world()
pu = B.load(W.p(L, 'purpose.json'))
B.write(W.p(L, 'purpose.json'), {'accounts': {'a1': pu['accounts']['a1']}})
scan(L, H, T9)
B.write(W.p(L, 'purpose.json'), pu)
B.write(os.path.join(L, 'wealth/judgments/a2/20270112-0900.json'), {'target': []})
new, held = A.sync(L, H, T9)
ok('새로 넣은 계좌는 신호의 기준을 적은 뒤에 기록함', not new and 'a2' not in held and A.unsound(L, A.read_log(L)[0]) == [])
scan(L, H, at(12, 10))
ok('기준을 적은 다음 실행에서는 살핌', 'a2' in A.sync(L, H, at(12, 11))[1])

# 목적이 바뀐 뒤 회의 밖에서 정한 추천
L, H = world(False)
scan(L, H, T0)
P = B.load(W.p(L, 'purpose.json'))
P['accounts']['a1']['line'] = '더 짧고 공격적으로'
B.write(W.p(L, 'purpose.json'), P)
scan(L, H, at(12, 10))
w1 = A.waiting(L, 'a1', at(12, 11).isoformat())
ok('목적이 바뀌면 급한 소식으로 기다림', [e['sig']['key'] for e in w1] == ['purpose'] and A.waiting(L, 'a1', at(12, 9).isoformat()) == [], w1)
rerec(L, at(12, 12), at(12, 11), allowed=True)
r = A.lines(L, 'log.jsonl')[-1]
B.append_jsonl(W.p(L, 'allow.jsonl'), {'jid': r['jid'], 'jsha': r['jsha'], 'why': '시험'})
scan(L, H, at(12, 13))
ok('보았다고 적지 않으면 계속 기다림', q(L)['a1|purpose']['state'] == '대기')
B.append_jsonl(W.p(L, 'allow.jsonl'), {'jid': r['jid'], 'jsha': 'x', 'saw': [['purpose', w1[0]['sig']['vid']]]})
scan(L, H, at(12, 14))
ok('내용이 다른 허락은 치지 않음', q(L)['a1|purpose']['state'] == '대기')
vid = w1[0]['sig']['vid']
for name, saw_ in (('이름 없이 번호만 적은 옛 기록', [vid]), ('이름이 다른 소식', [['app:stance', vid]])):
    B.append_jsonl(W.p(L, 'allow.jsonl'), {'jid': r['jid'], 'jsha': r['jsha'], 'saw': saw_})
    scan(L, H, at(12, 15))
    ok(name + '으로는 닫지 않음', q(L)['a1|purpose']['state'] == '대기')
B.append_jsonl(W.p(L, 'allow.jsonl'), {'jid': r['jid'], 'jsha': r['jsha'], 'saw': [['purpose', vid]]})
scan(L, H, at(12, 15))
ok('협의체가 보고 정한 소식은 추천이 기록되면 끝남', q(L)['a1|purpose']['state'] == '끝')
P['accounts']['a1']['also'] = {'etf': 50}
B.write(W.p(L, 'purpose.json'), P)
scan(L, H, at(12, 16))
ok('담을 수 있는 범위(also)만 바뀌어도 급한 소식', q(L)['a1|purpose']['state'] == '대기')
x_ = {'account': 'a1', 'review': REV}
ok('조언에는 회의가 자료를 본 때와 그때의 보유가 붙음', W.seen_review({'at': 'b', 'cut': 'a', 'fp': {'a1': 'F'}}, x_)['review'] == {**REV, 'fp': 'F', 'seen': 'a'} and W.seen_review({'at': 'b'}, x_)['review']['fp'] == '모름')
P['accounts']['a1']['also'] = {'etf': 50, 'names': []}
B.write(W.p(L, 'purpose.json'), P)
was_ = q(L)['a1|purpose']['val']
scan(L, H, at(12, 17))
ok('뜻이 같은 예외를 달리 적은 것은 바뀐 것이 아님', q(L)['a1|purpose']['val'] == was_)
# 읽은 뒤 같은 이름의 새 소식이 오면 새 소식은 닫히지 않음 — 실제 명령으로
import io, contextlib
v1 = A.waiting(L, 'a1', None)[0]['sig']['vid']
P['accounts']['a1']['line'] = '또 바뀜'
B.write(W.p(L, 'purpose.json'), P)
scan(L, H, at(12, 18))
v2 = A.waiting(L, 'a1', None)[0]['sig']['vid']


def cli(*a):
    out, keep = io.StringIO(), sys.argv
    sys.argv = ['acct.py', *a, '--ledger', L]
    try:
        with contextlib.redirect_stdout(out):
            A.main()
        return out.getvalue()
    except SystemExit as e:
        return f'막힘 {e.code}'
    finally:
        sys.argv = keep


jn_ = 'a1/20270112-2000.json'      # 고친 판단은 새 이름으로만
jf = os.path.join(L, 'wealth', 'judgments', jn_)
jj_ = B.load(os.path.join(L, 'wealth', 'judgments', r['jid']))
B.write(jf, {**jj_, 'account': 'a1', 'at': B.stamp(at(12, 20))})
allow_ = lambda saw: cli('allow', '--jid', jn_, '--why', '시험으로 정한 협의체 판단', '--saw', saw, '--saw-why', '목적이 바뀐 것을 보고 정함')   # noqa: E731
ok('기다리는 소식을 이름과 번호로 보여 줌', v1 != v2 and f'purpose@{v2}' in cli('waiting', '--account', 'a1'), (v1, v2, cli('waiting', '--account', 'a1')))
B.write(os.path.join(L, 'wealth', 'judgments', r['jid']), {**jj_, 'account': 'a1', 'headline': '고침'})
ok('기록된 판단을 고쳐 다시 넣을 수 없음', '새 이름' in cli('allow', '--jid', r['jid'], '--why', '시험으로 정한 협의체 판단', '--saw', 'none'))
B.write(os.path.join(L, 'wealth', 'judgments', r['jid']), jj_)
old_ = 'a1/20200101-0000.json'
B.write(os.path.join(L, 'wealth', 'judgments', old_), {**jj_, 'account': 'a1'})
ok('기록된 추천보다 앞선 이름은 읽히지 않으니 넣을 때 막음', '뒤의 이름' in cli('allow', '--jid', old_, '--why', '시험으로 정한 협의체 판단', '--saw', 'none'))
os.remove(os.path.join(L, 'wealth', 'judgments', old_))
ok('읽은 뒤 바뀐 소식은 옛 번호로 닫지 못함', allow_(f'purpose@{v1}').startswith('막힘') and allow_('purpose').startswith('막힘') and '기록할 수 있게' in allow_(f'purpose@{v2}'), (allow_(f'purpose@{v1}'), allow_(f'purpose@{v2}')))
ok('허락에는 읽은 번호가 적힘', A.lines(L, 'allow.jsonl')[-1]['saw'] == [['purpose', v2]])
# 산 이유가 깨지는 조건: 닿음 → 멈춤 → 회의 → 답 → 풀림 → 다시 닿음까지 실제 코드로 이어 봄
import pledges as PL  # noqa: E402
A.PLEDGE_H = 3
L, H = world()
card = {'ticker': 'AAA', 'state': '확정', 'breaks': [{'text': '이익 전망이 20% 넘게 낮아짐', 'verify': [[{'type': 'eps', 'ticker': 'AAA', 'period': '+1y', 'days': 30, 'op': '<=', 'value': -20}]]}]}
B.write(L + '/wealth/why/AAA.json', card)
B.write(L + '/wealth/db/holdings.json', {'accounts': {'a1': {'holdings': [{'ticker': 'AAA', 'qty': 1, 'avg': 10, 'cur': 'USD'}], 'cash': {'KRW': 1000}}}})
os.remove(L + '/wealth/turn/pledge_state.json')


def measure(now, eps):
    PL.run(L, H, now, F={'today': now.date(), 'est_at': now.date(), 'axes': {}, 'hold': {'a1': {'AAA': 1}}, 'bars': {}, 'est': {'AAA': {'eps_trend': {'+1y': {'current': eps, '30daysAgo': 10}}}}})


def state(now):
    r = A.build(L, B.HUB, now=now, bars=ctx(L, now)['bars'], inside=SP)['accounts']['a1']['rec']
    return r['stop'], r['stop_why']


measure(at(12, 9), 10)
scan(L, H, at(12, 9))
ok('닿기 전에는 안내가 나감', state(at(12, 9, 1))[0] is False, state(at(12, 9, 1)))
measure(at(12, 9, 5), 7)
ok('닿자마자 회의 줄에 서기 전에도 멈춤', '깨지는 조건' in state(at(12, 9, 6))[1], state(at(12, 9, 6)))
key = scan(L, H, at(12, 9, 17))
ok('닿은 것으로 회의가 열리고 그동안 멈춤', key and '깨지는 조건' in str(A.meetings(L)[0]['signals']) and state(at(12, 9, 18))[0])
ask_ = f'{L}/wealth/acct/meet/{key}/ask.json'
keep_ = B.load(ask_)
os.remove(ask_)
q_ = B.load(W.p(L, 'queue.json'))
B.write(W.p(L, 'queue.json'), {**q_, 'items': {'a1|hold': {**next(e for e in q_['items'].values() if e['state'] == '회의'), 'when': 'now'}}})
ok('회의 파일이 사라지면 어떤 급한 신호든 멈춤', state(at(12, 9, 19))[0])
B.write(W.p(L, 'queue.json'), q_)
B.write(ask_, keep_)
measure(at(12, 9, 35), 10)
measure(at(12, 10, 5), 7)      # 회의 중에 풀렸다가 다시 닿음
key = ask()['key']
say('gpt', ask()['sha'], [{'account': 'a1', 'result': '그대로', 'why': '이유 한 줄'}])
say('gemini', ask()['sha'], neon)
mine(STAY)
W.tick(L, H, at(12, 10, 10))
B.write(mp('draft.json'), dec(result='그대로'))
W.tick(L, H, at(12, 10, 12))
ok('회의가 끝나도 회의 중에 새로 닿은 것이 있으면 계속 멈춤', not A.meetings(L) and state(at(12, 10, 13))[0], state(at(12, 10, 13)))
key = scan(L, H, at(12, 10, 17))
ok('새로 닿은 것으로 다시 회의', bool(key))
key = ask()['key']
say('gpt', ask()['sha'], [{'account': 'a1', 'result': '그대로', 'why': '이유 한 줄'}])
say('gemini', ask()['sha'], neon)
mine(STAY)
W.tick(L, H, at(12, 10, 20))
B.write(mp('draft.json'), dec(result='그대로'))
W.tick(L, H, at(12, 10, 22))
scan(L, H, at(12, 10, 23))
ok('모두 답하면 풀림', state(at(12, 10, 24))[0] is False, state(at(12, 10, 24)))
card['breaks'][0]['handled'] = {'at': at(12, 10, 22).isoformat(), 'until': '2027-02-01', 'by': '협의체'}
B.write(L + '/wealth/why/AAA.json', card)
measure(at(12, 10, 35), 7)
ok('다룬 표시를 적으면 끝난 기록으로 남고 그대로 풀려 있음', all(h.get('done') for h in PL.hits(L)[0]) and state(at(12, 10, 36))[0] is False, state(at(12, 10, 36)))
del card['breaks'][0]['handled']
B.write(L + '/wealth/why/AAA.json', card)
measure(at(12, 11, 5), 10)
measure(at(12, 11, 35), 7)
ok('다시 닿으면 다시 멈춤', state(at(12, 11, 36))[0])
measure(at(12, 12, 5), 7)
ok('재는 일이 세 시간 넘게 멈추면 멈춤', '멈춰 있어' in A.unpledged(L, 'a1', at(12, 15, 30)))
# 참고 의견: 이번 물음에, 그 AI가, 물은 뒤에 보낸 답만. '막힘'은 답이 아님
raw_ = '끝남\n[결과:muse] i1\n1 | 회사(AAA) | 이익 전망이 오르고 있습니다. 주문이 늘었습니다. | 주문이 줄면 | 주소'
o_, n_ = at(12, 9), at(12, 10)
an_ = lambda **k: W.O.answer({'who': 'muse', 'id': 'i1', 'at': at(12, 9, 40).isoformat(), 'raw': raw_, **k}, 'muse', 'i1', o_, n_)      # noqa: E731
ok('바른 답은 답함', an_())
for k_ in ({'who': 'pickle'}, {'id': 'i2'}, {'at': at(12, 11).isoformat()}, {'at': at(11, 9).isoformat()}, {'at': ''}, {'at': '2027-01-12T09:40'}, {'raw': '막힘\n' + raw_}, {'raw': '[결과:muse] i1\n막힘 ' + raw_}):
    ok(f'이번 물음의 답이 아니거나 막힌 답은 답 없음 {k_}'[:60], not an_(**k_))
r_ = lambda x, w=None: {'account': 'a1', 'result': x, 'target': [{'ticker': t, 'pct': y} for t, y in (w or {}).items()]}      # noqa: E731
ok('바꾸자는 의견을 보류로 정하면 다른 의견으로 적음', W.apart(r_('바꿈', {'AAA': 100}), r_('보류')) and not W.apart(r_('보류'), r_('보류')))
Lz = tempfile.mkdtemp()
dz_ = {'accounts': [{**r_('그대로'), 'means': 'm', 'why': 'w'}], 'heard': [{'who': '뮤즈'}, {'who': '뮤즈'}]}
ok('처음 의견 파일이 없거나 같은 AI가 두 번 적히면 멈춤', len(W.unsaid(Lz, {'key': 'k'}, dz_)) == 2, W.unsaid(Lz, {'key': 'k'}, dz_))
rl_ = {'a1': {**A.lines(L, 'log.jsonl')[0], 'logged': at(13, 8, 30).isoformat(), 'cut': at(13, 8, 30).isoformat()}}
def late_(first, then):      # 첫 실행에서 받은 종가, 다음 실행에서 받은 종가
    qz = {}
    for now_, ma_ in ((at(12, 9), first), (at(13, 10), then)):
        W.signals(qz, now_, {}, rl_, {'ma': ma_, 'names': {}, 'bars': {}, 'alts': {}}, {}, {}, set())
    return qz['a1|spx200']['state']


two_ = {'2027-01-08': (101, 105, 100), '2027-01-11': (99, 105, 100), '2027-01-12': (98, 105, 100)}
ok('회의 앞의 종가라도 회의 뒤에야 받았으면 새 신호', late_({k: two_[k] for k in ('2027-01-08', '2027-01-11')}, two_) == '대기')
ok('Fable의 의견이 다른 답보다 늦으면 이름이 남고, 때를 모르면 늦은 것으로', W.after({'at': at(12, 10).isoformat()}, {'아스트라': at(12, 9).isoformat(), '네온': at(12, 11).isoformat()}) == ['아스트라'] and W.after({}, {'네온': at(12, 9).isoformat()}) == ['네온'] and W.after({'at': at(12, 8).isoformat()}, {'네온': at(12, 9).isoformat()}) == [])
print(f'신호와 회의 시험 {len(N)}개 통과')
