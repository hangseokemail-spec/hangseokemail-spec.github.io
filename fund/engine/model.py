#!/usr/bin/env python3
"""펀더멘털 추정·평가 모델 (숫자만, 언어모델 없음, 표준 라이브러리만).

세 단계
 1) 성장: 과거에 지금 이 회사와 비슷했던 사례(닮은 사례)를 찾아 그 뒤 5년이 실제로 어땠는지 본다. 회사 가이던스가 있으면 첫해에 반영.
 2) 이익률: 지금 이익률에서 출발해 자기 5년 평균 쪽으로 조금씩 돌아온다(과거 자료로 잰 속도).
 3) 값: 주주가 가져갈 현금의 현재가치가 지금 시가총액과 같아지는 수익률(기대수익률). 자기 과거 배수는 비교용으로만 보여 준다.
주가 흐름·수급·심리·매크로는 쓰지 않는다. 주가는 '지금 값이 얼마인가'를 재는 데만 쓴다.
"""
import math, statistics as st
from panel import ttm, yago

VERSION = 'fund-1.1'
P = dict(r=0.09, gT=0.035, K=100, lam=[.10, .15, .20, .22, .25, .30, .35, .40, .45, .50], drift=0.05,
         shrink=[.05, .15, .20, .25, .30], roeG=0.20, roeT=0.15, fadeY=7, guideY=0.80, guideQ=0.60)
# 5년 매출 성장 기저율(중앙값, 명목) — Mauboussin & Callahan 2021, Russell 3000, 1984~2020, 시작 매출 크기별
BASE = [(1e9, .084), (5e9, .056), (1e10, .045), (2.5e10, .038), (5e10, .034), (1e11, .033), (9e99, .029)]
base_rate = lambda rev: next(b for s, b in BASE if rev < s)
clip = lambda x, a, b: max(a, min(b, x))
sl = lambda x: math.copysign(math.log1p(abs(x)), x)
def q(v, p):
    v = sorted(v); k = (len(v) - 1) * p; i = int(k)
    return v[i] + (v[min(i + 1, len(v) - 1)] - v[i]) * (k - i)


def feat(R, i):
    """i번째 분기에서 본 상태. 만들 수 없으면 None."""
    T = ttm(R, i, 'rev'); ya = yago(R, i, 'rev')
    if not T or T <= 0 or not ya or ya <= 0: return None
    T0 = ttm(R, i - 4, 'rev') if i >= 7 else None
    y0 = R[i]['rev'] / ya - 1; g = T / T0 - 1 if T0 and T0 > 0 else y0
    use = 'oi_a' if ttm(R, i, 'oi_a') is not None else 'ni_a'
    m = ttm(R, i, use); m = m / T if m is not None else None
    V = [(k, a / b) for k in range(max(3, i - 39), i + 1) if (a := ttm(R, k, use)) is not None and (b := ttm(R, k, 'rev'))]
    L10 = [x for _, x in V]; hist = [x for k, x in V if k >= i - 19]
    norm = False
    if use == 'ni_a' and m is not None:  # 영업이익 자료가 없는 회사: 큰 비용이 두 분기 이상 겹쳐 순이익이 평소의 절반 아래면 평소 이익률로 본다
        v = [r['ni'] / r['rev'] for r in R[max(0, i - 11):i + 1] if r['ni'] is not None and r['rev']]
        if len(v) >= 8 and st.median(v) > .04 and m < .5 * st.median(v): m = st.median(v); norm = True
    return dict(rev=T, y0=y0, g=g, m=m, mb=st.mean(hist) if hist else m, mhist=hist, use=use, norm=norm, mL=st.median(L10) if L10 else m)


def vec(f): return (sl(clip(f['y0'], -.6, 3)) / .12, sl(clip(f['g'], -.6, 3)) / .15, (math.log10(f['rev']) - 10) / .5, clip(f['m'] if f['m'] is not None else .15, -.5, .8) / .15)
W = (1, .5, .5, .3)


def library(panels):
    """모든 회사의 과거 상태와 그 뒤 실제 성장. known[h] = h년 뒤 실적이 공시된 날(그 전에는 못 씀)."""
    L = []
    for t, R in panels.items():
        TT = [ttm(R, i, 'rev') for i in range(len(R))]
        for i in range(8, len(R)):
            f = feat(R, i)
            if not f or f['rev'] < 3e8 or f['m'] is None: continue
            gs, kn = [], []
            for h in range(1, 6):
                a, b = i + 4 * h - 4, i + 4 * h
                ok = b < len(R) and TT[a] and TT[b] and TT[a] > 0
                gs.append(round(TT[b] / TT[a] - 1, 4) if ok else None); kn.append(max(r['filed'] for r in R[i - 7:b + 1]) if ok else None)
            if gs[0] is None: continue
            L.append({'t': t, 'e': R[i]['end'], 'v': [round(x, 3) for x in vec(f)], 'g': gs, 'k': kn, 'y0': round(f['y0'], 3)})
    return L


