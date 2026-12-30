# 먹빛 서고. 판재의 옹이와 닥 섬유, 비단에 그린 산수
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import numpy as np
import math

out = Path(__file__).resolve().parents[1]/'app/assets'
R=np.random.default_rng(612)
rand=R.uniform
N=1024
y,x=np.mgrid[:N,:N].astype('f')/N
def noise(w,h,u=x,v=y):
    a=R.normal(size=(h,w)).astype('f')
    def parts(t,n):
        f=t*n
        i=np.floor(f).astype(int)
        t=f-i
        return i%n,(i+1)%n,t*t*(3-2*t)
    i,j,s=parts(u,w)
    k,l,t=parts(v,h)
    return ((1-t)*(a[k,i]*(1-s)+a[k,j]*s)+t*(a[l,i]*(1-s)+a[l,j]*s)).astype('f')
def rgb(a):
    return Image.fromarray(np.clip(a,0,255).astype('uint8'))
def save(im,name,q=87):
    im.save(out/('t_6'+name+'.webp'),quality=q,method=6)
def floor():
    # 나뭇결이 옹이를 돌아 흐른다
    v=y+.0008*noise(7,12)+.00024*noise(43,58)
    a=np.floor(v*14).astype(int)%14
    u=x+rand(0,1,14)[a]
    tone=R.normal(0,6,(14,2))[a,np.floor(u*2).astype(int)%2]
    b=(v*14)%1
    t=v+.0027*noise(4,21)+.001*noise(8,32)
    knots=0
    for i in range(22):
        q=x-rand(0,1);p=y-rand(0,1)
        q=(q+.5)%1-.5;p=(p+.5)%1-.5
        d=np.hypot(q*.42,p+.04*q)
        t+=.024*p*np.exp(-d*d*1550)*820
        knots+=np.exp(-d*d*4400)*(np.sin(d*1330)*11-12)-np.exp(-d*d*40000)*45
    grain=noise(8,150,x,t)*4+noise(23,372,x,t)*4+noise(54,622,x,t)*2+np.sin(t*837)*2.5
    wear=noise(6,6)*4+noise(9,27)*3+noise(50,85)*2+noise(366,468)*2
    joint=np.minimum(np.abs((u*2+.5)%1-.5)*512,np.minimum(b,1-b)*N/14)
    line=np.exp(-joint**2*.53)
    light=np.exp(-((b-.037)*47)**2)*18+np.exp(-((u*2%1-.006)*320)**2)*14
    nail=np.hypot((abs((u*2+.5)%1-.5)*512-9), (abs(b-.5)-.27)*72)
    pins=np.exp(-nail*nail*.37)
    value=grain+wear+knots+tone+light-55*line-44*pins
    c=np.array([157,136,119])+value[...,None]*[1,.96,.89]
    save(rgb(c),'oak',91)
    h=grain*.004+wear*.002+knots*.002-.4*line-.18*pins
    dx,dy=[(np.roll(h,1,k)-np.roll(h,-1,k)) for k in [1,0]]
    n=np.dstack([dx,-dy,np.ones_like(h)])
    save(rgb(127.5+127.5*n/np.linalg.norm(n,axis=2,keepdims=True)),'oak_n',85)

