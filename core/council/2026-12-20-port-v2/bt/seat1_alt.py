# 연구석 1 — 예비안(추천안의 회전 6자리판 = 보유 8개) 숫자와 비용 민감도, 12/18 구성
import json, numpy as np
from seat1_hybrid import *
C = dict(fixed=['SMH', 'QQQ'], cw=.6, crule='sma', K=6, buf=4, score_k='a3612', core_free='rot', fb='BIL', F=10)
o = {}
r, c, W, T = run2(**C); o['기본'] = report(r, c)
r3, c3, _, _ = run2(**dict(C, cost=.0015)); o['비용0.15%'] = report(r3, c3)
o['12/18 구성'] = {T[j]: round(float(W[j, -1]) * 100, 1) for j in range(len(T)) if W[j, -1] > 1e-6}
cash = W[T.index('BIL')] + W[T.index('SHY')]; o['단기채 최대%'] = round(float(cash[D('2007-01-03'):].max()) * 100, 1)
json.dump(o, open('seat1_alt.json', 'w'), ensure_ascii=False, indent=1, default=float); print(json.dumps(o, ensure_ascii=False, default=float))
