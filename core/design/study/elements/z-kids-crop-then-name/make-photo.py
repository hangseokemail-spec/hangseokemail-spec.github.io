# 딸기 겉면을 계산으로 만든다: 몸통은 돌린 꼴, 겉에 나선으로 놓인 오목한 자리와 씨
import numpy as np
from PIL import Image,ImageFilter
rng=np.random.default_rng(3)
def render(W,H,cx,cy,S,out,bg=None,q=86):
    # S: 딸기 반높이(px)
    rng=np.random.default_rng(3)
    y,x=np.mgrid[0:H,0:W].astype(np.float32); u=(x-cx)/S; v=(y-cy)/S
    # 반지름 윤곽 r(v): 위는 넓고 아래는 뾰족
    t=np.clip((v+1)/2,0,1)
    R=lambda t:0.84*np.power(np.clip(np.sin(np.pi*np.power(t,.66)),0,1),.56)*(1-.10*t)
    r=R(t); e=1e-3; dr=(R(np.clip(t+e,0,1))-R(np.clip(t-e,0,1)))/(4*e)
    ins=(np.abs(v)<.999)&(np.abs(u)<r)
    s=np.clip(u/np.maximum(r,1e-4),-1,1); th=np.arcsin(s)
    z=r*np.cos(th)
    nx=np.sin(th);nz=np.cos(th);ny=-dr/1.0; L=np.sqrt(1+ny**2);nx/=L;nz/=L;ny/=L
    # 씨 자리
    n=250;g=np.pi*(3-np.sqrt(5)); hgt=np.zeros_like(u); seed=np.zeros_like(u); sx=np.zeros_like(u);sy=np.zeros_like(u); dimp=np.zeros_like(u)
    area=np.cumsum(R(np.linspace(0,1,2000)));area/=area[-1]
    for k in range(n):
        tt=np.interp((k+.5)/n,area,np.linspace(0,1,2000)); a=(k*g)%(2*np.pi)-np.pi
        a+=rng.normal(0,.05); tt+=rng.normal(0,.004)
        if abs(a)>1.55: continue
        rr=R(np.array(tt)); px=rr*np.sin(a);py=2*tt-1;ca=np.cos(a)
        sz=.052*(.8+.25*np.sin(np.pi*tt))
        if cx+px*S<-90*S/250 or cx+px*S>W+90*S/250 or cy+py*S<-90*S/250 or cy+py*S>H+90*S/250: continue
        x0=int(max(0,cx+(px-.24)*S));x1=int(min(W,cx+(px+.24)*S));y0=int(max(0,cy+(py-.24)*S));y1=int(min(H,cy+(py+.24)*S))
        if x1<=x0 or y1<=y0: continue
        sl=(slice(y0,y1),slice(x0,x1))
        dx=(u[sl]-px)/max(ca,.12);dy=(v[sl]-py)
        d2=(dx/sz)**2+(dy/(sz*1.22))**2
        dimp[sl]=np.maximum(dimp[sl],np.exp(-d2*.9))
        hgt[sl]-=.024*np.exp(-d2*.95)
        rot=.0; sw=.0150;sh=.0250
        # 씨는 물방울꼴
        q2=(dx/(sw*(1-.35*np.clip(-dy/sh,-1,1))))**2+(dy/sh)**2
        m=np.clip((1-q2)*6,0,1); up=m>seed[sl]
        seed[sl]=np.where(up,m,seed[sl]); sx[sl]=np.where(up,dx/sw,sx[sl]); sy[sl]=np.where(up,dy/sh,sy[sl])
    # 잔결
    nse=Image.fromarray((rng.random((H//3+2,W//3+2))*255).astype('uint8')).resize((W,H),3).filter(ImageFilter.GaussianBlur(max(1,S/300)))
    nse=(np.asarray(nse).astype(np.float32)/255-.5)
    hgt+=nse*.0016
    gy,gx=np.gradient(hgt*S); k=1.35
    nx2=nx-gx*k;ny2=ny-gy*k;nz2=nz;L=np.sqrt(nx2**2+ny2**2+nz2**2);nx2/=L;ny2/=L;nz2/=L
    lx,ly,lz=-.50,-.62,.60; dif=np.clip(nx2*lx+ny2*ly+nz2*lz,0,1); hz=lz+1;hl=np.sqrt(lx*lx+ly*ly+hz*hz); sp=np.clip((nx2*lx+ny2*ly+nz2*hz)/hl,0,1)
    fres=(1-np.clip(nz2,0,1))**3
    top=np.clip(1-t*9,0,1)**1.5
    base=np.stack([.80+.0*t,.055+.03*t,.075+.0*t],-1); base=base*(1-top[...,None])+np.array([.95,.62,.42])*top[...,None]
    base*= (1-.32*dimp)[...,None]
    amb=.46+.18*np.clip(-ny2,0,1)
    c=base*(amb+.95*dif)[...,None]+np.array([.45,.05,.03])*((1-dif)*.10)[...,None]
    c+= (sp**42*.62+sp**9*.10)[...,None]*np.array([1,.96,.93])
    c+= fres[...,None]*np.array([.28,.10,.10])*.6
    # 씨 색
    sl=np.clip(.62-.30*sx-.28*sy,0,1.2); sc=np.stack([.93*sl+.12,.72*sl+.06,.24*sl+.02],-1); sc+=(np.clip(1-((sx+.3)**2+(sy+.35)**2)*4,0,1)**2*.5)[...,None]
    sc*=(1-.45*np.clip(np.abs(sx)-.45,0,1))[...,None]
    c=c*(1-seed[...,None])+sc*seed[...,None]
    al=np.clip((r-np.abs(u))*S/1.4,0,1)*(np.abs(v)<.998)
    c=np.clip(c,0,1)**(1/1.12)
    im=np.dstack([c,al]); Image.fromarray((im*255).astype('uint8'),'RGBA').save(out)

import sys
K=1700/430
# 전체: 화면의 (880,560)이 가운데. 창: 화면에서 (708,430) 345.5x259
wx,wy=760,470
render(780,880,390,440,430,'/tmp/k/small.png')
render(1366,1024,(880-wx)*K,(560-wy)*K,1700,'/tmp/k/big.png')
