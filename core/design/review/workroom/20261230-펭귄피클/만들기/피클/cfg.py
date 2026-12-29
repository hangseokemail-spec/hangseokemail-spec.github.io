import numpy as np
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
tris=13000;pal=9
neck=(-.04,.17);arm=((.215,-.045),(.395,-.075));armt=(-.10,.28);armr=.085;foret=(.28,.6);handt=(.6,.9);hipz=(-.16,-.34);earside=False
armx=lambda X:ss(-.03,.02,X)
def legs(X,Y,Z,c): return ss(-.30,-.38,Z)*ss(.0,.05,np.abs(Y)),ss(-.38,-.45,Z)
ears=lambda X,Y,Z:0*Z
def tail(X,Y,Z): return np.zeros((len(X),4))
J=dict(hip=(None,[.03,0,-.32]),body=('hip',[.03,0,-.26]),head=('body',[.02,0,.05]),earL=('head',[.0,-.001,.3]),earR=('head',[.0,.001,.3]),
 armL=('body',[.08,-.235,-.048]),foreL=('armL',[.08,-.29,-.058]),handL=('foreL',[.08,-.345,-.067]),armR=('body',[.08,.235,-.048]),foreR=('armR',[.08,.29,-.058]),handR=('foreR',[.08,.345,-.067]),
 legL=('hip',[.075,-.105,-.33]),footL=('legL',[.075,-.105,-.42]),legR=('hip',[.075,.105,-.33]),footR=('legR',[.075,.105,-.42]),glasses=('head',[.2,0,.15]),tail0=('hip',[-.1,0,-.3]),tail1=('tail0',[-.12,0,-.3]),tail2=('tail1',[-.14,0,-.3]),tail3=('tail2',[-.16,0,-.3]))
eyes=[(665,575),(925,575)];er=(37,42);mouth=(794,640);ms=(220,150);wipe=[[(728,600),(862,600),(866,625),(840,662),(794,672),(748,662),(722,625)]]
browy=508;cheek=(616,644,971,642);cr=(46,34);cc=[.95,.38,.34];brow=(44,70,20,255)
BK=(26,28,28,255);RD=(120,32,28,255)
def mouths(line,el,a):   # 가운데가 (794,640)
    K=4
    def big(w,h,top):
        def f(d,p,q):
            t=np.linspace(0,1,50);y=q-top;up=[(p-w+2*w*u,y+7*np.sin(np.pi*u)) for u in t];dn=[(p+w*np.cos(np.pi*u),y+h*np.sin(np.pi*u)) for u in t]
            d.polygon([(x*K,z*K) for x,z in up+dn],fill=RD);el(d,p,y+h*.72,w*.52,h*.24,(234,108,100,255));
            for P in([(p-w,y),(p,y+13),(p+w,y)],): line(d,P,8,BK)
            pts=[(x,z) for x,z in dn]
            for x,z in pts: el(d,x,z,3.4,3.4,BK)
        return f
    def yawn(d,p,q): el(d,p,q+8,36,48,BK);el(d,p,q+8,30,42,RD);el(d,p,q+34,20,14,(234,108,100,255))
    return [lambda d,p,q:line(d,[(p-50,q-21),(p,q+20),(p+50,q-21)],12,BK),big(56,66,26),yawn,lambda d,p,q:line(d,[(p-34,q+8),(p,q-20),(p+34,q+8)],11,BK)]
