# 달항아리에 청화로 그린 얼굴: ㅇㅣㅇ / ㅜ / ㅅ = 이웃
import numpy as np,math,subprocess,base64
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter as gf,distance_transform_edt as edt
import c2
W,H,S=1366,1024,2
w,h=int(W*S),int(H*S);rg=np.random.default_rng(5)
# 1) 붓 그림(펼친 면). 1000×1000, 항아리 앞면 경도 ±62°, 높이 -0.75~0.75
T=1200
def st(p,wd,seed=0):
    c=c2.bz(p,60);Wd=c2.bz([(a,0) for a in wd],60);n=len(c);r=np.random.default_rng(seed)
    wob=gf(r.normal(size=n),9);wob/=wob.std()+1e-6
    im=Image.new('L',(T,T),0);dr=ImageDraw.Draw(im);dn=np.zeros((T,T),np.float32)
    k=T/1000
    for i,((x,y),(a,_)) in enumerate(zip(c,Wd)):
        q=max(2,a*(1+.035*wob[i]))/2*k;dr.ellipse([x*k-q,y*k-q,x*k+q,y*k+q],fill=255)
    A=np.array(im)/255.;d=edt(A>.5);
    # 물감이 가장자리와 끝에 고인다
    e=np.exp(-d/5.5);yy,xx=np.mgrid[0:T,0:T]
    ex,ey=c[-1][0]*k,c[-1][1]*k;end=np.exp(-((xx-ex)**2+(yy-ey)**2)/(34*k)**2)
    tex=gf(r.normal(size=(T,T)),(3,14));tex/=tex.std()
    return A,np.clip(.66+.26*e+.30*end+.055*tex,0,1)
def cir(cx,cy,rx,ry,a0,turn=1.04):return [(cx+rx*math.cos(a0+i/11*2*math.pi*turn),cy+ry*math.sin(a0+i/11*2*math.pi*turn)) for i in range(12)]
L=[st(cir(262,372,92,86,-2.0),[26,40,44,40,34,32,36,42,44,38,28,18],1),   # ㅇ 왼눈
   st([(500,236),(506,300),(500,380),(496,470)],[22,44,38,40],2),         # ㅣ 콧등
   st(cir(742,366,94,88,-2.2),[24,38,44,42,36,32,34,40,44,40,30,16],3),   # ㅇ 오른눈
   st([(372,560),(440,546),(560,544),(640,556)],[26,40,34,42],4),         # ㅜ 가로
   st([(504,556),(508,600),(500,646)],[34,40,26],5),                      # ㅜ 세로
   st([(506,676),(498,722),(440,782),(350,822),(286,800)],[26,44,46,38,10],6),   # ㅅ 왼 빗획: 꼭지에서 곧게 내려와 끝만 살짝 든다
   st([(512,716),(556,766),(636,812),(724,790)],[20,44,50,12],7)]
A=np.zeros((T,T));D=np.zeros((T,T))
for a,d in L:
    D=np.maximum(D,a*d);A=np.maximum(A,a)
A=gf(A,1.6);D=gf(D,1.8)
yy,xx=np.mgrid[0:T,0:T]*1000/T
ch=.0
for cx in(150,866):
    ch=ch+np.exp(-(((xx-cx)/78)**2+((yy-560)/60)**2)**1.3)
# 2) 항아리: 회전체, 구 추적
def rad(y):
    """높이 y(-1..1)의 반지름: 위아래 반쪽을 이어 붙인 달항아리"""
    a=np.sqrt(np.clip(1-np.clip(np.abs(y),0,1)**2.25,0,1))
    return a
pitch=math.radians(9);cp,sp=math.cos(pitch),math.sin(pitch)
R=395*S;cxp,cyp=590*S,520*S
X,Y=np.meshgrid((np.arange(w)-cxp)/R,-(np.arange(h)-cyp)/R)
yt,yb=.885,-.88;rt=.452;rb=.40
def sdf(x,y,z):
    q=np.hypot(x*(1-.012*np.sin(3*y+1)),z);k=.985
    ry=np.sqrt(np.clip(1-np.abs(y/ .985)**2.15,1e-4,1))
    d=(q-ry)*np.clip(ry*1.05,.28,.75)
    body=np.maximum(d,np.maximum(y-yt+.03,yb-y))
    neck=np.maximum(np.abs(q-rt-.012*(y-.8)*6)-.026,np.maximum(y-yt-.05,.74-y))
    neck=neck
    foot=np.maximum(q-rb,np.maximum(y-(-.80),-.925-y))
    hole=np.maximum(q-(rt-.03),.70-y)
    b=np.maximum(body,-hole);k=.07;hh=np.clip(k-np.abs(b-neck),0,None)/k
    return np.minimum(np.minimum(b,neck)-hh*hh*k*.25,foot)
# 정사영: 보는 방향은 살짝 내려다봄
ox=X;oy=Y*cp+3*sp;oz=-Y*sp+3*cp;dy,dz=-sp,-cp
t=np.full(X.shape,1.6);
for i in range(90):
    d=sdf(ox,oy+t*dy,oz+t*dz);t=t+np.where(t<5,d*.9,0)
