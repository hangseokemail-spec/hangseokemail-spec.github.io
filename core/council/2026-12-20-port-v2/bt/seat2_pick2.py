# 2차 격자 고르기: 고르기 구간(2021-01~2024-12)만으로 순위. 순서 ① CAGR 칸(≥15:2, ≥12:1) ② 낙폭 칸(≥−20:3, ≥−25:2, ≥−30:1) ③ 포착률 ④ 바꾼 횟수 적음.
import json, glob, math, numpy as np
from statistics import NormalDist
B = '/home/user/hangseokemail-spec.github.io/core/council/2026-12-20-port-v2/bt/'
G = [g for f in sorted(glob.glob(B+'seat2_grid2_*.json')) for g in json.load(open(f))]
G1 = json.load(open(B+'seat2_grid.json'))
def cb(x): return 2 if x >= 15 else 1 if x >= 12 else 0
def mb(x): return 3 if x >= -20 else 2 if x >= -25 else 1 if x >= -30 else 0
def obj(r): return (cb(r['cagr']), mb(r['mdd']), r['cap'], -r['tpy'])
def okw(r, w, bear_ok=False): return r[w]['cagr'] >= 12 and r[w]['mdd'] >= (-40 if bear_ok else -30)
for g in G: g['o'] = obj(g['r']['고르기'])
G.sort(key=lambda g: g['o'], reverse=True)
def nm(p): return f"{p['score']}·K{p['K']}·buf×{p['bufm']}·고점{p['near']}·{p['ex']}·{p['gate']}·cap{p['cap']}·eq{p['eq']}"
def line(g):
    r = g['r']; return f"{nm(g['p'])} | 고르기 {r['고르기']['cagr']}/{r['고르기']['mdd']}/{r['고르기']['cap']}/{r['고르기']['tpy']} | 검증 {r['검증']['cagr']}/{r['검증']['mdd']}/{r['검증']['cap']} | 5년 {r['5년']['cagr']}/{r['5년']['mdd']} 2년 {r['2년']['cagr']}/{r['2년']['mdd']} 1년 {r['1년']['cagr']}/{r['1년']['mdd']} | 07~26 {r['2007~26']['cagr']}/{r['2007~26']['mdd']} 하락 {r['대세하락']} 연바꿈 {r['2007~26']['tpy']}"
print('2차 조합', len(G), '1차', len(G1), '합계', len(G)+len(G1))
f1 = [g for g in G if okw(g['r'], '고르기')]; f2 = [g for g in f1 if okw(g['r'], '검증')]
f3 = [g for g in f2 if g['r']['2007~26']['mdd'] >= -40]
print('고르기 통과', len(f1), '검증도', len(f2), '장기 낙폭 −40 안까지', len(f3))
print('== 고르기 순위 상위 15')
for g in G[:15]: print(line(g))
# 이웃 안정성: 한 칸만 바꾼 이웃들의 검증 결과 중앙값
keys = ['score', 'K', 'bufm', 'near', 'ex', 'gate', 'cap', 'eq']
idx = {tuple(str(g['p'][k]) for k in keys): g for g in G}
def nbrs(g):
    out = []
    for h in G:
        if sum(str(h['p'][k]) != str(g['p'][k]) for k in keys) == 1: out.append(h)
    return out
print('== 상위 5의 이웃(한 칸 바꿈) 고르기·검증 중앙값')
for g in G[:5]:
    nb = nbrs(g); a = np.array([[h['r']['고르기']['cagr'], h['r']['고르기']['mdd'], h['r']['검증']['cagr'], h['r']['검증']['mdd'], h['r']['2007~26']['mdd']] for h in nb])
    print(nm(g['p']), len(nb), np.median(a, 0).round(1), '검증 통과 비율', round(np.mean([okw(h['r'], '검증') for h in nb]), 2))
# 디플레이트 샤프(일 단위, 정규 근사): 시험 수 = 1차+2차
sh = np.array([g['r']['고르기']['sharpe'] for g in G+G1])/252**.5; Nn = len(sh); T = 1003
e = 0.5772156649; z = NormalDist().inv_cdf; s0 = sh.std()*((1-e)*z(1-1/Nn)+e*z(1-1/(Nn*math.e)))
for g in G[:3]:
    b = g['r']['고르기']['sharpe']/252**.5
    print('DSR', nm(g['p']), round(NormalDist().cdf((b-s0)*math.sqrt(T-1)/math.sqrt(1+.5*b*b)), 3), '우연 최고 연샤프', round(s0*252**.5, 2))
print('== 검증·장기까지 통과한 것(참고, 고르기에 쓰지 않음) 고르기 순위순 상위 12')
for g in f3[:12]: print(G.index(g), line(g))
json.dump({'top': [dict(p=g['p'], r=g['r']) for g in G[:30]], 'pass_all': [dict(rank=G.index(g), p=g['p'], r=g['r']) for g in f3[:40]]}, open(B+'seat2_pick2.json', 'w'), ensure_ascii=False, default=float)
