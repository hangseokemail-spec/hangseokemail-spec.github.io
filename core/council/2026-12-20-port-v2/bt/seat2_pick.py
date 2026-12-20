# 격자에서 고르기 구간만으로 고름 → 검증·장기 그대로. 디플레이트 샤프(Bailey·López de Prado)와 이웃 안정성.
import json, numpy as np, math
from statistics import NormalDist
G = json.load(open('/home/user/hangseokemail-spec.github.io/core/council/2026-12-20-port-v2/bt/seat2_grid.json'))
def key(p): return '|'.join(f'{k}={p[k]}' for k in sorted(p))
# 목표 함수(고르기 구간만): ① CAGR ≥ 12 ② 낙폭 ≥ −30 → 통과한 것 중 ③ 포착률 높은 순 ④ 바꾼 횟수 적은 순. CAGR 15 넘으면 동점 취급(목표 달성).
def ok(r, w='고르기'): return r[w]['cagr'] >= 12 and r[w]['mdd'] >= -30
feas = [g for g in G if ok(g['r'])]
print('조합', len(G), '고르기 통과', len(feas), '검증도 통과', sum(ok(g['r'], '검증') for g in feas))
def obj(g):
    r = g['r']['고르기']; return (min(r['cagr'], 15), r['cap'], -r['tpy'])
feas.sort(key=obj, reverse=True)
def line(g):
    r = g['r']; p = g['p']
    return f"{p['score']} K{p['K']} buf×{p['bufm']} near{p['near']} {p['ex']} {p['gate']} cap{p['cap']} | 고르기 {r['고르기']['cagr']}/{r['고르기']['mdd']}/{r['고르기']['cap']}/{r['고르기']['tpy']} | 검증 {r['검증']['cagr']}/{r['검증']['mdd']}/{r['검증']['cap']} | 5년 {r['5년']['cagr']}/{r['5년']['mdd']} | 07~26 {r['2007~26']['cagr']}/{r['2007~26']['mdd']} 하락 {r['대세하락']}"
for g in feas[:25]: print(line(g))
# 디플레이트 샤프: 고르기 구간 샤프의 시험 간 분산으로 '시험 N번 중 최고' 기대값을 빼고 본다(일간 샤프 기준, 왜도·첨도 보정은 근사로 생략 → 보수적이지 않음 주의).
sh = np.array([g['r']['고르기']['sharpe'] for g in G]); Nn = len(G); T = 1003
e = 0.5772156649; z = NormalDist().inv_cdf
sr0 = sh.std()*((1-e)*z(1-1/Nn)+e*z(1-1/(Nn*math.e)))
best = feas[0]['r']['고르기']['sharpe']
bd, s0d = best/252**.5, sr0/252**.5
dsr = NormalDist().cdf((bd-s0d)*math.sqrt(T-1)/math.sqrt(1+0.5*bd**2))
print('연 샤프 분산', round(sh.std(), 3), '기대 최고(우연)', round(sr0, 2), '고른 안 샤프', best, 'DSR', round(dsr, 3))
