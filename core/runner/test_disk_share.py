#!/usr/bin/env python3
"""disk.py share: 사본이 백업 거울의 객체를 빌려 쓰고, 못 올린 커밋은 남고, 거울이 없어지면 실행기가 새로 받는지.
python3 core/runner/test_disk_share.py  (네트워크 없음)"""
import argparse, os, shutil, subprocess, sys, tempfile
T = tempfile.mkdtemp()
os.environ['RUNNER_ROOT'] = os.path.join(T, 'srv')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import disk as D  # noqa: E402
import runner as R  # noqa: E402

R.A = argparse.Namespace(secrets='/dev/null', now=None)
R.say = lambda *a, **k: None


def sh(*a, cwd=T):
    return subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', *a], cwd=cwd, check=True, capture_output=True, text=True).stdout


def objs(d):
    return sum(k for k, _ in D.du_k(os.path.join(d, '.git', 'objects'), 0)[-1:])


def commit(d, name, size=2_000_000):
    with open(os.path.join(d, name), 'wb') as f:
        f.write(os.urandom(size))
    sh('add', '-A', cwd=d); sh('commit', '-qm', name, cwd=d)


try:
    o, dev, S = os.path.join(T, 'o.git'), os.path.join(T, 'dev'), os.environ['RUNNER_ROOT']
    sh('init', '-q', '--bare', '-b', 'main', o)
    sh('clone', '-q', o, dev); sh('checkout', '-q', '-B', 'main', cwd=dev)
    commit(dev, 'a.bin'); commit(dev, 'b.bin'); sh('push', '-q', 'origin', 'main', cwd=dev)
    R.repo_url = lambda repo: 'file://' + o
    R.root = lambda *p: os.path.join(S, *p)
    mirror = os.path.join(S, 'backup', 'mirror', 'seoks-ledger.git')
    os.makedirs(os.path.dirname(mirror)); sh('clone', '-q', '--mirror', o, mirror)
    os.makedirs(R.root('state'), exist_ok=True)
    a = R.ensure_repo('', 'seoks-ledger'); b = R.ensure_repo('', 'seoks-ledger', own='x')
    commit(b, 'local.bin', 500_000)   # 아직 못 올린 커밋
    head = sh('rev-parse', 'HEAD', cwd=b)
    lk = R.Lock('repo-seoks-ledger@main')   # 쓰는 중인 사본은 건너뜀
    r = D.share_objects(min_mb=0)
    assert r['busy'] == 1 and r['n'] == 1 and not r['bad'], r
    lk.release()
    r = D.share_objects(min_mb=0)
    assert not r['bad'] and objs(a) < 200, (r, objs(a))
    assert 400 < objs(b) < 900, objs(b)
    assert sh('rev-parse', 'HEAD', cwd=b) == head and not sh('status', '--porcelain', cwd=b)
    sh('fsck', '--connectivity-only', cwd=a); sh('fsck', '--connectivity-only', cwd=b)
    # 그 뒤에도 받기·새 사본 만들기가 된다
    commit(dev, 'c.bin'); sh('push', '-q', 'origin', 'main', cwd=dev)
    for own in (None, 'x', 'y'):
        d = R.ensure_repo('', 'seoks-ledger', own=own)
        assert os.path.exists(os.path.join(d, 'c.bin')), own
    # 거울이 사라지면 새로 받는다
    shutil.rmtree(mirror)
    for own in ('x', None):
        d = R.ensure_repo('', 'seoks-ledger', own=own)
        sh('fsck', '--connectivity-only', cwd=d)
        assert os.path.exists(os.path.join(d, 'c.bin')) and not R.lost_alternate(d), own
    print('통과: 거울 빌려 쓰기 · 잠금 건너뜀 · 못 올린 커밋 보존 · 거울 없어지면 새로 받기')
finally:
    shutil.rmtree(T, ignore_errors=True)
