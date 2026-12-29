# 안경 벗은 앞모습에서 눈과 입을 비운 바탕을 만들고, 지금 그림의 다섯 표정을 그 자리에 그림
import numpy as np,cv2
from PIL import Image,ImageDraw
a=cv2.imread('noglass.png');OX,OY=430,330
def inp(a,polys,rl=(70,0)):
    m=np.zeros(a.shape[:2],np.uint8)
    for p in polys: cv2.fillPoly(m,[np.array(p,np.int32)+[OX,OY]],255)
    m=cv2.dilate(m,np.ones((9,9)));s=.25;sm=cv2.inpaint(cv2.resize(a,None,fx=s,fy=s,interpolation=cv2.INTER_AREA),(cv2.resize(m,None,fx=s,fy=s)>0).astype(np.uint8),8,cv2.INPAINT_TELEA);sm=cv2.resize(sm,(1600,1600),interpolation=cv2.INTER_CUBIC).astype(float)
    t=a[330:480,1000:1100].astype(float);t=a[420:520,700:760].astype(float) if 0 else t;hp=a.astype(float)-cv2.GaussianBlur(a,(0,0),6);hp=np.roll(hp,rl,(0,1))   # 위쪽 털결을 빌려 옴
    w=cv2.GaussianBlur(m,(0,0),4)[...,None]/255.;return (a*(1-w)+np.clip(sm+hp*.8*(hp.max(2,keepdims=True)<25),0,255)*w).astype(np.uint8)
EL=[(138,90),(200,85),(258,100),(258,150),(138,150)];ER=[(435,100),(495,85),(555,90),(555,150),(435,150)]
noeye=inp(a,[EL,ER])
MO=[(262,190),(345,206),(432,190),(424,225),(410,280),(380,308),(345,314),(305,306),(282,280),(272,225)]
base=inp(noeye,[[(250,182),(264,176),(276,200),(305,212),(336,204),(338,190),(352,190),(354,204),(385,212),(414,200),(426,176),(440,182),(436,215),(420,245),(412,290),(384,316),(345,322),(306,316),(280,290),(270,245),(254,215)]],(0,-215))
K=3
def draw(b,f):
    im=Image.fromarray(cv2.cvtColor(b,cv2.COLOR_BGR2RGB)).crop((OX,OY,OX+700,OY+400));L=Image.new('RGBA',(700*K,400*K),(0,0,0,0));d=ImageDraw.Draw(L)
    f(d);L=L.resize((700,400),Image.LANCZOS);im=im.convert('RGBA');im.alpha_composite(L);o=b.copy();o[OY:OY+400,OX:OX+700]=cv2.cvtColor(np.asarray(im.convert('RGB')),cv2.COLOR_RGB2BGR);return o
el=lambda d,x,y,rx,ry,c:d.ellipse([(x-rx)*K,(y-ry)*K,(x+rx)*K,(y+ry)*K],fill=c)
def line(d,P,w,c):
    P=np.array(P,float);t=np.linspace(0,1,60)[:,None]
    Q=(1-t)**2*P[0]+2*t*(1-t)*P[1]+t*t*P[2]
    for i,(x,y) in enumerate(Q): r=w*(.72+.28*np.sin(np.pi*i/59))/2;el(d,x,y,r,r,c)
DK=(52,38,36,255);BR=(120,50,36,255)
def eye(d,x,y,lx=0,ly=0,s=1):
    el(d,x,y,41*s,45*s,(84,48,38,255));el(d,x,y,38*s,42*s,DK);el(d,x+lx*.5,y+ly*.5+9*s,28*s,27*s,(92,60,48,255));el(d,x+lx*.6,y+ly*.6,27*s,30*s,(24,16,17,255))
    el(d,x-13*s+lx,y-16*s+ly,12*s,13*s,(255,255,255,255));el(d,x+14*s+lx*.6,y+15*s+ly*.4,5.5*s,5.5*s,(255,240,232,210))
def omega(d,up=1,c=BR):
    line(d,[(345,186),(345,200),(345,206)],7,c);line(d,[(345,206),(318,238),(290,208)],8,c);line(d,[(345,206),(372,238),(400,208)],8,c)
Y=122;X1,X2=196,499
def calm(d): eye(d,X1,Y);eye(d,X2,Y);omega(d)
def think(d):
    eye(d,X1+4,Y+4,8,-10,.94);eye(d,X2+4,Y+4,8,-10,.94);line(d,[(150,74),(190,46),(236,44)],10,(88,46,36,255));line(d,[(545,74),(505,46),(459,44)],10,(88,46,36,255))
    line(d,[(345,186),(345,200),(345,206)],7,BR);line(d,[(312,246),(342,212),(380,240)],9,BR)
def sleepy(d):
    for x in(X1,X2): line(d,[(x-46,114),(x,158),(x+46,114)],14,DK)
    omega(d)
def hello(d): eye(d,X1,Y-4,0,-2,1.06);eye(d,X2,Y-4,0,-2,1.06)
F=dict(joy=a,calm=draw(base,calm),think=draw(base,think),sleepy=draw(base,sleepy),hello=draw(noeye,hello))
# 렌즈 빛: 안쪽이 조금 밝고 위쪽에 흰 결
yy,xx=np.mgrid[0:1600,0:1600].astype(np.float32);W=np.zeros((1600,1600),np.float32)
for cx in(600,952):
    r=np.hypot(xx-cx,yy-433);i=np.clip((112-r)/4,0,1);W=np.maximum(W,i*(.13+.16*np.clip((r-78)/26,0,1)*np.clip(((cx+40-xx)+(400-yy))/90,0,1)))
def lens(b): return (b*(1-W[...,None])+np.array([226,236,255.])*W[...,None]).clip(0,255).astype(np.uint8)
F={k:lens(v) for k,v in F.items()}
BX=(540,330,1020,660)   # 바뀌는 칸(1600 그림 값)
if __name__=='__main__':
    cv2.imwrite('fc.jpg',np.hstack([v[BX[1]:BX[3],BX[0]:BX[2]] for v in F.values()]))
    cv2.imwrite('t_faces.png',cv2.resize(np.hstack([v[BX[1]:BX[3],BX[0]:BX[2]] for v in F.values()]),(320*5,220),interpolation=cv2.INTER_AREA));cv2.imwrite('front2.png',F['joy'])
