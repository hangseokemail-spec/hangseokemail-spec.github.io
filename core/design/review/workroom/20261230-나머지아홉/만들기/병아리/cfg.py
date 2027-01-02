from gen import *
def pre(v): return dent(v,.085,.30,.115)
def fixn(V,N):   # 메운 자리는 벽이 접혀 방향이 뒤집히니 둥근 이마의 방향으로
    k=ss(1.2,.95,np.hypot(V[:,1]-.085,V[:,2]-.30)/.115)*(V[:,0]>.1);n=(V-[.14,0,.13])/np.array([.25,.28,.30])**2;n/=np.linalg.norm(n,axis=1,keepdims=True);n=N*(1-k[:,None])+n*k[:,None];return n/np.linalg.norm(n,axis=1,keepdims=True).clip(1e-9)
def shape(v): return polish(chop(v,-.355,-.185,.095),.10,.36,.03)
tris=8000;pal=9;cx=797;proj=1;fb=(.25,.7)
neck=(-2,-1.9);headx=lambda X,Y,Z:ss(-.045,.005,Z-.10*ss(.12,-.05,X))
arm=((.265,-.062),(.475,-.125));armt=(.0,.25);armr=.085;foret=(.30,.62);handt=(.70,.88);hipz=(-.22,-.37);earside=False
def legs(X,Y,Z,c): return ss(-.385,-.415,Z)*ss(.0,.05,np.abs(Y-.018)),ss(-.44,-.47,Z)
ears=lambda X,Y,Z:0*Z
tail=none
J=joints([.13,0,-.36],[.13,0,-.28],[.14,0,-.01],[.15,.01,.42],[.13,.265,-.062],[.135,.36,-.091],[.14,.425,-.11],[.13,.13,-.40],[.135,.13,-.46],[.42,0,.17],[-.1,0,-.32])
eyes=[(647,578),(962,578)];er=(41,47);mouth=(804,684);ms=(250,230)
browy=506;cheek=(567,662,1048,662);cr=(56,42);cc=[.97,.50,.30];brow=(150,104,24,255)
OR=(246,152,52,255);OD=(208,106,26,255);RD=(134,34,30,255)
def mouths(line,el,a):   # 다문 부리는 그림 그대로, 벌린 부리는 아래 부리를 더 그림
    def op(h):
        def f(d,p,q):
            y=q-28;K=4;el(d,p,y+h*.45,67,h*.62+16,OD);el(d,p,y+h*.42,57,h*.55+8,RD);el(d,p,y+h*.78,34,h*.24,(238,112,104,255));t=np.linspace(0,1,40)
            up=[(p-89+178*u,y+2-78*np.sin(np.pi*u)**1.15) for u in t];dn=[(p+89-178*u,y+2+16*np.sin(np.pi*u)) for u in t]
            d.polygon([(x*K,z*K) for x,z in up+dn],fill=OR);line(d,[(p-82,y+4),(p,y+33),(p+82,y+4)],5,OD);line(d,[(p-30,y-42),(p,y-62),(p+26,y-46)],10,(255,190,96,255))
        return f
    return [None,op(48),op(82),None]
F,R,O,D=map(np.array,([248,210,96.],[204,58,62.],[240,146,44.],[150,34,40.]))
top=lambda xx:694+100*(np.abs(xx-797)/335)**2.4
bot=lambda xx:1128-70*(np.abs(xx-797)/335)**3
def paint(V,N,c,p):
    X,Y,Z=V.T;q=(c[:,0]-c[:,1])/c.mean(1).clip(20);r=np.maximum(ss(.7,.95,q)*(Z<.09)*(Z>-.30),(X<-.12)*(Z>-.235)*(Z<.0))[:,None];o=F*(1-r)+R*r;l=ss(-.402,-.408,Z)[:,None];return o*(1-l)+O*l
def back(over,G,tufts,xx,yy,cv2):
    w=np.abs(xx-797);a,b=top(xx),bot(xx);m=np.clip((yy-a)/2.5,0,1)*np.clip((b-yy)/2.5,0,1)*(w<345)
    over((255,236,160),.4*G(770,430,210,130));over((176,120,20),.4*np.exp(-((yy-a+12)/14)**2)*(w<330)*(yy<a)+.45*np.exp(-((yy-b-12)/14)**2)*(w<320)*(yy>b));over(R,m)
    over((246,128,124),.45*np.exp(-((yy-a-26)/12)**2)*m+.3*G(730,820,170,50)*m)
    f=930-26*(w/335)**2;over(D,.75*np.exp(-((yy-f)/6)**2)*m+.35*np.exp(-((yy-f-16)/13)**2)*m*(yy>f));over((240,120,116),.55*np.exp(-((yy-f+13)/6)**2)*m)   # 덮개
    q=((w/170)**6+(np.abs(yy-1030)/62)**6);k=np.clip((1-q)*5,0,1)*m;over(D,.6*np.exp(-((q-1.1)/.35)**2)*m);over((214,68,70),k);over((246,132,126),.45*np.exp(-((yy-984)/7)**2)*k)   # 주머니
    for x,y,hh in((797,936,58),): k=np.clip((30-np.abs(xx-x))/2.5,0,1)*np.clip((hh-np.abs(yy-y))/2.5,0,1);over(D,.5*np.clip((38-np.abs(xx-x))/8,0,1)*np.clip((hh+10-np.abs(yy-y))/8,0,1));over((250,206,96),k);over((168,112,30),np.clip((15-np.abs(xx-x))/2.5,0,1)*np.clip((12-np.abs(yy-y-20))/2.5,0,1))   # 노란 잠금 끈
    r=np.hypot((xx-797)/62,(yy-735)/34);over(D,.8*np.exp(-((r-1)/.17)**2)*(yy<742)*(yy>a+2))   # 손잡이
def dark(xx,yy): return np.where(((yy>top(xx))&(yy<bot(xx))&(np.abs(xx-797)<345))[...,None],np.float32([92,14,22]),np.float32([176,112,10]))
