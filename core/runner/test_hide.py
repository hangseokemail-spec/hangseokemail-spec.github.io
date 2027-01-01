#!/usr/bin/env python3
"""hide.py와 logtail.py 거르기 시험: python3 core/runner/test_hide.py"""
import json, os, subprocess, sys, tempfile, urllib.parse
H = os.path.dirname(os.path.abspath(__file__))


def run(*a, **k):
    return subprocess.run([sys.executable, *a], capture_output=True, text=True, **k)


with tempfile.TemporaryDirectory() as r:
    os.makedirs(r + '/logs')
    os.makedirs(r + '/state/log')
    log = ['멀쩡한 줄', 'SecretName 못 읽음 403', 'https://secretname.com/x', '비밀집 첫 주소', urllib.parse.quote('비밀집'), json.dumps('비밀집'), '끝 줄']
    open(r + '/logs/a.log', 'w').write('\n'.join(log) + '\n')
    open(r + '/state/log/2027-01-01.jsonl', 'w').write('{"job": "a", "note": "SecretName 403"}\n{"job": "a", "note": "ok"}\n')

    # 목록이 없으면 내용을 싣지 않는다
    assert '멀쩡한' not in run(H + '/hide.py', '--root', r, input='멀쩡한 줄\n').stdout
    assert run(H + '/hide.py', '--root', r, '--in', r + '/logs/a.log').returncode

    d = r + '/repos/all/seoks-ledger@main+map/command/review'
    os.makedirs(d)
    json.dump({'words': ['secretname', '비밀집']}, open(d + '/가릴말.json', 'w'))
    assert run(H + '/hide.py', '--root', r, input='\n'.join(log)).stdout.split('\n') == ['멀쩡한 줄', '끝 줄', '']

    if '--fast' not in sys.argv:   # 서버 재기까지 도는 진짜 명령(약 1분 반)
        p = run(H + '/logtail.py', '--root', r, '--jobs', 'a', '--out', r + '/o.txt')
        assert p.returncode == 0, p.stderr
        o = open(r + '/o.txt').read()
        assert '멀쩡한 줄' in o and '"ok"' in o and 'ecret' not in o and '비밀집' not in o and '%EB' not in o, o

    f = r + '/state/log/2027-01-01.jsonl'
    assert run(H + '/hide.py', '--root', r, '--in', f, r + '/없음').returncode == 0
    v = [json.loads(x) for x in open(f)]
    assert len(v) == 2 and v[0]['note'] == '(비공개) 403'
print('통과')
