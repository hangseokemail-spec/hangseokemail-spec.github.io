# 3번 불가마 대장간. 재가 앉은 판석, 숯, 굳은 쇳물과 화덕 벽
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from tex import N, st

OUT = Path(__file__).resolve().parents[1] / 'app' / 'assets'
F = np.float32
def noise(n, seed, octaves=1, decay=.53, stretch=1):
    # 양쪽 두 칸을 감싸서 확대한다
    r = np.random.default_rng(seed)
    field = np.zeros((N,N), F)
    for j in range(octaves):
        w, h = n*2**j, int(n*stretch)*2**j
        a = r.uniform(-1,1,(h,w)).astype(F)
        im = Image.fromarray(np.pad(a,2,mode='wrap'))
        field += decay**j*np.asarray(im.resize((N,N), Image.Resampling.BICUBIC, (2,2,w+2,h+2)))
    return field

def mix(a,b,t):
    return a+(b-a)*t[...,None]

def color(v,r,g,b):
    return v[...,None]+np.array([r,g,b],F)

def grad(h,k=1):
    return [(np.roll(h,-k,i)-np.roll(h,k,i))/(2*k) for i in (1,0)]

def smooth(h,k=1):
    for i in (0,1):
        h = (np.roll(h,k,i)+2*h+np.roll(h,-k,i))*.25
    return h

def light(h):
    x,y = grad(smooth(h,3),4)
    return np.clip((x*.72+y)*42,-32,36)

def save(name,c,h,mean,strength,q=84):
    # 색과 높이에 같은 이음매를 쓴다
    stem = OUT / ('t_3'+name)
    c += mean-(c[...,0]*.299+c[...,1]*.587+c[...,2]*.114).mean()
    im = Image.fromarray(np.clip(c+.5,0,255).astype('uint8'))
    im = Image.fromarray(np.pad(np.asarray(im),((8,8),(8,8),(0,0)),mode='wrap'))
    # 가장자리와 먼 벽은 작게, 싸우는 바닥은 큰 그림으로
    size = {'slag':512,'wall':768}.get(name,1024)
    pad = size//256
    im = im.resize((size+2*pad,)*2, Image.Resampling.LANCZOS)
    im.crop((pad,pad,size+pad,size+pad)).save(stem.with_suffix('.webp'),quality=q,method=6)
    h = np.asarray(Image.fromarray(h.astype(F)).resize((size,size), Image.Resampling.BOX))
    x,y = grad(smooth(h))
    strength *= size/1024
    n = np.dstack([-x*strength,y*strength,np.ones_like(x)])
    n /= np.linalg.norm(n,axis=2,keepdims=True)
    Image.fromarray((n*127.5+127.5).astype('uint8')).save(str(stem)+'_n.webp',quality=86,method=6)

def patch(cx,cy,rx,ry):
    x = np.arange(-rx,rx+1)
    y = np.arange(-ry,ry+1)
    return np.ix_((y+int(cy))%N,(x+int(cx))%N),x.astype(F),y[:,None].astype(F)

def chips(c,h,r,count,scale,metal=.24,clusters=0):
    # 나뭇결이 남은 숯과 얇게 벗겨진 쇠비늘
    piles = r.integers(N,size=(clusters,2))
    for j in range(count):
        if clusters and j%3:
            cx,cy = piles[j%clusters]+r.normal(0,scale*1.65+24,2)
        else:
            cx,cy = r.integers(N,size=2)
        iron = r.random()<metal
        size = 3+scale*r.random()**3
        radius = int(size*1.6+4)
        ix,x,y = patch(cx,cy,radius,radius)
        a = r.uniform(0,6.28)
        u,v = (x*np.cos(a)+y*np.sin(a))/size,(y*np.cos(a)-x*np.sin(a))/size
        v /= r.uniform(.10,.46) if iron else r.uniform(.33,.85)
        taper = .08+.25*(j%5)/4
        d = np.maximum.reduce([abs(u)+v*.14,abs(v)-taper*u,abs(u+v)*.69,abs(u-v)*.58])
        al = st(-1,1,(1-d)*size)
        top = st(.1,.24,1-d)
        sh = st(1.42,.76,d)*.38
        c[ix] *= 1-sh[...,None]
        if iron:
            tone = r.uniform(111,170)+32*(v<-.08)+29*(u<-.6)-38*(d>.8)
            face = color(tone,-7,1,9) if j%4 else color(tone,12,6,-24)
        else:
            split = np.cos(v*10+u*1.4+r.uniform(0,6))
            cut = st(.61,.87,split)
            end = u+.31*v<-.6
            ridge = st(.17,.03,abs(v+.42+.11*u))
            tone = r.uniform(22,51)+top*(25-19*cut)+30*end-16*(v>.38)+ridge*27
            face = color(tone,-1,1,4)
            h[ix] += al*(top*.45+ridge*.2-cut*.37)
        c[ix] = mix(c[ix],face,al)
        h[ix] += al*(.36+.65*top)*min(1,size/14)

