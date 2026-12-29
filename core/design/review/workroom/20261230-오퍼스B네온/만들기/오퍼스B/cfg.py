import numpy as np,os,cv2 as cv
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
tris=14000;pal=10;proj=1;fb=(.28,.72);cx=793
def extra(tm):   # 동그란 꼬리
    m=tm.creation.icosphere(subdivisions=4,radius=.062);m.apply_translation([-.012,0,-.385]);return m,(250,222,160)
neck=(-.135,-.085);headx=lambda X,Y,Z:1-ss(.19,.225,np.abs(Y))*(Z<-.035)
arm=((.185,-.15),(.345,-.105));armt=(-.12,.22);armr=.09;foret=(.28,.62);handt=(.62,.92);hipz=(-.20,-.32);earside=True
def legs(X,Y,Z,c): return (~onT(X,Y,Z))*ss(-.36,-.42,Z)*ss(.0,.05,np.abs(Y))*(1-ss(.0,-.03,X)*ss(.09,.06,np.abs(Y))),ss(-.42,-.46,Z)
ears=lambda X,Y,Z:ss(.27,.36,Z)*ss(.07,.10,np.abs(Y))
nofront=onT=lambda X,Y,Z:np.abs(np.sqrt((X+.012)**2+Y**2+(Z+.385)**2)-.0615)<.0045
def tail(X,Y,Z): o=np.zeros((len(X),4));o[:,0]=.6*onT(X,Y,Z);return o
J=dict(hip=(None,[.16,0,-.36]),body=('hip',[.15,0,-.30]),head=('body',[.14,0,-.11]),earL=('head',[.13,-.13,.29]),earR=('head',[.13,.13,.29]),
 armL=('body',[.12,-.19,-.148]),foreL=('armL',[.12,-.262,-.128]),handL=('foreL',[.12,-.315,-.113]),armR=('body',[.12,.19,-.148]),foreR=('armR',[.12,.262,-.128]),handR=('foreR',[.12,.315,-.113]),
 legL=('hip',[.18,-.10,-.38]),footL=('legL',[.19,-.10,-.44]),legR=('hip',[.18,.10,-.38]),footR=('legR',[.19,.10,-.44]),glasses=('head',[.37,0,.06]),tail0=('hip',[.02,0,-.385]),tail1=('tail0',[-.02,0,-.385]),tail2=('tail1',[-.04,0,-.385]),tail3=('tail2',[-.06,0,-.385]))
eyes=[(654,740),(921,740)];er=(37,41);mouth=(788,810);ms=(200,150)
wipe=[[(716,790),(774,794),(777,784),(799,784),(802,794),(860,790),(864,815),(832,834),(746,834),(712,815)]]
browy=655;cheek=(593,806,985,806);cr=(46,32);cc=[.95,.42,.36];brow=(92,52,24,255)
BK=(112,64,36,255);RD=(128,36,34,255);TG=(238,116,108,255)
def mouths(line,el,a):   # 가운데 (788,810), 코 밑은 y-24
    K=4;stem=lambda d,p,q,y=0:line(d,[(p,q-24),(p,q-14),(p,q-4+y)],12,BK)
    def lip(d,p,q): stem(d,p,q);line(d,[(p-61,q-9),(p-32,q+36),(p,q-6)],12,BK);line(d,[(p+61,q-9),(p+32,q+36),(p,q-6)],12,BK)
    def big(w,h):
        def f(d,p,q):
            t=np.linspace(0,1,50);y=q-8;P=[(p-w+2*w*u,y+5*np.sin(np.pi*u)) for u in t]+[(p+w*np.cos(np.pi*u),y+h*np.sin(np.pi*u)) for u in t]
            d.polygon([(x*K,z*K) for x,z in P],fill=RD);el(d,p,y+h*.72,w*.5,h*.24,TG)
            for x,z in P: el(d,x,z,4.2,4.2,BK)
            stem(d,p,q)
        return f
    def yawn(d,p,q): stem(d,p,q);el(d,p,q+26,34,40,BK);el(d,p,q+26,28,34,RD);el(d,p,q+46,18,12,TG)
    return [lip,big(48,58),yawn,lambda d,p,q:(stem(d,p,q),line(d,[(p-40,q+18),(p,q-20),(p+40,q+18)],12,BK))]
FUR=np.array([226,168,82.]);HAT=np.array([244,190,42.]);BELT=np.array([134,88,58.])
def paint(V,N,c,p):
    X,Y,Z=V.T;px,py=p.T;up=(.93+.06*N[:,2]-.07*N[:,0].clip(-1,1)**1*0+.05*(-N[:,0]).clip(0,1))[:,None];u=(px-793)/300
    b=ss(.30,.15,X)[:,None]*(1-((np.abs(Y)>.185)&(Z<-.17)&(Z>-.44)&(X>.05)))[:,None]
    hat=((Z>.107+.13*(X+.08))&(Z<np.maximum(.255,.118+.243*np.sqrt((1-(Y/.215)**2).clip(0)))))
    bz=-.316+.033*ss(.08,.34,X);belt=(np.abs(Z-bz)<.024)&(np.hypot(X+.012,Y)>.07);t=np.where(hat[:,None],HAT,np.where(belt[:,None],BELT,FUR))*up
    k=onT(X,Y,Z);b=np.where(hat[:,None],1,b);t=np.where(k[:,None],np.array([252,232,186.])*up,t);b=np.where(k[:,None],1,b);return c*(1-b)+t*b
