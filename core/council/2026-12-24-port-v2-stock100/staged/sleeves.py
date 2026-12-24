import sys, pickle, numpy as np
sys.path.insert(0,'/tmp/fable'); from lib import *
BO={'TLT','IEF','LQD','TIP'}; BG=BO|{'GLD'}
out={}
base=P.Model(cfg,closed=closed); N=base.N
for wd in range(5):
    e=mk(B=np.zeros(N,bool),wd=wd); out[('E',wd)]=e.rets.copy()
    for nm,s in (('BO',BO),('BG',BG)):
        b=mk(B=np.ones(N,bool),safe=s,wd=wd); out[(nm,wd)]=b.rets.copy()
    print(wd,flush=True)
v=mk(base=True); out['v2']=v.rets.copy()
out['D']=base.D; out['TR']=base.TR['SPY'].copy()
out['FRI']={wd:[dd.weekday()==wd for dd in base.D] for wd in range(5)}
pickle.dump(out,open('/tmp/st/sl.pkl','wb'))