def clamps(c,h,points,r):
    # 깨진 판을 잡는 나비장과 두드려 박은 못
    for cx,cy,a in points:
        ix,x,y = patch(cx,cy,80,80)
        a += r.uniform(-.09,.09)
        u,v = abs(x*np.cos(a)+y*np.sin(a)),abs(y*np.cos(a)-x*np.sin(a))
        d = np.minimum.reduce([55-u,10+u*.21-v,68-u-v])
        bevel = st(0,5,d)
        nail = np.hypot(u-39,v)
        head = st(9,4,nail)
        tone = 52+bevel*32+head*76-33*st(3,0,abs(nail-9))+r.normal(0,5,d.shape)
        al = st(-1,1,d)
        c[ix] *= 1-.48*st(-10,1,d)[...,None]
        c[ix] = mix(c[ix],color(tone,-4,1,5)+head[...,None]*np.array([21,6,-19],F),al)
        h[ix] += (8+bevel*1.6+head*2.4-h[ix])*al

def dents(c,h,r):
    # 망치가 겹쳐 찍힌 자리
    for _ in range(28):
        cx,cy = r.integers(N,size=2)
        a = r.uniform(0,6.28)
        for _ in range(r.integers(2,7)):
            rad = r.uniform(8,29)
            reach = int(rad*1.7)
            ix,x,y = patch(cx+r.normal()*38,cy+r.normal()*38,reach,reach)
            a += r.normal()*.36
            u,v = (x*np.cos(a)+y*np.sin(a))/rad,(y*np.cos(a)-x*np.sin(a))/(rad*.72)
            d = (u**4+v**4)**.25
            hollow = st(1,.56,d)
            lip = st(.24,0,abs(d-1))
            h[ix] += lip*.36-hollow*1.45
            c[ix] += (lip*14-hollow*18)[...,None]

def splits(r,starts):
    # 모서리에서 뻗는 가느다란 금
    im = Image.new('L',(N,N))
    pen = ImageDraw.Draw(im)
    def trace(x,y,a,length,branch):
        for j in range(length):
            ang = a+r.normal()*.49
            step = r.uniform(9,24)
            dx,dy = step*np.cos(ang),step*np.sin(ang)
            x,y = x%N,y%N
            for ox in (0,N if x<32 else -N):
                for oy in (0,N if y<32 else -N):
                    pen.line((x+ox,y+oy,x+dx+ox,y+dy+oy),255,max(1,int(5*(1-j/length))))
            x,y = x+dx,y+dy
            if branch and j==length//2:
                trace(x,y,a+r.choice([-1,1])*.94,4,False)
    for x,y,a in starts:
        trace(x,y,a,r.integers(6,15),True)
    return smooth(np.asarray(im,F)/255)

