import sys;sys.path.insert(0,'/tmp/mk')
from lib import *
import time
SC=float(sys.argv[1]);SPP=int(sys.argv[2]);OUT=sys.argv[3]
s=reset(scale=SC,spp=SPP,exp=.1);s.view_settings.look='None';s.view_settings.view_transform='Khronos PBR Neutral'
rng=np.random.default_rng(3);interp=np.interp
P=lambda x,y,d=0.:((x-683)/100,d,(512-y)/100)
# 등뼈: 입은 위, 꼬리는 아래. 헤엄치듯 S자로 휜다
c,L=catmull([P(716,551),P(688,612,-.02),P(655,690,-.05),P(624,766,0),P(590,838,.10),P(540,898,.16),P(480,936,.10)],400)
S=np.linspace(0,L,400);print('len',L)
def fr(a):
    a=np.asarray(a,float);p=np.stack([interp(a,S,c[:,k]) for k in range(3)],-1);g=np.gradient(c,S,axis=0);t=nz(np.stack([interp(a,S,g[:,k]) for k in range(3)],-1))
    l=np.array([0,-1.,0]);l=nz(l-t*(t@l)[...,None]);d=np.cross(l,t);return p,t,d,l   # d: 등 쪽
p,t,d,l=fr(1.);print('등',d)
k=L/4.95
tab=np.array([[0,.0,.0,.0],[.012,.055,.05,.04],[.05,.125,.11,.09],[.14,.19,.17,.14],[.3,.26,.26,.20],[.6,.37,.38,.27],[1.0,.45,.50,.31],[1.5,.51,.59,.34],[2.0,.49,.57,.32],[2.6,.38,.42,.25],[3.2,.25,.26,.16],[3.7,.17,.17,.10],[3.98,.165,.165,.07],[4.12,.14,.14,.05],[4.26,.05,.05,.02]])*np.array([k,.90,.90,.95])
def prof(a):return [np.mean([interp(np.abs(a+e),tab[:,0],tab[:,j]) for e in np.array([-1,-.5,0,.5,1])*np.minimum(.05,.004+.3*np.max(np.abs(a)))],0) for j in(1,2,3)]
def surf(a,ph,lift=0.):
    p,t,d,l=fr(a);u,dn,w=prof(np.asarray(a,float));co=np.cos(ph);si=np.sin(ph);h=np.where(co>0,u,dn)
    return p+d*((np.sign(co)*np.abs(co)**1.0)*(h+lift))[...,None]+l*(np.sign(si)*np.abs(si)**.92*(w+lift))[...,None]
# 비늘 그림(높이와 색). u=머리에서 꼬리, v=등0 배1
TW,TH=2400,1000;v_,u_=np.meshgrid((np.arange(TH)+.5)/TH,(np.arange(TW)+.5)/TW,indexing='ij')
A=u_*4.2*k;X=A/k;ph=v_*math.pi
sst=lambda x,a,b:(lambda q:q*q*(3-2*q))(np.clip((x-a)/(b-a),0,1))
nx,ny=46*2,17;hgt=np.zeros_like(A);best=np.full_like(A,-1.)
gx=X/4.2*nx;gy=v_*ny;ids=np.zeros_like(A)
for o in(0,1,2): # 뒤쪽 비늘 위에 앞쪽 비늘이 포개진다
    q=gy;ix=np.floor(gx)-o
    for oy in(-1,0,1):
        iy=np.floor(gy)+oy;cx=ix+.0;cy=iy+.5+.5*(np.mod(ix,2));rr=np.sqrt(((gx-cx)/2.05)**2+((gy-cy)/.66)**2);ins=(rr<1)&(gx>=cx)
        hh=.35+.65*(1-(rr))*0+ .5*((gx-cx)/2.05)+.0;edge=sst(rr,1.,.86);z=(3-o)*.0+hh*edge
        hgt=np.where(ins,z,hgt);r_=np.modf(np.abs(np.sin(ix*12.9898+cy*78.233)*43758.5453))[0];ids=np.where(ins,r_,ids);best=np.where(ins,edge,best)
