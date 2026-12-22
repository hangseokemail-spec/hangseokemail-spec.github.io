#!/usr/bin/env python3
"""봉인 시험. 조건과 합격 기준은 SEALED_TEST.md에 먼저 적었다.
  sealed.py known  <facts 폴더> <결과.json>   이미 본 159곳으로 시험 코드만 점검
  sealed.py sealed <facts 폴더> <결과.json>   봉인 표본. 결과 파일이 이미 있으면 돌지 않는다"""
import bisect, json, os, random, statistics as st, sys
from multiprocessing import Pool
import engine, model, pool, sec
from panel import ttm
L = engine.library(); KNOWN = set(pool.fund()['t']); PROF = pool.profile()
DATES = [f'{y}-{m}' for y in range(2012, 2027) for m in ('02-20', '05-20', '08-20', '11-20')]

def groups(T):
    """업종 번호(SIC)로 나눈다. 은행·증권 = ROE 계산, 리츠 = 판정 안 함, 보험 = 시험에서 뺌."""
    B, R, X = set(), set(), set()
    for t in T:
        s = int(sec.raw(t).get('sic') or 0)
        if s in (6021, 6022, 6211) or t == 'SYF': B.add(t)
        elif s == 6798 or t == 'INVH': R.add(t)
        elif 6300 <= s < 6400 and s != 6324: X.add(t)
    return B, R, X

def sector(t):
    """핀비즈 업종이 없는 회사만 SIC로 채운다. 원자재 업종 여부만 판정에 쓰인다."""
    s = int(sec.raw(t).get('sic') or 0)
    return '에너지' if s in (1311, 1381, 1382, 1389, 2911) or 4922 <= s <= 4924 else '소재' if 1000 <= s < 1500 or 2600 <= s < 2700 or 2800 <= s < 2830 or 2850 <= s < 2900 or 3300 <= s < 3400 else None

def init(d, mode):
    sec.use(d); T = [t for t in sec.names() if (t in KNOWN) == (mode == 'known')]; B, R, X = groups(T)
    if mode == 'sealed': engine.BANK |= B; engine.REIT |= R
    for t in T:
        if not (PROF.get(t) or {}).get('sector'): PROF[t] = (PROF.get(t) or dict(t=t)) | dict(sector=sector(t))
    pool.profile = lambda: PROF
    return [t for t in T if mode == 'known' or t not in X], X

def look(t, s):
    """이익률 자료가 비어 엔진이 멈추는 날은 '판정 없음'으로 센다."""
    try: return engine.analyze(t, s, lib=L)
    except TypeError: return dict(reason='이익률 자료 없음')

def verdicts(t):
    p = pool.px(t); o = []
    if not p: return o
    d, x = p['d'], p['adj']
    for s in DATES:
        if s < d[0] or s >= d[-1]: continue
        a = look(t, s)
        if 'entry' not in a: continue
        k = bisect.bisect_right(d, s); q = dict(t=t, s=s, entry=a['entry'], holder=a['holder'], er=round(a['er'], 4))
        if k >= len(d): continue
        for h in (1, 3):
            j = bisect.bisect_right(d, f'{int(s[:4]) + h}{s[4:]}'); q[f'r{h}'] = round(x[j] / x[k] - 1, 4) if j < len(d) else None
        o.append(q)
    return o

def forecast(t):
    if t in engine.BANK | engine.REIT | set(engine.HOLD): return []
    R = pool.rows(t); o = []
    for i in range(12, len(R)):
        f = model.feat(R, i)
        if not f or f['m'] is None or f['mb'] is None or R[i]['filed'] < '2012': continue
        g, _ = model.growth(L, f, R[i]['filed'], t); ms = model.margins(f)
        for h in (1, 3, 5):
            if i + 4 * h >= len(R): continue
            a, b = ttm(R, i + 4 * h, 'rev'), ttm(R, i + 4 * h, f['use'])
            if not a or a <= 0: continue
            c = lambda k: model.math.prod(1 + z[k] for z in g[:h]) ** (1 / h) - 1; act = (a / f['rev']) ** (1 / h) - 1
            o.append((h, abs(c(1) - act), abs(f['g'] - act), c(0) <= act <= c(2), abs(ms[h - 1] - b / a) if b is not None else None, abs(f['mb'] - b / a) if b is not None else None))
    return o

