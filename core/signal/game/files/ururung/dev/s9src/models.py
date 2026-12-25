# 9번 버섯 늪의 모형. y가 위, +z가 앞, 키는 1 안팎
from sdf import *
def flip(p):return p*A(-1,1,1)
def sy(p):return np.stack([np.abs(p[...,0]),p[...,1],p[...,2]],-1)
R2=lambda p:np.sqrt(p[...,0]**2+p[...,2]**2)
ANG=lambda p:np.arctan2(p[...,0],p[...,2])
def const(c):
    c=hexc(c)
    return lambda p,N,cv:np.broadcast_to(c,p.shape).copy()
def flat(p,c):return np.broadcast_to(hexc(c) if isinstance(c,str) else c,p.shape).copy()
# 덮어 칠하기: 값 d 가 0보다 작은 곳. w 는 번지는 폭
def on(col,c,d,w=.006):return mix(col,flat(col,c),ss(w,-w,d))
# 버섯 갓: 볼록한 위와 오목한 아래, 말린 테두리
def capd(p,cy,R,H,th=.3,rim=.045,wob=.0):
    q=p.copy();a=ANG(p);q[...,1]=q[...,1]-wob*np.sin(a*3+.6)*ss(0,R,R2(p))
    d=ell(q,(0,cy,0),(R,H,R));d=smax(d,-(q[...,1]-cy+.04),.05);d=smax(d,-ell(q,(0,cy-.06,0),(R*.86,H*th,R*.86)),.03)
    return smin(d,tor(q,(0,cy-.005,0),R*.95,rim),.05)
def fib(n,lo=.15,hi=1.):
    o=[]
    for i in range(n):
        y=hi-(hi-lo)*(i+.5)/n;r=np.sqrt(max(0,1-y*y));a=i*2.39996+.5;o.append((np.sin(a)*r,y,np.cos(a)*r))
    return o
def warts(p,cy,R,H,L_,rs,fl=.55):
    d=None
    for (x,y,z),r in zip(L_,rs):
        c=(x*R,cy+y*H,z*R);n=np.array([x/R,y/H,z/R]);n/=np.linalg.norm(n);t=np.cross(n,[0.3,.1,1]);t/=np.linalg.norm(t);b=np.cross(n,t)
        e=ell(p,c,(r,r,r*fl),np.stack([t,b,n],-1).astype(np.float32));d=e if d is None else np.minimum(d,e)
    return d
def gills(p,N,base,dark,n=44):
    a=ANG(p);s=.5+.5*np.cos(a*n);return mix(flat(p,base),flat(p,dark),ss(.35,.8,s)*.8)
# 눈: 흰자, 눈동자, 반짝임. 앞에서 본 자리(x,y)로 칠한다. 화난 눈은 위를 비스듬히 자른다
def eyes(col,p,ex,ey,rx,ry,iris,look=(0,0),cut=None,white='#fffaf0',pr=.62):
    x=np.abs(p[...,0]);s=np.sign(p[...,0]);y=p[...,1];f=p[...,2]>0
    e=lambda cx,cy,a,b:(np.sqrt(((x-cx)/a)**2+((y-cy)/b)**2)-1)*min(a,b)
    lid=np.full(x.shape,-1.) if cut is None else (y-ey)-(cut[0]+cut[1]*(x-ex))
    def put(col,c,d,w=.005):return on(col,c,np.where(f,np.maximum(d,lid),1.),w)
    col=put(col,'#2a1a20',e(ex,ey,rx*1.17,ry*1.14));col=put(col,white,e(ex,ey,rx,ry))
    lx=ex+look[0]*0;col=put(col,iris,e(ex-.012,ey+look[1],rx*pr*1.12,ry*pr*1.15));col=put(col,'#1c1218',e(ex-.012,ey+look[1],rx*pr*.68,ry*pr*.75))
    col=on(col,'#ffffff',np.where(f,np.maximum((np.sqrt(((p[...,0]-s*(ex-.012)+rx*.22)/(rx*.26))**2+((y-ey-look[1]-ry*.28)/(ry*.24))**2)-1)*rx*.25,lid),1.),.004)
    if cut is not None:col=on(col,'#2a1a20',np.where(f,np.maximum(np.abs(lid)-.011,e(ex,ey,rx*1.2,ry*1.2)),1.),.004)
    return col
def blush(col,p,ex,ey,r,c,k=.6):
    d=np.sqrt((np.abs(p[...,0])-ex)**2+((p[...,1]-ey)*1.25)**2)/r;return mix(col,flat(col,c),k*np.exp(-d*d*1.6)*(p[...,2]>0))
def rope(p,c,R,r,n=16,ry=None):
    a=ANG(p-A(*c));q=p-A(*c);rr=R2(q)-R;y=q[...,1];tw=np.sin(a*n+np.arctan2(y,rr)*2);return np.sqrt(rr*rr+y*y)-(r+r*.16*tw)
def ropec(c1,c2,cen,R,n=16):
    def f(p,N,cv):
        q=p-A(*cen);tw=np.sin(ANG(q)*n+np.arctan2(q[...,1],R2(q)-R)*2);return mix(flat(p,c2),flat(p,c1),ss(-.6,.5,tw))*(.9+.2*noise(p,70,3,2))[...,None]
    return f
