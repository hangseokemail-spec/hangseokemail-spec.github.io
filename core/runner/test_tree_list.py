#!/usr/bin/env python3
"""지난 파일 목록에 바뀐 것만 더한 것이 통째로 읽은 것과 똑같은지(1/1). python3 core/runner/test_tree_list.py"""
import os, shutil, subprocess, sys, tempfile
T = tempfile.mkdtemp()
os.environ['RUNNER_ROOT'] = T
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runner as R
os.environ.update(GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@t')
R.root = lambda *a: os.path.join(T, *a)
d = os.path.join(T, 'r@main')
os.makedirs(d)
sh = lambda c: subprocess.run(['bash', '-c', c], cwd=d, check=True, capture_output=True, text=True).stdout.strip()
real, seen = R.git, []
R.git = lambda a, *k, **w: (seen.append(a[0]), real(a, *k, **w))[1]


def whole():
    o = subprocess.run(['git', 'ls-tree', '-r', '-z', 'HEAD'], cwd=d, capture_output=True, text=True, check=True).stdout
    return [(x.split('\t', 1)[1], x.split()[2]) for x in o.split('\0') if x]


sh('git init -q -b main; mkdir -p a b a-b; echo 1 > a/x; echo 2 > a-b/y; echo 3 > "b/한글 이름.md"; echo 4 > a.txt; git add -A; git commit -qm 1')
assert R.tree_list(d) == whole() and 'ls-tree' in seen
steps = ['echo 5 > a/z; git rm -q a.txt', 'git mv a/x "b/옮김 x"; echo 6 > "b/한글 이름.md"', 'git rm -qr b; echo 7 > b', 'rm b; git rm -q --cached b; mkdir b; echo 8 > b/c; chmod +x a/z']
for c in steps:
    seen.clear()
    sh(c + '; git add -A; git commit -qm n')
    assert R.tree_list(d) == whole(), c
    assert 'ls-tree' not in seen and 'diff-tree' in seen, c
seen.clear()
assert R.tree_list(d) == whole() and 'diff-tree' not in seen and 'ls-tree' not in seen      # 같은 커밋이면 git으로 나무를 안 읽음
f = os.path.join(T, 'state', 'trees', 'r@main.txt')
for bad in ('', 'x', '0' * 40 + '\x001\x00' + 'a' * 40 + ' p', open(f).read()[:-30]):        # 깨졌거나 모르는 커밋
    open(f, 'w').write(bad)
    sh('echo $RANDOM$RANDOM > a/z; git commit -qam n')
    seen.clear()
    assert R.tree_list(d) == whole(), bad[:20]
shutil.rmtree(T)
print('통과', len(steps) + 6)