def cut(x0,y0,x1,y1,poly,sure):   # 앞그림의 공구를 오려 뒤에 붙임
    a=cv.imread('src.png');r=a[y0:y1,x0:x1].copy();h=cv.cvtColor(r,cv.COLOR_BGR2HSV).astype(int);H,S,V=h[...,0],h[...,1],h[...,2]
    p=np.zeros(H.shape,np.uint8);cv.fillPoly(p,[np.array(poly,np.int32)-[x0,y0]],1)
    bg=((H>=13)&(H<=24)&(S>120)&(V>150))|((S<30)&(V>225));m=np.where(p==0,0,np.where(bg,2,3)).astype(np.uint8);k=np.zeros_like(p);cv.fillPoly(k,[np.array(sure,np.int32)-[x0,y0]],1)
    b,f=np.zeros((1,65)),np.zeros((1,65));cv.grabCut(r,m,None,b,f,6,cv.GC_INIT_WITH_MASK);m=((m==1)|(m==3)|(k==1)).astype(np.uint8)
    m=cv.morphologyEx(m,cv.MORPH_CLOSE,np.ones((5,5)));n,l,st,_=cv.connectedComponentsWithStats(m);m=np.isin(l,1+np.nonzero(st[1:,4]>400)[0]).astype(np.float32);m=cv.GaussianBlur(cv.erode(m,np.ones((3,3))),(0,0),1.1);return r[...,::-1].astype(np.float32),m
def back(over,G,tufts,xx,yy,cv2):
    def put(rm,x,y,s=1.,flip=False):
        r,m=rm
        if flip: r,m=r[:,::-1],m[:,::-1]
        w,h=int(r.shape[1]*s),int(r.shape[0]*s);R=np.zeros((1600,1600,3),np.float32);M=np.zeros((1600,1600),np.float32);R[y:y+h,x:x+w]=cv2.resize(r,(w,h));M[y:y+h,x:x+w]=cv2.resize(m,(w,h));over((96,54,20),.4*cv2.GaussianBlur(np.roll(M,(9,-5),(0,1)),(0,0),7));over(R,M)
    u=(xx-793)/300;brim=690-44*u**2;dk=(120,66,16)
    over(dk,.30*G(793,1000,240,40)+.22*G(793,1370,260,50));over((255,226,160),.28*G(793,840,200,90)+.2*G(793,1090,170,70))
    # 안전모: 가운데 등줄과 양옆 골, 챙
    hat=np.clip((brim-yy)/2.5,0,1)*np.clip((yy-352)/10,0,1)*(np.abs(xx-793)<275);A=np.clip((yy-350)/300,0,1)
    ear=1-np.clip((np.abs(xx-793)-(85+.62*(yy-370).clip(0)))/6,0,1)
    for sg in(-1,1):
        for w0,w1,k in((44,64,1.),(128,186,.55)):
            c=793+sg*(w0+(w1-w0)*A**.8);d=(xx-c)*sg;f=hat*ear*np.clip((yy-(362 if w0<50 else 415))/24,0,1)*np.clip((brim-52-yy)/14,0,1)
            over((176,112,8),k*.62*np.exp(-((d-5)/7)**2)*f);over((255,236,140),k*.6*np.exp(-((d+8)/7)**2)*f)
    over((255,232,120),.45*G(740,470,50,70)*hat*ear)
    e=yy-(brim-46);over((168,104,6),.55*np.exp(-(e/7)**2)*hat);over((255,230,110),.65*np.exp(-((e-15)/7)**2)*hat);over((150,88,10),.55*np.exp(-((yy-brim-7)/11)**2)*(np.abs(xx-793)<272)*(yy>brim))
    # 허리띠와 박음질, 공구 주머니, 렌치
    c=1200+48*((xx-793)/260)**2;d=yy-c;on=(np.abs(xx-793)<262);over((90,48,18),.45*np.clip((40-np.abs(d-8))/12,0,1)*on);L=1-.16*np.clip(d/28,-1,1)
    over(np.stack([142*L,94*L,62*L],-1),np.clip((29-np.abs(d))/2.5,0,1)*on);over((206,158,112),.7*np.clip((2.4-np.abs(np.abs(d)-20))/1.5,0,1)*((xx%22)<13)*on)
    put(cut(880,1110,1075,1390,[(886,1112),(970,1112),(1000,1116),(1070,1118),(1070,1200),(1066,1375),(960,1388),(900,1370),(896,1230)],[(903,1234),(966,1232),(972,1262),(1058,1252),(1060,1270),(1058,1345),(1035,1368),(945,1378),(915,1365),(904,1310)]),556,1112,.92);put(cut(596,1150,684,1398,[(622,1152),(666,1152),(668,1226),(676,1232),(676,1290),(662,1296),(662,1396),(606,1396),(618,1290),(603,1288),(603,1232),(622,1226)],[(607,1234),(622,1232),(626,1165),(646,1158),(662,1168),(660,1231),(669,1231),(670,1282),(655,1286),(653,1385),(635,1391),(615,1385),(622,1286),(609,1286)]),925,1128,.95)
    # 동그란 꼬리
    r=np.hypot(xx-793,yy-1277);on=np.clip((67-r)/2.5,0,1);q=np.clip(1-((xx-775)**2+(yy-1255)**2)/110**2,0,1)[...,None];over(np.array([232,200,140.])+q*np.array([22,36,64.]),on)
    for i in range(26): a=i*2.399;R=11*np.sqrt(i+.5);x,y=793+R*np.cos(a),1277+R*np.sin(a);over((206,168,104),.34*np.clip((3.2-np.abs(np.hypot(xx-x,yy-y)-13))/3,0,1)*(yy>y)*on)
