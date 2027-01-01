"""python3 test_acct_ai.py : 추천 회의를 가짜 AI로 처음부터 끝까지 돌려 본다(묻기, 돌려보내기, 검토, 반대, 반영, 돈 한도)."""
import json, os, sys, tempfile
os.environ['SEOKS_ACCT_SPEND'] = os.path.join(tempfile.mkdtemp(), 'spend.jsonl')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
src = open(os.path.join(HERE, 'test_acct_watch.py'), encoding='utf-8').read()
exec(compile(src.split("L, H = world(open_=False)")[0], 'world', 'exec'))      # 시험용 장부와 허브를 만드는 함수만 빌려 씀
import acct_ai as AI  # noqa: E402
W.U.lacking = lacking      # 여기서는 우리 값에 답했는지까지 진짜로 검사
n_ = 0


def ok(name, c, why=''):
    global n_
    n_ += 1
    if not c:
        sys.exit(f'실패: {name} {str(why)[:1500]}')


L, H = world()
key = scan(L, H, T0, [E1])
ask = lambda: B.load(W.p(L, 'meet', key, 'ask.json'))      # noqa: E731
mp = lambda n: W.p(L, 'meet', key, n)      # noqa: E731
GOT, WEB = [], []
real_filings = AI.filings
AI.filings = lambda ts, now: {'AAA': ['2026-12-28 8-K 경영진이나 이사 바뀜 https://x.y']}
NEW = {'BBB': 20, 'CCC': 20, 'DDD': 20, 'EEE': 20, 'FFF': 20}
TR = [{'ticker': t, 'better': '추천이 낫다', 'why': '우리 값이 그대로라 추천이 낫습니다'} for t in W5]
WHY = {'w': 20, 'grade': {k: '보통' for k in A.GRADES}, 'change': 'ㄱ이 바뀜', 'moat': 'ㄴ이 지킴', 'now': '지금', 'size': '크기', 'anti': [{'q': '반대', 'a': '답', 'ok': '답이 됨'}], 'sell': '파는 때'}
FIT = '이 계좌의 목적에 맞는 이유 한 줄입니다'
REV = {'verdict': '총평 한 문장', 'body': '두세 문장으로', 'good': [], 'weak': [{'t': '아쉬움'}], 'caution': [{'t': '주의'}], 'check': [], 'do': []}
ROW = {'account': 'a1', 'result': '바꿈', 'cause': {'kind': '실적', 'line': '매출 전망을 낮춤', 'num': '10%', 'src': '', 'ids': []}, 'means': '뜻', 'why': '이유 두 문장', 'target': [{'ticker': t, 'pct': w, 'fit': FIT} for t, w in NEW.items()],
       'stocks': [{'ticker': t, 'why': WHY} for t in NEW], 'split': [], 'turned': '회사가 한 해 전망을 낮춘 것을 듣고 바꿨습니다.', 'fit': {'ok': '모름', 'line': 'ㅎ'}, 'confidence': 55, 'review': REV, 'trades': TR,
       'pitch': {'need': '이 계좌의 목표에 닿으려면 이익이 빨리 느는 회사가 필요합니다', 'points': ['매출이 한 해 30% 늘었습니다', '빚보다 현금이 많아 버틸 힘이 있습니다'], 'cost': '한 해에 30% 넘게 빠질 수 있습니다'},
       'wrong_before': {'AAA': {'was': '한 해 매출 전망이 지켜진다고 봄', 'fact': '회사가 한 해 매출 전망을 스스로 낮춤', 'src': 'https://x.y'}}}
NO = [{'who': '아스트라', 'on': 'AAA를 파는 것', 'ours': '전부 판다', 'say': '한 분기 더 본다', 'why': '재고가 줄면 다음 분기에 돌아설 수 있다고 봤습니다.', 'not_taken': '회사가 스스로 한 해 전망을 낮춰 기다릴 이유가 사라졌습니다.'}]
STAY = {'account': 'a1', 'result': '그대로', 'why': '아직 이유가 살아 있음', 'trades': TR}


