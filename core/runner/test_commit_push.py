#!/usr/bin/env python3
"""커밋 칸이 여럿인 작업이 올리다 부딪힐 때(12/24 브리프 공개 판이 버려진 일) 시험.  python3 core/runner/test_commit_push.py  (네트워크 없음)"""
import argparse
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runner as R  # noqa: E402

R.time.sleep = lambda s: None
R.A = argparse.Namespace(secrets='/dev/null')
T = tempfile.mkdtemp()
CTX = {'branch': 'main', 'name': 'x', 'kst_date': 'd', 'kst_hm': 'h'}


def sh(*a, cwd):
    return subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', *a], cwd=cwd, check=True, capture_output=True, text=True).stdout


def put(d, p, t):
    os.makedirs(os.path.dirname(os.path.join(d, p)), exist_ok=True)
    with open(os.path.join(d, p), 'w', encoding='utf-8') as f:
        f.write(t)


try:
    o, a, b = (os.path.join(T, x) for x in 'oab')
    subprocess.run(['git', 'init', '-q', '--bare', '-b', 'main', o], check=True)
    sh('clone', '-q', o, a, cwd=T)
    sh('checkout', '-q', '-B', 'main', cwd=a)
    put(a, 'req/r.json', '{"at": "08:25"}\n')
    put(a, 'log.jsonl', '1\n')
    sh('add', '-A', cwd=a); sh('commit', '-qm', '처음', cwd=a); sh('push', '-q', 'origin', 'main', cwd=a)
    sh('clone', '-q', o, b, cwd=T)
    # 다른 곳(b)이 같은 보고 파일을 먼저 올림
    put(b, 'req/r.json', '{"at": "09:04:24"}\n')
    sh('commit', '-qam', '다른 보고', cwd=b); sh('push', '-q', 'origin', 'main', cwd=b)
    put(a, 'editions/e.json', '{"no": 13}\n')
    put(a, 'req/r.json', '{"at": "09:04:20"}\n')
    log = io.StringIO()
    specs = [{'paths': ['editions'], 'message': '공개', 'theirs': True}, {'paths': ['req', 'log.jsonl'], 'message': '보고', 'theirs': True, 'always': True}]
    r = R.commit_push(a, specs, CTX, ('t', 't@t'), None, False, log)
    assert r == (True, '올림'), (r, log.getvalue())
    sh('pull', '-q', cwd=b)
    assert json.load(open(os.path.join(b, 'editions/e.json')))['no'] == 13, '공개 판이 올라감'
    assert json.load(open(os.path.join(b, 'req/r.json')))['at'] == '09:04:20', '부딪힌 파일은 이 작업 것'
    assert sh('log', '-2', '--format=%s', cwd=b).split() == ['보고', '공개'], '커밋은 칸마다 따로'
    assert R.commit_push(a, specs, CTX, ('t', 't@t'), None, False, log) == (False, '바뀐 것 없음')
    put(a, 'log.jsonl', '1\n2\n')
    assert R.commit_push(a, specs[1], CTX, ('t', 't@t'), None, False, log)[0], '칸 하나(dict)도 그대로'
    # 12/24 09:04 그대로: 당긴 뒤 올리는 사이에 다른 곳이 또 올려 첫 번째 올리기가 거절됨
    sh('pull', '-q', cwd=b)
    put(b, 'req/r.json', '{"at": "다른 곳"}\n')
    sh('commit', '-qam', '사이에 낀 보고', cwd=b)
    hook = os.path.join(a, '.git', 'hooks', 'pre-push')
    put(a, '.git/hooks/pre-push', f'#!/bin/sh\n[ -e {T}/once ] && exit 0\ntouch {T}/once\nunset GIT_DIR\ngit -C {b} push -q origin main\n')
    os.chmod(hook, 0o755)
    put(a, 'editions/e.json', '{"no": 14}\n')
    put(a, 'req/r.json', '{"at": "이 작업"}\n')
    log = io.StringIO()
    r = R.commit_push(a, specs, CTX, ('t', 't@t'), None, False, log)
    assert r == (True, '올림') and '1번째 실패' in log.getvalue(), (r, log.getvalue())
    sh('pull', '-q', cwd=b)
    assert json.load(open(os.path.join(b, 'editions/e.json')))['no'] == 14 and json.load(open(os.path.join(b, 'req/r.json')))['at'] == '이 작업', '거절된 뒤에도 공개 판이 올라감'
    print('통과 8')
finally:
    shutil.rmtree(T, ignore_errors=True)
