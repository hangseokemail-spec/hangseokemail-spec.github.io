# 얼굴 조각: 맨얼굴 한 장과, 갈아 끼울 눈 다섯(뜸, 웃음, 감음, 찡그림, 반쯤 감음), 입 넷(다문 웃음, 크게 벌림, 하품, 시무룩), 눈썹
import numpy as np,cv2,json
from PIL import Image,ImageDraw
import faces as Q
from faces import *
def layer(f,box):
    x0,y0,w,h=box;L=Image.new('RGBA',(700*K,400*K),(0,0,0,0));f(ImageDraw.Draw(L));L=np.asarray(L).astype(np.float32);A=L[...,3:]/255;L=np.dstack([L[...,:3]*A,A*255]);L=cv2.resize(L,(700,400),interpolation=cv2.INTER_AREA)
    c=L[y0:y0+h,x0:x0+w];a=c[...,3:]/255;return np.dstack([np.where(a>.004,c[...,:3]/np.maximum(a,.004),0),c[...,3]])
def cutout(poly,box,f=1.6):
    x0,y0,w,h=box;m=np.zeros((400*4,700*4),np.uint8);cv2.fillPoly(m,[(np.array(poly)*4).astype(np.int32)],255);m=cv2.GaussianBlur(cv2.resize(m,(700,400),interpolation=cv2.INTER_AREA).astype(np.float32),(0,0),f)
    rgb=cv2.cvtColor(a[OY:OY+400,OX:OX+700],cv2.COLOR_BGR2RGB);return np.dstack([rgb,m])[y0:y0+h,x0:x0+w]
a=Q.a;EC=[(X1,Y),(X2,Y)];E=120;MB=(235,170,220,200)
SM=[[(138,150),(140,118),(170,90),(200,86),(232,94),(256,122),(260,146),(243,152),(225,130),(200,114),(172,128),(158,152)],None]
g=cv2.cvtColor(a[OY:OY+400,OX:OX+700],cv2.COLOR_BGR2RGB)
def smile(i):
    x0,y0=EC[i][0]-60,EC[i][1]-60;c=g[y0:y0+E,x0:x0+E].astype(np.float32);lum=c.max(2);al=np.clip((190-lum)/70,0,1);al[:14]=0;al[96:]=0;al=al*(cv2.GaussianBlur((lum<130).astype(np.float32),(0,0),5)>.05)
    return np.dstack([np.broadcast_to(np.array([56,42,40.]),(E,E,3)),al*255])
def frown(i):
    x=EC[i][0];s=1 if i==0 else -1
    return lambda d:(line(d,[(x-s*38,96),(x-s*4,110),(x+s*36,124)],14,DK),line(d,[(x-s*36,152),(x-s*4,138),(x+s*36,124)],14,DK))
def half(i):
    x=EC[i][0]
    def f(d):
        eye(d,x,Y);d.rectangle([(x-60)*K,(Y-60)*K,(x+60)*K,(Y-2)*K],fill=(0,0,0,0));line(d,[(x-43,Y+4),(x,Y-12),(x+43,Y+4)],11,DK)
    return f
row=[]
for t in range(5):
    for i in(0,1):
        b=(EC[i][0]-60,EC[i][1]-60,E,E)
        row.append([layer(lambda d:eye(d,EC[i][0],Y),b),smile(i),layer(lambda d:line(d,[(EC[i][0]-46,114),(EC[i][0],158),(EC[i][0]+46,114)],14,DK),b),layer(frown(i),b),layer(half(i),b)][t])
def yawn(d):
    el(d,345,268,60,72,(112,38,28,255));el(d,345,270,54,66,(70,14,12,255));T_=Image.new('L',d.im.size,0)
    el(d,345,312,38,26,(226,96,96,255));el(d,345,303,30,15,(238,120,118,255))
    for s in(-1,1): line(d,[(345,206),(345+s*20,222),(345+s*44,214)],7,BR)
    line(d,[(345,186),(345,200),(345,206)],7,BR)
def sulk(d): line(d,[(345,186),(345,200),(345,206)],7,BR);line(d,[(308,250),(345,214),(382,250)],9,BR)
big=cutout([(255,178),(300,196),(338,192),(345,196),(352,192),(392,196),(436,178),(440,192),(424,214),(414,250),(404,284),(380,306),(345,314),(308,306),(284,284),(274,250),(266,214),(250,192)],MB)
M=[layer(omega,MB),big,layer(yawn,MB),layer(sulk,MB)]
BB=[(EC[0][0]-60,28,120,60),(EC[1][0]-60,28,120,60)]
B=[layer(lambda d:line(d,[(EC[0][0]-44,66),(EC[0][0],48),(EC[0][0]+44,62)],10,(88,46,36,255)),BB[0]),layer(lambda d:line(d,[(EC[1][0]+44,66),(EC[1][0],48),(EC[1][0]-44,62)],10,(88,46,36,255)),BB[1])]
AT=np.zeros((256,1024,4),np.float32)
def put(im,x,y,w,h):
    A_=im[...,3:]/255;p=np.dstack([im[...,:3]*A_,A_]).astype(np.float32);p=cv2.resize(p,(w-4,h-4),interpolation=cv2.INTER_AREA);AT[y+2:y+h-2,x+2:x+w-2]=p
for i,im in enumerate(row): put(im,i*96,0,96,96)
for i,im in enumerate(M): put(im,i*176,96,176,160)
for i,im in enumerate(B): put(im,704+i*120,96,120,60)
al=AT[...,3:];rgb=np.where(al>.004,AT[...,:3]/np.maximum(al,.004),0)
# 투명한 곳에도 가까운 색을 채워 테두리가 안 생기게
from scipy.ndimage import distance_transform_edt as DT
ix=DT(al[...,0]<.5,return_indices=True)[1];rgb=np.where(al>.5,rgb,rgb[ix[0],ix[1]]);AT=np.dstack([rgb,al*255]).clip(0,255).astype(np.uint8)
Image.fromarray(AT,'RGBA').save('t_parts.png');Image.fromarray(AT,'RGBA').save('t_parts.webp',quality=90,method=6)
cv2.imwrite('bare.png',lens(base))
s=1/1600
json.dump(dict(그림='고양이-얼굴조각.webp, 1024x256',눈=dict(칸='왼 눈과 오른 눈이 번갈아 96x96, 첫 줄',차례=['뜸','웃음','감음','찡그림','반쯤 감음(깜빡임)'],자리=[[round((OX+x)*s,5),round((OY+y)*s,5)] for x,y in EC],크기=E*s),입=dict(칸='176x160, 둘째 줄',차례=['다문 웃음','크게 벌림','하품','시무룩'],자리=[(OX+MB[0]+110)*s,(OY+MB[1]+100)*s],크기=[220*s,200*s]),눈썹=dict(칸='120x60, x 704부터 왼쪽과 오른쪽',자리=[[(OX+EC[i][0])*s,(OY+58)*s] for i in(0,1)],크기=[120*s,60*s]),볼=dict(자리=[[552*s,556*s],[998*s,556*s]],반지름=[62*s,40*s])),open('고양이-얼굴조각.json','w'),ensure_ascii=False,indent=1)
Image.alpha_composite(Image.new('RGBA',(1024,256),(246,150,120,255)),Image.fromarray(AT,'RGBA')).convert('RGB').save('pc.jpg')
