# 얼음 호수. 눈은 바람에 깎고, 얼음은 밑에서부터 금과 공기층을 올린다
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

out=Path(__file__).resolve().parents[1]/'app/assets'
N=1024
y,x=np.mgrid[:N,:N].astype('f')/N
rng=np.random.default_rng(217)
rand=rng.uniform
def noise(a,b=None,u=x,v=y):
    b=b or a
    p=rng.random((b,a),dtype='f')
    def blend(t,m):
        t=t*m
        i=np.floor(t).astype(int)
        t=t-i
        return i%m,(i+1)%m,t*t*(3-2*t)
    i,j,s=blend(u,a)
    k,l,t=blend(v,b)
    return ((1-t)*((1-s)*p[k,i]+s*p[k,j])+t*((1-s)*p[l,i]+s*p[l,j])).astype('f')
def fb(a,b=None,u=x,v=y):
    return sum(noise(a*i,(b or a)*i,u,v)*k for i,k in [(1,.48),(2,.26),(4,.16),(8,.1)])
def smooth(a,b,t):
    z=np.clip((t-a)/(b-a),0,1)
    return z*z*(3-2*z)
def mix(a,b,t):
    f=t[...,None]
    return a*(1-f)+b*f
def save(name,c,h,k):
    def put(s,a,q):
        Image.fromarray(np.clip(a,0,255).astype('uint8')).save(out/('t_2'+name+s+'.webp'),quality=q,method=6)
    put('',c,89)
    dx,dy=[(np.roll(h,1,ax)-np.roll(h,-1,ax))*k for ax in [1,0]]
    n=np.dstack([dx,-dy,np.ones_like(h)])
    put('_n',127.5+127.5*n/np.linalg.norm(n,axis=2,keepdims=True),82)
def patch(cx,cy,w):
    a=np.arange(-w,w+1)
    return np.ix_((a+int(cy))%N,(a+int(cx))%N),np.meshgrid(a-(cx%1),a-(cy%1))
def line(im,p,q,fill,width):
    d=ImageDraw.Draw(im)
    for i in (-N,0,N):
        for j in (-N,0,N):
            if max(p[0],q[0])+i<-width or min(p[0],q[0])+i>N+width or max(p[1],q[1])+j<-width or min(p[1],q[1])+j>N+width: continue
            d.line((p[0]+i,p[1]+j,q[0]+i,q[1]+j),fill,int(width))
def blur(im,r):
    a=np.array(im)
    w=int(r*4)+2
    return np.array(Image.fromarray(np.pad(a,w,mode='wrap')).filter(ImageFilter.GaussianBlur(r)),dtype='f')[w:-w,w:-w]/255
def snow(bank):
    drift=fb(4,6)
    fine=fb(66)
    dust=noise(440)
    v=y+x+.17*drift+.016*fb(18)
    wave=fb(5,35,x,v)
    ridge=smooth(.46,.68,wave)*smooth(.36,.69,drift)
    base=fb(8)+.33*drift+.18*wave+.16*fine
    h=base*.55+ridge*.31+fine*.12+dust*.022
    c=mix([155,178,198],[208,222,232],smooth(.44,1.19,base))
    c+=((ridge-.24)*25+(fine-.5)*26+(dust-.5)*16)[...,None]
    if bank: c=c*1.055+4
    # 발바닥과 발가락이 눌린 자리. 가장자리로 밀린 눈
    for k in range(2 if bank else 5):
        a=rand(-.52,.52)+(1.4 if k==1 else 0)
        px,py=rand(0,N,2)
        for i in range(rng.integers(4,10)):
            a+=rand(-.14,.14)
            s=(-1)**i
            co,si=np.cos(a),np.sin(a)
            px+=si*68+s*co*29
            py+=co*68-s*si*29
            ix,(xx,yy)=patch(px,py,34)
            u=(xx*co-yy*si)*.79
            v=(xx*si+yy*co)*.79
            d=np.hypot(u/11,(v+4)/15)
            for j in [-1,0,1]: d=np.minimum(d,np.hypot((u-j*8)/4.1,(v-14+abs(j)*3)/6))
            d+=.45*(fine[ix]-.5)+.18*(dust[ix]-.5)
            mark=smooth(1.19,.53,d)*rand(.66,.87)
            if k>=(1 if bank else 2): continue
            rim=np.exp(-((d-1.28)/.28)**2)
            h[ix]+=.085*rim-.19*mark
            c[ix]=mix(c[ix],[74,104,134],mark*.63)+rim[...,None]*24
    # 드러난 흙과 지푸라기
    dirt=smooth(.66 if bank else .7,.79,fb(8)*.68+fine*.24+dust*.08)
    c=mix(c,mix([84,72,71],[153,135,108],fine),dirt)
    h-=dirt*.16
    straw=Image.new('L',(N,N))
    for i in range(48 if bank else 20):
        px,py=rand(0,N,2)
        for j in range(rng.integers(3,11)):
            p=rand(-16,16,2)+[px,py]
            line(straw,p,p+rand(-23,23,2),int(rand(140,255)),rand(1,3.6))
    a=blur(straw,.4)
    c=mix(c,[116,88,53],a*.72)-blur(straw,3)[...,None]*36
    h+=a*.11
    save('bank' if bank else 'snow',c,h,1.65)
