# 6번: 지금 판 — 테마별 감지기 상태·발동까지 거리·시나리오별 대기 후보. 매주(또는 매일 종가 뒤) 다시 돌린다.
#   python3 core/council/2026-12-19-speed/bt/flow_board.py            # 마지막 종가
#   FLOW_LIVE=1 python3 …/flow_board.py                               # 종가 파일이 하루 묵었으면 live.json 장 막판 값으로 잠정
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flow_lib import *
from flow_detect import CACHE, once, share_above
from flow_pick import feats
i = N - 1; KO = {'a_급락뒤반등': '급락 뒤 반등', 'b_상대강도바닥전환': '상대강도 바닥 전환', 'c_폭뒤집힘': '폭 뒤집힘', 'a-_급등뒤꺾임': '급등 뒤 꺾임', 'b-_상대강도천장꺾임': '상대강도 천장 꺾임', 'c-_폭무너짐': '폭 무너짐'}
def board():
    rows = []
    for k in THEMES:
        a, r = TI[k], TR[k]; sd = rstd(r, 60)[i]; D = CACHE[k][0]; h20 = np.max(a[i-19:i+1]); h60 = np.max(a[i-59:i+1]); l5 = [a[j] / np.max(a[max(0, j-19):j+1]) - 1 for j in range(i-4, i+1)]
        on = [dict(감지기=KO[n], 며칠전=i - int(j)) for n in KO for j in np.where(D[n])[0][-1:] if i - j <= 4]
        rs = a / M['SPY']; g20 = (a[i] / a[i-20] - M['SPY'][i] / M['SPY'][i-20]) * 100; g5 = (a[i] / a[i-5] - M['SPY'][i] / M['SPY'][i-5]) * 100
        names = {o['감지기'] for o in on}; dd = a[i] / h20 - 1; s10 = share_above(k, 10)[i]
        if '급락 뒤 반등' in names: sc = '급락 뒤 반등 중'
        elif names & {'급등 뒤 꺾임', '상대강도 천장 꺾임', '폭 무너짐'}: sc = '자금 이탈 경계'
        elif dd <= -.10: sc = '급락 중(반등 대기)'
        elif a[i] >= h60 * .97 and g5 > 0: sc = '고점 근처(돌파 대기)'
        elif '폭 뒤집힘' in names or '상대강도 바닥 전환' in names: sc = '순환매 유입 시작'
        else: sc = '조용'
        z = [(t, f) for t in MEM[k] if (f := feats(k, t, i)) is not None]
        pc = lambda n, sg=1: dict(zip([t for t, _ in z], np.argsort(np.argsort(sg * np.nan_to_num([f[n] for _, f in z], nan=0)))/max(1, len(z)-1)))
        if len(z) >= 4:
            ub, db, mo, nh, dp = pc('상방베타'), pc('하방베타'), pc('중기모멘텀(120~20일)'), pc('52주고점가까움'), pc('직전낙폭(깊을수록+)')
            S = {'반등 때 더 오를': {t: ub[t] for t, _ in z}, '돌파 때 이어 갈': {t: (mo[t] + nh[t]) / 2 for t, _ in z}, '이탈 때 먼저 덜': {t: db[t] for t, _ in z}}
            F = dict(z); cand = {s: [dict(종목=t, 점수=round(float(v) * 100), 상방베타=round(float(F[t]['상방베타']), 2), 하방베타=round(float(F[t]['하방베타']), 2), 낙폭60=round(-F[t]['직전낙폭(깊을수록+)'] * 100, 1), 이틀상대=round(F[t]['첫2일_상대움직임'] * 100, 1)) for t, v in sorted(q.items(), key=lambda x: -x[1])[:5]] for s, q in S.items()}
        else: cand = {}
        rows.append(dict(테마=k, 장면=sc, 켜진감지기=on, d5=round((a[i] / a[i-5] - 1) * 100, 1), d20=round((a[i] / a[i-20] - 1) * 100, 1), 상대5=round(g5, 1), 상대20=round(g20, 1), 고점20대비=round(dd * 100, 1), 오늘=round(float(r[i]) * 100, 1), 위10일선=round(float(s10) * 100), 하루평소변동=round(sd * 100, 1),
                         반등발동='이미 울림' if '급락 뒤 반등' in names else f"다음 장 +{1.5 * sd * 100:.1f}%" if min(l5[1:] + [dd]) <= -.10 else '급락 아님(20일 고점 −10% 안)', 후보=cand, 빠진종목=[t for t in MEM[k] if np.isnan(P[t][i])]))
    return rows
if __name__ == '__main__':
    b = board(); order = ['급락 뒤 반등 중', '순환매 유입 시작', '고점 근처(돌파 대기)', '급락 중(반등 대기)', '자금 이탈 경계', '조용']; b.sort(key=lambda r: (order.index(r['장면']), -r['상대5']))
    o = dict(기준일=str(DATES[i]), 잠정=LIVE.get('at'), SPY5=round((M['SPY'][i] / M['SPY'][i-5] - 1) * 100, 1), VIX=float(M['IDX_VIX'][i]), 테마=b)
    json.dump(o, open(os.path.join(os.path.dirname(__file__), 'flow_board_live.json' if LIVE else 'flow_board.json'), 'w'), ensure_ascii=False, indent=0)
    print('기준', o['기준일'], '잠정' if LIVE else '', 'SPY 5일', o['SPY5'], 'VIX', o['VIX'])
    for r in b:
        print(f"| {r['테마']} | {r['장면']} | {', '.join(x['감지기'] + '(' + str(x['며칠전']) + '일 전)' for x in r['켜진감지기']) or '–'} | {r['d5']:+} / {r['상대5']:+} | {r['d20']:+} / {r['상대20']:+} | {r['고점20대비']} | {r['위10일선']} | {r['반등발동']} |", '빠짐', r['빠진종목'])
    for r in b:
        for s, c in r['후보'].items(): print(r['테마'], s, ' '.join(f"{x['종목']}({x['점수']}·β↑{x['상방베타']}·β↓{x['하방베타']}·{x['낙폭60']})" for x in c))
