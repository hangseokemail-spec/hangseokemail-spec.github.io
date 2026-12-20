# 연구석 1 — 예비B·추천 규칙이 12/18 종가에 가리키는 덜기선·다시 들 값(총수익 기준선을 가격으로 바꿔 적음)
import json, numpy as np
from seat1_hybrid import *
i = N - 1; i0 = D('2006-06-01')
out = {'다음 점검일(10거래일 주기, 12/18이 점검일인가)': bool((i - i0) % 10 == 0), '12/18부터 다음 점검까지 남은 거래일': int((10 - (i - i0) % 10) % 10)}
def line(t):
    p = PX[t][i]; k = SMA200[t][i] / TRI[t][i]
    lv = dict(종가=round(float(p), 2), 추세선_가격환산=round(float(p * k), 2), 거리pct=round(float((1 / k - 1) * 100), 1))
    lv['12개월이_단기채와_같아지는_가격'] = round(float(p * (1 + CASH12[i]) / (1 + M[252][t][i])), 2)
    return lv
U = [t for t in U_DEDUP if t not in AI]
rk = sorted([(score('a3612', t, i), t) for t in U if not np.isnan(M[252][t][i]) and TRI[t][i] > SMA200[t][i]], reverse=True)
out['회전 a3612 순위(200선 위만)'] = [dict(순위=k + 1, 자산=t, 점수=round(float(s) * 100, 1), **line(t)) for k, (s, t) in enumerate(rk[:10])]
out['축'] = {t: line(t) for t in ('SMH', 'QQQ')}
json.dump(out, open('seat1_now.json', 'w'), ensure_ascii=False, indent=1, default=float); print(json.dumps(out, ensure_ascii=False, default=float))