def analogs(L, f, asof, me, K):
    v = vec(f); D = sorted(((sum(w * (a - b) ** 2 for w, a, b in zip(W, v, c['v'])), n) for n, c in enumerate(L) if c['t'] != me and c['k'][0] <= asof))
    o, cnt = [], {}
    for _, n in D:  # 한 회사가 사례를 독차지하지 못하게 다섯 건까지만
        t = L[n]['t']; cnt[t] = cnt.get(t, 0) + 1
        if cnt[t] <= 5: o.append(L[n])
        if len(o) >= K * 3: break
    return o


LIN = [(.015, .56), (.02, .33), (.03, .24), (.03, .30), (.025, .22)]   # 최근 성장률 → h년 뒤 성장률. 2016년 전 자료로 재고 2018년 뒤로 확인, 살아남은 회사만 있는 자료라 1%p 낮춤


def _years(L, f, asof, me):
    A = analogs(L, f, asof, me, P['K']); b = base_rate(f['rev']); out = []; used = []
    for h in range(5):
        v = [c['g'][h] for c in A if c['g'][h] is not None and c['k'][h] <= asof][:P['K']]
        if len(v) < 25: v = [b - .05, b, b + .05]
        s = P['shrink'][h]; k, c = LIN[h]; line = k + c * clip(f['y0'], -.4 if h == 0 else -.1, 1.2 if h == 0 else .4); raw = q(v, .5); med = (.5 * raw + .5 * line) * (1 - s) + b * s
        lo, hi = (q(v, .2) - raw) * (1 - s), (q(v, .8) - raw) * (1 - s)
        # 과거 검증에서 20~80% 폭이 실제로는 절반만 담아서 1.25배 넓힌다
        out.append([med + 1.25 * min(lo, -.01), med, med + 1.25 * max(hi, .01)]); used.append(len(v))
    return out, used, A, b


def growth(L, f, asof, me, guide=None):
    """해마다 (낮음, 가운데, 높음). 닮은 사례 중앙값과 평균 관계를 반씩 섞고, 크기별 기저율 쪽으로 조금 당긴다.
    회사가 앞으로 1년 전망을 냈으면 첫해에 80% 반영하고, 이듬해부터는 '그만큼 자란 회사'의 닮은 사례로 다시 본다."""
    out, used, A, b = _years(L, f, asof, me)
    if guide and guide.get('g') is not None:
        w = P['guideY']; half = (out[0][2] - out[0][0]) / 2 * (1 - w * .6); g = w * guide['g'] + (1 - w) * out[0][1]
        f2 = dict(f, y0=g, g=g, rev=f['rev'] * (1 + g)); o2, u2, A, b2 = _years(L, f2, asof, me)
        out = [[g - half, g, g + half]] + o2[:4]; used = [used[0]] + u2[:4]
    return out, dict(n=used, base=b, sample=[[c['t'], c['e'], c['y0'], c['g']] for c in A[:12]])


def margins(f, dgm=0.0, cyc=False):
    """cyc: 유가·금속값을 따라가는 업종은 이익률이 자기 평균으로 두 배 빨리 돌아온다고 본다."""
    m, mb = f['m'], f['mb'] if not cyc else min(f['mb'], f['mL']); up = P['drift'] * clip(f['y0'], -.3, .6); cap = max(f['mhist'] + [m]) + .03; out = []
    for h in range(10):
        x = m + min(1, P['lam'][h] * (2.2 if cyc else 1)) * (mb - m) + (up if m > 0 and not cyc else 0) * min(1, (h + 1) / 2) * (1 if h < 5 else (10 - h) / 5) + dgm * max(0, 1 - h / 6)
        out.append(min(x, cap))
    return out


