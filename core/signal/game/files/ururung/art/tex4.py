# 달빛 갯벌. 모래 주름과 갯지렁이 자국, 게가 밀어낸 모래알
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

out=Path(__file__).resolve().parents[1]/'app/assets'
N=1024
y,x=np.mgrid[:N,:N].astype('f')/N
r=np.random.default_rng(419)
rand=r.uniform
def noise(w,h=None,u=x,v=y):
    h=h or w
    a=r.random((h,w),dtype='f')
    def grid(t,n):
        f=(t*n)%n
        i=f.astype('i')
        k=f-i
        return i%n,(i+1)%n,k*k*(3-2*k)
    i,j,s=grid(u,w)
    k,l,t=grid(v,h)
    return ((1-t)*(a[k,i]*(1-s)+a[k,j]*s)+t*(a[l,i]*(1-s)+a[l,j]*s)).astype('f')
def cloud(f,g=None,u=x,v=y):
    return sum(noise(f*i,(g or f)*i,u,v)*a for i,a in [(1,.48),(2,.28),(4,.16),(8,.08)])
def ramp(a,b,t):
    t=np.clip((t-a)/(b-a),0,1)
    return t*t*(3-2*t)
def mix(a,b,t):
    return a+(np.asarray(b)-a)*t[...,None]
def put(n,a,q):
    Image.fromarray(np.clip(a,0,255).astype('uint8')).save(out/('t_4'+n+'.webp'),quality=q,method=6)
def patch(px,py,size):
    s=np.arange(-size,size+1)
    return np.ix_((int(py)+s)%N,(int(px)+s)%N),np.meshgrid(s,s)
def beach(name,lo,hi):
    mud=name=='mud'
    swell=cloud(4)
    grit=noise(561)
    fine=cloud(51)
    wet=cloud(4,6)
    sand=name!='shoal'
    bend=cloud(13)
    v=y+.085*swell+.009*bend+.029*np.sin(12.56637*x)
    if sand:
        v=y+.026*swell+.002*bend+.012*np.sin(12.56637*x)
    q=(v*(16 if sand else 7)+x*2)*np.pi*2
    strength=.3+.7*ramp(.21,.73,cloud(6))
    rim=np.cos(q-.56*np.sin(q))*strength
    # 모래 주름 한쪽은 은빛, 반대쪽은 물이 밴 그늘
    lip=(ramp(.84,1.,-np.cos(q+.54))-.79*ramp(.72,1.,-np.cos(q-.18)))*strength
    stripe=cloud(5,24,x,v)
    a=.45*swell+.41*wet+.14*stripe
    if sand:
        # 낮은 모래 등 사이의 가는 은빛 물금
        channel=ramp(.52,.99,-np.cos(q+.12))*(.44+.56*strength)
        c=mix(np.array(lo),hi,ramp(.21,.77,a))
        c+=((grit-.5)*8+(fine-.5)*13+(stripe-.5)*10)[...,None]
        c+=rim[...,None]*[10,7,4]+channel[...,None]*[2,12,23]
        h=a*.53+fine*.042+grit*.005+rim*.089+stripe*.1+.022*lip
    else:
        c=mix(np.array(lo),hi,ramp(.24,.75,a))
        c+=((grit-.5)*9+(fine-.5)*14+rim*22+(stripe-.5)*12)[...,None]
        c+=lip[...,None]*[23,25,28]
        h=a*.55+fine*.046+grit*.006+rim*.32+stripe*.14+.13*lip
    # 물이 고인 홈의 밝은 한쪽 테
    edge=ramp(.45,.51,wet)*ramp(.54,.51,wet)
    c+=edge[...,None]*np.array([9,11,13])
    h+=edge*.05
    for i in range(11 if mud else 2):
        px,py=rand(0,N,2)
        R=rand(7,16)
        ix,(u,v)=patch(px,py,36)
        d=np.hypot(u,v*1.09)/R+(fine[ix]-.5)*.29
        ao=ramp(1.03,.41,d)
        lip=np.exp(-((d-1.12)/.26)**2)
        c[ix]=mix(c[ix],[39,37,38],ao*.86)+(lip*(12+v/R*33))[...,None]
        h[ix]+=.22*lip-.51*ao
        for j in range(8):
            a=rand(0,6.28)
            l=R*rand(1.35,3.1)
            ix,(u,v)=patch(px+l*np.cos(a),py+l*np.sin(a),8)
            f=rand(1.8,5)
            d=np.hypot(u,v)/f
            h[ix]+=.17*ramp(1,.2,d)
            c[ix]+=(-v*14*ramp(1.52,.8,d))[...,None]
    # 깨진 자개와 해초 줄기
    for j in range(340 if mud else 124):
        px,py=rand(0,N,2)
        weed=j<11 and mud
        s=rand(12,37) if weed else rand(1,4)+rand()**8*11
        ix,(u,v)=patch(px,py,int(1.6*s)+2)
        a=rand(0,6.28)
        p=(u*np.cos(a)-v*np.sin(a))/s
        q=(v*np.cos(a)+u*np.sin(a))/s
        if weed:
            q+=.12*np.cos(p*6)
        d=np.hypot(p,q*(7 if weed else rand(1.1,2.6)))+.14*np.sin(p*6+q*9)
        mask=ramp(1.1,.79,d)
        shade=np.roll(mask,(2,1),(0,1))
        col=[76,91,50] if weed else r.choice([[234,217,185],[181,133,114],[99,88,78],[238,232,219],[103,101,101]])
        c[ix]=mix(c[ix]*(1-shade[...,None]*.31),col*(.99-.21*q+.08*np.sin(p*25))[...,None],mask)
        h[ix]+=.22*mask
    put(name,np.dstack([c,255-16*np.round(15*channel)]) if sand else c,89 if sand else 87)
    dx,dy=[(np.roll(h,1,i)-np.roll(h,-1,i))*1.65 for i in (1,0)]
    n=np.dstack([dx,-dy,np.ones_like(h)])
    put(name+'_n',127.5*(1+n/np.linalg.norm(n,axis=2,keepdims=True)),81)
