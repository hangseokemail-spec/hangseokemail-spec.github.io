"""텔레그램 문 시험. python3 core/notify/test_gate.py (보내지 않음). 새 작업이 문을 비켜 텔레그램을 직접 부르면 여기서 걸린다(깃허브 작업 notify-gate)."""
import datetime as dt, json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
D = tempfile.mkdtemp()
os.makedirs(D + '/radar-data')
os.environ['NOTIFY_STATE'] = D
os.environ.pop('TELEGRAM_BOT_TOKEN', None)
sys.path[:0] = [HERE, os.path.join(HUB, 'core', 'wealth')]
import gate, outage, outside, send, tell, union_relay as R  # noqa: E401,E402

OUT = []
gate.wire = lambda t, quiet=False: OUT.append(t) or 'ok'
notes = lambda: [json.loads(x)['text'] for x in open(D + '/radar-data/workroom/notes.jsonl', encoding='utf-8')]  # noqa: E731
n = 0


def ok(c, what):
    global n
    n += 1
    if not c:
        sys.exit(f'틀림: {what}\n' + '\n---\n'.join(OUT[-3:]))


# 1. 저장소 어디에도 문을 비켜 가는 길이 없다
ALLOW = {'core/notify/gate.py', 'core/notify/test_gate.py',
         'core/runner/keyhealth.py',                       # getMe로 열쇠가 사는지만 봄
         'core/notify/union_relay.py',                     # getMe, getChatMember만. 글은 bot()이 문으로 넘김
         'core/pb/telegram.py', 'core/pb/test_pb.py',      # 석스님이 물으실 때만 답하던 통합 PB 봇. 서버에 깔려 있지 않음(12/31 확인)
         'core/notify/union_listen.py',                    # union_relay.bot으로만 보냄(문을 거침)
         'core/notify/morning_brief.py',                   # 설명 글에만 나옴
         'core/ops/rehearsal.py'}
hits = []
for f in subprocess.run(['git', '-C', HUB, 'grep', '-lE', r'api\.telegram\.org|seoks-notify|sendMessage\b', '--', '*.py', '*.sh', '*.js', '*.mjs', '*.yml', 'core/runner/jobs.json'], capture_output=True, text=True).stdout.split():
    if f in ALLOW:
        continue
    s = open(os.path.join(HUB, f), encoding='utf-8').read()
    if f.endswith('jobs.json'):
        s = '\n'.join(str(j.get('cmd')) for j in json.loads(s)['jobs'])
    s = s.replace('chrome.runtime.sendMessage', '')
    if re.search(r'api\.telegram\.org|seoks-notify|sendMessage', s) and not f.startswith(('.claude/', 'node_modules/')):
        hits.append(f)
ok(not hits, f'텔레그램을 직접 부르는 곳: {hits}. core/notify/gate.py의 post나 outage를 쓰세요')
ok(R.bot('sendMessage', chat_id='1', text='배정: 아무 일')['ok'] and not OUT, '연합 중계도 문을 거침')

# 2. 세 종류만, 칸이 차야
for t in ('작업이 끝났어요', '# 답 · 물어보신 것', '종류: 공지\n무엇: 가', '종류: 승인\n무엇: 가\n왜: 나'):
    ok(send.send(t).startswith(gate.HELD) and not OUT, t)
ok('작업이 끝났어요' in notes(), '빠진 글은 상황실에')
ok(gate.post('승인', 'x', {'무엇': '가', '왜': 'https://a.b', '승인하면': '다', '추천': '라'}) == gate.HELD and not OUT, '링크만 있는 칸은 빈 칸')
for k, f in gate.SAMPLE:
    ok(gate.post(k, 's', f) == 'ok' and all(str(v).split('\n')[0] in OUT[-1] for v in f.values()), k)
    ok(gate.post(k, 's', f) == '이미 보냄' and len(OUT) <= 3, '같은 열쇠는 한 번')
