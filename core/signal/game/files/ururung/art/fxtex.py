# 공격 효과 그림: 돌 결, 갈라진 흙, 붓 자국 베기, 빛기둥, 낙엽 고리
import numpy as np
from PIL import Image,ImageFilter
import tex
def N(n): tex.N=n
fb=tex.fbm;st=tex.st;C=tex.C
def out(rgb,a,name,size=None,q=88):
    im=np.dstack([np.broadcast_to(np.asarray(rgb,float),a.shape+(3,)),a]);im=Image.fromarray((np.clip(im,0,1)*255).astype('uint8'),'RGBA')
    if size: im=im.resize(size,Image.LANCZOS)
    im.save(name+'.webp',quality=q,method=6,alpha_quality=90,exact=True)
def blur(a,r): return np.asarray(Image.fromarray((np.clip(a,0,1)*255).astype('uint8')).filter(ImageFilter.GaussianBlur(r)))/255.
# 돌: 망치 머리처럼 연보랏빛 회색에 얼룩, 잔구멍, 금. 밝기는 셰이더에서 색으로 바꾼다
def rock():
    N(1024);a=fb(5,3);b=fb(20,11,5,.62);d=fb(90,23,3,.7);t=st(.28,.74,a*.45+b*.55)
    c=tex.ramp(t,['#6d6780','#9b97a8','#c3bfc6','#e9e4df'])
    pit=st(.60,.70,d)*st(.45,.6,b);crk=np.exp(-(np.abs(fb(5,55,5)-.5)/.007)**2)*st(.42,.55,fb(4,70,2))
    c=c*(1-.38*pit-.55*crk)[...,None]*(.86+.28*d)[...,None]
    h=.55*t+.25*b+.2*d-.25*pit-.45*crk;h=(h-h.min())/(h.max()-h.min())
    # 빨강 밝기, 초록과 파랑은 높이의 기울기
    l=c.mean(2);l=np.clip((l-np.percentile(l,.5))/(np.percentile(l,99.5)-np.percentile(l,.5)),0,1)
    sm=lambda q:np.asarray(Image.fromarray(q.astype('float32')).resize((512,512),Image.BOX));l=sm(l);h=sm(h);g=lambda ax:np.clip(.5+(np.roll(h,-1,ax)-np.roll(h,1,ax))*1.6,0,1)
    Image.fromarray((np.dstack([l,g(1),1-g(0)])*255).astype('uint8')).save('t_rock.webp',quality=90,method=6)
# 땅이 갈라진 자국: 마른 흙판이 깨진 모양. 틈은 어둡고, 들린 가장자리만 빛난다
def crack():
    S=1024;r=np.random.default_rng(4);N(S);y,x=np.mgrid[0:S,0:S].astype(float);wx=(fb(14,4,4)-.5)*70;wy=(fb(14,14,4)-.5)*70;X=x-S/2+wx;Y=y-S/2+wy
    P=[(0,0)]
    for k,(n,R) in enumerate(((5,95),(8,215),(11,350),(14,500),(16,660))):
        for i in range(n): a=(i+.5*(k%2)+r.uniform(-.28,.28))/n*6.283;P.append((np.cos(a)*R*r.uniform(.86,1.14),np.sin(a)*R*r.uniform(.86,1.14)))
    P=np.array(P);D=np.sort(np.hypot(X[...,None]-P[:,0],Y[...,None]-P[:,1]),axis=2)[...,:2];e=(D[...,1]-D[...,0])/2;d=np.hypot(x-S/2,y-S/2)/(S/2)
    th=np.arctan2(Y,X);reach=.62+.30*np.sin(th*3+1)*.5+.34*(fb(5,24,3)-.5)*2;f=1-st(reach*.55,reach*1.12,d);w=(12*np.maximum(1-d,0)**1.3+2.2)*f
    core=st(1.0,-.6,e-w)*(f>.01);lip=np.exp(-((e-w-5)/4.5)**2)*f;n=fb(40,34,4,.65);heat=np.exp(-(d/.30)**2)
    lum=np.clip(.05*core+lip*(.7+.8*n)*(1-core)+.35*(1-core)*(1-lip)*n,0,1);al=np.clip(core*.95*f**.5+lip*(.35+.6*n)*(.45+.55*heat)+(1-core)*np.exp(-np.maximum(e-w,0)/16)*.28*f,0,1)
    out(lum[...,None]*np.ones(3),al,'x_crack',(512,512))
