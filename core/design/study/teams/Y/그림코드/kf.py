import sys;sys.path.insert(0,'/tmp/mk')
from lib import *
import time
SC=float(sys.argv[1]);SPP=int(sys.argv[2]);OUT=sys.argv[3]
s=reset(scale=SC,spp=SPP,exp=.05);s.view_settings.look='None';s.view_settings.view_transform='Khronos PBR Neutral'
rng=np.random.default_rng(7)
TIP=np.array([(719-683)/100,0,(512-539)/100])
th=math.radians(31);ax=np.array([math.sin(th),.10,math.cos(th)]);ax/=np.linalg.norm(ax)
d0=np.array([math.cos(th),0,-math.sin(th)]);d0=nz(d0-ax*(d0@ax));l0=np.cross(ax,d0);l0*=-1 if l0[1]>0 else 1
ro=math.radians(30);D=d0*math.cos(ro)+l0*math.sin(ro);LT=l0*math.cos(ro)-d0*math.sin(ro)  # 등, 보는 쪽 옆구리
W=lambda a,d,l:TIP+np.multiply.outer(a,ax)+np.multiply.outer(d,D)+np.multiply.outer(l,LT)
tab=np.array([[1.12,.13,.12,.13],[1.25,.22,.16,.19],[1.45,.36,.27,.31],[1.8,.50,.40,.42],[2.15,.54,.47,.46],[2.5,.52,.55,.48],[2.9,.56,.67,.56],[3.5,.57,.71,.60],[4.1,.45,.58,.50],[4.6,.29,.36,.33],[4.95,.19,.20,.22],[5.15,.12,.10,.15]])
from numpy import interp
def prof(a):
    f=lambda k:np.mean([interp(a+e,tab[:,0],tab[:,k]) for e in(-.16,-.08,0,.08,.16)],0);return f(1),f(2),f(3)
def surf(a,ph,lift=0.):
    u,dn,w=prof(a);c=np.cos(ph);q=np.sin(ph);h=np.where(c>0,u,dn)
    return W(a,c*(h+lift),q*(w+lift))
def snorm(a,ph):
    e=1e-3;return nz(np.cross(surf(a,ph+e)-surf(a,ph-e),surf(a+e,ph)-surf(a-e,ph)))*1.
S1=lambda x,a,b:np.clip((x-a)/(b-a),0,1)**2*(3-2*np.clip((x-a)/(b-a),0,1))
mixv=lambda f,a,b:np.asarray(a)*(1-f)+np.asarray(b)*f
BLU=np.array([.006,.075,.26]);DEEP=np.array([.004,.045,.15]);CY=np.array([.02,.50,.78]);AZ=np.array([.012,.40,.86]);ORG=np.array([.80,.19,.022]);WHT=np.array([.90,.84,.72])
FV=[];FF=[];FC=[];FU=[];FT=[];cnt=0
def feather(b,t,n,w,ca,cb,shape='round',camber=.12,bend=0.,nl=10,nw=6,side=1,asym=0.,twist=0.,soft=0):
    """b에서 t까지 깃 하나. ca는 바탕색, cb는 끝색"""
    global cnt
    b=np.asarray(b);t=np.asarray(t);x=t-b;ln=np.linalg.norm(x);x=x/ln;n=nz(n-x*(n@x));y=np.cross(n,x)*side
    v=np.linspace(0,1,nl);u=np.linspace(-1,1,nw)
    if shape=='round':wd=np.minimum(1,.45+1.6*v)*np.sqrt(np.clip(1-np.clip((v-.55)/.45,0,1)**2.2,0,1))
    else:wd=np.minimum(1,.30+3*v)*np.clip(1-np.clip((v-.74)/.26,0,1)**2.1,0,1)**.55*(1-.10*v)
    U,Vv=np.meshgrid(u,v);wl=wd[:,None]*w*(1+asym*np.sign(U));P=b+np.multiply.outer(Vv*ln,x)+np.multiply.outer(U*wl,y)+np.multiply.outer(-camber*w*U**2+bend*ln*4*Vv*(1-Vv),n)
    FV.append(P.reshape(-1,3));o=cnt;cnt+=nl*nw
    for i in range(nl-1):
        for j in range(nw-1):FF.append((o+i*nw+j,o+i*nw+j+1,o+(i+1)*nw+j+1,o+(i+1)*nw+j))
    r=rng.random();k=S1(Vv,.50+.25*soft,.80+.14*soft)[...,None] if np.ndim(cb) else 0
    FC.append((np.asarray(ca)*(1-k)+np.asarray(cb)*k).reshape(-1,3)*(.86+.28*r))
    FU.append(np.stack([U*.5+.5,Vv],-1).reshape(-1,2));FT.append(np.full(nl*nw,ln+10*soft))
