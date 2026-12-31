import numpy as np
from PIL import Image,ImageDraw,ImageFilter
R='/home/user/hangseokemail-spec.github.io/workroom/img/'
O=np.asarray(Image.open(R+'house1/whole.webp').convert('RGB')).astype(float);A=O.copy()
rng=np.random.default_rng(3)
def blur(a,r):
  k=np.exp(-np.arange(-3*r,3*r+1)**2/2/r**2);k/=k.sum()
  for ax in(0,1):a=np.apply_along_axis(lambda v:np.convolve(np.pad(v,3*r,mode='edge'),k,'valid'),ax,a)
  return a
def tex(b,h,w):
  s=O[b[1]:b[3],b[0]:b[2]];L=(s-blur(s,2)).mean(2);k=(L-L.mean())*np.hanning(L.shape[0]+2)[1:-1,None]*np.hanning(L.shape[1]+2)[None,1:-1]
  F=np.fft.irfft2(np.fft.rfft2(rng.normal(size=(h,w)))*np.fft.rfft2(k,(h,w)),(h,w));return (F/F.std()*L.std())[...,None]
X0,X1,XI,YT,YF,YS,YB=271,705,690,209,318,545,882
# 바닥(카펫): 원래 카펫의 밝은 곳 색에 창과 벽 쪽 명암
h,w=YB-YF,X1-X0;yy,xx=np.mgrid[0:h,0:w]
light=1-.30*np.exp(-yy/26)-.16*np.exp(-xx/22)-.12*np.exp(-(h-yy)/20)-.10*np.exp(-(w-xx)/40)
light+=.10*np.exp(-(((xx-w*.45)/190)**2+((yy-h*.5)/210)**2))
base=np.array([80,80,79.]);fl=base*light[...,None]+tex((480,815,640,875),h,w)*1.0
A[YF:YS,X0:X1]=fl[:YS-YF];A[YS:YB,X0:XI]=fl[YS-YF:,:XI-X0]
# 북쪽 벽: 개발실 벽 색으로, 창은 그대로
wh=YF-YT;g=np.linspace(0,1,wh)[:,None,None];wl=np.array([48,53,57.])*(1-g)+np.array([33,37,41.])*g;wx=1-.18*np.exp(-np.arange(w)/30)[None,:,None]-.10*np.exp(-(w-np.arange(w))/30)[None,:,None]
A[YT:YF,X0:X1]=wl*wx+rng.normal(0,.6,(wh,w,1))
A[YF-8:YF,X0:X1]=np.array([92,95,98.])*wx;A[YF-1:YF+1,X0:X1]*=.55;A[YT:YT+3,X0:X1]*=.8
W=(416,223,570,286);A[W[1]:W[3],W[0]:W[2]]=O[W[1]:W[3],W[0]:W[2]]
for i in range(5):A[W[3]+i,W[0]+2:W[2]-2]*=.72+.05*i
# 동쪽 벽: 복도 끝을 막고 문을 하나 더(개발실 문 조각을 204px 위로)
A[YS:640,XI-1:705]=O[700:701,XI-1:705].repeat(640-YS,0)
A[YS:YS+9,XI-1:712]=O[YS:YS+9,712:713]
A[553:640,XI-1:705]=O[757:844,XI-1:705]
A[575:640,705:760]*=(1-.2*np.exp(-np.arange(55)/12))[None,:,None]
A[YS:553,X1-1:712]=O[YS:553,712:713]
# 책상과 컴퓨터(위로 183.6칸)
d=367
def paste(b,dy,f=5):
  s=O[b[1]:b[3],b[0]:b[2]];hh,ww=s.shape[:2];m=np.minimum.outer(np.minimum(np.arange(hh)+1,hh-np.arange(hh)),np.full(ww,99));m=np.minimum(m,np.minimum(np.arange(ww)+1,ww-np.arange(ww))[None])/f;m=m.clip(0,1)[...,None]
  t=A[b[1]-dy:b[3]-dy,b[0]:b[2]];A[b[1]-dy:b[3]-dy,b[0]:b[2]]=t*(1-m)+s*m