def dcf(rev, gs, ms, conv, pay0, r=None, gT=None):
    """주주 몫 현금의 현재가치. 이익 중 재투자하고 남는 몫(pay)은 지금 실제 비율에서 성장에 필요한 만큼만 남기는 상태로 옮겨 간다."""
    r = r or P['r']; gT = P['gT'] if gT is None else gT; g5 = gs[4]; pv = 0; path = []
    for h in range(10):
        g = gs[h] if h < 5 else g5 + (gT - g5) * (h - 4) / 5
        rev *= 1 + g; ni = rev * ms[h] * conv; ss = 1 - clip(g / P['roeG'], 0, .9)
        w = min(1, (h + 1) / P['fadeY']); pay = pay0 * (1 - w) + ss * w
        c = ni * pay; pv += c / (1 + r) ** (h + .5); path.append(dict(g=g, rev=rev, m=ms[h], ni=ni, cash=c))
    tv = ni * (1 + gT) * (1 - gT / P['roeT']) / (r - gT) / (1 + r) ** 9.5
    return pv + tv, path, tv / (pv + tv) if pv + tv else None


def core(R, i, f):
    """순이익에서 일회성(투자 평가이익 등)을 걷어 낸 값: 영업이익 × 최근 3년 '순이익÷영업이익' 중앙값."""
    if f['use'] == 'ni_a':
        return f['m'] * f['rev'], 1.0
    v = [r['ni'] / r['oi'] for r in R[max(0, i - 11):i + 1] if r['ni'] is not None and r['oi'] and r['oi'] > 0 and r['ni'] > 0]
    conv = clip(st.median(v), .2, 1.0) if len(v) >= 4 else .78
    return f['m'] * f['rev'] * conv, conv


def irr(rev, gs, ms, conv, pay0, mc):
    """지금 시가총액에 사면 해마다 얼마를 버는가: 앞으로의 현금 현재가치가 시가총액과 같아지는 할인율.
    해마다의 현금은 할인율과 상관없으므로 한 번만 만들고 할인만 되풀이한다(값은 dcf와 끝자리까지 같다)."""
    path = dcf(rev, gs, ms, conv, pay0)[1]; cash = [(x['cash'], h + .5) for h, x in enumerate(path)]; gT = P['gT']
    end = path[-1]['ni'] * (1 + gT) * (1 - gT / P['roeT']); lo, hi = gT + .001, .8
    for _ in range(36):
        x = (lo + hi) / 2; pv = 0; k = 1 + x
        for c, y in cash: pv += c / k ** y
        if pv + end / (x - gT) / k ** 9.5 > mc: lo = x
        else: hi = x
    return lo


def own_return(path, pe, mc, yrs=5):
    """5년 뒤 자기 과거 중간 PER로 팔린다고 볼 때의 연 수익률."""
    v = path[yrs - 1]['ni'] * pe + sum(max(0, x['cash']) for x in path[:yrs])
    return (v / mc) ** (1 / yrs) - 1 if v > 0 else -.5


def expected(p, mc):
    return irr(p['rev'], p['gs'], p['ms'], p['conv'], p['pay0'], mc)


def price_for(fn, target, mc):
    """기대수익률이 target이 되는 시가총액."""
    lo, hi = math.log(mc * .02), math.log(mc * 30)
    for _ in range(40):
        x = (lo + hi) / 2
        if fn(math.exp(x)) > target: lo = x
        else: hi = x
    return math.exp(lo)


def bank_irr(eq, roe, g, mc, end=.11):
    """은행·보험: 자기자본 × ROE에서 성장에 필요한 만큼 남기고 나머지를 주주에게 준다고 볼 때의 연 수익률. ROE는 10년에 걸쳐 end로 다가간다."""
    def pv(r):
        b, v = eq, 0
        for h in range(10):
            q_ = roe + (end - roe) * h / 9; gg = g + (P['gT'] - g) * h / 9; ni = b * q_; v += (ni - gg * b) / (1 + r) ** (h + .5); b *= 1 + gg
        return v + b * (end - P['gT']) / (r - P['gT']) / (1 + r) ** 9.5
    lo, hi = P['gT'] + .001, .8
    for _ in range(36):
        x = (lo + hi) / 2
        if pv(x) > mc: lo = x
        else: hi = x
    return lo


def implied(p, mc, target):
    """지금 값에 사서 해마다 target을 벌려면 앞으로 5년 매출이 해마다 얼마나 늘어야 하나(이익률 가정은 그대로)."""
    lo, hi = -.4, 1.5
    f = lambda d: dcf(p['rev'], [x + d for x in p['gs']], p['ms'], p['conv'], p['pay0'], r=target)[0]
    for _ in range(36):
        m = (lo + hi) / 2
        if f(m) < mc: lo = m
        else: hi = m
    return math.prod(max(.05, 1 + x + lo) for x in p['gs']) ** .2 - 1