def fiber(p,c1,c2,f=26,seed=1):
    a=ANG(p);q=np.stack([np.sin(a)*2,p[...,1]*.35,np.cos(a)*2],-1);n=noise(q,f*.32,seed,3);return mix(flat(p,c1),flat(p,c2),ss(.35,.7,n))
# ---------------- 불버섯: 화산처럼 가운데가 패인 주홍 갓. 볼을 부풀리고 후 분다 ----------------
F_C,F_R,F_H=.60,.50,.33
def f_cap(p):
    d=capd(p,F_C,F_R,F_H,.42,.05,.018);d=smin(d,cone(p,(0,.86,0),(0,.985,0),.17,.125),.09) # 분화구 목
    d=smax(d,-ell(p,(0,1.01,0),(.115,.15,.115)),.02);n=noise(p,7,4,2);return d-.018*(n-.5)
F_W=[(np.sin(a)*np.cos(e),np.sin(e),np.cos(a)*np.cos(e)) for a,e in((.25,.42),(1.15,.62),(2.1,.36),(2.9,.66),(3.7,.40),(4.6,.62),(5.45,.38),(-.35,.80))]
def f_wart(p):return warts(p,F_C,F_R,F_H,F_W,[.075,.06,.075,.062,.07,.055,.08,.045],.5)-.012*(noise(p,22,9,2)-.5)
def f_body(p):
    d=ell(p,(0,.285,0),(.285,.27,.265));d=smin(d,cone(p,(0,.4,0),(0,.62,0),.2,.19),.08);q=sy(p);d=smin(d,ell(q,(.165,.30,.15),(.10,.085,.085)),.05)
    m=np.sqrt((p[...,0]/.058)**2+((p[...,1]-.268)/.05)**2);d=smin(d,(np.sqrt((np.sqrt(p[...,0]**2+((p[...,1]-.268)*1.1)**2)-.062)**2+(p[...,2]-.27)**2)-.024),.03)
    d=smax(d,-np.maximum((m-1)*.05,.17-p[...,2]),.012);return d
def f_feet(p):q=sy(p);return ell(q,(.135,.05,.045),(.105,.062,.13))
def f_hand(p):q=sy(p);return smin(cone(q,(.25,.29,.02),(.345,.205,.07),.045,.05),ell(q,(.355,.195,.085),(.055,.058,.055)),.03)
def f_brow(p):q=sy(p);return cone(q,(.05,.445,.285),(.175,.505,.215),.021,.026)
def f_rope(p):return rope(p,(0,.505,0),.225,.032,15)
def c_fcap(p,N,cv):
    r=R2(p);u=np.clip((p[...,1]-F_C)/F_H,-.2,1.2);n=noise(p,6,2,3)
    c=mix(flat(p,'#c92a12'),flat(p,'#f0531c'),ss(0,.75,u+.35*(n-.5)));c=mix(c,flat(p,'#7c1410'),ss(.12,-.05,u)*.65)
    c=mix(c,flat(p,'#8f1a10'),ss(.55,.75,noise(p*A(1,.5,1),17,7,2))*.35)
    # 벌겋게 달아오른 금: 분화구에서 뻗는다
    a=ANG(p)+.55*(noise(p,5,12,2)-.5)*2;w=np.abs(np.sin(a*3.5))*np.maximum(r,.1);k=ss(.030,.006,w+.05*ss(.2,.42,r))*ss(.40,.18,r)*(N[...,1]>.05);gl=k
    c=mix(c,flat(p,'#ffcf4a'),k);ins=ss(.93,.89,p[...,1])*(r<.125)*(p[...,1]>.8);lip=ss(.88,.98,p[...,1]);c=mix(c,flat(p,'#4a1712'),lip*.75*(1-ins))
    c=mix(c,mix(flat(p,'#ff7a1c'),flat(p,'#fff0a0'),ss(.09,.01,r)),ins);gl=np.maximum(gl,ins)
    un=(N[...,1]<-.25)&(p[...,1]<F_C+.06)&(r<F_R*.93);c[un]=gills(p[un],N[un],'#ffdcae','#c9824e');return c,gl*.95
def c_fbody(p,N,cv):
    c=fiber(p,'#ffeccb','#e3b98a',26,3);c=mix(c,flat(p,'#b98458'),ss(.10,-.02,p[...,1])*.6);c=blush(c,p,.19,.275,.075,'#ff7a4a',.8)
    c=eyes(c,p,.108,.395,.052,.060,'#ff8a1e',(0,-.004),(.030,.42))
    m=np.sqrt((p[...,0]/.056)**2+((p[...,1]-.268)/.049)**2);k=ss(1.02,.86,m)*(p[...,2]>.12)*(p[...,2]<.29);c=mix(c,mix(flat(p,'#7a1a10'),flat(p,'#ffb030'),ss(.24,.17,p[...,2])),k);return c,k*ss(.25,.18,p[...,2])*.8