def paper(w=512,h=512,base=(232,222,198)):
    v=R.normal(0,4,(h,w))
    for i,d in [(12,4),(37,3),(136,3)]:
        v+=np.asarray(Image.fromarray(R.normal(0,d,(i,i)).astype('f')).resize((w,h),3))
    m=rgb(base+v[...,None])
    dr=ImageDraw.Draw(m,'RGBA')
    for i in range(w*h//65):
        a,b=rand(0,w),rand(0,h)
        dx,dy=rand(-22,22),rand(-8,8)
        dr.line([(a,b),(a+dx*.5,b+dy*.45+1),(a+dx,b+dy)],(96,63,44,28) if i%3 else (255,255,245,91),1)
    return m
def dash(dr,u,v,dx,dy,w,col):
    k=rand(-.23,.23)
    for j in range(25):
        t=j/24
        a=u+t*dx-dy*k*math.sin(t*3.14)
        b=v+t*dy+dx*k*math.sin(t*3.14)
        r=w*(1.02-t**2)*(.8+rand(0,.25))
        dr.ellipse((a-r,b-r,a+r,b+r),col)
def strokes(d,u,v,s,n,col):
    for j in range(n):
        for _ in range(R.integers(2,6)):
            dash(d,u+rand(-12,10)*s,v+rand(-10,9)*s,rand(-18,18)*s,rand(-9,23)*s,rand(1.8,4.8)*s,col)
        v+=rand(38,62)*s
def seal(d,x,y,r):
    c=(168,47,38)
    d.rectangle((x-r,y-r,x+r,y+r),outline=c,width=3)
    for i in range(6):
        a=x+rand(-.8,.8)*r
        d.line((a,y-r*.78,a,y+r*.8,a+rand(-.5,.5)*r,y+r*.8),c,2)
def sheet(i):
    m=paper(base=[(237,229,210),(242,233,216),(233,224,201),(236,227,206)][i])
    d=ImageDraw.Draw(m,'RGBA')
    if i!=0:
        for j in range(2 if i==1 else 5):
            strokes(d,417-46*j,68+rand(0,38),.74,R.integers(4,10),(47,51,57,int(rand(65,190))))
        seal(d,390,421,18)
    if i==3:
        for j in range(40):
            a,b=R.normal([108,355],[43,51]); r=rand(1,9) if j else 49
            d.ellipse((a-r,b-r,a+r,b+r),(29,40,53,139))
    Y,X=np.mgrid[:512,:512]
    corner=np.exp(-((X-459)/93)**2-((Y-51)/101)**2)
    z=np.minimum.reduce([X-32-9*np.sin(Y*.011+i),474-X-6*np.sin(Y*.012)+3*i, Y-30+6*np.sin(X*.013+i)-corner*19,476-Y-9*np.sin(X*.01+i)])
    if i==0 or i==2:
        for j in range(140):
            u,v=rand(18,483),rand(21,477)
            d.line((u,v,u+rand(-24,24),v+rand(-6,6)),(95,78,59,43),2)
    if i==0:
        for j in range(2):strokes(d,401-j*42,108,1.05,5,(72,85,86,53))
    z=z+R.normal(0,.97,z.shape)
    mask=rgb((z+.2)*255)
    a=np.exp(-np.maximum(0,z)*.059)
    light=np.sin((X+Y)*.018+i)
    m=rgb(np.asarray(m)+(a*(light*32-17)-21*np.exp(-((z-10)/7)**2)+38*np.exp(-((z-2)/3)**2)+corner*36*np.cos(z*.068))[...,None])
    shadow=ImageChops.offset(mask.filter(ImageFilter.GaussianBlur(9)),8,13).point(lambda a:a*.73)
    contact=ImageChops.offset(mask.filter(ImageFilter.GaussianBlur(4)),3,5).point(lambda a:a*.52)
    shadow=ImageChops.lighter(shadow,contact)
    out=Image.new('RGBA',m.size,(30,22,23,0));out.putalpha(shadow)
    out.paste(m,(0,0),mask)
    return out
def land():
    m=paper(1536,512,(227,215,178))
    d=ImageDraw.Draw(m,'RGBA')
    d.ellipse((674,56,863,245),(197,65,43,238))
    for j,c in enumerate([(137,159,151),(86,128,133),(42,84,96),(24,49,64)]):
        a=np.arange(1536)
        z=165+74*j+52*np.sin(a*.009+j*5)+24*np.sin(a*.025+j)+42*np.sin(a*.016-j*2)
        z+=np.interp(a,np.arange(0,1536,11),R.normal(0,7,len(a[::11])))+R.normal(0,2,len(a))
        for i,b in enumerate(z):
            d.line((i,b,i,512),c+(int(rand(185,250)),))
            if i%3==0:d.line((i,b,i-18,b+rand(8,105)),(238,216,168,48),2)
        for _ in range(28):
            a=rand(0,1536);b=rand(228,330)+58*j
            d.ellipse((a-113,b,a+113,b+rand(1,8)),(245,233,192,92))
    def branch(x,y,l,a,w):
        u,v=x+l*math.cos(a),y+l*math.sin(a)
        d.line((x,y,u,v),(32,47,51),max(1,int(w)))
        if w>2:
            for b in [-1,1]:branch(u,v,l*rand(.57,.92),a+rand(.23,.79)*b,w*.65)
        else:
            for j in range(16):
                p,q=u+rand(-19,19),v+rand(-7,5)
                d.ellipse((p-6,q-4,p+6,q+4),(18,49,50,180))
    for x,y,l,a in [(66,466,120,-1.1),(1398,489,134,-2.1),(1038,488,59,-1.7)]:branch(x,y,l,a,16)
    for j in range(9):
        u=rand(335,649);v=rand(48,139)
        d.line((u-13,v-3,u,v+4,u+10,v-6),(32,54,65),3)
    seal(d,1470,101,18)
    return m
def frame(d,c,k):
    d.rectangle((k,k,511-k,511-k),outline=c,width=5)
    for a in range(4):
        for j in [0,1]:
            p=[(k,77),(60,77),(60,59),(42,59),(42,94),(97,94),(97,k)]
            d.line([(511-x if a%2 else x,511-y if a>1 else y) for x,y in (p if j else [(b,a) for a,b in p])],c,4)
def atlas():
    m=Image.new('RGBA',(2048,2048))
    def put(i,a):m.paste(a,(i%4*512,i//4*512))
    grain=noise(90,7)*9+noise(382,16)*11+noise(9,4)*6+noise(333,96)*4
    put(0,rgb(214+grain[::2,::2]).convert('RGB'))
    for i in [1,2,3,7,12,13,14]:
        a=paper(base=(218,208,175) if i==2 else (193,177,138) if i==12 else (68,49,43) if i==7 else (45,76,77) if i==3 else (157,43,29) if i==13 else (231,229,211))
        d=ImageDraw.Draw(a,'RGBA')
        if i==2:
            for j in range(120):
                p=rand(0,512);d.line((0,p,512,p+rand(-4,4)),(75,46,27,82),R.integers(1,5).item())
        elif i==1:
            for j in (18,44,405,475):d.rectangle((0,j,512,j+12),(104,78,54))
            d.rectangle((113,198,396,389),(102,78,56))
            d.rectangle((142,213,369,374),(255,246,205))
            for j in range(4):d.line((186,247+31*j,rand(249,343),246+31*j),(83,68,51),11)
        elif i==14:
            for j in range(0,513,128):
                d.line((0,j,512,j),(73,41,32),13);d.line((j,0,j,512),(73,41,32),13)
                for k in range(0,513,128):d.regular_polygon((j,k,43),4,45,outline=(95,55,38),width=7)
            frame(d,(94,48,36),18)
        else:
            c=(228,181,94)
            frame(d,c,19)
            if i==12:
                for j in range(5):strokes(d,395-j*59,82,.87,7,(42,53,58,161))
                seal(d,99,396,18)
            else:
                for j in range(12):
                    t=j*math.pi/6
                    def p(x,y):return 256+x*math.cos(t)-y*math.sin(t),256+x*math.sin(t)+y*math.cos(t)
                    d.line([p(32,0),p(105,28),p(157,0),p(105,-28),p(32,0)],c,5)
                for r in [43,164,179]:d.ellipse((256-r,256-r,256+r,256+r),outline=c,width=5)
                if i==3:d.rectangle((369,52,450,249),(243,218,163));strokes(d,411,83,.72,4,(48,47,45))
        put(i,a)
    m.paste(land(),(0,512))
    for i in range(4):put(8+i,sheet(i))
    u,v=np.mgrid[-1:1:512j,-1:1:512j]
    a=Image.new('RGBA',(512,512),(20,13,21));a.putalpha(rgb(173*np.maximum(0,1-u*u-v*v)**2))
    put(15,a)
    save(m,'silk',86)
def scroll():
    # 들뜬 양 끝의 그늘과 비단 테
    base=paper(1024,1024,(228,224,215))
    p=np.asarray(land().resize((928,655),1)).astype(float)
    y,x=np.mgrid[:655,:928]
    k=(.62-.36*np.exp(-((x-464)/290)**2-((y-414)/271)**2))[...,None]
    pl=np.asarray(base)[170:825,48:976].astype(float)
    base.paste(rgb(pl*(1-k)+(p*[.84,.93,1.06]+14)*k),(48,170))
    d=ImageDraw.Draw(base,'RGBA')
    for i in [0,1]:
        d.rectangle((0,0 if i==0 else 907,1024,117 if i==0 else 1024),(49,87,92))
        for z in [0,103]:
            for x in range(-30,1055,50):
                a=i*907+z+5
                d.line((x-25,a,x,a+9,x+25,a),(227,180,96),3)
        for y in [57+i*907]:
            for x in range(-10,1060,76):
                for a in range(4):
                    angle=a*math.pi/2
                    l=x+13*math.cos(angle);q=y+13*math.sin(angle)
                    d.ellipse((l-11,q-11,l+11,q+11),outline=(215,183,115),width=3)
    d.rectangle((24,138,1000,885),outline=(74,81,63),width=3)
    d.rectangle((33,147,991,876),outline=(118,83,48),width=2)
    for i in range(5):strokes(d,857-i*34,211,.58,6,(31,38,42,114))
    seal(d,837,454,15)
    v,u=np.mgrid[:1024,:1024]
    r=np.minimum(v,1023-v)
    light=1-.43*np.exp(-r/22)+.1*np.exp(-((r-42)/12)**2)
    save(rgb(np.asarray(base)*light[...,None]),'silkRoad',87)

def landing():
    # 먹이 마른 붓자국과 그 위로 감겨 드는 한지 조각
    rng=np.random.default_rng(609)
    r=rng.uniform
    a=Image.new('RGBA',(1024,1024))
    d=ImageDraw.Draw(a)
    def p(t,dist):
        return (512+dist*math.cos(t),512+dist*math.sin(t))
    for j in range(5):
        t=j*math.tau/5+r(-.13,.13)
        for i in range(44):
            radius=r(278,345)
            length=r(.46,1.25)
            v=r(-.07,.19)
            q=[p(t+v+length*f,radius+43*f+6*math.sin(5*f+i)) for f in np.linspace(0,1,30)]
            d.line(q,(25,57,73,int(r(77,207))),int(r(2,10)))
    for j in range(145):
        theta=r(0,math.tau)
        x,y=p(theta,r(213,465))
        size=3+17*r(0,1)**4
        d.ellipse((x-size,y-size,x+size,y+size),(27,56,68,int(r(120,248))))
    for j in range(12):
        t=math.tau*j/12+r(-.155,.155)
        x,y=p(t,r(285,390))
        angle=t+r(-1.06,.75)
        w=r(24,44)
        h=r(42,85)
        def q(u,v):
            return (x+u*w*math.cos(angle)-v*h*math.sin(angle),y+u*w*math.sin(angle)+v*h*math.cos(angle))
        shape=[q(-.86,-1),q(.49,-.87),q(1,-.54),q(.69,.19),q(.88,.93),q(-.6,.88),q(-1,.48),q(-.7,-.19)]
        d.polygon([(u+6,v+10) for u,v in shape],(12,36,50,153))
        d.polygon(shape,(249,242,209,255),outline=(33,65,76,235),width=5)
        d.polygon([shape[0],shape[1],shape[3],shape[7]],(192,191,162,250))
        d.line([q(-.35,-.56),q(.02,-.23),q(-.38,.03),q(-.28,.35)],(29,59,70,220),9)
        d.line([q(.21,.1),q(.31,.52)],(48,71,79,216),6)
    a=a.resize((512,512),Image.Resampling.LANCZOS)
    a.putalpha(a.getchannel('A').point(lambda v:round(v/17)*17))
    save(a,'land',78)

if __name__=='__main__':
    floor()
    atlas()
    scroll()
    landing()
