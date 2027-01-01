#!/usr/bin/env python3
"""python3 core/agents/test_ask_credit.py — 몫 나누기, 회사마다 나눠 묻기, 한 장으로 모으기, 남는 것 없는 일은 안 하기(가짜 통로, 돈 0)"""
import datetime as dt, http.server, json, os, re, subprocess, sys, tempfile, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
D = tempfile.mkdtemp()
os.environ['GATE_LEDGER'] = os.environ['GATE_STATE'] = D
import ask_credit as A  # noqa: E402

SEEN = []
class S(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, c, o):
        b = json.dumps(o).encode(); self.send_response(c); self.send_header('content-length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        self.out(200, {'items': [{'id': 'openai-sub', 'usable': True, 'left': 88.0}, {'id': 'openai-top', 'usable': True, 'left': 10.0}, {'id': 'claude-a', 'usable': True, 'left': None}]})
    def do_POST(self):
        q = json.loads(self.rfile.read(int(self.headers['content-length']))); SEEN.append((self.path, q))
        t = q.get('input') or q['messages'][0]['content']; k = re.search(r'^- (\w+)', t, re.M)[1]
        a = f'{k} 까닭\n```json\n[{{"t":"{k}","side":"buy","days":3,"expr":"c > sma(c,5)"}}]\n```' if k != 'BAD' else '규칙 없음'
        with open(f'{D}/{A.now():%Y-%m}.jsonl', 'a') as f:
            f.write(json.dumps({'at': A.now().isoformat(), 'engine': 'claude' if 'messages' in self.path else 'openai', 'app': 'credit', 'usd': 0.1}) + '\n')
        self.out(200, {'stop_reason': 'end_turn', 'content': [{'type': 'text', 'text': a}]} if 'messages' in self.path else {'status': 'completed', 'output': [{'type': 'message', 'content': [{'type': 'output_text', 'text': a}]}]})
v = http.server.ThreadingHTTPServer(('127.0.0.1', 0), S); threading.Thread(target=v.serve_forever, daemon=True).start()
A.GATE = f'http://127.0.0.1:{v.server_port}'

now = A.now(); end = lambda d: (now + dt.timedelta(days=d)).isoformat()  # noqa: E731
assert abs(A.quota(90, now + dt.timedelta(days=9), 1, 0) - 10) < .1 and A.quota(80, now + dt.timedelta(days=9), 1, 10) < .1 and A.quota(5, now + dt.timedelta(hours=3), 1, 0) == 5
led = tempfile.mkdtemp(); q = led + '/q'; os.makedirs(q); os.makedirs(led + '/command/credit')
for n, who in (('A-1', 'BAC JPM'), ('B-2', 'MU BAD QCOM'), ('B-3', 'BAD')):
    open(f'{q}/{n}.md', 'w').write('물음\n\n## 회사\n' + ''.join(f'- {w} 이름\n' for w in who.split()) + '\n## 낼 것\n')
def put(**k):
    json.dump({'credits': [{'id': 'openai-sub', 'engine': 'openai', 'end': end(20), 'ok': True}, {'id': 'claude-a', 'engine': 'claude', 'key': 'A', 'left': 200, 'seen': now.isoformat(), 'end': end(15), 'ok': True}],
               'items': [{'name': '시험', 'folder': 'q', 'keep': '회사별 조건', 'on': True, 'urgent': 3, 'about_usd': 1, **k}]}, open(f'{led}/{A.LIST}', 'w'))
put(keep=''); assert A.main(led, True) == 0                      # 남는 것이 없으면 하지 않는다
put(on=False); assert A.main(led, True) == 0
put(); assert A.main(led, True) == 1
cr = json.load(open(f'{led}/{A.LIST}'))['credits']
p = A.purses(A.http('/status'), cr, 1); assert 12.9 < p['claude'] < 13.1 and 4 < p['openai'] < 4.3, p   # 충전금(openai-top)은 빠짐
assert A.purses(A.http('/status'), cr, 6)['claude'] > 70
t = A.turned({**cr[1], 'end': (now - dt.timedelta(days=2)).isoformat(), 'renew': 200, 'left': 3}); assert t['left'] == 200 and dt.datetime.fromisoformat(t['end']) > now   # 만료일이 지나면 새로 참
assert A.purses(A.http('/status'), [{**cr[1], 'left': 4}, {**cr[1], 'key': 'B'}], 1)['claude'] == 0      # 통로는 A로 보내므로 A의 크레딧이 없으면 B가 남아도 쉼
A.main(led)
t = open(q + '/B-2.답.md').read()
assert [x['t'] for x in A.rules(t)] == ['MU', 'QCOM'] and '못 받은 회사 BAD' in t and t.count('```json') == 1
assert os.path.exists(q + '/B-3.크레딧못함.txt')   # 꼴이 안 맞는 물음은 표시만 하고 다음으로
assert os.path.exists(q + '/A-1.답.md') and A.main(led, True) == 0
assert {x[0] for x in SEEN} == {'/v1/messages', '/openai/v1/responses'} and len(open(f'{led}/{A.LOG}').read().splitlines()) == 3   # 두 회사가 나란히, 같은 물음은 한 번만
os.remove(q + '/A-1.답.md')
S.do_POST = lambda self: (self.rfile.read(int(self.headers['content-length'])), self.out(402, {'error': 'usage limit'}))
A.main(led); assert not os.path.exists(q + '/A-1.답.md') and not os.path.exists(q + '/A-1.크레딧못함.txt') and A.main(led, True) == 1   # 돈이 막히면 멈추고 다음에 이어서
assert A.ordered(['x/B-2', 'x/B-1', 'x/A-2'], {'order': ['A-2', 'B-2'], 'only': {'openai': ['A-2', 'B-2']}}, 'openai') == ['x/A-2', 'x/B-2']
g = lambda *a: subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', *a], cwd=led, check=True, capture_output=True)  # noqa: E731
os.makedirs(led + '/far'); open(led + '/far/1.md', 'w').write('물음'); g('init', '-q'); g('add', '-A'); g('commit', '-qm', 'x')
g('sparse-checkout', 'set', '--no-cone', '/q/', '/command/credit/'); put(folder='far')
try:
    A.main(led, True); raise SystemExit('안 펼친 폴더를 일감 없음으로 지나침')
except RuntimeError as e:
    assert 'far' in str(e)
put(folder='none'); assert A.main(led, True) == 0      # 저장소에도 없는 폴더는 그냥 일감 없음
print('통과')