def blocks(wall):
    r = np.random.default_rng(316 if wall else 307)
    wide = noise(5,47+wall,5)
    grain = noise(55,61,4,.62)
    fine = noise(251,52,3)
    soot = st(.18,1.12,noise(4,75+wall,6,.61)+.16*grain)
    wx,wy = [noise(9,i,6,.58)*(14 if wall else 7) for i in (2,3)]
    edge = np.full((N,N),-80,F)
    tint = np.zeros_like(edge)
    rock = np.zeros_like(edge)
    starts = []
    joints = []
    raised = np.zeros_like(edge)
    # 엇갈려 판을 놓고 모서리를 깎는다
    rows = 10 if wall else 7
    heights = r.uniform(.78,1.24,rows)
    ys = np.rint(heights.cumsum()/heights.sum()*N).astype(int)
    for j,y1 in enumerate(ys):
        y0 = 0 if not j else ys[j-1]
        n = r.integers(5,8) if wall else r.integers(4,7)
        widths = r.uniform(.72,1.28,n) if wall else r.uniform(.48,1.52,n)
        xs = np.rint(widths.cumsum()/widths.sum()*N).astype(int)
        off = r.integers(N)
        for i,x1 in enumerate(xs):
            x0 = 0 if not i else xs[i-1]
            w,b = (x1-x0)/2,(y1-y0)/2
            if not wall:
                joints.append((off+x0,y0+b,0))
                joints.append((off+x0+w,y0,np.pi/2))
            if r.random()<.39:
                starts.append((off+x0+w*r.uniform(.4,1.6),y0,r.uniform(.72,2.42)))
            ix,x,y = patch(off+x0+w,y0+b,int(w)+80,int(b)+80)
            u,v = x+wx[ix],y+wy[ix]
            u = u+v*r.uniform(-.036,.036)
            v = v+u*r.uniform(-.026,.026)
            dx,dy = w-abs(u),b-abs(v)
            d = np.minimum(dx,dy)
            for sx,sy in ((1,1),(1,-1),(-1,1),(-1,-1)):
                cut = r.uniform(8,46) if r.random()<.85 else r.uniform(48,85)
                d = np.minimum(d,(w-sx*u+(b-sy*v)*r.uniform(.64,1.36)-cut)*.72)
            for _ in range(r.integers(4,12)):
                q,t = (dx,v/b) if r.random()<.5 else (dy,u/w)
                d = np.minimum(d,q+abs(t-r.uniform(-1,1))*r.uniform(80,320)-r.uniform(4,23))
            if not wall and w>180 and r.random()<.24:
                d = np.minimum(d,abs(v+u*r.uniform(-.08,.08)+3*grain[ix]+r.uniform(-.24,.24)*b))
            chosen = d>edge[ix]
            edge[ix] = np.maximum(d,edge[ix])
            tint[ix] = np.where(chosen,r.uniform(-1,1),tint[ix])
            raised[ix] = np.where(chosen,r.uniform(0,1),raised[ix])
    if wall:
        # 벽돌이 빠진 곳에는 뒤쪽 암반이 드러난다
        fissure,shade = fractures(7,r)
        # 돌출된 암반이 줄눈을 따라 벽돌을 파고든다
        intrusion = noise(4,42,4,.47)*126+grain*10+fine*2
        boundary = .64*np.maximum(edge,0)-.54*fissure-intrusion+17
        rock = st(12,-12,boundary)
        edge = np.where(boundary>0,np.minimum(edge,boundary),np.minimum(fissure,-boundary))
        tint = tint*(1-rock)+shade*rock
        raised = raised*(1-rock)+rock*(shade*.5+.5)
        soot = st(-.03,1.06,noise(8,14,5,.59,.5)+grain*.19+wide*.39)
    crack = splits(r,starts)*(1-rock)
    d = edge-3-2.6*grain-1.4*fine
    shoulder = np.maximum(12,24+8*grain+10*rock)*(1.35 if wall else 1)
    face = st(-2,shoulder,d)
    rim = st(0,9,d)*st(shoulder+10,9,d)
    joint = st(17,-3,d)
    h = face*(6+raised*1.6+rock*1.2)-crack*1.7+wide*1.7+grain*.58+fine*.13
    v = tint*(21 if wall else 14)+wide*12+grain*8+fine*5-31*soot-47*joint+rim*15-crack*37
    scuff = noise(29,135,4,.65,2)
    v += (st(.27,.04,abs(scuff+.16*grain))-.35)*st(.01,.65,wide)*14
    h += scuff*.27
    c = color(v,122,118,115)
    if wall:
        scar = noise(12,103,4,.62,5)
        scale = st(.22,.82,scar+grain*.19)
        h += scale*(1+rock*.66)
        c += (scale*15-13*soot-7*rock*(1-face))[...,None]
        c += ((1-rock)*(1-.89*soot))[...,None]*np.array([15,-2,-9],F)
        c += rock[...,None]*np.array([-9,-4,0],F)
        ashcoat = st(.32,.92,noise(9,801,5,.68)+.28*grain+.35*joint)
        c = mix(c,color(8*grain+4*fine,97,92,86),ashcoat*.56)
        h += ashcoat*(1.2+joint*1.6)
    else:
        c += (tint+.52*grain)[...,None]*np.array([-8,0,8],F)
        c += soot[...,None]*np.array([2,-2,-4],F)
        dents(c,h,r)
        clamps(c,h,[joints[i] for i in (3,16,26,47,60)],r)
        chips(c,h,r,940,10,.62,29)
        chips(c,h,r,112,22,.63,17)
    c += light(h)[...,None]
    if wall:
        # 굴 벽은 첫째 축이 높이다
        c,h = c.transpose(1,0,2),h.T
    save('wall' if wall else 'slab',c,h,105 if wall else 111,.9 if wall else .75,88)


