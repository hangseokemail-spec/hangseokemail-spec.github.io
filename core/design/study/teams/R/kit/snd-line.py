import sys,numpy as np
from snd import load,onsets
n,a,b=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]);s,d,t,A=load(n);o=onsets(t,A)
db=20*np.log10(A[:,1]+1e-5);L=[]
for x in np.arange(a,b,.1):
    m=(t>=x)&(t<x+.1);v=db[m].max() if m.any() else -99
    e=[f"컷{c:.2f}" for c in d['cuts'] if x<=c<x+.1]+[f"음{q[0]:.2f}({q[1]:.1f})" for q in o if x<=q[0]<x+.1]
    print(f"{x:5.1f} {'#'*int(max(0,v+60)/1.5):40} {v:4.0f} {' '.join(e)}")