ok(not any('가온반도체' in x for x in notes()), '종목은 상황실 기록에 남지 않음')
ok('급함' not in (send.send('급함: 즉시\n종류: 고장\n열쇠: q\n무엇: 가\n영향: 나\n이어진 줄\n하는 중: 다\n하실 일: 라') and OUT[-1]) and '나\n이어진 줄' in OUT[-1], '이어지는 줄')
os.environ.update(TELEGRAM_BOT_TOKEN='x', TELEGRAM_CHAT_ID='-100123')
ok(gate._wire('가').startswith('실패'), '여럿이 보는 방으로는 안 나감')
os.environ.pop('TELEGRAM_BOT_TOKEN')

# 3. 고장: 이어질 때 한 번, 풀리면 한 번, 스스로 돌아오면 상황실만
OUT.clear()
F = {'무엇': '레이더 앱이 열리지 않습니다', '영향': '가', '하는 중': '나', '하실 일': '다'}
row = lambda k, s, need=3: (k, s, need, dict(F, 무엇=k + ' 앱이 열리지 않습니다'))  # noqa: E731
w = {}
for s in (False, False, True):
    outage.tick([row('app-a', s)], w)
ok(not OUT and any('스스로 돌아옴' in x for x in notes()), '잠깐은 상황실만')
for s in (False,) * 6 + (None, True, True):
    outage.tick([row('app-a', s)], w)
ok(len(OUT) == 2 and OUT[0].startswith('[고장]') and OUT[1].startswith('[풀렸습니다]'), '한 번, 풀리면 한 번')
for s in (False,) * 4 + (True,) * 2:
    outage.tick([row(f'app-{i}', s) for i in range(9)], w)
ok(len(OUT) == 4 and '9개' in OUT[2], '여럿이면 한 통으로')
for s in (False,) * 3:
    outage.tick([row('app-a', s)], w)
ok(len(OUT) == 5, '다시 나면 다시 알림')
gate.wire = lambda t, quiet=False: '실패: 시험'
ok(outage.tick([row('job-z', False, 1)], w) == 1, '못 보내면 실패로')
gate.wire = lambda t, quiet=False: OUT.append(t) or 'ok'
outage.tick([row('job-z', False, 1)], w)
ok('job-z' in OUT[-1], '못 보낸 고장은 다음 회차에')
t = dt.datetime(2027, 1, 2, 7, 6, tzinfo=gate.KST)
P = {'json': D + '/d.json', 'key': 'date', 'due': '07:05', 'from': '2027-01-01'}
json.dump({'date': '2027-01-01'}, open(D + '/d.json', 'w'))
ok(outage.product(P, t, D) is False and outage.product(P, t.replace(hour=6), D) is None, '때가 지나야 안 나온 것')
json.dump({'date': '2027-01-02'}, open(D + '/d.json', 'w'))
ok(outage.product(P, t, D) is True, '나왔음')
json.dump({'jobs': {'backup-repos': {'last_ok': '2026-12-29T03:00:00+09:00'}}}, open(D + '/state-slow.json', 'w'))
got = {k: s for k, s, *_ in outage.look(HUB, D, json.load(open(HERE + '/outages.json')), t, lambda u: True, 96)}
ok(got['job-backup-repos'] is False and got['disk'] is False and got['app-home'] and got['job-deploy-site'] is None, str(got))
jobs = {j['name'] for j in json.load(open(HUB + '/core/runner/jobs.json'))['jobs'] if j.get('enabled', True)}
ok(all(j['job'] in jobs for j in json.load(open(HERE + '/outages.json'))['jobs']), '지켜보는 작업이 켜져 있음')

