#!/usr/bin/env python3
"""네온 그림 올리고 지우기 시험(드라이브는 흉내): python core/assets/test_neon_put.py"""
import os, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import neon_put as N  # noqa: E402

G = b'\x89PNG Google C2PA '
with tempfile.TemporaryDirectory() as d:
    cloud = {}
    N.LEDGER, N.BRAIN = os.path.join(d, 'l.json'), os.path.join(d, 'brain')
    N.shelf = lambda: os.path.join(d, 'shelf')
    N.cloud_id = lambda name, digest, size: cloud.get((name, digest, size))
    N.trash = os.remove

    def mk(rel, data):
        p = os.path.join(d, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f:
            f.write(data)
        return p

    def up():
        for r in N.load():
            cloud[(r['name'], r['md5'], r['size'])] = 'x' * 30

    def run(*a):
        assert N.main([*a, '--wait', '0'] if a[0] in ('add', 'use') else list(a)) == 0

    other = mk('w/gpt.png', b'\x89PNG OpenAI')
    run('add', other, '--app', 'a', '--title', 't', '--where', 'a')
    assert os.path.exists(other) and not N.load()               # 구글 표시가 없으면 올리지도 지우지도 않음

    p, twin = mk('w/one.png', G + b'1'), mk('brain/s/one_1.png', G + b'1')
    repo = mk('repo/one.png', G + b'1')
    os.makedirs(os.path.join(d, 'repo', '.git'))
    run('add', p, repo, '--app', 'a', '--title', '달 그림', '--where', 'a 첫 화면')
    assert os.path.exists(p)                                     # 구름에서 확인되기 전에는 그대로
    run('sweep')
    assert os.path.exists(p)
    up()
    run('sweep')
    assert not os.path.exists(p) and not os.path.exists(twin) and os.path.exists(repo)   # 같은 사본은 치우고 저장소 안은 둠
    r = N.load()[0]
    assert r['done'] and len(r['gone']) == 2 and '저장소 안' in r['kept'][0]

    c = mk('w/two.png', G + b'2')
    run('add', c, '--app', 'a', '--title', '후보')
    up()
    run('sweep')
    assert os.path.exists(c) and N.load()[1]['id']               # 후보는 올리기만
    run('use', c, '--where', 'a')
    assert not os.path.exists(c)                                 # 쓰게 되면 그때 지움

    e = mk('w/three.png', G + b'3')
    run('add', e, '--app', 'a', '--title', '바뀜', '--where', 'a')
    up()
    mk('w/three.png', G + b'33')
    run('sweep')
    assert os.path.exists(e)                                     # 올린 뒤 내용이 바뀐 파일은 두기

    N.shelf = lambda: None
    f = mk('w/four.png', G + b'4')
    run('add', f, '--app', 'a', '--title', '없음', '--where', 'a')
    assert os.path.exists(f)                                     # 드라이브 앱이 없는 PC
print('통과')
