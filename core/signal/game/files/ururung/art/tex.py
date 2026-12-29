# 1번 스테이지 바닥 그림: 흙, 낙엽, 풀밭, 굴 바닥. 이어 붙여도 티가 없는 1024 그림과 노멀
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
N=2048
R=np.random.default_rng(7)
def noise(f,seed):
    r=np.random.default_rng(seed);g=r.random((f,f));x=np.arange(N)*f/N;i=x.astype(int);t=x-i;t=t*t*(3-2*t);a=g[i%f];b=g[(i+1)%f];
    m=a*(1-t[:,None])+b*t[:,None];return m[:,i%f]*(1-t)+m[:,(i+1)%f]*t
def fbm(f,seed,o=5,p=.5):
    s=0;a=1;t=0
    for k in range(o): s=s+a*noise(f*2**k,seed+k);t+=a;a*=p
    return s/t
C=lambda h:np.array([int(h[i:i+2],16) for i in(1,3,5)])/255.
def ramp(t,cs):
    cs=np.array([C(c) for c in cs]);x=np.clip(t,0,1)*(len(cs)-1);i=np.minimum(x.astype(int),len(cs)-2);f=(x-i)[...,None];return cs[i]*(1-f)+cs[i+1]*f
st=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
class Cv:
    def __init__(s,rgb,h): s.c=rgb.copy();s.h=h.copy()
    def put(s,spr,ht,cx,cy,sh=.5,off=(7,9),blur=5):
        # spr rgba 0..1, ht 높이
        H,W=ht.shape;ys=(np.arange(H)+int(cy)-H//2)%N;xs=(np.arange(W)+int(cx)-W//2)%N
        a=spr[...,3]
        if sh:
            m=np.asarray(Image.fromarray((np.pad(a,12)*255).astype('uint8')).filter(ImageFilter.GaussianBlur(blur)))/255.*sh
            y2=(np.arange(H+24)+int(cy)-H//2-12+off[1])%N;x2=(np.arange(W+24)+int(cx)-W//2-12+off[0])%N;ix=np.ix_(y2,x2);s.c[ix]*=(1-m[...,None]*np.array([.8,.9,.75]))
        ix=np.ix_(ys,xs);s.c[ix]=s.c[ix]*(1-a[...,None])+spr[...,:3]*a[...,None];s.h[ix]=s.h[ix]*(1-a)+(s.h[ix]*.35+ht)*a
def leaf(L,cols,r,kind='nut'):
    S=int(L*1.15)|1;y,x=np.mgrid[0:S,0:S];ang=r.random()*6.283;u=(x-S/2)*np.cos(ang)+(y-S/2)*np.sin(ang);v=-(x-S/2)*np.sin(ang)+(y-S/2)*np.cos(ang)
    v=v+np.sin(u/L*3+r.random()*6)*L*.05;t=u/L+.5
    if kind=='nut': w=L*.17*np.sin(np.pi*np.clip(t,0,1)**.85)*(1+.10*np.abs(((t*13)%1)-.5)*2)
    else: w=L*.30*np.sin(np.pi*np.clip(t,0,1)**.7)*(1+.06*np.sin(t*20))
    a=np.clip((w-np.abs(v))/1.6+.5,0,1)*((t>0)&(t<1));stem=np.clip((L*.012-np.abs(v))+.8,0,1)*((t>-.04)&(t<.15))
    q=np.abs(v)/np.maximum(w,1);base=C(cols[r.integers(len(cols))]);b2=C(cols[r.integers(len(cols))])
    side=np.where(v>0,1.13,.86);vein=np.exp(-((((t*11-q*1.6)%1)-.5)/.10)**2)*.16*(q>.06);mid=np.exp(-(v/(L*.011))**2)*.3
    c=(base*(1-t[...,None])+b2*t[...,None])*side[...,None]*(1.04-.25*q[...,None]**3)+(vein+mid)[...,None]*np.array([1,.85,.5])*.5
    n=r.random((S//6+2,S//6+2));spot=np.asarray(Image.fromarray((n*255).astype('uint8')).resize((S,S),3))/255.;c=c*(1-.35*st(.72,.95,spot))[...,None]
    h=.35+.35*(1-q)+.15*np.sin(t*4+r.random()*6);al=np.maximum(a,stem);return np.dstack([np.clip(c,0,1),al]),h*al
def stone(D,cols,r):
    S=int(D*1.3)|1;y,x=np.mgrid[0:S,0:S];a=r.random()*3.14;X=(x-S/2)*np.cos(a)+(y-S/2)*np.sin(a);Y=-(x-S/2)*np.sin(a)+(y-S/2)*np.cos(a);Y=Y*(1.15+r.random()*.5);th=np.arctan2(Y,X);p=r.random(4)*6.283
    rr=D/2*(1+.07*np.sin(2*th+p[0])+.06*np.sin(3*th+p[1])+.035*np.sin(5*th+p[2]));d=np.hypot(X,Y)/rr;al=np.clip((1-d)*D/3,0,1);h=np.sqrt(np.clip(1-d**2.6,0,1))
    gy,gx=np.gradient(h*D*.28);li=np.clip(.80-gx*.55-gy*.75,.42,1.32);c=C(cols[r.integers(len(cols))])*li[...,None]
    n=r.random((S//5+2,S//5+2));sp=np.asarray(Image.fromarray((n*255).astype('uint8')).resize((S,S),3))/255.;c*=(.9+.2*sp)[...,None];return np.dstack([np.clip(c,0,1),al]),h*.9*al
def blade(L,w,ang,c0,c1):
    S=int(L*1.2)|1;y,x=np.mgrid[0:S,0:S];u=(x-S/2)*np.cos(ang)+(y-S/2)*np.sin(ang);v=-(x-S/2)*np.sin(ang)+(y-S/2)*np.cos(ang);t=u/L+.5;v=v-np.sin(t*2.2)*L*.08;W=w*np.sin(np.pi*np.clip(t,0,1)**.55)
    a=np.clip(W-np.abs(v)+.5,0,1)*((t>0)&(t<1));c=(c0*(1-t[...,None])+c1*t[...,None])*np.where(v>0,1.1,.9)[...,None]+np.exp(-(v/1.2)**2)[...,None]*.06;return np.dstack([np.clip(c,0,1),a]),(.2+.6*t)*a
def save(cv,name,k=5,q=86):
    im=Image.fromarray((np.clip(cv.c,0,1)*255).astype('uint8')).resize((1024,1024),Image.LANCZOS);im.save(f'{name}.webp',quality=q,method=6)
    h=np.asarray(Image.fromarray(cv.h.astype('float32')).resize((1024,1024),Image.BOX));gx=(np.roll(h,-1,1)-np.roll(h,1,1))*k;gy=(np.roll(h,-1,0)-np.roll(h,1,0))*k
    n=np.dstack([-gx,gy,np.ones_like(h)]);n/=np.linalg.norm(n,axis=2,keepdims=True);Image.fromarray(((n*.5+.5)*255).astype('uint8')).save(f'{name}_n.webp',quality=88,method=6);im.save(name+'.png')
AUT=['#e8a02c','#d9741f','#f0c040','#b8501c','#c98a34','#9a5a28','#a83a1c','#d8b45a'];BRN=['#8a5a30','#a06a38','#6e4524','#b07c42','#7c5a3a']
def dirt():
    a=fbm(4,1);b=fbm(16,9,5,.6);d=fbm(64,30,4,.7);t=a*.5+b*.35+d*.25;c=ramp(st(.32,.78,t),['#5c3d24','#7d5532','#9a6e42','#b58a57']);c*=(.86+.28*d)[...,None]
    crack=st(.0,.05,np.abs(fbm(10,55,4)-.5));c*=(.80+.2*crack)[...,None];return Cv(c,t*.7+crack*.12+d*.25)
def mk_dirt():
    cv=dirt();r=R
    for i in range(900): cv.put(*stone(r.uniform(9,26),['#8f8172','#a3937f','#76685c','#b09a7c','#7f6a52'],r),r.integers(N),r.integers(N),.45,(3,4),3)
    for i in range(70): cv.put(*stone(r.uniform(34,92),['#8d867c','#a39a8c','#787268','#9a8c78'],r),r.integers(N),r.integers(N),.6,(6,8),6)
    for i in range(150):
        L=r.uniform(40,130);cv.put(*blade(L,2.6,r.random()*6.3,C('#4a301c'),C('#6d4a2c')),r.integers(N),r.integers(N),.4,(3,4),2)
    for i in range(130): cv.put(*leaf(r.uniform(70,118),BRN if r.random()<.55 else AUT,r),r.integers(N),r.integers(N),.5)
    save(cv,'dirt',4)
def mk_litter():
    cv=dirt();cv.c*=.62;r=R
    for i in range(1500): 
        s,h=leaf(r.uniform(80,135),BRN if r.random()<.75-.5*i/1500 else AUT,r);s[...,:3]*=.72+.36*i/1500;cv.put(s,h,r.integers(N),r.integers(N),.55,(6,8),6)
    save(cv,'litter',5)
def mk_meadow():
    a=fbm(4,81);c=ramp(a,['#27401f','#34541f','#3f5f26']);cv=Cv(c,a*.2);r=R;f=fbm(5,90)
    for i in range(15000):
        k=i/15000;x,y=r.integers(N),r.integers(N);g=np.clip(f[y,x]*1.5-.25+r.normal(0,.12),0,1);c0=ramp(np.array(g*.7),['#2c4a1e','#416a24','#5f8a2c','#8aa63a'])*(.6+.5*k);c1=ramp(np.array(g),['#4c7a28','#74a034','#a4c04a','#d0d06a'])*(.72+.42*k);L=r.uniform(34,86)
        cv.put(*blade(L,r.uniform(2.6,5.4),-1.57+r.normal(0,1.0),c0,c1),x,y,.0 if i%3 else .3,(3,4),2)
    for i in range(150): cv.put(*leaf(r.uniform(70,112),AUT,r),r.integers(N),r.integers(N),.5)
    save(cv,'meadow',4)
def voro(n,seed):
    r=np.random.default_rng(seed);p=(np.stack(np.meshgrid(np.arange(n),np.arange(n)),-1).reshape(-1,2)+r.uniform(.12,.88,(n*n,2)))/n
    from scipy.spatial import cKDTree
    P=np.concatenate([p+[i,j] for i in(-1,0,1) for j in(-1,0,1)]);T=cKDTree(P);y,x=np.mgrid[0:N,0:N]/N;wx=(fbm(8,5)-.5)*.05;wy=(fbm(8,15)-.5)*.05;d,i=T.query(np.stack([x+np.roll(wx,0),y+wy],-1).reshape(-1,2),k=2,workers=-1);A=P[i[:,0]];B=P[i[:,1]];e=(d[:,1]**2-d[:,0]**2)/(2*np.linalg.norm(A-B,axis=1));return e.reshape(N,N),(i[:,0]%(n*n)).reshape(N,N)
def mk_cave():
    e,i=voro(7,3);r=R;b=st(0,.018,e);tone=r.random(49)[i];a=fbm(6,40);d=fbm(48,44,4,.65);h=b*.9+tone*.25+a*.35+d*.22
    gy,gx=np.gradient(h);li=np.clip(1-(gx+gy)*26,.55,1.5);t=tone*.35+a*.45+d*.3;c=ramp(st(.2,.9,t),['#2f4356','#46607a','#6b86a0','#93a8b8'])*li[...,None];c*=(.35+.65*st(0,.010,e))[...,None]
    m=st(.56,.70,fbm(5,60)*.8+fbm(40,61,3)*.2+(1-b)*.20);mc=ramp(fbm(90,70,3,.7),['#22443f','#2f6456','#4f9078']);c=c*(1-m[...,None]*.72)+mc*(.55+.5*d)[...,None]*m[...,None]*.9;cv=Cv(c,h+m*.15*d)
    for q in range(420): cv.put(*stone(r.uniform(9,30),['#6d8296','#8a9cab','#55697c'],r),r.integers(N),r.integers(N),.5,(3,4),3)
    save(cv,'cavern',5)
import sys
if __name__!="__main__":sys.argv=[""]
if __name__=="__main__":
    for n in sys.argv[1:] or["dirt","litter","meadow","cave"]: globals()["mk_"+n]()