def c_wart(p,N,cv):n=noise(p,24,5,3);return mix(flat(p,'#fff0d0'),flat(p,'#d8b48a'),ss(.4,.75,n))
def c_foot(a,b):return lambda p,N,cv:mix(flat(p,a),flat(p,b),ss(.3,.75,noise(p,14,2,3)))
fmush=dict(groups=dict(body=dict(parts=[('cap',f_cap,c_fcap),('wart',f_wart,c_wart),('body',f_body,c_fbody),('feet',f_feet,c_foot('#a8442a','#6e2418')),('hand',f_hand,c_foot('#ffe6c2','#dcae80')),('brow',f_brow,c_foot('#5c1c14','#3a1210')),('rope',f_rope,ropec('#e8c46c','#8a5c24',(0,.505,0),.225,15))],lo=(-.62,-.04,-.62),hi=(.62,1.08,.62),h=.011,tri=3000)))
# ---------------- 얼음버섯: 고드름 달린 높은 종 모양 갓. 졸린 눈 ----------------
def bell(p):
    y=p[...,1];u=np.clip((y-.42)/.52,0,1);R=.075+.36*(1-u)**.62*(1-.18*np.sin(u*3.1))+.055*ss(.10,0,u);r=R2(p)-.02*np.sin(ANG(p)*5)*ss(.45,.0,u)
    d=(r-R)*.80;d=smax(d,y-.955,.07);d=smax(d,.43-y+.02*np.sin(ANG(p)*5),.02);d=smax(d,-ell(p,(0,.42,0),(.37,.10,.37)),.02);tip=chain(p,[(0,.90,0),(.02,1.0,-.01),(.075,1.055,-.03)],[.075,.05,.03],.03);return smin(d,tip,.05)
IC=[(i/9*6.2832+.35+.1*((i*7)%3-1),(.19,.11,.15)[i%3]) for i in range(9)]
def i_ice(p):
    d=None
    for a,l in IC:
        x,z=np.sin(a)*.425,np.cos(a)*.425;l2=l*(.5 if np.cos(a)>.75 else 1);e=cone(p,(x*.97,.45,z*.97),(x,.44-l2,z),.052,.010);d=e if d is None else np.minimum(d,e)
    return d
def i_snow(p):
    y=p[...,1];a=ANG(p);u=np.clip((y-.42)/.52,0,1);edge=.73+.045*np.sin(a*4+.5)+.03*np.sin(a*7+2);d=bell(p)-.028;return smax(d,(edge-y)*.8,.03)
def i_body(p):
    d=ell(p,(0,.25,0),(.215,.235,.205));d=smin(d,cone(p,(0,.35,0),(0,.62,0),.165,.13),.07);q=sy(p);return smin(d,ell(q,(.105,.235,.13),(.085,.07,.075)),.05)
def i_feet(p):q=sy(p);return ell(q,(.10,.045,.045),(.085,.055,.11))
def i_scarf(p):
    a=ANG(p);d=tor(p,(0,.155,0),.20,.05,.045);d=d-.008*np.sin(a*9+p[...,1]*30);t=np.minimum(box(p,(.155,.10,.205),(.05,.10,.022),.02,rot('z',18)),box(p,(.085,.085,.225),(.045,.085,.02),.02,rot('z',-10)));return np.minimum(smin(d,ell(p,(.115,.165,.205),(.055,.05,.045)),.02),t)
def c_bell(p,N,cv):
    y=p[...,1];a=ANG(p);u=np.clip((y-.42)/.52,0,1);c=mix(flat(p,'#1f86c8'),flat(p,'#8fe0f6'),ss(.0,.75,u));st=.5+.5*np.cos(a*15+1.2*noise(p,5,3,2));c=mix(c,flat(p,'#d8fbff'),ss(.72,.98,st)*.55*ss(.75,.2,u))
    n=noise(p,16,6,3);c=mix(c,flat(p,'#e8fdff'),ss(.60,.74,n)*.5);sp=noise(p,40,8,1);c=mix(c,flat(p,'#ffffff'),ss(.86,.93,sp)*.8)
    c=mix(c,flat(p,'#e6fbff'),ss(.47,.43,y)*.8);un=(N[...,1]<-.2)|((R2(p)<.36)&(y<.6)&(y<.6));un=un&(R2(p)<.40)&(y<.62);c[un]=gills(p[un],N[un],'#b8ecff','#3f8fc4',36);return c
def c_ibody(p,N,cv):
    c=fiber(p,'#f4fbff','#b4d6ea',26,7);c=mix(c,flat(p,'#7fb2d2'),ss(.09,-.02,p[...,1])*.5);c=blush(c,p,.135,.225,.05,'#ff9ab0',.75);c=eyes(c,p,.080,.315,.046,.046,'#2a8ad0',(0,-.012),(.006,-.18))
    x=p[...,0];d=np.sqrt((x/.022)**2+((p[...,1]-.222)/.020)**2)-1;return on(c,'#8a3a4a',np.where(p[...,2]>.1,d*.02,1.),.004)
