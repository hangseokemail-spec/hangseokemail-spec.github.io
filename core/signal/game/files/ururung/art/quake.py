# 땅이 깨진 모양의 자료 그림. 빨강 가장 가까운 틈까지의 거리, 초록 그 틈의 굵기(바퀴살은 굵고 둥근 틈은 가늘게), 파랑 땅 조각마다의 높낮이
# 쓰는 법: python3 art/quake.py app/assets/x_quake.webp
import sys
import numpy as np
from PIL import Image
N=512;rng=np.random.default_rng(41)
v=(np.arange(N)+.5)/N*2-1;X,Z=np.meshgrid(v,v)
def kink(cell,amp,seed): # 세모 격자 위의 곧은 보간: 부드럽게 휘지 않고 꺾인다
    r=np.random.default_rng(seed);m=int(4/cell)+4;a=r.uniform(-amp,amp,(m,m))
    y=(Z+1.5)/cell;x=(X+1.5)/cell+y*.5;i=np.floor(x).astype(int)%(m-1);j=np.floor(y).astype(int)%(m-1);f=x-np.floor(x);g=y-np.floor(y)
    up=f>g;return np.where(up,a[j,i]+(a[j,i+1]-a[j,i])*f+(a[j+1,i+1]-a[j,i+1])*g,a[j,i]+(a[j+1,i]-a[j,i])*g+(a[j+1,i+1]-a[j+1,i])*f)
wx=X+kink(.17,.040,1)+kink(.07,.012,2);wz=Z+kink(.17,.040,3)+kink(.07,.012,4)
pts=[]
for r,n in[(.13,4),(.34,7),(.60,9),(.90,11),(1.25,13)]:
    o=rng.uniform(0,6.28)
    for i in range(n):
        a=o+(i+rng.uniform(-.26,.26))/n*6.283;q=r*rng.uniform(.84,1.16);pts.append((np.sin(a)*q,np.cos(a)*q))
P=np.array(pts);D=np.stack([np.hypot(wx-x,wz-z) for x,z in P]);k=D.argmin(0)
E=np.full((N,N),9.);W=np.zeros((N,N));H=rng.uniform(0,1,(len(P),len(P)));H=(H+H.T)/2
for i in range(len(P)):
    m=k==i
    for j in range(len(P)):
        if i==j:continue
        d=P[j]-P[i];L=np.hypot(*d);mid=(P[i]+P[j])/2
        e=((mid[0]-wx)*d[0]+(mid[1]-wz)*d[1])/L
        rm=np.hypot(*mid)+1e-6;circ=abs(d@mid)/(L*rm)               # 1이면 둥근 틈, 0이면 바퀴살
        w=(1-.62*circ**1.5)*(.72+.56*H[i,j])
        if circ>.6 and rm>.62:w*=.25 if H[i,j]<.5 else .7        # 바깥의 둥근 틈은 절반쯤만
        b=m&(e<E);E[b]=e[b];W[b]=w
tone=rng.uniform(0,1,len(P))[k]
Image.fromarray((np.dstack([np.clip(E/.16,0,1),np.clip(W/1.3,0,1),tone])*255).round().astype('uint8')).save(sys.argv[1],lossless=True,method=6)
