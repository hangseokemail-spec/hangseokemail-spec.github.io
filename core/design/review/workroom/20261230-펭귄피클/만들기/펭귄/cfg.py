import numpy as np
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
tris=12000
def shape(v):   # 너무 길게 나온 꼬리를 줄임
    x,z=v[:,0],v[:,2];k=(x<-.15)&(z<-.15);v[:,0]=np.where(k,-.15+(x+.15)*.32,x);v[:,2]=np.where(k,z-(z+.33)*.25*np.clip((-.15-x)/.1,0,1),z);return v
neck=(-.03,.04);arm=((.205,-.045),(.50,-.105));armt=(-.03,.16);armr=.085;foret=(.25,.55);handt=(.6,.85);hipz=(-.2,-.36);earside=False
def legs(X,Y,Z,c):
    f=ss(20,70,c[:,0]-c[:,2])*(Z<-.38);return np.maximum(f,ss(-.41,-.47,Z)*ss(.05,.1,np.abs(Y))),ss(-.42,-.47,Z)
ears=lambda X,Y,Z:ss(.335,.36,Z)
def tail(X,Y,Z): k=ss(-.13,-.19,X)*ss(-.12,-.2,Z);o=np.zeros((len(X),4));o[:,0]=k;return o
J=dict(hip=(None,[.11,0,-.36]),body=('hip',[.11,0,-.32]),head=('body',[.12,0,.0]),earL=('head',[.18,-.001,.335]),earR=('head',[.18,.001,.335]),
 armL=('body',[.12,-.205,-.045]),foreL=('armL',[.12,-.32,-.066]),handL=('foreL',[.12,-.425,-.09]),armR=('body',[.12,.205,-.045]),foreR=('armR',[.12,.32,-.066]),handR=('foreR',[.12,.425,-.09]),
 legL=('hip',[.12,-.12,-.40]),footL=('legL',[.12,-.12,-.455]),legR=('hip',[.12,.12,-.40]),footR=('legR',[.12,.12,-.455]),glasses=('head',[.35,0,.17]),tail0=('hip',[-.12,0,-.33]),tail1=('tail0',[-.16,0,-.32]),tail2=('tail1',[-.19,0,-.31]),tail3=('tail2',[-.21,0,-.30]))
eyes=[(650,642),(938,642)];er=(39,43);mouth=(795,720)
browy=575;cheek=(592,735,998,735);cr=(48,32);cc=[.95,.42,.36];ms=(240,220);mouth=(795,745)
OR=(250,178,38,255);OD=(222,140,20,255);RD=(128,34,30,255)
def mouths(line,el,a):   # 다문 부리는 그림 그대로, 벌린 부리는 아래 부리를 더 그림
    def op(h):
        def f(d,p,q):
            y=q-28;el(d,p,y+h*.45,62,h*.62+14,OD);el(d,p,y+h*.42,54,h*.55+8,RD);el(d,p,y+h*.78,32,h*.24,(236,110,104,255))
            K=4;P=[(p-80,y+2)]
            t=np.linspace(0,1,40);up=[(p-80+160*u,y+4-50*np.sin(np.pi*u)**.8) for u in t];dn=[(p+80-160*u,y+4+16*np.sin(np.pi*u)) for u in t]
            d.polygon([(x*K,z*K) for x,z in up+dn],fill=OR);line(d,[(p-74,y+5),(p,y+34),(p+74,y+5)],5,OD);line(d,[(p-34,y-20),(p,y-38),(p+30,y-24)],9,(255,206,92,255))
        return f
    return [None,op(48),op(82),None]
avoid=[[(580,672),(720,672),(720,720),(580,720)],[(870,672),(1010,672),(1010,720),(870,720)]]
pal=8
def paint(V,N,c):   # 날개 밑과 발바닥은 그늘에서 뽑혀 잿빛이 되니 제 색으로
    X,Y,Z=V.T;up=(.94+.06*N[:,2])[:,None];te=np.median(c[(X<-.03)&(Z>-.3)&(N[:,2]>-.3)],0)*1.05
    k=ss(.24,.27,np.abs(Y))[:,None]*((Z<-.005)&(Z>-.2))[:,None];c=c*(1-k)+te*up*k
    f=((np.abs(np.abs(Y)-.125)<.075)&(Z<-.468)&(X>.03))[:,None];c=np.where(f,np.array([240,166,30.])*up,c)
    b=((X<.05)&(np.abs(Y)<.22)&(Z<.31)&(Z>-.45))[:,None]*.6;return c*(1-b)+te*up*b
cx=790
def back(over,G,tufts,xx,yy,cv2):
    dk=(18,92,86);over((132,220,204),.30*np.clip((yy-425)/20,0,1)*np.clip((1345-yy)/20,0,1));over(dk,.34*G(790,822,330,46)+.20*G(790,1300,300,80)+.10*G(790,560,60,120)*0);over((170,238,222),.30*G(790,470,210,110)+.16*G(790,980,190,150))
    L=[(790+(i-(n-1)/2)*96,y,42,38) for y,n in[(890,2),(962,3),(1034,4),(1106,3),(1178,2)] for i in range(n)]+[(790+(i-(n-1)/2)*90,y,36,34) for y,n in[(455,2),(520,3)] for i in range(n)]
    tufts(L,(22,104,96),.24,4)
    c=636+18*(1-((xx-790)/330)**2);d=np.abs(yy-c);w=34;m=np.clip((w-d)/2.5,0,1)*(np.abs(xx-790)<345);over((14,80,76),.45*np.clip((w+16-np.abs(yy-c-7))/14,0,1)*(np.abs(xx-790)<345))   # 고글 띠
    t=(yy-c)/w;L_=196+34*np.clip(-t+.1,-1,1)-26*np.exp(-((np.abs(t)-.72)/.09)**2);rgb=np.stack([L_*.97,L_*.985,L_*1.02],-1);al=m[...,None];over(rgb,m)
    q=np.maximum(np.abs(xx-790)/62,np.abs(yy-c)/44);b=np.clip((1-(np.abs((xx-790)/62)**6+np.abs((yy-c)/44)**6))*8,0,1);over((150,158,168),b);b=np.clip((1-(np.abs((xx-790)/50)**6+np.abs((yy-c)/32)**6))*8,0,1);over((104,206,196),b);over((205,250,242),.6*G(774,642,22,9)*b)
