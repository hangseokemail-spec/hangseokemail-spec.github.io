#!/usr/bin/env python3
"""지휘 우편함 묵은 편지 알림 시험 — python3 core/runner/test_command_stale.py"""
import datetime as dt, glob, os, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import command_watch as C

now = dt.datetime(2026, 12, 23, 9, 0, tzinfo=C.KST)
with tempfile.TemporaryDirectory() as d:
    L, S, H = (os.path.join(d, x) for x in ('ledger', 'state', 'hub'))

    def put(who, box, name, state='새편지'):
        p = os.path.join(L, 'command', who, box, name + '.md')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'w', encoding='utf-8').write(f'# 비밀제목\n- 상태: {state}\n')

    put('dot', 'inbox', '20261218-2015-dot-a')
    put('dot', 'inbox', '20261222-2015-dot-새것')
    put('muse', 'inbox', '20261214-1335-muse-답옴'); put('muse', 'outbox', '20261214-1335-muse-답옴')
    put('muse', 'inbox', '20261214-1335-muse-닫힘', '끝남')
    put('b-duet', 'inbox', '20261210-1000-b-duet-x', '가져감')
    assert C.stale(L, now) == {'dot': ['20261218-2015-dot-a']}, C.stale(L, now)
    said = []
    letters = lambda: glob.glob(os.path.join(H, 'core/signal/hq/inbox/*묵은편지.md'))
    C.run(L, S, H, now, None, say=said.append)
    assert len(letters()) == 1
    t = open(letters()[0], encoding='utf-8').read()
    assert 'dot 1장' in t and '비밀제목' not in t and '20261218' not in t, t
    C.run(L, S, H, now + dt.timedelta(minutes=5), None, say=said.append)
    assert len(letters()) == 1, '같은 편지로 두 번 알림'
    put('pickle', 'inbox', '20261219-0900-pickle-b')
    C.run(L, S, H, now + dt.timedelta(minutes=10), None, say=said.append)
    assert len(letters()) == 2
print('통과')
