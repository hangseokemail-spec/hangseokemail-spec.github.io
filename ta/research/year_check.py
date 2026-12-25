"""BUY와 SELL의 급락 차이를 해마다 갈라 본다. 결과는 by_year.json.

  python3 ta/research/year_check.py <B.npz> <members_history.csv>

그날그날 S&P 500에 들어 있던 회사, 급락은 다음 날 시가에 사서 60거래일 안에 종가로 20% 넘게 빠진 것(risk_check.py와 같다)."""
import json
import os
import sys

import risk_check as rc
import score_check as ck

HERE = os.path.dirname(os.path.abspath(__file__))
x = ck.table(sys.argv[1], rc.member(*sys.argv[1:3])[0], '2018-01-01')
x['dd'], x['up'] = x.dd.astype(float), (x.r60 > 0).astype(float)
out = {}
for y, g in [*x.groupby(x.date.str[:4]), ('last5', x[x.date >= rc.LATE]), ('all', x)]:
    out[y] = {k: dict(n=len(s), drop=round(float(s.dd.mean()), 4), up=round(float(s.up.mean()), 4)) for k, s in (('buy', g[g.st == 'buy']), ('sell', g[g.st == 'avoid']), ('every', g))}
with open(os.path.join(HERE, 'by_year.json'), 'w') as f:
    json.dump(out, f, indent=1)
