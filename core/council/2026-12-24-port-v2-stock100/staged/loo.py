import sys, pickle, numpy as np
sys.path.insert(0,'/tmp/fable'); from lib import *
BG={'TLT','IEF','LQD','TIP','GLD'}
S=pickle.load(open('/tmp/st/sl.pkl','rb')); N=len(S['D'])
for t in sorted(BG):
    b=mk(B=np.ones(N,bool),safe=BG-{t},wd=4); S[('BG-'+t,4)]=b.rets.copy(); print(t,flush=True)
pickle.dump(S,open('/tmp/st/sl.pkl','wb'))
