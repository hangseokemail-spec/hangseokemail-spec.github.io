import sys;sys.path.insert(0,'/tmp/mk')
from lib import *
import time
SC=float(sys.argv[1]);SPP=int(sys.argv[2]);OUT=sys.argv[3]
s=reset(scale=SC,spp=SPP,exp=0.12)
s.view_settings.look='None';s.view_settings.view_transform='Khronos PBR Neutral'
P=lambda x,y,d=0.:((x-683)/100,d,(512-y)/100)
# 팔: 화면 자리(px)와 깊이. side는 빨판이 붙은 쪽(+1이면 가는 길의 오른쪽)
arms=[
 # 오른쪽 위로 감아 '질' 아래를 짚는다
 dict(p=[(735,735,-.3),(850,800,-1.0),(985,838,-1.4),(1110,800,-1.5),(1185,700,-1.4),(1222,600,-1.2),(1275,560,-1.1),(1318,590,-1.1),(1308,635,-1.1),(1276,634,-1.15)],s=1,r=.50,tw=.45),
 dict(p=[(745,720,.5),(880,765,1.0),(1010,850,.9),(1130,915,.6),(1245,895,.3),(1300,815,.1),(1280,752,0),(1233,757,0),(1232,797,0)],s=1,r=.46,tw=.35,),
 dict(p=[(720,755,-.7),(790,860,-1.5),(880,945,-1.9),(985,972,-2.0),(1070,930,-1.9),(1080,862,-1.8),(1032,838,-1.8),(1004,872,-1.8),(1026,896,-1.85)],s=1,r=.47,tw=.5),
 dict(p=[(697,765,-.8),(735,890,-1.7),(745,990,-2.1),(715,1090,-2.2),(660,1180,-2.0)],s=1,r=.48,tw=.1,cut=.55),
 dict(p=[(668,765,-.8),(615,880,-1.6),(560,965,-1.9),(470,1000,-2.0),(395,960,-1.9),(388,890,-1.8),(434,862,-1.8),(466,893,-1.8),(446,922,-1.85)],s=-1,r=.48,tw=.5),
 dict(p=[(630,735,-.3),(515,800,-1.0),(385,830,-1.3),(270,780,-1.2),(205,670,-.8),(190,540,.5),(185,420,.9),(175,325,.7),(170,275,.1),(200,238,-.5),(243,252,-.8),(256,300,-.9),(252,342,-.9),(272,372,-.9),(300,366,-.9),(304,342,-.9)],s=-1,r=.50,tw=.45),
 dict(p=[(620,720,.5),(490,760,1.0),(360,860,.9),(230,925,.6),(110,900,.3),(60,815,.1),(85,750,0),(135,758,0),(134,800,0)],s=-1,r=.46,tw=.35),
]
C=[];parts=[];suck=[];N=260
AT=[]
for k,a in enumerate(arms):
    c,L=catmull([P(*q) for q in a['p']],N);u=np.linspace(0,1,N)
    if a.get('cut'):u=u*a['cut']
    r=a['r']*(1-u)**.95*(.96+.0*u)+.055;r*=1-.12*np.exp(-((u-.03)/.05)**2)
    r=np.where(u>.985,r*np.sqrt(np.clip((1-u)/.015,.0,1)),r) if not a.get('cut') else r
    t=nz(np.gradient(c,axis=0));f=np.array([0,-1.,0]);side=nz(np.cross(t,f))*a['s']   # 가는 길의 오른쪽
    o=nz(side*math.cos(a['tw'])+f*math.sin(a['tw']));o=nz(o-t*(o*t).sum(1,keepdims=True));b=np.cross(t,o)
    M=28;v=[];F=[]
    for i in range(N):
        for j in range(M):
            q=2*math.pi*j/M;co,si=math.cos(q),math.sin(q)
            rad=r[i]*(1-.20*max(co,0)**2) # 빨판 쪽은 납작하게
            v.append(c[i]+o[i]*co*rad+b[i]*si*r[i]*1.02)
    for i in range(N-1):
        for j in range(M):F.append((i*M+j,i*M+(j+1)%M,(i+1)*M+(j+1)%M,(i+1)*M+j))
    F.append(tuple(range(M-1,-1,-1)));F.append(tuple((N-1)*M+j for j in range(M)))
    parts.append((v,F));AT.append((c,o,r,u))
    # 빨판: 두 줄, 끝으로 갈수록 작게
    S=np.linspace(0,L,N);d=.55*1.0;q=0
    prof=[(1.10,-.35),(1.06,-.05),(.98,.16),(.82,.28),(.64,.27),(.48,.15),(.34,.0),(.18,-.09),(0.02,-.12)]
    while d<L*.975:
        g=lambda A:np.array([np.interp(d,S,A[:,z]) for z in range(3)])
        cc,oo,bb,tt=g(c),nz(g(o)),nz(g(b)),nz(g(t));rr=np.interp(d,S,r)
        sr=rr*.235+.006;ang=.40*(1 if q%2 else -1);sr*=1+.10*math.sin(q*12.9)
        nn=oo*math.cos(ang)+bb*math.sin(ang);base=cc+nn*rr*(1-.20*math.cos(ang)**2)*.975
        e1=tt;e2=np.cross(nn,e1);vv=[];ff=[];m=18
        for (pr,pz) in prof:
            for j in range(m):
                h=2*math.pi*j/m;vv.append(base+(e1*math.cos(h)+e2*math.sin(h))*pr*sr+nn*pz*sr)
        for i in range(len(prof)-1):
            for j in range(m):ff.append((i*m+j,i*m+(j+1)%m,(i+1)*m+(j+1)%m,(i+1)*m+j))
        suck.append((vv,ff));d+=sr*1.28;q+=1
