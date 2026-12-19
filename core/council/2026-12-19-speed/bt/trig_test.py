# 1·2번: 미리 걸어 두는 가격 트리거 시험 + 겹침 재료 (12/19 B 실행기(즉시)). 결과 trig_test.json
import os, sys, json, glob, datetime as dt
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from trig_lib import *  # noqa
from flow_lib import R, RM, TR  # noqa

W1Y, W3M = dt.date(2025, 12, 17), dt.date(2026, 9, 17)
rows = []
for t, a in P.items():
    th = TICK_THEME.get(t)
    s200 = sma(a, 200)
    beta = None
    for k, i, e, fill in events_close(t, a):
        d = DATES[i]
        pr = period(d)
        if not pr:
            continue
        r = {'t': t, 'k': k, 'i': i, 'e': e, 'd': d.isoformat(), 'pr': pr, 'th': th,
             'up200': bool(a[i] > s200[i]) if not np.isnan(s200[i]) else None,
             'thm20': float(TI[th][i] / TI[th][i - 20] - 1) if th else None,
             'spy200': bool(M['SPY'][i] > sma(M['SPY'], 200)[i])}
        for h in (5, 10, 20):
            o = outcome(a, e, fill, th, h, t)
            if o:
                r[f'xs{h}'], r[f'xt{h}'], r[f'r{h}'] = o['xs'], o['xt'], o['r']
                if h == 20:
                    r['mae20'] = o['mae']
        rows.append(r)

# 아무 날 기준(같은 종목·같은 기간, 매 5거래일 표본)
base = []
for t, a in P.items():
    th = TICK_THEME.get(t)
    ok = np.where(~np.isnan(a))[0]
    for i in range(max(210, ok[0] + 210), N - 21, 5):
        d = DATES[i]
        if not period(d):
            continue
        r = {'e': i + 1, 'pr': period(d), 'd': d.isoformat()}
        for h in (10, 20):
            o = outcome(a, i + 1, a[i + 1], th, h, t)
            if o:
                r[f'xs{h}'], r[f'xt{h}'] = o['xs'], o['xt']
                if h == 20:
                    r['mae20'] = o['mae']
        base.append(r)


def cut(rs, pr=None, since=None):
    return [r for r in rs if (pr is None or r['pr'] == pr) and (since is None or r['d'] >= since.isoformat())]


def tab(rs):
    out = {}
    for nm, sel in [('고르기 2021~24', dict(pr='고르기 2021~24')), ('검증 2025~26', dict(pr='검증 2025~26')),
                    ('최근 1년', dict(since=W1Y)), ('최근 3개월', dict(since=W3M))]:
        c = cut(rs, **sel)
        out[nm] = {'10일 시장 대비': summarize(c, 'xs', 10), '20일 시장 대비': summarize(c, 'xs', 20),
                   '10일 테마 대비': summarize(c, 'xt', 10), '20일 테마 대비': summarize(c, 'xt', 20),
                   '닿은 뒤 20일 안 더 빠진 깊이(중앙값%)': (round(float(np.nanmedian([r['mae20'] for r in c if 'mae20' in r])) * 100, 2)
                                                 if any('mae20' in r for r in c) else None)}
    return out


res = {'about': '트리거 가격은 그날 종가까지, 닿음은 다음 날 종가로 판정·그 종가 체결. 같은 종목·트리거 10거래일 쉼. 141종목(stock/data/px, 지금 구성 — 생존 편향). '
                '시장 대비 = SPY, 테마 대비 = flow_lib 19개 테마 같은 몫 지수. 구간은 날짜 5일 묶음 부트스트랩 90%.',
       'base': tab(base), 'by_kind': {}}
for k in ['스윙저점', 'ATR1', 'ATR1.5', 'ATR2', '50일선', '200일선', '돌파20', '돌파50']:
    res['by_kind'][k] = tab([r for r in rows if r['k'] == k])
# 조건 나눔(추세 위·아래) — 사전 등록 없이 두 칸만
res['by_kind_trend'] = {}
for k in ['스윙저점', 'ATR1.5', 'ATR2', '50일선', '돌파20', '돌파50']:
    for up in (True, False):
        res['by_kind_trend'][f'{k}·200일선 {"위" if up else "아래"}'] = tab([r for r in rows if r['k'] == k and r['up200'] is up])

# ── OHLCV 1년(chart/data/t): 저가로 닿음 판정·그 가격 체결, 거래량 몰린 가격대·돌파+거래량 ──
CH = {}
for f in glob.glob('chart/data/t/*.json'):
    try:
        c = json.load(open(f))['chart']
    except Exception:
        continue
    if len(c.get('t', [])) >= 200 and c.get('v'):
        CH[os.path.basename(f)[:-5]] = c
