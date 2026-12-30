#!/usr/bin/env python3
"""branch_tidy.py: 무엇을 지우고 남기는지, 백업이 어긋나면 하나도 안 지우는지, 되살아나는지. python3 core/storage/test_branch_tidy.py (네트워크 없음, rclone은 가짜)"""
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile

T = tempfile.mkdtemp()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import branch_tidy as B  # noqa: E402

FAKE = '''#!/usr/bin/env python3
import hashlib, os, shutil, sys
a = sys.argv[1:]; at = lambda x: os.path.join(os.environ['FAKE_DRIVE'], x.split(':', 1)[1])
if a[0] == 'copyto':
    os.makedirs(os.path.dirname(at(a[2])), exist_ok=True); shutil.copy(a[1], at(a[2]))
    if os.environ.get('FAKE_BREAK'): open(at(a[2]), 'ab').write(b'x')
else:
    print(hashlib.md5(open(at(a[1]), 'rb').read()).hexdigest(), 'x')
'''
NOW = dt.datetime.now(dt.timezone.utc)


def g(d, *a, days=0):
    at = (NOW - dt.timedelta(days=days)).isoformat()
    return subprocess.run(['git', '-C', d, '-c', 'user.name=t', '-c', 'user.email=t@t', *a], check=True, capture_output=True, text=True,
                          env={**os.environ, 'GIT_COMMITTER_DATE': at, 'GIT_AUTHOR_DATE': at}).stdout.strip()


def pr(ref, sha, state='closed', merged=None):
    r = {'full_name': 'o/r'}
    return {'state': state, 'merged_at': merged and (NOW - dt.timedelta(days=merged)).isoformat().replace('+00:00', 'Z'),
            'head': {'ref': ref, 'sha': sha, 'repo': r}, 'base': {'ref': 'main', 'repo': r}}


