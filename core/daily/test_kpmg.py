"""python3 core/daily/test_kpmg.py  (가짜 사이트와 통로)"""
import json, os, subprocess, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, '../notify')]
os.environ['NOTIFY_STATE'] = tempfile.mkdtemp()
import gate, kpmg as K  # noqa: E401,E402
led = tempfile.mkdtemp(); B = f'{led}/{K.BOX}'; day = f'{K.now():%F}'; sent = []
gate.wire = lambda t, quiet=False: sent.append(t) or 'ok'
U = lambda n: f'<loc>https://kpmg.com/kr/ko/insights/eri/2026/{n}.html</loc>'
old = [f'old-{i}' for i in range(120)]; site = {'map': old + ['new-1']}
pdf = subprocess.run(['python3', '-c', 'import sys;n=b"%PDF-1.4\\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj 2 0 obj<</Type/Pages/Count 2/Kids[3 0 R 3 0 R]>>endobj 3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 300 200]>>endobj\\ntrailer<</Root 1 0 R>>";sys.stdout.buffer.write(n)'], capture_output=True).stdout
def get(u, top=0):
    if u.endswith('.xml'): return ''.join(map(U, site['map'])).encode()
    if u.endswith(('ko.html', 'insights.html')): return b''
    if '.pdf' in u: return pdf
    return '<meta property="og:title" content="새 리포트 &amp; 전망"/><a href="/a.pdf.inline.pdf">a</a><a href="/a.pdf.inline.pdf">b</a>'.encode()
K.get = get; K.bank = lambda f, c: True
ans = {'one': '한 문장', 'plain': '두 문장이다.', 'claims': [{'t': '주장', 'p': '1-2'}, {'t': '지어낸 쪽', 'p': '1-9'}], 'nums': [{'n': '3%', 'what': 'w', 'who': 'x', 'p': '1-1'}], 'ask': ['물음'], 'us': '없음'}
def shut(t, p): raise K.Shut('통로 402')
K.sonnet = shut
os.makedirs(B); K.put(f'{B}/목록.json', {'seen': {f'2026-{o}': 'x' for o in old}})
assert K.todo(led) == 1 and K.run(led) == 1 and K.todo(led) == 1 and '못 읽음' in open(f'{led}/daily/후보/우선.md').read()      # 통로가 막히면 남겨 두고 다음 차례에
K.sonnet = lambda t, p: ('자 ' + json.dumps(ans, ensure_ascii=False), 'm') if len(p) == 2 and p[0][0] == '1-1' else 1 / 0
assert K.run(led) == 0 and K.todo(led) == 0
c = K.load(f'{B}/2026-new-1.json'); assert c['title'] == '새 리포트 & 전망' and len(c['pdf']) == 1 and [x['p'] for x in c['claims']] == ['1-2'] and c['state'] == '후보'
assert '새 리포트 & 전망' in open(f'{led}/daily/후보/우선.md').read() and '못 읽음' not in open(f'{led}/daily/후보/우선.md').read()
assert K.tell(led) == 0 and not sent                                                  # 내일 호부터라 오늘은 말하지 않는다
c['from'] = day; K.put(f'{B}/2026-new-1.json', c); K.tell(led); assert not sent       # 오늘 판이 없으면 기다린다
K.put(f'{led}/daily/{day}.json', {'src': c['url']}); K.tell(led); assert not sent      # 실린 것
K.put(f'{led}/daily/{day}.json', {}); K.tell(led); K.tell(led); assert len(sent) == 1 and '까닭을 적지' in sent[0]
assert K.judge(led, '2026-new-1', day, '미룸', '짧음') == 2 and K.judge(led, '2026-new-1', day, '미룸', '국내 이야기뿐이라 미룬다') == 0
K.tell(led); K.tell(led); assert len(sent) == 2 and '두 문장이다.' in sent[1] and '국내 이야기' in sent[1] and '미뤘습니다' in sent[1]
for d in ('2026-01-01', '2026-01-02'): K.judge(led, '2026-new-1', d, '미룸', '국내 이야기뿐이라 미룬다')
c = K.load(f'{B}/2026-new-1.json'); assert c['state'] == '뺌' and '지금은 없다' in open(f'{led}/daily/후보/우선.md').read()
open(f'{B}/읽을것.txt', 'w').write('2026-old-3 참고 # 메모\n2026-new-1\n'); assert K.todo(led) == 1 and K.run(led) == 0 and K.load(f'{B}/2026-old-3.json')['state'] == '참고' and K.todo(led) == 0
site['map'] = old[:5]; s = K.load(f'{B}/목록.json'); s['day'] = ''; K.put(f'{B}/목록.json', s); assert K.run(led) == 1 and K.todo(led) == 1      # 목록이 짧아지면 새것 없음으로 넘기지 않는다
print('통과')
