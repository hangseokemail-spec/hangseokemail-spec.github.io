"""3번 과제: 견줄 상대 셋. 계좌 굴리는 방식은 sim.py와 글자 그대로 같고(원문을 읽어 고리만 끼움), 사는 종목·날만 바꾼다.

  from rivals import World, match_stock, match_day, vanish, real, score
  BT_DATA=<폴더> python3 rivals.py 200      → rivals.json

(가) match_stock  진짜가 사려던 자리마다, 같은 날 200일선 위이고 ATR÷종가 순위가 ±10%포인트 안인 다른 종목을 아무거나
(나) match_day    진짜가 산 종목을 같은 해의 아무 날에(on_only=True면 시장 스위치가 켜진 날 가운데서만)
      주의: 같은 해의 '신호보다 앞선 날'에 사는 것은 그 종목이 나중에 신호를 낼 만큼 오른다는 앞날을 아는 셈이다. 그래서
      late=True(신호 난 날부터 252거래일 안의 아무 날)를 덧붙였다. 앞날을 모르는 견줄 상대는 이쪽이다.
(다) vanish       가진 자리마다 하루 0.03/252의 확률로 그날 종가의 −80%에 끝나고 다시는 못 산다
고리를 끼우지 않은 판이 sim.py와 똑같은지, (나)에 원래 날을 넣으면 진짜가 그대로 나오는지를 먼저 확인한다(check).
"""
import json, time, types
from multiprocessing import Pool
from common import *
import sim as S0

SRC = open(S0.__file__).read()


def patch(x, old, new):
    assert x.count(old) == 1, ('sim.py가 바뀌어 고리를 끼울 수 없다', x.count(old), old)
    return x.replace(old, new)


def engine():
    x = SRC[SRC.index('@njit(cache=True)\ndef quit_'):SRC.index('def stat(')].replace('cache=True', 'cache=False')
    x = patch(x, 'fake,a,b,cost):', 'fake,a,b,cost,mode,seed,ptr,lst,haz):')
    x = patch(x, '    E0=1.\n', '    E0=1.;np.random.seed(seed);pg=np.zeros(b-a);ENT=np.zeros((30000,2),np.int64);ne=0;miss=0\n')
    x = patch(x, 'ent[k]=t;order[k]=0;', 'ent[k]=t;ENT[ne,0]=t-1;ENT[ne,1]=s;ne+=1;order[k]=0;')
    x = patch(x, 'cash*=1+park[pk,t]', 'pg[t-a]+=cash*park[pk,t];cash*=1+park[pk,t]')
    x = patch(x, 'if pk2!=pk:cash*=1-cost', '''if pk2!=pk:
            if t-a+1<b-a:pg[t-a+1]-=cash*cost
            cash*=1-cost''')
    # (다) 종가에서 −80%: 값 매기기 바로 앞에서 끝낸다(held를 풀지 않아 다시 못 산다)
    x = patch(x, '        v=0.\n        for k in range(M):\n            if sid[k]>=0:\n', '''        v=0.
        if haz>0:
            for k in range(M):
                if sid[k]>=0 and np.isfinite(C[sid[k],t]) and np.random.random()<haz:
                    z=sh[k]*C[sid[k],t]*.2*(1-cost);cash+=z;back[k]+=z
                    if nt<20000:TR[nt]=np.array([ent[k],t,sid[k],back[k]/inv[k]-1,inv[k],0.,0.]);nt+=1
                    sid[k]=-1;order[k]=0;miss+=1
        for k in range(M):
            if sid[k]>=0:
''')
    x = patch(x, '        if on and free>0:\n', '''        if mode==2:
            nn=0
            for i in range(ptr[t],ptr[t+1]):
                if not held[lst[i]] and nn<min(free,64):new[nn]=lst[i];nn+=1
                else:miss+=1
        elif on and free>0:
''')
    x = patch(x, '                    if best[i]>-1e8:nn+=1\n', '''                    if best[i]>-1e8:nn+=1
                if mode==1:
                    m2=0;pick=np.zeros(64,np.int64)
                    for i in range(nn):
                        s0=new[i];n2=0;ch=-1
                        for s in range(N):       # 알맞은 종목 가운데 고르게 하나
                            if s==s0 or not ok[s] or not U[s,t] or held[s] or not C[s,t]>P[3,s,t] or not abs(vr[s,t]-vr[s0,t])<=.1:continue
                            dup=False
                            for j in range(m2):dup=dup or pick[j]==s
                            if dup:continue
                            n2+=1
                            if np.random.random()*n2<1:ch=s
                        if ch>=0:pick[m2]=ch;m2+=1
                        else:miss+=1
                    nn=m2
                    for i in range(nn):new[i]=pick[i]
''')
    x = patch(x, 'return eq,expo,TR[:nt]', 'return eq,expo,TR[:nt],pg,ENT[:ne],miss')
    m = types.ModuleType('rival_engine'); exec(compile('import numpy as np\nfrom numba import njit\n' + x, 'rival_engine', 'exec'), m.__dict__)
    return m.sim


