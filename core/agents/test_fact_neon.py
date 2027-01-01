"""python3 core/agents/test_fact_neon.py"""
import json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fact_neon as F; F.N = 30
led = tempfile.mkdtemp(); d = os.path.join(led, F.DIR); os.makedirs(d); q = os.path.join(d, '가.md'); calls = []
text = '지시\n---\n' + '\n'.join(f'{i}. 매출은 {i}억 달러다.' for i in range(1, 76)) + '\n\n출처\n[1] 공시 https://a.b\n'
open(q, 'w').write(text); os.symlink('/etc/hostname', os.path.join(d, '밖.md'))
def ans(t):
    ns = [int(x) for x in t.rsplit('이번에 볼 문장: ', 1)[1].split(',')]; calls.append(ns)
    if 61 in ns and len(calls) == 3: raise F.Free('통로 429')
    return '```\n' + '\n'.join(json.dumps({'n': n, 'got': '틀림' if n == 3 else '맞음', 'fix': '4억', 'why': 'x', 'src': '' if n == 5 else 'https://a.b'}, ensure_ascii=False) for n in ns if n != 7) + '\n```', .5, 2
assert F.todo(led) == [q] and F.main(led, True) == 1
F.ask = ans; F.main(led); assert not os.path.exists(q[:-3] + '.답.md') and abs(F.spent(led) - 1) < 1e-6      # 셋째에서 끊김: 받은 것만 둔다
F.main(led); assert [len(c) for c in calls] == [30, 30, 15, 15]                                                  # 남은 문장만 잇는다
t = open(q[:-3] + '.답.md').read(); assert '맞음 72, 틀림 1, 단서 0, 못 봄 2' in t and '{"n": 7' in t and '{"n": 5' in t, t
assert F.main(led, True) == 0 and not [x for x in os.listdir(d) if '중간' in x or 'tmp' in x]
open(os.path.join(d, '나.md'), 'w').write(text); n = len(calls); F.CAP = 1.5 + F.MOST + .6
F.main(led); assert len(calls) == n + 2 and F.spent(led) + F.MOST <= F.CAP + .5 and F.main(led, True) == 0       # 넘을 수 있으면 보내지 않는다
os.remove(os.path.join(led, F.LOG)); os.makedirs(os.path.join(led, F.LOG))
try: F.main(led); raise SystemExit('장부를 못 읽는데 보냄')
except OSError: assert len(calls) == n + 2
os.rmdir(os.path.join(led, F.LOG)); [os.remove(os.path.join(d, x)) for x in os.listdir(d)]; F.CAP = 8
open(os.path.join(d, '가.md'), 'w').write('모양이 틀림'); open(os.path.join(d, '나.md'), 'w').write(text)
def cut(t): raise RuntimeError('통로에 닿지 못함')
F.ask = cut; F.main(led); assert F.spent(led) == F.MOST                                                          # 얼마인지 모르면 잡아 둔 값을 둔다
F.ask = ans; F.main(led); assert os.path.exists(os.path.join(d, '나.답.md')) and not os.path.exists(os.path.join(d, '가.답.md'))
print('통과')