def color(a,ph):
    """몸의 자리마다 깃 색(바탕, 끝)"""
    p=abs(ph);r=rng.random()
    if a<2.62: # 머리
        cr=1.02-.10*S1(a,1.5,2.4)  # 정수리 파랑이 내려오는 선
        if p<cr:return DEEP,mixv(.15+.85*r,BLU,CY)
        # 눈앞 검은 줄, 눈 뒤 주황, 목 흰 무늬, 뺨 아래 푸른 줄, 흰 턱
        if a<1.62 and p<1.36:return np.array([.012,.012,.016]),np.array([.02,.02,.03])
        if 2.30<a<2.54 and p<1.50 and a<2.62:return WHT,WHT
        if p<1.78:return ORG*.85,ORG*1.05
        if p<2.16 and a>1.5:return DEEP,mixv(.25+.5*r,BLU,CY)
        return WHT*.95,WHT
    if p<.50:return AZ*.6,mixv(.4*r,AZ,CY*1.15)
    if p<1.12:return DEEP,BLU*1.3
    k=S1(p,2.3,3.1)*.35;return mixv(k,ORG*.8,WHT*.8),mixv(k,ORG*1.05,WHT*.9)
# 몸 깃: 꼬리 쪽부터 머리 쪽으로 기와처럼 포갠다
a=5.0;row=0
while a>1.13:
    L=float(interp(a,[1.1,1.5,2.2,2.8,3.6,5.0],[.065,.085,.11,.19,.25,.27]));w=L*float(interp(a,[1.1,2.4,3,5],[.36,.34,.33,.30]))
    u,dn,wd=prof(np.array(a));per=math.pi*(wd+(u+dn)/2);n=max(int(per/(w*.95)),8)
    for i in range(n):
        ph=((i+.5*(row%2)+rng.normal(0,.10))/n)*2*math.pi;ph=(ph+math.pi)%(2*math.pi)-math.pi
        aa=a+rng.normal(0,.12)*L;b=surf(np.array(aa),np.array(ph),-.012);nn=nz(b-W(np.array(aa),0.,0.))
        t=surf(np.array(min(aa+L,5.3)),np.array(ph+rng.normal(0,.03)),(.006+rng.random()*.010)*min(L/.2,1))
        jt=rng.normal(0,.035)*(1. if 2.0<abs(ph)*1.5 else .6);ca,cb=color(aa+rng.normal(0,.03),ph+jt);feather(b,t,nn,w*(.9+.2*rng.random()),ca,cb,camber=.10,nl=8,nw=5,soft=1)
    a-=L*.27;row+=1
print('body feathers',len(FV))
# 꽁지: 짧다
for i in range(11):
    k=(i-5)/5;b=W(4.72,.10-.05*abs(k),k*.13);t=W(5.62-.07*abs(k),.17-.05*abs(k),k*.33)+0
    feather(b,t,D+LT*.45,.085,BLU*.9,BLU*1.5,'quill',camber=.10,nl=16,nw=7)
for i in range(16): # 허리 밝은 깃
    k=rng.uniform(-1,1);b=W(4.35+.25*rng.random(),.26,k*.17);feather(b,W(5.0+.12*rng.random(),.25,k*.22),D,.085,AZ*.7,mixv(rng.random()*.6,AZ,CY),camber=.2)
