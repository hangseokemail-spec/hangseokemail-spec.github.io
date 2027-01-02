# 천둥 하늘길. 옥돌, 구름 바다와 단청
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

out=Path(__file__).resolve().parents[1]/'app/assets'
N=1024
y,x=np.mgrid[:N,:N].astype('f')
rng=np.random.default_rng(731)
rand=rng.uniform
def noise(n,m=None):
    a=rng.random((m or n,n),dtype='f')
    a=np.pad(a,2,mode='wrap')
    i,j=a.shape
    return np.array(Image.fromarray(a).resize((N,N),Image.Resampling.BICUBIC,box=(2,2,j-2,i-2)))
def fb(n):
    return .5*noise(n)+.27*noise(n*2)+.15*noise(n*4)+.08*noise(n*8)
def smooth(a,b,t):
    v=np.clip((t-a)/(b-a),0,1)
    return v*v*(3-2*v)
def mix(a,b,t):
    return a+(np.asarray(b)-a)*t[...,None]
def put(n,a,q=88):
    if not isinstance(a,Image.Image): a=Image.fromarray(np.clip(a,0,255).astype('uint8'))
    a.save(out/(n+'.webp'),quality=q,method=6)
def mask(im,s):
    return np.asarray(im.filter(ImageFilter.GaussianBlur(s)),dtype='f')/255
# 머리가 둥글게 감기며 긴 꼬리를 내는 구름
def arabesque(d,cx,cy,s,w,col,flip=1):
    def draw(a,b):
        d.line([(cx+u*s*flip,cy+v*s) for u,v in zip(a,b)],col,w,joint='curve')
    for px,py,r,t0 in [(0,-10,32,.1),(-43,3,20,1.5),(38,6,16,.4)]:
        a=np.linspace(t0,t0-8.5,90)
        l=np.linspace(r,2,90)
        draw(px+l*np.cos(a),py+l*np.sin(a))
    t=np.linspace(0,1,75)
    draw(-63+144*t,6+22*np.sin(np.pi*t**.55)+13*t)
    draw(-46+108*t,25+18*np.sin(np.pi*t**.62)+11*t)
    draw(9+69*t,47+10*np.sin(np.pi*t)-4*t)