# 팔 사이 물갈퀴: 가운데 이음매를 살로 잇는다
order=[1,0,2,3,4,5,6]
for a,b in zip(order[:-1],order[1:]):
    ca,cb=AT[a][0],AT[b][0];ra,rb=AT[a][2],AT[b][2];nI=60;nJ=17;v=[];F=[]
    for i in range(nI):
        for j in range(nJ):
            w=j/(nJ-1);sag=4*w*(1-w);ii=(i/(nI-1))*N*.30*(1-.55*sag);i0=int(ii);fr=ii-i0
            pa=ca[i0]*(1-fr)+ca[i0+1]*fr;pb=cb[i0]*(1-fr)+cb[i0+1]*fr
            p=pa*(1-w)+pb*w;p=p+np.array([0,.10*sag,0]);v.append(p)
    n0=len(v);th=.085
    v=[x+np.array([0,-th,0]) for x in v]+[x+np.array([0,th,0]) for x in v]
    for i in range(nI-1):
        for j in range(nJ-1):
            q=i*nJ+j;F.append((q,q+1,q+nJ+1,q+nJ));F.append((n0+q,n0+q+nJ,n0+q+nJ+1,n0+q+1))
    B=[j for j in range(nJ)]+[i*nJ+nJ-1 for i in range(1,nI)]+[(nI-1)*nJ+j for j in range(nJ-2,-1,-1)]+[i*nJ for i in range(nI-2,0,-1)]
    for x,y in zip(B,B[1:]+B[:1]):F.append((x,n0+x,n0+y,y))
    parts.append((v,F))
# 몸통(외투막): 위가 좁은 달걀꼴이라 글자 가운데 획을 비켜 간다
def egg(cx,cy,cz,rx,ry,h1,h2,tilt):
    v,f=ellipsoid((0,0,0),(1,1,1),n=64,m=48);z=v[:,2].copy()
    w=1-.20*np.clip(z,0,1)**1.5;v[:,0]*=rx*w;v[:,1]*=ry*w;v[:,2]=np.where(z>0,z*h1,z*h2)
    v[:,0]+=tilt*np.clip(v[:,2],-1,9)**2*np.sign(v[:,2]);return v+np.array([cx,cy,cz]),f
HX,HY=0.0,-.05
parts.append(egg(HX,.15,.25,1.32,1.25,1.95,1.6,.020))
parts.append(ellipsoid(P(683,672,-.05),(1.02,.95,.85)))
parts.append(ellipsoid(P(683,745,-.05),(.95,.85,.62)))
ER=.55;EY=[P(683+sx*93,646,-.78) for sx in(-1,1)]
for e,sx in zip(EY,(-1,1)):
    e=np.array(e);parts.append(ellipsoid(e+np.array([-sx*.10,.30,.02]),(.74,.70,.70)))