def fake(system, data, turns, web=0, top=0):
    """첫 답은 일부러 틀리게 내고, 까닭을 받으면 고친다."""
    m = ask()
    if web:
        WEB.append(data)
        assert not any(w in system + data + ''.join(turns) for w in ('계좌', '비중', 'a1', '추천')), '밖을 찾는 쪽에 계좌 이야기가 보임'
        return '공시로 확인함', {'model': 'claude-opus-5-6', 'usd': 0.1}
    GOT.append((m['step'], len(turns), web))
    again = len(turns) > 1
    if m['step'] == '의견':
        assert '아스트라' not in turns[0], '첫 의견에 다른 의견이 보임'
        j = {'sha': m['sha'], 'accounts': [STAY if again else {**STAY, 'trades': []}]}
    elif m['step'] == '초안':
        assert '한 분기 더' in turns[0], '아스트라의 의견이 안 보임'
        j = {'sha': m['sha'], 'accounts': [{**ROW, 'split': NO} if again else ROW]}
    elif m['step'] == '결정':
        assert '너무 이르다' in turns[0], '검토가 안 보임'
        j = {'sha': m['sha'], 'accounts': [{**ROW, 'split': NO, 'why': '검토를 읽고도 그대로 정한 이유'}]}
    else:
        j = {'headline': '다섯 회사를 고르게 담습니다', 'verdict': '조심', 'changed': '한 곳을 바꿨습니다', 'me': '뒤바꾼 비중 35%', 'watch': [], 'target': '훔친 칸',
             'stocks': [{'ticker': t, 'name': t, 'call': '매수', 'line': '한 줄', 'me': '담습니다' if again else '35%까지 담습니다', 'next_check': '실적'} for t in NEW]}
    return '앞말\n' + json.dumps(j, ensure_ascii=False) + '\n뒷말', {'model': 'claude-opus-5-6', 'usd': 0.5, 'sec': 1, 'in': 1, 'out': 1}


AI.opus = fake
q = lambda n=0: AI.q_path(L, ask()['ids']['gpt'], n)      # noqa: E731


def astra(n, j):
    """서버 daily-ask가 하는 일."""
    AI.put(q(n)[:-3] + '.답.md', '<!-- 답한 계정: 아스트라2 -->\n' + json.dumps(j, ensure_ascii=False))


ok('열린 회의가 있으면 할 일이 있음', AI.todo(L, T0))
AI.run(L, H, at(12, 9, 5))
ok('아스트라에게 묻고 오퍼스의 첫 의견을 적음', os.path.exists(q()) and B.load(mp('seat_opus.json'))['by'] == 'claude-opus-5-6' and GOT == [('의견', 1, 0), ('의견', 3, 0)], GOT)
ok('답을 기다리는 동안에는 할 일이 없음', not AI.todo(L, at(12, 9, 10)))
A1 = {'sha': ask()['sha'], 'accounts': [{'account': 'a1', 'result': '그대로', 'why': '한 분기 더 본다', 'p_not_hold': {'AAA': 20}, 'trades': TR}]}
astra(0, {**A1, 'accounts': [{**A1['accounts'][0], 'trades': []}]})
AI.run(L, H, at(12, 9, 20))
ok('모자란 답은 까닭을 붙여 다시 물음', os.path.exists(q(1)) and '빠진 것을 채워' in open(q(1)).read() and not glob.glob(L + '/wealth/council-out/*'))
astra(1, A1)
AI.run(L, H, at(12, 9, 30))
ok('답한 계정을 적어 회의로 옮김', B.load(glob.glob(L + '/wealth/council-out/*')[0])['by'] == '아스트라2')
ok('초안으로', W.tick(L, H, at(12, 9, 35)) == ['초안'])
ok('자료만 보고 낸 의견은 늦게 적어도 표시하지 않음', 'late' not in B.load(mp('first_opus.json')))
AI.run(L, H, at(12, 9, 40))
ok('다른 의견을 적지 않은 초안은 고쳐서 냄', GOT[-2:] == [('초안', 1, 0), ('초안', 3, 0)] and len(WEB) <= 1 and W.tick(L, H, at(12, 9, 45)) == ['검토'], B.load(mp('errors.json')))
AI.run(L, H, at(12, 9, 50))
ok('검토를 부탁함', os.path.exists(q()) and 'review1' in q())
astra(0, {'sha': ask()['review_sha'], 'accounts': [{'account': 'a1', 'ok': '반대', 'against': '너무 이르다', 'why': '숫자가 부족함'}]})
AI.run(L, H, at(12, 9, 55))
ok('반대면 결정으로', W.tick(L, H, at(12, 10)) == ['결정'])
AI.run(L, H, at(12, 10, 5))
ok('비중은 그대로 두고 이유만 적은 결정은 바로 반영', W.tick(L, H, at(12, 10, 10)) == ['반영'], B.load(mp('errors.json')))
AI.run(L, H, at(12, 10, 15))
f = sorted(glob.glob(L + '/wealth/judgments/a1/*.json'))[-1]
j, sk = B.load(f), B.load(mp('new_a1.json'))
ok('추천에 없는 비중을 쓴 화면 글은 고치고, 뼈대는 한 칸도 바뀌지 않음', GOT[-1][:2] == ('반영', 3) and j['me'].count('20%') == 5 and '35' not in j['me'] and all(j.get(k) == sk.get(k) for k in A.SAME) and A.why_of(j) == A.why_of(sk) and j['stocks'][0]['line'] == '한 줄')
ok('기록까지 끝남', W.tick(L, H, at(12, 10, 20)) == ['끝'] and len(A.read_log(L)[0]) == 2 and not A.meetings(L), B.load(W.p(L, 'held.json')))
ok('쓴 돈을 적음', abs(AI.spent(L, key) - 0.5 * len(GOT) - 0.1 * len(WEB)) < 1e-6 and not AI.todo(L, at(12, 11)))