def c_ice(p,N,cv):return mix(flat(p,'#f4feff'),flat(p,'#7fd4f2'),ss(.46,.32,p[...,1]))
def c_snow(p,N,cv):return mix(flat(p,'#ffffff'),flat(p,'#d4ecfa'),ss(.45,.7,noise(p,20,4,3)))
def c_scarf(p,N,cv):
    a=ANG(p);c=flat(p,'#f3e6c8');s=np.where(np.abs(p[...,1]-.155)<.055,np.sin(a*10),np.sin(p[...,1]*85));c=mix(c,flat(p,'#d43a48'),ss(.05,.25,s));t=.5+.5*np.sin(p[...,0]*260)*np.sin(p[...,1]*260);return c*(.88+.18*t)[...,None]
imush=dict(groups=dict(body=dict(parts=[('bell',bell,c_bell),('snow',i_snow,c_snow),('ice',i_ice,c_ice),('body',i_body,c_ibody),('feet',i_feet,c_foot('#4f86b0','#2f5c86')),('scarf',i_scarf,c_scarf)],lo=(-.52,-.04,-.52),hi=(.52,1.12,.52),h=.0105,tri=3200)))
# ---------------- 통통버섯: 공처럼 부푼 분홍 몸, 작은 갓을 모자처럼 ----------------
def b_body(p):
    d=ell(p,(0,.42,0),(.43,.40,.41));q=sy(p);d=smin(d,ell(q,(.25,.36,.27),(.13,.11,.11)),.06);return d
def b_cap(p):
    q=(p-A(.03,.74,-.04))@rot('z',9);return capd(q+A(0,.80,0),.80,.41,.24,.35,.045,.012)
B_W=fib(9,.25,1.)
def b_wart(p):
    q=(p-A(.03,.74,-.04))@rot('z',9);return warts(q+A(0,.80,0),.80,.41,.24,B_W,[.10,.07,.06,.075,.06,.07,.06,.07,.055],.42)
def b_feet(p):q=sy(p);return ell(q,(.16,.045,.09),(.105,.06,.13))
def b_hand(p):q=sy(p);return smin(ell(q,(.425,.36,.10),(.085,.06,.065),rot('z',-35)),ell(q,(.435,.40,.12),(.03,.045,.03)),.02)
def b_brow(p):q=sy(p);return cone(q,(.10,.605,.375),(.195,.645,.335),.016,.022)
def b_knot(p): # 등에 풍선처럼 묶은 꼭지와 끈
    return smin(cone(p,(0,.30,-.38),(0,.27,-.47),.045,.03),ell(p,(0,.255,-.50),(.075,.065,.03)),.02)
def b_tie(p):return np.minimum(tor((p-A(0,.285,-.43))@rot('x',72)+A(0,.285,-.43),(0,.285,-.43),.045,.016),chain(p,[(.03,.27,-.44),(.10,.16,-.47),(.07,.06,-.45)],[.013,.013,.016],.01))
def c_bbody(p,N,cv):
    y=p[...,1];c=mix(flat(p,'#ff9db2'),flat(p,'#fff0d8'),ss(.06,.46,y+.16*(noise(p,5,2,2)-.5)));k=np.exp(-((p[...,0]/.27)**2+((y-.24)/.2)**2)*1.2)*(p[...,2]>0);c=mix(c,flat(p,'#fffaf0'),k*.5)
    c=mix(c,flat(p,'#ff86a2'),ss(.60,.68,noise(p,9,8,1))*.6*(1-k));c=blush(c,p,.285,.365,.10,'#ff5a7e',.7);c=mix(c,flat(p,'#c25a78'),ss(.10,.0,y)*.45)
    xx=np.abs(p[...,0])-.145;ar=np.abs(y-(.525-7.5*xx*xx))-.015;c=on(c,'#4a1c28',np.where(p[...,2]>.1,np.maximum(ar,np.abs(xx)-.066),1.),.005)
    x=p[...,0];yy=y-(.375+1.5*x*x);f=p[...,2]>.1;m=np.maximum(np.maximum(-yy-.115*np.sqrt(np.clip(1-(x/.125)**2,0,1)),yy),np.abs(x)-.128);c=on(c,'#7a1c34',np.where(f,m,1.),.004);c=on(c,'#ff8a9c',np.where(f,np.maximum(m+.008,(np.sqrt((x/.06)**2+((y-.285)/.035)**2)-1)*.03),1.),.004);c=on(c,'#ffffff',np.where(f,np.maximum(m+.006,np.maximum(np.abs(np.abs(x)-.036)-.030,.352-y)),1.),.003)
    hi=np.exp(-(((p[...,0]+.2)/.07)**2+((y-.66)/.05)**2))*(p[...,2]>0);return mix(c,flat(p,'#ffffff'),hi*.75)
def c_bcap(p,N,cv):
    q=(p-A(.03,.74,-.04))@rot('z',9);r=R2(q);a=ANG(q);s=np.sin(a*5+r*22);c=mix(flat(p,'#e23c72'),flat(p,'#f66c96'),ss(-.3,.4,s));c=mix(c,flat(p,'#a81e50'),ss(.05,-.02,q[...,1])*.5);un=(N[...,1]<-.25)&(q[...,1]<.05);c[un]=gills(q[un],N[un],'#ffe9d8','#e0a28e',30);return c
