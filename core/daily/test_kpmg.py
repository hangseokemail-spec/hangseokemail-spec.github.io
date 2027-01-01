"""python3 core/daily/test_kpmg.py  (가짜 사이트와 통로)"""
import contextlib, io, json, os, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, '../notify')]
os.environ['NOTIFY_STATE'] = tempfile.mkdtemp()
import gate, kpmg as K  # noqa: E401,E402
led = tempfile.mkdtemp(); B = f'{led}/{K.BOX}'; D = K.day(); sent, asks, banked = [], [], [True]
gate.wire = lambda t, quiet=False: sent.append(t) or 'ok'
U = lambda n: f'<loc>https://kpmg.com/kr/ko/insights/eri/2026/{n}.html</loc>'
old = [f'old-{i}' for i in range(120)]; site = {'map': old + ['new-1'], 'home': b''}
pdf = lambda n: f'%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj 2 0 obj<</Type/Pages/Count {n}/Kids[{"3 0 R " * n}]>>endobj 3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 300 200]>>endobj\ntrailer<</Root 1 0 R>>'.encode()
site['pdf'] = pdf(2); real = K.get
def get(u, top=0):
    if u.endswith('.xml'): return ''.join(map(U, site['map'])).encode()
    if u.endswith(('ko.html', 'insights.html')):
        if site['home'] is None: raise K.Shut('500')
        return site['home']
    if '.pdf' in u: return site['pdf']
    return '<meta property="og:title" content="새 리포트 &amp;&#10; 전망"/><a href="a.pdf.inline.pdf">a</a><a href=\'a.pdf.inline.pdf#p\'>b</a>'.encode()
K.get = get; K.bank = lambda f, c: banked[0]
ans = {'one': '한 문장', 'plain': '두 문장이다.', 'claims': [{'t': '주장', 'p': '1-2'}, {'t': '지어낸 쪽', 'p': '1-9999'}], 'nums': [{'n': '3%', 'what': 'w', 'who': 'x', 'p': '1-1'}], 'ask': ['물음'], 'us': '없음'}
def shut(t, p): raise K.Shut('통로 402')
def good(t, p): asks.append(len(p)); return '자 ' + json.dumps(dict(ans, claims=ans['claims'] + [{'t': '끝', 'p': p[-1][0]}]), ensure_ascii=False), 'm'
def seen(issue):
    with contextlib.redirect_stdout(io.StringIO()) as f: K.show(led, issue)
    return f.getvalue()
def card(i): return next(c for c in K.cards(led) if c['id'] == i)
def edit(i, **k): K.put(f'{B}/{i}.json', dict(K.load(f'{B}/{i}.json'), **k))
def wipe():
    for a, _, fs in os.walk(f'{B}/판정'): [os.remove(f'{a}/{f}') for f in fs]