joints=[]
def paving(storm):
    a=fb(5)
    fine=fb(65)
    b=fb(15)
    vein=fb(9)
    # 줄마다 폭과 이음새를 달리한다
    px=(x+(fine-.5)*5+(b-.5)*5)%N
    py=(y+(fine-.5)*4+(vein-.5)*5)%N
    gap=np.zeros_like(x)
    tone=gap.copy()
    emb=Image.new('L',(N,N))
    d=ImageDraw.Draw(emb)
    fiss=Image.new('L',(N,N))
    f=ImageDraw.Draw(fiss)
    rows=[0,184,345,572,730,894,N] if not storm else [0,192,414,579,838,N]
    for j,(u,v) in enumerate(zip(rows,rows[1:])):
        shift=int(rand(10,280))
        m=rng.integers(3,6)
        div=[0]+list(np.arange(1,m)*N/m+rand(-49,49,m-1))+[N]
        xx=(px-shift)%N
        for lo,hi in zip(div,div[1:]):
            ix=(xx>=lo)&(xx<hi)&(py>=u)&(py<v)
            dx=np.minimum(xx[ix]-lo,hi-xx[ix])
            dy=np.minimum(py[ix]-u,v-py[ix])
            gap[ix]=np.minimum(np.minimum(dx,dy),(dx+dy-rand(6,17))*.707)
            tone[ix]=rand(-1,1)
            if hi-lo>189 and rand()<.29:
                for off in (-N,0):
                    arabesque(d,(lo+hi)*.5+shift+off,(u+v)/2-4,min((hi-lo)/183,(v-u)/145),4,int(rand(125,201)),(-1)**j)
            if rand()<.55:
                h=rand(lo+10,hi-10)+shift
                path=[(h,u)]
                for i in range(rng.integers(6,15)):
                    h+=rand(-17,16)
                    path.append((h,min(v,path[-1][1]+rand(4,18))))
                for off in (-N,0):
                    f.line([(z+off,w) for z,w in path],220,2)
                    z,w=path[3]
                    f.line([(z+off,w),(z+off+17,w+4),(z+off+29,w+24),(z+off+48,w+32)],174,1)
    line=mask(emb,1.1)*smooth(7,19,gap)
    crack=mask(fiss,.58)
    k=.46*a+.28*b+.26*vein+.15*tone
    c=mix([29,55,96] if storm else [39,134,120],[115,150,186] if storm else [158,217,181],smooth(.12,.92,k))
    seam=smooth(.25,6,gap)
    bevel=smooth(0,10,gap)
    c+=((fine-.5)*19+14*np.exp(-((gap-6)/2.1)**2)-40*(1-seam)-10*(1-bevel))[...,None]
    c+=((15 if storm else 10)*np.exp(-((a+.28*vein-.59)/.025)**2)*b)[...,None]
    c+=(line*(-24 if not storm else 18)+np.roll(line,3,0)*12-crack*53+np.roll(crack,2,1)*(64 if storm else 22))[...,None]
    moss=smooth(.54,.73,fb(7)*.56+fine*.24+noise(320)*.1+.25*np.exp(-np.maximum(gap,0)/19))
    if storm:
        # 옥판 틈으로 드러난 하늘과 젖은 돌의 실금
        spark=Image.new('L',(N,N))
        brush=ImageDraw.Draw(spark)
        rr=np.random.default_rng(715)
        def bolt(p,angle,n,w):
            for j in range(n):
                ang=angle+rr.uniform(-.91,.91)
                q=p+np.array([np.cos(ang),np.sin(ang)])*rr.uniform(10,43)
                for i in (-N,0,N):
                    for l in (-N,0,N):
                        brush.line((p[0]+i,p[1]+l,q[0]+i,q[1]+l),int(rr.uniform(125,255)),w)
                if w==3 and j%5==3: bolt(q,angle+rr.choice([-1,1])*1.1,5,1)
                p=q
        for j in range(7): bolt(rr.uniform(0,N,2),rr.uniform(0,6.28),rr.integers(9,21),3)
        flash=np.maximum(mask(spark,.67),crack*.59)
        put('t_7vein',np.dstack([*joints[:2],flash,joints[2]])*255,94)
        c+=flash[...,None]*[11,24,36]
    else:
        # 앞 두 마당의 옥판. 돌마다 결이 흐르는 쪽과 가장자리가 닳은 폭이 다르다
        seed=np.sin(tone*739)
        grain=(np.round(seed*6)*x+np.round(4+tone*6)*y)*(2*np.pi/N)
        grain+=6*(b-.5)+3*(vein-.5)+1.4*(fine-.5)
        silk=(.5+.5*np.cos(grain))**6
        chip=smooth(.47,.72,fine*.59+b*.41)
        rim=6+6*chip+3*seed
        wear=np.exp(-((gap-rim)/(2.4+chip*4))**2)
        patina=.49+tone*.16+seed*.078+(silk-.21)*(.065+.11*b)
        patina+=wear*(.12+.21*chip)-.23*chip*smooth(rim+9,2,gap)
        joints[:]=[smooth(13,0,gap),moss,np.round(np.clip(patina,.08,.97)*48)/48]
        c+=((smooth(.54,.67,vein)-.3)*14+(b-.5)*13)[...,None]
    moss*=.28
    h=.49*bevel+.19*seam-.115*line-.16*crack+.12*b+.08*fine+.15*moss
    dx,dy=[(np.roll(h,1,k)-np.roll(h,-1,k))*1.76 for k in [1,0]]
    n=np.dstack([dx,-dy,np.ones_like(h)])
    name='t_7rain' if storm else 't_7jade'
    put(name,c,91)
    put(name+'_n',127.5+127.5*n/np.linalg.norm(n,axis=2,keepdims=True),85)
