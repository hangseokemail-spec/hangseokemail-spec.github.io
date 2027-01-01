#!/usr/bin/env python3
"""여행 앱 로그인 막기 시험(2027-01-01): 틀리면 막히고, 쓰던 기기는 따로 세고, 남은 시간을 알려 주는가."""
import importlib.util as u, os, tempfile, time
sp = u.spec_from_file_location('mcp', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mcp_server.py')); m = u.module_from_spec(sp); sp.loader.exec_module(m)
m.CFG['state'] = tempfile.mkdtemp()
t, F = time.time(), m._fail


class H:
    client_address = ('9.9.9.9', 1)

    def __init__(self, ck): self.headers = {'Cookie': f'{m.COOKIE}={ck}'}


tok = m._token(); dev = m._who(H(tok))
assert dev.startswith('dev:') and m._who(H(tok[:-1] + ('0' if tok[-1] != '0' else '1'))) == '9.9.9.9'
F['a'] = [t] * 8; assert 290 < m._slow_down('a') <= 300 and not m._slow_down('b') and not m._slow_down(dev)
F['a'] = [t - 400] * 8; assert not m._slow_down('a')
F['a'] = [t - 400] * 16; assert m._slow_down('a')
F.clear(); F.update({str(i): [t] for i in range(40)}); assert m._slow_down('z') and not m._slow_down(dev)
F.clear()
assert [bool(m._slow_down(dev)) for _ in range(10)] == [False] * 8 + [True] * 2; m._passed(dev); assert not m._slow_down(dev)
assert len({m._token() for _ in range(9)}) > 5
S = []
h = H(tok); h._send = lambda code, *a: S.append(code); m._authed = lambda x: True; m._pw_ok = lambda pw, g: pw == 'ok'; m._gate = lambda: {'h': 'x'}
for old, new in [('ok', 'short')] * 20 + [('no', 'long-enough')]:
    m._slow_down(dev); m._change_pw(h, dev, old, new)
assert S == [400] * 20 + [403] and len(F[dev]) == 1
assert '5분' in m._wait_msg(300) and '2시간' in m._wait_msg(7200)
print('통과')
