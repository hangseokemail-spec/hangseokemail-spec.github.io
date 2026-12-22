"""살아남은 규칙을 rivals.json으로 얼린다. python3 freeze.py <csv 폴더> <번식 결과 폴더> <rivals.json>"""
import json, sys
from evo import *
from real import ridge
M = load(sys.argv[1]); S = build(M); tr, te = split(S); us = cut(S, (S['mk'] == 'GSPC') & (S['yr'] >= 1967)); e = Env(tr); B = json.load(open(sys.argv[2] + '/breed.json'))
ban = {FE.index('world'), FE.index('us')}
new = lambda j: 21 if j == 23 else j                # 자리(pos)는 22번째로 당긴다
pick, P = [], []
for r in B['rules']:
    p = e.p(r['rule'])
    if any(t[0] in ban for t in r['rule']['t']) or min([np.abs(p - q).mean() for q in P], default=1) <= .045: continue
    pick.append(r); P.append(p)
NM = [('200일선 기울기', '200일선의 방향과 거리, 크게 오른 날을 함께 본다'), ('최근 열흘 속도', '200일선까지 거리와 최근 열흘 오름세를 본다'),
      ('하락 깊이와 반등 힘', '얼마나 깊이 빠졌고 얼마나 힘 있게 되돌리는지를 본다'), ('하락 깊이와 50일선', '빠진 깊이와 50일선 기울기를 본다'), ('200일선 거리와 출렁임', '200일선까지 거리와 출렁임이 잦아드는지를 본다'), ('반등 속도', '저점에서 얼마나 빠르게 올랐는지를 본다')]
assert len(pick) == len(NM)
X = e.Z.copy(); e.Z = X.copy(); e.Z[:, list(ban)] = 0; b = ridge(e, 30.0); e.Z = X
lin = dict(k=float(b[1]), c=float(b[0]), t=[[j, 0, 0, round(float(b[2 + j]), 4)] for j in range(len(FE)) if j not in ban])
R = [dict(id='now', kind='rule', name='지금 규칙', how='저점과 회복선 사이 어디쯤인지만 본다', k=1, c=0, t=[])]
R += [dict(id=f'b{i + 1}', kind='bred', name=n, how=h, k=r['rule']['k'], c=r['rule']['c'], t=r['rule']['t'], gen=r['gen']) for i, (r, (n, h)) in enumerate(zip(pick, NM))]
R += [dict(id='all22', kind='bred', name='지표 22개 고루', how='지표 22개를 모두 조금씩 섞는다', **lin), dict(id='mean', kind='mean', name='살아남은 규칙의 평균', how='자연선택으로 얻은 일곱 규칙의 답을 평균한다'),
      dict(id='ma200', kind='ma200', name='200일선 하나', how='200일선 위면 바닥, 아래면 데드캣'), dict(id='half', kind='half', name='하락 폭 절반', how='빠진 폭의 절반을 되찾으면 바닥')]
def P_(q, t, r):
    if r['kind'] == 'ma200': return np.where(q['over'], .8, .4)
    if r['kind'] == 'half': return np.where(q['frac'] > .5, .7, .3)
    if r['kind'] == 'mean': return np.mean([P_(q, t, x) for x in R if x['kind'] == 'bred'], 0)
    return t.p(r)
t, u = Env(te, e), Env(us, e); p0 = P_(te, t, R[0])
for r in R:
    p, pu = P_(te, t, r), P_(us, u, r); h, n = first_calls(te, p); hu, nu = first_calls(us, pu)
    r['exam'] = dict(score=round(100 * (1 - t.brier(p)), 1), hit=h, of=n, us=round(100 * (1 - u.brier(pu)), 1), diff=[round(100 * x, 1) for x in boot(te, (p0 - te['y']) ** 2 - (p - te['y']) ** 2, t.w)])
for r in R:
    r['t'] = [[new(x[0]), *x[1:]] for x in r.get('t', [])]
keep = [j for j in range(len(FE)) if j not in ban]
f1 = [np.where(te['rb'] == r)[0][0] for r in dict.fromkeys(te['rb'])]
json.dump(dict(born='2026-12-22', tried=B['tried'], study=dict(breed=[len(set(tr['mk'])), len(set(tr['rb']))], exam=[len(set(te['mk'])), len(f1)], always=round(100 * float(1 - te['y'][f1].mean())), fake95=round(100 * float(np.percentile([f['test'] for f in json.load(open(sys.argv[2] + '/fake.json'))], 95)), 1)),
     mu=[float(e.mu[j]) for j in keep], sd=[float(e.sd[j]) for j in keep], rules=R), open(sys.argv[3], 'w'), ensure_ascii=False, indent=1)
for r in sorted(R, key=lambda r: -r['exam']['score']): print(r['name'], r['exam'])
