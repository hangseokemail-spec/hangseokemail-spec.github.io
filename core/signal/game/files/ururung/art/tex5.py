# 도깨비 장터. 눌린 흙과 짚, 얇게 갈라진 박석, 좌판의 겉감
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
out=Path(__file__).resolve().parents[1]/'app/assets'
N=1024
R=np.random.default_rng(510)
rand=R.uniform
def noise(n,m=None,size=N):
    m=m or n
    a=R.random((m,n),dtype='f')
    def axis(n):
        x=np.arange(size)*n/size
        i=x.astype(int)
        f=(x-i).astype('f')
        return i,(i+1)%n,f*f*(3-2*f)
    i,j,f=axis(n)
    k,l,g=axis(m)
    q=a[:,i]*(1-f)+a[:,j]*f
    return q[k]*(1-g[:,None])+q[l]*g[:,None]
def fb(n,m=None):
    return sum(noise(n*k,(m or n)*k)*w for k,w in [(1,.5),(2,.26),(4,.15),(8,.09)])
def sat(x):
    return np.clip(x,0,1)
def sm(x):
    t=sat(x)
    return t*t*(3-2*t)
def mix(x,y,t):
    return x*(1-t[...,None])+y*t[...,None]
def save(name,c,h,k):
    def put(key,q,v):
        Image.fromarray(np.clip(q,0,255).astype('uint8')).save(out/('t_5'+key+'.webp'),quality=v,method=6)
    put(name,c,88)
    dx,dy=[k*(np.roll(h,1,a)-np.roll(h,-1,a)) for a in (1,0)]
    v=np.dstack([dx,-dy,np.ones_like(h)])
    put(name+'_n',127.5+127.5*v/np.linalg.norm(v,axis=2,keepdims=True),79)
def patch(x,y,r):
    t=np.arange(-r,r+1)
    return np.ix_((int(y)+t)%N,(int(x)+t)%N),np.meshgrid(t,t)
def ground(bank=False):
    wide=fb(4,6)
    dust=fb(45)
    grit=noise(668)
    tint=fb(12)
    wear=fb(19,4)
    trace=sm((.035-abs(wear-.5))/.035)*sm((wide-.48)*7)
    t=sm((wide*.46+tint*.34+wear*.2-.25)*2)
    c=mix([67,66,60] if bank else [124,97,79],[144,121,80] if bank else [196,163,119],t)
    c+=((dust-.5)*51+(grit-.5)*26-14*trace)[...,None]
    h=wide*.51+tint*.25+dust*.17+grit*.04-trace*.06
    # 돌 틈의 서늘한 그늘과 모서리에 비친 빛
    for i in range(760 if bank else 520):
        r=rand(7,35 if bank else 25) if i<64 else rand(1,6)
        ix,(x,y)=patch(*rand(0,N,2),int(r*1.6)+2)
        a=rand(0,6.28)
        u=(x*np.cos(a)+y*np.sin(a))/r
        v=(y*np.cos(a)-x*np.sin(a))/r*rand(1.04,1.86)
        d=(abs(u)**2.8+abs(v)**2.8)**.357+.09*np.cos(np.arctan2(v,u)*3+a)+.14*(grit[ix]-.5)
        b=sm((1-d)*3)
        q=sm((1-d)*8)
        l=np.clip(.95-.28*(x+y)/r+(.5-dust[ix])*.2,.52,1.3)
        c[ix]*=(1-.41*sm((1.31-d)*3))[...,None]
        c[ix]=mix(c[ix],np.array([148,138,120])*rand(.7,1.25)*l[...,None],q)
        h[ix]+=b*.29
    for i in range(109 if bank else 35):
        x,y=rand(0,N,2)
        a=rand(0,6.28)
        grass=rand()<(.67 if bank else .36)
        for j in range(R.integers(5,28 if bank else 12)):
            ix,(xx,yy)=patch(x+R.normal(0,25),y+R.normal(0,25),37)
            b=a+R.normal(0,.67)
            u=(xx*np.cos(b)+yy*np.sin(b))/rand(9,31)
            v=yy*np.cos(b)-xx*np.sin(b)+3*u*u
            d=abs(v)-rand(1.1,3.5)*sat(1-u*u)**.44
            mask=sat(.5-d)*(abs(u)<1)
            col=np.array([140,153,80] if grass else [247,207,124])*rand(.56,1.17)
            c[ix]*=(1-.36*sat(2.6-d)*sat(1.2-abs(u)))[...,None]
            c[ix]=mix(c[ix],col*(1+.13*np.sign(v)+.18*u)[...,None],mask)
            h[ix]+=mask*.086
    save('edge' if bank else 'road',c,h,1.65)
