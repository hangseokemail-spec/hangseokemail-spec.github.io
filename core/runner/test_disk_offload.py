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
    # 하루 한 번(routine)은 덜 찼어도 날짜 지난 것을 옮기고, 작은 캐시는 남긴다
    d4, c4 = put('docs/r.pdf', 30), put('cache/x/b', 0); D.df = lambda p='/': {'pct': 40, 'used_gb': 20.0, 'total_gb': 57.0}
    c = json.load(open(conf)); c.update(cache_keep_mb=1, causes=[{'name': '문서', 'paths': ['docs'], 'limit_gb': -1, 'rule': 'r'}, {'name': '없음', 'paths': ['nope'], 'limit_gb': 1, 'rule': 'r'}])
    json.dump(c, open(conf, 'w'))
    D.offload(conf_path=conf); assert os.path.exists(d4)
    D.offload(conf_path=conf, routine=True); assert not os.path.exists(d4) and os.path.exists(c4) and all(map(os.path.exists, keep))
    put('cache/x/big', 0, b'0' * 3_000_000); D.offload(conf_path=conf, routine=True); assert not os.path.exists(c4)
    # 원인별 크기 기록: 이레 전과 견줘 하루에 느는 양과 70%까지 남은 날
    g = os.path.join(T, 'g.json'); day = lambda n: f'{D.now() - D.dt.timedelta(days=n):%Y-%m-%d}'
    json.dump({'days': {day(20): {'전체': 1}, day(5): {'전체': 15.0, '문서': 0}}}, open(g, 'w'))
    over = D.growth(c, g); j = json.load(open(g))
    assert len(over) == 1 and over[0].startswith('문서') and j['per_day_gb']['전체'] == 1.0 and j['days_to_start'] == 20 and len(j['days']) == 3, j
    # 1/2 하루만 두기: 목록(keep)에 적힌 것과 목록 뒤에 온 것은 남기고, 끝난 대화의 데이터베이스는 그 자리에만 허락, 남긴 키 파일은 이름을 적음
    D.df = lambda p='/': {'pct': 75}
    with open(conf, 'w') as f:
        json.dump({'start_pct': 70, 'urgent_pct': 90, 'goal_pct': 50, 'dest': 'd:보관', 'caches': [], 'move': [
            {'path': 'rp', 'days': 1, 'urgent_days': 1, 'keep': 'state/k.json', 'days_no_keep': 21}, {'path': 'chat', 'pack': True, 'db': True, 'days': 1, 'urgent_days': 1}]}, f)
    a1, a2 = put('rp/old.pdf', 9), put('rp/pool.pdf', 9)
    c1, c2, c3 = put('chat/a.db', 2), put('chat/b.db', .5), put('chat/k.txt', 3, b'gh' + b'p_' + b'A' * 36)
    D.offload(conf_path=conf)
    assert os.path.exists(a1) and not os.path.exists(c1) and os.path.exists(c2) and os.path.exists(c3), '목록이 없으면 예전 기한대로'
    assert json.load(open(os.path.join(S, 'state/offload_held.json'))) == sorted(json.load(open(os.path.join(S, 'state/offload_held.json')))) and 'chat/k.txt' in json.load(open(os.path.join(S, 'state/offload_held.json')))
    w1, w2 = put('chat/w.db', 3), put('chat/w.db-wal', 3)
    D.offload(conf_path=conf)
    assert os.path.exists(w1) and os.path.exists(w2), '짝이 남은 데이터베이스는 둘 다 남긴다'
    os.remove(w1); os.remove(w2)
    real = time.time
    D.write(os.path.join(S, 'state/k.json'), {'at': real(), 'files': a2})
    D.time.time = lambda: real() + 2 * 86400
    D.offload(conf_path=conf)
    D.time.time = real
    assert os.path.exists(a1) and os.path.exists(a2), '목록의 모양이 상했으면 예전 기한대로'
    D.write(os.path.join(S, 'state/k.json'), {'at': time.time() + 60, 'files': [a2]})
    D.offload(conf_path=conf)
    assert os.path.exists(a1), '서버에 놓인 지 하루가 안 됨'
    real = time.time
    D.time.time = lambda: real() + 2 * 86400
    try:
        D.offload(conf_path=conf)
        assert not os.path.exists(a1) and os.path.exists(a2)
        a3 = put('rp/new.pdf', 9)
        D.write(os.path.join(S, 'state/k.json'), {'at': real() - 3600, 'files': []})
        D.offload(conf_path=conf)
        assert os.path.exists(a3), '목록을 적은 뒤에 온 것은 아직 안 본 것'
    finally:
        D.time.time = real
    print('통과: 대조된 것만 지움 · 키·DB·새 파일·목록 밖 남김 · 70/90/50 기준 · 시험은 안 지움')
finally:
    shutil.rmtree(T, ignore_errors=True)
