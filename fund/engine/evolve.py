#!/usr/bin/env python3
"""자연선택으로 자라는 추정법(뒤에서만 돌고, 지금 답은 바꾸지 않는다).

하나의 개체 = 다음 분기 매출 성장률과 최근 4분기 이익률을 맞히는 법. 유전자 여덟 개로 적는다.
한 세대 = 달력 한 분기. 그 분기에 새로 공시된 실적이 환경이다.
  다양성: 살아남은 개체를 섞고(교차) 조금씩 바꾸고(돌연변이) 아주 새로운 개체를 몇 넣는다.
  선택:   새 실적을 더 가깝게 맞힌 쪽이 남는다. 최근 세대일수록 무겁게 본다.
  누적:   살아남은 것에서만 다음 세대가 나온다.
속지 않으려고: 어느 세대의 대표든 '그 분기 실적이 나오기 전에' 뽑고, 나온 실적으로만 성적을 적는다.
지금 규칙을 바꾸는 것은 따로다. 살아 있는 기록(2026-12-22 뒤)에서 PASS를 넘을 때 바꾸자고 알리기만 한다.

  evolve.py past     과거로 세대를 돌려 evolve.json을 처음 만든다
  evolve.py live     서버에서 날마다. 다음 분기 예측을 먼저 적고, 새 실적이 나오면 채점하고, 분기가 바뀌면 다음 세대를 만든다"""
import bisect, datetime as dt, json, math, os, random, statistics as st, sys
import engine, pool
from panel import ttm
from model import clip
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); STATE = ROOT + '/evolve.json'
GENE = dict(p=(0, 1.3), a=(-.6, .6), r=(0, 1), c=(0, .12), z=(0, 1), k=(0, .5), t=(-.5, 1), d=(0, .6))
WHAT = dict(p='최근 성장이 이어지는 정도', a='빨라지거나 느려지는 흐름이 이어지는 정도', r='성장률이 되돌아갈 기준을 이 회사의 3년 평균에서 찾는 정도', c='성장률이 되돌아갈 기준으로 모든 회사에 똑같이 쓰는 값', z='먼저 발표한 같은 업종 회사를 따라가는 정도', k='이익률이 이 회사 평균으로 돌아가는 정도', t='이익률의 최근 흐름이 이어지는 정도', d='성장이 바뀐 만큼 이익률도 바꾸는 정도')
NOW = dict(p=1, a=0, r=0, c=0, z=0, k=0, t=0, d=0)   # 비교 기준: 지금 앱처럼 최근 분기 성장이 그대로라고 보기
SIZE, KEEP, NEW, HALF, SPAN = 64, 16, 6, 4, 12       # 개체 수, 살아남는 수, 새로 들어오는 수, 무게가 반이 되는 세대 수, 돌아보는 세대 수
PASS = dict(n=1500, quarters=4)                      # 살아 있는 채점이 이만큼 쌓이고 차이의 90% 구간이 0을 넘으면 알린다
START = '2026-12-22'
qkey = lambda d: f'{d[:4]}Q{(int(d[5:7]) + 2) // 3}'


def feats(R, i):
    """i번째 분기까지 알 때의 재료. 없으면 None"""
    y = lambda k: R[k]['rev'] / R[k - 4]['rev'] - 1 if k >= 4 and R[k]['rev'] and (R[k - 4]['rev'] or 0) > 0 else None
    m = lambda k: (lambda a, b: a / b if a is not None and b and b > 0 else None)(ttm(R, k, 'ni_a'), ttm(R, k, 'rev')) if k >= 3 else None
    if i < 16 or any(r.get('mix') or r.get('old') for r in R[i - 7:i + 1]): return None
    Y = [y(k) for k in range(i - 11, i + 1)]; M = [m(k) for k in range(i - 11, i + 1)]
    if Y[-1] is None or Y[-2] is None or M[-1] is None or M[-2] is None: return None
    h = [x for x in Y if x is not None]; g = [x for x in M if x is not None]
    return [clip(Y[-1], -.6, 1.5), clip(Y[-1] - Y[-2], -.5, .5), clip(st.mean(h), -.3, .6), clip(M[-1], -.5, .8), clip(st.mean(g), -.5, .8), clip(M[-1] - M[-2], -.2, .2)]

def guess(g, x, peer):
    """유전자와 재료 → (다음 분기 매출 성장률, 다음 분기까지의 4분기 이익률)"""
    y, a, own, m, mb, dm = x; home = g['r'] * own + (1 - g['r']) * g['c']; v = home + g['p'] * (y - home) + g['a'] * a + g['z'] * peer
    return v, m + g['k'] * (mb - m) + g['t'] * dm + g['d'] * (v - y) * .25

def loss(g, s):
    v, m = guess(g, s[0], s[1]); return min(.3, abs(v - s[2])) + min(.15, abs(m - s[3]))