def stones():
    y,x=np.mgrid[:N,:N]/N
    fine=fb(51)
    field=fb(6)
    grit=noise(632)
    u=x*7+.13*fb(7)+.15*fine+.03*grit
    v=y*9+.25*fb(5)+.13*fine+.04*grit
    # 어긋나게 놓인 박석과 닳은 귀
    j=np.floor(v).astype(int)%9
    u+=rand(0,1,9)[j]
    i=np.floor(u).astype(int)%7
    phase=rand(0,6.28,(9,7))[j,i]
    f=abs(u%1-.5)
    g=abs(v%1-.5)
    d=.5-(f**6+g**6)**(1/6)+.024*np.sin(phase+u*4+v*5)
    slab=sm(d/.084)
    tone=rand(.18,.82,(9,7))[j,i]
    t=sm((tone*.37+field*.63-.14)*1.4)
    crack=sm((.021-abs(fb(10)-.5))/.02)*sm((.46-field)*12)
    c=mix([104,101,99],[185,166,140],t)
    c+=((fine-.5)*52+(grit-.5)*21-30*crack)[...,None]
    h=slab*.45+tone*.14+field*.39+fine*.24+grit*.03-.06*crack
    dy,dx=np.gradient(h)
    c*=((.52+.48*sm((d+.01)/.05))*np.clip(1-2.2*(dx+dy),.65,1.32))[...,None]
    save('stone',c,h,1.65)
