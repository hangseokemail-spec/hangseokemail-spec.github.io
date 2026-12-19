# 2번 겹침 점수 + 4번 실수 분류표 (12/19 B 실행기(즉시)). trig_test.py가 만든 trig_events.json을 읽음 → trig_mistakes.json
import os, sys, json, glob, datetime as dt
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flow_lib import P, M, DATES, N, TI, sma, boot  # noqa
from trig_lib import TICK_THEME, summarize, theme_loo  # noqa

B = os.path.dirname(os.path.abspath(__file__))
ev = json.load(open(os.path.join(B, 'trig_events.json')))
spy = M['SPY']


def daymap(f, path):
    d = json.load(open(f))['data']
    ks = sorted(d)
    out, j, cur = {}, 0, None
    for x in DATES:
        while j < len(ks) and dt.date.fromisoformat(ks[j]) <= x:
            v = d[ks[j]]
            for p in path:
                v = v.get(p) if isinstance(v, dict) else None
            cur = v if isinstance(v, (int, float)) else cur
            j += 1
        out[x] = cur if ks and x >= dt.date.fromisoformat(ks[0]) else None
    return out


BR = daymap('core/series/us_breadth.json', ['spx', 'a200'])
HY = daymap('core/series/us_ratios.json', ['m11'])
VX = daymap('core/series/us_cboe.json', ['vix'])
# 거래량(1년, chart/data/t)
VOL = {}
for f in glob.glob('chart/data/t/*.json'):
    t = os.path.basename(f)[:-5]
    if t in P:
        c = json.load(open(f))['chart']
        VOL[t] = {dt.date.fromisoformat(d): (v, np.nanmean(c['v'][max(0, k - 20):k]) if k >= 5 else None) for k, (d, v) in enumerate(zip(c['t'], c['v']))}
s200spy = sma(spy, 200)

# ── 겹침 점수: 재료 하나마다 +1(2023~24에 문턱을 정하고 2025~26에 그대로) ──
buy = [r for r in ev if r['d'] >= '2023-01-01' and 'xs10' in r]
for r in buy:
    d = DATES[r['i']]
    s = 0
    if BR[d] is None or HY[d] is None:
        r['score'] = None; continue
    s += 1 if BR[d] >= 71.04 else 0            # trig_test 2023~24 가운데값
    s += 1 if HY[d] >= 1.926 else 0
    s += 1 if r['up200'] else 0
    r['score'] = s
over = {'about': '겹침 점수 = 시장 200일선 위 비율 ≥71.0 + HYG÷IEF 60일 변화 ≥1.93% + 종목 200일선 위 (문턱은 2023~24 가운데값, 두 기간 같은 방향이던 셋만). 트리거 8종 전부.'}
for s in range(4):
    over[f'점수 {s}'] = {'2023~24': summarize([r for r in buy if r['score'] == s and r['d'] < '2025-01-01'], 'xs', 10),
                       '2025~26': summarize([r for r in buy if r['score'] == s and r['d'] >= '2025-01-01'], 'xs', 10),
                       '최근 1년': summarize([r for r in buy if r['score'] == s and r['d'] >= '2025-12-17'], 'xs', 10)}

# ── 실수 분류: 틀림 = 10일 시장 대비 < 0. 원인 조건이 틀린 콜에서 맞은 콜보다 얼마나 잦은가(배수) ──
def conds(r):
    i, e, t = r['i'], r['e'], r['t']
    a = P[t]
    th = r['th']
    d = DATES[i]
    c = {}
    c['추세 반대(종목 200일선 아래에서 삼)'] = r['up200'] is False
    ti = theme_loo(t, th) if th else None
    if ti is not None and e + 10 < N:
        c['테마가 같이 빠짐(테마 10일 −3%↓)'] = bool(ti[e + 10] / ti[e] - 1 < -0.03)
    c['시장 급변(SPY 10일 −3%↓)'] = e + 10 < N and spy[e + 10] / spy[e] - 1 < -0.03
    if e + 10 < N:
        rr = np.abs(np.diff(a[e:e + 11]) / a[e:e + 10])
        sd = np.nanstd(np.diff(a[i - 60:i + 1]) / a[i - 60:i])
        c['이벤트 충격(10일 안 하루 3σ 넘는 움직임)'] = bool(np.nanmax(rr) > 3 * sd)
    # 자료가 없는 날은 칸을 비움(거짓으로 넣지 않음 — 두 번째 시각)
    if BR[d] is not None:
        c['시장 폭 좁음(200일선 위 비율 <50%)'] = BR[d] < 50
    if HY[d] is not None:
        c['신용 나빠지는 중(HYG÷IEF 60일 변화 <0)'] = HY[d] < 0
    if not r['k'].startswith('돌파'):
        c['급하게 빠진 뒤 받음(진입 전 5일 −8%↓)'] = bool(a[i] / a[i - 5] - 1 < -0.08)
    else:
        c['과열 뒤 돌파(진입 전 20일 +20%↑)'] = bool(a[i] / a[i - 20] - 1 > 0.20)
    if r['k'].startswith('돌파'):
        v = VOL.get(t, {}).get(DATES[e])
        if v and v[1]:
            c['거래량 없는 돌파(평소 1.2배 미만)'] = v[0] < 1.2 * v[1]
    if VX[d] is not None:
        c['VIX 높음(25↑)'] = VX[d] >= 25
    return c