try:
    os.makedirs(os.path.join(T, 'bin'))
    with open(os.path.join(T, 'bin', 'rclone'), 'w') as f:
        f.write(FAKE)
    os.chmod(f.name, 0o755)
    os.environ['PATH'] = os.path.join(T, 'bin') + os.pathsep + os.environ['PATH']
    B.ENV['PATH'], os.environ['FAKE_DRIVE'] = os.environ['PATH'], os.path.join(T, 'drive')
    w, far, mir, book = (os.path.join(T, x) for x in ('w', 'far.git', 'mir.git', 'book'))
    subprocess.run(['git', 'init', '-q', '-b', 'main', w], check=True)
    g(w, 'commit', '-q', '--allow-empty', '-m', 'a', days=60)
    with open(os.path.join(w, 'README.md'), 'w') as f:
        f.write('자료는 `claude/named` 가지에 있다\n')
    g(w, 'add', '-A'); g(w, 'commit', '-q', '-m', 'b', days=50)

    def branch(n, days, name='x.txt', body='x', orphan=False):
        g(w, 'checkout', '-q', *(['--orphan'] if orphan else ['-b']), n, *([] if orphan else ['main']))
        with open(os.path.join(w, name), 'w') as f:
            f.write(body + n)
        g(w, 'add', '-A'); g(w, 'commit', '-q', '-m', n, days=days)
        s = g(w, 'rev-parse', 'HEAD'); g(w, 'checkout', '-q', '-f', 'main')
        return s
    sha = {n: branch(n, d) for n, d in (('claude/old', 20), ('claude/new', 2), ('claude/open', 30), ('claude/squash', 9), ('claude/justmerged', 9),
                                       ('claude/more', 1), ('claude/named', 30), ('topic', 10), ('topic-old', 20), ('data', 40), ('claude/moved', 20), ('claude/한글', 20))}
    branch('claude/key', 30, name='.env', body='A=')
    branch('claude/key2', 30, body='ghp_' + 'a' * 36)
    branch('pages', 30, orphan=True)
    # main의 옛 판 파일로 되돌린 가지: 묶음에 그 파일이 빠져도 main에서 닿으므로 지나가야 한다
    with open(os.path.join(w, 'README.md'), 'a') as f:
        f.write('더함\n')
    g(w, 'commit', '-qam', 'c', days=49)
    g(w, 'checkout', '-q', '-b', 'claude/back'); g(w, 'checkout', 'HEAD~1', '--', 'README.md'); g(w, 'commit', '-q', '-m', 'back', days=20); g(w, 'checkout', '-q', '-f', 'main')
    g(w, 'branch', 'claude/inmain', 'main')
    subprocess.run(['git', 'clone', '-q', '--mirror', w, far], check=True)
    subprocess.run(['git', 'clone', '-q', '--mirror', far, mir], check=True)
    g(mir, 'repack', '-adbq')   # 비트맵이 있으면 묶음이 main의 옛 파일까지 뺀다
    prs = [pr('claude/open', sha['claude/open'], 'open'), pr('claude/squash', sha['claude/squash'], merged=8),
           pr('claude/justmerged', sha['claude/justmerged'], merged=1), pr('claude/more', '0' * 40, merged=8)]
    one = os.path.join(T, 'one.bundle')
    B.bundle(mir, ['claude/back'], {'claude/back': (g(mir, 'rev-parse', 'claude/back'), None)}, 'main', one)
    names = lambda d: set(g(d, 'for-each-ref', 'refs/heads', '--format=%(refname:lstrip=2)').splitlines())
    want = {'claude/back', 'claude/old', 'claude/squash', 'claude/inmain', 'topic-old', 'claude/moved', 'claude/한글'}
    go = lambda **k: B.tidy('r', mir, far, prs, 'main', set(), book, 'x:옛 가지', **k)
    before = names(far)
    assert go(dry=True)['planned'] == len(want) and names(far) == before, '세기만 할 때는 안 지움'
    # PR 목록을 못 읽으면 PR이 가리키는 커밋과 그 바탕을 남긴다(합쳐졌는지 모르는 squash도 남음)
    for i, n in enumerate(('claude/open', 'claude/squash', 'claude/justmerged'), 1):
        g(mir, 'update-ref', f'refs/pull/{i}/head', sha[n])
    assert B.tidy('r', mir, far, None, 'main', set(), book, 'x:옛 가지', dry=True)['planned'] == len(want) - 1
    assert B.maybe_open(mir, 'main') == {'claude/open', 'claude/squash', 'claude/justmerged'}
    os.environ['FAKE_BREAK'] = '1'
    try:
        go()
        raise SystemExit('드라이브가 어긋났는데 지나감')
    except RuntimeError:
        assert names(far) == before, '백업이 어긋나면 하나도 안 지움'
    del os.environ['FAKE_BREAK']
    # 청소하는 사이 다른 작업이 올린 가지는 남아야 한다
    subprocess.run(['git', '-C', w, 'push', '-q', '-f', far, 'claude/new:claude/moved'], check=True)
    r = go()
    assert before - names(far) == want - {'claude/moved'}, before - names(far)
    assert (r['deleted'], r['moved']) == (len(want) - 1, 1), r
    rows = [json.loads(x) for x in open(os.path.join(book, 'r.jsonl'), encoding='utf-8')]
    x = next(x for x in rows if x['branch'] == 'claude/한글')
    # 드라이브 묶음만으로 되살아나나
    f2 = os.path.join(T, 'fresh')
    subprocess.run(['git', 'clone', '-q', '--single-branch', far, f2], check=True)
    g(f2, 'fetch', '-q', os.path.join(T, 'drive', x['bundle']), 'refs/heads/claude/한글:refs/heads/back')
    assert g(f2, 'rev-parse', 'back') == x['sha'] and g(f2, 'show', 'back:x.txt') == 'xclaude/한글'
    print('통과: 합쳐진 것과 오래된 것만 지움 · 열린 PR, 새것, 자료, 키, 이름 부른 가지 남김 · 백업 어긋나면 안 지움 · 움직인 가지 남김 · 묶음에서 되살아남')
finally:
    shutil.rmtree(T, ignore_errors=True)