K.put(f'{B}/목록.json', {'seen': {f'2026-{o}': 'x' for o in old}})
# 찾기와 읽기
K.sonnet = shut; assert K.todo(led) == 1 and K.run(led) == 1 and K.todo(led) == 1 and '못 읽음: 2026-new-1' in seen(D)
K.sonnet = lambda t, p: ('{"one":"a","plain":"b","claims":1,"nums":1}', 'm'); assert K.run(led) == 1                       # 틀린 칸에도 멈추지 않는다
banked[0] = False; K.sonnet = good; assert K.run(led) == 1 and K.todo(led) == 1 and asks == [2]
banked[0] = True; assert K.run(led) == 0 and K.todo(led) == 0 and asks == [2] and card('2026-new-1')['bank']                 # 보관만 다시, 읽기는 한 번
c = card('2026-new-1'); assert c['title'] == '새 리포트 & 전망' and c['pdf'] == ['https://kpmg.com/kr/ko/insights/eri/2026/a.pdf.inline.pdf'] and [x['p'] for x in c['claims']] == ['1-2', '1-2'] and c['state'] == '후보'
assert '지금은 없다' in seen(D) and '새 리포트 & 전망' in seen(K.day(1)) and '못 읽음' not in seen(D)                          # 내일 호부터
# 손으로 먼저 읽힌 것이 뒤에 사이트맵에 나와도 다시 읽거나 판정을 지우지 않는다
open(f'{B}/읽을것.txt', 'w').write(f'2026-old-3 참고 # 메모\n2026-hand {D}\n../../x\n'); assert K.todo(led) == 1 and K.run(led) == 0 and card('2026-old-3')['state'] == '참고' and K.todo(led) == 0
assert K.judge(led, '2026-hand', D, '실음', '좋은 글이 되어 실었다') == 0
s = K.load(f'{B}/목록.json'); s['day'] = ''; s['seen'].pop('2026-hand'); K.put(f'{B}/목록.json', s); site['map'] += ['hand', 'big']; site['pdf'] = pdf(100); n = len(asks)
assert K.run(led) == 0 and asks[n:] == [90, 10] and card('2026-hand')['picked'] == [D] and card('2026-hand')['state'] == '후보' and card('2026-big')['pages'] == 100 and [x['p'] for x in card('2026-big')['claims']][-1] == '1-100'
# 첫 화면이 안 열리거나 사이트맵이 짧아지면 본 것은 챙기되 끝난 날로 치지 않는다
s = K.load(f'{B}/목록.json'); s['day'] = ''; K.put(f'{B}/목록.json', s); site.update(home=None, pdf=pdf(1)); site['map'] += ['late']
assert K.run(led) == 1 and card('2026-late') and K.todo(led) == 1
site.update(home=b'', map=old[:5]); assert K.run(led) == 1 and K.todo(led) == 1
# 판정과 알림
for i in ('2026-big', '2026-late', '2026-hand'): edit(i, **{'from': K.day(3)})
assert K.tell(led) == 0 and not sent
edit('2026-new-1', **{'from': D}); K.tell(led); assert not sent                                                          # 오늘 판이 없으면 기다린다
K.put(f'{led}/daily/{D}.json', {'articles': [{'src': [{'t': 'x', 'u': c['url']}]}], 'res': []}); K.tell(led); assert not sent
K.put(f'{led}/daily/{D}.json', {'articles': [{'body': c['url'], 'src': []}]}); K.tell(led); K.tell(led); assert len(sent) == 1 and '까닭을 적지' in sent[0]
J = lambda d, w, y='국내 이야기뿐이라 미룬다': K.judge(led, '2026-new-1', d, w, y)
assert J(D, '미룸', '짧음') == 2 and J(K.day(-1), '뺌') == 2 and K.judge(led, '2026-old-3', D, '뺌', '국내 이야기뿐이라 뺀다') == 2 and K.judge(led, '../x', D, '뺌', '국내 이야기뿐이라 뺀다') == 2
assert J(D, '미룸') == 0 and K.tell(led) == 0 and K.tell(led) == 0 and len(sent) == 2 and '두 문장이다.' in sent[1] and '국내 이야기' in sent[1] and '미뤘습니다' in sent[1]
edit('2026-new-1', **{'from': K.day(-2)})
J(K.day(-1), '미룸'); assert card('2026-new-1')['state'] == '미룸'; J(K.day(-2), '미룸'); assert card('2026-new-1')['state'] == '뺌' and '2026-new-1' not in seen(D)
gate.wire = lambda t, quiet=False: '실패: 막힘'; assert K.tell(led) == 1                                                    # 못 보내면 다음 날 다시
gate.wire = lambda t, quiet=False: sent.append(t) or 'ok'; assert K.tell(led) == 0 and len(sent) == 3 and '세 번 견줬지만' in sent[2] and '석스뱅크' in sent[2]
K.put(f'{led}/daily/{D}.json', {'articles': [{'src': [{'u': c['url'] + '.bak'}]}]}); assert card('2026-new-1')['state'] == '뺌'          # 비슷한 주소는 실린 것이 아니다
K.put(f'{led}/daily/{D}.json', {'articles': [{'src': [{'u': c['url']}]}]}); assert card('2026-new-1')['state'] == '실음' and '2026-new-1' not in seen(K.day(1))      # 판정이 없거나 달라도 실린 글이 이긴다
K.put(f'{led}/daily/{D}.json', {'articles': []})
wipe(); edit('2026-new-1', **{'from': K.day(-7)}); assert card('2026-new-1')['state'] == '뺌' and '이레' in card('2026-new-1')['judged'][-1]['why']
# 후보 기간은 나오는 날로 센다. 싣기로 했다가 빠지면 알린다
wipe(); edit('2026-new-1', **{'from': K.day(-6)}); assert '번호 2026-new-1' in seen(D) and '번호 2026-new-1' not in seen(K.day(1)) and J(K.day(1), '미룸') == 2
n = len(sent); edit('2026-late', **{'from': D}); assert K.judge(led, '2026-late', D, '실음', '좋은 글이 되어 실었다') == 0; K.tell(led); assert any('마지막에 빠졌' in t for t in sent[n:])
# 없는 날짜와 빈 목록
bad_day = '2027-02-29'; open(f'{B}/읽을것.txt', 'a').write(f'2026-x {bad_day}\n'); assert '2026-x' not in K.wish(led) and K.show(led, bad_day) == 2 and J(bad_day, '뺌') == 2
edit('2026-big', **{'from': bad_day}); assert all(x['id'] != '2026-big' for x in K.cards(led)) and card('2026-new-1')
K.put(f'{B}/목록.json', {'seen': {}})
try: K.todo(led); raise AssertionError('빈 목록을 지나침')
except SystemExit: pass
# 뒤쪽 묶음: 부록뿐이어도 되고, 뒤에만 있는 미국 이야기도 남는다
parts = iter([dict(ans), dict(ans, claims=[], us='뒤에 나온 이야기')]); K.sonnet = lambda t, p: (json.dumps(next(parts), ensure_ascii=False), 'm')
x, _ = K.learn('t', [[('1-1', b''), ('1-2', b'')], [('1-3', b'')]]); assert x['us'] == '뒤에 나온 이야기' and len(x['claims']) == 1
# 바깥 주소
for u in ('http://kpmg.com/a', 'https://evil.com/a', 'https://kpmg.com@evil.com/', 'https://kpmg.com:8/a'):
    try: real(u); raise SystemExit('막지 못함 ' + u)
    except K.Shut: pass
print('통과')