# 날개
def wing(sd,near):
    if near:org=W(2.92,.18,.50);q=nz(D*.93+LT*.30);nr=nz(np.cross(ax,q));nr*=np.sign(nr@LT);rot=0.
    else:org=W(3.0,.44,-.22);q=nz(D*.93-LT*.38);nr=nz(np.cross(ax,q));nr*=np.sign(nr@LT)
    # 뒤로 접은 날개: 손목에서 꺾여 뒤로 뻗는다
    def B(p,r,h=0.):return org+ax*p+q*r+nr*(h+.10*max(p,0)*(1 if near else -.6)-.05*r)
    K=1. if near else 1.04;ang=-.04 if near else .10
    def R(p,r):c,s_=math.cos(ang),math.sin(ang);return (p*c-r*s_)*K,(p*s_+r*c)*K
    BB=lambda p,r,h=0.:B(*R(p,r),h)
    hand=lambda t:(.02+.78*t,.36+.42*t);fore=lambda t:(.30-.28*t,-.10+.46*t)
    # 첫째날개깃 10, 둘째날개깃 12. 안쪽부터 깔고 바깥 깃을 뒤에 둔다
    tips=[];n1,n2=10,12
    for i in range(n2):
        t=i/(n2-1);b=fore(t);e=(1.38+.42*t+rng.normal(0,.02),-.26+.58*t);tips.append((b,e,.120,0))
    for i in range(n1):
        t=(i+.5)/n1;b=hand(t);e=(1.88+1.22*t**.85-.10*max(t-.75,0)*4,.40+.86*t**1.15);tips.append((b,e,.112-.034*t,1))
    N=len(tips);sh=.75 if not near else 1.
    for i,(b,e,w,pr) in enumerate(tips):
        h=-.014*i
        feather(BB(*b,h),BB(*e,h-.02),nr,w,np.array([.010,.085,.30])*sh,np.array([.005,.035,.12])*sh,'quill',camber=.16,bend=.018,nl=26,nw=9,asym=.0)
        if i%1==0: # 바깥 깃판의 밝은 파랑
            pass
    # 덮깃 세 겹
    for lv,(fr,wm,up,ca,cb) in enumerate([(.50,1.05,.035,DEEP,BLU*1.25),(.34,.95,.060,DEEP,mixv(.30,BLU,CY)),(.22,.85,.075,DEEP,mixv(.35,BLU,CY))]):
        M=[22,24,26][lv]
        for i in range(M):
            t=i/(M-1);j=t*(N-1);i0=min(int(j),N-2);f=j-i0;b=np.array(tips[i0][0])*(1-f)+np.array(tips[i0+1][0])*f;e=np.array(tips[i0][1])*(1-f)+np.array(tips[i0+1][1])*f
            e=b+(e-b)*fr*(1+.05*rng.normal());w=.088*wm*(1-.25*t);feather(BB(*b,up-.004*i*.5),BB(*e,up*.5-.004*i*.5),nr,w,ca*sh,cb*sh,camber=.2,nl=9,nw=7)
    # 작은덮깃: 앞날부터 덮깃까지 면을 고르게 채운다. 몇몇만 끝이 옥빛 점이다
    pts=[(.40,-.22),(.18,.06),(-.03,.30),(.12,.50),(.45,.68),(.92,.92)];c,_=catmull([(p,r,0) for p,r in pts],60);bx,by=.94,.33
    for rw in range(13):
        k=rw/12.;m=30
        for i in range(m):
            z=(i+.5*(rw%2)+rng.normal(0,.12))/m*59;p=np.interp(z,range(60),c[:,0]);r=np.interp(z,range(60),c[:,1]);off=(1-k)*.40*(1-.55*z/60)
            l=(.15-.05*z/60)*(1.05-.35*k);h=.055+.055*math.sin(math.pi*min((1-k)*.9+.12,1))*(1-.5*z/60)-.05*(k**4)
            pp=p+bx*off;rr=r+by*off;dot=rng.random()<.42
            n_=nr+(q*.35-ax*.9)*k**2*.8
            feather(BB(pp,rr,h),BB(pp+l*bx+rng.normal(0,.008),rr+l*by+rng.normal(0,.012),h-.006+.02*(k>.9)),n_,.046*(1.1-.3*k),DEEP*sh,(CY*1.1 if dot else BLU*1.2)*sh,camber=.14,nl=8,nw=5,soft=1)
