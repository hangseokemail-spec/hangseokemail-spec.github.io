# 달맞이꽃: 네 장 노란 꽃잎 얼굴, 잎 팔, 뿌리를 감싼 버들 바구니
from sdf import *
FC=A(0,.70,.10);TL=rot('x',-14);YE=hexc('#ffd838');YD=hexc('#f0a020');GR=hexc('#6fae3f');GD=hexc('#2f6e3a')
def fl(p):return (p-FC)@TL
def petals(p):
    q=fl(p);x,y,z=q[...,0],q[...,1],q[...,2];th=np.arctan2(y,x);r=np.sqrt(x*x+y*y);u=(th-np.pi/4)/(np.pi/2);k=np.round(u);a=(u-k)*np.pi/2
    R=.36*(1-.16*np.exp(-(a/.13)**2))*np.clip(np.cos(a*1.02),.05,1)**.45                                   # 하트 꼴 끝
    zc=-.02+.34*r*r-.05*np.cos(a*4)*ss(.1,.3,r)+.035*np.sin(k*2.3+.8)*ss(.15,.33,r)                                 # 앞으로 오므라든다
    t=.026-.011*ss(.12,.34,r)+.005*np.exp(-(a/.05)**2)
    return smax(np.abs(z-zc)-t,(r-R)*.8,.022)*.8
def cpet(p,N,cv):
    q=fl(p);x,y=q[...,0],q[...,1];th=np.arctan2(y,x);r=np.sqrt(x*x+y*y);u=(th-np.pi/4)/(np.pi/2);a=(u-np.round(u))*np.pi/2
    c=mix(YD*np.ones_like(p),YE*np.ones_like(p),ss(.12,.27,r));c=mix(c,hexc('#fff2a0'),.8*ss(.25,.36,r));v=np.abs(np.sin(a*15+np.sin(r*30)*.3));c=c*(1-.20*ss(.25,.0,v)*ss(.10,.16,r)*ss(.36,.25,r))[...,None]
    bk=(N@TL)[...,2]<-.1;c=mix(c,hexc('#d9b13a')*(.9+.2*noise(p,30,2,2))[...,None],bk*.6);return c*(.93+.12*noise(p*A(1,1,1),26,8,3))[...,None]
def face(p):
    q=fl(p);d=ell(q,(0,0,.045),(.172,.160,.105));return smin(d,ell(q,(0,-.045,.135),(.055,.032,.025)),.03)
def cface(p,N,cv):
    q=fl(p);x,y=q[...,0],q[...,1];r=np.sqrt(x*x+y*y);c=mix(hexc('#fff6cc')*np.ones_like(p),hexc('#f0d060')*np.ones_like(p),ss(.09,.17,r));fz=L(np.stack([(x*42)%1-.5,(y*42)%1-.5],-1));c=c*(1-.12*ss(.2,.35,fz)*ss(.10,.15,r))[...,None]
    for s in(1,-1):
        c=mix(c,hexc('#f58a5a'),.7*ss(.040,.02,np.sqrt((x-s*.112)**2+((y+.042)*1.2)**2)))
    my=-.062+4*x*x;c=mix(c,hexc('#7a2f22'),((y<my+.006)&((x/.052)**2+((y+.060)/.050)**2<1))*1.);c=mix(c,hexc('#ff7a6a'),((x/.03)**2+((y+.098)/.022)**2<1)*((x/.052)**2+((y+.060)/.050)**2<1)*1.)
    return c
def eyes(p):
    q=fl(p);q=np.abs(q*A(1,0,0))+q*A(0,1,1);d=ell(q,(.066,.030,.132),(.026,.040,.020));return np.minimum(d,cone(q,(.030,.072,.140),(.104,.100,.108),.011,.008))
def ceyes(p,N,cv):
    q=fl(p);s=np.sign(q[...,0]);c=hexc('#2c1a1c')*np.ones_like(p);c=mix(c,A(1,1,1),ss(.0125,.009,np.sqrt((q[...,0]-s*.066+.009)**2+(q[...,1]-.045)**2)));return mix(c,hexc('#4a7a2a'),(q[...,1]>.0695)*1.)
def arm(q,seed):
    # 넓은 잎. 어깨에서 나와 옆으로 휘고 끝이 위로 말린다
    t=np.clip((q[...,0]-.08)/.42,-.1,1.05);cy=.40+.02*np.sin(t*3)-.10*np.sin(t*2.2)+.20*t**3;cz=.05+.10*np.sin(t*2.6);w=.090*np.clip(np.sin(np.clip(t*.93+.07,0,1)*np.pi),.02,1)**.7
    y=q[...,1]-cy;z=q[...,2]-cz;e=np.sqrt((y/w)**2+((z-.35*np.abs(y))/.024)**2);d=(e-1)*np.minimum(w,.024)*.8;return smax(smax(d,q[...,0]-.50,.01),.06-q[...,0],.01)