def work(t): return verdicts(t), forecast(t)

def score(V, F):
    Z = [v for v in V if v['r3'] is not None]; med = {s: st.median(v['r3'] for v in Z if v['s'] == s) for s in {v['s'] for v in Z}}; ts = sorted({v['t'] for v in Z}); by = {t: [v for v in Z if v['t'] == t] for t in ts}; rnd = random.Random(1)
    beat = lambda v: v['r3'] > med[v['s']]; big = lambda v: v['r3'] < -.3; low = lambda v: v['er'] < engine.RF; mean = lambda X, f: sum(map(f, X)) / len(X) if X else None
    draws = [[rnd.choice(ts) for _ in ts] for _ in range(1000)]
    def boot(sel, f):
        c = {t: (sum(f(v) for v in by[t] if sel(v)), sum(1 for v in by[t] if sel(v))) for t in ts}
        return [(lambda a, n: a / n if n else 0)(sum(c[t][0] for t in z), sum(c[t][1] for t in z)) for z in draws]
    iv = lambda b: [round(sorted(b)[50], 3), round(sorted(b)[949], 3)]
    R = dict(model=model.VERSION, rules=engine.RULES, since=min(v['s'] for v in Z)[:7], until=max(v['s'] for v in Z)[:7], cos=len(ts), entry={}, low={})
    for e in ('buy', 'wait', 'avoid'):
        X = [v for v in Z if v['entry'] == e]; sel = lambda v, e=e: v['entry'] == e
        R['entry'][e] = dict(n=len(X), cos=len({v['t'] for v in X}), beat=round(mean(X, beat), 3), ci=iv(boot(sel, beat)), ann=round(st.median((1 + v['r3']) ** (1 / 3) - 1 for v in X), 3), loss=round(mean(X, lambda v: v['r3'] < 0), 3), big=round(mean(X, big), 3))
    a, b = boot(low, big), boot(lambda v: not low(v), big)
    for k, sel, bt in (('low', low, a), ('other', lambda v: not low(v), b)):
        X = [v for v in Z if sel(v)]; R['low'][k] = dict(n=len(X), big=round(mean(X, big), 3), ci=iv(bt))
    R['low']['diff_ci'] = iv([x - y for x, y in zip(a, b)])
    R['forecast'] = [dict(h=h, n=len(X), model=round(st.median(x[1] for x in X) * 100, 1), naive=round(st.median(x[2] for x in X) * 100, 1), inside=round(sum(x[3] for x in X) / len(X), 2), m=round(st.median(x[4] for x in X if x[4] is not None) * 100, 1), m5=round(st.median(x[5] for x in X if x[5] is not None) * 100, 1)) for h in (1, 3, 5) for X in [[x for x in F if x[0] == h]]]
    R['pass'] = dict(pick=R['entry']['buy']['ci'][0] > .5, risk=R['low']['diff_ci'][0] > 0, forecast=R['forecast'][1]['model'] < R['forecast'][1]['naive'])
    return R

if __name__ == '__main__':
    mode, d, out = sys.argv[1:4]
    if mode == 'sealed' and os.path.exists(out): raise SystemExit('봉인 시험은 이미 했습니다')
    T, X = init(d, mode)
    with Pool() as p: W = p.map(work, T, chunksize=2)
    V, F = sum((w[0] for w in W), []), sum((w[1] for w in W), [])
    r = score(V, F) | dict(mode=mode, tried=len(T), excluded=sorted(X)); json.dump(dict(r=r, v=V), open(out, 'w'), ensure_ascii=False); print(json.dumps(r, ensure_ascii=False, indent=1))
