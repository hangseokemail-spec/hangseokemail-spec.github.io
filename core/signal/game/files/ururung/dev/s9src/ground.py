# 늪 바닥 그림 둘: 젖은 흙과 이끼 길(t_swamp), 이끼 낀 늪가(t_moss). 높낮이를 만들고 빛을 비춰 결을 낸다
import numpy as np,sys
from PIL import Image,ImageDraw,ImageFilter
from scipy import ndimage as ndi
out=sys.argv[1];S=1024;R=np.random.default_rng(9)
def fb(f,seed,o=5,a=.55):
    r=np.random.default_rng(seed);z=np.zeros((S,S),np.float32);w=0;k=1.
    for i in range(o):
        n=f*2**i;g=r.random((n,n)).astype(np.float32);u=(np.arange(S)+.5)*n/S;q=ndi.map_coordinates(g,np.meshgrid(u,u,indexing='ij'),order=3,mode='grid-wrap');z+=k*q;w+=k;k*=a
    z/=w;return (z-z.min())/(z.max()-z.min())
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1));C=lambda h:np.array([int(h[i:i+2],16) for i in(1,3,5)],np.float32)
mix=lambda a,b,t:a*(1-t[...,None])+b*t[...,None]
gf=lambda h,r:ndi.gaussian_filter(h,r,mode='wrap')
def light(h,k):h=gf(h,1.);gy,gx=[(np.roll(h,-1,q)-np.roll(h,1,q))/2 for q in(0,1)];return np.clip(1+(-gx*.7-gy*.9)*k,.45,1.6)
def leaves(im,n,cols,seed,lo=10,hi=22):
    r=np.random.default_rng(seed);sh=Image.new('L',(S,S));d2=ImageDraw.Draw(sh);d=ImageDraw.Draw(im);L=[]
    for i in range(n):
        x,y,a,l=r.uniform(40,S-40),r.uniform(40,S-40),r.uniform(0,6.28),r.uniform(lo,hi);w=l*r.uniform(.34,.5);t=np.linspace(0,np.pi,9);X=np.r_[-l*np.cos(t),l*np.cos(t)];Y=np.r_[w*np.sin(t),-w*np.sin(t)];P=[(x+u*np.cos(a)-v*np.sin(a),y+u*np.sin(a)+v*np.cos(a)) for u,v in zip(X,Y)];L.append((P,x,y,a,l,cols[i%len(cols)]));d2.polygon([(u+4,v+6) for u,v in P],fill=130)
    im.paste(Image.new('RGB',(S,S),(18,24,16)),mask=sh.filter(ImageFilter.GaussianBlur(3)))
    for P,x,y,a,l,c in L:d.polygon(P,fill=c);b=tuple(int(q*.68) for q in c);d.line([(x-l*np.cos(a),y-l*np.sin(a)),(x+l*np.cos(a),y+l*np.sin(a))],fill=b,width=2);d.line(P[:9],fill=tuple(min(255,int(q*1.25)) for q in c),width=2)
    return im
# 가장자리까지 이어 붙도록 네 점을 평균해 반으로 줄인다
half=lambda im:im.reduce(2)
# 길: 젖은 흙 위에 이끼 방석, 물 고인 자리, 조약돌
h=fb(5,1);f=fb(40,2,4);m=ss(.50,.60,fb(6,3)+.10*(f-.5));w=ss(.36,.30,h)*(1-m);H=h*14+f*5+m*(6+fb(90,4,3)*7);H=H*(1-w)+w*4
c=mix(np.broadcast_to(C('#5f4c38'),(S,S,3)),C('#8a7355'),f);c=mix(c,C('#443628'),ss(.55,.3,h)*.7);g=mix(np.broadcast_to(C('#4e7434'),(S,S,3)),C('#8fae4c'),fb(70,5,3));c=mix(c,g,m)
# 조약돌
P=np.zeros((S,S),np.float32);yy,xx=np.mgrid[0:S,0:S]
for i in range(64):
    x,y,a,r=R.uniform(30,S-30),R.uniform(30,S-30),R.uniform(0,3.1),R.uniform(7,20)
    if m[int(y),int(x)]>.4 or w[int(y),int(x)]>.5:continue
    s=slice(max(0,int(y-26)),int(y+26)),slice(max(0,int(x-26)),int(x+26));u=(xx[s]-x)*np.cos(a)+(yy[s]-y)*np.sin(a);v=-(xx[s]-x)*np.sin(a)+(yy[s]-y)*np.cos(a);q=np.clip(1-(u/r)**2-(v/(r*.7))**2,0,1)**.5;P[s]=np.maximum(P[s],q*r*.55);c[s]=mix(c[s],C(['#9aa08e','#857f70','#b0a98f'][i%3]),ss(0,.25,q))
H=H+P;ao=np.clip((H-gf(H,14))*.045+1,.55,1.2);c=c*(light(H,.16)*ao)[...,None]
sky=ss(.35,.8,fb(4,8,3));c=mix(c,C('#38564e')*(1.0+.7*sky[...,None]),w*.80);c=c+(ss(.72,.95,fb(9,12,3))*w*60)[...,None]
# 발밑이 어지럽지 않게 얼룩의 세기를 눌러 졸개와 예고가 먼저 보이게 한다
c=c*.66+np.array([104,102,62],np.float32)*.34
im=leaves(Image.fromarray(np.clip(c,0,255).astype(np.uint8)),30,[(150,108,58),(128,140,66),(176,140,74),(96,122,60)],3);im=half(im);im.save(out+'/t_swamp.webp',quality=80,method=6)
# 늪가: 폭신한 이끼와 클로버
h=fb(7,21);f=fb(60,22,4);n=fb(120,23,2);H=h*22+f*12+n*7;c=mix(np.broadcast_to(C('#355a2c'),(S,S,3)),C('#7ba446'),ss(.3,.75,f*.6+h*.5));c=mix(c,C('#b5c863'),ss(.62,.82,n)*.55);c=mix(c,C('#4a3a28'),ss(.30,.2,h)*.8);c=c*(light(H,.15)*np.clip((H-gf(H,16))*.04+1,.5,1.25))[...,None]
im=leaves(Image.fromarray(np.clip(c,0,255).astype(np.uint8)),46,[(110,150,64),(140,168,80),(150,112,60)],5,8,17);half(im).save(out+'/t_moss.webp',quality=80,method=6)
