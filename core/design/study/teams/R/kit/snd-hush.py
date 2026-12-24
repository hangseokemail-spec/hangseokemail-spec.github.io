import glob,numpy as np
from snd import load
# 소리가 비었다가(앞 1초보다 12dB 넘게 떨어져 0.25초 넘게) 돌아오는 순간과 컷의 앞뒤
for f in sorted(glob.glob('watch/s-*/snd.json')):
    n=f.split('/')[1]
    if n=='s-cal':continue
    s,d,t,A=load(n);p=np.convolve(A[:,1]**2,np.ones(3)/3,'same');db=10*np.log10(p+1e-10);C=np.array(d['cuts'])
    if not len(C):continue
    i=94
    while i<len(db)-30:
        ref=np.percentile(db[i-94:i-2],70)
        if ref>-32 and db[i:i+23].max()<ref-12:
            j=i
            while j<len(db)-3 and db[j]<ref-9:j+=1
            if j>=len(db)-4:break
            a,b=t[i],t[j];x=C-b;y=C-a
            inn=C[(C>a+.06)&(C<b-.02)]
            print(f"{n:22} 비기 {a:6.2f}~{b:6.2f} ({b-a:.2f}초, {ref-db[i:j].mean():.0f}dB) 끊길 때 컷 {y[np.argmin(abs(y))]:+.2f} 돌아올 때 컷 {x[np.argmin(abs(x))]:+.2f} 빈 동안 컷 {len(inn)}")
            i=j+30
        else:i+=1
