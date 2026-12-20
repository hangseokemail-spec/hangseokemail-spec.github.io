# 연구석 1 — 추천안·예비안 최종 숫자, 비용 민감도, 12/18 구성, 다중 시험 보정, 낙폭-수익 경계
import json, numpy as np
from math import erf, sqrt, e
from statistics import NormalDist
from seat1_hybrid import *
from seat1_base import base
ND = NormalDist()
A = dict(fixed=['SMH', 'QQQ'], cw=.6, crule='sma', K=5, buf=2, score_k='k13612', core_free='fb', fb='DEFX', F=5)   # 고르기 목표 함수 1등
B = dict(fixed=['SMH', 'QQQ'], cw=.6, crule='sma', K=4, buf=4, score_k='a3612', core_free='rot', fb='BIL', F=10)  # 예비: 적게 바꾸고 더 벌지만 포착 낮음
OUT = {}
P0, P1 = D('2021-01-04'), D('2024-12-31') + 1
for nm, kw in (('추천A', A), ('예비B', B)):
    r, c, W, T = run2(**kw); o = report(r, c)
    r3, c3, _, _ = run2(**dict(kw, cost=.0015)); o['비용0.15%'] = {k: v for k, v in report(r3, c3).items()}
    cash = W[T.index('BIL')] + W[T.index('SHY')]; i7 = D('2007-01-03')
    o['평균 단기채·현금 몫%'] = round(float(cash[i7:].mean()) * 100, 1); o['최대 단기채·현금 몫%'] = round(float(cash[i7:].max()) * 100, 1)
    o['방어주 바구니 평균%'] = round(float(W[T.index('DEF')][i7:].mean()) * 100, 1)
    o['평균 보유 수'] = round(float(((W[:-3, i7:] > 1e-6).sum(0) + (W[-3:, i7:] > 1e-6).sum(0)).mean()), 1)
    o['최대 보유 수'] = int(((W[:-3, i7:] > 1e-6).sum(0) + (W[-3:, i7:] > 1e-6).sum(0)).max())
    # 해마다 수익
    yr = {}
    for y in range(2007, 2027):
        a = D(f'{y}-01-02'); z = D(f'{y+1}-01-02') if y < 2026 else N; yr[y] = round((np.prod(1 + r[a:z]) - 1) * 100, 1)
    o['해마다'] = yr
    # 12/18 종가 신호(다음 장 체결 목표)
    i = N - 1; w = W[:, i]; now = []
    for j, t in enumerate(T):
        if w[j] > 1e-6:
            row = dict(자산=t, 몫=round(float(w[j]) * 100, 1))
            if t in PX and t not in ('BIL', 'SHY'):
                p = PX[t]; s2 = sma(p, 200)
                row.update(종가=round(float(p[i]), 2), 가격200일선=round(float(s2[i]), 2), 총수익12개월=round(float(M[252][t][i]) * 100, 1) if t in M[252] else None,
                           점수=round(float(score(kw['score_k'], t, i)) * 100, 1) if t in M[252] else None)
            now.append(row)
    o['12/18 구성'] = now
    x = r[P0:P1]; o['샤프_고르기'] = round(float(x.mean() / x.std() * np.sqrt(252)), 3)
    o['_r'] = r; OUT[nm] = o
# SMH 상태(축 반 몫 여부)
i = N - 1
OUT['축 상태'] = {t: dict(종가=float(PX[t][i]), 가격200일선=round(float(sma(PX[t], 200)[i]), 2), 총수익선200위=bool(TRI[t][i] > SMA200[t][i]), 총수익12개월=round(float(M[252][t][i]) * 100, 1),
                       단기채12개월=round(float(CASH12[i]) * 100, 1)) for t in ('SMH', 'QQQ')}
# 회전 후보 순위(12/18, 묶음 하나에 하나 유니버스, SMH·QQQ 등 AI 묶음 뺀 것)
U = [t for t in U_DEDUP if t not in AI]
rk = []
for t in U:
    if np.isnan(M[252][t][i]): continue
    rk.append(dict(자산=t, k13612=round(float(score('k13612', t, i)) * 100, 1), a3612=round(float(score('a3612', t, i)) * 100, 1), 선200위=bool(TRI[t][i] > SMA200[t][i]),
                   종가=round(float(PX[t][i]), 2), 가격200일선=round(float(sma(PX[t], 200)[i]), 2)))