# 붓 자국: 결 따라 끊기는 가는 줄. u 방향으로 그은 것
def bris(w,h,seed,rough=1.0):
    r=np.random.default_rng(seed);H=h;base=np.interp(np.arange(H),np.arange(0,H+3,3),r.random(len(np.arange(0,H+3,3))));co=np.interp(np.arange(H),np.arange(0,H+17,17),r.random(len(np.arange(0,H+17,17))))
    row=base*.6+co*.5;x=np.linspace(0,1,w);out=np.zeros((H,w));ph=r.random(H)
    wob=np.cumsum(r.normal(0,1,(H//4+1,w//24+2)),1)*.05;wob=np.asarray(Image.fromarray(wob.astype('float32')).resize((w,H),Image.BICUBIC))
    return np.clip(row[:,None]+wob*rough,0,1)
def arc():
    w,h=1024,256;b=bris(w,h,5);u=np.linspace(0,1,w)[None];v=np.linspace(0,1,h)[:,None]
    start=.02+.55*(1-b);lead=.985-.05*b
    along=st(0,.35,(u-start))*(1-st(0,.03,u-lead))
    prof=v**1.5*(1-st(.93,1.0,v+.05*(b-.5)));dry=.30+.70*st(.30,.62,b+.35*v-.25*(1-u))
    a=np.clip(along*prof*dry*1.25,0,1);edge=np.exp(-((v-.90)/.035)**2)*st(.25,.7,u)
    lum=np.clip(.62+.38*b+.5*edge,0,1);out(lum[...,None]*np.ones(3),np.clip(a+edge*along*.6,0,1),'x_arc',(512,128))
def moon():
    W,H=512,1024;y,x=np.mgrid[0:H,0:W];X=(x+104);Y=y-H/2;R=np.hypot(X,Y);th=np.arctan2(Y,X)
    k=(R-240)/360;kk=np.clip(k,0,1);lim=1.12-.12*kk;p=th/lim;b=bris(1024,256,9)
    bb=b[np.clip((kk*255).astype(int),0,255),np.clip(((p*.5+.5)*1023).astype(int),0,1023)]
    tip=1-st(.35+.45*bb,1.0,np.abs(p));body=kk**1.7*(1-st(.965,1.0,k))*(k>0)
    dry=.25+.75*st(.32,.62,bb+.45*kk-.12);edge=np.exp(-((k-.93)/.035)**2)
    out((np.clip(.55+.45*bb+.5*edge,0,1))[...,None]*np.ones(3),np.clip(body*dry*tip*1.25+edge*tip*.75,0,1),'x_moon',(256,512))
# 빛기둥: 세로 빛살, 위와 아래가 스르르 사라진다. 좌우로 이어진다
def pil():
    N(512);n=fb(8,31,4,.6);col=n[0:1]*.0+np.interp(np.arange(512),np.arange(512),fb(16,41,4,.65)[7])[None];v=np.linspace(0,1,512)[:,None]
    s=st(.36,.72,col);top=st(0,.25+.55*(1-s),v);bot=1-st(.93,1,v);a=(.10+.90*s)*top*bot*(.55+.6*n)*(.35+.65*v)
    out(np.clip(.6+.5*s,0,1)[...,None]*np.ones((512,512,1))*np.ones(3),np.clip(a*1.3,0,1),'x_pil',(256,256))
# 퍼지는 고리: 흙먼지가 밀려 나가는 결
def ring():
    N(1024);n=fb(24,61,4,.65)[:256];b=fb(64,71,3,.6)[0:1];v=np.linspace(0,1,256)[:,None]
    ed=.90+.07*(b-.5);a=np.clip(v/ed,0,1)**(1.6+2.4*b)*(1-st(ed,ed+.09,v))*(.45+.85*n);e=np.exp(-((v-ed+.03)/.03)**2)
    out(np.clip(.6+.4*n+.4*e,0,1)[...,None]*np.ones(3),np.clip(a+.35*e*n*1.6,0,1),'x_ring',(512,64))
# 떨어질 자리: 모여드는 낙엽(가을 숲)과 흙먼지(다른 곳)
def land():
    S=1024;r=np.random.default_rng(21);tex.R=r;c=np.zeros((S,S,3));al=np.zeros((S,S))
    for i in range(190):
        t=r.random();a=r.random()*6.283;R=S*(.285+.165*t**.8);s,h=tex.leaf(r.uniform(46,84),tex.AUT if r.random()<.8 else tex.BRN,r);H,W=h.shape
        y0=int(S/2+np.sin(a)*R-H/2);x0=int(S/2+np.cos(a)*R-W/2)
        if y0<0 or x0<0 or y0+H>S or x0+W>S: continue
        q=s[...,3];sl=np.s_[y0:y0+H,x0:x0+W];sh=np.roll(q,(5,4),(0,1))*.5
        c[sl]=c[sl]*(1-sh[...,None])
        al[sl]=np.maximum(al[sl],sh);c[sl]=c[sl]*(1-q[...,None])+s[...,:3]*1.08*q[...,None];al[sl]=np.maximum(al[sl],q)
    out(c,al,'x_leaf',(512,512));N(S);y,x=np.mgrid[0:S,0:S];d=np.hypot(x-S/2,y-S/2)/(S/2);th=np.arctan2(y-S/2,x-S/2);n=fb(12,81,4,.6);w=np.zeros((S,S))
    for i in range(26):
        a0=r.random()*6.283;L=r.uniform(.5,1.3);R=r.uniform(.60,.90);dt=((th-a0)%6.283)/L;w=np.maximum(w,np.exp(-((d-R+.10*dt)/.018)**2)*(dt<1)*np.sin(np.pi*np.clip(dt,0,1))**.7*r.uniform(.5,1))
    out([1,1,1],np.clip(w*(.4+n),0,1),'x_dust',(512,512))
if __name__=='__main__':
    for f in(rock,crack,arc,moon,pil,ring,land): f()