def embers(c,h,r,dust):
    # 가운데가 갈라지고 끝에 흰 재가 앉은 숯
    for _ in range(27):
        cx,cy = r.integers(N,size=2)
        ix,x,y = patch(cx,cy,100,100)
        a = r.uniform(0,6.28)
        u = (x*np.cos(a)+y*np.sin(a))/r.uniform(36,68)
        v = (y*np.cos(a)-x*np.sin(a))/r.uniform(10,24)
        v += u*u*.21+.08*dust[ix]
        end = u+.21*v+.07*np.cos(v*7)
        d = np.maximum(abs(v)+.1*u,abs(end))
        m = st(1,.9,d)
        split = st(.79,.96,np.sin(12*v+u*2+dust[ix]*.52))
        split = np.maximum(split,st(.09,.01,abs(v-.06*u))*st(.64,-.18,u))
        white = st(.23,.78,.45*v+end+dust[ix]*.65)
        value = 53+19*(v<-.36)-19*(v>.35)-26*split+white*87+8*dust[ix]
        c[ix] *= 1-.38*st(1.55,.86,d)[...,None]
        c[ix] = mix(c[ix],color(value,-1,1,3),m)
        h[ix] += m*(2.3-.9*abs(v)-split*.9-white*.64)

def ash():
    r = np.random.default_rng(319)
    bank = noise(5,68,6,.61)
    # 쓸린 재의 결을 따라 얇은 층이 포개진다
    y = np.arange(N,dtype=F)[:,None]
    wind = noise(3,127,4,.38)
    phase = 6.283*y*9/N+wind*5+bank*1.7
    streak = noise(8,28,5,.6,4)*.56+np.sin(phase)*.58
    dust = noise(47,90,5,.69)
    grit = noise(241,32,3,.7)
    fold = st(.3,.02,abs(streak*.55+bank*.65-.1))
    drift = st(-.58,.88,bank+.27*streak+.18*dust)
    ridge = st(.54,.96,np.sin(phase*3+dust*.4))*drift
    v = drift*36+streak*12+dust*9+fold*7+grit*6+ridge*15
    h = bank*2.2+streak*.93+dust*.62+fold*.48+grit*.15+ridge*.44
    c = color(v,89,88,89)
    c += drift[...,None]*np.array([9,6,-2],F)
    chips(c,h,r,1620,12,.24,43)
    embers(c,h,r,dust)
    chips(c,h,r,262,36,.27,22)
    # 잿가루가 낮은 곳을 살짝 덮는다
    film = st(.39,1.04,bank+streak*.42+dust*.16)
    c = mix(c,color(10*grit+8*dust,158,153,145),film*.4)
    c += light(h)[...,None]
    save('ash',c,h,112,.83)