bmush=dict(groups=dict(body=dict(parts=[('body',b_body,c_bbody),('cap',b_cap,c_bcap),('wart',b_wart,c_wart),('feet',b_feet,c_foot('#e2557e','#b23258')),('nose',lambda p:ell(p,(0,.455,.405),(.042,.034,.035)),c_foot('#ff7a94','#f05a7c')),('knot',b_knot,c_foot('#ff8aa6','#dd5a80')),('tie',b_tie,const('#f2d06a'))],lo=(-.56,-.04,-.60),hi=(.56,1.10,.56),h=.0105,tri=2900)))
# ---------------- 냠냠이: 복주머니 요괴. 위 뚜껑이 뒤 경첩으로 벌어진다 ----------------
def ncut(p):return p[...,1]-(.40+.62*p[...,0]**2-.06*ss(.1,.45,p[...,2]))
def n_shell(p):
    a=ANG(p);d=ell(p,(0,.36,0),(.50,.36,.44));d=smin(d,ell(p,(0,.17,.0),(.47,.17,.42)),.08)
    d=smin(d,cone(p,(0,.62,-.05),(0,.78,-.06),.22,.115),.12);return d+.010*np.sin(a*11)*ss(.48,.72,p[...,1])
def n_in(p):return ell(p,(0,.40,.05),(.415,.26,.375))
def n_low(p):return smax(smax(n_shell(p),ncut(p)+.004,.014),-n_in(p),.02)
def n_lip(p):return np.sqrt(np.maximum(np.abs(n_shell(p)+.004)-.0,0)**2+(ncut(p)+.02)**2)-.026
def n_tong(p):
    q=p-A(0,.0,0);d=ell(q,(0,.235,.14),(.20,.075,.27),rot('x',-10));return smax(d,-(np.sqrt(q[...,0]**2+(q[...,1]-.345)**2)-.045),.03)
def n_feet(p):q=sy(p);return ell(q,(.24,.045,.18),(.125,.062,.165))
def n_ltee(p):q=sy(p);return smax(cone(q,(.27,.335,.285),(.275,.455,.30),.050,.022),-(p[...,1]-.3),.01)
def n_inu(p):return smax(n_shell(p)+.055,p[...,1]-.56,.05)
def n_up(p):return smax(smax(n_shell(p),-(ncut(p)-.004),.014),-n_inu(p),.02)
def n_ulip(p):return np.sqrt((n_shell(p)+.004)**2+(ncut(p)-.02)**2)-.026
def n_frill(p): # 졸라맨 주둥이의 주름
    a=ANG(p-A(0,0,-.06));y=p[...,1];u=np.clip((y-.775)/.17,0,1);R=.085+.155*u**.8+.028*np.sin(a*9)*u;d=(np.abs(R2(p-A(0,0,-.06))-R)-.020)*.75;return smax(smax(d,y-.93-.02*np.sin(a*9),.015),.76-y,.015)
def n_cord(p):
    q=p-A(0,0,-.06);d=rope(q,(0,.775,0),.115,.026,12);s=sy(q);d=np.minimum(d,ell(s,(.085,.80,.135),(.075,.045,.03),rot('z',25)));return np.minimum(d,ell(q,(0,.775,.15),(.036,.036,.034)))
def n_tas(p):
    q=sy(p-A(0,0,-.06));d=chain(q,[(.05,.74,.16),(.10,.64,.245),(.115,.585,.27)],[.011]*3,.01);t=cone(q,(.117,.575,.272),(.125,.475,.305),.018,.036);return np.minimum(d,t)
def n_eye(p):q=sy(p);return sph(q,(.185,.600,.235),.108)
def n_lid(p):
    q=sy(p);c=q-A(.185,.600,.235);r=L(c);n=A(-.30,.80,.10);n=n/np.linalg.norm(n);return smax(smax(r-.122,-(r-.106),.004),.036-(c@n),.008)
def n_leaf(p):
    q=sy(p)-A(.345,.60,-.08);R=rot('z',-38)@rot('y',-18);q=q@R;x=q[...,1];w=.105*np.sqrt(np.clip(np.sin(np.clip(x/.34,0,1)*np.pi*.93+.12),0,1));zz=q[...,2]+.22*x*x*2-.35*np.abs(q[...,0])
    d=np.maximum(np.abs(q[...,0])-w,np.maximum(-x,x-.34));return smax(np.abs(zz)*.8-.016,d*.7,.014)