v,f=join(parts);o=mesh('body',v,f)
bpy.context.view_layer.objects.active=o
m=o.modifiers.new('r','REMESH');m.mode='VOXEL';m.voxel_size=.034 if SC<.9 else .026
dg=bpy.context.evaluated_depsgraph_get();me=bpy.data.meshes.new_from_object(o.evaluated_get(dg));bpy.data.objects.remove(o)
nv=len(me.vertices);V=np.zeros(nv*3,np.float32);me.vertices.foreach_get('co',V);V=V.reshape(-1,3)
E=np.zeros(len(me.edges)*2,np.int32);me.edges.foreach_get('vertices',E);E=E.reshape(-1,2);print('verts',nv)
# 이음새를 둥글게: 몸과 팔뿌리는 많이, 팔 끝은 조금
deg=np.bincount(E.ravel(),minlength=nv).astype(np.float32)[:,None]
cd=np.linalg.norm((V-np.array([0,-.3,-2.2]))/np.array([1.5,1.8,1.3]),axis=1);w=(np.clip(1.6-cd,0,1)*.62+.06)[:,None]
eyeW=np.min([np.linalg.norm(V-np.array(e),axis=1) for e in EY],axis=0);w*=np.clip((eyeW-.5)/.5,.15,1)[:,None]
for it in range(90 if SC<.9 else 150):
    A=np.stack([np.bincount(E[:,0],V[E[:,1],k],nv)+np.bincount(E[:,1],V[E[:,0],k],nv) for k in range(3)],1)/deg
    ww=w if it>8 else np.maximum(w,.45);V=V+(A-V)*ww
V=V.astype(np.float32)
# 눈구멍과 눈꺼풀
for e,sx in zip(EY,(-1,1)):
    e=np.array(e);d=V-e;l=np.linalg.norm(d,axis=1);n=d/l[:,None]
    fr=np.array([sx*.16,-.985,-.02]);fr/=np.linalg.norm(fr);up=np.array([0,0,1.]);rt=np.cross(fr,up)*-1
    a=n@up;b=n@rt*sx;ff=n@fr
    # 열린 눈의 테두리: 위는 덮고 아래는 받친다. 바깥이 조금 올라간 모양
    rr=np.sqrt((b/.80)**2+((a-(.02+.12*b))/np.where(a>.02+.12*b,.58,.60))**2)
    rr=np.where(ff>0,rr,9);rim=np.exp(-((rr-1.12)/.20)**2)
    tgt=ER*np.where(rr<1,.93,1.045+.13*rim*(1+.5*(a>0)))
    near=(l<ER*1.75);k=np.clip((ER*1.75-l)/(ER*.45),0,1)*(ff>-.2)*np.clip((2.1-rr)/.6,0,1)
    V=np.where(near[:,None],V+(e+n*tgt[:,None]-V)*k[:,None],V).astype(np.float32)
for e,sx in zip(EY,(-1,1)):
    e=np.array(e);d=V-e;l=np.linalg.norm(d,axis=1);n=d/l[:,None];fr=np.array([sx*.16,-.985,-.02]);b=n@np.array([1.,0,0])*sx;a=n[:,2];ff=n@fr
    rr=np.sqrt((b/.80)**2+((a-(.02+.12*b))/np.where(a>.02+.12*b,.58,.60))**2);q=((rr>1.0)|(ff<0))&(l<ER*1.06)
    V=np.where(q[:,None],e+n*ER*1.06,V).astype(np.float32)
wl=np.clip((.95-eyeW)/.3,0,1)[:,None]*.25
for it in range(5):
    A=np.stack([np.bincount(E[:,0],V[E[:,1],k],nv)+np.bincount(E[:,1],V[E[:,0],k],nv) for k in range(3)],1)/deg;V=(V+(A-V)*wl).astype(np.float32)
me.vertices.foreach_set('co',V.ravel());me.update()
cs=np.concatenate([a[0] for a in AT]);os_=np.concatenate([a[1] for a in AT]);rs=np.concatenate([a[2] for a in AT]);us=np.concatenate([a[3] for a in AT])
oral=np.zeros(nv,np.float32);au=np.zeros(nv,np.float32)
for i in range(0,nv,6000):
    D=V[i:i+6000,None]-cs[None];l=np.linalg.norm(D,axis=2)/rs;j=l.argmin(1);d=nz(V[i:i+6000]-cs[j])
    oral[i:i+6000]=np.clip(((d*os_[j]).sum(1)-.30)/.42,0,1)*np.clip((1.5-l.min(1))/.3,0,1)*np.clip(us[j]/.07,0,1);au[i:i+6000]=us[j]
