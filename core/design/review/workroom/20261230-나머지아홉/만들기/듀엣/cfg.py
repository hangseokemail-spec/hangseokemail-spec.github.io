from gen import *
def shape(v): return chop(v,-.39,-.21,.085)
def extra(tm): m=tm.creation.icosphere(subdivisions=4,radius=.058);m.apply_translation([-.036,0,-.30]);return m,(250,226,170)
tris=8000;pal=9;cx=803;proj=1;fb=(.25,.7)
onT=nofront=lambda X,Y,Z:np.abs(np.sqrt((X+.036)**2+Y**2+(Z+.30)**2)-.0575)<.0045
neck=(-2,-1.9);headx=lambda X,Y,Z:ss(-.085,-.03,Z)
arm=((.18,-.085),(.35,-.185));armt=(-.10,.26);armr=.09;foret=(.30,.62);handt=(.68,.9);hipz=(-.22,-.35);earside=True
def legs(X,Y,Z,c): return (~onT(X,Y,Z))*ss(-.39,-.435,Z)*ss(.0,.05,np.abs(Y)),ss(-.445,-.475,Z)
ears=lambda X,Y,Z:ss(.30,.37,Z)*ss(.05,.08,np.abs(Y))
def tail(X,Y,Z): o=np.zeros((len(X),4));o[:,0]=.7*onT(X,Y,Z);return o
J=joints([.14,0,-.37],[.14,0,-.30],[.14,0,-.06],[.13,.12,.31],[.13,.185,-.088],[.13,.26,-.132],[.13,.315,-.165],[.15,.10,-.395],[.155,.10,-.46],[.38,0,.12],[-.03,0,-.30])
eyes=[(661,637),(951,637)];er=(39,46);mouth=(807,712);ms=(210,170);wipe=[[(732,692),(792,700),(796,684),(818,684),(822,700),(881,692),(886,722),(850,742),(764,742),(728,722)]]
browy=574;cheek=(599,714,1014,714);cr=(47,42);cc=[.93,.5,.45];brow=(96,54,24,255)
mouths=simple(64,(108,58,30,255),(128,36,34,255),(238,116,108,255),11,30,nose=28)
F,B,T=map(np.array,([226,172,88.],[236,226,200.],[250,228,176.]))
low=lambda xx:622-46*(np.abs(xx-803)/330)**2.2
def paint(V,N,c,p):
    X,Y,Z=V.T;b=ss(.62,.42,(c[:,0]-c[:,2])/c.mean(1).clip(20))*(Z>.11)*(Z<.30);k=onT(X,Y,Z)[:,None];b=b[:,None];o=F*(1-b)+B*b;return np.where(k,T,o)
def back(over,G,tufts,xx,yy,cv2):
    w=np.abs(xx-803)<340;b=low(xx);a=b-112;m=np.clip((yy-a)/2.5,0,1)*np.clip((b-yy)/2.5,0,1)*w
    over((130,78,26),.5*np.exp(-((yy-b-10)/12)**2)*w*(yy>b)+.3*np.exp(-((yy-a+8)/10)**2)*w*(yy<a));over(B,m);over((176,158,120),.45*np.exp(-((yy-a-40)/6)**2)*m+.4*np.exp(-((yy-b+34)/5)**2)*m);over((255,250,236),.5*np.exp(-((yy-a-22)/9)**2)*m+.5*np.exp(-((yy-b+58)/11)**2)*m)
    def blob(P,c,sh=1):   # 천 조각: 그림자, 바탕, 가운데 빛
        q=np.zeros((1600,1600),np.float32);cv2.fillPoly(q,[np.array(P,np.int32)],1.);q=cv2.GaussianBlur(q,(0,0),7);q=np.clip((q-.5)*5+.5,0,1);over((112,66,22),.5*sh*cv2.GaussianBlur(np.roll(q,(12,3),(0,1)),(0,0),9));over(c,q);e=cv2.GaussianBlur(q,(0,0),12);over((168,148,108),q*np.clip(1.15-e*1.3,0,.4))
    blob([(772,590),(716,752),(672,742),(664,800),(752,822),(816,600)],B);blob([(796,590),(836,780),(880,762),(916,806),(846,850),(840,600)],B)   # 묶고 남은 두 끝
    blob([(800,570),(676,488),(640,560),(672,640),(800,600)],B);blob([(806,570),(930,488),(966,560),(934,640),(806,600)],B);blob([(770,540),(836,540),(844,612),(764,612)],np.array([244,236,214.]))   # 리본 매듭
    over((255,226,160),.3*G(803,1010,190,90))
    r=np.hypot(xx-803,yy-1234);on=np.clip((68-r)/2.5,0,1)   # 동그란 꼬리
    over((116,66,16),.45*np.exp(-((r-80)/12)**2)*(yy>1220));over(T,on)
    for i in range(26): t=i*2.399;R=12*np.sqrt(i+.5);x,y=803+R*np.cos(t),1234+R*np.sin(t);over((214,178,112),.34*np.clip((3.2-np.abs(np.hypot(xx-x,yy-y)-14))/3,0,1)*(yy>y)*on)
dark=lambda xx,yy:np.full(xx.shape+(3,),(98,48,8),np.float32)