op=.86-.10*np.cos((v_-.55)*5) ;body=sst(X,op-.02,op+.03)
gill=np.exp(-((X-op)/.018)**2)*sst(v_,.22,.32)*sst(v_,.98,.9)
hgt=hgt*body-gill*1.6
def n1(x,y,sd):
    r=np.random.default_rng(sd).random((64,64));xi=np.floor(x).astype(int);yi=np.floor(y).astype(int);fx=x-xi;fy=y-yi;fx=fx*fx*(3-2*fx);fy=fy*fy*(3-2*fy)
    g=lambda a,b:r[(yi+b)%64,(xi+a)%64];return (g(0,0)*(1-fx)+g(1,0)*fx)*(1-fy)+(g(0,1)*(1-fx)+g(1,1)*fx)*fy
nn=n1(X*4,v_*6,1)*.6+n1(X*11,v_*14,2)*.4
M=lambda f,a,b:np.asarray(a)*(1-f[...,None])+np.asarray(b)*f[...,None]
back=M(nn,(.030,.060,.035),(.10,.15,.07));side=np.array([.50,.56,.50]);bel=np.array([.93,.90,.82])
w=v_+.05*(nn-.5);col=M(sst(w,.26,.47),back,side);col=M(sst(w,.62,.82),col,bel)
# 혼인색: 청록 가로띠와 분홍 배
bar=sst(np.sin(X*6.6+.4+1.2*(v_-.5)+2.2*(nn-.5)),.0,.75)*sst(X,.95,1.25)*sst(X,3.75,3.3)*sst(v_,.22,.34)*sst(v_,.80,.62)
col=M(bar*.72,col,np.array([.02,.33,.40]))
pk=sst(-np.sin(X*6.6+.4+1.2*(v_-.5)),.0,.6)*sst(X,.95,1.3)*sst(X,3.6,3.)*sst(v_,.40,.55)*sst(v_,.92,.74);col=M(pk*.72,col,np.array([.93,.33,.16]))
ck=sst(X,.92,.60)*sst(v_,.52,.70);col=M(ck*.62,col,np.array([.72,.16,.08]))
hd=sst(X,.9,.6)*sst(v_,.42,.25);col=M(hd*.6,col,np.array([.05,.08,.055]))
col=col*(1-.45*body*(1-best)*sst(best,-.5,0))[...,None]*(.86+.26*ids*body+.14*(1-body))[...,None];col*= (1-.55*np.clip(gill,0,1))[...,None]
mo=np.exp(-((v_-(.47+.55*X))/.018)**2)*sst(X,.27,.22);col*=(1-.85*mo)[...,None];hgt=hgt-mo*1.2
mo=np.exp(-((v_-(.47+.55*X))/.018)**2)*sst(X,.27,.22);col*=(1-.85*mo)[...,None];hgt=hgt-mo*1.2
ll=np.exp(-((v_-.60-.05*np.sin(X*.8))/.008)**2)*(np.mod(gx,1)<.5)*body;col*=(1-.5*ll)[...,None]
def img(n,a):
    im=bpy.data.images.new(n,a.shape[1],a.shape[0],float_buffer=True);im.colorspace_settings.name='Linear Rec.709'
    if a.ndim==2:a=np.stack([a]*3,-1)
    im.pixels.foreach_set(np.concatenate([a,np.ones(a.shape[:2]+(1,))],-1).astype(np.float32).ravel());return im
