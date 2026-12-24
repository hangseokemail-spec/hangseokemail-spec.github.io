import sys,os;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../teams/P/tools/p9'))
from g import *
from scipy import ndimage as nd
import math
sc,spp=float(sys.argv[1]),int(sys.argv[2]);s=S();rng=np.random.default_rng(8)
K=12;W,H=100*K,75*K;A=glyph('숲','DoHyeon-Regular',74*K,W,H,(.5,.475));D=(nd.distance_transform_edt(A)-nd.distance_transform_edt(~A))/K
def dist(x,y):
    i=int((37.5-y)*K);j=int((x+50)*K);return D[i,j] if 0<=i<H and 0<=j<W else -30
snow=s.mat(0,b1=(.55,.10),b2=(4,.035));fir=s.mat(0,tr=.18);o=s.mat(0)
n=900;g=np.linspace(-90,90,n);X,Y=np.meshgrid(g,g);z=lambda q,a:nd.zoom(nd.gaussian_filter(rng.normal(size=(260,260)),q)*a,n/260,order=3)
Z=z(9,9)+z(3,.75)
# 사람과 발자국: 숲에서 걸어 나와 돌아본다
P=np.array([(52,-26),(46,-29),(40,-31.5),(33,-32),(27,-31.5),(22,-32.5)],float);u=np.linspace(0,1,200);pa=np.c_[[nd.gaussian_filter1d(np.interp(u,np.linspace(0,1,6),P[:,i]),9,mode='nearest') for i in(0,1)]].T
s.grid(np.c_[X.ravel(),Y.ravel(),Z.ravel()],n,n,lin('#eef3fa'),snow)
hz=lambda x,y:float(nd.map_coordinates(Z,[[(y+90)/180*(n-1)],[(x+90)/180*(n-1)]],order=1)[0])
def tree(seed):
    r=np.random.default_rng(seed);V=[];Fc=[];C=[]
    for k in range(17):
        u=k/16;zz=.32+2.95*u;R=1.05*(1-u)**.85+.05;m=int(17-9*u);a0=r.uniform(0,6.28)
        for i in range(m):
            a=a0+i*6.283/m+r.normal(0,.12);rr=R*r.uniform(.72,1.14);w=.135*(1-u*.5)*r.uniform(.8,1.2);dz=-.32*rr;c,q=math.cos(a),math.sin(a);p=lambda q0,e,h:(c*q0-q*e,q*q0+c*e,zz+h);i0=len(V)
            V+=[p(0,0,.12),p(rr*.5,w,dz*.45),p(rr*.82,w*.7,dz*.95),p(rr,0,dz*.9),p(rr*.82,-w*.7,dz*.95),p(rr*.5,-w,dz*.45),p(rr*.55,0,dz*.3+.05)]
            Fc+=[(i0+q1,i0+q2,i0+6) for q1,q2 in((0,1),(1,2),(2,3),(3,4),(4,5),(5,0))];C+=[1 if r.random()<.13*(1+u) else 0]*6
    i0=len(V);V+=[(-.07,-.07,-.6),(.07,-.07,-.6),(.07,.07,-.6),(-.07,.07,-.6),(0,0,3.45)];Fc+=[(i0+a,i0+(a+1)%4,i0+4) for a in range(4)];C+=[2]*4
    return np.array(V),np.array(Fc),np.array(C)
T=[tree(i) for i in range(9)];cell={};g1,g2=lin('#1b4030'),lin('#6d9145');wh=lin('#eaf1fa');bk=lin('#3a2a20');cnt=0
def ok(x,y,r):
    i,j=int(x//2),int(y//2)
    return all((p-x)**2+(q-y)**2>=r*r for a in(-1,0,1) for b in(-1,0,1) for p,q in cell.get((i+a,j+b),[]))
def put(x,y,k):
    global cnt;cell.setdefault((int(x//2),int(y//2)),[]).append((x,y));V,f,c=T[rng.integers(9)];a=rng.uniform(0,6.28);tl=rng.normal(0,.03,2)
    Q=V*[k*rng.uniform(.9,1.1),k*rng.uniform(.9,1.1),k*rng.uniform(.82,1.25)];Q=np.c_[Q[:,0]*np.cos(a)-Q[:,1]*np.sin(a)+Q[:,2]*tl[0],Q[:,0]*np.sin(a)+Q[:,1]*np.cos(a)+Q[:,2]*tl[1],Q[:,2]]+[x,y,hz(x,y)]
    h=rng.beta(1.6,3);col=np.array([g1*(1-h)+g2*h,wh,bk])[c];s.add(Q,f,col,fir);cnt+=1
for _ in range(60000):
    x,y=rng.uniform(-48,48),rng.uniform(-37,37);e=dist(x,y)
    if e>.35 and ok(x,y,1.10 if e>1.2 else .93):put(x,y,.80 if e<1.2 else rng.uniform(.85,1.15))
print('나무',cnt)
for _ in range(14):
    x,y=rng.uniform(-60,60),rng.uniform(-40,42)
    if dist(x,y)<-5 and ok(x,y,6):put(x,y,rng.uniform(.35,.6))
def ball(c,r,col,m=o):
    a=np.linspace(0,np.pi,11);b=np.linspace(0,2*np.pi,17);A_,B_=np.meshgrid(a,b,indexing='ij');s.grid(np.c_[(np.sin(A_)*np.cos(B_)).ravel()*r[0],(np.sin(A_)*np.sin(B_)).ravel()*r[1],np.cos(A_).ravel()*r[2]]+c,11,17,col,m)
for i in range(0,196,2):
    d=pa[min(i+1,199)]-pa[max(i-1,0)];d/=np.hypot(*d);q=pa[i]+np.array([-d[1],d[0]])*(.15 if i//2%2 else -.15);ball([q[0],q[1],hz(*q)-.01],(.2,.2,.05),lin('#93a7c9'))
x,y=pa[-1];zz=hz(x,y);ball([x,y,zz+.75],(.36,.36,.75),lin('#e8301c'));ball([x,y,zz+1.62],(.24,.24,.24),lin('#20222a'))
e,a=math.radians(20),math.radians(-32);s.set(sun=(-math.cos(a)*math.cos(e),-math.sin(a)*math.cos(e),math.sin(e)),sunc=np.array([1,.77,.52])*8.2,suna=.006,top=(.30,.48,.92),hor=(.50,.62,.86),bot=(.3,.3,.3),eye=(0,-46,128),to=(0,-1.2,0),fov=.345,clamp=20)
s.render('forest',sc,spp);save(tone(np.load(HERE+'forest.npy'),.62,.7,1.08),HERE+'forest.jpg',90)