# 푸른 그늘, 햇빛을 받은 둥근 윗전, 얇게 흩어지는 끝
def clouds():
    im=Image.new('RGBA',(N,N))
    for j in range(2):
        a=fb(14)[:512]-.5
        b=fb(51)[:512]-.5
        xx=x[:512]+a*45+b*14
        yy=y[:512]+(fb(13)[:512]-.5)*62+b*24
        h=-np.ones_like(xx)*512
        for k in range(32):
            u=rand(-1,1)
            w=(1-u*u)
            r=rand(62,141)*(.52+.58*w)
            v=302-125*w*rand(.02,1)+(45 if j else 0)
            z=r-np.hypot((xx-512-u*404)*.8,(yy-v)*(1.4 if j else 1))
            h=np.logaddexp(h/11,z/11)*11
        edge=smooth(0,100,x[:512])*smooth(1024,924,x[:512])*smooth(0,70,y[:512])*smooth(512,407,y[:512])
        alpha=smooth(-54,19,h+19*b)*edge
        shade=np.clip(.92-(yy-130)*.0021+.34*a+.15*b+.19*np.exp(-((h-18)/31)**2),0,1)
        c=mix([83,128,181],[255,254,245],smooth(.1,.89,shade))
        im.paste(Image.fromarray(np.dstack([c,alpha*255]).astype('uint8')),(0,j*512))
    put('n_7mist',im,91)
# 한 장에 돌결, 단청, 연화문 북가죽, 기와, 솔잎을 모은다
def objects():
    a=fb(7)
    k=fb(76)
    l=fb(22)
    grain=197+50*a+30*(l-.5)+36*(k-.5)+19*(noise(190,9)-.5)
    im=Image.fromarray(np.clip(np.dstack([grain]*3),0,255).astype('uint8')).convert('RGBA')
    d=ImageDraw.Draw(im)
    def circ(cx,cy,r,c):
        d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=c)
    for r,c in [(252,'#471f24'),(246,'#ffd471'),(237,'#8b2621'),(210,'#482029'),(201,'#f7c56b'),(194,'#d49d59'),(186,'#f3dfaf')]:
        circ(256,256,r,c)
    for j in range(32):
        a=j*np.pi/16
        u=256+224*np.cos(a)
        v=256+224*np.sin(a)
        circ(u,v,9,'#3a181b')
        circ(u-2,v-3,7,'#ffe7a1')
        if j%2:continue
        for length,w,c in [(175,.165,'#9e4834'),(168,.132,'#328783'),(154,.08,'#f9d680')]:
            d.polygon([(256+r*np.cos(a+q),256+r*np.sin(a+q)) for r,q in [(99,-w),(length-27,-w),(length,0),(length-27,w),(99,w)]],c)
    for r,c in [(115,'#46272d'),(108,'#fee59e'),(98,'#b7302b')]:circ(256,256,r,c)
    d.pieslice((158,158,354,354),0,180,'#204568')
    circ(207,256,49,'#b7302b')
    circ(305,256,49,'#204568')
    for j in range(4):
        u=512+128*j
        for v,h,col in [(0,256,'#103839'),(8,240,'#f1c867'),(17,222,'#742328'),(36,184,'#278775'),(51,154,'#13505a')]:
            d.rectangle((u,v,u+128,v+h),col)
        for r,c in [(63,'#ffd377'),(56,'#17405a'),(46,'#c5382d'),(28,'#fa9d50'),(20,'#ffeb9f')]:
            circ(u+64,128,r,c)
        for i in range(8):circ(u+64+37*np.cos(i*.7854),128+37*np.sin(i*.7854),7,'#ffc96e')
    for i in range(512):
        t=i%64
        val=int(21+45*np.exp(-((t-19)/16)**2)+27*np.exp(-((t-10)/6)**2))
        d.line((512+i,256,512+i,511),(val,val+24,val+39))
    for i in range(4):
        d.rectangle((512,256+i*64,1023,260+i*64),'#182c3d')
        d.line((512,262+i*64,1023,262+i*64),'#9baeb5',2)
    d.rectangle((0,512,511,1023),(0,0,0,0))
    for i in range(190):
        t=rand(-1,1)
        px=254+t*199
        py=rand(683,857)-77*(1-t*t)
        for j in range(39):
            a=rand(-2.2,2.2)
            r=rand(16,49)
            c=rng.choice(['#16433d','#1b5546','#32704c','#548445','#8eab52'] if i<125 else ['#326749','#548444','#659648','#a1b453'])
            d.line((px,py+38,px+r*np.sin(a),py+38-r*np.cos(a)),c,int(rand(3,8)))
    rgb=np.asarray(im).astype('f')
    rgb[:512,:,:3]*=(.91+.16*k[:512]+.12*(l[:512]-.5))[...,None]
    put('n_7work',rgb,92)
    # 옥편과 솔잎 밑에 남은 작은 구름
    mat=Image.new('RGBA',(512,512))
    d=ImageDraw.Draw(mat)
    for i in range(47):
        a=i*2.4
        r=rand(40,183)
        u,v=256+np.sin(a)*r,256+np.cos(a)*r
        w=rand(25,67)
        d.ellipse((u-w,v-w*.76,u+w,v+w*.76),(168,204,214,185))
    mat=mat.filter(ImageFilter.GaussianBlur(12))
    d=ImageDraw.Draw(mat)
    for i in range(125):
        a=i*2.4
        r=rand(30,188)
        u,v=256+np.sin(a)*r,256+np.cos(a)*r
        d.line((u,v,u+68*np.sin(a*12),v+68*np.cos(a*12)),rng.choice(['#536841','#374d3b','#b2a04f','#927442']),5)
    put('n_7tuft',mat,90)
