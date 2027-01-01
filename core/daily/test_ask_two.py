"""python3 core/daily/test_ask_two.py — 물음 둘을 나란히, 계정이 겹치지 않게, 시간이 지나면 새로 시작하지 않는다."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ask
ask.tell = lambda b='': None
ask.asked = lambda led, b: os.path.getmtime(b + '.md')
T = [0]; LIVE = {False: 0, True: 0}; LOG = []


class P:
    def __init__(s, b, flip):
        assert not LIVE[flip], '한 계정에 둘'
        assert flip or not os.path.basename(b).startswith('A-')
        LIVE[flip] = 1; s.end, s.flip = T[0] + 300, flip; LOG.append((T[0], os.path.basename(b), flip))

    def poll(s):
        if T[0] < s.end:
            return None
        LIVE[s.flip] = 0
        return 0


def nap(n): T[0] += n


def go(names, tight=False):
    T[0] = 0; LOG.clear()
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(d + '/daily/ask')
        for i, n in enumerate(names):
            p = f'{d}/daily/ask/{n}.md'; open(p, 'w').write('x'); os.utime(p, (i, i))
        ask.main(d, run=P, now=lambda: T[0], nap=nap, tight=lambda: tight)
    return list(LOG)


a = go(['패턴', '가', 'A-나'])
assert a[0][1] == '패턴' and a[1][0] == 0 and len(a) == 3, a
b = go([f'q{i}' for i in range(9)])
assert len(b) == 6 and max(x[0] for x in b) < ask.LAST_START, b
assert len(go(['A-1', 'A-2'])) == 2
assert go([]) == []
c = go(['가', 'A-나', '다'], True)
assert [x[0] for x in c] == [0, 300, 600] and len(c) == 3, c      # 눌려 있으면 하나씩
with tempfile.TemporaryDirectory() as d:
    os.makedirs(d + '/daily/ask')
    for i, n in enumerate(['한눈에-1', 'A-한눈에-1-확인', '교열']):
        p = f'{d}/daily/ask/{n}.md'; open(p, 'w').write('x'); os.utime(p, (i, i))
    w = lambda h: [os.path.basename(b) for b in ask.waiting(d, h)]
    assert w(0) == ['교열', '한눈에-1', 'A-한눈에-1-확인'], w(0)
    assert w(21) == w(6) == ['교열']
with tempfile.TemporaryDirectory() as d:
    os.makedirs(d + '/daily/ask')
    for i, n in enumerate(['acct-1', '견줌', '0103-보안', '크레딧-가', '0102-나']):
        p = f'{d}/daily/ask/{n}.md'; open(p, 'w').write('x'); os.utime(p, (i, i))
    assert [os.path.basename(b) for b in ask.waiting(d, 12)] == ['크레딧-가', '0103-보안', '0102-나', 'acct-1', '견줌']
print('통과 6')