nA,nP=260,64;Au=np.linspace(0,1,nA)**1.25*4.24*k;Ph=np.linspace(-math.pi,math.pi,nP+1)
V=np.concatenate([surf(np.full(nP+1,a),Ph)[None] for a in Au]).reshape(-1,3);UV=np.stack([np.repeat(Au/(4.2*k),nP+1),np.tile(np.abs(Ph)/math.pi,nA)],1)
F=[(i*(nP+1)+j,i*(nP+1)+j+1,(i+1)*(nP+1)+j+1,(i+1)*(nP+1)+j) for i in range(nA-1) for j in range(nP)]
T=NT('fi');uv=T.n('UVMap').outputs[0];ci=T.n('TexImage',{0:uv});ci.image=img('c',col);hi=T.n('TexImage',{0:uv});hi.image=img('h',hgt)
# 물결이 모아 주는 빛
g=T.n('NewGeometry');sp=T.n('SeparateXYZ',{0:g.outputs['Position']});cv=T.n('CombineXYZ',{0:T.math('ADD',sp.outputs[0],T.math('MULTIPLY',sp.outputs[2],-.35)),1:sp.outputs[1],2:T.math('MULTIPLY',sp.outputs[2],.35)}).outputs[0]
wz=T.noise(1.9,2,cv,1.1);cau=T.math('POWER',T.math('SUBTRACT',1.,T.math('ABSOLUTE',T.math('MULTIPLY',T.math('SUBTRACT',wz,.5),9.)),0.,True),2.)
upn=T.step(T.n('SeparateXYZ',{0:g.outputs['Normal']}).outputs[2],-.3,.6)
b=T.n('Bump',{'Strength':.45,'Distance':.02,'Height':hi.outputs[0]})
T.p(Base_Color=ci.outputs[0],Metallic=.38,Roughness=.30,Specular_IOR_Level=.5,Coat_Weight=.35,Coat_Roughness=.12,Normal=b.outputs[0],Emission_Color=T.mix(1.,ci.outputs[0],(.55,1.,.85),'MULTIPLY'),Emission_Strength=T.math('MULTIPLY',T.math('MULTIPLY',cau,upn),.40))
mesh('fish',V,F,T.m,uv=UV)
# 지느러미: 살(뼈대)과 얇은 막
def fin(bs,ts,n,nrm,tint,wave=.03,curve=0.,nt=30,op=.45,fork=1.4,sd=0,sweep=None):
    bs=np.asarray(bs);ts=np.asarray(ts);J=n*6+1;w=np.linspace(0,1,J);ib=np.linspace(0,1,len(bs));B=np.stack([interp(w,ib,bs[:,z]) for z in range(3)],1);cc,_=catmull(ts,J);v=[];uv=[]
    for i in range(nt):
        q=i/(nt-1);pp=B+(cc-B)*q
        off=curve*math.sin(q*math.pi*.5)*q;wv=wave*q*np.sin(w*math.pi*2.3+q*3.+sd)
        pp=pp+np.multiply.outer(wv,nrm)+(0 if sweep is None else np.outer(np.ones(J)*q*(1-q),sweep));v.append(pp);uv.append(np.stack([w,np.full(J,q)],1))
    f=[(i*J+j,i*J+j+1,(i+1)*J+j+1,(i+1)*J+j) for i in range(nt-1) for j in range(J-1)]
    m=NT('fin');x=m.n('SeparateXYZ',{0:m.n('UVMap').outputs[0]});q=x.outputs[1];wn=m.noise(5.,2,m.n('CombineXYZ',{0:m.math('MULTIPLY',x.outputs[0],3.),1:m.math('MULTIPLY',q,1.6),2:sd}).outputs[0])
    a=m.math('MULTIPLY',x.outputs[0],float(n));r=m.math('ABSOLUTE',m.math('SUBTRACT',m.math('FRACT',a),.5));ray=m.step(r,.20,.06)
    a2=m.math('MULTIPLY',x.outputs[0],float(n*2));r2=m.math('ABSOLUTE',m.math('SUBTRACT',m.math('FRACT',a2),.5));ray2=m.step(r2,.26,.08);ray=m.mix(m.step(q,.45,.70),ray,ray2) # 끝에서 둘로 갈라진다
    rv=m.math('MULTIPLY',ray,1.);al=m.math('MULTIPLY_ADD',rv,.95-op,m.math('MULTIPLY',m.step(wn,.25,.75,.7,1.2),op),True)
    al=m.math('MULTIPLY',al,m.step(m.math('ADD',q,m.math('MULTIPLY',m.math('SUBTRACT',wn,.5),.10)),1.01,.955));al=m.math('MULTIPLY',al,m.step(q,.3,1.,1.,.80))
    col=m.mix(rv,tint,tuple(min(1,z*1.5+.12) for z in tint));col=m.mix(m.step(q,.55,1.),col,tuple(z*.75 for z in tint))
    seg=m.math('SINE',m.math('MULTIPLY',q,95.));bb=m.n('Bump',{'Strength':.5,'Distance':.02,'Height':m.math('MULTIPLY_ADD',seg,m.math('MULTIPLY',rv,.12),rv)})
    m.p(Base_Color=col,Roughness=.4,Alpha=al,Normal=bb.outputs[0],Transmission_Weight=0.,Specular_IOR_Level=.4,Emission_Color=col,Emission_Strength=.16)
    mesh('fin',np.array(v).reshape(-1,3),f,m.m,uv=np.array(uv).reshape(-1,2))
