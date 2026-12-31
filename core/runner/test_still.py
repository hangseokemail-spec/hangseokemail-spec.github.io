#!/usr/bin/env python3
"""할 일 없이 끝난 사본은 다시 훑지 않기(12/31). 어지럽혀진 사본은 예전대로 말끔히. python3 core/runner/test_still.py"""
import os, shutil, subprocess, sys, tempfile, time
T = tempfile.mkdtemp()
os.environ['RUNNER_ROOT'] = T
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runner as R
os.environ.update(GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@t')
o = os.path.join(T, 'o')
sh = lambda c, at: subprocess.run(['bash', '-c', c], cwd=at, check=True, capture_output=True, text=True).stdout.strip()
R.repo_url = lambda repo: 'file://' + o
R.root = lambda *a: os.path.join(T, *a)
real, seen = R.git, []


def spy(a, *k, **w):
    seen.append(a[0]); return real(a, *k, **w)


R.git = spy
n = 0


def ck(what, a, b):
    global n
    assert a == b, (what, a, b); n += 1


def go():
    seen.clear(); d = R.ensure_repo('', 'seoks-ledger'); return d, 'checkout' in seen, 'clean' in seen


try:
    os.makedirs(o); sh('git init -q -b main; echo 1 > y; git add .; git commit -qm 1', o)
    d, *_ = go()
    ck('표시가 없으면 예전대로', go()[1:], (True, True))
    R.mark_still(d)
    ck('조용하고 새 것이 없으면 그대로 씀', go()[1:], (False, False))
    ck('표시는 한 번만 쓰임', go()[1:], (True, True))
    R.mark_still(d); sh('echo 2 > y; echo n > new; git add .; git commit -qm 2', o)
    ck('새 것이 있으면 받되 훑지는 않음', go()[1:], (True, False))
    ck('받은 판과 같음', (sh('git rev-parse HEAD', d), sh('git status --porcelain', d), sh('cat y new', d)), (sh('git rev-parse HEAD', o), '', '2\nn'))
    R.mark_still(d); go(); sh('echo z > junk; echo 9 > y', d)
    go()
    ck('일한 작업이 어지럽히면 말끔히', (sh('ls', d), sh('cat y', d)), ('new\ny', '2'))
    R.mark_still(d); sh('git commit -q --allow-empty -m k', d)
    ck('사본의 판이 달라졌으면 다시 맞춤', (go()[1], sh('git rev-parse HEAD', d)), (True, sh('git rev-parse HEAD', o)))
    R.mark_still(d); old = time.time() - 21 * 60; os.utime(os.path.join(d, '.git', 'seoks-still'), (old, old)); sh('rm y new', d)
    ck('20분 넘은 표시는 안 믿음', (go()[1:], sh('ls', d)), ((True, True), 'new\ny'))
    print('통과', n)
finally:
    shutil.rmtree(T, ignore_errors=True)
