# 72박 D장조 피아노와 현. 모두 계산으로 만든 소리(저작권 없음)
import numpy as np, wave
SR=44100;B=60/72;N=int(SR*(116*B+1.5));L=np.zeros((N,2));rng=np.random.default_rng(3)
f=lambda m:440*2**((m-69)/12)
def put(x,t,pan=0,g=1):
    i=int(t*SR);x=x[:max(0,N-i)];L[i:i+len(x),0]+=x*g*np.cos((pan+1)*np.pi/4);L[i:i+len(x),1]+=x*g*np.sin((pan+1)*np.pi/4)
def piano(m,q,v=.5,d=None):
    fr=f(m);T=min(6,2.2+(76-m)*.06+1);n=int(T*SR);t=np.arange(n)/SR;y=np.zeros(n)
    for h in range(1,9):
        fh=fr*h*np.sqrt(1+.0004*h*h)
        if fh>9000:break
        a=[1,.55,.28,.16,.09,.05,.03,.02][h-1]*(.55+.9*v)**(h-1)
        y+=a*(np.sin(2*np.pi*fh*t)*.6+np.sin(2*np.pi*fh*1.0006*t+.7)*.4)*(.75*np.exp(-t*(1.1+.55*h)*(fr/300)**.35)+.25*np.exp(-t*.55*h))
    y*=np.minimum(1,t/.006);k=int(.03*SR);y[:k]+=rng.normal(0,.05*v,k)*np.exp(-np.arange(k)/(.006*SR))
    y*=np.minimum(1,(T-t)/.3);put(y,q*B+rng.uniform(0,.012),(m-62)/40,v*.32)
def pad(ms,q,d,v):
    n=int((d*B+1.2)*SR);t=np.arange(n)/SR;e=np.minimum(1,t/1.3)*np.clip((n/SR-t)/1.6,0,1)
    for j,m in enumerate(ms):
        for s in(-1,1):
            fr=f(m)*(1+s*.0016);vb=.0025*np.sin(2*np.pi*(4.6+.3*j)*t+j)
            y=sum(np.sin(2*np.pi*h*fr*t+h*vb*fr/5+s)*(.6/h**1.7) for h in range(1,6));put(y*e,q*B,s*.6,v*.05)
D,A,Bm,G,Em,Fs=[50,57,62,66,69],[49,57,61,64,69],[47,54,59,62,66],[43,50,59,62,67],[40,52,55,59,67],[42,54,57,61,66]
def arp(c,q,v,pat=(0,2,3,4),step=1):
    for i,p in enumerate(pat):piano(c[p],q+i*step,v*(1 if i==0 else .72))
def mel(q,ns,v):
    for a,m in ns:piano(m,q+a,v)
# 사진이 뜨는 4박에서 시작. 글이 있는 동안은 비움
for q,c in[(4,D),(8,A),(12,Bm)]:arp(c,q,.36,(0,2,4),1.33)
arp(G,16,.42);pad([50,59,62],16.5,3.5,.5)
mel(4,[(2.66,78)],.25);mel(8,[(2.66,76)],.25);mel(12,[(2.66,74)],.28)
# 되풀이하는 얼굴: 올 때마다 같은 음 A5
for q in(20,25,29,33):piano(81,q,.4);piano(69,q,.3)
for q,c in[(20,D),(23,A),(25,Bm),(27,G),(29,Em),(31,A),(33,Bm)]:piano(c[0],q,.42);piano(c[2],q+1,.3)
pad([54,59,62],33,3.5,.5);arp(G,36.5,.45,(0,2,3,4),.75);pad([55,59,62,67],36.5,5,.8);mel(36.5,[(1.5,78),(2.5,81),(4,83)],.36)
# 띠: 8분음표로 흐름
for q,c in[(42,D),(44,D),(46.5,A),(49,Bm),(51.5,G),(54,A)]:
    d={42:2,44:2.5,46.5:2.5,49:2.5,51.5:2.5,54:2}[q]
    for i in range(int(d*2)):piano(c[[0,2,3,4,3][i%5]],q+i*.5,.44 if i==0 else .3)
    pad(c[1:4],q,d,.5)
