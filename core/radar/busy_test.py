#!/usr/bin/env python3
"""서버가 바빠도 로그인 길은 답하는가(12/30 13:12 석스님 "상황실 로그인이 잘 안되고 있음"). 가짜로 느리게 만든 상태 요청 300개를 쏟아 붓는다."""
import argparse, http.client, importlib.util as u, os, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sp = u.spec_from_file_location('qa_api', os.path.join(HERE, 'qa_api.py')); m = u.module_from_spec(sp); sys.modules['qa_api'] = m; sp.loader.exec_module(m)
W, PORT, made = m.WORKROOM, 18830, []
d = tempfile.mkdtemp()


def slow(L, st):
    made.append(threading.active_count()); time.sleep(3)
    return st


def get(p, t=25, method='GET', body=None):
    c = http.client.HTTPConnection('127.0.0.1', PORT, timeout=t); s = time.time()
    try:
        c.request(method, p, body); r = c.getresponse(); r.read(); return r.status, time.time() - s
    except OSError:
        return 0, time.time() - s


W.overlay = slow
W._state = lambda L: {'v': 1, 'members': {}}
W.live.check = lambda L, st: {'ok': True}
m.H_LOG = None
store = m.Store(d, os.path.join(d, 'state'), 1, False)
sys.stderr = open(os.devnull, 'w')
threading.Thread(target=m.serve, args=(store, PORT, ''), daemon=True).start()
time.sleep(1)
out = []
ts = [threading.Thread(target=lambda: out.append(get('/api/workroom/live-check'))) for _ in range(300)]
for t in ts:
    t.start(); time.sleep(.005)
door = [get('/api/radar/me', 5) for _ in range(5)]
for t in ts:
    t.join()
n = {k: sum(o[0] == k for o in out) for k in (200, 503, 0)}
again = get('/api/workroom/live-check')
print('상태 요청 300개:', n, '지은 횟수', len(made), '| 로그인 길', [(a, round(b, 2)) for a, b in door], '| 끝난 뒤', again[0])
ok = all(a == 200 and b < 2 for a, b in door) and len(made) <= 3 and again[0] == 200 and n[200] >= 20
print('통과' if ok else '실패'); os._exit(0 if ok else 1)
