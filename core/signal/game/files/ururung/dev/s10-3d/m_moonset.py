# 그믐달 마루의 돌: 석등, 달 선돌, 돌탑, 달문, 발판. 흰 화강암에 이끼와 이슬 자국
from sdf import *
G1,G2,G3=hexc('#e6e8f0'),hexc('#b9bed0'),hexc('#747b94');MO=hexc('#6f8f63');MD=hexc('#4a6b55');LI=hexc('#fff4c9');LB=hexc('#cfeaff')
def cres(x,y,r,o=.42):a=np.sqrt(x*x+y*y)-r;b=np.sqrt((x-r*o)**2+(y-r*.12)**2)-r*.86;return np.maximum(a,-b)
def rough(p,k,s=1):return k*(noise(p,7*s,3,3)-.5)+k*.5*(noise(p,23*s,9,2)-.5)
def stone(p,N,cv,moss=.55):
    n=noise(p,6,5,3);c=mix(G1*np.ones_like(p),G2*np.ones_like(p),ss(.35,.72,n));sp=noise(p,95,3,1);c=mix(c,G3,.55*ss(.70,.85,sp));c=mix(c,A(1,1,1),.5*ss(.76,.9,noise(p,110,8,1)))
    c=mix(c,G3,.35*ss(.55,.8,noise(p*A(6,.8,6),2.4,12,2))*(1-np.abs(N[...,1])))           # 빗물 자국
    m=ss(.50,.62,noise(p,5,41,3)+.22*N[...,1]+.10*ss(.35,.0,p[...,1])-.115);return mix(c,mix(MO*np.ones_like(p),MD*np.ones_like(p),noise(p,40,2,2)),m*moss)
def poly(p,n,r,ph=0):a=np.arctan2(p[...,0],p[...,2])+ph;k=np.pi*2/n;a=(a+k/2)%k-k/2;return np.sqrt(p[...,0]**2+p[...,2]**2)*np.cos(a)-r
# ---- 석등
def lant(p):
    y=p[...,1];R=rough(p,.018)
    d=smax(poly(p,8,.20+.05*ss(.12,.0,y)),np.abs(y-.06)-.06,.02);d=smin(d,smax(poly(p,8,.075+.03*np.exp(-((y-.32)/.04)**2)),np.abs(y-.30)-.22,.01),.03)
    d=smin(d,smax(poly(p,8,.12+.55*(y-.50)),np.abs(y-.545)-.045,.012),.02)
    bx=smax(poly(p,8,.135),np.abs(y-.685)-.11,.012);w=np.minimum(np.maximum(np.abs(p[...,0])-.052,np.abs(y-.685)-.070),np.maximum(np.abs(p[...,2])-.052,np.abs(y-.685)-.070));bx=smax(bx,-smax(w,.085-np.sqrt(p[...,0]**2+p[...,2]**2),.004),.006);d=np.minimum(d,bx)
    r=np.sqrt(p[...,0]**2+p[...,2]**2);rf=smax(poly(p,8,.285-1.02*(y-.80)-.25*np.maximum(y-.86,0)),np.abs(y-.875-.16*np.maximum(r-.2,0)*0)-.085+.0*r,.012);rf=smax(rf,-(ell(p,(0,.76,0),(.25,.05,.25))),.01);d=np.minimum(d,rf)
    d=smin(d,ell(p,(0,.985,0),(.055,.035,.055)),.02);d=smin(d,smax(sph(p,(0,1.05,0),.045),-9+y*0,.01),.02);return d+R*.6
def clant(p,N,cv):
    c=stone(p,N,cv);y=p[...,1];r=np.sqrt(p[...,0]**2+p[...,2]**2);g=(np.abs(y-.685)<.085)*ss(.128,.112,r)*(np.minimum(np.abs(p[...,0]),np.abs(p[...,2]))<.065);return mix(c,LI,g*1.)
# ---- 달 선돌
def mstone(p):
    y=p[...,1];q=p.copy();q[...,0]=q[...,0]+.05*np.sin(y*3);d=box(q,(0,.47,0),(.24-.06*0,.53,.115),.07);d=smax(d,(np.sqrt((q[...,0]/1.0)**2+(y-.62)**2)-.40)*(y>.62)-9*(y<=.62)*0-(y<=.62)*1.,.03)
    d=d+rough(p,.05);cr=cres(q[...,0],y-.66,.155);d=smax(d,-np.maximum(cr,.095-p[...,2]),.010)
    for i,(yy,w) in enumerate(((.40,.10),(.34,.07),(.28,.10))):d=smax(d,-np.maximum(np.maximum(np.abs(q[...,0])-w,np.abs(y-yy)-.010),.105-p[...,2]),.006)
    for a,b,r in((-.2,.12,.10),(.22,.02,.13),(.05,.17,.07)):d=smin(d,ell(p,(a,.04,b),(r,r*.7,r))+rough(p,.03),.02)
    return smax(d,-y-.02,.01)