def bp(a,side,inset=.03):
    p,t,d,l=fr(a*k);u,dn,w=prof(np.array(a*k));return p+d*(u-inset if side>0 else -(dn-inset)),t,d,l
def edge(pts,side,base=0):
    o=[]
    for a,h in pts:p,t,d,l=bp(a,side);o.append(p+d*side*h)
    return o
OL=(.42,.50,.30);OR=(1.,.24,.05)
lat=np.array([0,-1.,0])
fin(edge([(1.75,0),(1.95,0),(2.2,0),(2.42,0)],1),edge([(2.10,.60),(2.34,.56),(2.60,.36),(2.80,.13)],1),8,lat,OL,.05,sd=1)
fin(edge([(2.42,0),(2.65,0),(2.95,0),(3.15,0)],-1),edge([(2.80,.62),(3.15,.66),(3.46,.44),(3.58,.12)],-1),10,lat,OR,.06,sd=2)
fin(edge([(1.80,0),(1.86,0),(1.95,0)],-1),edge([(2.12,.34),(2.30,.27),(2.34,.08)],-1),7,lat,OR,.04,sd=3)
# 꼬리: 두 갈래로 깊게 갈라진다
p,t,d,l=fr(3.98*k);fl=lambda a,b,c_=0:p+t*a+d*b+l*c_
fin([p+d*.155,p+d*.08,p+t*.10],[fl(1.24,.66,.12),fl(1.10,.44,.08),fl(.86,.20,.02),fl(.62,.0,-.02)],13,lat,OL,.05,sd=4,sweep=d*.12,op=.55)
fin([p+t*.10,p-d*.08,p-d*.155],[fl(.62,.0,-.02),fl(.90,-.20,.03),fl(1.16,-.44,.10),fl(1.32,-.64,.16)],13,lat,OL,.05,sd=5,sweep=-d*.12,op=.55)
# 가슴지느러미: 옆으로 펴서 물을 짚는다
q0=surf(np.array(.98*k),np.array(1.95),.0);q1=surf(np.array(1.05*k),np.array(2.15),.0);p,t,d,l=fr(1.*k)
fin([q0,(q0+q1)/2,q1],[q0+t*.62-d*.12+l*.22,q0+t*.58-d*.32+l*.26,q0+t*.40-d*.42+l*.24,q0+t*.18-d*.34+l*.16],10,l,(.80,.52,.28),.03,op=.32,sd=6)
# 눈
for sg in(1,):
    e=surf(np.array(.40*k),np.array(1.32),-.035);v,f=ellipsoid((0,0,0),(.118,.075,.118));q=NT('eye');o=q.n('SeparateXYZ',{0:q.n('TexCoord').outputs['Object']});r=q.math('SQRT',q.math('ADD',q.math('MULTIPLY',o.outputs[0],o.outputs[0]),q.math('MULTIPLY',o.outputs[2],o.outputs[2])))
    cc=q.mix(q.step(r,.050,.057),(.002,.003,.004),(.95,.62,.14));cc=q.mix(q.step(r,.066,.100),cc,(.70,.74,.66));cc=q.mix(q.step(r,.104,.114),cc,(.03,.05,.04))
    q.p(Base_Color=cc,Roughness=.2,Metallic=.2,Coat_Weight=1.,Coat_Roughness=.02);ob=mesh('eye',v,f,q.m);ob.location=e
world((.05,.34,.36),.9)
area((-3,-5,9),(-.5,0,-2),5,950,(.95,1.,.88))
area((-7,-9,2),(-.5,0,-2),6,480,(.70,1.,.90))
area((6,-2,-3),(-.5,0,-2.5),5,260,(.15,.70,.85))
area((.5,-1.0,.6),(.1,0,-.8),.5,22,(1.,.86,.60))
s.render.filepath=OUT;t=time.time();bpy.ops.render.render(write_still=True);print('sec',time.time()-t)
