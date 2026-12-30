from gen import *
def shape(v): return polish(chop(v,-.36,-.17,.10),-.01,.22,.03)   # 잘못 뻗은 막대를 누르고 뒤통수를 폄
flat=lambda v:(v[:,2]>.335)&(v[:,0]<.25)   # 모자 윗면
tris=8000;pal=9;cx=797;proj=1;fb=(.25,.7)
neck=(-2,-1.9);headx=lambda X,Y,Z:ss(-.05,.01,Z)
arm=((.235,-.06),(.42,-.115));armt=(-.08,.28);armr=.10;foret=(.30,.62);handt=(.70,.88);hipz=(-.24,-.38);earside=False
def legs(X,Y,Z,c): return ss(-.385,-.43,Z)*ss(.0,.05,np.abs(Y)),ss(-.44,-.475,Z)
ears=lambda X,Y,Z:0*Z
tail=none
J=joints([.12,0,-.36],[.12,0,-.28],[.12,0,-.02],[.08,.2,.27],[.15,.24,-.061],[.155,.33,-.088],[.16,.39,-.106],[.12,.12,-.39],[.12,.12,-.455],[.38,0,.14],[-.08,0,-.32])
eyes=[(655,601),(940,601)];er=(38,45);mouth=(798,660);ms=(210,170);wipe=[[(728,632),(868,632),(872,664),(834,692),(762,692),(724,664)]]
browy=522;cheek=(595,675,997,675);cr=(52,42);cc=[1.,.62,.56];brow=(140,34,78,255)
mouths=simple(56,(66,20,36,255),(130,30,56,255),(248,128,140,255),13,28)
F,H,B,D=map(np.array,([232,104,154.],[58,60,92.],[150,92,48.],[38,40,54.]))
seam=lambda xx:418-105*(np.abs(xx-797)/285)**2.2   # 뒤에서 본 모자 아랫선
band=lambda xx,yy:yy-(850+(xx-545)*.60)            # 등을 가로지르는 가방끈의 가운데
def paint(V,N,c,p):
    X,Y,Z=V.T;m=c.mean(1).clip(20);q=(c[:,0]-c[:,2])/m;h=ss(.08,-.06,q)*(Z>.2);b=ss(.62,.8,q)*((Y>.12)&(Z<-.1)&(Z>-.36)&(X>.0)&(np.abs(Y)<.33));h,b=h[:,None],b[:,None];o=F*(1-b)+B*b;return o*(1-h)+H*h
def back(over,G,tufts,xx,yy,cv2):
    w=(np.abs(xx-797)<300);e=seam(xx);over(H,np.clip((e-yy)/2.5,0,1)*w*(yy>120))
    over(D,np.clip((e-yy)/2.5,0,1)*np.clip((yy-e+52)/2.5,0,1)*w);over((92,95,132),.75*np.exp(-((yy-e+57)/5)**2)*w);over((16,18,30),.6*np.exp(-((yy-e+47)/5)**2)*w);over((74,77,100),.7*np.exp(-((yy-e+27)/6)**2)*w)   # 모자 띠와 테두리
    over((104,110,152),.5*G(770,225,170,45));over((140,40,84),.5*np.exp(-((yy-e-12)/13)**2)*w*(yy>e))
    d=band(xx,yy)/1.166;on=(xx>505)*(xx<1130)*(yy>815)
    over((130,34,78),.45*np.clip((40-np.abs(d-9))/14,0,1)*on);over(np.stack([k*(1-.14*np.clip(d/24,-1,1)) for k in B],-1),np.clip((25-np.abs(d))/2.5,0,1)*on)
    over((206,150,100),.7*np.clip((2.4-np.abs(np.abs(d)-17))/1.5,0,1)*(((xx*.86+yy*.51)%22)<13)*on)   # 가방끈과 박음질
    r=np.hypot((xx-797)/62,(yy-1235)/56);on=np.clip((1-r)*24,0,1);over((118,26,66),.45*np.clip((1.22-np.hypot((xx-797)/62,(yy-1246)/56))*3.5,0,1));over(np.stack([k+30*np.clip(1-np.hypot((xx-780)/60,(yy-1212)/50),0,1) for k in F],-1),on)   # 짧은 꼬리
dark=lambda xx,yy:np.where((yy<seam(xx))[...,None],np.float32([14,16,34]),np.float32([140,30,80]))