# 3-1. AI 키와 연산(ai_watch)
import ai_watch as W  # noqa: E402
t = dt.datetime(2026, 12, 31, 20, 30, tzinfo=gate.KST)
G = lambda *x: {'at': t.isoformat(), 'items': list(x)}  # noqa: E731
kr = lambda H, g, at=t: {k: (s, f) for k, s, _, f in W.key_rows(H, g, at)}  # noqa: E731
H = {'ANTHROPIC_API_KEY': {'status': 'blocked', 'why': '이번 달 사용 한도 도달', 'until': '2027-01-01T09:00+09:00'}, 'ANTHROPIC_API_KEY_B': {'status': 'bad', 'why': '키 무효(401)'}, 'OPENAI_API_KEY': {'status': 'ok'}}
r = kr(H, {})
ok(r['key-claude-a'][0] is False and '1월 1일 09:00' in r['key-claude-a'][1]['하실 일'] and 'ANTHROPIC_API_KEY_B' in r['key-claude-b'][1]['하실 일'], str(r))
ok(r['key-openai'][0] is True and r['key-google'][0] is None, '모르면 None')
ok(kr(H, {}, t + dt.timedelta(hours=13))['key-claude-a'][0] is None, '풀릴 때가 지나면 다시 물을 때까지 모름')
r = kr(H, G({'id': 'openai', 'usable': False, 'note': '크레딧이나 할당량이 모자란다고 함', 'left': 5, 'given': 90}))
ok(r['key-openai'][0] is False and '채울지' in r['key-openai'][1]['하실 일'] and r['credit-openai'][0] is False, str(r))
ok(kr(H, G({'id': 'openai', 'usable': False, 'note': '통로 한도에 닿음', 'left': 80, 'given': 90}))['key-openai'][0] is True, '우리가 정한 한도는 고장이 아님')
use = lambda left, **k: {'ais': [{'id': 'neon', 'at': t.isoformat(), 'windows': [{'name': '주간', 'left_pct': left, 'reset': '2027-01-03T08:29:00+09:00'}], **k}]}  # noqa: E731
ur = lambda d, at=t: {k: s for k, s, *_ in W.usage_rows([d], at)}  # noqa: E731
ok([ur(use(x))['usage-neon'] for x in (9, 12, 15)] == [False, None, True] and ur(use(3), t + dt.timedelta(days=4))['usage-neon'] is None, '10% 아래, 15%에서 풀림, 다시 찬 뒤 옛 값은 모름')
ok(ur(use(50, miss={'why': 'codex가 한도를 주지 않음(로그인 확인)'}))['login-neon'] is False and ur(use(50))['login-neon'] is True, '로그인')
OUT.clear()
first, w2 = [('key-x', False, 1, r['key-openai'][1])], {}
outage.tick(first, w2); outage.tick(first, w2)
ok(not OUT, '처음부터 막혀 있던 AI는 보내지 않음')
outage.tick([('key-y', False, 1, r['key-openai'][1])] + first, w2)
ok(len(OUT) == 1, '새로 막힌 것은 한 번')
outage.tick([('key-x', True, 1, r['key-openai'][1])], w2)
ok(len(OUT) == 2 and '풀렸습니다' in OUT[1], '풀리면 한 번')
ok(all(not gate.lacks('고장', f) for _, _, _, f in W.key_rows(H, {}, t) + W.usage_rows([use(3)], t)), '칸이 다 참')

# 4. 서버 밖
m = lambda x: dt.datetime(2026, 12, 31, 0, 0, tzinfo=dt.timezone.utc) + dt.timedelta(minutes=x)  # noqa: E731
v = [outside.verdict([m(0), m(5)] + ([m(100)] if x >= 100 else []), m(x - 7), m(x)) for x in range(10, 130, 7)]
ok([x for x in v if x] == ['멈춤', '풀림'], str(v))
ok(outside.verdict([m(0)], m(5), m(400)) == '멈춤' and outside.verdict([], None, m(400)) == '멈춤', '드물게 깨어나도')

# 5. 하실 일
OUT.clear()
T = D + '/todo.json'
put = lambda *x: json.dump({'items': [{'id': i, 't': i + ' 하기', 'at': '1', 'why': '까닭글', 'then': '달라짐글', 'rec': '추천글'} for i in x]}, open(T, 'w'))  # noqa: E731
put('a'); gate.todo(T); ok(not OUT, '처음 있던 줄은 본 것')
put('a', 'b'); gate.todo(T); gate.todo(T)
ok(len(OUT) == 1 and all(x in OUT[0] for x in ('b 하기', '까닭글', '달라짐글', '추천글')), '새 줄만 한 번')