def samples():
    """{분기: [(재료, 업종 소식, 실제 성장, 실제 이익률, 티커)]}. 업종 소식 = 그 회사보다 먼저 발표한 같은 업종 회사들의 성장률이 얼마나 바뀌었나(중간값)"""
    E = []; bad = engine.REIT | set(engine.HOLD); P = pool.profile()
    for t in pool.names():
        if t in bad: continue
        R = pool.rows(t); s = (P.get(t) or {}).get('sector')
        for i in range(16, len(R) - 1):
            n = R[i + 1]
            if n.get('gap') or n.get('mix') or n.get('old') or not n['rev'] or not R[i - 3]['rev'] or R[i - 3]['rev'] <= 0: continue
            x = feats(R, i); a, b = ttm(R, i + 1, 'ni_a'), ttm(R, i + 1, 'rev')
            if x and a is not None and b and b > 0: E.append((n['filed'], n['end'], s, t, x, clip(n['rev'] / R[i - 3]['rev'] - 1, -.8, 2.5), a / b))
    E.sort(key=lambda e: e[0]); by = {}; O = {}
    for f, end, s, t, x, y, m in E:
        L = by.setdefault(s, []); O.setdefault(qkey(f), []).append((x, news(L, f), y, m, t)); L.append((f, y - x[0]))
    return O

def news(L, d):
    """d보다 먼저, 최근 80일 안에 나온 소식의 중간값"""
    lo = (dt.date.fromisoformat(d) - dt.timedelta(days=80)).isoformat(); v = [clip(c, -.3, .3) for f, c in L[-150:] if lo <= f < d]; return st.median(v) if len(v) >= 5 else 0.


def child(r, A, B):
    g = {k: A[k] if r.random() < .5 else B[k] for k in GENE}
    for k, (lo, hi) in GENE.items():
        if r.random() < .35: g[k] = clip(g[k] + r.gauss(0, .12) * (hi - lo), lo, hi)
    return {k: round(v, 4) for k, v in g.items()}

def fresh(r): return {k: round(r.uniform(*v), 4) for k, v in GENE.items()}
def far(a, b): return sum(abs(a[k] - b[k]) / (hi - lo) for k, (lo, hi) in GENE.items())

def fitness(g, H, memo):
    """최근 세대일수록 무거운 평균 오차. H = [(분기, 표본)] 오래된 것부터"""
    k = json.dumps(g, sort_keys=True); a = b = 0
    for j, (q, S) in enumerate(reversed(H[-SPAN:])):
        if (k, q) not in memo: memo[k, q] = sum(loss(g, s) for s in S) / len(S)
        w = .5 ** (j / HALF); a += w * memo[k, q]; b += w
    return a / b

def breed(pop, H, r, memo):
    """한 세대: 줄 세우고, 너무 닮은 것은 하나만 남기고, 나머지 자리는 자손과 새 개체로 채운다."""
    L = sorted(pop, key=lambda g: fitness(g, H, memo)); K = []
    for g in L:
        if len(K) < KEEP and all(far(g, x) > .12 for x in K): K.append(g)
    return K + [child(r, *r.sample(K, 2)) for _ in range(SIZE - len(K) - NEW)] + [fresh(r) for _ in range(NEW)], K[0]

def top(pop, H, memo): return min(pop, key=lambda g: fitness(g, H, memo))

def boot(D, r, n=1000):
    """회사 단위로 다시 뽑은 평균 차이의 90% 구간. D = {티커: [차이...]}"""
    T = list(D); v = sorted((lambda P: sum(sum(D[t]) for t in P) / sum(len(D[t]) for t in P))([r.choice(T) for _ in T]) for _ in range(n)); return [round(v[int(n * .05)], 5), round(v[int(n * .95)], 5)]


def past():
    O = samples(); Q = [q for q in sorted(O) if len(O[q]) >= 60]; r = random.Random(1); pop = [NOW] + [fresh(r) for _ in range(SIZE - 1)]; memo = {}; H = []; log = []; D = {}
    done = Q[:-1] if Q[-1] == qkey(START) else Q
    for q in done:
        if len(H) >= 8:
            c = top(pop, H, memo)      # 이 분기 실적을 보기 전에 뽑은 대표
            a, b = (sum(loss(g, s) for s in O[q]) / len(O[q]) for g in (c, NOW)); log.append(dict(q=q, n=len(O[q]), best=round(a, 4), now=round(b, 4)))
            for s in O[q]: D.setdefault(s[4], []).append(loss(NOW, s) - loss(c, s))
        H.append((q, O[q])); pop, _ = breed(pop, H, r, memo)
    c = top(pop, H, memo); E = lambda g, k: st.median(abs(guess(g, s[0], s[1])[k] - s[2 + k]) for q in done[-8:] for s in O[q])
    res = dict(gens=len(done), scored=len(log), n=sum(x['n'] for x in log), win=sum(x['best'] < x['now'] for x in log), diff=round(sum(map(sum, D.values())) / sum(map(len, D.values())), 5), ci=boot(D, random.Random(1)), growth_err=dict(best=round(E(c, 0), 4), now=round(E(NOW, 0), 4)), margin_err=dict(best=round(E(c, 1), 4), now=round(E(NOW, 1), 4)))
    json.dump(dict(start=START, gen=len(done), quarter=qkey(START), pop=pop, best=c, now=NOW, past=dict(res, log=log), live=[], open={}), open(STATE, 'w'), ensure_ascii=False, separators=(',', ':')); print(json.dumps(res, ensure_ascii=False)); print(c)


