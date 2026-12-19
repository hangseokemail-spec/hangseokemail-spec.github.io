# 감지 문턱과 체결 속도: 급락 뒤 반등 감지기의 문턱(낙폭·힘)과 '그날 장 막판 체결(lag0)' vs '다음 장 종가(lag1)' vs 이틀 뒤
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flow_lib import *
from flow_detect import once, detect
SPYC = M['SPY']; out = {}
PER = [('고르기', F0, ISPL), ('밖', ISPL, N), ('1년', IDX[min(x for x in DATES if x >= WIN[2][1])], N)]
for dd in (-.08, -.10, -.15):
    for up in (1.0, 1.5, 2.0):
        F = {k: once(detect(k, dd=dd, up=up)[0]['a_급락뒤반등']) for k in THEMES}
        for lag in (0, 1, 2):
            for h in (5, 10):
                for pn, i0, i1 in PER:
                    d, v = [], []
                    for k in THEMES:
                        a = TI[k]; e = min(i1, N - h - 2); b = np.mean((a[i0+h:e+h] / a[i0:e] - SPYC[i0+h:e+h] / SPYC[i0:e]) * 100)
                        for i in np.where(F[k])[0]:
                            if i0 <= i < i1:
                                # 끝나는 날을 같게(신호일+h+1) 맞춰 늦게 산 값만 비교
                                x = (a[i+h+1] / a[i+lag] - SPYC[i+h+1] / SPYC[i+lag]) * 100 - b if i + h + 1 < N else np.nan
                                if not np.isnan(x): d.append(i); v.append(x)
                    lo, hi = boot(d, v, 800); out[f'낙폭{dd:.0%}|힘{up}|lag{lag}|h{h}|{pn}'] = [len(v), round(float(np.mean(v)), 2), round(float(lo), 2), round(float(hi), 2)]
json.dump(out, open(os.path.join(os.path.dirname(__file__), 'flow_speed.json'), 'w'), ensure_ascii=False, indent=0)
for dd in (-.08, -.10, -.15):
    for up in (1.0, 1.5, 2.0):
        for h in (5, 10): print(f'{dd:.0%} 힘{up} h{h}', ' || '.join(pn + ' ' + ' / '.join(f"{(v := out[f'낙폭{dd:.0%}|힘{up}|lag{l}|h{h}|{pn}'])[1]:+.1f}[{v[2]:+.1f},{v[3]:+.1f}]" for l in (0, 1, 2)) + f' n{v[0]}' for pn, _, _ in PER))