def table(rs):
    out = []
    keys = None
    cs = [(r, conds(r)) for r in rs]
    keys = sorted({k for _, c in cs for k in c})
    for k in keys:
        w = [c[k] for r, c in cs if k in c and r['xs10'] < 0]
        g = [c[k] for r, c in cs if k in c and r['xs10'] >= 0]
        if len(w) < 30 or len(g) < 30:
            continue
        fw, fg = np.mean(w), np.mean(g)
        m = [r['xs10'] for r, c in cs if c.get(k)]
        out.append({'원인': k, '틀린 콜 중%': round(float(fw) * 100, 1), '맞은 콜 중%': round(float(fg) * 100, 1), '배수': round(float(fw / fg), 2) if fg else None,
                    '그 조건일 때 10일 시장 대비 평균%': round(float(np.mean(m)) * 100, 2) if m else None, '건수(조건 참)': len(m)})
    return sorted(out, key=lambda x: -(x['배수'] or 0))


last1y = [r for r in ev if r['d'] >= '2025-12-17' and 'xs10' in r]
train = [r for r in ev if '2021-01-01' <= r['d'] < '2025-01-01' and 'xs10' in r]
mis = {'about': '틀림 = 닿아서 산 뒤 10일 시장 대비 < 0. 배수 = 틀린 콜에서 그 조건이 나온 비율 ÷ 맞은 콜에서 나온 비율. 사후 조건(테마·시장 급변·이벤트)은 막을 수 없는 운 쪽, 사전 조건만 규칙으로.',
       '최근 1년': table(last1y), '2021~24': table(train), '틀린 비율 최근 1년%': round(float(np.mean([r['xs10'] < 0 for r in last1y])) * 100, 1)}
# 사전 조건만으로 막는 규칙을 2021~24에서 고르고 최근 1년에 대 봄
pre = ['추세 반대(종목 200일선 아래에서 삼)', '시장 폭 좁음(200일선 위 비율 <50%)', '신용 나빠지는 중(HYG÷IEF 60일 변화 <0)',
       '급하게 빠진 뒤 받음(진입 전 5일 −8%↓)', '과열 뒤 돌파(진입 전 20일 +20%↑)', 'VIX 높음(25↑)', '거래량 없는 돌파(평소 1.2배 미만)']
rule = {}
for k in pre:
    o = {}
    for nm, rs in (('2021~24', train), ('2025~26', [r for r in ev if r['d'] >= '2025-01-01' and 'xs10' in r]), ('최근 1년', last1y)):
        cs = [(r, conds(r)) for r in rs]
        yes = [r for r, c in cs if k in c and bool(c[k])]
        no = [r for r, c in cs if k in c and not bool(c[k])]
        o[nm] = {'조건 참 10일%': summarize(yes, 'xs', 10).get('mean%'), '참 건수': len(yes), '거짓 10일%': summarize(no, 'xs', 10).get('mean%')}
    rule[k] = o
mis['막는 규칙 후보(조건이 참이면 안 산다)'] = rule
json.dump({'overlap': over, 'mistakes': mis}, open(os.path.join(B, 'trig_mistakes.json'), 'w'), ensure_ascii=False, indent=1)
print(json.dumps(over, ensure_ascii=False)[:1500])
for x in mis['최근 1년'][:8]:
    print(x)
for k, o in rule.items():
    print(k, o)
