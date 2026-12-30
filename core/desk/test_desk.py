#!/usr/bin/env python3
"""구독 창구 시험: 진짜 서버(qa_api.py)와 진짜 일꾼(work.py)을 이 컴퓨터에서 이어 본다. CLI만 가짜. `python3 core/desk/test_desk.py`"""
import datetime as dt, hashlib, importlib.util, json, os, socket, subprocess, sys, tempfile, threading, time, unittest, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(HERE))
D = tempfile.mkdtemp()
with socket.socket() as s:
    s.bind(('127.0.0.1', 0))
    PORT = s.getsockname()[1]
ROOT = f'http://127.0.0.1:{PORT}/api'
os.environ.update(SEOKS_HQ=os.path.join(D, 'hq'), DESK_URL=ROOT + '/wealth/desk')
os.makedirs(os.path.join(D, 'hq'))
sys.path.insert(0, HERE)
import work as W  # noqa: E402

COOKIE = ''


def call(path, body=None, tok=None, cookie=True):
    r = urllib.request.Request(ROOT + path, data=json.dumps(body).encode() if body is not None else None, headers={'Content-Type': 'application/json'})
    if tok:
        r.add_header('Authorization', 'Bearer ' + tok)
    if cookie:
        r.add_header('Cookie', COOKIE)
    try:
        with urllib.request.urlopen(r, timeout=60) as x:
            return x.status, json.loads(x.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode() or '{}')