def n_teeth(p):q=sy(p);return smax(box(q,(.062,.405,.375),(.050,.062,.022),.02,rot('x',8)),(p[...,1]-.47),.01)
def silk(p,N,cv):
    a=ANG(p);y=p[...,1];n=noise(p,5,3,3);c=mix(flat(p,'#e09a1c'),flat(p,'#f8c63e'),ss(.1,.62,y+.25*(n-.5)))
    wv=.5+.5*np.sin(p[...,0]*170+p[...,1]*60)*np.sin(p[...,1]*170-p[...,2]*60);c=c*(.93+.10*wv)[...,None]
    # 수놓은 구름무늬: 소용돌이 고리
    k=np.zeros(y.shape,np.float32)
    for i in range(9):
        ca=i*.698+.35;cy=.215 if i%2 else .17;dx=np.arctan2(np.sin(a-ca),np.cos(a-ca))*.46;dy=y-cy;r=np.sqrt(dx*dx+dy*dy);t=np.arctan2(dy,dx);sp=np.abs(((r/.024-t/6.2832)%1)-.5)*.024;k=np.maximum(k,ss(.0085,.0045,.012-sp)*(r<.062));k=np.maximum(k,ss(.006,.003,np.abs(dy+.045))*(np.abs(dx)<.12)*(r>.05))
    c=mix(c,flat(p,'#fff2c4'),k*.95);c=mix(c,flat(p,'#a85c12'),ss(.12,.0,y)*.55);st=(np.abs(y-.10)<.007)*(np.sin(a*46)>0);return mix(c,flat(p,'#7c3a10'),st*.8)
def inside(p,N,cv):return mix(flat(p,'#b8283c'),flat(p,'#5a1024'),ss(.36,.18,p[...,1])*ss(.42,.1,p[...,2])*.9+.1)
def c_low(p,N,cv):c=silk(p,N,cv);m=(n_in(p)<.014);c[m]=inside(p,N,cv)[m];return c
def c_nup(p,N,cv):
    c=silk(p,N,cv);y=p[...,1];a=ANG(p);pl=.5+.5*np.sin(a*11);i=n_inu(p)<.014;c[i]=inside(p,N,cv)[i];m=ss(.5,.72,y)*~i;return mix(c,flat(p,'#c07a14'),m*ss(.55,.95,pl)*.65)
def c_trim(p,N,cv):
    a=ANG(p);c=flat(p,'#1f4a78');s=np.sin(a*34);return mix(c,flat(p,'#f2d27a'),ss(.80,.95,s)*.9)
def c_tong(p,N,cv):c=mix(flat(p,'#ff7c8c'),flat(p,'#e04a64'),ss(.45,.7,noise(p,18,2,3)));return mix(c,flat(p,'#a82a48'),ss(.02,.0,np.abs(p[...,0]))*.7*(N[...,1]>0))
def c_neye(p,N,cv):
    s=np.sign(p[...,0]);q=sy(p)-A(.185,.600,.235);q=q/np.maximum(L(q)[...,None],1e-6);d=A(-.10,.03,1);d=d/np.linalg.norm(d);t=np.arccos(np.clip(q@d,-1,1));c=flat(p,'#fffdf2');c=on(c,'#3a2410',t-.62,.03);c=on(c,'#37b06a',t-.55,.03);c=mix(c,flat(p,'#b8f070'),ss(.55,.3,t)*(q[...,1]<0)*.6);c=on(c,'#141a14',t-.33,.03)
    w=np.stack([s*.22,.0*s+.34,.0*s+.92],-1)*A(-1,1,1);w[...,0]=-.05-s*.10*0+(-.16);w=w/L(w)[...,None];pp=(p-np.stack([s*.185,.600+0*s,.235+0*s],-1));pp=pp/np.maximum(L(pp)[...,None],1e-6);h=np.arccos(np.clip((pp*w).sum(-1),-1,1));return on(c,'#ffffff',h-.17,.03),np.where(t<.62,.25,.1)
def c_leaf(p,N,cv):
    q=sy(p)-A(.345,.60,-.08);R=rot('z',-38)@rot('y',-18);q=q@R;c=mix(flat(p,'#2f8a52'),flat(p,'#7cc85a'),ss(0,.32,q[...,1]));v=np.minimum(np.abs(q[...,0]),np.abs(((q[...,1]-np.abs(q[...,0])*.9)%.055)-.027)*.7+.004);return mix(c,flat(p,'#d2f09a'),ss(.010,.003,v)*.8)
nyam=dict(groups=dict(
 low=dict(parts=[('low',n_low,c_low),('lip',n_lip,c_trim),('tong',n_tong,c_tong),('feet',n_feet,c_foot('#2a5a8a','#1c3c62')),('teeth',n_ltee,c_foot('#fffaf0','#e8d8b8'))],lo=(-.60,-.04,-.54),hi=(.60,.60,.54),h=.0115,tri=1500),
 lid=dict(pivot=[0,.42,-.42],parts=[('up',n_up,c_nup),('lip',n_ulip,c_trim),('frill',n_frill,silk),('cord',n_cord,c_foot('#e0405a','#a81e3a')),('eye',n_eye,c_neye),('lid',n_lid,c_nup),('leaf',n_leaf,c_leaf),('teeth',n_teeth,c_foot('#fffdf6','#efe2c6'))],lo=(-.72,.26,-.56),hi=(.72,.98,.56),h=.0115,tri=2050,uv=1.1)))
# ================= 배경 =================
def moss(c,p,N,k,seed=3):
    n=noise(p,9,seed,3);m=ss(.50,.62,n+k);g=mix(flat(p,'#3f6b2a'),flat(p,'#9bbf4a'),ss(.3,.75,noise(p,34,seed+4,2)));return mix(c,g,m)
