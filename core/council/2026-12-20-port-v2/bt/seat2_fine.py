# 3차: 고른 틀(blend_sv·K8·고점 0.25·고점 대비 덜기) 둘레에서 버퍼·덜기선·테마 상한·맞춤 주기·계좌 안전선을 촘촘히. 고르기 구간 목표 함수로 순위, 안전선은 고르기 구간에서 거의 안 켜져 고르기로는 못 가림(원칙값 −20% 전량).
import json, itertools
from seat2_engine import *
from seat2_pick2 import obj, okw, nm
G = dict(score=['blend_sv', 'blend_v'], K=[8, 9], bufm=[3, 4, 6], near=[0.25], ex=['trail0.2', 'trail0.25', 'trail0.3', 'none0'], gate=['none', 'spy'], cap=[None, 3], eq=[4, 13])
res = []; cache = {}
for combo in itertools.product(*G.values()):
    p = dict(zip(G, combo)); d, tr, tu, h = run(**kw_of(p))
    for g, f in ((None, 0), (.15, 1.0), (.20, 1.0), (.20, .5), (.25, 1.0)):
        q = dict(p, guard=g, gf=f)
        if g: dd, gt, _ = guard(d, g, f); tt = tr+gt
        else: dd, tt = d, tr
        rep = report(dd, tt); res.append({'p': q, 'r': rep, 'o': obj(rep['고르기'])})
print('3차 조합', len(res))
res.sort(key=lambda x: x['o'], reverse=True)
def ln(x):
    r = x['r']; return f"{nm(x['p'])}·안전선{x['p']['guard']}×{x['p']['gf']} | 고르기 {r['고르기']['cagr']}/{r['고르기']['mdd']}/{r['고르기']['cap']}/{r['고르기']['tpy']} | 검증 {r['검증']['cagr']}/{r['검증']['mdd']}/{r['검증']['cap']} | 5년 {r['5년']['cagr']}/{r['5년']['mdd']} | 07~26 {r['2007~26']['cagr']}/{r['2007~26']['mdd']} {r['대세하락']} 바꿈 {r['2007~26']['tpy']}"
for x in res[:10]: print('>>', ln(x))
print('-- 안전선 −20%×1 묶음만, 고르기 순위')
sub = [x for x in res if x['p']['guard'] == .20 and x['p']['gf'] == 1.0]
for x in sub[:10]: print('>>', ln(x))
print('그 묶음 검증 통과 비율', round(np.mean([okw(x['r'], '검증') for x in sub]), 2), '장기 −30 통과', round(np.mean([x['r']['2007~26']['mdd'] >= -30 for x in sub]), 2), '/ 안전선 없음 묶음 검증 통과', round(np.mean([okw(x['r'], '검증') for x in res if not x['p']['guard']]), 2))
for g, f in ((None, 0), (.15, 1.0), (.20, 1.0), (.20, .5), (.25, 1.0)):
    s = [x for x in res if x['p']['guard'] == g and x['p']['gf'] == f]
    a = np.array([[x['r']['검증']['cagr'], x['r']['검증']['mdd'], x['r']['2007~26']['cagr'], x['r']['2007~26']['mdd'], x['r']['5년']['cagr'], x['r']['5년']['mdd']] for x in s])
    print('안전선', g, f, '중앙값 검증 CAGR/낙폭, 07~26 CAGR/낙폭, 5년', np.median(a, 0).round(1))
for c in (None, 3):
    s = [x for x in sub if x['p']['cap'] == c]
    a = np.array([[x['r']['검증']['mdd'], x['r']['2007~26']['mdd'], x['r']['5년']['cagr'], x['r']['2007~26']['cagr']] for x in s])
    print('테마 상한', c, '중앙값 검증낙폭·07~26낙폭·5년CAGR·07~26CAGR', np.median(a, 0).round(1))
json.dump([dict(p=x['p'], r=x['r']) for x in res], open('/home/user/hangseokemail-spec.github.io/core/council/2026-12-20-port-v2/bt/seat2_fine.json', 'w'), ensure_ascii=False, default=float)