def fractures(n,r):
    # 가까운 중심 두 개만 찾는다
    pitch = N/n
    wx,wy = [noise(7,i,6,.56)*37 for i in (11,57)]
    near = np.full((N,N),1e9,F)
    far = near.copy()
    tone = np.zeros_like(near)
    span = int(pitch*1.66+95)
    for j in range(n):
        for i in range(n):
            cx,cy = (np.array([i,j])+r.uniform(.06,.94,2))*pitch
            ix,x,y = patch(cx,cy,span,span)
            d = (x+wx[ix])**2+(y+wy[ix])**2
            old = near[ix]
            far[ix] = np.minimum(far[ix],np.maximum(d,old))
            near[ix] = np.minimum(old,d)
            tone[ix] = np.where(d<old,r.uniform(-1,1),tone[ix])
    return (np.sqrt(far)-np.sqrt(near))*.5,tone

def slag():
    r = np.random.default_rng(327)
    d,tone = fractures(8,r)
    crust = noise(9,316,5,.61)
    grit = noise(92,39,4,.61)
    pits = st(.69,1.1,noise(112,52,3,.65))
    hot = st(.08,1.17,noise(7,24,5,.58)+.16*grit)
    pool = st(.01,.88,noise(11,83,4,.54)+.26*grit)
    wave = noise(6,82,4,.48,2)
    flow = np.sin(wave*11+crust*3+grit*.84)*st(-.6,.68,crust)
    flake = st(.24,.03,abs(noise(14,95,5,.6)-.06))*st(.08,.85,crust)
    face = st(4,36+crust*8,d)
    h = face*(6+tone*1.3)+crust*2.4+grit*.5-pits*1.12-flake*1.6+flow*.82
    v = 28*tone+crust*20+grit*8-28*pits+face*64-22*flake+flow*10+light(h)
    c = color(v,44,51,57)
    d = np.maximum(0,d+grit*1.6+wave*1.2)
    seam = st(12*hot+2,hot,d)*hot
    c[...,0] += st(49,0,d)*hot*65
    heat = st(.24,.94,hot*.6+pool*.4)
    c = mix(c,color(heat*10,94,17,29)+heat[...,None]*np.array([66,-4,0],F),seam)
    core = st(4*hot+1,.6*hot,d)*st(.63,.94,hot*.68+pool*.32)
    # 붉은 겉과 노란 속이 만나는 곳은 희게 식힌다
    c = mix(c,np.array([221,223,218],F),st(.0,.42,core))
    yellow = st(.54,.98,core)
    c = mix(c,np.array([239,253,157],F),yellow)
    # 저장할 때 빨강과 노랑이 주황으로 번지지 않게 한다
    core = st(145,212,c[...,1])*st(30,70,c[...,1]-c[...,2])
    halo = smooth(smooth(core,2),4)
    c = mix(c,c.mean(axis=2,keepdims=True),st(.03,.32,halo)*(1-core)*.7)
    save('slag',c,h,104,.84,89)


