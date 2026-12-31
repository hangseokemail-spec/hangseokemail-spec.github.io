#!/usr/bin/env python3
"""받은 판으로 맞추기(12/31): 고친 파일, 지운 파일, 반쯤 합치다 만 상태, 못 올린 커밋이 있어도 reset --hard와 똑같아지는지. python3 core/runner/test_to_fetched.py"""
import os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runner as R
T = tempfile.mkdtemp()
o, d = os.path.join(T, 'o'), os.path.join(T, 'd')
os.environ.update(GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@t')
sh = lambda c, at: subprocess.run(['bash', '-c', c], cwd=at, check=True, capture_output=True, text=True).stdout
try:
    os.makedirs(o)
    sh('git init -q -b main; mkdir a; echo 1 > a/x; echo 1 > y; echo 1 > gone; git add .; git commit -qm 1', o)
    sh(f'git clone -q "{o}" "{d}"', T)
    sh('echo 2 > a/x; git rm -q gone; echo n > new; git add .; git commit -qm 2', o)
    for name, mess in (('그대로', ':'), ('고친 파일', 'echo z > y; rm a/x; git add -A'), ('못 올린 커밋', 'echo k > k; git add .; git commit -qm k'),
                       ('합치다 만 상태', 'echo 9 > a/x; git commit -qam c; git fetch -q origin main; git merge FETCH_HEAD || true'),
                       ('새 파일이 자리를 막음', 'git reset -q --hard HEAD~0; echo q > new')):
        sh('git merge --abort 2>/dev/null; git checkout -qf -B main origin/main~0; git reset -q --hard origin/main; git clean -qfd; true', d)
        subprocess.run(['bash', '-c', mess], cwd=d, capture_output=True)
        sh('git fetch -q origin main', d)
        R.to_fetched(d, 'main'); R.git(['clean', '-qfd'], cwd=d)
        assert sh('git rev-parse HEAD', d) == sh('git rev-parse HEAD', o), name
        assert sh('git status --porcelain; git symbolic-ref HEAD', d) == 'refs/heads/main\n', name
        assert sh('cat a/x new; ls', d) == sh('cat a/x new; ls', o), name
    print('통과 5')
finally:
    shutil.rmtree(T, ignore_errors=True)