L, H = world()
key = scan(L, H, T0, [E1])


def broken(*a, **k):
    raise AI.No('통로 503')


AI.opus = broken
AI.run(L, H, at(12, 9, 5))
AI.run(L, H, at(12, 9, 6))
ok('못 받으면 바로 되풀이하지 않고 쉬었다 부름', B.load(mp('ai.json'))['fails'] == 1 and not AI.todo(L, at(12, 9, 7)) and AI.todo(L, at(12, 9, 25)))
for i in range(5):
    AI.run(L, H, at(13 + i, 9))
ok('네 번 못 받으면 그만 부름', B.load(mp('ai.json'))['fails'] == AI.FAILS and not AI.todo(L, at(20, 9)))
B.write(mp('ai.json'), {})
B.append_jsonl(W.p(L, 'ai.jsonl'), {'at': at(20, 8).isoformat(), 'meet': key, 'usd': AI.MEET_USD})
was, hit = AI.opus, []
AI.opus = lambda *a, **k: hit.append(1)
AI.run(L, H, at(20, 9))
ok('회의 하나의 돈을 다 쓰면 부르지 않고 다음 날까지 쉼', not hit and not AI.todo(L, at(20, 10)) and B.load(mp('ai.json'))['fails'] == 0)
AI.opus = was
B.write(H + '/core/wealth/acct_gate.json', {'open': True, 'paused': True})
AI.opus = fake
n0 = len(GOT)
AI.run(L, H, at(21, 9))
ok('멈춤 칸이 켜지면 아무것도 부르지 않음', len(GOT) == n0)

# 잠정 추천은 그대로 두자고 해도 같은 비중으로 확정해 기록한다
L, H = world()
r = A.read_log(L)[0][0]
r['pending'] = '네온'
r['sha'] = A.sha(r)
os.remove(W.p(L, 'log.jsonl'))
B.append_jsonl(W.p(L, 'log.jsonl'), r)
key = scan(L, H, T0, [E1])
SAME_W = {**ROW, 'target': [{'ticker': t, 'pct': 20, 'fit': FIT} for t in W5], 'stocks': [{'ticker': t, 'why': WHY} for t in W5], 'cause': {**ROW['cause'], 'kind': '정기 회의'}}
SAME_W.pop('wrong_before'), SAME_W.pop('turned')


def soft(system, data, turns, web=0, top=0):
    m = ask()
    if web:
        return 'ㄱ', {'model': 'claude-opus-5-6', 'usd': 0.1}
    if m['step'] == '의견':
        x = STAY
    elif m['step'] == '초안':
        assert '확정함' in turns[0]
        x = {**SAME_W, 'result': '바꿈' if len(turns) > 1 else '그대로'}
    else:
        j = {'headline': '다섯 회사를 고르게', 'verdict': '조심', 'changed': '비중은 그대로 확정했습니다', 'me': '모두 20%', 'watch': [], 'stocks': [{'ticker': t, 'name': t, 'call': '매수', 'line': '한 줄', 'me': '담습니다', 'next_check': '실적'} for t in W5]}
        return json.dumps(j, ensure_ascii=False), {'model': 'claude-opus-5-6', 'usd': 0.1}
    return json.dumps({'sha': m['sha'], 'accounts': [x]}, ensure_ascii=False), {'model': 'claude-opus-5-6', 'usd': 0.1}


