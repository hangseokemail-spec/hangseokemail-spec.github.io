import sys,json,os
sys.path[:0]=['/mnt/project-files/fundamental/engine']; os.environ['HUB']='/home/claude/fund-wt'; os.environ['LEDGER']='/tmp/ledger-now'
import sealed,sec,basis,panel,engine
from multiprocessing import Pool
gap=basis.gap
J=json.load(open('/mnt/project-files/fundamental/sealed_result.json')); V=J['v']; DIR='/tmp/sec/fund_data/facts'
T,_=sealed.init(DIR,'sealed'); by={}
for v in V: by.setdefault(v['t'],[]).append(v)
def bad(t,s):
    """그날 알 수 있던 자료에서: 최근 여덟 분기 매출이 같은 기준 값과 어긋나 성장률이 5%p 넘게 틀렸거나, 기준이 섞였나"""
    R=sec.rows(t,s); S=basis.snap(sec.raw(t)['facts'],s,s); i=len(R)-1
    if not R or not S: return None
    m=lambda e: next((x for k,x in S['q'].items() if abs(gap(k,e))<=10),None)
    W=[m(r['end']) for r in R[-8:]]
    if len(W)<8 or any(w is None for w in W[-4:]) or W[-5] is None: return 'mix' if S['brk'] else 'gap'
    if any(w and w[3] for w in W): return 'mix'
    if any(w is None for w in W): return 'gap'
    r=[x['rev'] for x in R[-8:]]; w=[x[0] for x in W]
    if None in r: return 'gap'
    dy=(r[7]/r[3])-(w[7]/w[3]); dg=sum(r[4:])/sum(r[:4])-sum(w[4:])/sum(w[:4])
    return 'off' if max(abs(dy),abs(dg))>.05 else 'ok'
def work(t):
    o=[(v['s'],bad(t,v['s'])) for v in by.get(t,[])]
    F=[]
    if t not in engine.BANK|engine.REIT|set(engine.HOLD):
        # 결과 쪽도 기준이 바뀐 회사는 빼고 추정 오차를 본다
        S=basis.best_tag(sec.raw(t)['facts'],basis.REV); big=[b for b in (S[2] if S else []) if abs(b[1])>basis.BIG and b[0]>='2012']
        F=(bool(big),sealed.forecast(t))
    return t,o,F
if __name__=='__main__':
    with Pool() as p: W=p.map(work,T,chunksize=2)
    fl={(t,s):b for t,o,_ in W for s,b in o}; from collections import Counter
    print('전체',Counter(fl.values()))
    for e in ('buy','wait','avoid'): print(e,Counter(fl[v['t'],v['s']] for v in V if v['entry']==e and v['r3'] is not None))
    F0=sum((f[1] for *_,f in W if f),[]); F1=sum((f[1] for *_,f in W if f and not f[0]),[])
    print('기준 바뀐 적 있는 회사',sum(1 for *_,f in W if f and f[0]),'/',sum(1 for *_,f in W if f))
    full=sealed.score(V,F0); clean=sealed.score([v for v in V if fl[v['t'],v['s']] in('ok','gap')],F1)
    strict=sealed.score([v for v in V if fl[v['t'],v['s']]=='ok'],F1)
    for n,r in (('원래',full),('섞인 것 뺌',clean),('섞임·확인 못 함 뺌',strict)):
        print(n,{k:(x['n'],x['beat'],x['ci'],x['big']) for k,x in r['entry'].items()},r['low'],r['forecast'],r['pass'],sep='\n   ')
    json.dump(dict(flags=[[t,s,b] for (t,s),b in fl.items()],full=full,clean=clean,strict=strict),open('/tmp/impact.json','w'),ensure_ascii=False)