def silt():
    # 물 빠진 개흙. 한 줄기씩 넓게 갈라졌다가 다시 만난다
    rng=np.random.default_rng(4050)
    s=cloud(5,6)
    g=cloud(19,23)
    fine=cloud(67)
    u=(x-.5)*12+.89*(s-.5)+.36*(g-.5)+.13*(fine-.5)
    a=(y-.5)*2*np.pi+.13*(s-.5)
    main=.04+1.25*np.cos(a-.38)+.29*np.sin(2*a+.7)
    fork=main-1.57*(1-np.cos(a+1.81+.17*np.sin(3*a)))+.26*np.sin(3*a-1)
    side=main+1.91*(1-np.cos(a+1.43))+.31*np.sin(4*a+.1)
    width=.54+.12*np.sin(3*a+.8)+.44*(s-.5)
    bank=np.minimum.reduce([abs(u-main)-width,abs(u-fork)-.43+.11*np.cos(4*a),abs(u-side)-.34-.13*np.sin(2*a)])
    water=ramp(.1,-.13,bank)
    gloss=ramp(.42,-.01,bank)
    slick=cloud(9,17,x,y+.09*s)
    c=mix(np.array([81,93,106]),[150,155,159],ramp(.21,.77,.6*s+.4*slick))
    c+=((g-.5)*32+(fine-.5)*25+(noise(490)-.5)*9)[...,None]
    c+=(slick-.5)[...,None]*[38,15,-9]
    # 젖은 턱과 달빛을 받는 한쪽 모서리
    slope=np.roll(gloss,3,0)-np.roll(gloss,-3,0)+np.roll(gloss,2,1)-np.roll(gloss,-2,1)
    c+=(-gloss*21+58*slope+14*ramp(.16,.0,abs(bank-.17)))[...,None]
    # 얕은 물가에 비치는 개흙과 가운데의 하늘빛
    sky=ramp(.04,-.41,bank+.24*(g-.5))
    pool=mix(np.array([89,124,145]),[158,193,214],sky)
    pool+=((slick-.5)*64+(fine-.5)*14)[...,None]
    c=mix(c,pool,water)
    c+=((6+76*ramp(.39,.63,.6*g+.4*slick))*ramp(.05,.012,abs(bank+.046)))[...,None]
    # 게가 밀어낸 둥근 개흙 알갱이
    for _ in range(52):
        px,py=rng.integers(N,size=2)
        if bank[py,px]<.27:continue
        R=rng.uniform(4.3,9)
        for j in range(9):
            t=rng.uniform(0,6.28)
            d=R*rng.uniform(1.65,3.6) if j else 0
            ix,(f,h)=patch(px+d*np.cos(t),py+d*np.sin(t),18)
            size=R*rng.uniform(.23,.45) if j else R
            q=np.hypot(f,h*1.09)/size
            if j:c[ix]+=(ramp(1.32,.21,q)*(-h/size*72+16))[...,None]
            else:
                c[ix]=mix(c[ix],[30,41,51],ramp(1.03,.44,q))
                c[ix]+=(np.exp(-((q-1.19)/.29)**2)*(18+29*h/R))[...,None]
    # 물새가 남긴 엇갈린 세 발가락
    for px,py,direction in [(392,608,-.61),(592,391,.56),(684,802,-.93),(249,258,.62)]:
        for i in range(6):
            px+=np.sin(direction)*34+(-1)**i*11
            py-=np.cos(direction)*34
            if bank[int(py)%N,int(px)%N]<.24:continue
            ix,(f,h)=patch(px,py,22)
            cut=np.hypot(f+np.sin(direction)*3,h-np.cos(direction)*3)*.78
            for j in [-1,0,1]:
                t=direction+j*.81+rng.uniform(-.16,.16)
                l=15-abs(j)*4
                v=np.clip((f*np.sin(t)-h*np.cos(t))/l,0,1)
                cut=np.minimum(cut,np.hypot(f-v*l*np.sin(t),h+v*l*np.cos(t))+v*1.1)
            mark=ramp(3.,.9,cut)
            c[ix]+=(27*np.roll(mark,2,0)-57*mark)[...,None]
    # 투명한 곳도 개흙 색이 남도록 알파에 물길을 따로 담는다
    put('silt',np.dstack([c,15+16*np.round(15*water)]),91)
