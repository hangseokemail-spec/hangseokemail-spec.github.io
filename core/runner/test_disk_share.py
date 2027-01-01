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
    # 거울을 새로 고치면 그 뒤에 온 것도 덜어 내고, 처음 받는 사본은 처음부터 작다
    assert D.refresh_mirrors(['seoks-ledger', 'none']) == [] or D.now().hour == 3
    if D.now().hour != 3:
        r = D.share_objects(min_mb=0); assert not r['bad'] and objs(a) < 200, objs(a)
        shutil.rmtree(a); assert objs(R.ensure_repo('', 'seoks-ledger')) < 200
    # 쉬는 사본: 목록에 있고 오래 쉰 것만 작업 파일을 치우고, 다음 회차에 그대로 돌아온다
    import json, time
    hub = os.path.join(T, 'hub'); os.makedirs(os.path.join(hub, 'core', 'runner'))
    with open(os.path.join(hub, 'core', 'runner', 'jobs.json'), 'w') as f:
        json.dump({'jobs': [{'own_clone': 'x'}, {'own_clone': 'y'}, {'checkouts': [{'own': 'z'}]}]}, f)
    D.HUB = hub
    y, z, gone = (R.ensure_repo('', 'seoks-ledger', own=k) for k in ('y', 'z', 'gone'))
    def age(d, h):
        for n in ('index', 'HEAD', 'FETCH_HEAD', 'logs/HEAD'):
            p = os.path.join(d, '.git', n)
            os.path.exists(p) and os.utime(p, (time.time() - h * 3600,) * 2)
    conf = {'rest': {'x': 3, 'y': 3}}
    for d in (y, z, gone):
        age(d, 30)
    lk = R.Lock('repo-seoks-ledger@main+y'); assert D.rest_clones(conf)['n'] == 1 and os.listdir(gone) == ['.git'], '작업표에 없는 사본만'
    lk.release()
    with open(os.path.join(y, 'note.txt'), 'w') as f:
        f.write('안 올린 것')
    age(y, 30); assert D.rest_clones(conf)['n'] == 0 and os.path.exists(os.path.join(y, 'note.txt')), '바뀐 파일을 지움'
    os.remove(os.path.join(y, 'note.txt')); age(y, 1); assert D.rest_clones(conf)['n'] == 0, '쓴 지 얼마 안 된 사본'
    age(y, 30); assert D.rest_clones(conf, dry=True)['n'] == 1 and os.path.exists(os.path.join(y, 'a.bin'))
    assert D.rest_clones(conf)['n'] == 1 and os.listdir(y) == ['.git'] and os.path.exists(os.path.join(z, 'a.bin')), '목록 밖을 치움'
    commit(dev, 'd.bin'); sh('push', '-q', 'origin', 'main', cwd=dev)
    R.SERVER['repos'] = {'seoks-ledger': {'own_sparse_exclude': ['/b.bin']}}   # 쉬는 사이 안 펼칠 목록이 바뀌어도
    R.ensure_repo('', 'seoks-ledger', own='y')
    assert sorted(os.listdir(y)) == ['.git', 'a.bin', 'c.bin', 'd.bin'] and not sh('status', '--porcelain', cwd=y)
    # 쓰는 폴더만 펼치는 사본: 펼쳐 있던 것이 접히고, 그 폴더에 쓴 것은 그대로 올라가고, 남이 바꾼 다른 폴더를 건드리지 않는다(1/1 sask)
    for p in ('use/in', 'other'):
        os.makedirs(os.path.join(dev, p))
    commit(dev, 'use/in/q.md', 10); commit(dev, 'other/big.bin', 10); sh('push', '-q', 'origin', 'main', cwd=dev)
    R.SERVER['repos'] = {}
    w = R.ensure_repo('', 'seoks-ledger', own='w'); assert os.path.exists(os.path.join(w, 'other', 'big.bin'))
    R.SERVER['repos'] = {'seoks-ledger': {'own_sparse_exclude': ['/b.bin'], 'own_only': {'w': ['/use/in/']}}}
    R.ensure_repo('', 'seoks-ledger', own='w'); assert sorted(os.listdir(w)) == ['.git', 'use'] and not sh('status', '--porcelain', cwd=w)
    new = R.ensure_repo('', 'seoks-ledger', own='y'); assert os.path.exists(os.path.join(new, 'other', 'big.bin')), '다른 사본까지 접음'
    with open(os.path.join(w, 'use', 'in', 'q.답.md'), 'w') as f:
        f.write('답')
    commit(dev, 'other/big2.bin', 10); sh('push', '-q', 'origin', 'main', cwd=dev)   # 그사이 남이 다른 폴더를 올림
    ok, why = R.commit_push(w, {'paths': ['use/in'], 'message': '답'}, {'branch': 'main', 'name': 'w', 'kst_date': '', 'kst_hm': '', 'out': {}}, ('t', 't@t'), None, False, sys.stderr)
    assert ok, why
    sh('pull', '-q', '--rebase', 'origin', 'main', cwd=dev)
    assert all(os.path.exists(os.path.join(dev, *p)) for p in (('use', 'in', 'q.답.md'), ('other', 'big.bin'), ('other', 'big2.bin'), ('a.bin',))), '안 펼친 파일이 지워져 올라감'
    R.SERVER['repos'] = {}
    commit(y, 'mine.bin'); age(y, 30); assert D.rest_clones(conf)['n'] == 0 and os.path.exists(os.path.join(y, 'mine.bin')), '못 올린 커밋'
    # 거울 갈아 끼우기: 깃허브 팩 하나로 바뀌고, 지운 갈래의 객체도 남고, 빌려 쓰는 사본은 그대로 읽힌다
    sh('checkout', '-q', '-b', 'side', cwd=dev); commit(dev, 'side.bin', 300_000); side = sh('rev-parse', 'HEAD', cwd=dev).strip()
    sh('push', '-q', 'origin', 'side', cwd=dev); sh('remote', 'update', cwd=mirror); sh('push', '-q', 'origin', ':side', cwd=dev); sh('checkout', '-q', 'main', cwd=dev)
    sh('remote', 'update', '--prune', cwd=mirror)
    assert D.fit_mirror('seoks-ledger') is None, '작은 거울은 그대로'
    name = D.fit_mirror('seoks-ledger', force=True); packs = [n for n in os.listdir(os.path.join(mirror, 'objects', 'pack')) if n.endswith('.pack')]
    assert name and name + '.pack' in packs and len(packs) == 2, packs
    sh('cat-file', '-e', side, cwd=mirror); sh('fsck', '--connectivity-only', cwd=mirror); sh('fsck', '--connectivity-only', cwd=y)
    assert D.fit_mirror('seoks-ledger', force=True) and not os.path.exists(mirror + '.fit'); sh('cat-file', '-e', side, cwd=mirror)
    # 조종 사본: 큰 팩을 함께 쓰고, 거울이 없어져도 멀쩡하다
    ctl, hm = os.path.join(S, 'hub'), os.path.join(S, 'backup', 'mirror', 'hangseokemail-spec.github.io.git')
    os.rename(mirror, hm); sh('clone', '-q', 'file://' + o, ctl); commit(ctl, 'ctl.bin', 200_000)
    assert D.link_control() > 5000 and D.link_control() == 0
    os.rename(hm, mirror); shutil.copytree(mirror, mirror + '.x'); shutil.rmtree(mirror); sh('fsck', '--connectivity-only', cwd=ctl); assert not sh('status', '--porcelain', cwd=ctl)
    os.rename(mirror + '.x', mirror)
    # 거울이 사라지면 새로 받는다
    shutil.rmtree(mirror)
    for own in ('x', None):
        d = R.ensure_repo('', 'seoks-ledger', own=own)
        sh('fsck', '--connectivity-only', cwd=d)
        assert os.path.exists(os.path.join(d, 'c.bin')) and not R.lost_alternate(d), own
    print('통과: 거울 갈아 끼우기 · 조종 사본 팩 함께 쓰기 · 쉬는 사본 치우기와 되돌아오기 · 거울 빌려 쓰기 · 잠금 건너뜀 · 못 올린 커밋 보존 · 거울 없어지면 새로 받기')
finally:
    shutil.rmtree(T, ignore_errors=True)
