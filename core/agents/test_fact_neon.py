"""python3 core/agents/test_fact_neon.py"""
import json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fact_neon as F
led = tempfile.mkdtemp(); os.makedirs(os.path.join(led, F.DIR)); q = os.path.join(led, F.DIR, '글.md')
open(q, 'w').write('지시\n---\n' + '\n'.join(f'{i}. 매출은 {i}억 달러다.' for i in range(1, 27)) + '\n\n출처\n[1] 공시 https://a.b\n')
def ans(t):
    ns = [int(x) for x in t.rsplit('이번에 볼 문장: ', 1)[1].split(',')]
    return '```\n' + '\n'.join(json.dumps({'n': n, 'got': '틀림' if n == 3 else '맞음', 'fix': '4억', 'why': 'x', 'src': '' if n == 5 else 'https://a.b'}, ensure_ascii=False) for n in ns if n != 7) + '\n```', 1.5, 6
assert F.main(led, True) == 1
F.ask = ans; F.main(led); t = open(q[:-3] + '.답.md').read()
assert '맞음 23, 틀림 1, 단서 0, 못 봄 2' in t and '{"n": 3' in t and '{"n": 7' in t and '{"n": 5' in t, t
assert abs(F.spent(led) - 1.5) < 1e-6 and F.main(led, True) == 0
def no(t): raise RuntimeError('통로 402')
open(os.path.join(led, F.DIR, '둘.md'), 'w').write(open(q).read()); F.ask = no; F.main(led); assert len(F.todo(led)) == 1
F.CAP = 1.5; assert F.main(led, True) == 0
print('통과')