def fake(ai, sec=0.1):
    def f(j, work, env, tmo):
        f.got.append(j)
        time.sleep(sec)
        if f.bad:
            raise RuntimeError('usage limit reached')
        return json.dumps({'conclusion': '일부', 'confidence': 60, 'line': '나눠 산다', 'reasons': [{'axis': '추세', 'text': 'x'}], 'actions': []}, ensure_ascii=False), ai + '-1'
    f.got, f.bad = [], False
    return f


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        global COOKIE
        env = {k: v for k, v in os.environ.items() if not k.startswith('ANTHROPIC')} | {'ANTHROPIC_BASE_URL': 'http://127.0.0.1:9', 'SEOKS_AI_GATE': 'http://127.0.0.1:9'}
        cls.log = open(os.path.join(D, 'log'), 'w')
        os.makedirs(os.path.join(D, 'led'))
        cls.srv = subprocess.Popen([sys.executable, '-I', os.path.join(HUB, 'core', 'radar', 'qa_api.py'), '--ledger', os.path.join(D, 'led'),
                                    '--state', os.path.join(D, 'st'), '--port', str(PORT), '--gate'], env=env, stdout=cls.log, stderr=cls.log)
        for _ in range(100):
            try:
                call('/radar/health', cookie=False)
                break
            except OSError:
                time.sleep(0.1)
        sp = importlib.util.spec_from_file_location('qa', os.path.join(HUB, 'core', 'radar', 'qa_api.py'))
        m = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(m)
        COOKIE = m.cookie_hdr(m.Gate(os.path.join(D, 'st')).make()).split(';')[0]
        W.enroll()
        cls.key = open(W.KEY).read()
        cls.relay = 'r' * 60
        h = lambda t: hashlib.sha256(t.encode()).hexdigest()
        json.dump({'집 PC': {'sha256': h(cls.key), 'role': 'work'}, '결': {'sha256': h(cls.relay), 'role': 'ask'}}, open(os.path.join(D, 'st', 'desk_keys.json'), 'w'))
        W.claude, W.astra, W.neon = fake('claude', 12), fake('astra'), fake('neon')
        W.ais = lambda: {a: {'ok': True, 'score': n} for n, a in enumerate(('claude', 'astra', 'neon'))}

    @classmethod
    def tearDownClass(cls):
        cls.srv.terminate()

    def wait(self, qid, sec=60):
        for _ in range(sec * 2):
            g = call('/wealth/ask/' + qid)[1]
            if g['status'] != '생각 중':
                return g
            time.sleep(0.5)
        self.fail('답이 안 옴')

    def test_all(self):
        # 문지기: 쿠키가 없거나 열쇠가 틀리면 아무것도 못 함. 결의 열쇠로는 일을 못 가져감
        self.assertEqual(call('/wealth/ask', {'q': 'QQQ 살까'}, cookie=False)[0], 401)
        self.assertEqual(call('/wealth/claude', {'messages': []}, cookie=False)[0], 401)
        self.assertEqual(call('/wealth/desk/state', cookie=False)[0], 401)
        for tok in (None, 'x' * 60, self.relay):
            self.assertEqual(call('/wealth/desk/take', {'ais': {}}, tok)[0], 401)
        self.assertEqual(call('/wealth/desk/ask', {'prompt': 'x'}, self.key)[0], 401)
        self.assertEqual(call('/wealth/desk/ask', {'prompt': 'x'}, cookie=True)[0], 401)
        # 컴퓨터가 꺼져 있고 API도 안 됨: 질문을 잃지 않고 기다림
        q = call('/wealth/ask', {'q': 'QQQ 더 살까?', 'mode': 'council'})[1]
        g = self.wait(q['id'])
        self.assertEqual((g['status'], g['note']), ('대기', '컴퓨터가 꺼졌고 서버의 AI도 막혀 있어요. 풀리는 대로 이어서 답해 드려요'))
        self.assertEqual(call('/wealth/desk/ask', {'prompt': 'x'}, self.relay)[0], 503)
        # 컴퓨터가 켜지면 스스로 이어서 셋이 답함
        threading.Thread(target=W.loop, args=('집 PC',), daemon=True).start()
        time.sleep(1.5)
        self.assertTrue(W.alive())
        self.assertEqual(call('/wealth/desk/state')[1], {'ok': True, 'online': True, 'where': ['집 PC'], 'ais': ['오퍼스', '아스트라', '네온'], 'server': ''})
        g = self.wait(q['id'])
        self.assertEqual((g['status'], g['via'], [c['model'] for c in g['answer']['council']]), ('답함', 'sub', ['오퍼스', '아스트라', '네온']))
        # 빠른 답은 하나만
        n = [len(f.got) for f in (W.claude, W.astra, W.neon)]
        g = self.wait(call('/wealth/ask', {'q': 'QQQ 더 살까?', 'mode': 'one'})[1]['id'])
        self.assertEqual([len(f.got) for f in (W.claude, W.astra, W.neon)], [n[0], n[1], n[2] + 1])
        self.assertEqual(g['answer']['by'], '네온, 석스님 구독')
        # 캡처 읽기: 12초 걸려도 이어지고, 그림은 네온에게 안 감
        img = {'type': 'image', 'source': {'type': 'base64', 'media_type': 'image/png', 'data': 'AA=='}}
        c, r = call('/wealth/claude', {'system': [{'type': 'text', 'text': 's'}], 'tools': [{}], 'messages': [{'role': 'user', 'content': [img, {'type': 'text', 'text': '읽어'}]}]})
        self.assertEqual((c, r['_via'], r['model'], r['stop_reason']), (200, 'sub', 'claude-1', 'end_turn'))
        self.assertEqual(W.claude.got[-1]['images'], [img])
        # 결: 늘 오퍼스
        k = len(W.claude.got)
        c, r = call('/wealth/desk/ask', {'system': 's', 'prompt': 'p'}, self.relay)
        self.assertEqual((c, r['ok'], len(W.claude.got)), (200, True, k + 1))
        # 한도에 걸린 AI는 쉬게 하고 다른 AI가 대신
        W.neon.bad = True
        g = self.wait(call('/wealth/ask', {'q': 'QQQ 더 살까?', 'mode': 'one'})[1]['id'])
        self.assertEqual((g['status'], g['answer']['by']), ('답함', '아스트라, 석스님 구독'))
        self.assertGreater(W.COOL['neon'], time.time())
        # 글과 그림이 모두 막히면 캡처는 실패를 몸통으로 알림
        W.claude.bad = W.astra.bad = True
        c, r = call('/wealth/claude', {'messages': [{'role': 'user', 'content': '읽어'}]})
        self.assertEqual((c, r['ok']), (200, False))
        log = open(os.path.join(D, 'log'), encoding='utf-8').read()
        self.assertNotIn('QQQ 더', log)
        self.assertNotIn(self.key, log)

    def test_two(self):
        """집이 먼저, 못 답하거나 꺼지면 노트북. 늦게 온 집의 답은 버림."""
        import desk as DK
        d = tempfile.mkdtemp()
        json.dump({'집': {'role': 'work'}, '노트북': {'role': 'work', 'rank': 2}}, open(os.path.join(d, 'desk_keys.json'), 'w'))
        K, on, res = DK.Desk(d), {'ais': {'astra': {'ok': True, 'score': 1}}}, {}
        K.take('집', on, 0), K.take('노트북', on, 0)
        go = lambda k: (threading.Thread(target=lambda: res.update({k: K.ask('astra', 's', 'p', timeout=60)}), daemon=True).start(), time.sleep(0.2))
        ok = lambda j, t: {'id': j['id'], 'ok': True, 'text': t}
        go('a')
        self.assertIsNone(K.take('노트북', on, 0.3))       # 집에 양보
        j = K.take('집', on, 1)
        self.assertIsNone(K.take('노트북', on, 0.2))       # 두 곳이 겹치지 않음
        K.done('집', {'id': j['id'], 'ok': False, 'error': '한도'})
        time.sleep(0.2)
        self.assertIsNone(K.take('집', on, 0.2))
        j2 = K.take('노트북', on, 1)
        self.assertFalse(K.done('집', ok(j, '늦은 답')))
        self.assertTrue(K.done('노트북', ok(j2, '노트북 답')))
        time.sleep(0.2)
        self.assertEqual((res['a'][0], res['a'][1]['device']), ('노트북 답', '노트북'))
        go('b')
        j = K.take('집', on, 1)
        K.seen['집']['t'] -= 99                            # 답하던 집이 꺼짐
        time.sleep(1.3)
        j2 = K.take('노트북', on, 1)
        self.assertFalse(K.done('집', ok(j, '늦은 답')))
        K.done('노트북', ok(j2, '이어 받음'))
        time.sleep(0.2)
        self.assertEqual(res['b'][0], '이어 받음')

    def test_forget(self):
        cid, home = '85d8a950-2ffd-4f4b-b0a9-719e1da45b29', tempfile.mkdtemp()
        brain, seen, old = os.path.join(home, '.gemini', 'antigravity-cli', 'brain'), [], (W.run, W.os.path.expanduser)
        for x in (cid, 'keep'):
            os.makedirs(os.path.join(brain, x))
        W.run, W.os.path.expanduser = lambda a, *_: (seen.append(a[1:]) or 0, '', ''), lambda p: home
        try:
            W.forget(cid, home, {})
            W.forget('..', home, {})
            W.forget('', home, {})
        finally:
            W.run, W.os.path.expanduser = old
        self.assertEqual((seen, os.listdir(brain)), ([['conversations', 'clean', '--yes', cid]], ['keep']))

    def test_score(self):
        t = dt.datetime(2026, 12, 30, 7, tzinfo=W.KST)
        w = lambda p, d: [{'name': '주간', 'left_pct': p, 'reset': (t + dt.timedelta(days=d)).isoformat()}]
        self.assertGreater(W.score(w(45, 4), t)[1], W.score(w(32, 5), t)[1])
        self.assertFalse(W.score(w(1, 4), t)[0])
        self.assertTrue(W.score(w(1, -1), t)[0])       # 잰 뒤에 새로 참


if __name__ == '__main__':
    unittest.main()
