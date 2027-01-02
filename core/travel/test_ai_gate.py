#!/usr/bin/env python3
"""여행 앱이 AI 통로로 먼저 묻고, 통로가 꺼져 있을 때만 옛 길로 가는지. 진짜 통로(core/ai_gate/gate.py)와 가짜 클로드로 본다.

  python3 core/travel/test_ai_gate.py
"""
import importlib.util, json, os, pwd, socket, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
GATE = os.path.join(HERE, '..', 'ai_gate', 'gate.py')
seen = []      # (쓴 키, 본문)


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers['content-length'])))
        seen.append((self.headers['x-api-key'], b, self.headers.get('anthropic-beta')))
        more = len(b['messages']) == 1 and bool(b.get('tools'))     # 웹 검색은 한 번 쉬었다 이어 쓰는 꼴까지
        d = json.dumps({'type': 'message', 'model': b['model'], 'stop_reason': 'pause_turn' if more else 'end_turn',
                        'content': [{'type': 'text', 'text': '앞' if more else '뒤'}], 'usage': {'input_tokens': 10, 'output_tokens': 5}}).encode()
        self.send_response(200); self.send_header('content-length', str(len(d))); self.end_headers(); self.wfile.write(d)


def port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0)); return s.getsockname()[1]


def main():
    up = ThreadingHTTPServer(('127.0.0.1', 0), Fake); threading.Thread(target=up.serve_forever, daemon=True).start()
    upurl = f'http://127.0.0.1:{up.server_port}'
    with tempfile.TemporaryDirectory() as t:
        gp = port(); apps = json.load(open(os.path.join(HERE, '..', 'ai_gate', 'apps.json'), encoding='utf-8'))
        assert apps['apps']['travel']['users'] == ['seoks-travel']
        apps['apps'] = {'travel': {**apps['apps']['travel'], 'users': [pwd.getpwuid(os.getuid()).pw_name]}}
        ap = os.path.join(t, 'apps.json'); save = lambda: json.dump(apps, open(ap, 'w'))  # noqa: E731
        save()
        open(os.path.join(t, 'keys'), 'w').write('ANTHROPIC_API_KEY=gatekey\n')
        os.mkdir(os.path.join(t, 'k')); open(os.path.join(t, 'k', 'ANTHROPIC_API_KEY'), 'w').write('oldkey')
        env = {**os.environ, 'GATE_PORT': str(gp), 'GATE_STATE': os.path.join(t, 's'), 'GATE_KEYS': os.path.join(t, 'keys'), 'GATE_APPS': ap, 'GATE_UP_CLAUDE': upurl}
        os.mkdir(env['GATE_STATE'])
        os.environ['SEOKS_AI_GATE'] = f'http://127.0.0.1:{gp}'
        sp = importlib.util.spec_from_file_location('trv', os.path.join(HERE, 'mcp_server.py')); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
        m.CFG.update(key_dir=os.path.join(t, 'k'), state=t)
        real = m.urllib.request.Request      # 옛 길의 진짜 주소만 가짜 클로드로 돌린다
        m.urllib.request.Request = lambda u, **k: real(u.replace('https://api.anthropic.com', upurl), **k)
        p = subprocess.Popen([sys.executable, GATE], env=env, stderr=subprocess.DEVNULL)
        try:
            for _ in range(50):
                try:
                    socket.create_connection(('127.0.0.1', gp), 1).close(); break
                except OSError:
                    time.sleep(0.1)
            assert m._ai_call('코스', 'complex', True) == ('앞뒤', False)
            assert [x[0] for x in seen] == ['gatekey', 'gatekey'], seen
            assert seen[0][1]['model'] == m.AI_MODEL and seen[0][1]['tools'] and seen[0][2], '웹 검색과 베타 머리말이 통로를 지나야 함'
            assert m._ai_last['via'] == 'gate' and m._ai_last['ok']
            n = len(seen); apps['apps']['travel']['on'] = False; save()
            try:
                m._ai_call('코스', 'default', False); raise SystemExit('통로가 끈 앱인데 답이 옴')
            except m.ToolError:
                pass
            assert len(seen) == n and m._ai_last == {**m._ai_last, 'via': 'gate', 'ok': False}, '통로가 막으면 옛 키로 돌아가지 않는다'
        finally:
            p.terminate(); p.wait()
        assert m._ai_call('코스', 'default', False) == ('뒤', False)
        assert seen[-1][0] == 'oldkey' and m._ai_last['via'] == 'direct' and m._ai_last['ok'], '통로가 꺼지면 옛 길'
    print('통과')


if __name__ == '__main__':
    main()
