import sys,os;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../teams/P/tools/p9'))
from g import *
from scipy import ndimage as nd
from skimage.measure import marching_cubes
def mold():
    """얼음 틀을 직접 그린다. 낱자마다 떨어져 있어야 녹아도 ㅓ와 ㄹ, ㅡ와 ㅁ이 갈린다"""
    im=Image.new('L',(456,264));d=ImageDraw.Draw(im)
    def ring(x0,y0,x1,y1,i,r):d.rounded_rectangle((x0,y0,x1,y1),r,255);d.rounded_rectangle(i,min(16,(i[3]-i[1])//2),0)
    b=lambda *q:d.rectangle(q,255)
    ring(66,34,156,114,(91,58,131,90),40);b(188,34,215,117);b(169,63,190,88)
    b(68,130,215,153);b(188,130,215,190);b(68,167,215,190);b(68,167,95,230);b(68,207,215,230)
    ring(250,34,382,104,(277,58,355,80),35);b(238,117,394,142);b(250,156,382,230);d.rectangle((278,181,354,205),0)
    return np.asarray(im)>127
sc,spp=float(sys.argv[1]),int(sys.argv[2]);s=S();rng=np.random.default_rng(5)
# 글자 틀에 물을 부어 얼린다: 두께 1.0, 모서리는 녹아 둥글다
K=60;W,H=int(7.6*K),int(4.4*K);A=mold()
D=(nd.distance_transform_edt(A)-nd.distance_transform_edt(~A))/K
D=nd.gaussian_filter(D,1.5);nzs=int(.92*K);D=D+.045
sm=lambda q,a:(lambda g:g/g.std()*a)(nd.gaussian_filter(rng.normal(size=(nzs,H,W)).astype(np.float32),q))
z=(np.arange(nzs)+.5)/K-.05;hgt=.62;R=.11
dz=np.minimum(z+.02,hgt-z)[:,None,None]
d2=D[None]-.03*(z[:,None,None]/hgt)      # 틀에서 빼려고 위가 좁다
a=R-d2;b=R-dz;f=np.where((a>0)&(b>0),R-np.hypot(np.maximum(a,0),np.maximum(b,0)),np.minimum(d2,dz))
f=f+sm(16,.022)+sm(6,.005)
V,Fc,N,_=marching_cubes(f,0,spacing=(1/K,)*3)
V=np.c_[V[:,2]-W/K/2,H/K/2-V[:,1],V[:,0]-.045];N=None;Fc=Fc[:,::-1] 
c=V[Fc].mean(1);g=np.cross(V[Fc[:,1]]-V[Fc[:,0]],V[Fc[:,2]]-V[Fc[:,0]])
if (g[:,2]*(c[:,2]-.5)).sum()<0:Fc=Fc[:,::-1]
V=V+[0,.50,.0]
ice=s.mat(2,0.0,1.31,b1=(1.6,.035),b2=(7,.006),ab=(.10,.030,.022));fl=s.mat(4,.5,b1=(14,.02));wat=s.mat(2,0,1.33)
s.add(V,Fc,(1,1,1),ice,True);s.plane(0,60,lin(sys.argv[3] if len(sys.argv)>3 else '#e8432e'),fl)
# 가운데 흰 속: 얼면서 밀려난 공기. 겉에서 멀수록 짙고 실처럼 뻗는다
k=2;ff=f[::k,::k,::k];st=nd.gaussian_filter(rng.normal(size=ff.shape),(5,.7,.7));st/=st.std();cl=nd.gaussian_filter(rng.normal(size=ff.shape),7);cl/=cl.std()
G=np.clip((ff-.07)/.17,0,1)**1.3*np.clip(.55+.6*st+.7*cl,0,None)*5
G=G[:,::-1];lo=(-W/K/2,-H/K/2+.50,-.045);hi=(W/K/2,H/K/2+.50,nzs/K-.045)
# 갇힌 방울
pt=np.argwhere(f>.09);
for i in rng.integers(0,len(pt),420):
    q=pt[i];p=np.array([q[2]/K-W/K/2,H/K/2-q[1]/K+.50,q[0]/K-.045]);r=.007+.024*rng.random()**3
    a_=np.linspace(0,np.pi,7);b_=np.linspace(0,2*np.pi,11);A_,B_=np.meshgrid(a_,b_,indexing='ij');P=np.c_[(np.sin(A_)*np.cos(B_)).ravel(),(np.sin(A_)*np.sin(B_)).ravel(),(1.8*np.cos(A_)).ravel()]*r+p;s.grid(P,7,11,(1,1,1),ice)
# 녹아 흐른 물방울: 밑동 가까이 많고 멀수록 드물다
yy,xx=np.where((D<-.14)&(D>-.75));w_=np.exp(D[yy,xx]*4.2);w_/=w_.sum();keep=[]
for i in rng.choice(len(yy),260,p=w_):
    p=np.array([xx[i]/K-W/K/2,H/K/2-yy[i]/K+.50]);r=.018+.085*rng.random()**3.2;r=min(r,-D[yy[i],xx[i]]-.10)
    if r<.015 or any(np.hypot(*(p-q))<r+t+.01 for q,t in keep):continue
    keep.append((p,r));a_=np.linspace(0,1,9);b_=np.linspace(0,2*np.pi,29);A_,B_=np.meshgrid(a_,b_,indexing='ij');e=1+.10*np.sin(B_*2+i)+.06*np.sin(B_*3+i*2);rr=np.sin(A_*np.pi/2);q=np.c_[(rr*np.cos(B_)*e*r).ravel()+p[0],(rr*np.sin(B_)*e*r).ravel()+p[1],(np.cos(A_*np.pi/2)*r*.42).ravel()+.002]
    s.grid(q.reshape(9,29,3)[:,::-1].reshape(-1,3),9,29,(1,1,1),wat);n0=9*29;m_=29;s.add(np.r_[q[-29:],[[p[0],p[1],.002]]],[(k,29,(k+1)%29) for k in range(28)],(1,1,1),wat)
s.set(sun=(-.50,.66,.56),sunc=np.array([1,.93,.82])*6.2,suna=.028,top=(.55,.62,.72),hor=(1.0,.98,.95),bot=(.3,.3,.3),box=(.5,-.35,.75),boxs=.93,boxc=(2.2,2.2,2.2),cloud=(.995,.998,1),caus=(-7,-7,14,20000000*max(sc,.4),900),clo=(-W/K/2,-H/K/2+.50,0),chi=(W/K/2,H/K/2+.50,1),cblur=2,eye=(0,-4.4,12.6),to=(0,.02,.25),fov=.275,clamp=14)
s.render('ice',sc,spp,(G,lo,hi));save(tone(np.load(HERE+"ice.npy"),.74,.72,1.05),HERE+'ice.jpg',90)