AI.opus = soft
AI.run(L, H, at(12, 9, 5))
astra(0, {**A1, 'sha': ask()['sha']})
AI.run(L, H, at(12, 9, 10))
W.tick(L, H, at(12, 9, 15))
AI.run(L, H, at(12, 9, 20))
ok('둘 다 그대로 두자고 했으면 갈린 의견으로 치지 않고 확정 검토로', W.tick(L, H, at(12, 9, 25)) == ['검토'], B.load(mp('errors.json')) or B.load(mp('ai.json')))
AI.run(L, H, at(12, 9, 30))
astra(0, {'sha': ask()['review_sha'], 'accounts': [{'account': 'a1', 'ok': '찬성', 'against': '걱정', 'why': '숫자가 맞음'}]})
AI.run(L, H, at(12, 9, 35))
ok('찬성이면 반영', W.tick(L, H, at(12, 9, 40)) == ['반영'])
AI.run(L, H, at(12, 9, 45))
W.tick(L, H, at(12, 9, 50))
g = A.read_log(L)[0]
ok('잠정이 아닌 추천으로 기록됨', len(g) == 2 and not g[1].get('pending') and g[1]['rows'] == g[0]['rows'] or len(g) == 2 and {x['t']: x['w'] for x in g[1]['rows']} == {t: 20 for t in W5}, B.load(W.p(L, 'held.json')))

CAP_ = min(AI.MEET_USD, AI.DAY_USD)
# 돈과 겹침, 모양이 틀린 답
m = {'key': 'k', 'step': '의견'}
L2 = tempfile.mkdtemp()
os.makedirs(L2 + '/wealth/acct')
AI.note(L2, m, 'a1', {'usd': CAP_ - 1}, T0)
one_ = AI.hold(L2, m, 'a1', 0.6, T0)
try:
    AI.hold(L2, m, 'a2', 0.6, T0)
    both = True
except AI.Poor:
    both = False
ok('나란히 부를 때 둘이 합쳐 한도를 넘으면 하나는 부르지 않음', not both)
os.remove(L2 + '/wealth/acct/ai.jsonl')
ok('작업이 끊겨 장부에 못 올려도 떼어 둔 돈을 기억함', abs(AI.spent(L2, 'k') - CAP_ + 0.4) < 1e-6)
AI.note(L2, m, 'a1', {'usd': 0.1}, T0, id=one_)
ok('쓴 양을 받으면 그만큼만 남김', abs(AI.spent(L2, 'k') - CAP_ + 0.9) < 1e-6)
AI.fail(L2, m, '돈', T0, poor=True)
ok('돈이 모자란 것은 실패로 세지 않고 다음 날 다시', AI.box(L2, m)['fails'] == 0 and not AI.ready(L2, m, T0) and AI.ready(L2, m, T0 + AI.dt.timedelta(days=1, hours=2)))
import fcntl
with open(os.path.join(tempfile.gettempdir(), 'wealth-acct-ai.lock'), 'a') as lf:
    fcntl.flock(lf, fcntl.LOCK_EX)
    real, AI._run, hit = AI._run, lambda *a: hit.append(1), []
    AI.run(L, H, T0)
    AI._run = real
ok('다른 차례가 돌고 있으면 쉼', not hit)
L, H = world()
key = scan(L, H, T0, [E1])
AI.opus = lambda *a, **k: (_ for _ in ()).throw(AI.No('쉼'))
AI.run(L, H, at(12, 9, 5))
astra(0, {**A1, 'sha': ask()['sha'], 'accounts': [{**A1['accounts'][0], 'ours': 5}]})
AI.run(L, H, at(12, 9, 6))
rid = ask()['ids']['gpt']
ok('모양이 틀린 아스트라 답은 돌려보내고 다시 물음', os.path.exists(AI.q_path(L, rid)[:-3] + '.버림.txt') and os.path.exists(AI.q_path(L, rid, 1)))
os.remove(AI.q_path(L, rid, 1))
AI.run(L, H, at(12, 9, 7))
ok('돌려보낸 뒤 다시 묻지 못했으면 다음 차례에 물음', os.path.exists(AI.q_path(L, rid, 1)))

