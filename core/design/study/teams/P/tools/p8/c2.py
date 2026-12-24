# 근정류처럼 굵은 붓을 안으로 말아 네모를 채운 글자, 등롱 셋
import sys,numpy as np,math,subprocess,random
from PIL import Image,ImageDraw,ImageFilter
from lib import *
U=unary_union
def bz(p,n=40):
    """점들을 지나는 부드러운 곡선(캣멀롬)"""
    p=[p[0]]+p+[p[-1]];o=[]
    for a,b,c,e in zip(p,p[1:],p[2:],p[3:]):
        for i in range(n):
            t=i/n;o.append(tuple(.5*((2*b[k])+(-a[k]+c[k])*t+(2*a[k]-5*b[k]+4*c[k]-e[k])*t*t+(-a[k]+3*b[k]-3*c[k]+e[k])*t**3) for k in(0,1)))
    return o+[p[-2]]
def br(p,w):
    """굵기가 바뀌는 붓: p 지나는 점, w 점마다의 굵기"""
    c=bz(p);W=bz([(a,0) for a in w]);A=[]
    for (x,y),(r,_) in zip(c,W):A.append(Point(x,y).buffer(max(r,1.5)/2,quad_segs=10))
    return U([U([a,b]).convex_hull for a,b in zip(A[::2],A[2::2]+[A[-1]])])

# 낱자마다 따로 두고(목록), 뒤에서 낱자 사이 틈을 고르게 벌린다. 300×400 칸
UT=[U([br([(150,16),(66,28),(36,82),(82,132),(150,140),(222,128),(260,76),(230,26),(150,16)],[34,52,58,54,34,54,60,50,34])]),
    U([br([(6,204),(80,190),(206,188),(286,204),(284,230)],[46,60,48,58,26]),br([(150,200),(150,214),(150,222)],[50,48,42])]),
    U([br([(134,276),(110,320),(62,362),(24,362),(18,332)],[34,60,60,44,24]),br([(162,296),(196,332),(240,362),(280,356),(284,326)],[30,58,62,48,24])])]
NEUN=[br([(44,10),(34,66),(50,112),(150,120),(240,112),(274,82)],[44,66,66,44,56,26]),
    br([(6,204),(90,186),(210,186),(288,206),(286,232)],[46,62,50,60,26]),
    br([(40,262),(32,310),(50,364),(150,374),(250,366),(288,340),(286,304)],[44,66,68,48,60,48,26])]
BAM=[U([br([(34,6),(26,80),(40,166)],[36,58,50]),br([(150,2),(158,80),(146,166)],[36,58,50]),br([(36,82),(96,76),(152,80)],[30,34,30]),br([(38,172),(96,166),(148,170)],[48,50,48])]),
    U([br([(226,-4),(234,80),(230,160),(218,196)],[36,64,58,30]),br([(236,94),(272,90),(296,96),(298,112)],[38,44,40,26])]),
    U([br([(40,254),(30,304),(46,372)],[38,62,52]),br([(40,250),(140,238),(250,246),(270,304),(250,374)],[42,50,60,64,52]),br([(44,378),(140,370),(252,376)],[50,48,50])])]
def raster(js,S=2.4,G=9,gap=13,pad=34):
    from scipy.ndimage import distance_transform_edt as edt,gaussian_filter as gf
    w,h=int((300+2*pad)*S),int((400+2*pad)*S);D=[]
    for g in js:
        im=Image.new('L',(w,h),0);dr=ImageDraw.Draw(im)
        for p in getattr(g,'geoms',[g]):
            dr.polygon([((x+pad)*S,(y+pad)*S) for x,y in p.exterior.coords],fill=255)
            for q in p.interiors:dr.polygon([((x+pad)*S,(y+pad)*S) for x,y in q.coords],fill=0)
        a=np.array(im)>127;D.append(edt(~a)-edt(a))
    out=np.zeros((h,w),bool)
    for i,d in enumerate(D):
        o=np.min([e for j,e in enumerate(D) if j!=i],0);out|=(d<G*S*.5)&(o-d>gap*S*.5*2*.5)
    return np.clip((gf(out.astype(float),S*.9)-.5)*3+.5,0,1)
