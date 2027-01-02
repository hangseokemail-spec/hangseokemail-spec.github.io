from gen import *
def shape(v): return polish(chop(v,-.45,-.25,.085),-.0,.24,.0)
# 헤드셋 띠: 그림의 띠를 따라가되 뒤로 조금 넓혀 뒤에서도 보이게
BP=np.array([[.200,-.262,.278],[.215,-.246,.316],[.225,-.224,.348],[.228,-.197,.382],[.236,-.161,.410],[.244,-.116,.430],[.250,-.073,.440],[.250,0,.448],[.248,.047,.447],[.246,.089,.440],[.240,.133,.427],[.232,.168,.408],[.228,.203,.378],[.222,.231,.347],[.212,.260,.308],[.208,.278,.270]])
BP[:,0]-=.006;BP[:,2]+=.004
CV=np.stack([np.interp(np.linspace(0,15,60),np.arange(16),np.convolve(np.r_[BP[0,i],BP[:,i],BP[-1,i]],[.25,.5,.25],'valid')) for i in range(3)],1)
AX,RR=.046,.021   # 앞뒤 반너비, 두께
def extra(tm):
    n=20;V=[];F=[];T=np.gradient(CV,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True)
    P=[(CV[0]-T[0]*AX*.5*np.sin(a),T[0],np.cos(a)) for a in np.linspace(1.4,.2,5)]+[(CV[i],T[i],1.) for i in range(60)]+[(CV[-1]+T[-1]*AX*.5*np.sin(a),T[-1],np.cos(a)) for a in np.linspace(.2,1.4,5)]
    for c,t,r in P: b=np.cross(t,[1,0,0]);b/=np.linalg.norm(b);g=np.linspace(0,2*np.pi,n,endpoint=False);V.append(c+r*(AX*np.cos(g)[:,None]*np.array([1,0,0])+RR*np.sin(g)[:,None]*b))
    for i in range(len(P)-1):
        for j in range(n): p,q=i*n+j,i*n+(j+1)%n;F+=[[p,q,p+n],[q,q+n,p+n]]
    m=tm.Trimesh(np.vstack(V),F,process=False);m.fix_normals();b=tm.creation.icosphere(subdivisions=4,radius=.056);b.apply_translation([-.225,0,-.325]);return tm.util.concatenate([m,b]),(62,62,68)
ball=lambda X,Y,Z:np.abs(np.sqrt((X+.225)**2+Y**2+(Z+.325)**2)-.0555)<.005
def near(X,Y,Z): d=np.stack([X,Y,Z],1)[:,None]-CV[None];q=np.hypot(d[...,0]/(AX+.002),np.hypot(d[...,1],d[...,2])/(RR+.002));return q.min(1)<1.14
def nofront(X,Y,Z): return near(X,Y,Z)|ball(X,Y,Z)
tris=8600;pal=10;cx=748;proj=1;fb=(.25,.7)
neck=(-2,-1.9);headx=lambda X,Y,Z:ss(-.045,.005,Z)
arm=((.25,-.05),(.47,-.13));armt=(-.04,.26);armr=.10;foret=(.30,.62);handt=(.68,.86);hipz=(-.24,-.38);earside=True
def legs(X,Y,Z,c): return ss(-.435,-.458,Z)*ss(.05,.085,np.abs(Y))*ss(-.02,.02,X),ss(-.455,-.475,Z)
ears=lambda X,Y,Z:ss(.33,.40,Z)*ss(.225,.25,np.abs(Y))*(~near(X,Y,Z))
def tail(X,Y,Z): o=np.zeros((len(X),4));o[:,0]=.7*ball(X,Y,Z);return o
J=joints([.09,0,-.38],[.09,0,-.29],[.10,0,-.03],[.15,.24,.33],[.12,.25,-.05],[.13,.355,-.088],[.135,.43,-.115],[.15,.17,-.42],[.155,.17,-.465],[.42,0,.14],[-.2,0,-.325])
eyes=[(578,498),(936,497)];er=(51,57);mouth=(757,620);ms=(270,220);wipe=[[(646,596),(678,596),(712,630),(746,610),(748,586),(766,586),(768,610),(802,630),(836,596),(868,596),(864,630),(826,658),(688,658),(650,630)]]
avoid=[[(712,528),(804,528),(804,584),(712,584)]]
browy=404;cheek=(456,608,1056,608);cr=(66,42);cc=[.98,.60,.58];brow=(44,104,80,255)
mouths=simple(96,(142,84,72,255),(150,52,56,255),(246,144,136,255),11,36,nose=34)
F,K,P_,B=map(np.array,([158,212,185.],[64,64,70.],[236,166,152.],[238,224,196.]))
def paint(V,N,c,p):
    X,Y,Z=V.T;m=c.mean(1).clip(20);ch=(c.max(1)-c.min(1))/m;pk=(c[:,0]-c[:,1])/m;o=np.tile(F,(len(V),1))
    b=ss(.02,.12,pk)*ss(.12,.25,X)*(Z>-.03)*(Z<.22)*(ss(.30,.2,pk));o=o*(1-b[:,None])+B*b[:,None]
    r=np.maximum.reduce([ss(-.447,-.452,Z)*(np.abs(Y)>.06)*(X>.0),ss(.425,.437,np.abs(Y)+.12*(-.11-Z))*(Z<-.03),ss(.12,.2,pk)*(Z>.33)*(X>.16)])[:,None];o=o*(1-r)+P_*r
    k=np.maximum(near(X,Y,Z),((c.mean(1)<130)&(ch<.25)&(Z>.03)&(Y>.255)&(X>.14)))[:,None];return np.where(k,K,o)
def pj(v): s,k,ox,oy,a=np.load('fit.npy');t=s/(1-k*v[:,0]);return np.stack([ox+v[:,1]*t*a,oy-v[:,2]*t],1)
def back(over,G,tufts,xx,yy,cv2):
    over((202,236,218),.4*G(748,470,230,130)+.3*G(748,1000,220,110));over((62,136,104),.4*G(748,800,290,20))
    q=np.zeros((1600,1600),np.float32);P=[tuple(int(8*u) for u in z) for z in pj(CV-[.02,0,0])]
    for a,b in zip(P,P[1:]): cv2.line(q,a,b,1.,62,cv2.LINE_AA,3)
    over((50,120,92),.5*cv2.GaussianBlur(np.roll(q,12,0),(0,0),9));over(K,cv2.GaussianBlur(q,(0,0),1.2))
    cup=np.hypot((xx-1185)/75,(yy-505)/150);over(K,np.clip((1.05-cup)*20,0,1)*(xx>1135+.10*(yy-505)))
    r=np.hypot(xx-748,yy-1158);on=np.clip((66-r)/2.5,0,1);over((60,134,102),.45*np.exp(-((r-76)/12)**2)*(yy>1145));over(np.stack([k+26*np.clip(1-np.hypot((xx-730)/60,(yy-1135)/50),0,1) for k in F],-1),on)
BX=pj(CV)
def dark(xx,yy): d=np.min([np.hypot(xx-x,yy-y) for x,y in BX[::2]],0);return np.where((d<48)[...,None],np.float32([30,30,36]),np.float32([44,116,88]))