# 꼭 있어야 할 자료를 못 읽으면 회의를 열지 않고, 서른여섯 시간 안에 못 끝낸 회의는 보류로 닫는다
L, H = world()
c, f_ = ctx(L, T0), facts(T0, E1)
ok('자료를 못 읽은 차례에는 신호만 적고 회의를 열지 않음', W.scan(L, H, T0, ctx=c, facts=f_, board={}, inside=SP, wait=True) is None and not A.meetings(L) and any(e['state'] == '대기' for e in B.load(W.p(L, 'queue.json'))['items'].values()))
key = scan(L, H, T0, [E1])
W.tick(L, H, T0 + AI.dt.timedelta(hours=35))
was = bool(A.meetings(L))
W.tick(L, H, T0 + AI.dt.timedelta(hours=37))
ok('너무 오래 못 끝낸 회의는 보류로 닫고 앞 추천을 둠', was and not A.meetings(L) and B.load(mp('applied.json'))['results'] == {'a1': '보류'} and len(A.read_log(L)[0]) == 1)
doss = {'ours': {'stocks': {'AAA': {'radar': {'fq': 'FY2026Q3'}}}}, 'accounts': {'a1': {'가족': '비밀'}}}
B.write(W.p(L2, 'meet', 'k', 'dossier.json'), doss)
AI.opus, WEB[:], ask = fake, [], lambda: m
os.remove(AI.LOG)
ok('밖에서 확인하는 일에는 회사 숫자만 주고 한 번만 부름', AI.look_up(L2, m, T0) == AI.look_up(L2, m, T0) == '공시로 확인함' and len(WEB) == 1 and '비밀' not in WEB[0])
ok('지난 석 달 공시 목록을 함께 주고 경영진, 인수, 조사, 증자를 묻게 함', '경영진이나 이사 바뀜' in WEB[0])
AI.filings = lambda ts, now: {'AAA': '공시 목록을 읽지 못함(OSError)'}
os.remove(W.p(L2, 'meet', 'k', 'web.json'))
for f9 in (AI.LOG, W.p(L2, 'ai.jsonl')):
    if os.path.exists(f9):
        os.remove(f9)
ok('공시를 못 받은 종목은 소식이 없다는 뜻이 아니라고 적음', '받지 못한 종목: AAA' in AI.look_up(L2, m, T0))
os.remove(W.p(L2, 'meet', 'k', 'web.json'))
AI.filings, AI.opus = lambda ts, now: {}, broken
ok('밖을 찾지 못하고 공시 답에서 종목이 빠져도 못 받았다고 남김', all(x in AI.look_up(L2, m, T0) for x in ('확인하지 못함', '받지 못한 종목: AAA')))
os.remove(W.p(L2, 'meet', 'k', 'web.json'))
AI.filings, AI.opus = lambda ts, now: {'AAA': ['ㄱ', '이보다 앞선 10건은 줄임']}, fake
ok('공시를 줄여 본 것도 회의 자료에 남김', '다 보지 못한 종목: AAA' in AI.look_up(L2, m, T0))
# 공시 목록: 번호를 못 찾음, 분기 보고서뿐, 칸 길이가 다름, 서른 건 넘음
import types
REC = lambda f, n, cut=0: {'filings': {'recent': {'filingDate': ['2027-01-05'] * n, 'form': [f] * n, 'items': ['5.02'] * n, 'accessionNumber': ['1-2-3'] * n, 'primaryDocument': ['a.htm'] * (n - cut)}}}      # noqa: E731
DOC = {'1': REC('10-Q', 2), '2': REC('8-K', 3, 1), '3': REC('8-K', 40), '4': REC('8-K', 1), '5': REC('F-3', 1)}
sys.modules['filings_pull'] = types.SimpleNamespace(cik_map=lambda f: {'Q': '1', 'BAD': '2', 'MANY': '3', 'ONE': '4', 'F3': '5'}, sec_sym=lambda t: t, shared=lambda u, s: DOC[u.split('CIK')[1][:-5]])
g = real_filings(['Q', 'BAD', 'MANY', 'ONE', 'NONE', 'F3'], T0)
ok('공시를 못 찾은 것, 수시 공시가 없는 것, 잘린 것을 가려 적음', '찾지 못함' in g['NONE'] and '분기와 연간 보고서는' in g['Q'] and '읽지 못함' in g['BAD'] and len(g['MANY']) == 31 and '10건은 줄임' in g['MANY'][-1] and len(g['ONE']) == 1 and isinstance(g['F3'], list) and '경영진' in g['ONE'][0], g)

