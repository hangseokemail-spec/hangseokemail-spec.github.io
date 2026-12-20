# 연구석 2: 고른 규칙 하나를 받아 (1) 비용 0.15% (2) 생존 편향 추정 (3) 12/18 구성. 사용: python3 seat2_bias.py '<json 파라미터>' 이름
import json, sys
from seat2_engine import *
p = json.loads(sys.argv[1]); tag = sys.argv[2]
exk, exv = parse_ex(p['ex'])
o = {'p': p}
d, tr, h, gw = run_full(p); o['기본'] = report(d, tr); st = dict(run.state)
c_ = np.cumprod(1+d); dd_ = c_/np.maximum.accumulate(c_)-1; a0 = WINS['2007~26'][0]; j = a0+np.argmin(dd_[a0:]); pk = a0+np.argmax(c_[a0:j+1])
o['07~26 최대낙폭 구간'] = [str(DATES[pk]), str(DATES[j]), round(float(dd_[j])*100, 1)]
o['안전선 켜진 날 비율%'] = round(float((gw[a0:] > 0).mean())*100, 1) if gw is not None else 0
o['안전선 지금'] = (float(gw[-1]) if gw is not None else 0, round(float(dd_[-1])*100, 1))
o['그림자 곡선 20일 최고 대비(다시 켤 값)%'] = round(float(np.cumprod(1+run(**kw_of(p))[0])[-1]/rmax(np.cumprod(1+run(**kw_of(p))[0])[:, None], 20)[-2, 0]-1)*100, 2)
d2, tr2, _, _ = run_full(p, cost=.0015); o['비용0.15%'] = report(d2, tr2)
kw = None
allc = [COL[t] for t in TRADE]
etf = [COL[t] for t in TRADE if t in ETFS]
d3, tr3, _, _ = run_full(p, univ=etf); o['ETF만'] = report(d3, tr3)
# 뒤늦게 아는 승자 빼기: 2007~26(또는 상장 뒤) 연 총수익 상위 20개 종목(ETF 아님)을 후보에서 뺌
def cg(c):
    v = TRI[:, c]; ok = ~np.isnan(v); 
    if ok.sum() < 252: return -9
    a = np.argmax(ok); return (v[-1]/v[a])**(252/(N-a))-1
st_only = [c for c in allc if NAMES[c] not in ETFS]
win = sorted(st_only, key=lambda c: -cg(c))[:20]
o['빼낸 승자20'] = [NAMES[c] for c in win]
d4, tr4, _, _ = run_full(p, univ=[c for c in allc if c not in win]); o['승자20 뺌'] = report(d4, tr4)
old = [c for c in allc if AGE[wi(dt.date(2007, 1, 3)), c] >= 252]
d5, tr5, _, _ = run_full(p, univ=old); o['2006년 전 상장만'] = report(d5, tr5)
rng = np.random.default_rng(1220); sub = []
for k in range(20):
    u = list(rng.choice(allc, int(len(allc)*.7), replace=False))
    if COL['SPY'] not in u: u.append(COL['SPY'])
    dd_, tt, _, _ = run_full(p, univ=u); rr = report(dd_, tt); sub.append((rr['5년']['cagr'], rr['5년']['mdd'], rr['2007~26']['cagr'], rr['2007~26']['mdd']))
sub = np.array(sub); o['무작위70%_20번'] = {'5년CAGR 중앙/5%': [float(np.median(sub[:, 0])), float(np.percentile(sub[:, 0], 5))], '5년낙폭 중앙/최악': [float(np.median(sub[:, 1])), float(sub[:, 1].min())],
                                          '07~26CAGR 중앙/5%': [float(np.median(sub[:, 2])), float(np.percentile(sub[:, 2], 5))], '07~26낙폭 중앙/최악': [float(np.median(sub[:, 3])), float(sub[:, 3].min())]}
# 12/18 구성
i = N-1; rows = []
slots = st['pending'] if st['pending'] is not None else st['slots']
for k, c in enumerate(slots):
    t = NAMES[c]; pr = PM[i, c]
    row = {'자산': t, '테마': THEME_OF.get(t, '-'), '종가': round(float(pr), 2)}
    if c in BONDCOLS: row['이유'] = '빈 칸·시장 문(단기채)'
    else:
        if exk == 'trail' and not np.isnan(st['peak'][k]): row['덜기선'] = round(float(pr*st['peak'][k]*(1-exv)/TRI[i, c]), 2)
        row['200일선'] = round(float(pr*S200[i, c]/TRI[i, c]), 2); row['52주고점'] = round(float(pr*H252[i, c]/TRI[i, c]), 2)
        row['12개월%'] = round(float(M252[i, c]*100), 1); row['6개월%'] = round(float(M126[i, c]*100), 1); row['3개월%'] = round(float(M63[i, c]*100), 1)
    rows.append(row)
o['12/18 칸'] = rows; o['몫'] = f"칸 {p['K']}개, 칸마다 1/{p['K']}로 출발(그 뒤 굴러가는 대로" + (f", {p.get('eq')}주마다 같은 몫으로 맞춤)" if p.get('eq') else ")")
o['막힘(다시 들기 대기)'] = [{'자산': NAMES[c], '다시 들 값(20일 최고 종가)': round(float(PM[i, c]*H20[i-1, c]/TRI[i, c]), 2)} for c in st['blocked']]
o['시장'] = {'SPY/200일선-1': round(float(SPY[i]/SPY200[i]-1)*100, 2), 'SPY 52주고점 대비': round(float(SPY[i]/SPYH[i]-1)*100, 2), '200일선 위 비율': round(float(BREADTH[i])*100, 1)}
json.dump(o, open(f'/home/user/hangseokemail-spec.github.io/core/council/2026-12-20-port-v2/bt/seat2_bias_{tag}.json', 'w'), ensure_ascii=False, default=float, indent=1)
print(json.dumps(o, ensure_ascii=False, default=float))
