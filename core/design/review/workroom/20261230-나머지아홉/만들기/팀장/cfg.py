from gen import *
def shape(v): return polish(chop(v,-.42,-.20,.09),-.0,.26,.02)
# 뒤로 나와 위로 말려 올라가는 꼬리
B_=np.array([[-.02,0,-.31],[-.15,0,-.38],[-.26,.02,-.27],[-.25,.05,-.10]]);u_=np.linspace(0,1,60)[:,None];CV=(1-u_)**3*B_[0]+3*u_*(1-u_)**2*B_[1]+3*u_**2*(1-u_)*B_[2]+u_**3*B_[3];RA=.040+.022*np.sin(np.pi*u_[:,0]**1.2)
def extra(tm):
    n=24;V=[];F=[];T=np.gradient(CV,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True)
    P=[(CV[i],T[i],RA[i]) for i in range(60)]+[(CV[-1]+T[-1]*RA[-1]*np.sin(a),T[-1],RA[-1]*np.cos(a)) for a in np.linspace(.25,1.5,7)]
    for c,t,r in P:
        a=np.cross(t,[0,1,0]);a/=np.linalg.norm(a);b=np.cross(t,a);g=np.linspace(0,2*np.pi,n,endpoint=False);V.append(c+r*(np.cos(g)[:,None]*a+np.sin(g)[:,None]*b))
    for i in range(len(P)-1):
        for j in range(n): p,q=i*n+j,i*n+(j+1)%n;F+=[[p,q,p+n],[q,q+n,p+n]]
    k=len(P)*n;V=np.vstack(V+[P[-1][0][None]+.004*T[-1]]);F+=[[k-n+j,k-n+(j+1)%n,k] for j in range(n)];m=tm.Trimesh(V,F,process=False);m.fix_normals();return m,(226,100,80)
def near(X,Y,Z): d=np.linalg.norm(np.stack([X,Y,Z],1)[:,None]-CV[None],axis=2);i=d.argmin(1);return i/59,(d[np.arange(len(X)),i]<RA[i]+.006)&((X<-.085)|(i>14))
nofront=lambda X,Y,Z:near(X,Y,Z)[1]
free=1;tris=8600;pal=9;cx=782;proj=1;fb=(.25,.7)
neck=(-2,-1.9);headx=lambda X,Y,Z:ss(-.05,.005,Z)*(~near(X,Y,Z)[1])
arm=((.20,-.068),(.42,-.135));armt=(-.06,.28);armr=.10;foret=(.30,.62);handt=(.70,.88);hipz=(-.24,-.38);earside=True
def legs(X,Y,Z,c): return (~near(X,Y,Z)[1])*ss(-.395,-.44,Z)*ss(.0,.05,np.abs(Y)),ss(-.45,-.48,Z)
ears=lambda X,Y,Z:ss(.27,.34,Z)*ss(.155,.175,np.abs(Y))
def tail(X,Y,Z):
    t,k=near(X,Y,Z);o=np.zeros((len(X),4));s=np.clip((t-.12)/.25,0,3.4)
    for i in range(4): o[:,i]=np.clip(1-np.abs(np.minimum(s,3)-i),0,1)*k*ss(.05,.18,t)
    return o
J=joints([.13,0,-.38],[.13,0,-.30],[.13,0,-.03],[.17,.2,.28],[.15,.20,-.068],[.155,.30,-.099],[.16,.37,-.12],[.17,.12,-.405],[.175,.12,-.465],[.38,0,.14],[-.06,0,-.33])
for i,q in enumerate((8,22,37,51)): J[f'tail{i}']=(J[f'tail{i}'][0],list(CV[q]))
eyes=[(640,567),(944,567)];er=(43,48);mouth=(793,644);ms=(220,180);wipe=[[(714,628),(774,634),(783,611),(803,611),(812,634),(873,628),(880,657),(842,674),(744,674),(707,657)]]
browy=496;cheek=(572,648,1014,648);cr=(48,40);cc=[.95,.34,.28];brow=(120,40,34,255)
mouths=simple(68,(112,38,36,255),(128,30,40,255),(246,130,120,255),11,30,nose=32)
F,H,D,Y_=map(np.array,([240,124,98.],[40,66,104.],[24,32,48.],[226,176,84.]))
seam=lambda xx:303-10*(np.abs(xx-790)/200)**2
def paint(V,N,c,p):
    X,Y,Z=V.T;q=(c[:,0]-c[:,2])/c.mean(1).clip(20);h=(ss(.25,.05,q)*(Z>.33)*(np.abs(Y)<.17))[:,None];g=((np.abs(Z-.383+.05*(X-.15))<.012)*h[:,0])[:,None];o=F*(1-h)+H*h;t,k=near(X,Y,Z);tip=(k*ss(.78,.9,t))[:,None];o=o*(1-tip)+np.array([252,214,190.])*tip;return o*(1-g)+Y_*g
def back(over,G,tufts,xx,yy,cv2):
    w=np.abs(xx-786);over((255,164,138),.35*G(782,560,240,130)+.3*G(782,1000,190,110));over((150,48,40),.35*G(782,810,250,26))
    L=[(782+(i-(n-1)/2)*92,y,46,38) for y,n in[(400,3),(478,4),(556,5),(634,4),(712,3),(880,3),(958,4),(1036,3)] for i in range(n)];tufts(L,(158,50,42),.42,3);tufts([(x-5,y-9,l,q) for x,y,l,q in L],(255,176,150),.30,3)
    s=seam(xx);h=np.clip((s-yy)/2.5,0,1)*(w<206)*(yy>70)*((yy<205)|(w<196));over((120,34,30),.5*np.exp(-((yy-s-10)/12)**2)*(w<190)*(yy>s));over(H,h);over(D,np.clip((yy-s+30)/2.5,0,1)*h);over(Y_,np.clip((13-np.abs(yy-s+42))/2.5,0,1)*h);over((255,226,150),.5*np.exp(-((yy-s+46)/4)**2)*h);over((92,122,166),.55*G(760,170,110,38)*h)
dark=lambda xx,yy:np.where(((yy<seam(xx))&(np.abs(xx-786)<206))[...,None],np.float32([10,18,34]),np.float32([140,36,30]))
