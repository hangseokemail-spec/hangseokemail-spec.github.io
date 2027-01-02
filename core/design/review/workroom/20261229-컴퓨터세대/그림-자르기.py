# 개발실 책상 위 컴퓨터 세 대: 그린 그림(d3c.png)에서 책상 윗면과 뒷벽과 컴퓨터만 오려 집 그림의 같은 자리에 덮을 조각과, 켜진 화면과 끊긴 화면 조각을 만든다
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
S=3;OX,OY=60,60                       # 1500×1000 그림의 (60,60)부터 세 배. 그림 10px이 지도 1, (0,0)은 지도 (166.5, 382.8)
src=Image.open('d3c.png').convert('RGB').resize((4500,3000),Image.LANCZOS).crop((OX*S,OY*S,1460*S,600*S))
org=Image.open('devref.png').convert('RGB').resize((4500,3000),Image.LANCZOS).crop((OX*S,OY*S,1460*S,600*S))
A=np.asarray(src).astype(float);B=np.asarray(org).astype(float)
d_=lambda X:np.median(X[1383:1420,300:1700].reshape(-1,3),0);w_=lambda X:np.median(X[60:200,300:3600].reshape(-1,3),0)
kd,kw=d_(B)/d_(A),w_(B)-w_(A);print('색 맞춤',kd,kw)
L=np.clip((630-np.arange(A.shape[0]))/12,0,1)[:,None,None];C=(A+kw)*L+(A*kd)*(1-L)
for x0,y0,x1,y1 in ((489,246,1385,755),(1695,410,2410,1135),(2725,220,3610,960)):C[y0:y1,x0:x1]=A[y0:y1,x0:x1];P=Image.fromarray(C.clip(0,255).astype('uint8'))
V=lambda q:[(x*3,y*3) for x,y in q]
# 꺼진 화면도 어두운 벽에서 읽히게: 테두리를 밝히고 유리에 옅은 빛
Q={'home':V([(169,89),(455,89),(454,241),(171,241)]),'lap':V([(573,145),(796,145),(797,271),(571,271)]),'school':V([(917,83),(1196,83),(1194,246),(915,246)])}
gl=Image.new('L',P.size,0);g=ImageDraw.Draw(gl)
for q in Q.values():
    x0,y0=q[0];x1,y1=q[2];g.polygon([(x0+(x1-x0)*.62,y0),(x0+(x1-x0)*.86,y0),(x0+(x1-x0)*.58,y1),(x0+(x1-x0)*.34,y1)],fill=26)
P.paste((190,205,225),(0,0),gl.filter(ImageFilter.GaussianBlur(4)))
ImageDraw.Draw(P).rounded_rectangle((489,246,1382,750),10,outline=(112,118,128),width=9)
m=Image.new('L',P.size,0);q=ImageDraw.Draw(m)
q.polygon(V([(44,48),(1312,48),(1312,210),(1312,489),(38,489),(38,478),(46,210)]),fill=255)
m=m.filter(ImageFilter.GaussianBlur(5));P.putalpha(m)
BX=(90,105,3990,1500)                    # 넣을 네모: 지도 130×46.5, 왼쪽 위 (175.5, 392.3)
out=(1040,372)
P.crop(BX).resize(out,Image.LANCZOS).save('dart/pcs-desk.webp',quality=90)
def screen(quad,i,lost):
    W,H=780,360;s=Image.new('RGB',(W,H));y=np.linspace(0,1,H)[:,None,None]
    a,b=((255,120,104),(214,44,36)) if lost else ((238,250,255),(120,200,250))
    s=Image.fromarray((np.array(a)*(1-y)+np.array(b)*y+np.zeros((H,W,1))).clip(0,255).astype('uint8'));e=ImageDraw.Draw(s)
    if not lost:   # 느낌표는 화면 크기에 맞춰 pcs.css가 그린다
        w=(255,255,255);n=(38,110,170)
        if i==0:e.rounded_rectangle((60,55,400,305),18,fill=w);e.rounded_rectangle((60,55,400,100),18,fill=n);[e.rounded_rectangle((450,60+88*j,720-60*(j%2),110+88*j),14,fill=w) for j in range(3)]
        elif i==1:e.rounded_rectangle((60,50,470,150),30,fill=w);e.rounded_rectangle((310,195,720,305),30,fill=n)
        else:[e.rounded_rectangle((60+172*c,50+90*r,205+172*c,120+90*r),10,fill=n if r==0 else w) for r in range(3) for c in range(4)]
    # 네 모서리에 맞춰 붙이기
    xs,ys=zip(*quad);dst=quad;sq=[(0,0),(W,0),(W,H),(0,H)];M=[]
    for (X,Y),(u,v) in zip(dst,sq):M+= [[X,Y,1,0,0,0,-u*X,-u*Y],[0,0,0,X,Y,1,-v*X,-v*Y]]
    c=np.linalg.solve(np.array(M,float),np.array([t for p in sq for t in p],float))
    im=s.transform(P.size,Image.PERSPECTIVE,c,Image.BICUBIC);mk=Image.new('L',P.size,0);ImageDraw.Draw(mk).polygon(quad,fill=255);im=im.convert('RGBA');im.putalpha(mk.filter(ImageFilter.GaussianBlur(1.5)))
    g=Image.new('RGBA',P.size,(*( (255,96,80) if lost else (150,215,255)),0));g.putalpha(mk.filter(ImageFilter.GaussianBlur(34)).point(lambda v:int(v*.5)))
    g.alpha_composite(im);return g
def base():   # 집 컴퓨터의 받침과 키보드는 검어서 밤에 묻힌다. 밤의 어둠 위에 같은 모양을 밝게 한 번 더 얹는다
    m=Image.new('L',P.size,0);e=ImageDraw.Draw(m)
    e.polygon([(885,745),(1020,745),(1025,790),(1140,795),(1147,922),(760,922),(772,795),(880,790)],fill=255);e.rounded_rectangle((664,974,1228,1123),14,fill=255)
    x=np.asarray(src).astype(float).mean(2,keepdims=True);c=np.array([104,109,117.])*(.8+x/90).clip(.8,1.25);g=Image.fromarray(c.clip(0,255).astype('uint8')).convert('RGBA');g.putalpha(m.filter(ImageFilter.GaussianBlur(2)));return g
sheet=Image.new('RGBA',(out[0]*3,out[1]*3))
for i,n in enumerate(('home','lap','school')):
    for r in (0,1,2):
        g=base() if n=='home' else Image.new('RGBA',P.size,(0,0,0,0))
        if r<2:g.alpha_composite(screen(Q[n],i,r==1))
        sheet.paste(g.crop(BX).resize(out,Image.LANCZOS),(out[0]*i,out[1]*r))
sheet.resize((2340,837),Image.LANCZOS).save('dart/pcs-lit.webp',quality=88)
t=Image.open('dart/pcs-desk.webp').convert('RGBA');b=org.convert('RGBA').crop(BX).resize(out);b.alpha_composite(t);b.save('v.png')
