# 별베개: 오방색 조각보로 누빈 다섯 모 베개. 가운데 수놓은 얼굴, 끝마다 매듭과 술
from sdf import *
C=A(0,.47,0);TIP=[(np.sin(np.radians(72*i))*(.44 if i else .42),np.cos(np.radians(72*i))*(.44 if i else .42)) for i in range(5)]
COL=[hexc(h) for h in('#f3b32c','#3c86c9','#e2503f','#3f9f6c','#8d5fae')];COL[4]=hexc('#f08a9a');IV=hexc('#fbf0d8');THR=hexc('#fff6e0');GOLD=hexc('#e8a92e')
def body(p):
    q=(p-C)*A(1,1,1.22);d=None
    for x,y in TIP:e=cone(q,(0,0,0),(x,y,0),.215,.085);d=e if d is None else smin(d,e,.10)
    d=d/1.1
    r=np.sqrt(q[...,0]**2+q[...,1]**2);th=np.arctan2(q[...,0],q[...,1]);f=np.abs(((th/np.radians(72))%1)-.5)*np.radians(72)*r # 골짜기 솔기까지
    d=d+.016*np.exp(-(f/.014)**2)*ss(.17,.24,r)            # 조각을 이은 골
    d=d+.013*np.exp(-((r-.215)/.013)**2)                    # 얼굴 조각의 둘레
    d=d-.012*np.exp(-(p[...,2]/.012)**2)*ss(.12,.2,r)       # 옆선의 굵은 끈
    d=d-.005*np.sin(q[...,0]*21+1)*np.sin(q[...,1]*23)*ss(.2,.3,r)
    return d
