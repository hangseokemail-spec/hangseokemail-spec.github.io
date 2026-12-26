# 달항아리 데굴이: 흰 백자, 청화로 그린 얼굴과 구름, 목에 두른 노리개 끈
from sdf import *
W=hexc('#f6f3ea');CO=hexc('#2f55a8')
def prof(p):
    y=p[...,1];r=np.sqrt(p[...,0]**2+p[...,2]**2);d=ell(p,(0,.47,0),(.475,.43,.475));d=d-.006*np.exp(-((y-.475)/.018)**2)   # 위아래를 이은 허리
    neck=np.maximum(np.abs(r-.200-.25*(y-.9))-.018,np.abs(y-.900)-.032)-.010;d=smin(d,neck,.03)
    foot=np.maximum(np.abs(r-.185)-.02,np.abs(y-.035)-.03)-.004;d=smin(d,foot,.02)
    return smax(d,-ell(p,(0,.80,0),(.185,.30,.185)),.012)
def body(p):
    q=p.copy();q[...,0]=q[...,0]*(1+.015*np.sin(p[...,1]*6));return prof(q)
def cbody(p,N,cv):
    n1=noise(p,3.2,7,3);c=W*np.ones_like(p)*(.93+.10*n1)[...,None];c=mix(c,hexc('#e6d3b4'),.55*ss(.60,.78,noise(p,2.6,21,3)));c=mix(c,hexc('#dfe9f2'),.5*ss(.25,.05,p[...,1]))
    # 빙렬: 유약의 잔금
    a=noise(p,9,31,2);b=noise(p,11,57,2);cr=np.minimum(np.abs(a-.5),np.abs(b-.5));c=mix(c,hexc('#a89c86'),.40*ss(.008,.002,cr))
    x,y,z=p[...,0],p[...,1]-.50,p[...,2];f=z>0;br=.75+.4*noise(p*A(1,3,1),26,5,2)
    ink=np.zeros(len(p),np.float32)
    # 눈: 붓으로 눌러 그린 초승달 모양의 심술 난 눈
    for s in(1,-1):
        u=x-s*.135;v=y-.035;e=np.sqrt((u/.052)**2+(v/.066)**2);ink=np.maximum(ink,ss(1.06,.94,e)*f);br_=np.abs(v-.088-s*u*.42)-.016*(1-(u/.095)**2);ink=np.maximum(ink,ss(.004,-.003,br_)*(np.abs(u)<.09)*f)
        c=mix(c,hexc('#f2917f'),.7*ss(.058,.028,np.sqrt((x-s*.232)**2+((y+.055)*1.2)**2))*f)
    my=-.075+1.6*x*x;ink=np.maximum(ink,((np.abs(y-my)<.012*(1.15-(x/.09)**2))&(np.abs(x)<.085)&f)*1.)
    ink=np.maximum(ink,((y<my)&((x/.06)**2+((y+.075)/.06)**2<1)&f)*.6)
    # 등과 옆: 청화 구름과 보름달
    for cx_,cy_,s,sd in((.36,.10,.10,1),(-.36,.12,.10,1),(.0,.06,.17,-1)):
        if sd>0:u=(np.arctan2(x,z)-np.sign(cx_)*1.75)*.44;v=y-cy_;g=np.abs(np.arctan2(x,z)-np.sign(cx_)*1.75)<1
        else:u=x;v=y-cy_;g=z<0
        r=np.sqrt(u*u+v*v);th=np.arctan2(v,u);sp=np.abs(((r/s*2.1-th/6.283)%1)-.5);ink=np.maximum(ink,(sp<.13)*(r<s)*g*.9)
    ink=np.maximum(ink,((np.abs(p[...,1]-.835-.010*np.sin(np.arctan2(x,z)*14))<.007)|(np.abs(p[...,1]-.105)<.006)|(np.abs(p[...,1]-.128)<.003))*.9*(np.sqrt(x*x+z*z)>.2))
    c=mix(c,CO[None]*br[...,None],ink*.93)
    for s in(1,-1):c=mix(c,A(1,1,1),ss(.018,.013,np.sqrt((x-s*.135+.016)**2+(y-.058)**2))*f)
    hl=ss(.13,.03,np.sqrt((x+.20)**2+((y-.24)*1.6)**2))*f;c=mix(c,A(1,1,1),.8*hl)             # 유약의 반짝임
    c=mix(c,hexc('#4a4038'),ss(.10,.0,p[...,1]-.70)*0+((np.sqrt(x*x+z*z)<.185)&(p[...,1]>.6))*ss(.93,.78,p[...,1])*.8)
    return c
def rope(p):
    th=np.arctan2(p[...,0],p[...,2]);q=p-A(0,.848,0);r=np.sqrt(q[...,0]**2+q[...,2]**2);d=np.sqrt((r-.242)**2+q[...,1]**2)-.026+.006*np.sin(th*26+np.arctan2(q[...,1],r-.242)*2)
    d=smin(d,sph(p,(.10,.84,.262),.036),.01)
    for sx in(-.045,.045):d=np.minimum(d,tor(p,(.10+sx,.855,.272),.030,.011,M=rot('x',80)))
    for i,x in enumerate((.075,.128)):d=smin(d,smax(cone(p,(x,.80,.33),(x+(i-.5)*.03,.665,.415),.017,.034),.672-p[...,1],.006)+.003*np.sin(np.arctan2(p[...,2]-.37,p[...,0]-x)*12),.006)
    return d
def crope(p,N,cv):
    c=hexc('#d8463a')*np.ones_like(p);th=np.arctan2(p[...,0],p[...,2]);c=mix(c,hexc('#f0b63a'),((np.sin(th*26+1)>.55)&(p[...,1]>.845))*1.);c=c*(.8+.4*noise(p*A(1,.25,1),90,3,1))[...,None];return mix(c,hexc('#f0b63a'),(np.abs(p[...,1]-.782)<.012)*(p[...,2]>.3)*1.)
P=dict(body=(body,cbody,.0085,(-.52,-.03,-.52),(.52,1.0,.52),1750,1),rope=(rope,crope,.006,(-.29,.62,-.29),(.29,.93,.48),750,.7))
OPT=dict(many=('rope',),br=.05,cool=(.62,.60,.52))
