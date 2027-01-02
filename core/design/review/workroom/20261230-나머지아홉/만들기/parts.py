# 얼굴 조각: 눈을 비운 앞그림 bare.png, 조각 parts.webp(1024x256), 자리 face.json. 입 모양은 cfg.beak이면 부리, 아니면 다문 입
import sys,os,numpy as np,cv2,json
from PIL import Image,ImageDraw
from scipy.ndimage import distance_transform_edt as DT
os.chdir(sys.argv[1]);sys.path[:0]=['.','..'];import cfg as C
a=cv2.imread('src.png');rx,ry=C.er;K=4
m=np.zeros((1600,1600),np.uint8)
for x,y in C.eyes: cv2.ellipse(m,(x,y),(rx+9,ry+9),0,0,360,255,-1)
for p in getattr(C,'wipe',[]): cv2.fillPoly(m,[np.array(p,np.int32)],255)
m2=m.copy()
for p in getattr(C,'avoid',[]): cv2.fillPoly(m2,[np.array(p,np.int32)],255)
if hasattr(C,'cheek') and hasattr(C,'cr'):   # 메울 때 볼 색을 끌어오지 않음
    for i in(0,2): cv2.ellipse(m2,(C.cheek[i],C.cheek[i+1]),(int(C.cr[0]*1.35),int(C.cr[1]*1.45)),0,0,360,255,-1)
def fill(a,m2):
  s=.25;f=cv2.inpaint(cv2.resize(a,None,fx=s,fy=s,interpolation=cv2.INTER_AREA),(cv2.resize(m2,None,fx=s,fy=s)>0).astype(np.uint8),6,cv2.INPAINT_TELEA);return cv2.GaussianBlur(cv2.resize(f,(a.shape[1],a.shape[0]),interpolation=cv2.INTER_CUBIC),(0,0),4)
if hasattr(C,'split'): q=C.split;f=np.hstack([fill(a[:,:q],m2[:,:q]),fill(a[:,q:],m2[:,q:])])   # 가운데서 색이 갈리면 따로 메움
else: f=fill(a,m2)
w=cv2.GaussianBlur(cv2.dilate(m,np.ones((5,5))),(0,0),2.5)[...,None]/255.;bare=(a*(1-w)+f*w).astype(np.uint8);cv2.imwrite('bare.png',bare)
AT=np.zeros((256,1024,4),np.float32)
def put(im,x,y,w,h): A=im[...,3:]/255.;p=np.dstack([im[...,:3]*A,A]).astype(np.float32);AT[y+2:y+h-2,x+2:x+w-2]=cv2.resize(p,(w-4,h-4),interpolation=cv2.INTER_AREA)
def lay(f,w,h):   # f는 가운데가 0인 좌표로 그림(그림 화소)
    L=Image.new('RGBA',(int(w*K),int(h*K)),(0,0,0,0));f(ImageDraw.Draw(L),w/2,h/2);return np.asarray(L)
el=lambda d,x,y,p,q,c:d.ellipse([(x-p)*K,(y-q)*K,(x+p)*K,(y+q)*K],fill=c)
def line(d,P,w,c):
    P=np.array(P,float);t=np.linspace(0,1,70)[:,None]
    for i,(x,y) in enumerate((1-t)**2*P[0]+2*t*(1-t)*P[1]+t*t*P[2]): r=w*(.75+.25*np.sin(np.pi*i/69))/2;el(d,x,y,r,r,c)
DK=(38,36,40,255);U=rx/39;ES=120*U;lw=13*U
for i,(x,y) in enumerate(C.eyes):
    sg=1 if i==0 else -1;h=int(ES/2);c=a[y-h:y+h,x-h:x+h][...,::-1];yy,xx=np.mgrid[-h:h,-h:h];r=np.hypot(xx/(rx+1),yy/(ry+1));op=np.dstack([c,255*np.clip((1.02-r)*14,0,1)]).astype(np.float32)
    T=[op,lay(lambda d,p,q:line(d,[(p-36*U,q+16*U),(p,q-34*U),(p+36*U,q+16*U)],lw,DK),ES,ES),lay(lambda d,p,q:line(d,[(p-36*U,q-2*U),(p,q+32*U),(p+36*U,q-2*U)],lw,DK),ES,ES),
       lay(lambda d,p,q:(line(d,[(p-sg*30*U,q-26*U),(p,q-12*U),(p+sg*30*U,q)],lw,DK),line(d,[(p-sg*30*U,q+26*U),(p,q+12*U),(p+sg*30*U,q)],lw,DK)),ES,ES)]
    hf=op.copy();hf[:int(h*.98)]=0;ln=lay(lambda d,p,q:line(d,[(p-39*U,q+3*U),(p,q-9*U),(p+39*U,q+3*U)],lw*.8,DK),ES,ES).astype(np.float32);ln=cv2.resize(ln,(2*h,2*h),interpolation=cv2.INTER_AREA);A=ln[...,3:]/255;hf=np.dstack([hf[...,:3]*(1-A)+ln[...,:3]*A,np.maximum(hf[...,3],ln[...,3])])
    for t,im in enumerate(T+[hf]): put(np.asarray(im),(t*2+i)*96,0,96,96)
MW,MH=C.ms if hasattr(C,'ms') else (220,200)
for i,f in enumerate(C.mouths(line,el,a)):
    if f is not None: put(f if isinstance(f,np.ndarray) else lay(f,MW,MH),i*176,96,176,160)
bc=getattr(C,'brow',(60,50,46,255))
for i in(0,1): sg=1 if i==0 else -1;put(lay(lambda d,p,q:line(d,[(p-sg*36*U,q+9*U),(p,q-9*U),(p+sg*36*U,q+5*U)],9*U,bc),120*U,60*U),704+i*120,96,120,60)
al=AT[...,3:];rgb=np.where(al>.004,AT[...,:3]/np.maximum(al,.004),0);ix=DT(al[...,0]<.5,return_indices=True)[1];rgb=np.where(al>.5,rgb,rgb[ix[0],ix[1]]);AT=np.dstack([rgb,al*255]).clip(0,255).astype(np.uint8)
Image.fromarray(AT,'RGBA').save('parts.webp',quality=90,method=6)
n=lambda *p:[round(q/1600,5) for q in p];(ex,ey),(fx,fy)=C.eyes
json.dump(dict(eye=n(ex,ey,fx,fy),es=ES/1600,mouth=n(*C.mouth),ms=n(MW,MH),brow=[C.browy/1600,120*U/1600],cheek=n(*C.cheek),cr=n(*C.cr),cc=C.cc),open('face.json','w'))
z=Image.alpha_composite(Image.new('RGBA',(1024,256),(214,226,220,255)),Image.fromarray(AT,'RGBA')).convert('RGB');b=cv2.resize(bare[480:840,480:1120],(512,288));z=cv2.cvtColor(np.asarray(z),cv2.COLOR_RGB2BGR);cv2.imwrite('pc.jpg',np.vstack([z,np.hstack([b,cv2.resize(a[480:840,480:1120],(512,288))])]))