def wood(p,c1,c2,f=30,seed=2):
    a=ANG(p);q=np.stack([np.sin(a)*3,p[...,1]*.7,np.cos(a)*3],-1);n=noise(q,f*.1,seed,3);r=noise(q,f*.36,seed+1,2);c=mix(flat(p,c1),flat(p,c2),ss(.35,.68,n));return c*(.72+.5*ss(.25,.6,r))[...,None]
# 큰 주홍 버섯: 굽은 대, 치맛단, 이끼 낀 밑동
def bend(p,k):q=p.copy();q[...,0]=q[...,0]-k*ss(0,1,p[...,1])*p[...,1];return q
def tr_stem(p):q=bend(p,.10);n=noise(p,6,3,2);return smin(smin(cone(q,(0,.0,0),(0,.80,0),.105,.062),ell(q,(0,.05,0),(.155,.12,.155)),.06)-.014*(n-.5),ell(q,(0,.78,0),(.10,.05,.10)),.05)
def tr_ring(p):
    q=bend(p,.10);a=ANG(q);y=q[...,1];u=np.clip((.60-y)/.12,0,1);R=.066+.085*u**.7+.010*np.sin(a*11)*u;return smax((np.abs(R2(q)-R)-.009)*.7,np.abs(y-.54)-.06+.012*np.sin(a*11),.01)
def tr_cap(p):q=bend(p,.10);return capd(q,.77,.44,.225,.42,.035,.03)-.014*(noise(p,6,8,2)-.5)
TW=fib(15,.12,1.)
def tr_wart(p):q=bend(p,.10);return warts(q,.77,.44,.225,TW,[.062,.045,.055,.04,.06,.045,.05,.055,.04,.05,.045,.055,.04,.05,.045],.5)-.012*(noise(p,24,5,2)-.5)
def c_trstem(p,N,cv):c=fiber(p,'#f3e2bf','#b9976a',30,4);return moss(c,p,N,.40-1.5*p[...,1])
def c_trcap(p,N,cv):
    q=bend(p,.10);u=np.clip((q[...,1]-.77)/.225,-.2,1);n=noise(p,7,2,3);c=mix(flat(p,'#d63a16'),flat(p,'#f4662a'),ss(.0,.8,u+.3*(n-.5)));c=mix(c,flat(p,'#8a1a10'),ss(.14,-.04,u)*.6);c=mix(c,flat(p,'#a82412'),ss(.55,.72,noise(p*A(1,.5,1),19,7,2))*.4);st=np.sin(ANG(q)*60)*ss(.30,.44,R2(q));c=c*(1-.10*ss(.2,.9,st))[...,None]
    un=(N[...,1]<-.2)&(q[...,1]<.80);c[un]=gills(q[un],N[un],'#ffe2b8','#b98650',64);return c
shroomr=dict(groups=dict(body=dict(parts=[('stem',tr_stem,c_trstem),('ring',tr_ring,c_foot('#fff0d2','#d9b98a')),('cap',tr_cap,c_trcap),('wart',tr_wart,c_wart)],lo=(-.5,-.09,-.5),hi=(.62,1.06,.5),h=.0115,tri=1500)))
# 하늘빛 등불버섯 무더기: 키가 다른 셋, 갓 테두리가 빛난다
LS=[((0,0,0),(.05,.86,-.02),.30,.24),((.17,0,.10),(.36,.55,.16),.20,.17),((-.16,0,.08),(-.33,.40,.14),.165,.14)]
def lp_stem(p):
    d=None
    for b,t,R,H in LS:
        m=((b[0]+t[0])/2+.35*(b[0]-t[0])*.4,t[1]*.5,(b[2]+t[2])/2);e=chain(p,[b,m,(t[0],t[1]+.02,t[2])],[R*.26,R*.15,R*.13],.04);d=e if d is None else smin(d,e,.04)
    return d
def lp_loc(p):
    ds=[];
    for b,t,R,H in LS:q=p-A(t[0],t[1]-H*.35,t[2]);ds.append((q,R,H))
    return ds
def lp_cap(p):
    d=None
    for q,R,H in lp_loc(p):
        y=q[...,1];a=ANG(q);r=R2(q)-.03*R*np.sin(a*7)*ss(.5*H,0,y);u=np.clip(y/H,0,1);W=R*np.sqrt(np.clip(1-u**2.2,0,1))+.10*R*ss(.12,.0,u);e=np.maximum((r-W)*.75,y-H);e=smax(e,-y,.02);e=smax(e,-ell(q,(0,-.01,0),(R*.84,H*.55,R*.84)),.02);d=e if d is None else np.minimum(d,e)
    return d