# 네 마당의 가운데를 비우고 둘레에만 박은 은실
def engraving():
    im=Image.new('L',(2048,2048))
    d=ImageDraw.Draw(im)
    def rosette(cx,cy,steps,points,w,light=210):
        for i in range(steps):
            p=[]
            for a,r in points:
                b=(a+i)*np.pi*2/steps
                p.append((cx+r*np.cos(b),cy+r*np.sin(b)))
            d.line(p,light,w,joint='curve')
    # 너른터 한복판의 구름 한 송이. 고리 안에서 두 갈래로 풀린다
    for r,w in [(440,5),(426,10),(415,3)]:
        d.ellipse((512-r,512-r,512+r,512+r),outline=171,width=w)
    def curl(p,curves,w=10,col=228):
        dots=[]
        for b,c,dest in curves:
            t=np.linspace(0,1,49)[:,None]
            q=(1-t)**3*p+3*(1-t)**2*t*b+3*(1-t)*t**2*c+t**3*dest
            dots.extend(map(tuple,q))
            p=dest
        d.line(dots,col,w,joint='curve')
    curl((328,495),[
        ((350,452),(270,440),(262,495)),((247,585),(397,573),(384,473)),
        ((365,311),(145,392),(177,528)),((206,641),(383,569),(425,668)),
        ((450,731),(345,755),(341,695)),((336,657),(379,649),(392,678))])
    curl((277,388),[
        ((296,316),(347,305),(389,316)),((427,166),(680,209),(642,374)),
        ((611,508),(404,449),(456,345)),((488,279),(583,332),(537,373)),
        ((521,387),(495,371),(508,355))],13)
    curl((627,299),[
        ((693,258),(752,319),(744,381)),((880,379),(857,608),(726,598)),
        ((584,586),(603,399),(729,453)),((800,483),(735,573),(691,525)),
        ((666,493),(704,479),(708,499))],12)
    curl((204,575),[
        ((300,648),(420,572),(496,625)),((601,696),(656,721),(769,643)),
        ((635,820),(503,649),(447,757)),((396,854),(264,775),(233,680)),
        ((268,705),(283,710),(299,706))],10)
    curl((414,519),[((472,548),(506,467),(589,491)),((544,487),(496,586),(405,562))],7,196)
    curl((559,568),[((626,629),(695,637),(765,610))],6,174)
    for r in [310,369,426,443]:
        d.ellipse((1536-r,512-r,1536+r,512+r),outline=183,width=5)
    rosette(1536,512,16,[(0,300),(.18,347),(.5,363),(.82,347),(1,300)],6)
    rosette(1536,512,16,[(0,405),(.22,405),(.22,383),(.52,383),(.52,405),(.78,405),(.78,383),(1,383)],5)
    # 마루 둘레의 단청 꽃심
    for i in range(12):
        a=i*np.pi/6
        u,v=1536+404*np.cos(a),512+404*np.sin(a)
        for r,c in [(23,207),(17,0),(10,220)]:
            d.ellipse((u-r,v-r,u+r,v+r),c)
    for r in [410,420,452]:
        d.ellipse((512-r,1536-r,512+r,1536+r),outline=190,width=4)
    rosette(512,1536,12,[(0,409),(.12,371),(.42,371),(.21,314),(.72,364),(.5,364),(.7,409)],8)
    rosette(512,1536,12,[(0,402),(.1,390),(.23,390),(.33,402)],6,141)
    # 용 마당의 구름과 번개. 둥근 띠 사이에 짧게 끊어 새긴다
    for i in range(10):
        a=i*np.pi/5
        for r in (318,423):
            d.arc((1536-r,1536-r,1536+r,1536+r),i*36-14,i*36+14,163,4)
        def stroke(p):
            d.line([(1536+u*np.sin(a)+v*np.cos(a),1536-u*np.cos(a)+v*np.sin(a))
                    for u,v in p],208,6,joint='curve')
        t=np.linspace(.14,2.64*np.pi,70)
        r=np.linspace(36,2,70)
        stroke(zip(368+r*np.sin(t),-34+r*np.cos(t)))
        stroke([(372,1),(397,20),(374,23),(392,62),(350,32),(363,28),(336,4)])
        stroke([(347,-60),(337,-40),(336,4)])
    e=mask(im,1.9)
    c=np.dstack([e,np.roll(e,5,0),mask(im,7)])
    put('t_7silver',c*255,91)