def live(today=None):
    today = today or dt.date.today().isoformat(); S = json.load(open(STATE)); P = pool.profile(); bad = engine.REIT | set(engine.HOLD); L = {}
    for x in S['live']: L.setdefault((P.get(x['t']) or {}).get('sector'), []).append((x['d'], x['y'] - x['x'][0]))
    if qkey(today) != S['quarter']:      # 분기가 바뀌었다: 지난 분기까지의 실적으로 다음 세대
        O = samples(); H = [(q, O[q]) for q in sorted(O) if len(O[q]) >= 60 and q <= S['quarter'] and q < qkey(today)]; r = random.Random(S['gen']); memo = {}
        S['pop'], _ = breed(S['pop'], H, r, memo); S['best'] = top(S['pop'], H, memo); S['gen'] += 1; S['quarter'] = qkey(today)
    n = 0
    for t in pool.names():
        if t in bad: continue
        R = pool.rows(t); o = S['open'].get(t)
        if len(R) < 18: continue
        if o:
            j = next((k for k, r in enumerate(R) if o['end'] < r['end'] and not r.get('gap')), None)
            if j is not None:            # 예측해 둔 다음 분기 실적이 나왔다
                r = R[j]; a, b = ttm(R, j, 'ni_a'), ttm(R, j, 'rev'); ok = j >= 4 and r['rev'] and (R[j - 4]['rev'] or 0) > 0 and a is not None and b and not r.get('mix') and not r.get('old') and engine.D(r['end']) - engine.D(o['end']) < dt.timedelta(days=126)
                if ok:
                    y, m = clip(r['rev'] / R[j - 4]['rev'] - 1, -.8, 2.5), a / b; e = lambda g: round(min(.3, abs(g[0] - y)) + min(.15, abs(g[1] - m)), 5)
                    S['live'].append(dict(t=t, d=r['filed'], end=r['end'], gen=o['gen'], x=o['x'], y=round(y, 4), m=round(m, 4), best=e(o['best']), now=e(o['now']))); n += 1
                del S['open'][t]
        x = feats(R, len(R) - 1)
        if x:                            # 다음 분기 예측을 미리 적는다. 발표 전까지는 업종 소식에 따라 고쳐 적고, 적은 날을 남긴다
            z = news(sorted(L.get((P.get(t) or {}).get('sector'), [])), today); x = [round(v, 4) for v in x]
            S['open'][t] = dict(end=R[-1]['end'], d=today, gen=S['gen'], x=x, best=[round(v, 4) for v in guess(S['best'], x, z)], now=[round(v, 4) for v in guess(NOW, x, z)])
    S['sum'] = summary(S); json.dump(S, open(STATE, 'w'), ensure_ascii=False, separators=(',', ':')); print(f"세대 {S['gen']}, 예측 {len(S['open'])}곳, 새로 채점 {n}, 지금까지 {len(S['live'])}")

def summary(S):
    V = S['live']
    if not V: return dict(n=0, ready=False)
    D = {}
    for x in V: D.setdefault(x['t'], []).append(x['now'] - x['best'])
    ci = boot(D, random.Random(1)); q = len({qkey(x['d']) for x in V}); return dict(n=len(V), quarters=q, diff=round(st.mean(x['now'] - x['best'] for x in V), 5), ci=ci, ready=len(V) >= PASS['n'] and q >= PASS['quarters'] and ci[0] > 0)


def brief():
    """화면에 보일 요약"""
    if not os.path.exists(STATE): return None
    S = json.load(open(STATE)); p = S['past']; return dict(gen=S['gen'], start=S['start'], size=SIZE, open=len(S['open']), past={k: v for k, v in p.items() if k != 'log'}, log=[[x['q'], x['best'], x['now']] for x in p['log']], live=S.get('sum'), need=PASS, genes=[[WHAT[k], round((S['best'][k] - lo) / (hi - lo), 3)] for k, (lo, hi) in GENE.items()])

if __name__ == '__main__': dict(past=past, live=live)[sys.argv[1]]()