def ice():
    a=fb(4)
    fine=fb(50)
    mid=fb(10)
    grain=noise(510)
    h=fine*.032+grain*.008
    c=mix([12,42,70],[63,158,164],smooth(.2,.8,.72*a+.28*mid))
    c+=((mid-.5)*42+(fine-.5)*20+(grain-.5)*8)[...,None]
    # 먼 층의 얼음 단면, 얇고 비스듬한 박리
    for k in range(3):
        im=Image.new('L',(N,N))
        def split(p,a,length,w,lum,depth):
            for j in range(int(length/27)+1):
                a+=rand(-.26,.26)
                q=p+np.array([np.cos(a),np.sin(a)])*rand(12,46)
                t=rand(.58,1)
                e=p+(q-p)*.45+rand(-2.6,2.6,2)
                line(im,p,e,int(lum*t),max(1,round(w*t)))
                line(im,e,q,int(lum*t),max(1,round(w*t)))
                if depth and rand()<.19: split(q,a+rng.choice([-1,1])*rand(.52,1.37),rand(45,200),w*.5,lum*.8,depth-1)
                p=q
        for i in range([10,7,5][k]):
            split(rand(0,N,2),rand(0,6.28),rand(380,1170),rand(1.3,4.4),255,2)
        f=blur(im,[2,1,.48][k])
        thin=blur(im,5)
        layer=sum(np.roll(f,(i,i//2),axis=(0,1)) for i in range(1,24))/23
        c=mix(c,[7,30,64],np.minimum(1,np.roll(layer,7,0)*2.4))
        c=mix(c,[152,231,233],np.minimum(1,layer*2.8)*(.28+k*.15))
        c=mix(c,[222,253,255],np.minimum(1,f+thin*.46)*[.39,.58,.98][k])
        if k==2: h+=.055*thin-.12*f
    # 층층의 기포. 둥근 테와 안쪽에 맺힌 빛
    for i in range(46):
        px,py=rand(0,N,2)
        r=rand(3,14)
        for j in range(17):
            u,v=rng.normal(0,21,2)
            ix,(xx,yy)=patch(px+u,py+v,22)
            rr=r*rand(.12,1)*(1-j/23)
            d=np.hypot(xx,yy*1.12)/rr
            rim=np.exp(-((d-.86)/.15)**2)
            q=smooth(1.1,.65,d)
            c[ix]=mix(c[ix],[195,245,243],(q*(.38-.19*np.clip(yy/rr,-1,1))+.4*rim)*rand(.27,1))
    frost=smooth(.56,.8,mid*.46+a*.25+fine*.22+grain*.07)
    c=mix(c,[176,213,223],frost*.69)
    save('ice',c,h+frost*.08,1.4)
# 왼쪽부터 눈솔, 갈대, 하얀깃의 깃털
def sprigs():
    global rng,rand
    rng=np.random.default_rng(217)
    rand=rng.uniform
    im=Image.new('RGBA',(1536,512))
    d=ImageDraw.Draw(im)
    def pen(p,q,col,w): d.line([tuple(p),tuple(q)],col,max(1,int(w)))
    def oval(x,y,w,h,col): d.ellipse((x-w,y-h,x+w,y+h),col)
    def spray(x,y,ang,length):
        co,si=np.cos(ang),np.sin(ang)
        for i in range(70):
            t=i/70
            p=np.array([x+co*t*length,y+si*t*length])
            a=ang+(-1)**i*rand(.34,1.27)
            q=p+np.array([np.cos(a),np.sin(a)])*rand(22,57)*(1-.6*t)
            pen(p,q,rng.choice(['#113738','#174e4b','#225f56','#397662','#568b72','#70a187']),rand(3,7))
            pen(p*.5+q*.5,q,'#91bca2',1)
        pen((x,y),(x+co*length,y+si*length),'#4a4534',4)
    pen((256,499),(256,54),'#57412e',16)
    spots=[]
    for i in range(12):
        for side in (-1,1):
            py=454-i*30+rand(-13,13)
            a=-1.57+side*rand(.77,1.19)
            length=min(204/(np.abs(np.cos(a))+.07),rand(165,228)*(1-i*.053))
            spray(256,py,a,length)
            for j in range(3):
                r=rand(.26,.97)
                px=256+np.cos(a)*length*r
                yy=py+np.sin(a)*length*r
                spray(px,yy,a-side*.78,min(64,yy-30))
                if rand()<.82: spots.append((px,yy,rand(22,46)))
    # 가지에 눌어붙은 눈의 높이와 빛
    yy,xx=np.mgrid[:512,:512]
    h=np.zeros_like(xx,dtype='f')
    for x0,y0,w in spots:
        w=min(w*.91,x0-4,506-x0)
        q=np.hypot((xx-x0)*.8,yy-y0+(xx-x0)*np.sign(256-x0)*.38)
        h=np.maximum(h,np.sqrt(np.maximum(0,w*w-q*q)))
    h=np.array(Image.fromarray((h*5).astype('uint8')).filter(ImageFilter.GaussianBlur(5)))/5
    dy,dx=np.gradient(h)
    mask=smooth(3,7,h+noise(102)[:512,:512]*3)
    rgb=mix([90,134,161],[255,252,243],np.clip(.44-dy*.42-dx*.29+h*.012,0,1))
    im.alpha_composite(Image.fromarray(np.dstack([rgb,mask*255]).astype('uint8')))
    for j in range(36):
        px=rand(690,839)
        a=rand(-.64,.64)
        L=rand(130,322)
        p=np.array([px,509])
        for k in range(18):
            t=k/18
            q=p+np.array([np.sin(a*t*2),-np.cos(a*t*2)])*L/18
            pen(p,q,'#9b7546' if j%2 else '#d5b973',10*(1-t))
            p=q
    for j in range(8):
        p=np.array([rand(694,842),503])
        q=np.array([rand(580,950),rand(86,302)])
        pen(p,q,'#69472a',6)
        pen(p+2,q+2,'#ecc274',3)
        a=(q-p)/np.linalg.norm(q-p)
        for t in range(62):
            b=q+a*t*1.2
            w=np.sin(t/62*np.pi)**.5*12
            oval(*b,w,6,'#a06d41')
            pen(b,b+np.array([rand(-w,w),-rand(3,12)]),'#ffda90',5)
            if t%3==0: oval(b[0]-w*.6,b[1],w*.65,4,'#ecfaff')
    for i in range(420):
        t=i/420
        px=1260+67*t*t
        py=459-i
        for side in (-1,1):
            w=np.sin(t*np.pi)**.68*(116+side*28)*(1-.2*t)
            if (i+side*12)%89<4: w*=.66
            shade=int(145+65*t+side*20+rand(-8,12))
            pen((px,py),(px+w*side,py-w*.63),(shade,min(255,shade+20),min(255,shade+37)),4)
    for j in range(450):
        t=j/450
        pen((1259+68*t*t,494-j),(1260+68*t*t,493-j),'#fff6de',9-6*t)
    im.save(out/'n_2sprigs.webp',quality=91,method=6)
# 큰 얼음판의 두께, 갈라진 면에 모인 빛, 층층이 갇힌 공기
def plates():
    global rng,rand
    rng=np.random.default_rng(591)
    rand=rng.uniform
    u=x+.032*(fb(8)-.5)+.004*(fb(54)-.5)
    v=y+.036*(fb(7)-.5)+.004*(fb(55)-.5)
    d=np.ones_like(x)
    e=d.copy()
    light=d.copy()
    # 넓은 판 틈에만 작은 조각이 무리져 떠오른다
    seeds=rand(0,1,(13,2))
    for k in (2,7,9):
        seeds=np.vstack([seeds,seeds[k]+rng.normal(0,.064,(3,2))])
    for px,py in seeds:
        dx=(u-px+.5)%1-.5
        dy=(v-py+.5)%1-.5
        a=np.hypot(dx,dy)
        light=np.where(a<d,rand(.5,.86)+dx*.86-dy*.63,light)
        e=np.minimum(e,np.maximum(d,a))
        d=np.minimum(d,a)
    gap=e-d
    width=smooth(.3,.69,fb(6)*.73+fb(25)*.27)
    depth=light*(.48+.52*smooth(0,.065,gap))+.26*(fb(5)-.5)
    depth=blur(Image.fromarray(np.clip(depth*255,0,255).astype('uint8')),3.6)
    edge=np.exp(-gap*(780-475*width))*(.12+.67*width)
    edge+=np.roll(edge,(5,2),(0,1))*.24
    bubbles=np.zeros_like(x)
    for i in range(54):
        px,py=rand(0,N,2)
        for j in range(16):
            ix,(xx,yy)=patch(px+rng.normal(0,13),py+rng.normal(0,16)+j,15)
            r=rand(3,12)*(1-j*.046)
            q=np.hypot(xx,yy*1.21)/r
            w=.55*np.exp(-((q-.84)/.14)**2)+smooth(1,.72,q)*(.37-.26*np.clip(yy/r,-1,1))
            bubbles[ix]=np.maximum(bubbles[ix],w*(1-j*.04))
    c=np.clip(np.dstack([depth,edge,bubbles])*255,0,255).astype('uint8')
    Image.fromarray(c).save(out/'t_2plates.webp',quality=92,method=6)
# 떨어질 자리에 휘감기는 눈가루와 깨진 얼음
def landing():
    r=np.random.default_rng(273)
    im=Image.new('RGBA',(1024,1024))
    d=ImageDraw.Draw(im)
    def point(a,rad):
        return (512+rad*np.cos(a),512+rad*np.sin(a))
    for a,rad,span in [(0,329,1.76),(2.08,356,1.46),(3.88,328,1.95)]:
        for j in range(56):
            s=r.uniform(0,.72)
            e=min(1,s+r.uniform(.16,.64))
            h=rad+r.normal(0,26)
            pts=[point(a+t*span,h+68*(.5-t)) for t in np.linspace(s,e,26)]
            d.line(pts,(190,239,255,int(r.uniform(33,110))),int(r.uniform(3,18)))
    im=im.filter(ImageFilter.GaussianBlur(8))
    # 얼음 금 위에서도 눈 조각이 읽히도록 안쪽에 얇은 푸른 그늘
    v,u=np.mgrid[-512:512,-512:512].astype('f')
    a=np.arctan2(v,u)
    dist=np.hypot(u,v)+5*np.sin(7*a)+8*np.sin(3*a)
    edge=smooth(235,302,dist)*smooth(343,310,dist)*(.81+.19*np.cos(3*a))
    shade=Image.new('RGBA',im.size,(19,70,111))
    shade.putalpha(Image.fromarray((edge*175).astype('uint8')))
    im=Image.alpha_composite(shade,im)
    d=ImageDraw.Draw(im)
    for k in range(3):
        a=k*2*np.pi/3
        for j in range(3):
            pts=[point(a+t*1.84+j*.18,394-96*t-22*j) for t in np.linspace(.06,.95-j*.14,42)]
            d.line(pts,[(49,115,159,173),(243,255,255,237),(201,245,255,148)][j],[12,9,5][j])
    for i in range(113):
        a=r.uniform(0,2*np.pi)
        x0,y0=point(a,r.uniform(264,436))
        w=r.uniform(2,12)
        d.ellipse((x0-w,y0-w,x0+w,y0+w),(232,252,255,int(r.uniform(120,255))))
    for i in range(21):
        a=(i+r.uniform(-.29,.29))*2*np.pi/21
        x0,y0=point(a,r.uniform(277,397))
        w=r.uniform(14,35) if i%3 else r.uniform(42,60)
        h=w*r.uniform(.45,.85)
        b=a+r.uniform(-.43,.55)
        def p(u,v):
            return (x0+u*w*np.sin(b)+v*h*np.cos(b),y0-u*w*np.cos(b)+v*h*np.sin(b))
        pts=[p(-1,0),p(-.39,-.83),p(.46,-.67),p(1,.28),p(.19,1),p(-.66,.73)]
        d.polygon(pts,(107,188,222,248))
        d.line(pts+[pts[0]],(36,98,142,185),8,joint='curve')
        d.polygon([pts[0],pts[1],pts[2],p(.39,.16),p(-.51,.4)],(252,255,255,255))
        d.polygon([pts[2],pts[3],pts[4],p(.39,.16)],(174,235,254,255))
        d.line(pts[:3],(255,255,255,255),7)
    im=im.resize((512,512),Image.Resampling.LANCZOS)
    im.putalpha(im.getchannel('A').point(lambda a: round(a/8)*8))
    im.save(out/'n_2land.webp',quality=84,method=6)
if __name__=='__main__':
    if 'land' in sys.argv:
        landing()
        sys.exit()
    if 'plates' in sys.argv:
        plates()
        sys.exit()
    if 'snow' in sys.argv:
        snow(False)
        snow(True)
        sys.exit()
    if 'sprigs' in sys.argv:
        sprigs()
        sys.exit()
    snow(False)
    snow(True)
    ice()
    plates()
    sprigs()
    landing()