spy = CH.get('SPY')
sd = {d: i for i, d in enumerate(spy['t'])}
ohl = []
for t, c in CH.items():
    if t == 'SPY':
        continue
    T, O, H, Lo, C, V = (np.array(c[k], dtype=float) if k != 't' else c[k] for k in ('t', 'o', 'h', 'l', 'c', 'v'))
    n = len(T)
    sp = np.array([spy['c'][sd[d]] if d in sd else np.nan for d in T])
    tr = np.maximum(H - Lo, np.maximum(np.abs(H - np.r_[np.nan, C[:-1]]), np.abs(Lo - np.r_[np.nan, C[:-1]])))
    last = {}
    for i in range(60, n - 1):
        atr = np.nanmean(tr[i - 13:i + 1])
        h20 = np.nanmax(C[i - 19:i + 1])
        # 거래량 몰린 가격대: 지난 120일 종가를 ATR 폭 칸에 넣고 거래량 상위 20% 칸 중 오늘 종가 아래 가장 가까운 칸의 가운데
        w = slice(max(0, i - 119), i + 1)
        bins = np.arange(np.nanmin(Lo[w]), np.nanmax(H[w]) + atr, max(atr, 1e-6))
        vp, _ = np.histogram(C[w], bins=bins, weights=V[w])
        hot = np.where(vp >= np.nanpercentile(vp[vp > 0], 80))[0] if (vp > 0).any() else []
        mids = (bins[:-1] + bins[1:]) / 2
        below = [mids[j] for j in hot if mids[j] < C[i] - 0.25 * atr]
        vpoc = max(below) if below else np.nan
        v20 = np.nanmean(V[i - 19:i + 1])
        lv = {'ATR1.5(저가)': h20 - 1.5 * atr, '거래량대(저가)': vpoc, '스윙저점(저가)': np.nanmin(Lo[i - 19:i - 2])}
        for k, l in lv.items():
            if np.isnan(l) or i + 1 - last.get(k, -99) < COOL or not (Lo[i] > l):
                continue
            if Lo[i + 1] <= l:
                fill = min(O[i + 1], l)
                e = i + 1
                r = {'t': t, 'k': k, 'e': e, 'd': T[i]}
                for h in (5, 10, 20):
                    if e + h < n and not np.isnan(sp[e + h]) and not np.isnan(sp[e]):
                        r[f'xs{h}'] = C[e + h] / fill - 1 - (sp[e + h] / sp[e] - 1)
                        if h == 20:
                            r['mae20'] = np.nanmin(Lo[e:e + h + 1]) / fill - 1
                ohl.append(r); last[k] = e
        for k, mult in (('돌파20+거래량1.5배', 1.5), ('돌파20+거래량2배', 2.0), ('돌파20(거래량 무관)', 0)):
            if i + 1 - last.get(k, -99) < COOL:
                continue
            if C[i + 1] > h20 >= C[i] and (mult == 0 or V[i + 1] >= mult * v20):
                e = i + 1
                r = {'t': t, 'k': k, 'e': e, 'd': T[i]}
                for h in (5, 10, 20):
                    if e + h < n and not np.isnan(sp[e + h]):
                        r[f'xs{h}'] = C[e + h] / C[e] - 1 - (sp[e + h] / sp[e] - 1)
                        if h == 20:
                            r['mae20'] = np.nanmin(Lo[e:e + h + 1]) / C[e] - 1
                ohl.append(r); last[k] = e
    for i in range(60, n - 21, 5):   # 아무 날
        r = {'t': t, 'k': '아무 날', 'e': i + 1, 'd': T[i]}
        for h in (5, 10, 20):
            if not np.isnan(sp[i + 1 + h]):
                r[f'xs{h}'] = C[i + 1 + h] / C[i + 1] - 1 - (sp[i + 1 + h] / sp[i + 1] - 1)
        ohl.append(r)
res['ohlcv'] = {'about': f'chart/data/t {len(CH)}종목 {spy["t"][0]}~{spy["t"][-1]} — 저가가 닿으면 그 가격(시가가 더 낮으면 시가) 체결. 1년뿐이라 고르기·검증을 못 나눔(전부 밖 표본으로 봄)'}
for k in sorted({r['k'] for r in ohl}):
    c = [r for r in ohl if r['k'] == k]
    c3 = [r for r in c if r['d'] >= W3M.isoformat()]
    res['ohlcv'][k] = {'10일 시장 대비': summarize(c, 'xs', 10), '20일 시장 대비': summarize(c, 'xs', 20),
                       '최근 3개월 10일': summarize(c3, 'xs', 10),
                       '더 빠진 깊이(중앙값%)': round(float(np.nanmedian([r['mae20'] for r in c if 'mae20' in r])) * 100, 2) if any('mae20' in r for r in c) else None}

# ── 2번 겹침: 사건 날 재료를 붙여 위·아래로 나눔(2023~ 자료만) ──
def series(f, path):
    d = json.load(open(f))['data']
    out = {}
    for k, v in d.items():
        x = v
        for p in path:
            x = (x or {}).get(p) if isinstance(x, dict) else None
        if isinstance(x, (int, float)):
            out[dt.date.fromisoformat(k)] = float(x)
    return out
MAT = {'VIX': series('core/series/us_cboe.json', ['vix']), '주식 풋콜': series('core/series/us_cboe.json', ['pc', 'equity']),
       'SKEW': series('core/series/us_cboe.json', ['skew']), '200일선 위 비율': series('core/series/us_breadth.json', ['spx', 'a200']),
       '신고가−신저가': series('core/series/us_breadth.json', ['spx', 'nhnl']), 'HYG÷IEF 60일 변화': series('core/series/us_ratios.json', ['m11']),
       '구리÷금 60일 변화': series('core/series/us_ratios.json', ['m12'])}