# 5-1. 그날만 보이는 일: 그때가 되어야 한 번, 마감 한 시간 전에 한 번 더
OUT.clear()
real, clock = gate.now, lambda s: setattr(gate, 'now', lambda: dt.datetime.fromisoformat('2027-01-' + s + ':00+09:00'))
row = lambda i, **k: {'id': i, 't': i + ' 글 (1월 3일 14:00까지)', 'at': '2027-01-01T12:00:00+09:00', 'why': '까', 'then': '달', 'rec': '추', 'show': '2027-01-03T09:00:00+09:00', 'until': '2027-01-03T14:00:00+09:00', **k}  # noqa: E731
save = lambda *x: json.dump({'items': list(x)}, open(T, 'w'))  # noqa: E731
save({'id': 'p', 't': 'p', 'at': '1'}); clock('01T12:00'); gate.todo(T); OUT.clear()
save(row('p'), row('q')); gate.todo(T); clock('03T08:45'); gate.todo(T); ok(not OUT, '그날 아침 전에는 조용')
clock('03T09:00'); gate.todo(T); clock('03T12:45'); gate.todo(T); ok(len(OUT) == 2 and '1월 3일 14:00까지' in OUT[0], '그때 하나씩(전에 알린 번호도 날을 옮기면 다시)')
bd = os.path.join(gate.sdir(), 'radar-data', 'workroom-beats'); os.makedirs(bd, exist_ok=True)
json.dump({'q': '2027-01-03T10:00:00+09:00'}, open(bd + '/todo-done.json', 'w'))
clock('03T13:00'); gate.todo(T); clock('03T13:15'); gate.todo(T); ok(len(OUT) == 3 and '한 시간 남았습니다. p 글' in OUT[2], '누르신 것은 빼고 한 번만 더')
save(row('p'), row('r')); clock('03T13:30'); gate.todo(T); clock('03T13:45'); gate.todo(T); ok(len(OUT) == 4, '늦게 된 글은 바로 한 번만')
save(); clock('03T13:50'); gate.todo(T); clock('03T14:15'); gate.todo(T); ok(len(OUT) == 4, '답하시면 조용')
save(dict(row('s'), tel=False)); clock('03T13:55'); gate.todo(T); ok(len(OUT) == 4, '상황실에만 두는 줄은 텔레그램에 안 감')
gate.now = real

# 6. 자산관리사(지어낸 종목)
OUT.clear()
L = D + '/L'
os.makedirs(L + '/wealth/acct'), os.makedirs(L + '/wealth/db')
json.dump({'accounts': [{'id': 'a1', 'name': '보기 계좌'}]}, open(L + '/wealth/db/accounts.json', 'w'))
C = {'at': '1', 'kind': '바꿈', 'cause': {'line': '재고가 늘었습니다', 'num': '재고 41%', 'src': '3분기 보고서'}, 'why': '주문이 줄 수 있음', 'moves': [{'t': 'ZZA', 'name': '가온반도체', 'a': 12, 'b': 6}, {'t': 'ZZB', 'name': '나래전지', 'a': 0, 'b': 5.5}, {'t': 'ZZC', 'name': '그대로', 'a': 3, 'b': 3}], 'split': [{'who': '아스트라', 'say': '새 제품 재고'}]}
vw = lambda *c: json.dump({'accounts': {'a1': {'changes': list(c), 'rec': {'next': {'date': '1월 28일', 'what': '실적 발표'}}}}}, open(L + '/wealth/acct/view.json', 'w'))  # noqa: E731
vw(C); tell.run(L); ok(not OUT, '처음 있던 것은 본 것')
vw(C, dict(C, at='2'), dict(C, at='3', moves=[])); tell.run(L); tell.run(L)
ok(len(OUT) == 1 and all(x in OUT[0] for x in ('가온반도체 줄이기(12%에서 6%로)', '나래전지 새로 사기(5.5%)', '재고 41%', '새 제품 재고', '1월 28일 실적 발표', '보기 계좌')) and '그대로' not in OUT[0], '바뀐 것만 자세히')

# 7. 승인실 질문
q = {'id': '20261231-1', 'who': 'cb', 'q': '색을 고르기', 'why': '둘 다 됩니다', 'options': [{'k': 'A', 't': '살구'}, {'k': 'B', 't': '민트', 'rec': True}], 'state': 'open'}
ok(gate.post('승인', 'ask', R.ask_card(q)) == 'ok' and 'B. 민트' in OUT[-1] and '승인실' in OUT[-1] and '답장' not in OUT[-1], OUT[-1])
print('통과', n)
