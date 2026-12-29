# 뒷모습 덧그림(앞그림과 같은 자리, 투명): 뒤에서 봐도 누구인지 아는 것 하나와 결, 옅은 그늘
import sys,os,numpy as np,cv2
from PIL import Image
os.chdir(sys.argv[1]);sys.path.insert(0,'.');import cfg as C
yy,xx=np.mgrid[0:1600,0:1600].astype(np.float32);A=np.zeros((1600,1600,4),np.float32)   # 곱한 색
def over(rgb,al):
    al=np.clip(al,0,1)[...,None];A[...,:3]=np.asarray(rgb,np.float32)*al+A[...,:3]*(1-al);A[...,3:]=al+A[...,3:]*(1-al)
G=lambda x,y,sx,sy:np.exp(-((xx-x)/sx)**2-((yy-y)/sy)**2)
def tufts(L,c,k,blur=2.2):   # (x, y, 길이, 너비) 뭉친 털끝
    t=np.zeros((1600,1600),np.float32);U=np.linspace(0,1,16)
    for x0,y0,l,w in L:
        for sg in(-1,1):
            p=[(int(8*(x0+sg*w*np.cos(u*np.pi/2)**.8+(x0-C.cx)*.1*u)),int(8*(y0+l*u))) for u in U]
            for i in range(15): cv2.line(t,p[i],p[i+1],float(.2+.8*U[i]),4+int(4*U[i]),cv2.LINE_AA,3)
    over(c,cv2.GaussianBlur(t,(0,0),blur)*k)
C.back(over,G,tufts,xx,yy,cv2)
al=A[...,3:];rgb=np.where(al>.002,A[...,:3]/np.maximum(al,.002),0);im=cv2.resize(np.dstack([rgb*al,al*255]),(1024,1024),interpolation=cv2.INTER_AREA);al=im[...,3:]/255;im[...,:3]=np.where(al>.002,im[...,:3]/np.maximum(al,.002),0)
Image.fromarray(im.clip(0,255).astype(np.uint8),'RGBA').save('back.webp',quality=82,method=6);print('뒤',os.path.getsize('back.webp')//1024,'KB')