mel(44,[(0,78),(1,81),(2.5,76),(3.5,81),(5,78),(6,83),(7.5,79),(8.5,83),(10,76),(11,81)],.4)
arp(D,56,.6,(0,1,2,3,4),.4);piano(38,57.6,.62);mel(57.6,[(0,86),(1.4,81)],.42);pad([50,57,62,66,69],56.5,5,1.05)
# 철: 두 박마다 한 화음, 점점 낮게
for q,c,m in[(62,G,71),(64,A,73),(66,Fs,69),(68,Bm,74),(70,Em,71),(72,A,64)]:piano(c[0],q,.34);piano(c[2],q+.02,.26);piano(m,q+.04,.32);piano(c[3],q+1,.18)
# 식탁: 낮은 지속음 하나. 전체가 열릴 때 화음
pad([38,50],74,9.6,.8)
for q,m in[(74,62),(76.5,64),(79,66),(81.5,69)]:piano(m,q,.3)
arp(G,84,.5,(0,1,2,3,4),.33);pad([50,55,59,62,67],84,5.5,1);mel(84,[(2,78),(3,79),(4,83)],.38)
# 네 칸: 칸이 켜질 때마다 짧은 음, 97박에서 모두 멈춤
for q,m in[(90,66),(92,62),(93.5,69),(93.52,57),(95,71),(96,73),(96.02,64)]:piano(m,q,.42)
stop=int(97*B*SR);k=int(.09*SR);L[stop-k:stop]*=np.linspace(1,0,k)[:,None];L[stop:]=0
arp(D,98,.72,(0,1,2,3,4),.02);piano(38,98,.7);piano(86,98.05,.5);pad([50,57,62,66,69,74],98,6,1.25);mel(98,[(2,81),(3,78),(4,76),(5,78)],.4)
# 처음 사진
arp(D,104,.34,(0,2,4),1.33);mel(104,[(2.66,78)],.26);piano(43,108,.3);piano(62,108.02,.24);piano(66,110,.2);piano(50,110.02,.24);pad([50,57,66],105,7,.45)
# 울림: 지수로 줄어드는 잡음 두 벌. 97박의 빈자리는 울림도 자른다
n=int(2.6*SR);t=np.arange(n)/SR
def rev(x):
    M=1<<int(np.ceil(np.log2(len(x)+n)));o=np.zeros_like(x)
    for c in(0,1):
        ir=rng.normal(0,1,n)*np.exp(-t*2.6);ir=np.convolve(ir,np.ones(9)/9,'same');ir[:int(.018*SR)]=0;ir/=np.sqrt((ir**2).sum())
        o[:,c]=np.fft.irfft(np.fft.rfft(x[:,c],M)*np.fft.rfft(ir,M),M)[:len(x)]
    return o
s2=int(98*B*SR);a=L.copy();a[s2-100:]=0;b=L.copy();b[:s2-100]=0
ra=rev(a);ra[stop:]=0;ra[stop-k:stop]*=np.linspace(1,0,k)[:,None]
Y=L+.32*(ra+rev(b));Y/=np.abs(Y).max();Y=np.tanh(Y*1.5)/np.tanh(1.5)*.84
e=int(2*SR);Y[-e:]*=np.linspace(1,0,e)[:,None]
w=wave.open('music.wav','wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((Y*32767).astype('<i2').tobytes());w.close()
r=[np.sqrt((Y[int(q*B*SR):int((q+2)*B*SR)]**2).mean()) for q in range(0,116,2)];print(' '.join(f'{q}:{20*np.log10(x+1e-9):.0f}' for q,x in zip(range(0,116,2),r)))
