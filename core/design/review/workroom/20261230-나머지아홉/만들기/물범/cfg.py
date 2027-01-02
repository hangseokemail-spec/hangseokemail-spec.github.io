from gen import *
def shape(v): return polish(polish(chop(v,-.41,-.20,.10),.21,.42,.02),-.23,.03,-.02)
# 물범 꼬리: 등 아래에서 뒤로 가늘어지다가 두 갈래 지느러미로 갈라짐
def tube(tm,C,ra,rb,up):   # 가운데 줄 C, 너비 ra, 두께 rb
    n=20;T=np.gradient(C,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True);V=[];F=[]
    for c,t,a,b in zip(C,T,ra,rb): s=np.cross(up,t);s/=np.linalg.norm(s);u=np.cross(t,s);g=np.linspace(0,2*np.pi,n,endpoint=False);V.append(c+a*np.cos(g)[:,None]*s+b*np.sin(g)[:,None]*u)
    k=len(C)
    for i in range(k-1):
        for j in range(n): p,q=i*n+j,i*n+(j+1)%n;F+=[[p,q,p+n],[q,q+n,p+n]]
    V=np.vstack(V+[C[:1],C[-1:]]);F+=[[(j+1)%n,j,k*n] for j in range(n)]+[[(k-1)*n+j,(k-1)*n+(j+1)%n,k*n+1] for j in range(n)];m=tm.Trimesh(V,F,process=False);m.fix_normals();return m
bz=lambda P,u:(1-u)**3*np.array(P[0])+3*u*(1-u)**2*np.array(P[1])+3*u**2*(1-u)*np.array(P[2])+u**3*np.array(P[3])
U=np.linspace(0,1,34)[:,None];u_=U[:,0]
ST=bz([[-.06,0,-.31],[-.19,0,-.355],[-.25,0,-.36],[-.33,0,-.325]],U)
fin=lambda s:bz([[-.27,s*.014,-.35],[-.34,s*.045,-.335],[-.395,s*.115,-.275],[-.40,s*.165,-.185]],U)
def extra(tm):
    a=tube(tm,ST,.135*(1-u_)**1.3+.040,.105*(1-u_)**1.3+.030,[0,0,1.]);w=.020+.060*np.sin(np.pi*np.clip(u_*.93+.04,0,1)**1.15)
    L=[tube(tm,fin(s),w,.022*np.sqrt((1-u_**4).clip(.02)),[-.75,0,.66]) for s in(-1,1)];return tm.util.concatenate([a]+L),(243,162,133)
def near(X,Y,Z): return (X<-.17-.3*np.abs(Z+.33).clip(0,.2))&(Z<-.18)&(Z>-.47)
nofront=near
noback=lambda X,Y,Z:near(X,Y,Z)&(X<-.225)
flat=lambda v:(v[:,2]>.24)&(v[:,0]>-.02)&(v[:,0]<.27)&(np.abs(v[:,1])>.09)   # 머리 옆의 잔 자국
free=1;tris=10000;pal=10;cx=818;proj=1;fb=(.25,.7)
neck=(-2,-1.9);headx=lambda X,Y,Z:ss(-.015,.03,Z-.20+.42*(X+.17).clip(0))
arm=((.25,-.045),(.51,-.14));armt=(-.04,.26);armr=.10;foret=(.30,.62);handt=(.70,.88);hipz=(-.24,-.38);earside=False
def legs(X,Y,Z,c): return ss(-.375,-.415,Z)*ss(.0,.05,np.abs(Y))*ss(-.09,-.05,X),ss(-.435,-.465,Z)
ears=lambda X,Y,Z:0*Z
def tail(X,Y,Z):
    t=np.clip((-.13-X)/.09,0,3.4);k=ss(.0,1.,t)*(Z<-.18);o=np.zeros((len(X),4))
    for i in range(4): o[:,i]=np.clip(1-np.abs(np.minimum(t,3)-i),0,1)*k
    return o
J=joints([.09,0,-.36],[.09,0,-.28],[.10,0,.02],[.1,.2,.35],[.12,.25,-.045],[.13,.375,-.09],[.13,.46,-.122],[.12,.135,-.385],[.13,.135,-.455],[.42,0,.15],[-.12,0,-.33])
for i,x in enumerate((-.12,-.21,-.30,-.38)): J[f'tail{i}']=(J[f'tail{i}'][0],[x,0,(-.33,-.352,-.338,-.30)[i]])
eyes=[(645,484),(984,484)];er=(52,56);mouth=(813,606);ms=(290,220);wipe=[[(696,576),(728,576),(764,608),(800,594),(804,566),(822,566),(826,594),(862,608),(898,576),(930,576),(926,614),(886,640),(740,640),(700,614)]]
avoid=[[(766,506),(862,506),(862,564),(766,564)]]
browy=352;cheek=(560,580,1060,580);cr=(62,44);cc=[.96,.40,.36];brow=(150,66,44,255)
mouths=simple(104,(84,50,42,255),(140,40,44,255),(246,130,122,255),12,40,nose=40)
F,S,D,L_=map(np.array,([243,162,133.],[98,156,204.],[48,98,146.],[160,204,234.]))
top=lambda xx:548+14*(np.abs(xx-818)/370)**2;bot=lambda xx:748+10*(np.abs(xx-818)/370)**2
def paint(V,N,c,p):
    X,Y,Z=V.T;m=c.mean(1).clip(20);b=ss(.0,.10,(c[:,2]-c[:,0])/m)*(Z>-.14)*(Z<.23)*(~near(X,Y,Z));b=b[:,None];o=F*(1-b)+S*b
    w=.020+.060*np.sin(np.pi*np.clip(u_*.93+.04,0,1)**1.15);d=np.minimum(*[(np.linalg.norm(V[:,None]-fin(s)[None],axis=2)/w).min(1) for s in(-1,1)])   # 지느러미: 가장자리는 밝고 가운데는 조금 짙게
    t=((X<-.29)*ss(-.29,-.34,X))[:,None];e=ss(.45,.95,d)[:,None];return o*(1-t)+t*(np.array([222,128,100.])*(1-e)+np.array([255,190,162.])*e)
def back(over,G,tufts,xx,yy,cv2):
    w=np.abs(xx-818);a,b=top(xx),bot(xx);m=np.clip((yy-a)/2.5,0,1)*np.clip((b-yy)/2.5,0,1)
    over((255,206,176),.35*G(818,360,220,130)+.28*G(818,930,210,100));over((160,70,44),.45*np.exp(-((yy-a+10)/12)**2)*(yy<a)*(w<330)+.5*np.exp(-((yy-b-12)/15)**2)*(yy>b)*(w<345))
    over(S,m)   # 목도리: 코 뜬 줄 셋
    h=(b-a)/3;r=np.floor((yy-a)/h);f=(yy-a)/h-r;over(D,.55*np.exp(-(np.minimum(f,1-f)/.07)**2)*m)
    for k in(-1,1):
        q=((xx+k*(f-.5)*0+np.abs(f-.5)*44+r*13)%30)/30;over(D,.42*np.exp(-((np.minimum(q,1-q))/.12)**2)*m) if k>0 else over(L_,.45*np.exp(-((q-.5)/.2)**2)*np.exp(-((f-.5)/.33)**4)*m)
dark=lambda xx,yy:np.where(((yy>top(xx))&(yy<bot(xx)))[...,None],np.float32([24,62,104]),np.float32([164,66,40]))
