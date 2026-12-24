#!/usr/bin/env python3
"""disk.py offload: 올린 뒤 대조가 맞은 파일만 지우는지, 키·데이터베이스·새 파일·목록 밖은 남기는지, 70%·90%·50% 기준을 지키는지.
python3 core/runner/test_disk_offload.py  (네트워크 없음 — rclone은 가짜)"""
import json, os, shutil, stat, sys, tempfile, time
T = tempfile.mkdtemp()
S = os.environ['RUNNER_ROOT'] = os.path.join(T, 'srv')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import disk as D  # noqa: E402

FAKE = '''#!/usr/bin/env python3
import os, shutil, sys
a = sys.argv[1:]; src, dst = a[1], os.path.join(os.environ['FAKE_DRIVE'], a[2].split(':', 1)[1])
names = [x for x in open(a[a.index('--files-from-raw') + 1], encoding='utf-8').read().split('\\n') if x]
if a[0] == 'copy':
    for n in names:
        if os.path.basename(n) == 'fail.pdf':
            continue
        q = os.path.join(dst, n); os.makedirs(os.path.dirname(q), exist_ok=True); shutil.copy(os.path.join(src, n), q)
        if os.path.basename(n) == 'broken.pdf':
            open(q, 'ab').write(b'x')
else:
    ok = [n for n in names if os.path.exists(os.path.join(dst, n)) and open(os.path.join(dst, n), 'rb').read() == open(os.path.join(src, n), 'rb').read()]
    open(a[a.index('--match') + 1], 'w', encoding='utf-8').write('\\n'.join(ok) + '\\n')
    sys.exit(len(ok) != len(names))
'''


def put(rel, days, body=b'hello'):
    p = os.path.join(S, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'wb') as f:
        f.write(body)
    os.utime(p, (time.time() - days * 86400,) * 2)
    return p


try:
    b = os.path.join(T, 'bin'); os.makedirs(b)
    with open(os.path.join(b, 'rclone'), 'w') as f:
        f.write(FAKE)
    os.chmod(os.path.join(b, 'rclone'), stat.S_IRWXU)
    os.environ.update(PATH=b + ':' + os.environ['PATH'], FAKE_DRIVE=os.path.join(T, 'drive'))
    conf = os.path.join(T, 'c.json')
    with open(conf, 'w') as f:
        json.dump({'start_pct': 70, 'urgent_pct': 90, 'goal_pct': 50, 'dest': 'd:보관', 'caches': [{'path': 'cache/x'}, {'path': '../out'}],
                   'move': [{'path': 'docs', 'days': 21, 'urgent_days': 14}, {'path': 'docs2', 'days': 21, 'urgent_days': 14}, {'path': 'pk', 'days': 21, 'urgent_days': 14, 'pack': True}]}, f)
    os.makedirs(os.path.join(T, 'out')); open(os.path.join(T, 'out', 'keep'), 'w').close()
    put('cache/x/a', 0)
    old, mid, new = put('docs/가 나.pdf', 30), put('docs/s/mid.pdf', 16), put('docs/new.pdf', 1)
    keep = [put('docs/broken.pdf', 30), put('docs/fail.pdf', 30), put('docs/app.db', 30), put('docs/.env', 30), put('docs/api_token.txt', 30),
            put('docs/note.txt', 30, b'x gh' + b'p_' + b'A' * 36), put('other/old.pdf', 90)]
    d2 = put('docs2/old.pdf', 30)
    pk, pk_new, pk_env = put('pk/a/하나.txt', 30), put('pk/b.txt', 1), put('pk/.env', 30)
    pct = [60]
    D.df = lambda p='/': {'pct': pct[0]}
    assert D.offload(conf_path=conf)['moved'] == 0 and os.path.exists(old), '70% 아래에서 옮김'
    pct[0] = 75
    r = D.offload(dry=True, conf_path=conf)
    assert os.path.exists(old) and os.path.exists(os.path.join(S, 'cache/x/a')) and r['items'], '시험인데 바뀜'
    r = D.offload(conf_path=conf)
    assert not os.path.exists(old) and os.path.exists(os.path.join(T, 'drive', '보관/docs/가 나.pdf')) and not os.path.exists(d2)
    assert os.path.exists(mid) and os.path.exists(new) and all(map(os.path.exists, keep)), '남겨야 할 것을 지움'
    assert not os.path.exists(os.path.join(S, 'cache/x')) and os.path.exists(os.path.join(T, 'out', 'keep')), '목록·뿌리 밖을 건드림'
    assert r['kept_secret'] == 4 and r['unverified'] == 2 and r['moved'] == 3, r
    import tarfile
    g = os.path.join(T, 'drive', '보관/pk'); assert tarfile.open(os.path.join(g, os.listdir(g)[0])).getnames() == ['a/하나.txt']
    assert not os.path.exists(pk) and os.path.exists(pk_new) and os.path.exists(pk_env)
    assert not any(n in ('.env', 'api_token.txt', 'note.txt', 'app.db') for _, _, fs in os.walk(os.path.join(T, 'drive')) for n in fs), '키를 올림'
    pct[0] = 92
    r = D.offload(conf_path=conf)
    assert not os.path.exists(mid) and os.path.exists(new) and r['urgent']
    d3 = put('docs/z.pdf', 30); seq = iter([91, 45] + [45] * 9)   # 50% 아래면 멈춤
    D.df = lambda p='/': {'pct': next(seq)}
    D.offload(conf_path=conf)
    assert os.path.exists(d3)
    print('통과: 대조된 것만 지움 · 키·DB·새 파일·목록 밖 남김 · 70/90/50 기준 · 시험은 안 지움')
finally:
    shutil.rmtree(T, ignore_errors=True)
