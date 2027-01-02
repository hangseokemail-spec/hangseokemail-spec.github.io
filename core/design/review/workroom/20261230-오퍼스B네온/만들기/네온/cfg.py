import numpy as np
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
tris=14000;pal=8;cx=817;split=819;fb=(.2,.7)
def shape(v):   # 막대처럼 길게 나온 꼬리는 눌러 두고, 동그란 꼬리를 새로 얹음
    x,y,z=v.T;k=(x<-.055)&(np.abs(y)<.12)&(z<-.2)&(z>-.42);return np.c_[np.where(k,-.055,x),y,z]
def extra(tm):
    m=tm.creation.icosphere(subdivisions=4,radius=.062);m.apply_translation([-.083,0,-.345]);return m,(240,240,250)
nofront=onT=lambda X,Y,Z:np.abs(np.sqrt((X+.083)**2+Y**2+(Z+.345)**2)-.0615)<.0045
neck=(-.135,-.085);headx=lambda X,Y,Z:1-ss(.185,.215,np.abs(Y))*(Z<-.075)
arm=((.17,-.14),(.36,-.17));armt=(-.08,.24);armr=.09;foret=(.28,.62);handt=(.62,.92);hipz=(-.22,-.36);earside=True
def legs(X,Y,Z,c): return (~onT(X,Y,Z))*ss(-.37,-.43,Z)*ss(.0,.05,np.abs(Y))*ss(-.05,-.02,X),ss(-.44,-.48,Z)
ears=lambda X,Y,Z:np.maximum(ss(.24,.33,Z)*ss(.04,.08,np.abs(Y)),ss(.17,.20,np.abs(Y))*(Z>.235))
def tail(X,Y,Z): o=np.zeros((len(X),4));o[:,0]=.6*onT(X,Y,Z);return o
J=dict(hip=(None,[.11,0,-.38]),body=('hip',[.11,0,-.32]),head=('body',[.12,0,-.11]),earL=('head',[.13,-.11,.23]),earR=('head',[.13,.11,.23]),
 armL=('body',[.14,-.175,-.14]),foreL=('armL',[.15,-.255,-.153]),handL=('foreL',[.155,-.32,-.163]),armR=('body',[.14,.175,-.14]),foreR=('armR',[.15,.255,-.153]),handR=('foreR',[.155,.32,-.163]),
 legL=('hip',[.11,-.10,-.395]),footL=('legL',[.12,-.11,-.465]),legR=('hip',[.11,.10,-.395]),footR=('legR',[.12,.11,-.465]),glasses=('head',[.36,0,.06]),tail0=('hip',[-.05,0,-.345]),tail1=('tail0',[-.08,0,-.345]),tail2=('tail1',[-.10,0,-.345]),tail3=('tail2',[-.12,0,-.345]))
eyes=[(672,713),(967,713)];er=(41,45);mouth=(819,783);ms=(210,160)
wipe=[[(744,768),(764,768),(806,776),(806,762),(832,762),(832,776),(874,768),(894,768),(896,790),(868,810),(770,810),(742,790)]]
browy=630;cheek=(607,784,1027,784);cr=(48,34);cc=[.98,.45,.44];brow=(52,42,92,255)
BL,PU=(52,60,104,255),(84,46,106,255);RD=(132,34,62,255);TG=(244,124,132,255)
def mouths(line,el,a):   # 가운데 (819,783), 왼쪽은 남색 오른쪽은 보라
    K=4
    def stem(d,p,q): line(d,[(p,q-25),(p,q-14),(p,q-2)],13,PU)
    def lip(d,p,q): line(d,[(p-64,q-7),(p-34,q+38),(p,q-4)],13,BL);line(d,[(p+64,q-7),(p+34,q+38),(p,q-4)],13,PU);stem(d,p,q)
    def rim(d,P,p):
        for x,z in P: el(d,x,z,4.6,4.6,BL if x<p else PU)
    def big(w,h):
        def f(d,p,q):
            t=np.linspace(0,1,90);y=q-6;P=[(p-w+2*w*u,y+5*np.sin(np.pi*u)) for u in t]+[(p+w*np.cos(np.pi*u),y+h*np.sin(np.pi*u)) for u in t]
            d.polygon([(x*K,z*K) for x,z in P],fill=RD);el(d,p,y+h*.72,w*.5,h*.24,TG);rim(d,P,p);stem(d,p,q)
        return f
    def yawn(d,p,q): t=np.linspace(0,2*np.pi,150);P=[(p+31*np.cos(u),q+28+37*np.sin(u)) for u in t];d.polygon([(x*K,z*K) for x,z in P],fill=RD);el(d,p,q+48,18,12,TG);rim(d,P,p);stem(d,p,q)
    def sad(d,p,q): t=np.linspace(0,1,70);rim(d,[(p-42+84*u,q+20-26*np.sin(np.pi*u)) for u in t],p);stem(d,p,q)
    return [lip,big(50,60),yawn,sad]
B,P_=np.array([140,198,223.]),np.array([203,166,220.])
def paint(V,N,c):
    X,Y,Z=V.T;up=(1+0*N[:,2])[:,None];k=ss(.000,.008,Y)[:,None];t=(B*(1-k)+P_*k)
    q=onT(X,Y,Z)[:,None];t=np.where(q,t*.35+np.array([250,248,252.])*.65,t);return t*up
def back(over,G,tufts,xx,yy,cv2):
    k=np.clip((xx-cx)/2.5+.5,0,1)[...,None];T=B*(1-k)+P_*k;over(T,np.ones_like(xx))
    over(T*.4+255*.6,.42*G(cx-20,610,210,130)+.28*G(cx,1090,170,70))
    # 등에 붙인 반짝이 별 둘
    def star(x,y,r):
        u,v=np.abs(xx-x)/r,np.abs(yy-y)/r;f=(u+1e-6)**.58+(v+1e-6)**.58;m=np.clip((1.06-f)*r/5,0,1);s=cv2.GaussianBlur(np.roll(m,(7,3),(0,1)),(0,0),6);over((70,56,110),.35*s)
        sh=np.clip(((xx-x)+(yy-y))/r*.5+.5,0,1)[...,None];over(np.array([255,238,158.])*(1-sh)+np.array([246,196,84.])*sh,m)
    star(cx-8,1046,106);star(cx+94,990,48)
    r=np.hypot(xx-812,yy-1281);on=np.clip((74-r)/2.5,0,1);over(T*.7,.5*np.clip((106-r)/22,0,1)*(yy>1260));over(T*.30+np.array([252,250,254.])*.70,on)
    for i in range(24): a=i*2.399;R=12.5*np.sqrt(i+.5);x,y=812+R*np.cos(a),1281+R*np.sin(a);over(T*.75,.34*np.clip((3.2-np.abs(np.hypot(xx-x,yy-y)-14))/3,0,1)*(yy>y)*on)

dark=lambda xx,yy:np.where(((xx-cx)>0)[...,None],np.array([54,20,86.]),np.array([6,52,92.]))
