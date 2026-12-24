import sys,json,numpy as np
from snd import load,onsets
R=json.load(open('snd-rows.json'))
for n in sys.argv[1:] or [k for k in R if R[k]['conf']>.28 and R[k]['cuts']>5]:
    s,d,t,A=load(n);f=A[:,3]+A[:,2];f=(f-f.mean())/f.std();best=(-9,)
    b0=R[n]['beat']
    for b in np.arange(b0*.97,b0*1.03,.0004):
        p=(t%b)/b;c=(np.maximum(f,0)*np.exp(2j*np.pi*p)).sum();best=max(best,(abs(c),b,np.angle(c)/2/np.pi%1))
    _,b,ph=best;C=np.array(d['cuts']);q=((C/b-ph+.5)%1-.5)   # -0.5~0.5 박
    h,_=np.histogram(q,np.arange(-.5,.51,.1))
    gaps=np.diff(C)/b
    print(f"{n:22} 박 {b:.3f}초({60/b:.0f}bpm) 박 안 자리(-.5~.5, 한 칸 .1박) {h.tolist()} 중간 {np.median(q)*b*1000:+.0f}ms 모임세기 {abs(np.exp(2j*np.pi*q).mean()):.2f} 평균자리 {np.angle(np.exp(2j*np.pi*q).mean())/2/np.pi*b*1000:+.0f}ms 컷길이(박) {np.round(gaps,1).tolist()[:22]}")