d=sdf(ox,oy+t*dy,oz+t*dz);hit=(np.abs(d)<.012)&(t<5)
px,py,pz=ox,oy+t*dy,oz+t*dz;e=.003
n=np.stack([sdf(px+e,py,pz)-sdf(px-e,py,pz),sdf(px,py+e,pz)-sdf(px,py-e,pz),sdf(px,py,pz+e)-sdf(px,py,pz-e)],-1)
n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-9
bp=gf(rg.normal(size=X.shape),16);bp/=bp.std();gy_,gx_=np.gradient(bp);n[...,0]+=gx_*.04;n[...,1]-=gy_*.04;n/=np.linalg.norm(n,axis=-1,keepdims=True)
l=np.array([-.55,.62,.56]);l/=np.linalg.norm(l);v=np.array([0,sp,cp])
nl=(n*l).sum(-1);dif=np.clip(nl*.78+.22,0,1)**1.15
f=np.array([.8,.15,.45]);f/=np.linalg.norm(f);fil=np.clip((n*f).sum(-1),0,1)
bou=np.clip(-n[...,1]*.6+.4,0,1)
hv=l+v;hv/=np.linalg.norm(hv)
wall=np.array([226,128,98.])
base=np.array([247,245,238.])
col=base*(np.array([.20,.215,.25])+dif[...,None]*np.array([.80,.775,.735])+fil[...,None]*np.array([.10,.12,.16]))+wall*(bou**2)[...,None]*.20
# 물감: 유약 밑이라 살짝 번진다
u=np.arctan2(px,pz)/math.radians(60);vv=py/.80
tu=(u+1)/2*T;tv=(1-(vv+1)/2)*T;ok=hit&(pz>0)&(tu>1)&(tu<T-2)&(tv>1)&(tv<T-2)&(py<.74)&(py>-.8)
from scipy.ndimage import map_coordinates as mc
Q=lambda M:np.where(ok,mc(M,[np.clip(tv,0,T-1),np.clip(tu,0,T-1)],order=1),0)[...,None]
a,dn,c_=Q(A),Q(D),Q(ch)
ink=np.array([.40,.52,.86])*(1-dn)+np.array([.055,.105,.40])*dn
col=col*(1-c_*.30*np.array([.12,.62,.66]))
col=col*(1-a)+col*ink*a*1.05
hs=np.clip((n*hv).sum(-1),0,1)
col+= (hs**260)[...,None]*60+(hs**22)[...,None]*14
# 창살 모양 빛
r_=2*(n*v).sum(-1)[...,None]*n-v;wx=r_[...,0]/(r_[...,2]+1.6);wy=r_[...,1]/(r_[...,2]+1.6)
win=(np.abs(wx+.50)<.13)&(np.abs(wy-.50)<.15)&(np.abs(wx+.50)>.012)&(np.abs(wy-.50)>.012)
col+=gf(win.astype(float),2.2)[...,None]*np.array([64,62,58])
sp_=(rg.random(X.shape)>.99993)&hit;col-=gf(sp_.astype(float),1.3)[...,None]*420
fr=(1-np.clip((n*v).sum(-1),0,1))**4;col+=fr[...,None]*np.array([60,34,26])
# 3) 벽과 바닥
xx,yy=np.meshgrid(np.arange(w)/S,np.arange(h)/S)
hz=770
g=np.clip(1-np.hypot((xx-260)/1250,(yy-180)/1050),0,1)[...,None]
bg=np.array([204,98,74.])*(1-g)+np.array([243,158,124.])*g
fl=np.array([232,142,110.])*(1-(xx/W)[...,None]*.16)
k=1/(1+np.exp(-(yy-hz)/7.))[...,None];bg=bg*(1-k)+fl*k
by=520+395*(.925*cp)-0
sx=(xx-690)/520;sy=(yy-by-18)/62;sh=np.exp(-(np.maximum(0,np.hypot(sx-.12,sy))**2)*1.9)
bg*=1-(sh*.40)[...,None]*np.array([.75,1,1])
sh2=np.exp(-(np.hypot((xx-598)/196,(yy-by-6)/20)**4));bg*=1-(sh2*.62)[...,None]
# 벽에 비낀 그림자
ws=np.exp(-(np.hypot((xx-1010)/330,(yy-600)/330)**5));ws=gf(ws*(yy<hz+10),16);bg*=1-(ws*.13)[...,None]
m=gf(hit.astype(float),.8)[...,None]
img=bg*(1-m)+np.clip(col,0,255)*m+rg.normal(size=X.shape)[...,None]*1.4
Image.fromarray(np.clip(img,0,255).astype(np.uint8)).resize((W,H),Image.LANCZOS).save('c4bg.jpg',quality=90)
TT='/home/user/hangseokemail-spec.github.io/core/design/study/teams/P/tools'
a,b_,c_='이웃을','빚다','흙으로 얼굴 하나씩, 골목 사람들 서른 점'
f=subprocess.run(['python3',TT+'/gf.py','Gowun Batang','700',a+b_+c_],capture_output=True,text=True).stdout
b=base64.b64encode(open('c4bg.jpg','rb').read()).decode()
open('c4.html','w').write(f'''<!doctype html><html lang="ko"><meta charset="utf-8"><title>이웃을 빚다</title><style>{f}html,body{{margin:0;background:#cc624a}}.p{{position:relative;width:1366px;height:1024px;background:url(data:image/jpeg;base64,{b}) 0 0/100% 100%}}
.t{{position:absolute;right:92px;top:92px;writing-mode:vertical-rl;font:700 92px/1.12 "Gowun Batang",serif;color:#17256b;margin:0;white-space:nowrap}}.t span{{display:block;margin-top:.95em}}
.s{{position:absolute;right:92px;bottom:70px;margin:0;font:700 25px/1.6 "Gowun Batang",serif;color:#17256b;text-align:right;word-break:keep-all}}</style><div class="p"><h1 class="t">{a}<span>{b_}</span></h1><p class="s">흙으로 얼굴 하나씩,<br>골목 사람들 서른 점</p></div></html>''')
