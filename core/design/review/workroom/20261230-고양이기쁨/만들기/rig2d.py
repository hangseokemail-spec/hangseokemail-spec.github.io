import numpy as np,cv2,json,sys
from PIL import Image
K=4;Z=160*K
def cell(f,n,flip=False):
    a=Image.open(f'/tmp/q/joy/{f}.webp').convert('RGBA').crop((n*160,0,n*160+160,160)).resize((Z,Z),Image.LANCZOS)
    a=np.asarray(a).astype(np.float32)/255
    # 밝은 테두리 줄이기: 가장자리 색을 안쪽 색으로
    m=(a[...,3]>.97).astype(np.uint8);m=cv2.erode(m,np.ones((5,5),np.uint8))
    d,l=cv2.distanceTransformWithLabels(1-m,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
    ys,xs=np.nonzero(m);idx=np.zeros(l.max()+1,int);idx[l[ys,xs]]=np.arange(len(ys));q=idx[l]
    rgb=a[...,:3].copy();e=(m==0)&(d<14);rgb[e]=a[ys[q[e]],xs[q[e]],:3];rgb=np.where(e[...,None],cv2.GaussianBlur(rgb,(0,0),1.2),rgb)
    A=np.clip((cv2.GaussianBlur(a[...,3],(0,0),2.6)-.3)/.4,0,1)
    a=np.dstack([rgb*A[...,None],A])      # 미리 곱한 색
    return a[:,::-1].copy() if flip else a
def poly(P,f=2.2):
    m=np.zeros((Z,Z),np.float32);cv2.fillPoly(m,[np.round(np.array(P)*K).astype(np.int32)],1.0,cv2.LINE_AA);return cv2.GaussianBlur(m,(0,0),f*K/2)
def T(ang=0,c=(0,0),sx=1,sy=1,dx=0,dy=0):
    t=np.deg2rad(ang);C,S=np.cos(t),np.sin(t);c=np.array(c)*K
    M=np.array([[C*sx,-S*sy],[S*sx,C*sy]]);b=c-M@c+np.array([dx,dy])*K
    return np.vstack([np.hstack([M,b[:,None]]),[0,0,1]])
W=lambda a,M:cv2.warpAffine(a,M[:2],(Z,Z),flags=cv2.INTER_CUBIC,borderValue=(0,0,0,0)).clip(0,1)
over=lambda b,t:t+b*(1-t[...,3:4])
# --- 서 있는 몸: 기지개 그림의 몸과 팔, 춤 그림의 머리 (좌표는 뒤집기 전 160칸 값)
c10=cell('claude_a-c',10);c11=cell('claude_a-c',11)
HEAD=[(14,0),(140,0),(140,80),(116,81),(110,87),(100,90),(80,92.3),(62,92.3),(48,89),(40,83),(33,77),(29,70),(14,70)]
hm=poly(HEAD,1.0);head=c11*hm[...,None]
ARML=[(14,75),(31,75),(37,81.5),(46,85.5),(54,90),(53,100),(46,107),(38,104),(14,92)]
ARMR=[(99,89),(106,87.5),(114,85),(117,82),(130,82),(131,98),(104,110),(99,106),(97,97)]
TAIL=[(142,98),(142,122),(118,140),(107,139),(107,123),(116,116),(122,100)]
al=c11*poly(ARML,1.3)[...,None];ar=c11*poly(ARMR,1.3)[...,None];tail=c10*poly(TAIL,.8)[...,None]
BODY=[(47,93),(60,86),(98,86),(103,93),(107,106),(109.5,122),(109,136),(106,146),(107,160),(48,160),(48,146),(43,130),(42.5,118),(44.5,106)]
body=c10*poly(BODY,.9)[...,None]
def stand(la,ra,ta,ha,hy,sq=1.0):
    """la, ra 팔을 내린 각도 / ta 꼬리 / ha 고개 / hy 머리 높이"""
    f=np.zeros((Z,Z,4),np.float32);f=over(f,W(tail,T(ta,(108,130))))
    f=over(f,body)
    def sh(im,P,g):   # 어깨 위로 삐져나온 자투리를 둥근 어깨선으로 자름
        k=np.clip((g-28)/14,0,1)
        return im if k==0 else im*(1-k*poly(P,1.4))[...,None]
    f=over(f,sh(W(al,T(-la,(49,97))),[(0,60),(54,60),(54,90),(47,91.5),(40,94.5),(34,99),(30,99),(30,60)],la))
    f=over(f,sh(W(ar,T(ra,(103,98))),[(160,60),(96,60),(96,90),(105,91.5),(112,94.5),(118,99),(121,99),(121,60)],ra))
    f=over(f,W(head,T(ha,(75,88),dx=1.5,dy=hy)))
    return W(f,T(0,(77,158),1/np.sqrt(sq),sq))[:,::-1]
# --- 떠 있는 몸: 지금 '기쁨' 그림 그대로
b8=cell('claude_a-b',8)
P8=dict(aL=[(14,66),(36,66),(46,82),(60,92),(58,106),(44,106),(14,90)],aR=[(146,60),(146,82),(122,104),(108,106),(104,94),(118,82),(122,62)],tl=[(12,104),(38,104),(54,122),(54,134),(40,136),(12,122)])
yy,xx=np.mgrid[0:Z,0:Z].astype(np.float32)/K
def bend(a,J):
    """J: (중심, 반지름 안, 반지름 밖, 각도, 방향) 부드럽게 휘기"""
    mx,my=xx.copy(),yy.copy()
    for (cx,cy),(ux,uy),r0,r1,ang,pm in J:
        d=(xx-cx)*ux+(yy-cy)*uy;w=np.clip((d-r0)/(r1-r0),0,1);w=w*w*(3-2*w)*pm;t=np.deg2rad(-ang)*w
        X,Y=mx-cx,my-cy;mx=cx+np.cos(t)*X-np.sin(t)*Y;my=cy+np.sin(t)*X+np.cos(t)*Y
    return cv2.remap(a,(mx*K).astype(np.float32),(my*K).astype(np.float32),cv2.INTER_CUBIC,borderValue=(0,0,0,0)).clip(0,1)
M8=[poly(P8[k],3) for k in('aL','aR','tl')]
def air(fl,ta,tilt,sq):
    n=lambda x,y:(x/np.hypot(x,y),y/np.hypot(x,y))
    a=bend(b8,[((56,97),n(-1,-.25),2,16,fl,M8[0]),((108,95),n(1,-.35),2,16,-fl,M8[1]),((52,128),n(-1,-.1),2,14,ta,M8[2])])
    return W(a,T(tilt,(84,120),1/np.sqrt(sq),sq))
if __name__=='__main__':
    L=[stand(0,0,0,0,0),stand(58,58,0,0,0),stand(70,70,-8,2,3,.84),stand(-22,-22,0,0,-1,1.08),air(0,0,0,1),air(9,10,0,1.05),air(-9,-10,2,1),stand(20,20,8,-2,2,.8)]
    o=np.ones((Z*2,Z*4,3),np.float32)*np.array([.47,.59,.47])
    for i,f in enumerate(L):
        y,x=i//4*Z,i%4*Z;o[y:y+Z,x:x+Z]=f[...,:3]+o[y:y+Z,x:x+Z]*(1-f[...,3:4])
    Image.fromarray((o*255).clip(0,255).astype(np.uint8)).resize((1920,960)).save('/tmp/q/bat/v.png')
