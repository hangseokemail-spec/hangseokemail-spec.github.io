#!/usr/bin/env python3
"""cli_now가 쓰는 아스트라 계정 차례(12/31): 아스트라2부터, 막히면 그 자리에서 A. 가짜 codex로. python3 core/home/test_accounts.py"""
import json, os, shutil, sys, tempfile
T = tempfile.mkdtemp()
os.environ.update(HOME=T, SEOKS_CODEX_STATE=os.path.join(T, 'st.json'), PATH=T + os.pathsep + os.environ['PATH'])
os.environ.pop('CODEX_HOME', None)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tasks
n = 0


def ck(what, a, b):
    global n
    assert a == b, (what, a, b); n += 1


with open(os.path.join(T, 'codex'), 'w') as f:
    f.write('''#!/usr/bin/env python3
import os, sys
sys.stdin.read()
who = 'b' if os.environ.get('CODEX_HOME', '').endswith('-b') else 'a'
open(os.path.join(os.environ['HOME'], 'log'), 'a').write(who)
mode = open(os.path.join(os.environ['HOME'], 'mode')).read() if who == 'b' else 'ok'
if mode not in ('ok', 'text'):
    sys.exit(print(mode, file=sys.stderr) or 1)
open(sys.argv[sys.argv.index('--output-last-message') + 1], 'w').write('no json' if mode == 'text' else '{"who": "%s"}' % who)
''')
os.chmod(os.path.join(T, 'codex'), 0o755)
R = tasks.R()


def go(mode, keep=False, **k):
    for x in ['log'] + ([] if keep else ['st.json']):
        if os.path.exists(os.path.join(T, x)):
            os.remove(os.path.join(T, x))
    open(os.path.join(T, 'mode'), 'w').write(mode)
    r = tasks.gpt(R, {'id': 't', 'prompt': '물음', 'want': 'json', 'model': 'gpt-6.3-astra', **k}, 200)
    return (r.get('data') or {}).get('who') or 'error', ''.join(dict.fromkeys(open(os.path.join(T, 'log')).read()))


try:
    ck('아스트라2가 없으면 예전대로', go('ok'), ('a', 'a'))
    os.makedirs(os.path.join(T, '.codex-b')); open(os.path.join(T, '.codex-b', 'auth.json'), 'w').close()
    ck('아스트라2부터', go('ok'), ('b', 'b'))
    ck('한도면 바로 A', go("You've hit your usage limit. Try again in 2 hours"), ('a', 'ba'))
    ck('쉬는 동안은 A만', go('ok', keep=True), ('a', 'a'))
    ck('로그인이 풀리면 A', go('401 Unauthorized'), ('a', 'ba'))
    ck('계정이 끝나도 A', go('subscription expired'), ('a', 'ba'))
    ck('답의 꼴이 틀린 것은 넘기지 않음', go('text'), ('error', 'b'))
    ck('Seoks Daily는 스스로 고른 계정 그대로', go('ok', job='daily-ask'), ('a', 'a'))
    os.environ['CODEX_HOME'] = os.path.join(T, '.codex-b')
    ck('계정을 정해 부르면 그 계정만', go('401 Unauthorized'), ('error', 'b'))
    print('통과', n)
finally:
    shutil.rmtree(T, ignore_errors=True)