class World:
    def __init__(s, path=None, half=None):
        s.L = Land(path or DATA + '/land_B', half); s.sim = engine(); s.T = len(s.L.d); s.year = np.array([x[:4] for x in s.L.d]).astype(int); s.z = np.zeros(s.T + 1, np.int64), np.zeros(1, np.int64)
    def run(s, g, mode=0, seed=0, sched=None, haz=0.):
        L = s.L; p, l = s.z if sched is None else sched
        return s.sim(L.O, L.C, L.P, L.E, L.vr, L.U, L.ok, L.S, L.park, np.array([g[n] for n in NAMES], float), -1, 0, s.T, COST, mode, seed, p, l, haz)
    def pack(s, days, stocks):
        o = np.argsort(days, kind='stable'); return np.searchsorted(days[o], np.arange(s.T + 1)).astype(np.int64), stocks[o].astype(np.int64)


def real(W, g): return W.run(g)
def match_stock(W, g, seed): return W.run(g, 1, seed)
def vanish(W, g, seed, rate=.03): return W.run(g, 0, seed, haz=rate / 252)
def match_day(W, g, seed, ent, on_only=False, late=False):
    """ent: 진짜의 산 자리[(정한 날, 종목)]. 그해에 판(200일선 등)이 있는 날 가운데 하나를 고르게 뽑는다."""
    r = np.random.default_rng(seed); on = W.L.S[int(g['sw'])]; days = np.empty(len(ent), np.int64)
    for i, (t, s) in enumerate(ent):
        a, b = np.searchsorted(W.year, [W.year[t], W.year[t] + 1]); a = max(a, 259)
        if late: a, b = int(t), min(int(t) + 252, W.T)
        ok = np.isfinite(W.L.P[3, s, a:b]) & np.isfinite(W.L.P[0, s, a:b])
        if on_only: ok &= on[a:b]
        days[i] = a + r.choice(np.where(ok)[0])
    return W.run(g, 2, seed, W.pack(days, ent[:, 1]))


def score(x, a=260):
    """넣은 돈의 하루 벌이(bp) = 주식 몫의 손익 ÷ 전날 계좌를 날마다 더한 것 ÷ 주식에 넣은 비율을 더한 것. 연 수익, 최대 낙폭."""
    eq, ex, T, pg, E, miss = x; e = eq[a - 1:]; inc = (np.diff(e) - pg[a:]) / e[:-1]
    return [float(inc.sum() / ex[a:].sum() * 1e4), float(e[-1] ** (252 / (len(e) - 1)) - 1), float((e / np.maximum.accumulate(e) - 1).min()), float(ex[a:].mean()), len(T), int(miss)]


def check(W):
    for n, g in RULES.items():
        a = W.L.go(g); b = W.run(g); assert (a[0] == b[0]).all() and (a[2] == b[2]).all(), n
        c = W.run(g, 2, 0, W.pack(b[4][:, 0], b[4][:, 1])); assert np.abs(c[0] / a[0] - 1).max() < 1e-9 and len(c[2]) == len(a[2]), (n, '원래 날을 넣었는데 다름')


def job(a):
    n, k0, k1, first = a; W = World(); g = RULES[n]
    if first: check(W)
    x = W.run(g); o = dict(real=score(x), stock=[], day=[], day_on=[], day_late=[], gone=[])
    for k in range(k0, k1):
        o['stock'].append(score(match_stock(W, g, k))); o['day'].append(score(match_day(W, g, k, x[4])))
        if g['sw']: o['day_on'].append(score(match_day(W, g, k, x[4], True)))
        o['day_late'].append(score(match_day(W, g, k, x[4], late=True)))
        o['gone'].append(score(vanish(W, g, k)))
    return n, o


if __name__ == '__main__':
    K = int(sys.argv[1]) if len(sys.argv) > 1 else 200; t0 = time.time(); c = np.linspace(1, K + 1, 5).astype(int); R = {}
    jobs = [(n, int(c[i]), int(c[i + 1]), n == 'G1' and i == 0) for n in RULES for i in range(4)]
    with Pool(4) as p:
        for n, o in p.imap(job, jobs, chunksize=1):
            z = R.setdefault(n, dict(real=o['real'], stock=[], day=[], day_on=[], day_late=[], gone=[]))
            for k in ('stock', 'day', 'day_on', 'day_late', 'gone'): z[k] += o[k]
    names = ['하루벌이bp', '연수익', '최대낙폭', '넣은비율', '거래', '빠진자리']; out = {}
    for n, z in R.items():
        out[n] = dict(real=dict(zip(names, z['real'])))
        for k in ('stock', 'day', 'day_on', 'day_late', 'gone'):
            if not z[k]: continue
            x = np.array(z[k]); out[n][k] = {names[j]: dict(rank=int(1 + (x[:, j] > z['real'][j]).sum()) if j < 3 else None, p5=float(np.percentile(x[:, j], 5)), mid=float(np.median(x[:, j])), p95=float(np.percentile(x[:, j], 95))) for j in range(6)}
    json.dump(dict(runs=K, rules=out), open(os.path.join(HERE, 'rivals.json'), 'w'), ensure_ascii=False, indent=1)
    for n, o in out.items():
        print(n, {k: round(v, 4) for k, v in o['real'].items()})
        for k, v in o.items():
            if k != 'real': print('  ', k, {m: (q['rank'], round(q['p5'], 3), round(q['mid'], 3), round(q['p95'], 3)) for m, q in v.items()})
    print(round(time.time() - t0), '초')
