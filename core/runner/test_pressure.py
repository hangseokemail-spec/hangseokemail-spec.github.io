#!/usr/bin/env python3
"""화면과 로그인 먼저(pressure.py) 시험. 네트워크 없음.  python3 core/runner/test_pressure.py"""
import argparse
import datetime as dt
import io
import os
import socket
import sys
import tempfile
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pressure as P  # noqa: E402
import runner as R  # noqa: E402

N = 0


def ok(c, why):
    global N
    assert c, why
    N += 1


# 느린 서버, 빠른 서버, 꺼진 서버
def serve(wait):
    s = socket.create_server(('127.0.0.1', 0))
    def go():
        while True:
            c, _ = s.accept()
            c.recv(500)
            time.sleep(wait)
            try:
                c.sendall(b'HTTP/1.1 200 OK\r\n\r\n')
                c.close()
            except OSError:
                pass
    threading.Thread(target=go, daemon=True).start()
    return s.getsockname()


ok(P.slow(0.3, serve(1), None), '늦게 답하면 느림')
ok(not P.slow(0.5, serve(0), None), '바로 답하면 빠름')
ok(not P.slow(0.5, ('127.0.0.1', 1), None), '꺼진 서버는 작업 탓이 아님')
d = tempfile.mkdtemp()
open(d + '/memory', 'w').write('some avg10=42.50 avg60=1.00 avg300=0.00 total=1\nfull avg10=7.00 avg60=0 avg300=0 total=1\n')
ok(P.psi('memory', base=d) == 42.5 and P.psi('memory', 'full', d) == 7 and P.psi('io', base=d) == 0, '눌림 읽기')
open(d + '/memory.stat', 'w').write('anon 104857600\nfile 999999999\n')
open(d + '/memory.swap.current', 'w').write('52428800\n')
ok(P.used_mb(d) == 150, '메모리 + 스왑, 캐시는 뺌')

R.A = argparse.Namespace(root=d, jobs=None, now=None, no_pull=False, no_push=True, secrets='/dev/null', branch=None, wait=False)
R.load_jobs()
at = lambda s: dt.datetime.fromisoformat(s + '+09:00')
g = R.guard_cfg(at('2026-12-30T14:00'))
ok(g and g['cap_mb'] == 800, '낮에는 지킴')
ok(R.guard_cfg(at('2026-12-30T06:00')) is None, '아침 발행 창에는 쉼')

# 시작 전
free = [900]
R.mem_free_mb = lambda: free[0]
big, small = {'name': 'x', 'mem_mb': 300}, {'name': 'y', 'mem_mb': 30}
ok(not R.guard_hold(big, g, False), '넉넉하면 시작')
ok(R.guard_hold(big, g, True) and not R.guard_hold(small, g, True), '밀리면 큰 작업만 미룸')
ok(not R.guard_hold({'name': 'deploy-site', 'mem_mb': 200}, g, True) and not R.guard_hold({'name': 'brief-lock', 'mem_mb': 200}, g, True), '배포와 브리프는 그대로')
free[0] = 400
ok(R.guard_hold(big, g, False), '남은 메모리가 모자라면 미룸')

# 도는 중: 진짜 프로세스를 세웠다 돌림
real = P.Watch.__init__
state = {'tight': True, 'used': 200}
def init(self, *a, **k):
    real(self, *a, **k)
    self.tight, self.used, self.cg = (lambda g: state['tight']), (lambda cg: state['used']), '/x'
P.Watch.__init__ = init
q = dict(g, pause_s=3, run_s=1, pause_max_s=3)
run = lambda cmd, t, cap: (lambda m, lf: (R.run_script(cmd, d, dict(os.environ), t, lf, m, None, q, cap), m, lf.getvalue()))({}, io.StringIO())
t0 = time.time()
(rc, tail), m, log = run(['for i in 1 2 3 4; do sleep 1; done; echo 다했음'], 1, 800)
ok(rc == 0 and tail == ['다했음'] and m['paused_s'] >= 3 and '세웠다가' in log, f'세웠다가 끝까지 {rc} {tail} {m}')
ok(time.time() - t0 < 20, '한도만큼만 세움')
state.update(tight=False, used=900)
(rc, tail), m, _ = run(['sleep 60'], 1, 800)
ok(rc == 124 and '한도 800MB' in tail[-1] and m['over_cap'], f'너무 커지면 끊음 {tail}')
state.update(tight=True, used=900)
(rc, tail), m, _ = run(['sleep 60'], 0.1, 0)
ok(rc == 124 and '시간 초과' in tail[-1], '세워 둔 채로도 시간 한도에 끊음')
(rc, tail), m, _ = (lambda m, lf: (R.run_script(['echo a'], d, dict(os.environ), 1, lf, m), m, ''))({}, io.StringIO())
ok(rc == 0 and 'used_mb' not in m, '지킴이 없으면 예전 그대로')
print(f'통과 {N}')
