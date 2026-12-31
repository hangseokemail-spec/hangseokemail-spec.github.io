#!/usr/bin/env python3
"""keep_local(12/24 wealth-acct): 올리기가 실패해 남은 커밋을 다음 차례가 버리지 않고 원격 위에 얹어 올리는지.  python3 core/runner/test_keep_local.py  (네트워크 없음)"""
import argparse, io, os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runner as R  # noqa: E402

R.time.sleep = lambda s: None
R.A = argparse.Namespace(secrets='/dev/null')
R.say = lambda *a, **k: None
T = tempfile.mkdtemp()
CTX = {'branch': 'main', 'name': 'x', 'kst_date': 'd', 'kst_hm': 'h'}
AU = ('t', 't@t')


def sh(*a, cwd):
    return subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', *a], cwd=cwd, check=True, capture_output=True, text=True).stdout


def put(d, p, t, mode='w'):
    os.makedirs(os.path.dirname(os.path.join(d, p)), exist_ok=True)
    with open(os.path.join(d, p), mode, encoding='utf-8') as f:
        f.write(t)


try:
    o, other = os.path.join(T, 'o.git'), os.path.join(T, 'other')
    subprocess.run(['git', 'init', '-q', '--bare', '-b', 'main', o], check=True)
    sh('clone', '-q', o, other, cwd=T); sh('checkout', '-q', '-B', 'main', cwd=other)
    put(other, 'wealth/acct/alt.jsonl', ''); put(other, 'note.txt', '0\n')
    sh('add', '-A', cwd=other); sh('commit', '-qm', '처음', cwd=other); sh('push', '-q', 'origin', 'main', cwd=other)
    R.repo_url = lambda repo: o
    R.root = lambda *p: os.path.join(T, 'srv', *p)
    spec = {'paths': ['wealth/acct'], 'message': '기록', 'keep_local': True}
    # 1차: 기록을 적고 커밋했지만 올리기가 실패(원격을 못 씀)
    d = R.ensure_repo('', 'seoks-ledger', 'main', own='wealth', keep=True)
    put(d, 'wealth/acct/alt.jsonl', '{"v": 1}\n', 'a')
    real = R.git
    R.git = lambda a, **k: (subprocess.CompletedProcess(a, 1, '', '막힘') if a[0] == 'push' else real(a, **k))
    try:
        R.commit_push(d, spec, CTX, AU, None, False, io.StringIO())
        raise SystemExit('올리기 실패가 안 남')
    except RuntimeError:
        pass
    R.git = real
    # 그사이 다른 곳이 장부의 다른 파일을 올림
    put(other, 'note.txt', '1\n'); sh('commit', '-qam', '다른 곳', cwd=other); sh('push', '-q', 'origin', 'main', cwd=other)
    # 2차: 새로 바뀐 것이 없어도 남은 커밋을 원격 위에 얹어 올려야 함
    d2 = R.ensure_repo('', 'seoks-ledger', 'main', own='wealth', keep=True)
    assert open(os.path.join(d2, 'wealth/acct/alt.jsonl')).read() == '{"v": 1}\n', '옛 장부로 돌아감'
    p, note = R.commit_push(d2, spec, CTX, AU, None, False, io.StringIO())
    assert p, note
    sh('pull', '-q', cwd=other)
    assert open(os.path.join(other, 'wealth/acct/alt.jsonl')).read() == '{"v": 1}\n', '원격에 기록이 없음'
    assert open(os.path.join(other, 'note.txt')).read() == '1\n'
    # 3차: keep 없이 받는 보통 사본은 예전처럼 원격 그대로
    d3 = R.ensure_repo('', 'seoks-ledger', 'main')
    assert open(os.path.join(d3, 'wealth/acct/alt.jsonl')).read() == '{"v": 1}\n'
    # 키 이름: 잠금이 자기 사본으로 나뉨
    assert 'seoks-ledger@main+wealth' in R.repo_keys({'repo': 'x', 'checkouts': [{'repo': 'seoks-ledger', 'own': 'wealth'}]})
    print('test_keep_local ok')
finally:
    shutil.rmtree(T, ignore_errors=True)
