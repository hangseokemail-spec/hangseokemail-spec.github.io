#!/usr/bin/env python3
"""네온이 막혔을 때의 갈림길 시험(모델을 부르지 않음): python3 core/home/test_neon.py"""
import datetime as dt
import json
import os
import stat
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import cli  # noqa: E402

now = dt.datetime.fromisoformat('2026-12-28T22:49:05+09:00')
W = lambda h5, wk=69, r='2026-12-29T01:09:25+09:00': [{'name': '주간', 'left_pct': wk, 'reset': '2027-01-03T08:29:11+09:00'}, {'name': '5시간', 'left_pct': h5, 'reset': r}]  # noqa: E731
assert cli.neon_blocked(W(0), now=now) == 'agy quota: 네온 5시간 한도 0% 남음, 12/29 01:09에 다시 참'
assert cli.neon_blocked(W(98.8), now=now) is None and cli.neon_blocked([], now=now) is None   # 못 쟀으면 막지 않고 불러 본다
assert cli.neon_blocked(W(0, r='2026-12-28T20:00:00+09:00'), now=now) is None                  # 이미 다시 찬 한도의 옛 값
assert '주간' in cli.neon_blocked(W(50, 0), now=now)
real = '{"status":"ERROR","response":"","error":"Individual quota reached. Please upgrade your subscription to increase your limits. Resets in 2h20m18s."}'   # 12/28 22:48 집 컴퓨터
assert cli.why(real, now) == 'agy quota: 네온 한도를 다 씀, 12/29 01:09에 다시 참'
assert 'auth' in cli.why('Please log in') and cli.why('permission denied') == ''

# cli_now ask: 한도에 걸린 agy → 까닭, 채팅에 붙여 넣을 글, 끝 코드 3
with tempfile.TemporaryDirectory() as d:
    f = os.path.join(d, 'agy')
    open(f, 'w').write("#!/bin/sh\necho '" + real + "'\nexit 3\n")
    os.chmod(f, os.stat(f).st_mode | stat.S_IXUSR)
    rid = 'neon-test-tmp'
    r = subprocess.run([sys.executable, os.path.join(HUB, 'core/agents/cli_now.py'), 'ask', '--to', 'gemini', '--id', rid, '--want', 'md', '--timeout', '2'], input='붙여 넣을 물음',
                       capture_output=True, text=True, env={**os.environ, 'PATH': d + os.pathsep + os.environ['PATH'], 'TMPDIR': d})
    chat = open(os.path.join(d, 'seoks-chat', rid + '.txt'), encoding='utf-8').read()
    for p in (f'core/agents/tasks/cli/{rid}.json', f'core/agents/tasks/out/{rid}.gemini.err.json'):
        e = os.path.join(HUB, p)
        if p.endswith('err.json'):
            assert 'quota' in json.load(open(e, encoding='utf-8'))['error']
        os.remove(e)
    assert r.returncode == 3 and chat == '붙여 넣을 물음' and '다시 참' in r.stdout and 'gemini.google.com' in r.stdout, r.stdout + r.stderr
print('통과')