OUT['회전 후보 순위 12/18'] = sorted(rk, key=lambda d: -d['k13612'])[:14]
# 다중 시험 보정(최저 기대 샤프 디플레이트, Bailey & López de Prado 2014)
G1 = json.load(open('seat1_grid1.json')); G2 = json.load(open('seat1_grid2.json')); GH = json.load(open('seat1_grid_h.json'))
ntot = len(G1) + len(G2) + len(GH) + 7 + 7
sh = np.array([o['샤프_고르기'] for o in GH + G1 + G2]); g = .5772
Z = (1 - g) * ND.inv_cdf(1 - 1 / ntot) + g * ND.inv_cdf(1 - 1 / (ntot * e))
SR0 = float(sh.std()) * Z
def dsr(r):
    x = r[P0:P1]; s = x.mean() / x.std(); sk = ((x - x.mean()) ** 3).mean() / x.std() ** 3; ku = ((x - x.mean()) ** 4).mean() / x.std() ** 4; Tn = len(x)
    return ND.cdf((s - SR0 / np.sqrt(252)) * np.sqrt(Tn - 1) / np.sqrt(1 - sk * s + (ku - 1) / 4 * s * s))
OUT['다중시험'] = dict(시험한조합=ntot, 고르기샤프_표준편차=round(float(sh.std()), 3), 기대최고샤프_우연=round(SR0, 3),
                    추천A_DSR=round(float(dsr(OUT['추천A']['_r'])), 3), 예비B_DSR=round(float(dsr(OUT['예비B']['_r'])), 3))
# 이웃 안정성: A·B에서 한 칸씩 바꾼 이웃의 고르기·검증·장기 CAGR/MDD 중앙값
def nb(kw0):
    out = []
    for o in GH:
        k = o['kw']; d = 0
        if k['core'] != 'fix2': continue
        for a, b in (('cw', 'cw'), ('crule', 'crule'), ('K', 'K'), ('buf', 'buf'), ('score_k', 'score_k'), ('core_free', 'core_free'), ('F', 'F')):
            if k[a] != kw0[b]: d += 1
        if d == 1: out.append(o)
    f = lambda p, m: float(np.median([o[p][m] for o in out]))
    return dict(이웃수=len(out), 고르기=(f('고르기21~24', 'CAGR'), f('고르기21~24', 'MDD')), 검증=(f('검증25~26', 'CAGR'), f('검증25~26', 'MDD')), 장기=(f('2007~26', 'CAGR'), f('2007~26', 'MDD')),
                세관문통과비율=round(np.mean([all(o[p]['CAGR'] >= 12 and o[p]['MDD'] >= -30 for p in ('고르기21~24', '검증25~26', '2007~26')) for o in out]), 2))
OUT['이웃'] = {'추천A': nb(A), '예비B': nb(B)}
# 낙폭-수익 경계(모든 격자, 2007~26와 5년): 낙폭 하한별 최고 CAGR
ALL = GH + G1 + G2
fr = {}
for X in (-20, -25, -30, -35, -40):
    for p in ('2007~26', '5년'):
        c = [o for o in ALL if o[p]['MDD'] >= X]
        fr[f'{p} 낙폭≥{X}%'] = max([o[p]['CAGR'] for o in c]) if c else None
fr2 = {}
for X in (-20, -25, -30):   # 고르기·검증·장기 모두 낙폭 ≥X 일 때 장기 CAGR 최고(과최적화 덜한 경계)
    c = [o for o in ALL if all(o[p]['MDD'] >= X for p in ('고르기21~24', '검증25~26', '2007~26'))]
    fr2[f'세 구간 낙폭≥{X}%'] = dict(장기최고=max(o['2007~26']['CAGR'] for o in c), 오년최고=max(o['5년']['CAGR'] for o in c), 수=len(c)) if c else None
OUT['경계'] = fr; OUT['경계_세구간'] = fr2
rb, cb = base(); OUT['기준선 a4 재현'] = report(rb, cb)
rows = {}
for nm in ('추천A', '예비B'):
    OUT[nm].pop('_r')
json.dump(OUT, open('seat1_final.json', 'w'), ensure_ascii=False, indent=1, default=float)
print(json.dumps(OUT, ensure_ascii=False, default=float, indent=0)[:9000])