# 누각 마루. 널마다 결이 다르고 못자국 둘레가 살짝 파였다
def floorboards():
    p=np.random.default_rng(700)
    grain=noise(9,301)*.5+noise(28,472)*.24+noise(4,83)*.26
    warp=fb(8)
    row=np.floor(y/128).astype(int)
    t=(x+p.integers(0,512,8)[row])%512
    v=y%128
    f=(v+warp*18+4*noise(3,31))*.45
    # 옹이를 돌아 흐르는 나뭇결
    dx=t-p.uniform(88,426,8)[row]
    dy=v-p.uniform(32,96,8)[row]
    r=np.hypot(dx*.36,dy)
    flow=np.exp(-(r/24)**2)
    ring=np.cos(f+2*grain+flow*dy*.64)
    ring+=flow*(np.sin(.84*r)*2.3-5*smooth(7,1,r))
    seam=np.minimum(np.minimum(t,512-t),np.minimum(v,128-v))
    k=p.uniform(-1,1,8)[row]*.77
    c=mix([125,84,79],[195,150,133],.58+.28*k+.35*(warp-.5))
    peg=np.hypot(np.minimum(t,512-t)-15,np.minimum(v,128-v)-18)
    h=smooth(.3,4.7,seam)
    c+=((grain-.5)*28+ring*3.4-53*(1-h)+13*np.exp(-((seam-5)/1.9)**2)-47*smooth(4,2,peg))[...,None]
    put('t_7wood',c,92)

# 착지할 때 둥글게 모여드는 구름과 옥편
def landing():
    r=np.random.default_rng(57)
    im=Image.new('RGBA',(512,512))
    d=ImageDraw.Draw(im)
    for i in range(9):
        a=i*2*np.pi/9
        for j in range(12):
            b=a+j*.045
            l=155+23*np.sin(j*.36)+r.uniform(-9,9)
            u,v=256+np.cos(b)*l,256+np.sin(b)*l
            w=r.uniform(24,45)*(1-.44*j/12)
            d.ellipse((u-w,v-w,u+w,v+w),(55,133,164,234))
            d.ellipse((u-w*.92,v-w,u+w*.92,v+w*.73),(245,255,255,255))
    im=im.filter(ImageFilter.GaussianBlur(3.8))
    d=ImageDraw.Draw(im)
    d.ellipse((85,85,427,427),outline=(255,255,255,246),width=12)
    for i in range(8):
        a=i*np.pi/4
        t=np.linspace(0,7.85,55)
        w=(1-t/8)*36
        p=256+162*np.cos(a)+w*np.cos(a+t)
        q=256+162*np.sin(a)+w*np.sin(a+t)
        d.line(list(zip(p,q)),(255,255,250,252),9)
    for i in range(26):
        a=i*2.4
        l=r.uniform(107,213)
        u,v=256+np.cos(a)*l,256+np.sin(a)*l
        h=r.uniform(7,17)
        d.polygon([(u-h,v),(u,v-h),(u+h,v),(u,v+h)],'#187e89')
        d.polygon([(u-h,v),(u,v-h),(u+h,v),(u,v+h*.23)],'#b5fff3')
    put('n_7wind',im,87)
if __name__=='__main__':
    landing()
    import sys
    if 'wind' in sys.argv: sys.exit()
    engraving()
    if 'silver' in sys.argv: sys.exit()
    paving(False)
    paving(True)
    if 'floor' not in sys.argv:
        clouds()
        objects()
    rng=np.random.default_rng(701)
    floorboards()