wing(1,True);wing(-1,False)
print('feathers',len(FV))
T=NT('fe');uv=T.n('UVMap').outputs[0];x=T.n('SeparateXYZ',{0:uv});U=T.math('ABSOLUTE',T.math('SUBTRACT',T.math('MULTIPLY',x.outputs[0],2.),1.));Vv=x.outputs[1];l_=T.attr('ln');so=T.math('GREATER_THAN',l_,5.);ln=T.math('SUBTRACT',l_,T.math('MULTIPLY',so,10.))
# 깃가지: 깃대에서 비스듬히 뻗는 잔줄
bp=T.math('SUBTRACT',T.math('MULTIPLY',Vv,ln),T.math('MULTIPLY',U,.055));barb=T.math('SINE',T.math('MULTIPLY',bp,760.))
gr=T.noise(1.,2,T.n('CombineXYZ',{0:T.math('MULTIPLY',bp,130.),1:T.math('MULTIPLY',U,1.2),2:T.math('MULTIPLY',ln,37.)}).outputs[0])
c=T.attr('col',True);c=T.mix(1.,c,T.mix(T.step(gr,.32,.68),(.72,.72,.72),(1.2,1.2,1.2)),'MULTIPLY');c=T.mix(T.math('MULTIPLY',T.step(barb,-.2,-1.),.10),c,(.0,.0,.0))
c=T.mix(T.math('MULTIPLY',T.step(U,.075,.03),.55),c,(.01,.01,.014))
al=T.math('SUBTRACT',1.,T.math('MULTIPLY',T.math('GREATER_THAN',T.math('ADD',U,T.math('MULTIPLY',gr,.75)),1.36),1.))
bm=T.n('Bump',{'Strength':.32,'Distance':.010,'Height':T.math('ADD',T.math('MULTIPLY',barb,.15),T.math('MULTIPLY',gr,1.5))})
ed=T.math('MAXIMUM',U,T.math('MULTIPLY_ADD',T.math('POWER',Vv,3.),1.05,0.));al2=T.step(T.math('MULTIPLY_ADD',gr,.95,ed),1.42,1.10)
al=T.math('ADD',T.math('MULTIPLY',so,al2),T.math('MULTIPLY',T.math('SUBTRACT',1.,so),al))
T.p(Base_Color=c,Roughness=.48,Specular_IOR_Level=.18,Sheen_Weight=.06,Sheen_Roughness=.4,Alpha=al,Normal=bm.outputs[0],Subsurface_Weight=0.)
mesh('fe',np.concatenate(FV),FF,T.m,uv=np.concatenate(FU),attrs=dict(col=np.concatenate(FC),ln=np.concatenate(FT)))
# 깃 밑 살
A=np.linspace(1.12,5.1,70);PH=np.linspace(-math.pi,math.pi,49)[:-1];v=np.array([surf(a_,PH,-.02) for a_ in A]).reshape(-1,3);n=48
f=[(i*n+j,(i+1)*n+j,(i+1)*n+(j+1)%n,i*n+(j+1)%n) for i in range(69) for j in range(n)]
G=NT('und');G.p(Base_Color=(.05,.03,.03),Roughness=.9);mesh('und',v,f,G.m)
# 부리: 길고 곧은 단검. 위아래 부리가 만나는 금이 있다
for up in(1,-1):
    A=np.linspace(0,1.42,60);v=[];n=22
    for a_ in A:
        t=a_/1.42;h=(.004+.175*t**.86)*(1. if up>0 else .86);w=.003+.135*t**.9
        for j in range(n):
            q=math.pi*j/(n-1);v.append(W(a_,up*(math.sin(q)**.8*h+.004)-.02*t+.018*math.sin(t*3.1),math.cos(q)*w))
    f=[(i*n+j,i*n+j+1,(i+1)*n+j+1,(i+1)*n+j) for i in range(59) for j in range(n-1)]
    bk=NT('bk');nn=bk.noise(6.,3,bk.n('Mapping',{'Vector':bk.n('TexCoord').outputs['Object'],'Scale':(5,5,1)}).outputs[0]);bk.p(Base_Color=bk.mix(nn,(.012,.012,.014),(.045,.036,.032)) if up>0 else bk.mix(nn,(.03,.018,.014),(.14,.05,.028)),Roughness=.33,Specular_IOR_Level=.5)
    mesh('bk',v,f,bk.m)
# 눈
for sg in(1,-1):
    p=surf(np.array(1.74),np.array(sg*1.20),-.045);v,f=ellipsoid(p,(.115,.115,.115));e=NT('eye');e.p(Base_Color=(.012,.006,.004),Roughness=.08,Coat_Weight=1.,Coat_Roughness=.01);mesh('eye',v,f,e.m)
    nn=nz(p-W(1.74,0.,0.));r1=nz(np.cross(nn,ax));r2=np.cross(nn,r1);v=[];f=[]
    for i in range(40):
        for j in range(8):
            a_=i*math.pi/20;b_=j*math.pi/4;rr=.107+.020*math.cos(b_);v.append(p+nn*(.040+.020*math.sin(b_))+(r1*math.cos(a_)+r2*math.sin(a_))*rr)
            f.append((i*8+j,((i+1)%40)*8+j,((i+1)%40)*8+(j+1)%8,i*8+(j+1)%8))
    g=NT('lid');g.p(Base_Color=(.02,.017,.018),Roughness=.6);mesh('lid',v,f,g.m)
world((.80,.55,.33),.55)
area((-9,-9,7),(1.5,0,2),3.5,2600,(1.,.86,.64))
area((-3,-14,-3),(1,0,2),8,500,(1.,.75,.5))
area((9,5,3),(1.5,0,2),4,800,(1.,.70,.38))
area((2,-8,12),(1.5,0,2),7,700,(.75,.85,1.))
area((.4,-1.2,-.6),(.6,0,.6),.6,16,(1.,.85,.6))
s.render.filepath=OUT;t=time.time();bpy.ops.render.render(write_still=True);print('sec',time.time()-t)