if not MAT['주식 풋콜']:
    MAT['주식 풋콜'] = series('core/series/us_cboe.json', ['pc.equity'])
def val_at(m, d):
    ks = [k for k in m if k <= d]
    return m[max(ks)] if ks else None
# 날짜 → 값 표를 미리
DV = {nm: {} for nm in MAT}
for nm, m in MAT.items():
    keys = sorted(m)
    j, cur = 0, None
    for d in DATES:
        while j < len(keys) and keys[j] <= d:
            cur = m[keys[j]]; j += 1
        DV[nm][d] = cur if keys and d >= keys[0] else None
over = {'about': '사는 트리거(스윙저점·ATR1.5·ATR2·50일선) 사건에 그날 재료를 붙여 2023~24 가운데값으로 위·아래를 가르고, 같은 문턱을 2025~26에 그대로 씀. 10일 시장 대비 평균%p.',
        '시험 불가': {'이익 추정 수정(yf_est)': '12/11 한 장뿐 — 과거 기록 없음, 그림자 장부가 오늘부터 쌓음',
                   '공매도(us_short)': '17거래일뿐', '13F(guru13f)': '분기 자료·45일 늦음 — 사건 날짜에 맞출 표본 없음',
                   '액티브 ETF(core/etf/board.json)': '그날 판 한 장 — 과거 기록 없음'}, '재료': {}}
buy = [r for r in rows if r['k'] in ('스윙저점', 'ATR1.5', 'ATR2', '50일선') and r['d'] >= '2023-01-01']
for nm in MAT:
    tr_ = [DV[nm][DATES[r['i']]] for r in buy if r['d'] < '2025-01-01' and DV[nm][DATES[r['i']]] is not None]
    if len(tr_) < 50:
        continue
    thr = float(np.median(tr_))
    o = {'문턱(2023~24 가운데값)': round(thr, 3)}
    for nm2, lo_, hi_ in (('2023~24', '2023-01-01', '2025-01-01'), ('2025~26', '2025-01-01', '2100-01-01')):
        c = [r for r in buy if lo_ <= r['d'] < hi_ and DV[nm][DATES[r['i']]] is not None]
        up = [r for r in c if DV[nm][DATES[r['i']]] > thr]
        dn = [r for r in c if DV[nm][DATES[r['i']]] <= thr]
        o[nm2] = {'위': summarize(up, 'xs', 10), '아래': summarize(dn, 'xs', 10)}
    a1 = o['2023~24']['위'].get('mean%'); b1 = o['2023~24']['아래'].get('mean%')
    a2 = o['2025~26']['위'].get('mean%'); b2 = o['2025~26']['아래'].get('mean%')
    o['같은 쪽이 두 기간 다 나았나'] = None if None in (a1, b1, a2, b2) else bool((a1 - b1) * (a2 - b2) > 0)
    o['차이(위−아래, %p)'] = None if None in (a1, b1, a2, b2) else [round(a1 - b1, 2), round(a2 - b2, 2)]
    over['재료'][nm] = o
# 종목 쪽 재료: 추세(200일선)·테마 20일 흐름
for nm, f in (('종목 200일선 위', lambda r: r['up200']), ('테마 20일 오름', lambda r: (r['thm20'] or 0) > 0), ('SPY 200일선 위', lambda r: r['spy200'])):
    o = {}
    for nm2, lo_, hi_ in (('2021~24', '2021-01-01', '2025-01-01'), ('2025~26', '2025-01-01', '2100-01-01')):
        c = [r for r in rows if r['k'] in ('스윙저점', 'ATR1.5', 'ATR2', '50일선') and lo_ <= r['d'] < hi_]
        o[nm2] = {'예': summarize([r for r in c if f(r)], 'xs', 10), '아니오': summarize([r for r in c if f(r) is False], 'xs', 10)}
    a1, b1, a2, b2 = (o['2021~24']['예'].get('mean%'), o['2021~24']['아니오'].get('mean%'), o['2025~26']['예'].get('mean%'), o['2025~26']['아니오'].get('mean%'))
    o['같은 쪽이 두 기간 다 나았나'] = None if None in (a1, b1, a2, b2) else bool((a1 - b1) * (a2 - b2) > 0)
    o['차이(예−아니오, %p)'] = None if None in (a1, b1, a2, b2) else [round(a1 - b1, 2), round(a2 - b2, 2)]
    over['재료'][nm] = o
res['overlay'] = over
res['n_events'] = len(rows)
json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'trig_test.json'), 'w'), ensure_ascii=False, indent=1, default=str)
# 그림자 장부 소급용 사건 저장(가벼운 칸만)
json.dump([{k: (round(v, 5) if isinstance(v, float) else v) for k, v in r.items()} for r in rows],
          open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'trig_events.json'), 'w'), ensure_ascii=False)
print('사건', len(rows), 'OHLCV', len(ohl))
