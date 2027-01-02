import numpy as np,sys;sys.path.insert(0,'.')
from sdf import *
from PIL import Image,ImageFilter
from scipy import ndimage as ndi
N=1024;D='/home/user/w10/core/signal/game/files/ururung/app/assets/';y,x=np.mgrid[0:N,0:N].astype(np.float32)/N;P=np.stack([x,y,0*x],-1);rs=np.random.RandomState(4)
def nz(f,s,o=3):return noise(P,f,s,o)
def light(h,k):gy,gx=np.gradient(ndi.gaussian_filter(h,1.0));return np.clip(1+(-gx*.8-gy)*k,.55,1.5)
def save(c,n,q):im=Image.fromarray((np.clip(c,0,1)*255).astype(np.uint8)).resize((512,512),Image.LANCZOS);im.save(D+'t_'+n+'.webp',quality=q);im.save('/home/user/k10/'+n+'.png');import os;print(n,os.path.getsize(D+'t_'+n+'.webp'))
# ---- 달 제단 바닥: 모서리에서 둘러 나가는 돌 고리. 뒤집어 이으면 둥근 달무늬가 된다
h=np.zeros((N,N),np.float32);tone=np.zeros((N,N),np.float32);ring=np.zeros((N,N),bool)
r=np.sqrt(x*x+y*y);th=np.arctan2(y,x)/(np.pi/2);wob=(nz(4,3)-.5)*.012;R=r+wob;ed=[0,.17,.23,.42,.62,.68,.90];gap=np.full((N,N),1.,np.float32);cell=np.zeros((N,N),np.int32)
for i in range(len(ed)-1):
    m=(R>=ed[i])&(R<ed[i+1]);n=[1,4,5,7,14,9][i];u=th*n+(.5 if i%2 else 0);f=np.abs(u-np.round(u))*np.pi/2/n*r;g=np.minimum(np.minimum(R-ed[i],ed[i+1]-R)if i else ed[1]-R,f if i else 9);gap[m]=g[m];cell[m]=(np.floor(u+.5).astype(int)+i*31)[m]
m=R>=ed[-1];d2=np.minimum(np.abs((x+.03)*4-np.round((x+.03)*4)),np.abs((y+.03)*4-np.round((y+.03)*4)))/4;gap[m]=np.minimum(R-ed[-1],d2)[m];cell[m]=(np.round(x*4)*7+np.round(y*4)*13+200).astype(int)[m]
tone=rs.rand(4000)[cell%4000];st=ss(.002,.010,gap+(nz(30,8,2)-.5)*.004);hh=st*.022+nz(9,5)*.012+nz(60,6,2)*.003
c=mix(hexc('#c9cfdf')*np.ones((N,N,1),np.float32),hexc('#e9ebf3')*np.ones((N,N,1),np.float32),tone);c=c*(.88+.2*nz(7,11,4))[...,None];sp=ndi.gaussian_filter(rs.rand(N,N).astype(np.float32),1.5);sp=(sp-sp.mean())/sp.std();c=mix(c,hexc('#8f97b2'),.5*ss(1.2,2.2,sp));c=mix(c,A(1,1,1),.6*ss(1.3,2.4,-sp));c=c*(1-.16*ss(.55,.75,nz(14,71,4)))[...,None];hh=hh+sp*.0009;crk=np.abs(nz(5,91,4)-.5);c=mix(c,hexc('#7d87a3'),.6*ss(.006,.001,crk)*(nz(3,5)>.5));edg=ss(.028,.010,gap)*ss(.004,.012,gap);c=mix(c,A(1,1,1),.35*edg)
band=((R>.17)&(R<.23))|((R>.62)&(R<.68));c=mix(c,hexc('#8fa3cf'),band*.62)
# 고리 띠 안의 달: 차고 기운다
for rr,n in((.20,4),(.65,7)):
    for k in range(n+1):
        a=k/n*np.pi/2;cx,cy=np.cos(a)*rr,np.sin(a)*rr;q=np.sqrt((x-cx)**2+(y-cy)**2);o=.021*(1-2*k/n)*1.2;on=(q<.021)&(np.sqrt((x-cx-o)**2+(y-cy)**2)>.019*(abs(1-2*k/n)>.05)*1.);c=mix(c,hexc('#fff6d6'),ss(.0225,.0205,q)*on);hh-=.004*(q<.021)
