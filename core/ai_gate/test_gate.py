"""python3 core/ai_gate/test_gate.py. 가짜 회사 서버로 통로를 실제로 켜서 본다."""
import getpass, http.server, json, os, socket, subprocess, sys, tempfile, threading, time, unittest, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SEEN = []


def free():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p


class Up(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers['content-length'])))
        key = self.headers.get('x-api-key') or self.headers.get('x-goog-api-key') or (self.headers.get('authorization') or '')[7:]
        SEEN.append((self.path, key, b, dict(self.headers)))
        code, ct = 200, 'application/json'
        if key == 'bad':
            code, out = 401, b'{"error":{"message":"invalid"}}'
        elif key == 'capped':
            code, out = 429, b'{"error":{"message":"Your project has exceeded its monthly spending cap. quota"}}'
        elif b.get('stream'):
            ct = 'text/event-stream'
            out = (b'event: message_start\ndata: {"type":"message_start","message":{"usage":{"input_tokens":1000,"output_tokens":1}}}\n\n'
                   b'event: message_delta\ndata: {"type":"message_delta","delta":{"stop_reason":"end_turn"},"usage":{"output_tokens":100}}\n\n')
        elif self.path == '/v1/messages':
            out = json.dumps({'content': [{'type': 'text', 'text': '클로드'}], 'usage': {'input_tokens': 1000, 'output_tokens': 100}}).encode()
        elif self.path == '/v1/embeddings':
            out = b'{"data":[{"index":0,"embedding":[1,0]}],"usage":{"prompt_tokens":1,"total_tokens":1}}'
        elif self.path == '/v1/responses':
            out = json.dumps({'id': 'r', 'model': b['model'], 'status': 'completed', 'output': [{'type': 'reasoning'}, {'type': 'message', 'content': [{'type': 'output_text', 'text': '오픈'}]}],
                              'usage': {'input_tokens': 1000, 'output_tokens': 100, 'input_tokens_details': {'cached_tokens': 400}}}).encode()
        else:
            out = b'{"candidates":[],"usageMetadata":{"promptTokenCount":10,"candidatesTokenCount":5}}'
        self.send_response(code); self.send_header('content-type', ct); self.end_headers(); self.wfile.write(out)


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = tempfile.mkdtemp(); cls.port, up = free(), free()
        threading.Thread(target=http.server.ThreadingHTTPServer(('127.0.0.1', up), Up).serve_forever, daemon=True).start()
        me = getpass.getuser(); app = lambda e, **k: {'on': True, 'users': [me], 'engines': e, 'month_usd': 5, 'day_calls': 50, **k}
        c = json.load(open(os.path.join(HERE, 'apps.json'), encoding='utf-8'))
        c['prices']['gem'] = {'in': 1, 'out': 1, 'cr': 0, 'cw': 0}
        c['apps'] = {'search': {**c['apps']['search'], 'users': [me]},
                     'main': app(['claude'], default=True), 'nova': app(['openai', 'claude']), 'off': app(['claude'], on=False),
                     'one': app(['claude'], day_calls=1), 'goo': app(['google']), 'other': {**app(['claude']), 'users': ['nobody']}}
        cls.apps = os.path.join(cls.d, 'apps.json'); json.dump(c, open(cls.apps, 'w'))
        cls.keys = os.path.join(cls.d, 'k'); cls.setkeys()
        json.dump([{'id': 'openai', 'name': '오픈AI', 'engine': 'openai', 'key': 'OPENAI_API_KEY', 'cur': 'USD', 'given': 90, 'left': 80, 'seen_at': '2026-01-01T00:00:00+09:00', 'expires': None, 'free': True},
                   {'id': 'claude-a', 'name': '클로드 A', 'engine': 'claude', 'key': 'A', 'cur': 'USD', 'given': 200, 'left': None, 'seen_at': None, 'expires': None, 'free': True},
                   {'id': 'google', 'name': '구글', 'engine': 'google', 'key': 'GEMINI_API_KEY', 'cur': 'USD', 'given': 10, 'left': None, 'seen_at': None, 'expires': None, 'free': True}], open(os.path.join(cls.d, 'credits.json'), 'w'))
        u = f'http://127.0.0.1:{up}'
        cls.p = subprocess.Popen([sys.executable, '-c', 'import sys,runpy;sys.path.insert(0,sys.argv[1]);import claude_api as C;C.LEDGER=sys.argv[2];runpy.run_path(sys.argv[3],run_name="__main__")',
                                  os.path.join(HERE, '..', 'tools'), cls.d + '/none', os.path.join(HERE, 'gate.py')], env={**os.environ, 'GATE_PORT': str(cls.port), 'GATE_STATE': cls.d, 'GATE_KEYS': cls.keys,
                                 'GATE_APPS': cls.apps, 'GATE_HEALTH': cls.d + '/none', 'GATE_UP_CLAUDE': u, 'GATE_UP_OPENAI': u, 'GATE_UP_GOOGLE': u})
        for _ in range(50):
            try:
                urllib.request.urlopen(f'http://127.0.0.1:{cls.port}/health'); break
            except OSError:
                time.sleep(.1)

    @classmethod
    def tearDownClass(cls): cls.p.kill(); cls.p.wait()

    @classmethod
    def setkeys(cls, **k):
        v = {'ANTHROPIC_API_KEY': 'bad', 'ANTHROPIC_API_KEY_B': 'goodB', 'OPENAI_API_KEY': 'goodO', 'GEMINI_RESEARCH_KEY': 'goodG', **k}
        open(cls.keys, 'w').write(''.join(f"{n}='{x}'\n" for n, x in v.items()))

    def post(self, body, app=None, path='/v1/messages', raw=False):
        h = {'content-type': 'application/json', 'x-api-key': 'mine', **({'x-seoks-app': app} if app else {})}
        try:
            r = urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{self.port}{path}', data=json.dumps(body).encode(), headers=h))
            d = r.read(); return r.status, d if raw else json.loads(d)
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    M = {'model': 'work', 'max_tokens': 50, 'system': '지시', 'messages': [{'role': 'user', 'content': '비밀질문'}]}

    def led(self):
        time.sleep(.1)
        d = os.path.join(self.d, 'ledger'); return [json.loads(x) for f in os.listdir(d) for x in open(os.path.join(d, f), encoding='utf-8')]

    def test_claude_moves_to_next_key(self):
        SEEN.clear(); self.assertEqual(self.post(self.M)[1]['content'][0]['text'], '클로드')
        self.assertEqual(SEEN[-1][1], 'goodB'); self.assertNotIn('mine', [x[1] for x in SEEN])
        r = self.led()[-1]; self.assertEqual((r['app'], r['key'], r['usd']), ('main', 'B', 0.003))
        self.assertNotIn('비밀질문', json.dumps(self.led(), ensure_ascii=False))

    def test_stream(self):
        c, d = self.post({**self.M, 'stream': True}, raw=True)
        self.assertIn(b'message_delta', d); self.assertEqual((self.led()[-1]['in'], self.led()[-1]['out']), (1000, 100))

    def test_openai_first_then_claude(self):
        c, d = self.post(self.M, 'nova'); self.assertEqual(d['content'][0]['text'], '오픈')
        self.assertFalse(SEEN[-1][2]['store']); self.assertAlmostEqual(self.led()[-1]['usd'], (600 * 8 + 400 * .4 + 100 * 40) / 1e6)
        self.setkeys(OPENAI_API_KEY=''); self.assertEqual(self.post(self.M, 'nova')[1]['content'][0]['text'], '클로드'); self.setkeys()

    def test_stops(self):
        self.assertEqual(self.post(self.M, 'off')[0], 402); self.assertEqual(self.post(self.M, 'other')[0], 403)
        self.assertEqual(self.post(self.M, 'one')[0], 200); c, d = self.post(self.M, 'one'); self.assertEqual(c, 402); self.assertIn('usage limit', d['error']['message'])
        self.assertEqual(self.post({'model': 'gpt-6.3-astra'}, 'main', '/openai/v1/responses')[0], 403)
        self.assertEqual(self.post({**self.M, 'model': 'claude-none'})[0], 400)

    def test_embeddings(self):
        path = '/openai/v1/embeddings'
        b = {'model': 'text-embedding-3-small', 'input': ['비밀검색']}
        code, d = self.post(b, 'search', path)
        self.assertEqual((code, d['data'][0]['embedding']), (200, [1, 0]))
        self.assertEqual(SEEN[-1][:3], ('/v1/embeddings', 'goodO', b))
        r = self.led()[-1]
        self.assertEqual((r['app'], r['in'], r['out'], r['usd']), ('search', 1, 0, 0.00000002))
        self.assertNotIn('비밀검색', str(r))
        SEEN.clear()
        self.assertEqual(self.post(b, 'nova', path)[0], 403)
        self.assertEqual(self.post({'model': 'gpt-6.3-astra'}, 'search', path)[0], 400)
        self.assertEqual(self.post(b, 'search', '/openai/v1/responses')[0], 400)
        self.assertEqual(self.post(b, 'nova', '/openai/v1/responses')[0], 400)
        self.assertEqual(self.post({**self.M, 'model': b['model']}, 'nova')[0], 400)
        self.assertEqual(self.post({}, 'goo', '/google/v1beta/models/text-embedding-3-small:generateContent')[0], 400)
        self.assertFalse(SEEN)

    def test_search_responses(self):
        path = '/openai/v1/responses'
        b = {'model': 'gpt-6.3-astra', 'input': '비밀선택', 'store': True}
        code, d = self.post(b, 'search', path)
        self.assertEqual((code, d['model']), (200, b['model']))
        self.assertEqual(SEEN[-1][:3], ('/v1/responses', 'goodO', {**b, 'store': False}))
        r = self.led()[-1]
        self.assertEqual((r['app'], r['model'], r['usd']), ('search', b['model'], 0.00896))
        self.assertNotIn('비밀선택', str(r))
        other = {**b, 'model': 'gpt-6.2-sol'}
        self.assertEqual(self.post(other, 'nova', path)[0], 200)
        SEEN.clear()
        self.assertEqual(self.post(other, 'search', path)[0], 403)
        self.assertEqual(self.post(self.M, 'search')[0], 403)
        self.assertEqual(self.post({'contents': []}, 'search', '/google/v1beta/models/gem:generateContent')[0], 403)
        self.assertFalse(SEEN)

    def test_google(self):
        self.assertEqual(self.post({'contents': []}, 'goo', '/google/v1beta/models/gem:generateContent')[0], 200); self.assertEqual(SEEN[-1][1], 'goodG')

    def test_refusal_reason_in_status(self):
        go = lambda: self.post({'contents': []}, 'goo', '/google/v1beta/models/gem:generateContent')[0]
        see = lambda: [x for x in json.loads(urllib.request.urlopen(f'http://127.0.0.1:{self.port}/status').read())['items'] if x['id'] == 'google'][0]
        try:
            self.setkeys(GEMINI_RESEARCH_KEY='', GEMINI_API_KEY='capped'); self.assertEqual(go(), 402)
            self.assertFalse(see()['usable']); self.assertIn('이달 한도', see()['note']); self.assertTrue(see()['resets'].endswith('-01'))
            self.setkeys(GEMINI_RESEARCH_KEY='', GEMINI_API_KEY='goodG2'); self.assertEqual(go(), 200); self.assertTrue(see()['usable']); self.assertIsNone(see()['resets'])
        finally:
            self.setkeys()

    def test_status(self):
        s = json.loads(urllib.request.urlopen(f'http://127.0.0.1:{self.port}/status').read()); t = json.dumps(s)
        self.assertLessEqual(s['items'][0]['left'], 80); self.assertIsNone(s['items'][1]['left'])
        for k in ('goodB', 'goodO', 'goodG'): self.assertNotIn(k, t)

    def test_claude_api_through_gate(self):
        code = "import sys;sys.path.insert(0,sys.argv[1]);import claude_api as C;C.LEDGER=sys.argv[2];m=C.Meter('x','y');print(C.call(m,'t','work',None,['q'],max_tokens=50),m.usd)"
        out = subprocess.run([sys.executable, '-c', code, os.path.join(HERE, '..', 'tools'), os.path.join(self.d, 'hub')], capture_output=True, text=True,
                             env={**os.environ, 'ANTHROPIC_BASE_URL': f'http://127.0.0.1:{self.port}', 'GATE_STATE': self.d, 'PLAIN_OFF': '1'})
        self.assertIn('0.003', out.stdout, out.stderr); self.assertFalse(os.path.exists(os.path.join(self.d, 'hub')))

    def test_google_month_opens_at_pacific_midnight(self):
        """한국 1월 1일 아침에 구글은 아직 12월이라 그날 17시에 풀린다. 클로드는 이미 1월이라 2월 1일 9시."""
        code = """import sys;sys.path[:0]=sys.argv[1:3]
import datetime as dt, gate
k=dt.timezone(dt.timedelta(hours=9));gate.CA.now=lambda:dt.datetime(2027,1,1,9,12,tzinfo=k)
print(*[dt.datetime.fromtimestamp(gate.refused(c,b)[1],k).isoformat()[:13] for c,b in ((429,'monthly spending cap'),(400,'usage limits'))])"""
        out = subprocess.run([sys.executable, '-c', code, HERE, os.path.join(HERE, '..', 'tools')], capture_output=True, text=True, env={**os.environ, 'GATE_STATE': self.d})
        self.assertEqual(out.stdout.split(), ['2027-01-01T17', '2027-02-01T09'], out.stderr)


if __name__ == '__main__':
    unittest.main()