# 늦게 온 옛 답이 있으면 새로 묻지 않고 먼저 받는다
m9 = {'step': '의견', 'ids': {'gpt': 'new'}, 'old': {'gpt': ['old']}}
AI.put(AI.q_path(L2, 'old'), 'ㄱ')
AI.put(AI.q_path(L2, 'old')[:-3] + '.답.md', 'ㄴ')
ok('받을 답이 먼저', [x[0] for x in AI.astra_jobs(L2, m9)] == ['받기', '묻기'], AI.astra_jobs(L2, m9))

L, H = world()
key = scan(L, H, T0, [E1])
ask = lambda: B.load(W.p(L, 'meet', key, 'ask.json'))      # noqa: E731
mm = ask()
mm['old'] = {'gpt': [mm['ids']['gpt'] + '-old']}
for r9, x9 in ((mm['ids']['gpt'], {**A1['accounts'][0], 'trades': []}), (mm['old']['gpt'][0], A1['accounts'][0])):
    AI.put(AI.q_path(L, r9), 'ㄱ')
    AI.put(AI.q_path(L, r9)[:-3] + '.답.md', json.dumps({'sha': mm['sha'], 'accounts': [x9]}, ensure_ascii=False))
AI.astra(L, mm, at(12, 9, 5))
ok('새 답이 틀려도 옛 답이 맞으면 다시 묻지 않음', not os.path.exists(AI.q_path(L, mm['ids']['gpt'], 1)) and len(glob.glob(L + '/wealth/council-out/*-old.gpt.json')) == 1)

# 검토를 다 쓴 뒤에는 마지막으로 검토받은 비중과 이유만 받아들인다
L, H = world()
key = scan(L, H, T0, [E1])
ask = lambda: B.load(W.p(L, 'meet', key, 'ask.json'))      # noqa: E731
seen = {**ROW, 'split': []}
bad_ = {**ROW, 'split': NO, 'why': '다시 고친 이유', 'stocks': [{'ticker': t, 'why': {**WHY, 'sell': '다른 때'}} for t in NEW]}
B.write(mp('draft-r3.json'), {'sha': ask()['sha'], 'accounts': [seen]})
B.write(mp('decision-r3.json'), {'sha': ask()['sha'], 'accounts': [bad_]})
B.write(mp('review.json'), {'accounts': [{'account': 'a1', 'ok': '반대', 'against': '너무 이르다', 'why': '숫자가 부족함'}]})
B.write(mp('errors.json'), {'file': 'decision-r3.json', 'errors': ['세 번 고쳐도 합의한 비중이 없음']})
B.write(mp('seat_astra.json'), {'accounts': [A1['accounts'][0]]})
B.write(mp('web.json'), {'text': 'ㄱ'})
m = {**ask(), 'step': '결정', 'round': 3, 'stops': 1, 'stopped': A.digest(B.load(mp('decision-r3.json')))}
B.write(mp('ask.json'), m)
said_ = []


def last(system, data, turns, web=0, top=0):
    said_.append(turns)
    x = bad_ if len(turns) == 1 else {**seen, 'split': NO}
    return json.dumps({'sha': m['sha'], 'accounts': [x]}, ensure_ascii=False), {'model': 'claude-opus-5-6', 'usd': 0.1}


AI.opus = last
AI.settle(L, H, m, at(12, 10))
out_ = B.load(mp('decision-r3.json'))['accounts'][0]
ok('검토를 다 쓴 뒤 비중이나 이유를 또 고치면 돌려보내고, 검토받은 그대로면 받음', len(said_) == 2 and '다른 때' not in said_[0][0] and '마지막으로 검토한' in said_[1][-1] and W.changing({'accounts': [out_]}) == W.changing({'accounts': [seen]}) and out_['split'] == NO, [t[-1][-300:] for t in said_])
print(f'회의 AI 담당 시험 {n_}개 통과')
