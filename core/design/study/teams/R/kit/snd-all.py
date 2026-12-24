import json,glob,sys,numpy as np
from snd import load,onsets
rng=np.random.RandomState(0);LAG=np.arange(-.5,.501,.02);tot=[];rows={}
names=sys.argv[1:] or [f.split('/')[-2] for f in sorted(glob.glob('/home/user/r/watch/s-*/snd.json')) if 's-cal' not in f]
for n in names:
    s,d,t,A=load(n);o=onsets(t,A);F=[x[0] for x in s['F']]
    fr=np.diff(F);step=np.median(fr)
    C=[]
    for c in d['cuts']:
        i=F.index(c);g=F[i]-F[i-1]
        if g<=.09:C.append(c)      # 앞 프레임과 너무 벌어진 컷은 자리를 모르니 뺀다
    C=np.array(C)
    if len(o)<5 or len(C)<1:print(n,'부족',len(o),len(C));continue
    th=np.quantile(o[:,1],.6);S=o[o[:,1]>=th][:,0]        # 센 새 음 위 40%
    near=lambda c:(lambda x:x[np.argmin(abs(x))])(c-S)      # 음수=컷이 먼저
    x=np.array([near(c) for c in C])
    # 우연: 같은 컷 줄을 통째로 밀어 본 것
    span=(d['from'],d['to']);R=[]
    for _ in range(200):
        q=(C-span[0]+rng.uniform(1,span[1]-span[0]-1))%(span[1]-span[0])+span[0];R+= [near(c) for c in q]
    R=np.array(R);hit=np.mean(abs(x)<=.06);base=np.mean(abs(R)<=.06)
    z=(A[:,2]-A[:,2].mean())/A[:,2].std();cta=np.array([[np.interp(c+l,t,z) for l in LAG] for c in C]).mean(0)
    # 빠르기: 새 음 세기의 자기상관
    dt=.01067;g=np.interp(np.arange(t[0],t[-1],dt),t,z);ac=np.correlate(g,g,'full')[len(g)-1:];L=np.arange(len(ac))*dt;m=(L>.32)&(L<1.05);w=np.exp(-.5*(np.log2(L[m]/.5)/.7)**2);b=L[m][np.argmax(ac[m]*w)];conf=ac[m].max()/ac[0]
    # 갑자기 비기: 앞 0.4초보다 14dB 넘게 떨어져 0.18초 넘게
    db=20*np.log10(np.convolve(A[:,1],np.ones(5)/5,'same')+1e-5);H=[];i=40
    while i<len(db)-20:
        if db[i-38:i-4].mean()>-34 and db[i:i+17].max()<db[i-38:i-4].mean()-14:
            j=i
            while j<len(db)-1 and db[j]<db[i-38:i-4].mean()-10:j+=1
            H.append((round(float(t[i]),2),round(float(t[j]-t[i]),2)));i=j+20
        else:i+=1
    rows[n]=dict(cuts=len(C),frame=round(float(step),3),on=len(o),strong=len(S),hit=round(float(hit),2),base=round(float(base),2),med=round(float(np.median(x)),3),early=int(sum((x<-.02)&(x>=-.13))),on2=int(sum(abs(x)<=.02)),late=int(sum((x>.02)&(x<=.13))),peak=round(float(LAG[np.argmax(cta)]),2),pk=round(float(cta.max()),2),beat=round(float(b),3),conf=round(float(conf),2),len=d['len_median'],hush=H[:8],off=[round(float(v),3) for v in x])
    r=rows[n];print(f"{n:24}컷{r['cuts']:3} 프레임{r['frame']:.3f} 맞음{r['hit']:.2f}/우연{r['base']:.2f} 중간{r['med']:+.3f} 먼저{r['early']} 딱{r['on2']} 늦게{r['late']} 봉우리{r['peak']:+.2f}({r['pk']:.1f}) 박{r['beat']:.2f}({r['conf']:.2f}) 컷길이/박{r['len']/r['beat']:.1f} 빔{r['hush'][:5]}")
    tot+=list(zip(x,[n]*len(x)))
json.dump(rows,open('/home/user/r/snd-rows.json','w'),ensure_ascii=False)
