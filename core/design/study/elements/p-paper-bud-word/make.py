import sys,os;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../teams/P/tools/p9'))
from g import *
from scipy import ndimage as nd
import math
sc,spp=float(sys.argv[1]),int(sys.argv[2]);s=S()
base=s.mat(0,b1=(9,.006),b2=(70,.0035));pap=s.mat(0,b1=(60,.004),tr=.16);edge=s.mat(0)
C=[lin(x) for x in('#fff8ea','#e8412a','#173a94','#f59ab5')]
s.plane(0,14,lin('#f6c21a'),base)
def smooth(P,n=420,k=.02):
    P=np.array(P,float);l=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];t=np.linspace(0,l[-1],n)
    q=np.c_[np.interp(t,l,P[:,0]),np.interp(t,l,P[:,1])];return np.c_[nd.gaussian_filter1d(q[:,0],n*k,mode='nearest'),nd.gaussian_filter1d(q[:,1],n*k,mode='nearest')]
def curl(p,ang,turn,r0,n=130,tw=1.6):   # 끝이 말리는 나선
    out=[];a=ang;x,y=p;L=2*math.pi*tw*r0*.62;ds=L/n
    for i in range(n):
        r=r0*(1-.78*i/n);a+=turn*ds/r;x+=math.cos(a)*ds;y+=math.sin(a)*ds;out.append((x,y))
    return np.array(out)
def strip(P,c,h,lean=0,th=.016):
    """종이 띠 하나: 앞뒤 두 낯과 위 마구리. 마구리가 있어야 두께가 보인다"""
    n=len(P);t=np.gradient(P,axis=0);t/=np.linalg.norm(t,axis=1)[:,None]+1e-9;N=np.c_[-t[:,1],t[:,0]];z=np.linspace(0,h,5)
    for sg in(1,-1):
        V=np.concatenate([np.c_[P+N*(sg*th/2+lean*q),np.full(n,q+.001)] for q in z]);s.grid(V,5,n,c,pap)
    a=P+N*(th/2+lean*h);b=P+N*(-th/2+lean*h);s.grid(np.r_[np.c_[a,np.full(n,h)],np.c_[b,np.full(n,h)]],2,n,np.minimum(c*1.08+.02,1),edge,False)
def fan(end,ang,m,L=.78,spread=23,r0=.17,seed=0):
    """묶음 끝에서 가닥마다 다른 길이로 벌어져 싹처럼 말린다. 가닥끼리 닿지 않는다"""
    r=np.random.default_rng(seed);out=[]
    for j in range(m):
        q=j-(m-1)/2;dv=-math.radians(spread)*q;l=L*(1-.16*abs(q))*r.uniform(.92,1.08);n=90;p=[];a=ang;x=y=0.
        for i in range(n):
            a=ang+dv*min(1,(i/n)*1.5);x+=math.cos(a)*l/n;y+=math.sin(a)*l/n;p.append((x,y))
        sg=1 if (q>0)==(True) and q!=0 else -1
        sg=-sg if q!=0 else (1 if seed%2 else -1)
        w=curl((x,y),a,sg*(1),r0*(1-.12*abs(q)),n=150,tw=1.75);out.append(np.r_[np.array(p),w])
    return out
def bundle(P,cols,ends=(0,0),g=.078,h=.46,k=.02,seed=0,L=.78,closed=False):
    r=np.random.default_rng(seed);B=smooth(P,k=k)
    if closed:
        l=np.array(P,float);e=np.r_[0,np.cumsum(np.hypot(*np.diff(l,axis=0).T))];u=np.linspace(0,e[-1],420,endpoint=False);B=np.c_[[nd.gaussian_filter1d(np.interp(u,e,l[:,i]),420*k,mode='wrap') for i in(0,1)]].T;B=np.r_[B,B[:2]]
    t=np.gradient(B,axis=0);t/=np.linalg.norm(t,axis=1)[:,None];N=np.c_[-t[:,1],t[:,0]];m=len(cols)
    F0=fan(None,math.atan2(-t[0,1],-t[0,0]),m,L,seed=seed) if ends[0] else None;F1=fan(None,math.atan2(t[-1,1],t[-1,0]),m,L,seed=seed+1) if ends[1] else None
    for j,c in enumerate(cols):
        Q=B+N*((j-(m-1)/2)*g+.006*np.sin(np.linspace(0,4*math.pi if closed else 9,len(B))+j*1.7))[:,None]
        if ends[1]:Q=np.r_[Q,Q[-1]+F1[m-1-j]]
        if ends[0]:Q=np.r_[(Q[0]+F0[j])[::-1],Q]
        if closed:Q[-2:]=Q[:2]
        sm=lambda v:v
        if not closed:sm=lambda v:nd.gaussian_filter1d(v,2.2,mode='nearest')
        strip(np.c_[sm(Q[:,0]),sm(Q[:,1])],C[c],h*[1,.86,.94,.80,.97][j%5],lean=r.normal(0,.025))
bundle([(-1.0,2.15),(-1.0,.98),(1.0,.98),(1.0,2.15)],(2,0,1,3,2),(1,1),k=.040,seed=1,L=.74,h=.62)
bundle([(-.79,1.70),(.79,1.70)],(1,3,0),k=.01,seed=2,h=.56)
bundle([(0,.80),(0,.085)],(1,3,0,2,1,3,0),g=.062,k=.01,seed=3,h=.50)
bundle([(-1.75,-.10),(1.75,-.10)],(1,0,2,3,1),(1,1),k=.01,seed=4,L=.68,h=.62)
q=[(0,-.55),(-1.1,-.55),(-1.1,-2.25),(1.1,-2.25),(1.1,-.55),(0,-.55)]
bundle(q,(3,2,0,1,2),k=.036,seed=5,closed=True,h=.62)
s.set(light=(-6.4,6.4,8.4),lto=(0,0,0),lr=.42,lrad=np.array([1,.93,.80])*640,top=(1.15,1.22,1.35),hor=(1.25,1.25,1.25),bot=(.3,.3,.3),eye=(0,-3.4,13),to=(0,.13,.1),fov=.318,clamp=10)
s.render('paper',sc,spp);save(tone(np.load(HERE+'paper.npy'),.66,.74,1.03),HERE+'paper.jpg',90)
