#!/usr/bin/env python3
"""듀엣 대신줍기 일감이 겹쳐 생기지 않는지 — python3 core/runner/test_command_handoff.py"""
import datetime as dt, glob, json, os, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import command_watch as C

now = dt.datetime(2026, 12, 31, 9, 0, tzinfo=C.KST)
with tempfile.TemporaryDirectory() as d:
    L, S, H = (os.path.join(d, x) for x in ('ledger', 'state', 'hub'))
    os.environ['SIG_TOKEN_bduet'] = 'x'
    os.makedirs(os.path.join(L, 'command'))
    os.makedirs(S)
    json.dump({'agents': {'b-duet': {'routine': 'r'}}}, open(os.path.join(L, 'command', 'board.json'), 'w'))
    jobs = lambda: sorted(glob.glob(os.path.join(H, 'core/b/inbox/*대신줍기.md')))

    def letter(name, minute):
        p = os.path.join(L, 'command', 'b-duet', 'inbox', name + '.md')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'w', encoding='utf-8').write('# x\n- 상태: 새편지\n')
        C.run(L, S, H, now + dt.timedelta(minutes=minute), lambda *a: (400, {}, None), say=lambda *a: None)

    letter('a', 0)
    assert len(jobs()) == 1
    letter('b', 5)
    assert len(jobs()) == 1, '안 잡힌 일감이 있는데 또 만듦'
    assert json.load(open(os.path.join(S, 'command_fired.json')))['b']['result'] == 'handoff'
    # 잡힌 일감은 치지 않는다: 이미 편지함을 읽었을 수 있다
    cl = os.path.join(H, 'core', 'claims', 'b-' + os.path.basename(jobs()[0])[:-3] + '.json')
    os.makedirs(os.path.dirname(cl))
    json.dump({'until': (now + dt.timedelta(hours=1)).isoformat()}, open(cl, 'w'))
    letter('c', 10)
    assert len(jobs()) == 2, '잡힌 일감만 있는데 새 편지를 넘기지 않음'
    # 처리 줄이 있으면 닫힌 일감
    for p in jobs():
        t = open(p, encoding='utf-8').read()
        open(p, 'w', encoding='utf-8').write('- 처리: 끝\n' + t)
    letter('d', 90)
    assert len(jobs()) == 3, '닫힌 일감 때문에 새 편지를 넘기지 않음'
print('통과')
