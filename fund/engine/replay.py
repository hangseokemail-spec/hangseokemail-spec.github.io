#!/usr/bin/env python3
"""과거 재생: 석 달마다 '그날까지 공시된 자료'로 엔진을 돌려 판정을 매기고, 그 뒤 총수익(배당 포함)과 견준다. 결과는 record.json.
한계: 회사 목록이 '지금 살아남은' 회사라 사라진 회사가 빠져 있다. 3년 수익은 서로 겹친다(구간은 회사 단위로 다시 뽑아 잰다)."""
import bisect, json, random, statistics as st, sys
from multiprocessing import Pool
import engine, model, pool
from panel import ttm
L = engine.library()
DATES = [f'{y}-{m}' for y in range(2012, 2027) for m in ('02-20', '05-20', '08-20', '11-20')]

def total(t):
    p = pool.px(t); dv = dict(p['dv']); x = 1; o = [1]
    for i in range(1, len(p['c'])): x *= (p['c'][i] + dv.get(p['d'][i], 0)) / p['c'][i - 1]; o.append(x)
    return p['d'], o

def verdicts(t):
    d, x = total(t); o = []
    for s in DATES:
        if s < d[0] or s >= d[-1]: continue
        a = engine.analyze(t, s, lib=L)
        if 'entry' not in a: continue
        k = bisect.bisect_right(d, s); q = dict(t=t, s=s, entry=a['entry'], holder=a['holder'], er=round(a['er'], 4))
        for h in (1, 3):
            j = bisect.bisect_right(d, f'{int(s[:4]) + h}{s[4:]}'); q[f'r{h}'] = round(x[j] / x[k] - 1, 4) if j < len(d) else None
        o.append(q)
    return o

def forecast(t):
    R = pool.rows(t); o = []
    for i in range(12, len(R)):
        f = model.feat(R, i)
        if not f or f['m'] is None or R[i]['filed'] < '2012': continue
        g, _ = model.growth(L, f, R[i]['filed'], t); ms = model.margins(f)
        for h in (1, 3, 5):
            if i + 4 * h >= len(R): continue
            a, b = ttm(R, i + 4 * h, 'rev'), ttm(R, i + 4 * h, f['use'])
            if not a or a <= 0: continue
            c = lambda k: model.math.prod(1 + z[k] for z in g[:h]) ** (1 / h) - 1; act = (a / f['rev']) ** (1 / h) - 1
            o.append((h, abs(c(1) - act), abs(f['g'] - act), c(0) <= act <= c(2), abs(ms[h - 1] - b / a) if b is not None else None, abs(f['mb'] - b / a) if b is not None else None))
    return o

def main():
    T = [t for t in sorted(pool.fund()['t']) if pool.px(t)]; N = [t for t in T if t not in engine.BANK | engine.REIT | set(engine.HOLD)]
    with Pool() as p: V = sum(p.map(verdicts, T, chunksize=2), []); F = sum(p.map(forecast, N, chunksize=2), [])
    json.dump(V, open(engine.CACHE + '/replay.json', 'w'))
    Z = [v for v in V if v['r3'] is not None]; med = {s: st.median(v['r3'] for v in Z if v['s'] == s) for s in {v['s'] for v in Z}}; rnd = random.Random(1); ts = sorted({v['t'] for v in Z}); by = {t: [v for v in Z if v['t'] == t] for t in ts}
    def stat(X, f): return sum(map(f, X)) / len(X) if X else None
    def ci(sel, f):
        c = {t: (sum(f(v) for v in by[t] if sel(v)), sum(1 for v in by[t] if sel(v))) for t in ts}; o = []
        for _ in range(1000):
            z = [c[rnd.choice(ts)] for _ in ts]; n = sum(b for _, b in z); o.append(sum(a for a, _ in z) / n if n else 0)
        o.sort(); return [round(o[50], 3), round(o[949], 3)]
    beat = lambda v: v['r3'] > med[v['s']]; big = lambda v: v['r3'] < -.3; ann = lambda v: (1 + v['r3']) ** (1 / 3) - 1; R = dict(model=model.VERSION, rules=engine.RULES, since=min(v['s'] for v in Z)[:7], until=max(v['s'] for v in Z)[:7], cos=len(ts), entry={}, low={})
    for e in ('buy', 'wait', 'avoid'):
        X = [v for v in Z if v['entry'] == e]; R['entry'][e] = dict(n=len(X), cos=len({v['t'] for v in X}), beat=round(stat(X, beat), 3), ci=ci(lambda v: v['entry'] == e, beat), ann=round(st.median(map(ann, X)), 3), loss=round(stat(X, lambda v: v['r3'] < 0), 3), big=round(stat(X, big), 3))
    for k, sel in (('low', lambda v: v['er'] < engine.RF), ('other', lambda v: v['er'] >= engine.RF)):
        X = [v for v in Z if sel(v)]; R['low'][k] = dict(n=len(X), big=round(stat(X, big), 3), ci=ci(sel, big))
    R['forecast'] = [dict(h=h, n=len(X), model=round(st.median(x[1] for x in X) * 100, 1), naive=round(st.median(x[2] for x in X) * 100, 1), inside=round(sum(x[3] for x in X) / len(X), 2), m=round(st.median(x[4] for x in X if x[4] is not None) * 100, 1), m5=round(st.median(x[5] for x in X if x[5] is not None) * 100, 1)) for h in (1, 3, 5) for X in [[x for x in F if x[0] == h]]]
    json.dump(R, open(engine.os.path.join(engine.os.path.dirname(engine.os.path.abspath(__file__)), 'record.json'), 'w'), ensure_ascii=False, indent=1); print(json.dumps(R, ensure_ascii=False, indent=1))

if __name__ == '__main__': main()