def c_lpcap(p,N,cv):
    best=None;c=np.zeros(p.shape,np.float32);g=np.zeros(p.shape[:-1],np.float32);D=np.stack([L(q/A(R,H,R)) for q,R,H in lp_loc(p)]);w=np.argmin(D,0)
    for i,(q,R,H) in enumerate(lp_loc(p)):
        m=w==i;
        if not m.any():continue
        s=q[m];y=s[:,1]/H;a=ANG(s);k=mix(flat(s,'#1c8fc0'),flat(s,'#8ff0ec'),ss(.95,.05,y));k=mix(k,flat(s,'#0f5a90'),ss(.7,1.,y)*.7);rib=.5+.5*np.cos(a*14);k=mix(k,flat(s,'#d6fffb'),ss(.75,1,rib)*ss(.9,.1,y)*.55);dt=noise(p[m],30,6,1);k=mix(k,flat(s,'#eafffd'),ss(.74,.82,dt)*.9)
        un=(N[m][:,1]<-.15);k[un]=gills(s[un],N[m][un],'#d2fff6','#3fc0c8',28);c[m]=k;g[m]=np.where(un,.75,ss(.35,.0,y)*.65+.12)
    return c,g
def c_lpstem(p,N,cv):c=fiber(p,'#dff6ee','#78b4b4',22,5);return moss(c,p,N,.34-2.6*p[...,1])
shroomb=dict(groups=dict(body=dict(parts=[('stem',lp_stem,c_lpstem),('cap',lp_cap,c_lpcap)],lo=(-.56,-.10,-.40),hi=(.62,1.10,.44),h=.011,tri=1500)))
# 이끼 낀 그루터기: 속이 패이고 뿌리가 뻗고 선반버섯이 붙는다
def st_wood(p):
    a=ANG(p);y=p[...,1];R=.40+.20*np.clip(1-y/.38,0,1)**2*(1+.55*np.sin(a*5+.6))+.022*np.sin(a*13+y*3)+.03*(noise(p,5,3,2)-.5);top=.80+.10*np.sin(a*2+.7)+.055*np.sin(a*5);d=(R2(p)-R)*.8;d=smax(d,(y-top)*.8,.03);return smax(d,-np.maximum(R2(p)-.27,.42-y),.03)
SH=[(.5,.52,.17),(.95,.38,.14),(.15,.30,.12),(3.6,.55,.18),(4.0,.36,.13),(2.4,.44,.14)]
def st_shelf(p):
    d=None
    for a,y,r in SH:e=smax(ell(p,(np.sin(a)*.42,y,np.cos(a)*.42),(r,r*.42,r)),y-.01-p[...,1],.015);d=e if d is None else np.minimum(d,e)
    return d
def c_st(p,N,cv):
    y=p[...,1];c=wood(p,'#7c5838','#4a3022',30);t=(N[...,1]>.55)&(R2(p)<.42)&(y>.5);ri=.5+.5*np.sin(R2(p)*150+3*noise(p,6,2,2));k=mix(flat(p,'#d9b078'),flat(p,'#9c6c3e'),ri);c[t]=k[t];i=R2(p)<.285;c[i]=c[i]*.5;return moss(c,p,N,.10*N[...,1]+.18*ss(.45,.0,y)-.02*i,8)
def c_shelf(p,N,cv):
    r=R2(p);s=.5+.5*np.sin((r+.05*noise(p,8,2,2))*95);c=mix(flat(p,'#f0a03c'),flat(p,'#b85a1e'),s);c=mix(c,flat(p,'#fff0cc'),ss(.53,.58,r)*.8);return np.where((N[...,1]<-.3)[...,None],flat(p,'#f6dfb4'),c)
stump=dict(groups=dict(body=dict(parts=[('wood',st_wood,c_st),('shelf',st_shelf,c_shelf)],lo=(-.76,-.06,-.76),hi=(.76,1.0,.76),h=.0145,tri=1200)))
# 밟으면 튀는 갓: 납작하고 폭신한 청록 갓에 크림 소용돌이
def bc_cap(p):
    r=R2(p);d=ell(p,(0,.30,0),(.98,.36,.98));d=smax(d,.16-p[...,1],.12);d=smin(d,tor(p,(0,.24,0),.92,.085),.08);return d-.045*np.exp(-((r-.0)/.35)**2)*-1
def bc_stem(p):return cone(p,(0,-.05,0),(0,.05,0),.42,.42)
def c_bc(p,N,cv):
    a=ANG(p);r=R2(p);s=np.sin(a*3+r*11);c=mix(flat(p,'#0f9f94'),flat(p,'#35d0b4'),ss(-.3,.6,noise(p,5,3,2)*2-1+.4));c=mix(c,flat(p,'#fff3cf'),ss(.25,.45,s)*(r<.90)*(N[...,1]>.05));c=mix(c,flat(p,'#0a6a68'),ss(.90,1.0,r)*.6);un=N[...,1]<-.35;c[un]=gills(p[un],N[un],'#fff0cf','#b99a68',60);d=np.abs(r-.90);return mix(c,flat(p,'#fffbe6'),ss(.022,.010,d)*(N[...,1]>-.2)*(np.sin(a*30)>-.2)*.9)
bcap=dict(groups=dict(body=dict(parts=[('cap',bc_cap,c_bc),('stem',bc_stem,c_lpstem)],lo=(-1.1,-.52,-1.1),hi=(1.1,.80,1.1),h=.02,tri=900)),S=512)
MODELS=dict(fmush=fmush,imush=imush,bmush=bmush,nyam=nyam,shroomr=shroomr,shroomb=shroomb,stump=stump,bcap=bcap)
