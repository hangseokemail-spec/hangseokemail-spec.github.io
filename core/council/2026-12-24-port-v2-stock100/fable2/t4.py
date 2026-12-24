import sys; sys.path.insert(0,'/tmp/fable2'); from core import *
B=pickle.load(open('/tmp/fable2/B.pkl','rb'))
i=max(B['wl']['E']); print(D[i])
f=stage(); print('stage now',f[-5:], 'SPY dd', tr[-1]/np.nanmax(tr[-252:])-1)
_,T=boards(FULL,'BIL',checkdays('wl'))
for nm,v in (('v2',T[i]),('E',B['wl']['E'][i]),('BG',B['wl']['BG'][i])):
    print(nm,{TK[k]:round(float(x),3) for k,x in enumerate(v) if x>1e-9})
# how often boards differ in k=0 & divergence of held sets
E=B['wl']['E'];G=B['wl']['BG']; print('share of checks boards differ', np.mean([np.abs(E[k]-G[k]).max()>1e-9 for k in E]))