setattr_(me,'oral',oral);setattr_(me,'au',au);setattr_(me,'eye',np.clip((.80-eyeW)/.3,0,1))
o=bpy.data.objects.new('body',me);s.collection.objects.link(o);me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
# 살갗
T=NT('skin');co=T.n('TexCoord').outputs['Object']
big=T.noise(1.1,3,co,.6);mid=T.noise(3.4,4,co,1.2);fine=T.noise(17,3,co)
vor=T.n('TexVoronoi',{'Vector':co,'Scale':17.,'Randomness':1.});cell=vor.outputs[0]
c=T.mix(T.step(big,.38,.62),(.50,.022,.016),(.86,.085,.018))
c=T.mix(T.math('MULTIPLY',T.step(mid,.54,.68),.62),c,(.93,.27,.085))
c=T.mix(T.math('MULTIPLY',T.step(cell,.30,.08),.20),c,(.98,.42,.20))
c=T.mix(T.math('MULTIPLY',T.step(fine,.56,.70),.22),c,(.30,.006,.012))
oral_=T.attr('oral');pale=T.mix(T.step(mid,.4,.7),(.95,.47,.34),(.98,.60,.44))
edge=T.math('MULTIPLY_ADD',T.math('SUBTRACT',mid,.5),.7,oral_)
c=T.mix(T.step(edge,.25,.75),c,pale)
b1=T.n('Bump',{'Strength':.55,'Distance':.05,'Height':T.math('MULTIPLY',T.math('ADD',T.step(cell,.42,.02),T.math('MULTIPLY',mid,1.2)),T.step(oral_,.7,.1,.12,1.))})
b2=T.n('Bump',{'Strength':.16,'Distance':.02,'Height':fine,'Normal':b1.outputs[0]})
T.p(Base_Color=c,Roughness=T.step(fine,.3,.7,.46,.62),Subsurface_Weight=.32,Subsurface_Radius=(1.,.28,.16),Subsurface_Scale=.16,Specular_IOR_Level=.34,Coat_Weight=.07,Coat_Roughness=.38,Normal=b2.outputs[0])
me.materials.append(T.m)
T2=NT('suck');T2.p(Base_Color=(.98,.66,.50),Roughness=.5,Subsurface_Weight=.5,Subsurface_Radius=(1.,.35,.22),Subsurface_Scale=.10,Specular_IOR_Level=.3)
sv,sf=join(suck);mesh('suck',sv,sf,T2.m);print('suckers',len(suck))
# 눈: 노란 홍채에 가로로 누운 눈동자
for e,sx in zip(EY,(-1,1)):
    v,f=ellipsoid((0,0,0),(ER,ER,ER),n=96,m=64);e_=NT('eye');oc=e_.n('SeparateXYZ',{0:e_.n('TexCoord').outputs['Object']})
    look=(sx*-.02,.015);X=e_.math('SUBTRACT',e_.math('DIVIDE',oc.outputs[0],ER),look[0]+sx*.10);Z=e_.math('SUBTRACT',e_.math('DIVIDE',oc.outputs[2],ER),look[1])
    r=e_.math('SQRT',e_.math('ADD',e_.math('MULTIPLY',X,X),e_.math('MULTIPLY',Z,Z)));an=e_.math('ARCTAN2',Z,X)
    cv=e_.n('CombineXYZ',{0:e_.math('MULTIPLY',an,7.),1:e_.math('MULTIPLY',r,2.2)}).outputs[0];st=e_.noise(3.,3,cv)
    c=e_.mix(e_.step(r,.18,.66),(1.,.50,.015),(.80,.14,.004));c=e_.mix(e_.math('MULTIPLY',e_.step(st,.42,.66),.6),c,(1.,.72,.10))
    c=e_.mix(e_.step(r,.62,.72),c,(.03,.008,.008));c=e_.mix(e_.step(r,.78,.90),c,(.75,.62,.52))
    px=e_.math('MAXIMUM',e_.math('SUBTRACT',e_.math('ABSOLUTE',X),.24),0.);zz=e_.math('ADD',Z,e_.math('MULTIPLY',e_.math('MULTIPLY',X,X),-.35))
    pu=e_.math('SQRT',e_.math('ADD',e_.math('MULTIPLY',px,px),e_.math('MULTIPLY',zz,zz)))
    c=e_.mix(e_.step(pu,.205,.175),c,(.002,.002,.004))
    e_.p(Base_Color=c,Roughness=.35,Coat_Weight=1.,Coat_Roughness=.03,Specular_IOR_Level=.4)
    q=mesh('eye',v*.985,f,e_.m);q.location=e
world((.05,.13,.28),.7)
area((-7,-11,11),(0,0,-1),5,3300,(1.,.91,.76))
area((8,-14,2),(0,0,-2),9,1000,(1.,.72,.55)).visible_glossy=False
k=area((-5,-16,9),(0,0,-1.3),1.7,1500,(1,1,1));k.visible_diffuse=False
area((-10,6,1),(0,0,-1),5,1500,(.12,.50,1.))
area((10,6,4),(0,0,-1),5,1900,(.12,.55,1.))
area((0,7,12),(0,0,0),6,900,(.25,.75,1.))
s.render.filepath=OUT;t=time.time();bpy.ops.render.render(write_still=True);print('sec',time.time()-t)