# 네 칸씩. 나무, 짚, 천, 기와 / 창호, 구름, 귀면, 초롱 / 멍석, 유약, 이엉, 단청 / 풀, 종이꽃, 불꽃, 가죽
def skin():
    global R,rand
    R=np.random.default_rng(505)
    rand=R.uniform
    size=384
    y,x=np.mgrid[:size,:size]/size
    atlas=Image.new('RGBA',(size*4,size*4))
    def put(i,im):
        atlas.paste(im,(i%4*size,i//4*size))
    def paper(t,c=(255,255,255)):
        return Image.fromarray(np.clip(t[...,None]*c,0,255).astype('uint8')).convert('RGBA')
    def lines(n,m):
        return noise(n,m,size)-.5
    sc=lines(184,194)
    warp=lines(5,4)+.26*lines(12,7)
    wood=.89+lines(37,3)*.25+lines(132,6)*.16+.16*sc-.21*(np.sin(375*x+warp*11+y*2)>.72)
    put(0,paper(wood))
    put(1,paper(.86+lines(3,106)*.32+sc*.23-.25*((y*19+x*.7)%1<.15)))
    cloth=.92+.07*np.sin(x*508)+.07*np.cos(y*556)+sc*.18+lines(9,11)*.12
    put(2,paper(cloth))
    put(3,paper(.77+sc*.17+.14*lines(15,19)+.23*np.cos(12*np.pi*x)-.23*(y*5%1<.067)+.12*(y*5%1<.024)))
    t=.87+.19*np.sin(y*3.14)+sc*.1
    im=paper(t,(255,214,124))
    d=ImageDraw.Draw(im)
    for gap,w in [(48,6),(192,16)]:
        for i in range(0,385,gap):
            for j in range(2):
                p=[(i,0),(i,384)] if j else [(0,i),(384,i)]
                d.line(p,'#44232a',w)
                d.line(p,'#985339',w//2)
    put(4,im)
    dark='#391c21'
    gold='#ffde88'
    scarlet='#ba3633'
    def spiral(cx,cy,r,s=1):
        p=[(cx+s*r*(1-t)*np.cos(t*10),cy+r*(1-t)*np.sin(t*10)) for t in np.arange(0,1,.01)]
        d.line(p,dark,23)
        d.line(p,gold,12)
    im=paper(cloth,(155,42,32))
    d=ImageDraw.Draw(im)
    for i in [20,353]:
        d.rectangle((0,i,383,i+11),gold)
    for i in range(2):
        spiral(95+i*190,170,83)
        d.arc((39+i*190,180,242+i*190,294),10,149,gold,12)
    # 북통의 띠와 북면. 누런 가죽 위에 푸른 구름을 그린다
    band=im
    im=paper(.95+.13*sc+.04*warp,(247,221,174))
    d=ImageDraw.Draw(im)
    def oval(cx,cy,w,h,c,edge=dark,r=6):
        d.ellipse((cx-w,cy-h,cx+w,cy+h),c,edge,r)
    for r,c,w in [(177,'#683d2e',6),(164,'#23716b',13),(145,'#b66336',5)]:
        oval(192,192,r,r,None,c,w)
    def scroll(cx,cy,r,phase,turn=1):
        return [(cx+r*(1-t)*np.cos(phase+turn*t*10),cy+r*(1-t)*np.sin(phase+turn*t*10)) for t in np.arange(0,1,.008)]
    def curve(a,b,c,d):
        return [tuple((1-t)**3*np.array(a)+3*t*(1-t)**2*np.array(b)+3*t*t*(1-t)*np.array(c)+t**3*np.array(d)) for t in np.linspace(0,1,33)]
    # 바람에 꼬리가 늘어지는 구름과 여의두 무늬
    path=curve((61,222),(92,205),(92,142),(137,157))
    path+=curve((137,157),(164,70),(262,85),(255,155))
    path+=curve((255,155),(331,116),(330,225),(267,219))
    path+=curve((267,219),(176,211),(147,262),(61,222))
    d.polygon(path,'#30877f')
    d.line(path,'#163e44',15,joint='curve')
    d.line(path,'#7ac1a1',5,joint='curve')
    for xx,yy,r in [(199,165,39),(136,193,20),(276,183,21)]:
        p=scroll(xx,yy,r,np.pi*.52)
        d.line(p,'#184544',17,joint='curve')
        d.line(p,'#ffe6a5',9,joint='curve')
    p=curve((89,249),(169,287),(180,220),(285,247))
    d.line(p,'#963e2a',12,joint='curve')
    d.line(curve((137,276),(184,290),(203,249),(251,269)),'#236c6d',9,joint='curve')
    both=Image.new('RGBA',(384,384))
    both.paste(band.resize((192,384),Image.Resampling.LANCZOS),(0,0))
    both.paste(im.resize((192,384),Image.Resampling.LANCZOS),(192,0))
    put(5,both)
    # 귀면와. 둥글게 빚은 볼과 낮은 코, 말려 올라가는 눈썹과 수염
    im=Image.new('RGB',(384,384),'#223637')
    relief=Image.new('L',im.size,16)
    d=ImageDraw.Draw(im)
    clay=ImageDraw.Draw(relief)
    deep='#142f34'
    stone='#99a9a3'
    jade='#35867e'
    pale='#d9d3b8'
    def boss(x,y,w,h,color,k):
        box=(x-w,y-h,x+w,y+h)
        d.ellipse(box,color)
        clay.ellipse(box,k)
    def carve(p,w,color,k):
        for draw,c in [(d,color),(clay,k)]:
            draw.line(p,c,w,joint='curve')
            for x0,y0 in (p[0],p[-1]):
                draw.ellipse((x0-w/2,y0-w/2,x0+w/2,y0+w/2),c)
    for r,c,k in [(190,'#354c4e',82),(182,'#94a6a2',131),(173,deep,48),(165,jade,98),(152,'#718785',129)]:
        boss(192,192,r,r,c,k)
    for a0 in np.arange(0,2*np.pi,np.pi/16):
        boss(192+159*np.cos(a0),192+159*np.sin(a0),4,4,'#9fbfb0',144)
    # 입꼬리와 이
    for s in (-1,1):
        boss(192+102*s,208,45,52,'#a3afa6',157)
    for w,col,k in [(61,deep,52),(45,'#bac1ac',162),(31,deep,34)]:
        p=[(192+x0,276-54*(x0/94)**2) for x0 in range(-94,95)]
        carve(p,w,col,k)
    for i in range(-4,5):
        x0=i*19
        y0=268-54*(x0/94)**2
        carve([(192+x0,y0-4),(192+x0*1.06,y0+5)],15,pale,171)
    for s in (-1,1):
        def reflect(p):
            return [(192+s*x,y) for x,y in p]
        # 눈썹 끝에서 관자놀이까지 이어지는 구름결
        p=[(6,121),(23,103),(49,84),(78,74)]+scroll(96,104,35,-1.99)
        for w,col,k in [(43,deep,61),(31,jade,157),(12,'#a9ccbb',201)]:
            carve(reflect(p),w,col,k)
        for w,col,k in [(18,deep,58),(9,'#adc9b5',171)]:
            carve(reflect([(7,86),(32,66),(62,54)]),w,col,k)
        for r,col,k in [(45,deep,68),(36,stone,160),(29,pale,185),(20,deep,98)]:
            boss(192+s*(63 if r>20 else 59),154,r,r,col,k)
        boss(187+s*59,147,6,6,'#e8e4cc',207)
        # 말린 콧수염과 턱수염
        for p in [[(15,213),(39,222),(63,217),(86,203)]+scroll(119,184,28,3.04),
                  [(8,329),(43,325),(73,310)]+scroll(107,280,30,2.33,-1)]:
            for w,col,k in [(28,deep,64),(20,jade,149),(7,'#bed4c4',187)]:
                carve(reflect(p),w,col,k)
    boss(192,183,31,41,'#819a91',184)
    boss(192,199,56,28,deep,114)
    boss(192,195,50,25,stone,207)
    boss(192,186,28,20,'#bbc3ac',236)
    for s in (-1,1):boss(192+s*27,202,11,8,deep,101)
    # 잿물의 결, 돋을새김의 그늘
    h=np.asarray(relief.filter(ImageFilter.GaussianBlur(3.4)),dtype='f')
    dy,dx=np.gradient(h)
    light=np.clip(.91-.016*dx-.024*dy+.00075*h+.14*sc+.072*warp,.46,1.47)
    put(6,Image.fromarray(np.clip(np.asarray(im)*light[...,None],0,255).astype('uint8')))
    v=np.sin(y*np.pi)**.7
    put(7,paper((.67+.38*v+sc*.09-.12*(y*17%1<.2)-.16*(x*8%1<.04)),(255,246,207)))
    put(8,paper(.79+sc*.23+lines(5,94)*.29-.2*(x*9%1<.05)+.11*np.sin(129*y+np.pi*np.floor(49*x))+.08*np.sin(306*y)))
    put(9,paper(.84+sc*.08+lines(5,55)*.12+.14*np.cos(10*x)+.24*np.exp(-((x-.77)/.044)**2)))
    put(10,paper(wood*.95+lines(121,8)*.23-.22*(y*3%1<.06)))
    im=paper(cloth,(26,98,92))
    d=ImageDraw.Draw(im)
    for i in range(0,385,96):
        for r,c in [(48,'#4d2326'),(39,scarlet),(25,gold),(13,'#295463')]:
            oval(i,192,r,r*2,c,gold,3)
    for i in [42,327]:d.line((0,i,384,i),gold,13)
    put(11,im)
    im=Image.new('RGBA',(size,size))
    d=ImageDraw.Draw(im)
    for i in range(69):
        s=rand(-1,1)
        u=192+rand(-67,67)
        h=rand(94,348)*(1-.37*abs(s))
        b=np.clip(167*s,13-u,371-u)
        p=[(u+b*t*t,383-h*(t-.14*s*s*t**3)) for t in np.arange(0,1,.05)]
        c=R.choice(['#32725c','#518466','#7c995a','#d2ad5b','#8bba7b'])
        for j in range(19):
            d.line(p[j:j+2],c,int((19-j)**.8)+1)
        d.line(p,'#ebd983',1)
    put(12,im)
    im=Image.new('RGBA',(size,size))
    d=ImageDraw.Draw(im)
    for j in range(3):
        for i in range(9):
            r=163-44*j
            ang=i*6.283/9+j*.34
            p=[(192+r*np.cos(ang+t*.37)*np.cos(t)**.45,192+r*np.sin(ang+t*.37)*np.cos(t)**.45) for t in np.arange(-1.56,1.57,.05)]
            d.polygon(p,['#ce967c','#f3c6a6','ivory'][j],outline='#995137',width=5)
    oval(192,192,34,34,gold)
    put(13,im)
    e=np.abs(x-.52+.084*np.sin(8*y))
    f=np.hypot(e*3.4,(y-.68)*3)-1
    f=np.minimum(f,e*4.4+.9-1.34*y)
    im=paper(sat(.64-f),(128,255,248))
    im.putalpha(Image.fromarray((sat(.5-6*f)*255).astype('uint8')))
    put(14,im)
    put(15,paper(.9+lines(18,17)*.1+sc*.2-.2*np.hypot(x-.5,y-.5)**2))
    atlas.save(out/'t_5skin.webp',quality=90,method=6)
# 발치로 모이는 흙먼지와 부스러진 짚
def landing():
    rng=np.random.default_rng(518)
    pick=rng.uniform
    im=Image.new('RGBA',(1024,1024))
    d=ImageDraw.Draw(im)
    def pt(a,r):
        return 512+2*r*np.cos(a),512+2*r*np.sin(a)
    def arc(a,r,length,width,color):
        t=np.linspace(0,1,30)
        def xy(v,s):
            return pt(a+length*v,r+11*v+s*width*np.sin(np.pi*v)**.64)
        d.polygon([xy(v,1) for v in t]+[xy(v,-1) for v in t[::-1]],color)
    # 덩이마다 바깥쪽으로 흙먼지를 길게 뺀다
    groups=[((i+pick(-.24,.24))*np.pi/3,pick(150,193)) for i in range(6)]
    for a,r in groups:
        for i in range(18):
            t=pick(0,.66)
            x,y=pt(a+t,r+pick(-27,24)+37*t)
            h=pick(18,68)*(1-.94*t)
            d.ellipse((x-h,y-h,x+h,y+h),(169,158,136,int(132-120*t)))
    im=im.filter(ImageFilter.GaussianBlur(13))
    d=ImageDraw.Draw(im)
    for a,r in groups:
        arc(a-.08,r-15,pick(.26,.52),8,(55,95,122,166))
        arc(a+.04,r-17,pick(.13,.37),4,(165,218,218,208))
        arc(a+.2,r+17,pick(.27,.49),3,(241,229,189,153))
    for i in range(196):
        a=pick(0,6.283)
        r=pick(133,229)
        x,y=pt(a,r)
        h=pick(1.2,3.6)
        d.ellipse((x-h,y-h,x+h,y+h),(235,230,174,181))
    for i in range(45):
        a,r=groups[i%6]
        a+=pick(-.07,.6)
        r+=pick(-23,25)
        x,y=pt(a,r)
        w=pick(6,21)
        p=[pt(a+np.cos(t)*w/r,r+np.sin(t)*w*pick(.46,1.05)) for t in np.arange(0,6.2,1.05)]
        d.polygon(p,(63,70,87,237))
        d.polygon([p[0],p[1],p[2],p[3],(x,y)],(159,142,111,255))
        d.polygon([p[0],(x,y),p[4],p[5]],(219,207,164,255))
        d.line([p[4],p[5],p[0]],(255,249,212,216),3)
    for i in range(19):
        a,r=groups[i%6]
        a+=pick(.12,.79)
        r+=pick(-19,32)
        b=a+pick(.08,.26)
        e=r+pick(-37,29)
        p=[pt(a,r),pt((a+b)/2,(r+e)/2+3),pt(b,e)]
        d.line(p,(102,93,69,220),16)
        d.line(p,(240,219,130,255),10)
        d.line(p[:2],(255,250,205,255),4)
    im=im.resize((512,512),Image.Resampling.BICUBIC)
    im.putalpha(im.getchannel('A').point(lambda a:round(a/17)*17))
    im.save(out/'t_5land.webp',quality=82,method=5)
if __name__=='__main__':
    if 'land' not in sys.argv:
        if 'skin' not in sys.argv:
            ground()
            ground(True)
            stones()
        skin()
    if 'skin' not in sys.argv:landing()
