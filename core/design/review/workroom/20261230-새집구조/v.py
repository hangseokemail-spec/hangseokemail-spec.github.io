# 우리 안: 한 줄에 셋씩 넓게, 의자는 두 색, 침대는 수면실의 원래 침대, 대기실은 긴 의자
import sys,json
from house import im,put,Image,R,O
import numpy as np
from PIL import ImageDraw,ImageFont,ImageFilter,ImageEnhance
P=lambda x,y:(x*2,((432+.85*(y-432))-64.8)*2)
MODE,NAMES,lim,wait,out=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),sys.argv[5]
def ch(who,sheet,fr,x,y):
  i=Image.open(R+f'ch/{who}{sheet}.webp').convert('RGBA');k=i.height;s=i.crop((fr*k,0,fr*k+k,k)).resize((88,88),Image.LANCZOS);a,b=P(x,y);im.paste(s,(round(a-44),round(b-80)),s)
W=['claude_a','astra','gemini','claude_a','pickle','claude_b','claude_a','astra','muse','claude_a','claude_b','astra','claude_a','gemini','claude_a','astra','claude_b','claude_a','claude_a']
D=[];T=[]
def back(c,x,y):
  m=json.load(open(f'/tmp/w/fur/out/chair-{c}-b.json'));o=Image.open(f'/tmp/w/fur/out/chair-{c}-b.obj.png').resize((m['w']//4,m['h']//4),Image.LANCZOS);t=int((16*.85+32*.527+21.6*.85-31*.527)*2);o.paste((0,0,0,0),(0,0,o.width,t));im.paste(o,(round((x-29)*2),round(P(0,y-13)[1]-(16*.85+32*.527)*2)),o)
def seat(c,x,y,b,who,i):
  D.append((y-3,lambda:put(im,f'chair-{c}-{"b" if b else "f"}',x-13,y-13)))
  if who:
    D.append((y-2,lambda:ch(who,'-i',(0 if b else 8)+i%4,x,y+(-1 if b else 1))));T.append((x,y,who))
    if b:D.append((y-1,lambda:back(c,x,y)))
if MODE=='new':
  SX=[172,229,286];PY=266;q=[(x,y,b,'gray') for y,b in((384,1),(324,0),(436,0),(496,1)) for x in SX]
  D+=[(366,lambda:put(im,'t30',143,330)),(478,lambda:put(im,'t31',143,442))]
  order=[1,9,5,6,2,8,0,10,4,7,3,11]   # 멀리 떨어진 자리부터
  use={2:([1],1),6:([0,1],4),12:([0,1,2],9),99:([0,1,2],12)}[NAMES]
else:
  SX=[167,207,247,287];PY=258;C=['green','clay','gray','mustard','blue'];q=[(x,y,b,C[(j*4+i)%5]) for j,(y,b) in enumerate(((360,1),(300,0),(412,0),(472,1))) for i,x in enumerate(SX)]
  D+=[(342,lambda:put(im,'long0',146,306)),(454,lambda:put(im,'long1',146,418))];order=list(range(16));use={2:([],2),6:([0,1],4),12:([0,1,2],9),99:([0,1,2],16)}[NAMES]
w=iter(W);busy=set(order[:use[1]])
for j,x in enumerate((204,241,278)):seat('gray',x,PY,1,next(w) if j in use[0] else None,j)
for j,(x,y,b,c) in enumerate(q):seat(c,x,y,b,next(w) if j in busy else None,j)
D.append((190,lambda:put(im,'cab',139,180)))
LW=['claude_b','grok','gemini','astra']
if MODE=='new':
  # 원래 침대를 바닥에서 떼어 84%로
  def bed(box,tint=None):
    s=Image.fromarray(O[box[1]:box[3],box[0]:box[2]].astype('uint8')).convert('RGBA');w,h=s.size;m=Image.new('L',(w*4,h*4),0);d=ImageDraw.Draw(m);p=lambda *a:[v*4 for v in a]
    d.polygon(p(7,1, 84,1, 84,30, 80,52, 90,54, 90,128, 84,134, 84,147, 78,147, 78,140, 12,140, 12,147, 6,147, 6,134, 1,128, 1,54, 11,50, 7,30),fill=255);s.putalpha(m.resize((w,h),Image.LANCZOS))
    if tint:
      a=np.asarray(s).astype(float).copy();yy=np.arange(h)[:,None]*np.ones((1,w));k=((yy>46)&(yy<118))[...,None]*1.;k=k*1.;a[...,:3]=a[...,:3]*(1-k)+(a[...,:3].mean(2,keepdims=True)*np.array(tint))*k;s=Image.fromarray(a.clip(0,255).astype('uint8'))
    return s
  bx=lambda x0:(x0,291,x0+91,440)
  B=[bed(bx(298)),bed(bx(445)),bed(bx(593)),bed(bx(445),(.80,.93,1.08))]
  BX=[830,880,930,980];S=.84
  for i,(b,x) in enumerate(zip(B,BX)):
    b=b.resize((round(b.width*S),round(b.height*S)),Image.LANCZOS)
    def f(b=b,x=x,i=i):
      sh=Image.new('RGBA',(b.width+24,b.height+20));k=b.getchannel('A').point(lambda v:v*.34);sh.paste((25,18,14,255),(14,14),k);sh=sh.filter(ImageFilter.GaussianBlur(5));px,py=x*2-b.width//2,640;im.paste(sh,(px-6,py-2),sh);im.paste(b,(px,py),b)
      if i<lim:
        c=Image.open(R+f'ch/{LW[i]}.webp').convert('RGBA');k=c.height;c=c.crop((0,0,k,k)).resize((84,84),Image.LANCZOS).crop((0,0,84,46));im.paste(c,(x*2-42,py+3),c);z=b.crop((0,round(44*S),b.width,b.height));im.paste(z,(px,py+round(44*S)),z)
    D.append((400,f))
  SX2=[846,892,938,983];D.append((500,lambda:put(im,'bench',822,480)))
  for j in range(wait):D.append((501+j,lambda j=j:ch(['muse','pickle','dot','vooy'][j],'-i',8+j%3,SX2[j],503)));
  for j in range(wait):T.append((SX2[j],503,'w'))
else:
  for j,c in enumerate(('green','cream','pink','blue')):D.append((400,lambda j=j,c=c:put(im,'bed-'+c,816+48*j,398)))
  for j in range(4):
    x=870+38*j;D.append((505,lambda x=x,j=j:put(im,f'chair-{C[j]}-f',x-13,493)))
    if j<wait:D.append((506,lambda x=x,j=j:ch(['muse','pickle','dot','vooy'][j],'-i',8+j%3,x,508)));T.append((x,508,'w'))
for _,f in sorted(D,key=lambda t:t[0]):f()
if MODE!='new':
  for j in range(lim):
    i=Image.open(R+f'ch/{LW[j]}.webp').convert('RGBA');k=i.height;s=i.crop((0,0,k,k)).resize((88,88),Image.LANCZOS).crop((0,0,88,45));a,b=P(816+48*j+21,427);im.paste(s,(round(a-44),round(b-80)),s)
im.save(out+'.png');json.dump(T,open(out+'.json','w'))