def cmst(p,N,cv):
    c=stone(p,N,cv,.8);y=p[...,1];x=p[...,0]+.05*np.sin(y*3);k=ss(.006,-.006,cres(x,y-.66,.150))*(p[...,2]>.04);c=mix(c,LI,k*.95)
    for yy,w in((.40,.10),(.34,.07),(.28,.10)):c=mix(c,LB,.8*(np.abs(x)<w)*(np.abs(y-yy)<.011)*(p[...,2]>.05))
    return c
# ---- 돌탑
CA=[(.0,.09,.02,.30,.10,.26),(.03,.25,-.01,.235,.085,.21),(-.03,.385,.01,.19,.07,.17),(.02,.50,0,.145,.062,.135),(-.01,.60,.01,.105,.052,.10),(.01,.69,0,.07,.05,.065)]
def cairn(p):
    d=None
    for i,(x,y,z,a,b,c) in enumerate(CA):e=ell(p,(x,y,z),(a,b,c),rot('z',(-6,5,-4,7,-5,0)[i]))+rough(p+i,.035);d=e if d is None else smin(d,e,.012)
    for x,z,r in((.30,.16,.08),(-.30,.10,.10),(-.16,.28,.07)):d=smin(d,ell(p,(x,.05,z),(r,r*.75,r))+rough(p,.03),.01)
    return smax(d,-p[...,1]-.01,.01)
def ccair(p,N,cv):
    c=stone(p,N,cv,.7);k=np.stack([ell(p,q[:3],q[3:]) for q in CA],-1).argmin(-1);return c*np.array([.86,1.0,.90,1.04,.92,1.08],np.float32)[k][...,None]
# ---- 달문: 둥근 돌 고리, 안쪽에 달의 차고 기욺을 새김
def gate(p):
    x,y=p[...,0],p[...,1]-.56;r=np.sqrt(x*x+y*y);d=np.sqrt(np.maximum(np.abs(r-.44)-.045,0)**2+np.maximum(np.abs(p[...,2])-.055,0)**2)-.014;d=np.maximum(d,-9+r)
    th=np.arctan2(x,y);d=d+.010*np.exp(-((np.abs((th/(np.pi/6)+.5)%1-.5)*np.pi/6*.44)/.006)**2)                 # 돌 이음
    for i in range(-3,4):
        a=i*.42;cx_,cy_=np.sin(a)*.445,np.cos(a)*.445;R=np.sqrt((x-cx_)**2+(y-cy_)**2);d=smin(d,np.maximum(R-.050,np.abs(p[...,2])-.080)-.006,.008)
    for s in(1,-1):d=smin(d,box(p,(s*.33,.10,0),(.15,.12,.13),.03),.03);d=smin(d,box(p,(s*.33,.02,0),(.20,.04,.17),.02),.02)
    return smax(d+rough(p,.016),-p[...,1]-.01,.01)
def cgate(p,N,cv):
    c=stone(p,N,cv,.6);x,y=p[...,0],p[...,1]-.56;f=np.abs(p[...,2])>.075
    for i in range(-3,4):
        a=i*.42;u=x-np.sin(a)*.445;v=y-np.cos(a)*.445;R=np.sqrt(u*u+v*v);k=i/3.4;lit=(R<.040)*(u>np.sqrt(np.maximum(.04**2-v*v,0))*(k*2+1 if k<0 else 1-0)*(-1 if k>=0 else 1)*(1) if 0 else (np.sqrt((u-k*.085)**2+v*v)<.040+0*k))*1.;c=mix(c,hexc('#4a5274'),(R<.044)*f*.8);c=mix(c,LI,lit*(R<.040)*f)
    return c
# ---- 발판: 물 위에 떠오르는 둥근 돌
def pad(p):
    r=np.sqrt(p[...,0]**2+p[...,2]**2);y=p[...,1];d=smax(r-.50+.10*ss(.10,-.12,y),np.abs(y)-.10,.03)+rough(p,.020);d=smax(d,-np.maximum(np.abs(r-.41)-.012,.088-y),.006);return smax(d,-np.maximum(cres(p[...,0],-p[...,2],.24),.088-y),.006)
def cpad(p,N,cv):
    c=stone(p,N,cv,.35);r=np.sqrt(p[...,0]**2+p[...,2]**2);t=p[...,1]>.05;c=mix(c,LI,ss(.006,-.006,cres(p[...,0],-p[...,2],.236))*t);return mix(c,LB,(np.abs(r-.41)<.012)*t*.9)
P=dict(lantern=(lant,clant,.0085,(-.36,-.03,-.36),(.36,1.12,.36),1100,1),mstone=(mstone,cmst,.010,(-.42,-.06,-.22),(.42,1.12,.32),620,.9),cairn=(cairn,ccair,.009,(-.46,-.05,-.36),(.46,.80,.42),620,.75),moongate=(gate,cgate,.008,(-.58,-.05,-.22),(.58,1.12,.22),1500,1.1),pad=(pad,cpad,.010,(-.58,-.16,-.58),(.58,.16,.58),420,.9))
OPT=dict(many=('mstone','cairn'),grp={k:k for k in P},gy=.22,lum=(LI,LB),cool=(.60,.56,.44))