def sew(t,s,w=.55):return ((t*s)%1<w)
def cbody(p,N,cv):
    q=p-C;r=np.sqrt(q[...,0]**2+q[...,1]**2);th=np.arctan2(q[...,0],q[...,1]);u=(th/np.radians(72)+.5)%5;k=u.astype(int)%5;f=np.abs(u%1-.5);f=(.5-f)*np.radians(72)*r
    c=np.stack(COL)[k].astype(np.float32);a=(u%1-.5)*np.radians(72);ax=np.cos(a)*r;ay=np.sin(a)*r
    # 천마다 다른 무늬
    dot=L(np.stack([(ax*17)%1-.5,(ay*17+((ax*17)//1%2)*.5)%1-.5],-1));st=(np.sin(ax*110)>.2)*1.;chk=((np.floor(ax*19)+np.floor(ay*19))%2)
    pat=np.select([k==0,k==1,k==2,k==3,k==4],[ss(.22,.17,dot),st*.7,ss(.30,.24,np.abs(dot-.12)*2.2)*.8,chk*.45,ss(.24,.19,dot)],0)*ss(.25,.28,r)
    c=mix(c,mix(c,IV,np.full(len(p),.62)),pat)
    wv=.5+.5*np.sin(p[...,0]*430)*np.sin(p[...,1]*430);c=c*(.90+.13*wv)[...,None];c=c*(.86+.24*noise(p,13,3,3))[...,None]
    c=mix(c,THR,(np.abs(f-.022)<.0042)*sew(r,17)*(r>.24)*1.)                                                    # 시침질
    front=p[...,2]>0;m=ss(.215,.208,r);face=IV*np.ones_like(c)*(.93+.08*wv)[...,None];back=hexc('#2a3f7c')*np.ones_like(c)*(.9+.2*wv)[...,None]
    mo=(L(q[...,:2])<.12)&(L(q[...,:2]-A(.05,.035))>.105);back=mix(back,GOLD,mo*1.)
    x,y=q[...,0],q[...,1]
    for s in(1,-1):face=mix(face,hexc('#f58a7a'),.75*ss(.052,.03,np.sqrt((x-s*.142)**2+((y+.045)*1.25)**2)))
    my=-.052+3.2*x*x;face=mix(face,hexc('#7a2a2a'),(np.abs(y-my)<.0085)*(np.abs(x)<.062)*1.);face=mix(face,hexc('#d8413c'),((y<my)&((x/.050)**2+((y+.052)/.052)**2<1))*1.)
    c=mix(c,np.where(front[...,None],face,back),m);c=mix(c,THR if 0 else GOLD,(np.abs(r-.232)<.0045)*sew(th*r,20)*1.)
    c=mix(c,hexc('#b8443c')*(.75+.35*(np.sin((th*r+p[...,2]*3)*230)>0))[...,None],(np.abs(p[...,2])<.0125)*ss(.16,.2,r))
    return c
EX=.083;EY=.505;EZ=.192
def eyes(p):
    q=np.abs(p*A(1,0,0))+p*A(0,1,1);d=ell(q,(EX,EY,EZ),(.036,.052,.026));return np.minimum(d,cone(q,(.040,.560,.208),(.128,.592,.172),.0145,.011))
def ceyes(p,N,cv):
    c=np.full(p.shape,.11,np.float32)*A(1.1,.85,1.);q=np.abs(p*A(1,0,0))+p*A(0,1,1);c=mix(c,hexc('#5b3b2a'),(q[...,1]<EY-.018)*.6*(q[...,1]<.55));s=np.sign(p[...,0]);c=mix(c,A(1,1,1),ss(.016,.012,np.sqrt((p[...,0]-s*EX+.012)**2+(p[...,1]-EY-.020)**2)));return mix(c,hexc('#4a2620'),(q[...,1]>.556)*1.)
def knots(p):
    d=None
    for i in(0,1,4):
        x,y=TIP[i];n=np.array([x,y])/np.hypot(x,y);c=np.array([x,y+.47]);a=c+n*.095;e=tor(p,(a[0]+n[0]*.012,a[1]+n[1]*.012,0),.022,.0105,M=rot('x',90));e=smin(e,sph(p,(c[0]+n[0]*.078,c[1]+n[1]*.078,0),.030),.008);d=e if d is None else np.minimum(d,e)
        if i:
            b=(a[0]+n[0]*.03,a[1]-.005);e=smin(sph(p,(b[0],b[1]-.02,0),.023),cone(p,(b[0],b[1]-.04,0),(b[0]+n[0]*.02,b[1]-.15,0),.017,.033),.006);e=smax(e,b[1]-.145-p[...,1],.006);d=np.minimum(d,e+.0025*np.sin(np.arctan2(p[...,2],p[...,0]-b[0])*11)*(p[...,1]<b[1]-.05))
    return d
def cknots(p,N,cv):
    c=GOLD*np.ones_like(p);t=(np.abs(p[...,0])>.3)&(p[...,1]<.60);c=mix(c,hexc('#c93a34')*(.8+.35*(noise(p*A(1,.1,1),120,4,1)))[...,None],t*1.);return mix(c,GOLD,(np.abs(p[...,1]-.560)<.006)*1.)
def feet(p):
    q=np.abs(p*A(1,0,0))+p*A(0,1,1);d=ell(q,(.262,.048,.045),(.062,.048,.088));d=smin(d,sph(q,(.265,.072,.125),.024),.03);return smax(d,.004-p[...,1],.006)
def cfeet(p,N,cv):
    c=hexc('#fff8ea')*np.ones_like(p)*(.93+.09*noise(p,60,1,2))[...,None];return mix(c,hexc('#d8413c'),(L((np.abs(p*A(1,0,0))+p*A(0,1,1))-A(.265,.080,.142))<.024)*1.)
P=dict(body=(body,cbody,.0085,(-.6,-.02,-.26),(.6,1.06,.26),1500,1),eyes=(eyes,ceyes,.0045,(-.17,.40,.09),(.17,.64,.27),260,1.5),knots=(knots,cknots,.0055,(-.66,.38,-.07),(.66,1.08,.07),620,.9),feet=(feet,cfeet,.007,(-.36,-.02,-.08),(.36,.14,.18),300,.8))
OPT=dict(many=('eyes','knots','feet'))