yd=np.arange(60)
A[746-d:800-d,352:612]*=np.linspace(.55,.95,54)[:,None,None]
for a,b in((357,365),(471,478),(484,490),(597,605)):paste((a,744,b,782),d,1)
im=Image.fromarray(A.clip(0,255).astype('uint8'))
def put(im,k,x,y,sh=1,ob=1,sc=2):   # 가구 하나: 바닥 왼쪽 위(x,y)
  import json;m=json.load(open(f'/tmp/w/fur/out/{k}.json'));X=(x-m['pad'])*2;Y=((432+.85*(y-432))-(m['pad']*.85+m['H']*.527)-64.8)*2;z=(round(m['w']/4),round(m['h']/4))
  if ob<0:return
  for q,on in(('sh',sh),('obj',ob)):
    if on:
      i=Image.open(f'/tmp/w/fur/out/{k}.{q}.png').resize(z,Image.LANCZOS);im.paste(i,(round(X),round(Y)),i)
pc=Image.open(R+'pcs-desk.webp').resize((260,93),Image.LANCZOS);
q=np.asarray(pc).astype(float).copy();m=np.zeros((93,260))
for a,b,c,e in((25,8,88,46),(106,20,156,50),(177,7,236,50),(244,34,260,60)):m[b:e,a:c]=1
m[34:]=1;m=blur(m[...,None],1)[...,0];q[...,3]*=np.where(np.arange(93)[:,None]<34,m,1);pc=Image.fromarray(q.astype('uint8'));im.paste(pc,(351,288),pc)
A=np.asarray(im).astype(float).copy();paste((636,670,684,745),d,2)
# 대기실: 바닥과 북벽을 비움
def fill(dst,src):  # 같은 크기 조각을 옮겨 메움
  h=dst[3]-dst[1];w=dst[2]-dst[0];s=O[src[1]:src[1]+h,src[0]:src[0]+w][:, ::-1];A[dst[1]:dst[3],dst[0]:dst[2]]=s
XA,XB,WT,WF,WB=1615,2031,647,676,882
K=4;ti=Image.new('RGB',((XB-XA)*K,(WB-WF)*K),(228,223,214));dr=ImageDraw.Draw(ti);pal=[(150,86,78),(176,140,108),(74,86,84),(120,122,118),(190,120,106),(58,64,70),(196,170,140)]
for i in range(1500):
  x,y=rng.random()*ti.width,rng.random()*ti.height;r=(rng.random()**5*3.4+.45)*K;n=rng.integers(8,11);an=np.sort(rng.random(n)*6.283);e=rng.random()*3.14;c=pal[rng.integers(7)]
  if r<1.1*K:c=tuple(int(v*.5+226*.5) for v in c)
  dr.polygon([(x+r*(.85+.25*rng.random())*np.cos(t)*np.cos(e)*1.2-r*np.sin(t)*np.sin(e)*.75,y+(r*(.85+.25*rng.random())*np.cos(t)*np.sin(e)*1.2+r*np.sin(t)*np.cos(e)*.75)*.85) for t in an],fill=c)
T=np.asarray(ti.resize((XB-XA,WB-WF),Image.LANCZOS)).astype(float)+rng.normal(0,1.6,(WB-WF,XB-XA,1))
hh,ww=T.shape[:2];y,x=np.mgrid[0:hh,0:ww];T*=(1-.16*np.exp(-y/18)-.14*np.exp(-x/18)-.06*np.exp(-(ww-x)/14)-.05*np.exp(-(hh-y)/10))[...,None]
A[WF:WB,XA:XB]=T;col=O[WT-2:WF+4,1628:1632].mean(1,keepdims=True);A[WT-2:WF+4,XA:XB]=col
A[628:648,1980:2031]=O[628:648,1940:1941]
# 서쪽 문을 아래로(개발실 책상처럼 벽 조각의 차례를 바꿈)
xs=slice(1599,1615);seg=O[722:792,xs].copy();A[722:792,xs]=O[700:701,xs];A[796:866,xs]=seg
im=Image.fromarray(A.clip(0,255).astype('uint8'))
if __name__=='__main__':
  im.save('/tmp/w/fur/base.png');im.crop((230,180,800,900)).resize((1140,1440)).save('/tmp/w/z1.png');im.crop((1560,560,2090,920)).resize((1590,1080)).save('/tmp/w/z2.png')