q=np.sqrt((x)**2+(y)**2);cr=np.maximum(q-.125,-(np.sqrt((x-.05)**2+(y-.02)**2)-.105));c=mix(c,hexc('#fff3cc'),ss(.002,-.002,cr));hh-=.005*(cr<0)
c=mix(hexc('#7a84a2')*np.ones((N,N,1),np.float32),c,st);mo=ss(.52,.64,nz(5,21,4)+.12*(1-st));c=mix(c,hexc('#86a888')*(.75+.4*nz(50,2,2))[...,None],mo*.55);c=c*light(hh,26)[...,None];save(c,'moon',72)
# ---- 억새 산길: 다져진 흙과 은빛 풀, 작은 흰 꽃, 별 조각
c=mix(hexc('#8b93a8')*np.ones((N,N,1),np.float32),hexc('#a9a6b0')*np.ones((N,N,1),np.float32),nz(5,2,4));hh=nz(12,6,4)*.02;im=np.zeros((N,N),np.float32);col=c.copy()
g=nz(3.2,31,3)
def blades(n,cols,L0,mn):
    global col,hh
    from PIL import ImageDraw
    a=Image.fromarray((np.clip(col,0,1)*255).astype(np.uint8));d=ImageDraw.Draw(a)
    for _ in range(n):
        X,Y=rs.randint(0,N,2)
        if g[Y,X]<mn+rs.rand()*.12:continue
        t=rs.uniform(-.7,.7)-np.pi/2;l=rs.uniform(.6,1.3)*L0;k=rs.uniform(.75,1.1);cc=cols[rs.randint(len(cols))]*k;b=t+rs.uniform(-.5,.5);x1,y1=X+np.cos(t)*l*.6,Y+np.sin(t)*l*.6;x2,y2=x1+np.cos(b)*l*.4,y1+np.sin(b)*l*.4;cc=tuple(int(np.clip(v,0,1)*255) for v in cc);d.line([(X,Y),(x1,y1)],fill=cc,width=5);d.line([(x1,y1),(x2,y2)],fill=tuple(min(255,int(v*1.15)) for v in cc),width=3)
    col=np.asarray(a).astype(np.float32)/255
# 자갈
for _ in range(150):
    X,Y=rs.rand(2);a,b=rs.uniform(.008,.022,2);q=np.sqrt(((x-X)/a)**2+((y-Y)/b)**2);k=ss(1.05,.9,q);col=mix(col,hexc('#c9cede')*rs.uniform(.75,1.05),k*(g<.52));hh=hh+.010*np.sqrt(np.clip(1-q*q,0,1))*(g<.52)
col=col*light(hh,34)[...,None]
dk=[hexc('#4c6f7c'),hexc('#54808a'),hexc('#456a86')];md=[hexc('#7fa9a4'),hexc('#8fb8b6'),hexc('#7a9fb4')];lt=[hexc('#cfe0dc'),hexc('#dfe6ea'),hexc('#b8d2d4')]
blades(9000,dk,34,.44);blades(7000,md,36,.47);blades(2600,lt,32,.52)
for _ in range(46):
    X,Y=rs.rand(2)
    if g[int(Y*N),int(X*N)]<.5:continue
    for k in range(5):a=k*1.2566+rs.rand()*.3;q=np.sqrt((x-X-np.cos(a)*.0062)**2+(y-Y-np.sin(a)*.0062)**2);col=mix(col,hexc('#ffffff')*rs.uniform(.92,1),ss(.0055,.004,q))
    col=mix(col,hexc('#ffd860'),ss(.0036,.0024,np.sqrt((x-X)**2+(y-Y)**2)))
save(col,'silver',74)
