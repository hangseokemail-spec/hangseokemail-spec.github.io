# 참고 표시(xref) 룩어헤드·자른 자료 검사 — 돌리기: python3 chart/tools/tests/ref_lookahead.py   (약 7~8분)
# A. 전체 vs 자른 자료(OHLCV, chart/data/t 320봉 · 518종목): 마지막 45거래일 기준일마다
#    운영 함수 XR.day(전체 자료를 그대로 넘기고 asof로 자름 — 미래 봉이 섞여도 안 쓰는지) ==
#    전체 기간으로 한 번 계산한 원식 사건(XR.events)을 그 기준일에서 읽은 값(XR.active). 다섯 원식 모두.
# B. 짧은 창(운영 REF_BARS봉) vs 긴 역사(stock/data/px 종가, 2003~): 종가만으로 계산되는 원식(panic_rebound_loser·residual_snapback)을
#    공포 국면(2008·2009·2011·2020·2022)과 최근 250일에서 5일 간격 기준일마다 비교 — 252일 최고가·간격 사슬이 REF_BARS 안에서 정해지는지.
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
import ref_common as RC
import turnpts as TP, xref as XR

reg = XR.registry(); reg = dict(reg); reg['ref_display'] = 'on'
bad = 0

# ── A ──
data, spy, vix, sec = RC.load()
ctx = TP.build_ctx(data, spy, vix, sec)
full = {}
for t, d in data.items():
    ctx['t'] = t
    full[t] = {k: XR.events(d, ctx, s) for k, s in XR.KINDS.items()}
days = spy.index[-45:]
nA = 0
for a in days:
    got, info = XR.day(data, spy, vix, sec, a, reg, min_n=100)
    for t, d in data.items():
        if d.index[-1] < a or a not in d.index:
            continue
        p = d.index.get_loc(a) + 1
        for k in XR.KINDS:
            keep, fd = full[t][k]
            want = XR.active(d.index[:p], keep[:p], {s: v[:p] for s, v in fd.items()})
            g = (got.get(t) or {}).get(k)
            nA += bool(want)
            if want != g:
                bad += 1
                if bad <= 10: print('A 불일치', a.date(), t, k, want, g)
print('A 기준일', len(days), '· 켜진 종목-날', nA, '· 누적 불일치', bad)

# ── B ──
U = RC.json.load(open(os.path.join(RC.ROOT, 'chart', 'db', 'universe.json')))
raw = {}
for t in [x['t'] for x in U['list'] if not x.get('auto')]:
    c = RC.px(t)
    if c is not None and len(c) >= 600:
        c = c[c.index >= '2003-01-01']
        raw[t] = pd.DataFrame({'o': c, 'h': c, 'l': c, 'c': c, 'v': 1.0})
sp = RC.px('SPY'); sp = sp[sp.index >= '2003-01-01']; SP = pd.DataFrame({'o': sp, 'h': sp, 'l': sp, 'c': sp, 'v': 1.0})
VX = RC.px('IDX_VIX')
ctxB = TP.build_ctx(raw, SP, VX, sec)
sigs = {'buy_ref': ['panic_rebound_loser'], 'hold_ref': ['residual_snapback']}
fullB = {}
for t, d in raw.items():
    ctxB['t'] = t
    fullB[t] = {k: XR.events(d, ctxB, s) for k, s in sigs.items()}
idx = ctxB['C'].index
CR = (('2008-09-01', '2009-06-30'), ('2011-08-01', '2011-12-31'), ('2020-02-15', '2020-06-30'), ('2022-05-01', '2022-11-30'))
pick = [x for lo, hi in CR for x in idx[(idx >= lo) & (idx <= hi)][::5]] + list(idx[-250:][::5])
old = dict(XR.KINDS); XR.KINDS.update(sigs)
regB = dict(reg); regB['ref'] = dict(reg['ref']); regB['ref']['items'] = [dict(it, src=sigs[it['id']]) for it in reg['ref']['items']]
nB = 0; badB = 0
for a in pick:
    got, info = XR.day(raw, SP, VX, sec, a, regB, min_n=100)
    if info['miss']:
        print('B 결손', a.date(), info['miss']); continue
    for t, d in raw.items():
        if a not in d.index or d.index[d.index <= a][-1] != a:
            continue
        p = d.index.get_loc(a) + 1
        for k in sigs:
            keep, fd = fullB[t][k]
            want = XR.active(d.index[:p], keep[:p], {s: v[:p] for s, v in fd.items()})
            g = (got.get(t) or {}).get(k)
            nB += bool(want)
            if want != g:
                badB += 1
                if badB <= 10: print('B 불일치', a.date(), t, k, want, g)
XR.KINDS.clear(); XR.KINDS.update(old)
print('B 기준일', len(pick), '· 종목', len(raw), '· 켜진 종목-날', nB, '· 불일치', badB)
bad += badB
print('합계 불일치', bad)
sys.exit(1 if bad else 0)
