# 컷을 뺀 화면 움직임이 새 음에 맞는가: 새 음 앞뒤 움직임 평균(앞뒤 0.4초), 그리고 우연 폭
import glob,json,numpy as np
from snd import load,onsets
rng=np.random.RandomState(1);LAG=np.arange(-.4,.41,.04);out={}
for f in sorted(glob.glob('watch/s-*/snd.json')):
    n=f.split('/')[1]
    if n=='s-cal':continue
    s,d,t,A=load(n);F=np.array([[q[0],q[1]] for q in s['F']]);C=np.array(d['cuts'] or [-9])
    keep=np.array([np.min(abs(C-x))>.13 for x in F[:,0]]);tt,m=F[keep,0],F[keep,1]
    m=m/(1e-4+np.convolve(np.pad(m,25,'edge'),np.ones(51)/51,'valid'));m=np.clip((m-m.mean())/m.std(),-2,3)
    o=onsets(t,A);S=o[o[:,1]>=np.quantile(o[:,1],.6)][:,0]
    g=lambda S:np.array([np.mean(np.interp(S+l,tt,m)) for l in LAG])
    v=g(S);T0,T1=tt[0],tt[-1];N=np.array([g((S-T0+rng.uniform(1,T1-T0-1))%(T1-T0)+T0).max() for _ in range(200)])
    out[n]=(round(float(v.max()),2),round(float(np.quantile(N,.95)),2),round(float(LAG[v.argmax()]),2))
    print(f"{n:24} 움직임 봉우리 {v.max():.2f} (우연 95% {np.quantile(N,.95):.2f}) 자리 {LAG[v.argmax()]:+.2f}초 {'맞음' if v.max()>np.quantile(N,.95) else ''}")
json.dump(out,open('snd-move.json','w'))