def leaves(p):
    d=smin(arm(p,1),arm(p*A(-1,1,1),2),.01);d=smin(d,chain(p,[(0,.25,0),(0,.45,0),(0,.62,.05)],(.075,.055,.050),.03),.03)
    for i in range(6): # 허리 잎치마
        a=i*1.047+.5;R=rot('y',np.degrees(a));q=(p-A(0,.355,0))@R;d=smin(d,smax(ell(q,(0,-.035,.135),(.075,.020,.115),rot('x',28)),-.4+0*q[...,0],.01),.018)
    return d
def cleaf(p,N,cv):
    x=np.abs(p[...,0]);c=mix(GR*np.ones_like(p),GD*np.ones_like(p),ss(.45,.75,noise(p,8,4,3)));t=np.clip((x-.08)/.42,0,1);cy=.40+.02*np.sin(t*3)-.10*np.sin(t*2.2)+.20*t**3;y=p[...,1]-cy;ve=(np.abs(y)<.006)|(np.abs(np.sin((x-np.abs(y)*.9)*62))<.13);c=mix(c,hexc('#c6e27a'),ve*(x>.13)*.75);return mix(c,hexc('#d8c04a'),.6*ss(.44,.5,x))
def basket(p):
    r=np.sqrt(p[...,0]**2+p[...,2]**2);th=np.arctan2(p[...,0],p[...,2]);y=p[...,1];R=.225+.055*np.sin(np.clip((y-.05)/.27,0,1)*np.pi*.8);row=y*21;w=.012*np.sin(th*13+np.floor(row)*np.pi)*np.abs(np.sin(row*np.pi))**.5
    d=smax(r-R-w,np.abs(y-.185)-.130,.02);d=smin(d,np.sqrt((r-.262)**2+(y-.318)**2)-.028+.006*np.sin(th*28+np.arctan2(y-.318,r-.262)*2),.012)
    for i in range(5): # 뿌리 발
        a=i*1.2566+.3;s,c=np.sin(a),np.cos(a);d=smin(d,chain(p,[(s*.13,.10,c*.13),(s*.24,.045,c*.24),(s*.32,.034,c*.32),(s*.375,.060,c*.375)],(.05,.040,.030,.012),.02),.02)
    return smax(d,.004-y,.006)
def cbas(p,N,cv):
    r=np.sqrt(p[...,0]**2+p[...,2]**2);th=np.arctan2(p[...,0],p[...,2]);y=p[...,1];c=mix(hexc('#d9a55c')*np.ones_like(p),hexc('#a8692e')*np.ones_like(p),.8*noise(p*A(1,3,1),18,3,3));row=np.abs(np.sin(y*21*np.pi));c=c*(.62+.42*row**.5)[...,None];c=mix(c,hexc('#f0cd86'),(y>.292)*(r>.20)*.55)
    ro=ss(.13,.08,y)*ss(.215,.24,r)+(r>.30)*(y<.2);return mix(c,mix(hexc('#8a5a3a')*np.ones_like(p),hexc('#caa07a')*np.ones_like(p),noise(p*A(1,1,1),40,9,2)),np.clip(ro,0,1))
def soil(p):r=np.sqrt(p[...,0]**2+p[...,2]**2);return smax(r-.245,np.abs(p[...,1]-.29)-.03-.02*noise(p,20,1,2),.02)
def csoil(p,N,cv):return mix(hexc('#5a3a26')*np.ones_like(p),hexc('#7fae4a')*np.ones_like(p),ss(.5,.62,noise(p,16,6,3)))
P=dict(petals=(petals,cpet,.0085,(-.46,.26,-.26),(.46,1.16,.40),820,1),face=(face,cface,.008,(-.2,.5,-.05),(.2,.92,.34),230,1.25),eyes=(eyes,ceyes,.004,(-.13,.6,.15),(.13,.90,.32),200,1.3),leaves=(leaves,cleaf,.0065,(-.6,.16,-.34),(.6,.80,.36),620,.8),basket=(basket,cbas,.0075,(-.42,-.03,-.42),(.42,.38,.42),900,.8),soil=(soil,csoil,.012,(-.28,.22,-.28),(.28,.36,.28),60,.5))
OPT=dict(many=('eyes',))