def grain():
    # 왼쪽은 판재의 옹이와 도끼 자국, 오른쪽은 갯바위의 층과 소금꽃
    a=cloud(5)
    v=y+a*.113+cloud(19)*.019
    wood=cloud(8,107,x,v)
    g=cloud(25)
    vein=cloud(6,34,x,v+x)
    t=155+72*wood+27*np.cos(360*v+wood*4)+55*noise(14,266,x,v)
    b=123+100*g+80*vein+55*(noise(397)-.5)-55*ramp(.33,.15,vein)
    put('grain',np.where(x<.5,t,b),89)
    # 밀도가 다른 거품과 흐르는 반사광
    rip=cloud(13,78,x,y+.038*cloud(7,12))
    a=cloud(11)
    foam=cloud(66)
    put('wash',np.dstack([rip,a,foam])*255,88)
def ledge():
    # 물이 깎아낸 판과 틈. 알파에 고인 물의 깊이를 담는다
    a,b=4,7
    warp=cloud(5)
    g=cloud(16)
    u=x*a+.86*(warp-.5)+.21*(g-.5)
    v=y*b+.39*np.sin(6.283185*x)+1.25*(cloud(6)-.5)+.32*(g-.5)
    left,top=np.floor(u).astype('i'),np.floor(v).astype('i')
    seed=rand(.1,.9,(b,a,3))
    first=second=9
    tone=0
    for j in [-1,0,1]:
        for i in [-1,0,1]:
            k,l=left+i,top+j
            p=seed[l%b,k%a]
            d=np.hypot(u-k-p[:,:,0],v-l-p[:,:,1])
            tone=np.where(d<first,p[:,:,2],tone)
            second=np.minimum(second,np.maximum(first,d))
            first=np.minimum(first,d)
    gap=second-first
    slip=cloud(3,29,x,y+x+.13*warp)
    trough=ramp(.22,-.08,gap+.46*(warp-.5)+.09*(g-.5))
    h=ramp(-.04,.19,gap)+.22*g+.06*slip
    bevel=(np.roll(h,2,0)-np.roll(h,-2,0))*.8+np.roll(h,2,1)-np.roll(h,-2,1)
    c=mix(np.array([49,64,79]),[146,149,153],ramp(.0,.16,gap))
    c+=((tone-.5)*39+(g-.5)*46+(slip-.5)*48+bevel*114+(noise(388)-.5)*11)[...,None]
    c+=(tone-.5)[...,None]*[24,1,-19]
    c+=ramp(.57,.79,slip)[...,None]*[18,16,13]
    # 홈을 따라 붙은 갈색 해초. 물에 잠긴 끝은 어둡다
    for j in range(145):
        py,px=r.integers(N,size=2)
        if not .03<gap[py,px]<.14:continue
        a=rand(0,6.28)
        for i in range(7):
            angle=a+rand(-1.45,1.45)
            L=rand(16,52)
            ix,(f,t)=patch(px,py,56)
            s=(f*np.cos(angle)+t*np.sin(angle))/L
            w=t*np.cos(angle)-f*np.sin(angle)-3*np.sin(8*s+i)*s
            shape=np.sin(np.pi*np.clip(s,0,1))**.69*(2.6+1.3*np.cos(16*s+i))
            mask=ramp(.58,-.45,abs(w)-shape)*ramp(.05,.16,s)*ramp(1,.89,s)
            leaf=mix(np.array([46,48,22]),[118,130,60],ramp(-2.4,1.7,w))
            leaf+=ramp(1.,.1,abs(w))[...,None]*[40,41,25]
            c[ix]=mix(c[ix],leaf,mask)
            trough[ix]*=1-.79*mask
    for j in range(202):
        py,px=r.integers(N,size=2)
        if not .09<gap[py,px]<.25:continue
        for _ in range(r.integers(4,16)):
            ix,(f,t)=patch(px+r.normal()*15,py+r.normal()*10,13)
            R=rand(2.2,8)
            d=np.hypot(f,t*1.13)/R+.061*np.sin(5*np.arctan2(f,t))
            c[ix]*=1-.37*ramp(1.55,.87,d)[...,None]
            col=mix(np.array([72,67,64]),[219,206,178],ramp(.21,.48,d))
            c[ix]=mix(c[ix],col*(1-.37*t/R)[...,None],ramp(1.08,.69,d))
            trough[ix]*=ramp(.79,1.31,d)
    # 완전히 투명하면 압축할 때 바위 빛깔도 사라진다
    put('ledge',np.dstack([c,15+16*np.round(15*trough)]),89)