if __name__=='__main__':
    W,H=1366,1024;SS=2;w,h=W*SS,H*SS
    yy,xx=np.mgrid[0:h,0:w].astype(np.float32)/SS
    # 밤: 위는 남보라, 아래는 등불이 번져 따뜻하다
    t=(yy/H)[...,None];img=np.array([19,16,44])*(1-t)+np.array([58,22,38])*t
    R=random.Random(8);bg=Image.new('RGB',(W,H));dr=ImageDraw.Draw(bg)
    for i in range(34):
        x=R.uniform(0,W);y=R.uniform(90,640);r=R.uniform(9,26);c=R.choice([(150,62,20),(170,92,30),(120,34,30)])
        dr.ellipse([x-r*.8,y-r,x+r*.8,y+r],fill=c)
    bg=np.array(bg.filter(ImageFilter.GaussianBlur(7)).resize((w,h),3)).astype(np.float32);img=img+bg*.62
    LW,LH=196,372;cy=458
    cx0=[W/2-428,W/2,W/2+428]
    for c in cx0:
        g=np.exp(-(((xx-c)/330)**2+((yy-cy)/480)**2)*1.5)[...,None];img=img+g*np.array([86,34,12])
    for c,js in zip(cx0,(UT,NEUN,BAM)):
        T=raster(js);v=(yy-cy)/LH
        prof=LW*np.clip(1-np.abs(np.clip(v,-1,1))**3.4*.36,0,1)
        nx=(xx-c)/prof;m=(np.abs(nx)<=1)&(np.abs(v)<=1)
        nxx=np.clip(nx,-1,1);nz=np.sqrt(1-nxx**2)
        th=np.arcsin(nxx)
        vv=v+.028*(1-nz)*np.sign(v)*np.abs(v)   # 살이 둥글게 보이게
        # 종이 빛: 가운데 아래가 가장 밝다
        glow=np.exp(-((nxx*1.05)**2+((v-.22)*1.15)**2)*1.25)
        paper=np.array([196,62,14])*(1-glow[...,None])+np.array([255,226,150])*glow[...,None]*1.03
        paper=np.where(nz[...,None]<.45,paper*(.62+.84*nz[...,None]),paper)
        rib=np.abs(((vv*19)%1)-.5)*2  # 0 이 골
        sh=.80+.22*np.sin(np.clip(rib,0,1)*np.pi/2)
        # 글자 입히기
        tu=(th/(math.pi*.335)+1)/2;tv=(vv/.90+1)/2
        ok=(tu>0)&(tu<1)&(tv>0)&(tv<1);iu=np.clip(tu*(T.shape[1]-1),0,T.shape[1]-1).astype(int);iv=np.clip(tv*(T.shape[0]-1),0,T.shape[0]-1).astype(int)
        ink=np.where(ok,T[iv,iu],0)[...,None]
        inkc=np.array([34,8,10])+glow[...,None]*np.array([26,6,0])
        col=(paper*(1-ink)+inkc*ink)*sh[...,None]
        a=(np.clip((1-np.abs(nx))*prof*.9,0,1)*np.clip((1-np.abs(v))*LH*.9,0,1))[...,None]
        img=img*(1-a)+col*a
        # 위아래 테
        for s in(-1,1):
            y0=cy+s*(LH+12);rw=LW*.655
            b=(np.abs(xx-c)<rw)&(np.abs(yy-y0)<20);nb=np.clip(np.abs(xx-c)/rw,0,1)
            k=np.array([30,18,20])*(1.25-nb[...,None])+np.array([150,96,40])*np.exp(-((yy-y0-(-1)*13)/2.0)**2)[...,None]*(1-nb[...,None]**2)
            img=np.where(b[...,None],k,img)
        b=(np.abs(xx-c)<2.2)&(yy<cy-LH-30);img=np.where(b[...,None],np.array([12,8,14]),img)
    im=Image.fromarray(np.clip(img,0,255).astype(np.uint8)).resize((W,H),Image.LANCZOS)
    im.save('/tmp/fix1/c2bg.jpg',quality=88)
    import base64
    TT='/home/user/hangseokemail-spec.github.io/core/design/study/teams/P/tools'
    a,b='그믐마다 여는 이야기판','저녁 여덟 시, 우물집 마당'
    f=subprocess.run(['python3',TT+'/gf.py','Hahmlet','600',a+b],capture_output=True,text=True).stdout
    open(sys.argv[1],'w').write(f"""<!doctype html><html lang="ko"><meta charset="utf-8"><title>웃는밤</title><style>{f}html,body{{margin:0;background:#13102c}}.p{{position:relative;width:1366px;height:1024px;background:url(data:image/jpeg;base64,{base64.b64encode(open('/tmp/fix1/c2bg.jpg','rb').read()).decode()}) 0 0/100% 100%}}
p{{position:absolute;margin:0;top:936px;font:600 33px/1 Hahmlet,serif;letter-spacing:.02em;color:#ffdf9f;word-break:keep-all;white-space:nowrap}}.a{{left:59px}}.b{{right:59px}}</style><div class="p" role="img" aria-label="웃는밤"><p class="a">{a}</p><p class="b">{b}</p></div></html>""")
