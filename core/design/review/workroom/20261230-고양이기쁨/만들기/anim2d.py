import sys;sys.path.insert(0,'/tmp/q/joy')
from rig2d import *
import math
FPS=24;N=42
ez=lambda t:max(0,min(1,t))**2*(3-2*max(0,min(1,t)))
mix=lambda a,b,t:a+(b-a)*t
def key(ks,f):
    for (f0,v0),(f1,v1) in zip(ks,ks[1:]):
        if f<=f1:return mix(v0,v1,ez((f-f0)/(f1-f0)))
    return ks[-1][1]
UP,DN=9,21            # 발이 떨어지는 때와 닿는 때
def frame(f):
    """(그림, 땅에서 뜬 높이 160칸 값)"""
    if UP<=f<DN:
        t=(f-UP+.5)/(DN-UP);h=4*20*t*(1-t)          # 포물선: 위에서 느리고 아래에서 빠름
        fl=mix(-6,7,ez(t*1.6)) if t<.62 else mix(7,11,(t-.62)/.38)      # 내려올 때 팔이 뒤에 남아 올라감
        return air(fl,mix(-12,12,t),mix(-3,2,t),1+.05*abs(1-2*t)),h
    if f<UP:
        sq=key([(0,1),(5,.83),(7,1.0),(9,1.07)],f);ar=key([(0,50),(5,66),(9,-14)],f);ta=key([(0,0),(5,10),(9,-12)],f);hy=key([(0,0),(5,3),(9,-1)],f);ha=key([(0,0),(5,3),(9,0)],f)
    else:
        u=(f-DN)/FPS;d=math.exp(-6.5*u)                # 내려앉은 뒤 용수철처럼 한 번 눌렸다가 멈춤
        sq=1-.21*d*math.cos(2*math.pi*2.3*u-.35)
        ar=key([(DN,-10),(DN+5,62),(DN+10,45),(N-3,50)],f);v=(f-DN-2)/FPS
        ta=0 if v<0 else 13*math.exp(-5*v)*math.sin(2*math.pi*2.2*v);hy=5*d*math.cos(2*math.pi*2.3*u-1.0);ha=-3*d*math.sin(2*math.pi*2.3*u)
        e=1-ez((f-(N-7))/6);sq=1+(sq-1)*e;ta*=e;hy*=e;ha*=e
    return stand(ar,ar,ta,ha,hy,sq),0
if __name__=='__main__':
    import os
    os.makedirs('/tmp/q/joy/f2',exist_ok=True)
    for f in range(N):
        a,h=frame(f);cn,cl_,cs,_=cv2.connectedComponentsWithStats((a[...,3]>.03).astype(np.uint8));a=a*np.isin(cl_,[i for i in range(1,cn) if cs[i,4]>3000])[...,None];rgb=np.where(a[...,3:]>1e-3,a[...,:3]/np.maximum(a[...,3:],1e-3),0)
        Image.fromarray((np.dstack([rgb,a[...,3]])*255).clip(0,255).astype(np.uint8),'RGBA').resize((480,480),Image.LANCZOS).save(f'/tmp/q/joy/f2/{f:02d}.png');open(f'/tmp/q/joy/f2/{f:02d}.txt','w').write(f'{h:.2f}')
    o=Image.new('RGB',(7*270,6*300),(214,196,170))
    from PIL import ImageDraw
    for f in range(N):
        a=Image.open(f'/tmp/q/joy/f2/{f:02d}.png').resize((260,260));h=float(open(f'/tmp/q/joy/f2/{f:02d}.txt').read())*260/160;x,y=f%7*270,f//7*300+35;ImageDraw.Draw(o).ellipse([x+70+h/2,y+248,x+190-h/2,y+264],fill=(180,160,135));o.paste(a,(x,int(y-h)),a)
    o.save('/tmp/q/bat/v.png')