def landing():
    # 튀어 오른 물방울과 부서진 은빛 잔물결
    rng=np.random.default_rng(444)
    canvas=Image.new('RGBA',(1024,1024))
    draw=ImageDraw.Draw(canvas)
    def point(a,d):
        return (512+d*np.cos(a),512+d*np.sin(a))
    def arc(a,b,d,w,col):
        t=np.linspace(0,1,60)
        edge=w*np.sin(t*np.pi)**.55
        mid=d+np.sin(t*7+a)*5+np.sin(t*16)*3+22*(t-.5)
        draw.polygon([point(a+b*u,v) for u,v in zip(t,mid+edge)]+
                     [point(a+b*u,v) for u,v in zip(t[::-1],(mid-edge)[::-1])],fill=col)
    for j in range(7):
        a=j*2*np.pi/7
        d=rng.uniform(319,339)
        b=rng.uniform(.58,.86)
        arc(a,b,d,23,(28,103,148,180))
        arc(a,b*.93,d+6,16,(108,211,242,231))
        arc(a+.03,b*.78,d+13,9,(249,255,255,255))
        arc(a-.11,.45,d-44,6,(195,241,255,193))
        arc(a+.47,.37,d+54,6,(186,238,255,206))
        for k in range(7):
            t=a+rng.uniform(.42,.92)
            m=rng.uniform(356,446)
            w=rng.uniform(6,18)
            if k<3:m=d+rng.uniform(0,13)
            u,v=point(t,m)
            for dx,dy,f,col in [(0,.38,1.12,(26,98,136,182)),(0,0,1,(123,217,246,239)),(-.24,-.28,.61,(254,255,255,255))]:
                draw.ellipse((u+(dx-f)*w,v+(dy-f)*w,u+(dx+f)*w,v+(dy+f)*w),fill=col)
    canvas.resize((512,512),Image.Resampling.LANCZOS).save(out/'t_4land.webp',quality=78,method=6)
if __name__=='__main__':
    beach('sand',[137,111,87],[210,184,149])
    beach('mud',[85,76,72],[175,145,113])
    beach('shoal',[95,112,127],[187,171,145])
    # 기존 나뭇결과 물결의 난수 시작점
    r=np.random.default_rng(419)
    r.bit_generator.advance(920196)
    r.random(1,dtype='f')
    rand=r.uniform
    grain()
    ledge()
    landing()
    r=np.random.default_rng(4051)
    silt()