def skin():
    # 쇠의 찍힌 자국, 통나무 결, 가마 벽돌을 한 그림에 담는다
    r = np.random.default_rng(34)
    y,x = np.mgrid[:N,:N].astype(F)/N
    a = noise(5,33,5)
    b = noise(67,34,4,.63)
    c = noise(222,38,3)
    steel = 185+26*a+22*b+13*c
    h = .44*b
    rgb = color(steel,0,0,0)
    for _ in range(4):
        dents(rgb,h,r)
    steel = rgb[...,0]+light(h)*1.8-55*st(.56,1,noise(23,47,4)+b*.16)
    grain = noise(79,61,4,.57,.1)
    phase = x*6.283185*51+noise(10,54,4,.43,.3)*7+grain
    wood = 184+grain*45+22*a+13*c-61*st(.62,1,np.sin(phase))-.42*light(grain)
    u,v = x*4+.024*b+.028*a,y*8+.026*b+.036*a
    u += (v//1)*.5
    tone = r.uniform(-22,22,(8,4))[v.astype(int)%8,u.astype(int)%4]
    d = np.minimum((.5-abs(u%1-.5))*2,.5-abs(v%1-.5))+.009*c
    brick = 74+st(.01,.09,d)*(105+tone+14*a+18*b+16*c)+light(st(.03,.12,d)*3)
    im = Image.fromarray(np.clip(np.dstack((steel,wood,brick)),0,255).astype('uint8'))
    im.resize((1024,1024),Image.Resampling.LANCZOS).save(OUT/'t_3skin.webp',quality=91,method=6)


def shade():
    # 위쪽 들보와 매단 사슬의 그림자
    im = Image.new('L',(N,N),255)
    pen = ImageDraw.Draw(im)
    for x,w,d in [(159,63,71),(284,18,94),(1234,26,100),(1416,105,49),(1546,14,89)]:
        pen.rectangle((x-w,0,x+w,N),d)
    for y in range(0,N,256):
        pen.rectangle((1220,y,1534,y+35),96)
    for y in range(-11,13):
        a = 90*y+36
        x = 642+int(157*np.cos(a*6.283185/N))
        w = 19 if y%2 else 38
        for b in [a,N+a]:
            pen.rounded_rectangle((x-w,b-61,x+w,b+61),w,outline=41,width=17)
    fog = im.filter(ImageFilter.GaussianBlur(46))
    layers = Image.blend(im.filter(ImageFilter.GaussianBlur(11)),fog,.44)
    layers.resize((512,512),Image.Resampling.LANCZOS).save(OUT/'t_3shade.webp',quality=89,method=6)

def sweep():
    # 빗자루가 그린 재의 활꼴, 밑에 남은 검댕, 쇠비늘의 빛을 따로 담는다
    r = np.random.default_rng(336)
    dust = noise(17,388,6,.64)
    sand = noise(147,384,4,.69)
    soot = st(.13,1.04,noise(5,309,6,.63)+dust*.32+sand*.16)
    furrow = np.zeros_like(dust)
    scale = np.zeros_like(dust)
    for j in range(13):
        cx,cy = r.integers(N,size=2)
        a = r.uniform(0,6.28)
        ix,x,y = patch(cx,cy,568,568)
        u,v = x*np.cos(a)+y*np.sin(a),y*np.cos(a)-x*np.sin(a)
        w = r.uniform(265,492)
        u /= w
        v += r.uniform(71,202)*u*u+6*dust[ix]+sand[ix]*1.6
        rim = v/(w*.32)+.23*u
        comb = .54*np.sin(.22*v+u*2.3)+.28*np.sin(.71*v+2*u)+.18*np.sin(v*1.51)
        reach = 1-u*u-rim*rim+.24*dust[ix]+comb*.19+.19*sand[ix]
        h = st(-.36,.56,reach)*(.55+.22*comb+.15*dust[ix]+.16*sand[ix])
        furrow[ix] = np.maximum(furrow[ix],h)
        soot[ix] = np.maximum(soot[ix],st(-.82,.87,reach-.49*rim))
        for _ in range(71):
            t = r.normal(0,.51)
            b = r.normal(-31,73)-126*t*t
            q,x,y = patch(cx+w*t*np.cos(a)-b*np.sin(a),cy+w*t*np.sin(a)+b*np.cos(a),31,31)
            ang = a+r.normal(0,1.12)
            length = r.uniform(3,14)
            dx = (x*np.cos(ang)+y*np.sin(ang))/length
            dy = (y*np.cos(ang)-x*np.sin(ang))/r.uniform(1.4,4.8)
            d = np.maximum(abs(dx)+dy*.21,abs(dy)+.39*dx)
            flake = st(1.15,.64,d)*(.66+.32*(dy<0))*r.uniform(.45,1.14)
            if r.random()<.62:
                scale[q] = np.maximum(scale[q],flake)
            else:
                soot[q] = np.maximum(soot[q],st(1.56,.69,d*.69))
                furrow[q] *= st(.9,1.6,d*.69)
    im = Image.fromarray(np.clip(np.dstack((furrow,soot,scale))*255,0,255).astype('uint8'))
    im.resize((1024,1024),Image.Resampling.LANCZOS).save(OUT/'t_3sweep.webp',quality=91,method=6)

def seals():
    # 두 문턱에 새긴 망치와 쇠먹이. 높이가 바뀌는 자리를 따라 닳은 쇳빛
    tiles = []
    for boss in (False,True):
        im = Image.new('L',(1024,1024))
        p = ImageDraw.Draw(im)
        def poly(points,v):
            p.polygon([(512+x,512+y) for x,y in points],v)
        def disk(x,y,r,v):
            p.ellipse((512+x-r,512+y-r,512+x+r,512+y+r),v)
        def frame(s,cut,v):
            poly([(-s,-s+cut),(-s+cut,-s),(s-cut,-s),(s,-s+cut),(s,s-cut),(s-cut,s),(-s+cut,s),(-s,s-cut)],v)
        for s,cut,v in [(511,142,1),(501,137,3),(475,131,2),(465,129,4),(458,127,2),(430,127,1),(421,126,3),(415,125,2)]:
            frame(s,cut,v)
        for d in (-1,1):
            for x in range(-320,321,80):
                for a,b in [(x,445*d),(445*d,x)]:
                    disk(a,b,13,1)
                    disk(a,b,9,5 if x%160 else 4)
            for t in (-1,1):
                for x,y in [(365,365),(406,313),(313,406)]:
                    disk(d*x,t*y,19,1)
                    disk(d*x,t*y,12,4)
                poly([(x*d,y*t) for x,y in [(370,154),(370,272),(269,371),(151,371)]],3)
                poly([(x*d,y*t) for x,y in [(357,209),(357,259),(252,357),(208,357)]],4)
        if boss:
            # 뿔에서 이어진 눈썹과 불을 삼키는 이빨
            for d in (-1,1):
                def mirror(q,v):
                    poly([(x*d,y) for x,y in q],v)
                mirror([(0,-207),(169,-170),(304,-242),(375,-351),(357,-111),(263,-3),(323,97),(212,155),(126,297),(0,359)],1)
                mirror([(0,-179),(177,-143),(285,-174),(229,-19),(298,82),(181,137),(110,283),(0,332)],3)
                mirror([(154,-118),(312,-218),(362,-308),(327,-132),(242,-45)],4)
                mirror([(18,-58),(249,-127),(194,-23),(64,3)],1)
                mirror([(44,-51),(211,-98),(175,-44),(70,-18)],6)
                mirror([(77,39),(232,3),(264,69),(192,78),(141,220),(117,93)],4)
                mirror([(0,69),(100,42),(135,241),(0,304)],1)
                for x in (21,66,110):
                    mirror([(x-13,76),(x+13,70),(x+9,257-x*.41),(x-8,263-x*.41)],5)
            poly([(-86,-194),(-58,-261),(-48,-213),(11,-356),(42,-255),(83,-293),(79,-187),(0,-123)],4)
            poly([(-45,-2),(0,-67),(45,-2),(0,52)],4)
        else:
            for s,v in [(399,1),(383,4),(367,3),(345,1)]:
                poly([(0,s),(s,0),(0,-s),(-s,0)],v)
            for d in (-1,1):
                def hammer(x,y,w,h,c,v):
                    points=[(-w+c,-h),(w-c,-h),(w,-h+c),(w,h-c),(w-c,h),(-w+c,h),(-w,h-c),(-w,-h+c)]
                    poly([((a+x+b+y)*.707*d,(b+y-a-x)*.707) for a,b in points],v)
                hammer(0,28,37,258,15,1)
                hammer(0,28,22,246,10,4)
                hammer(0,239,34,29,11,3)
                hammer(0,-177,154,78,24,1)
                hammer(0,-177,140,64,20,4)
                hammer(0,-177,91,53,9,3)
                hammer(0,-177,24,61,6,4)
        v = np.array(im)
        colors = [[0,0,0],[39,32,32],[76,65,60],[89,88,87],[158,116,63],[119,92,67],[241,185,83]]
        base = np.array(colors,F)[v]
        height = np.array([0,0,2,4,6,4,7],F)[v]
        grain = noise(60,202,4,.62)[::2,::2]
        tarnish = noise(9,92+boss,5,.65)[::2,::2]
        wear = st(.52,1.26,tarnish+.42*grain)
        h = smooth(smooth(height,2))+grain*.27-wear*1.84
        x,y = grad(h,2)
        shine = np.clip((x*.64+y)*91,-47,105)
        val = tarnish*14+grain*11+shine-27*wear
        c = np.clip(base+val[...,None],9,255)
        c[v==0] = 0
        tiles.append(c)
    im = Image.fromarray(np.hstack(tiles).astype('uint8'))
    im.resize((1024,512),Image.Resampling.LANCZOS).save(OUT/'t_3seals.webp',quality=91,method=6)

def filings():
    # 떨어질 자리로 말려드는 쇠비늘과 가느다란 쇳밥
    rng = np.random.default_rng(3107)
    im = Image.new('RGBA',(1536,1536))
    pen = ImageDraw.Draw(im)
    def chip(angle,rad,w,h,turn,bright):
        a = angle+np.pi*.5+turn
        u,v = np.cos(a),np.sin(a)
        x,y = 256+rad*np.cos(angle),256+rad*np.sin(angle)
        def points(seq,dy=0):
            return [(3*(x+w*p*u-h*q*v),3*(y+w*p*v+h*q*u+dy)) for p,q in seq]
        outline = [(-1,-.38),(-.65,-1),(.84,-.58),(1,.18),(.41,.9),(-.78,.75)]
        pen.polygon(points(outline,2),(15,35,55,166))
        pen.polygon(points(outline),(35,57,80,249))
        pen.polygon(points([(-1,-.38),(-.65,-1),(.84,-.58),(.46,.09),(-.65,.31)]),
                    (bright-39,bright-14,bright,252))
        pen.polygon(points([(-.65,-1),(.84,-.58),(-.42,-.33)]),
                    (219,243,255,245) if bright>140 else (89,122,148,212))
        pen.polygon(points([(.84,-.58),(1,.18),(.41,.9),(.46,.09)]),
                    (111,153,179,239) if bright>140 else (44,65,87,215))
    for i in range(7):
        a = i*360/7+rng.uniform(-9,9)
        radius = rng.uniform(156,201)
        for j in range(3):
            r = radius-j*4
            pen.arc(tuple(3*b for b in (256-r,256-r,256+r,256+r)),a+j*2,a+rng.uniform(9,16),
                    [(147,199,224,94),(53,92,126,161),(195,221,238,97)][j],rng.integers(3,9).item())
    for i in range(112):
        a = rng.uniform(0,2*np.pi)
        r = np.clip(rng.normal(178,23),125,225)
        size = rng.uniform(1,5)
        chip(a,r,size*1.5,size,rng.uniform(-1,1),int(rng.integers(79,226)))
    for i in range(19):
        a = (i+rng.uniform(-.28,.28))*2*np.pi/19
        r = 174+13*np.sin(a*4)+rng.uniform(-17,17)
        gap = i in (1,2,6,11,12,16)
        chip(a,r,rng.uniform(16,30),rng.uniform(9,18),rng.uniform(-.9,.45),
             int(rng.integers(78,112) if gap else rng.integers(174,249)))
        if i%3 and not gap:
            chip(a+.11,r+27,rng.uniform(9,18),rng.uniform(4,10),rng.uniform(-.38,.78),194)
    im = im.resize((512,512),Image.Resampling.LANCZOS)
    im.putalpha(im.getchannel('A').point(lambda a: round(a/17)*17))
    im.save(OUT/'t_3land.webp',quality=80,method=6)

if __name__ == '__main__':
    blocks(False)
    ash()
    slag()
    blocks(True)
    skin()
    shade()
    sweep()
    seals()
    filings()
