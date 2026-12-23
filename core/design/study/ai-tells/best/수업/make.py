# 수업(광합성) 네 장. 사진 다듬기까지 여기서 한다.
import random,math,numpy as np
from PIL import Image,ImageDraw,ImageFilter,ImageEnhance
from scipy import ndimage as nd
from pptx import Presentation
from pptx.util import Emu,Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN,MSO_ANCHOR
from pptx.oxml.ns import qn
from lxml import etree
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from shapely.geometry import Polygon,Point
from shapely.ops import unary_union
from shapely import affinity
PH='../../ph/';E=914400;W,H=13.333,7.5
BG,WH,LM='050806','F4F7EE','C6E835'
FF={'Black':'Hahmlet_900Black','SemiBold':'Hahmlet_600SemiBold','Regular':'Hahmlet_400Regular'}
FT={k:TTFont(f'/root/.fonts/{v}.ttf') for k,v in FF.items()}
NAME={'Black':'Hahmlet Black','SemiBold':'Hahmlet SemiBold','Regular':'Hahmlet'}
prs=Presentation();prs.slide_width=Emu(int(W*E));prs.slide_height=Emu(int(H*E))
def rgb(c):return RGBColor.from_string(c)
def slide():
    s=prs.slides.add_slide(prs.slide_layouts[6]);f=s.background.fill;f.solid();f.fore_color.rgb=rgb(BG);return s
def width(t,sz,w):
    f=FT[w];c=f.getBestCmap();return sum(f['hmtx'][c[ord(x)]][0] for x in t)/f['head'].unitsPerEm*sz/72
def text(s,x,base,lines,sz,w='SemiBold',al='l',lead=1.4,sp=0,name=None):
    """base: 첫 줄 밑선 y(인치). lines: 글 또는 (글,색) 묶음의 줄. 줄마다 글상자 하나가 아니라 한 글상자에 정확한 줄높이로."""
    f=FT[w];up=f['head'].unitsPerEm;asc=f['hhea'].ascent/up;desc=-f['hhea'].descent/up
    L=[l if isinstance(l,tuple) else (l,WH) for l in lines];n=len(L)
    bw=max(width(t,sz,w)+len(t)*max(sp,0)/7200 for t,_ in L)+.3
    # 고정 줄높이: LibreOffice는 모자라거나 남는 높이를 글자 위에서 뺀다
    lh=sz*lead/72;top=base-(lh-desc*sz/72)
    X={'l':x,'r':x-bw,'c':x-bw/2}[al]
    b=s.shapes.add_textbox(*[Emu(int(v*E)) for v in (X,top,bw,lh*n)]);tf=b.text_frame
    tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0;tf.word_wrap=False;tf.vertical_anchor=MSO_ANCHOR.TOP
    if name:b.name=name
    for i,(t,c) in enumerate(L):
        p=tf.paragraphs[0] if i==0 else tf.add_paragraph()
        p.alignment={'l':PP_ALIGN.LEFT,'r':PP_ALIGN.RIGHT,'c':PP_ALIGN.CENTER}[al];p.line_spacing=Pt(sz*lead)
        r=p.add_run();r.text=t;r.font.size=Pt(sz);r.font.color.rgb=rgb(c)
        rp=r._r.get_or_add_rPr();rp.set('lang','ko-KR')
        if sp:rp.set('spc',str(sp))
        for tag in('a:latin','a:ea'):
            e=etree.SubElement(rp,qn(tag));e.set('typeface',NAME[w])
    return b
def glyphs(t,w='Black',track=0):
    """글자 윤곽을 shapely로. em=1, y는 아래로. 밑선 0."""
    f=FT[w];gs=f.getGlyphSet();c=f.getBestCmap();up=f['head'].unitsPerEm;x=0;out=[]
    for ch in t:
        pen=DecomposingRecordingPen(gs);gs[c[ord(ch)]].draw(pen);R=[];cur=[]
        for op,a in pen.value:
            if op=='moveTo':cur=[a[0]]
            elif op=='lineTo':cur.append(a[0])
            elif op=='qCurveTo':
                p=list(a);p0=cur[-1]
                for i in range(len(p)-1):
                    q=p[i];e=p[-1] if i==len(p)-2 else((p[i][0]+p[i+1][0])/2,(p[i][1]+p[i+1][1])/2)
                    cur+=[((1-u)**2*p0[0]+2*u*(1-u)*q[0]+u*u*e[0],(1-u)**2*p0[1]+2*u*(1-u)*q[1]+u*u*e[1]) for u in np.linspace(.1,1,10)];p0=e
            elif op=='curveTo':
                p0=cur[-1];a1,a2,e=a
                cur+=[tuple((1-u)**3*p0[k]+3*u*(1-u)**2*a1[k]+3*u*u*(1-u)*a2[k]+u**3*e[k] for k in(0,1)) for u in np.linspace(.1,1,10)]
            elif op in('closePath','endPath'):R.append(cur)
        sg=lambda r:sum(r[i-1][0]*r[i][1]-r[i][0]*r[i-1][1] for i in range(len(r)))
        P=[(sg(r),Polygon(r).buffer(0)) for r in R if len(r)>2];big=max(P,key=lambda z:abs(z[0]))[0]
        g=unary_union([p for a,p in P if a*big>0]).difference(unary_union([p for a,p in P if a*big<0]))
        out.append(affinity.translate(g,x,0));x+=gs[c[ord(ch)]].width+track*up
    return affinity.scale(unary_union(out),1/up,-1/up,origin=(0,0))
def free(s,g,fill=None,pic=None,name=''):
    x0,y0,x1,y1=g.bounds;polys=[g] if g.geom_type=='Polygon' else [p for p in g.geoms if p.geom_type=='Polygon' and p.area>1e-5]
    sh=s.shapes.add_shape(MSO_SHAPE.RECTANGLE,*[Emu(round(v*E)) for v in(x0,y0,x1-x0,y1-y0)]);sh.name=name;sh.line.fill.background()
    sh._element.nvSpPr.cNvPr.set('descr',name)
    sp=sh._element.spPr;sp.remove(sp.find(qn('a:prstGeom')));wq,hq=round((x1-x0)*E),round((y1-y0)*E)
    d=''
    for p in polys:
        for r in[p.exterior,*p.interiors]:
            q=[(round((x-x0)*E),round((y-y0)*E)) for x,y in list(r.coords)[:-1]]
            d+=f'<a:moveTo><a:pt x="{q[0][0]}" y="{q[0][1]}"/></a:moveTo>'+''.join(f'<a:lnTo><a:pt x="{a}" y="{b}"/></a:lnTo>' for a,b in q[1:])+'<a:close/>'
    ns='xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
    sp.insert(1,etree.fromstring(f'<a:custGeom {ns}><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="r" b="b"/><a:pathLst><a:path w="{wq}" h="{hq}">{d}</a:path></a:pathLst></a:custGeom>'))
    if fill:sh.fill.solid();sh.fill.fore_color.rgb=rgb(fill)
    else:
        _,rid=s.part.get_or_add_image_part(pic)
        sp.insert(2,etree.fromstring(f'<a:blipFill {ns}><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></a:blipFill>'))
    st=sh._element.find(qn('p:style'))
    if st is not None:sh._element.remove(st)
    return sh
def pic(s,f,x,y,w,h=None,name=''):
    p=s.shapes.add_picture(f,Emu(round(x*E)),Emu(round(y*E)),Emu(round(w*E)),Emu(round(h*E)) if h else None);p.name=name;p._element.nvPicPr.cNvPr.set('descr',name);return p
def step(v,a,b):
    t=np.clip((v-a)/(b-a),0,1);return t*t*(3-2*t)

# ───── ① 표지: 진짜 잎의 굵은 맥이 '광합성'의 허리를 꿴다. 글자는 글꼴 없이 획의 중심선부터 직접 그렸다
import shapely
from shapely.geometry import LineString,box
from scipy.interpolate import PchipInterpolator as PCH
def step2(v,a,b):t=np.clip((v-a)/(b-a),0,1);return t*t*(3-2*t)
def ramp(t,cs):
    t=np.clip(t,0,1)*(len(cs)-1);i0=np.minimum(t.astype(int),len(cs)-2);cs=np.array(cs,float);return cs[i0]+(cs[i0+1]-cs[i0])*(t-i0)[...,None]
def leaf():
    """사진을 밝기 차만 남긴 잎맥 그물로 바꾸고(그늘을 고르게), 벌레 자국과 사진 밖은 같은 잎의 성한 자리로 메운다."""
    im=Image.open('img/마로니에잎_원본.jpg').convert('RGB').transpose(Image.ROTATE_90);a=np.asarray(im).astype(float)
    Y=nd.gaussian_filter(a[...,0]*.6+a[...,1]*.4,1.1);m=nd.gaussian_filter(Y,26);sd=np.sqrt(nd.gaussian_filter((Y-m)**2,40))+4;r=np.clip((Y-m)/sd,-2.2,3)
    K=1.024;h,w=r.shape;yy,xx=np.mgrid[0:h,0:w].astype(float)
    def put(r,poly,dx,dy):
        M=Image.new('L',(w,h));ImageDraw.Draw(M).polygon([(x*K,y*K) for x,y in poly],fill=255);M=nd.gaussian_filter(np.asarray(M)/255.,7)
        s=nd.map_coordinates(r,[yy+dy*K,xx+dx*K],order=1,mode='reflect');return r*(1-M)+s*M
    src=r.copy()
    r1=put(src,[(415,650),(500,560),(620,520),(760,540),(1000,600),(1300,680),(1300,1010),(1150,910),(950,850),(820,900),(700,920),(560,880),(450,780)],-420,480)
    M=[(1180,630),(1450,740),(1700,860),(2010,950),(2010,1350),(1900,1270),(1600,1110),(1400,1000),(1180,910)]
    r=put(r1,M,-1100,180);r=np.where(xx<1180*K-20,r1,r)
    P=700;R_=np.full((h+P,w),np.nan);R_[P:]=r                                   # 위쪽 사진 밖: 맥과 나란히 옮긴 같은 잎
    yp,xp=np.mgrid[0:P+24,0:w].astype(float);sx,sy=xp-1000*K,yp-P+285*K
    alt=nd.map_coordinates(r,[np.abs(sy),np.abs(sx)],order=1,mode='reflect');t=np.clip((yp-P)/24,0,1)
    R_[:P+24]=alt*(1-t)+np.nan_to_num(R_[:P+24])*t
    fb=nd.gaussian_filter1d(a[...,0]*.5+a[...,1]*.5,1.0,axis=0);return R_,P,K,fb-nd.gaussian_filter(fb,9)
def cover():
    LR,PAD,K,FB=leaf();sc=13.333/1720;rot=math.radians(8.2);NW,NH=2640,1485;pp=NW/W
    c_,s_=math.cos(rot),math.sin(rot);O=(0,4.72);V0=(6*K,608*K)                       # 사진의 V0가 화면 O에 온다. 시계 방향으로 돌림
    def to(p):x,y=(p[0]*K-V0[0])*sc,(p[1]*K-V0[1])*sc;return(O[0]+c_*x-s_*y,O[1]+s_*x+c_*y)
    yy,xx=np.mgrid[0:NH,0:NW]/pp;X,Y=xx-O[0],yy-O[1];px=(c_*X+s_*Y)/sc+V0[0];py=(-s_*X+c_*Y)/sc+V0[1]
    r=nd.map_coordinates(LR,[py+PAD,px],order=3,mode='reflect')
    # 주맥: 사진에서 잰 중심선과 굵기를 매끈한 줄로
    mid=[to(p) for p in [(-120,642),(0,609),(280,523),(700,416),(1060,325),(1450,226),(1680,160),(1900,85)]]
    q=np.polyfit(*zip(*mid),3);AX=lambda x:np.polyval(q,x)
    HW=lambda x:.385-.0150*np.asarray(x)+.010*np.sin(np.asarray(x)*1.15+.6)               # 반 굵기: 왼쪽 .39, 오른쪽 .19. 글줄이 이 위를 탄다
    GAP=.15;d0=(yy-AX(xx))*math.cos(math.radians(7))
    # 곁맥: 사진의 굵은 가지를 따라 다시 그린다
    side=[([(278,505),(300,400),(322,310),(362,215),(400,120),(440,50),(480,-40),(540,-180)],.055),([(925,345),(938,240),(950,120),(966,0),(985,-150)],.038),([(1212,262),(1265,185),(1330,85),(1395,0),(1480,-130),(1580,-300),(1700,-520)],.045),
          ([(1080,345),(1130,372),(1240,460),(1380,555),(1520,640),(1680,722),(1840,790),(2000,872)],.05),([(90,615),(150,630),(210,685),(440,830),(620,935),(800,1030),(1000,1118),(1240,1220),(1480,1345),(1830,1500)],.06)]
    sv=Image.new('L',(NW,NH));dr=ImageDraw.Draw(sv)
    for pts,wd in side:
        p=np.array([to(z) for z in pts]);x0=p[0,0];sg=np.sign(p[2,1]-AX(p[2,0]))
        p=np.array([(x0-.62,AX(x0-.62)+sg*HW(x0)*.35),(x0-.2,AX(x0-.2)+sg*HW(x0)*.72)]+[z for z in p if abs(z[1]-AX(z[0]))>HW(z[0])+.12]);t=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];u=np.linspace(0,t[-1],500);x,y=PCH(t,p[:,0])(u),PCH(t,p[:,1])(u)
        da=np.abs(y-AX(x))-HW(x);ww=wd*(1-.55*u/t[-1])+wd*.9*np.exp(-np.clip(da,0,9)/.16)*(da>-.12)                                      # 밑동이 벌어지며 주맥에 붙는다
        for a,b,e in zip(x,y,ww):dr.ellipse([(a-e)*pp,(b-e)*pp,(a+e)*pp,(b+e)*pp],fill=255)
    sv=nd.gaussian_filter(np.asarray(sv)/255.,.8)
    run=np.clip(xx/W,0,1);light=np.clip(1.12-.80*run**.8-.045*np.abs(d0),.16,1)
    net=step2(r,.7,1.8);cell=np.clip(.5+r*.28,0,1)
    fl=ramp(light,[(30,116,8),(82,182,10),(158,230,16),(228,252,96)])*(.80+.20*cell)[...,None]
    vn=ramp(light,[(150,214,60),(206,240,110),(240,252,170),(255,255,246)])
    hi=fl+(vn-fl)*np.maximum(net*.62,sv)[...,None]
    lit=np.exp(-np.abs(d0)/.8)*(1-.6*run)+.8*np.exp(-np.hypot(xx,yy-AX(0))/3.2)
    lo=np.array([3,6,4.])+(np.array([10,34,6.])*(.25+net[...,None]*.9))*np.clip(lit+.12,0,1)[...,None]
    lo=lo+(ramp(np.clip(1.1-.85*run,0,1),[(120,190,30),(160,216,50),(206,240,90),(250,252,214)])-lo)*(sv*(1-step2(yy-(6.45-.114*(xx-5.62)),0,.35)*(xx>5.3))*np.clip(.34+1.0*np.exp(-np.clip(np.abs(d0)-HW(xx),0,9)/.28),0,1))[...,None]
    core=np.clip((HW(xx)-np.abs(d0))*pp+.5,0,1);k=np.abs(d0)/HW(xx)
    vc=ramp(np.clip(1.06-.85*run,0,1),[(178,226,60),(212,240,92),(238,250,168),(250,252,214)])
    # 맥 속의 결: 사진의 주맥에서 길이 방향으로 가져온 섬유 줄
    fx=np.linspace(0,1700*K,NW);fy=lambda k:(np.polyval(np.polyfit([0,280,700,1060,1450,1680],[609,523,416,325,226,160],3),fx/K)*K+k*24)
    ks=np.linspace(-1.25,1.25,96);st=np.array([nd.map_coordinates(FB,[fy(z),fx],order=1) for z in ks]);st=nd.gaussian_filter(st,(.5,70));st/=st.std()
    fb=nd.map_coordinates(st,[(np.clip(d0/HW(xx),-1,1)+1)/2*95,xx*pp],order=1,mode='nearest')
    vc=vc*(1-np.clip(.45-fb,0,2.4)[...,None]*np.array([.085,.045,.16])*(1-.35*run)[...,None])
    far=np.clip((np.abs(d0)-HW(xx)-.1)/.5,0,1)*sv;lo=lo*(1-far[...,None]*np.array([.38,.05,.72]))
    lo=lo+(vc-lo)*core[...,None]
    sav=lambda a,f:Image.fromarray(np.clip(a,0,255).astype('uint8')).save(f,quality=95)
    sav(lo,'img/vein_lo.jpg')
    # ── 글자. (x, 맥에서 떨어진 높이 h) 좌표의 중심선에 고른 굵기를 입힌다. 가로획은 맥과 나란하고 세로획은 곧다
    T=.70
    def U(x,h):return(x,AX(x)-HW(x)-GAP-h)
    def D(x,h):return(x,AX(x)+HW(x)+GAP+h)
    def bar(F,x0,x1,h,t=T):                                                      # 가로획
        xs=np.linspace(x0,x1,40);return Polygon([F(x,h+t/2) for x in xs]+[F(x,h-t/2) for x in xs[::-1]])
    def stem(F,x,h0,h1,t=T):                                                     # 세로획: 끝은 맥과 나란히 자른다
        xs=np.linspace(x-t/2,x+t/2,8);return Polygon([F(z,h1) for z in xs]+[F(z,h0) for z in xs[::-1]])
    def ring(cx,cy,rx,ry,t=T,tilt=-6.5):                                              # 고른 굵기의 고리
        o=affinity.rotate(affinity.scale(Point(0,0).buffer(1,quad_segs=60),rx,ry),tilt,origin=(0,0));o=affinity.translate(o,cx,cy);i=affinity.scale(o,(rx-t)/rx,(ry-t*.94)/ry,origin=(cx,cy));return o.difference(i)
    def rnd(g,r=.05):return g.buffer(-r).buffer(2*r).buffer(-r)
    TOP=9
    L=[]
    # 광
    L+=[unary_union([bar(U,-1,2.98,3.28),stem(U,2.63,.86,3.63)]),
        unary_union([bar(U,-1,4.2,.35),stem(U,1.15,.3,2.2),stem(U,3.87,0,TOP),bar(U,3.8,4.98,2.0)])]
    cx=2.55;L+=[ring(cx,D(cx,0)[1]+1.26,2.05,1.26)]
    # 합
    t=.60;cx=6.52;L+=[unary_union([stem(U,cx,2.3,TOP,.72),bar(U,5.3,7.74,2.18,t)]),ring(cx,U(cx,.87)[1],1.14,.87,t),
        unary_union([stem(U,8.3,0,TOP),bar(U,8.2,9.36,1.62)])]
    L+=[unary_union([stem(D,6.0,0,1.95),stem(D,8.3,0,1.95),bar(D,6,8.3,.74,.5),bar(D,6,8.3,1.68,.54)])]
    # 성
    def leg(a,b,c):
        u=np.linspace(0,1,40)[:,None];p=(1-u)**2*np.array(a)+2*u*(1-u)*np.array(b)+u*u*np.array(c);return LineString(p).buffer(T/2,cap_style='flat',join_style='round')
    l1=leg(U(10.72,2.86),U(10.74,1.0),U(9.62,-.42));l2=leg(U(10.66,1.72),U(10.95,.6),U(12.05,-.42))
    cut=Polygon([U(x,.0) for x in np.linspace(9.2,12.2,30)]+[(12.2,-3),(9.2,-3)])
    L+=[unary_union([l1,l2]).intersection(cut),unary_union([stem(U,12.72,0,TOP),bar(U,11.62,12.7,1.72)])]
    cx=11.35;L+=[ring(cx,D(cx,0)[1]+1.03,1.62,1.03)]
    # 획 끝이 맥처럼 갈라져 가늘게 뻗는다
    def hair(p0,p1,p2,w0,w1=.014):
        u=np.linspace(0,1,90)[:,None];p=(1-u)**2*np.array(p0)+2*u*(1-u)*np.array(p1)+u*u*np.array(p2);d=np.gradient(p,axis=0);n=np.c_[-d[:,1],d[:,0]]/np.hypot(*d.T)[:,None]
        e=(w1+(w0-w1)*(1-u)**1.15)/2;return Polygon(np.r_[p+n*e,(p-n*e)[::-1]]).buffer(0)
    F=[]
    y=D(8.3,1.95)[1]
    F+=[hair((8.49,y-.25),(8.55,y+1.25),(12.95,6.3),.30),hair((8.3,y-.25),(8.34,y+.75),(9.75,7.4),.25),hair((8.08,y-.25),(8.08,y+.5),(8.25,7.4),.26)]
    y=D(6.0,1.95)[1]
    F+=[hair((5.78,y-.25),(5.8,y+.45),(4.95,7.38),.26),hair((6.0,y-.25),(6.0,y+.4),(5.88,7.42),.25),hair((6.22,y-.25),(6.24,y+.35),(6.75,7.3),.26)]
    g=unary_union([rnd(p) for p in L]);g=unary_union([g,unary_union([g.intersection(box(5.6,D(8.3,1.2)[1],8.7,7.5)),*F]).buffer(.03).buffer(-.03)]).intersection(box(0,0,W,H));b=g.bounds
    Image.fromarray(np.clip(hi,0,255).astype('uint8')).crop([round(z*pp) for z in b]).save('img/vein_hi.jpg',quality=95)
    s=slide();pic(s,'img/vein_lo.jpg',0,0,W,H,name='어두운 잎과 빛이 든 굵은 맥');free(s,g,pic='img/vein_hi.jpg',name='광합성')
    # 글: 부제와 학년이 한 줄로 주맥 위를 탄다. 출처는 구석에 수평으로
    def ride(x,t,sz):
        n=width(t,sz,'SemiBold');ya,yb=AX(x),AX(x+n);th=math.atan2(yb-ya,n);sag=AX(x+n/2)-(ya+yb)/2;dy=.325*sz/72+sag*1.3
        bx=text(s,x,ya+dy,[(t,'0A1F08')],sz);cx,cy=(bx.left+bx.width/2)/E-x,(bx.top+bx.height/2)/E-ya
        nx,ny=x+cx*math.cos(th)-cy*math.sin(th),ya+cx*math.sin(th)+cy*math.cos(th)
        bx.left,bx.top=Emu(int(nx*E-bx.width/2)),Emu(int(ny*E-bx.height/2));bx.rotation=math.degrees(th);print('글줄',x,x+n,'휨',sag);return x+n
    e=ride(.55,'빛이 잎을 지나가면 생기는 일',30);ride(e+.42,'중학교 2학년 과학',30)
    text(s,13.07,7.27,['사진 kirstie3, iNaturalist, CC0. 나뭇잎'],11,'Regular','r')
    print('맥',AX(0),AX(W))
cover()

# ───── ② 온도 곡선: 세포 사진을 곡선 아래 넓이로 오린다. 사진이 곧 차트
from scipy.interpolate import PchipInterpolator
U=.14;BL=6.5;TOP=.5                                   # 1도 = 0.14인치, 0도가 화면 왼쪽 끝
T=np.linspace(-3,52,2201);crv=PchipInterpolator([-3,0,10,20,30,35,37.5,40,41.6,43.2,44.8,46.5,52],[.07,.085,.16,.33,.72,.955,1,.955,.76,.38,.11,.0,0])(T)
crv=nd.gaussian_filter1d(crv,16);crv/=crv.max();PK=T[crv.argmax()];print('봉우리 %.1f도, 35도 %.2f, 40도 %.2f, 45도 %.2f'%(PK,*np.interp([35,40,45],T,crv)))
ok=(T>=0)&(T<=47);poly=Polygon([(t*U,BL-h*(BL-TOP)) for t,h in zip(T[ok],crv[ok])]+[(47*U,BL),(0,BL)]).buffer(0)
q=poly.bounds;im=Image.open('img/후케리아_원본.jpg').convert('RGB').rotate(90,expand=True)
CW=770;CX0,CY0=760,120;im=im.crop((CX0,CY0,CX0+CW,CY0+round(CW*(q[3]-q[1])/(q[2]-q[0]))));print('사진',im.size)
hh=round(2200*im.height/im.width);f=im.resize((2200,hh),Image.LANCZOS);y=np.asarray(f.convert('YCbCr')).astype(float)
Y=nd.gaussian_filter(y[...,0],1.3);Cb=nd.gaussian_filter(y[...,1],2.8)-128;Cr=nd.gaussian_filter(y[...,2],2.8)-128
loc=nd.gaussian_filter(Y,150);Yn=Y/loc;Yn=Yn+.9*(Yn-nd.gaussian_filter(Yn,8))
lum=np.clip((Yn-.5)/.8,0,1)**1.1;g0=-Cr-Cb*.6;g0=g0-nd.gaussian_filter(g0,200);grn=step(g0,np.percentile(g0,28),np.percentile(g0,88))[...,None]
c=(np.array([222,234,130.])*(1-grn)+np.array([98,184,16.])*grn)*lum[...,None]*1.12+np.array([5,8,6.])
Image.fromarray(np.clip(c,0,255).astype('uint8')).save('img/cells.jpg',quality=93)
s=slide();free(s,poly,pic='img/cells.jpg',name='온도에 따른 광합성량. 35~40도에서 가장 많고 그 위로는 급히 준다')
g=glyphs('40도',track=-.02);gw=g.bounds[2]-g.bounds[0];k=6.5/gw;print('40도 %.0fpt'%(k*72));g=affinity.scale(g,k,k,origin=(0,0));q=g.bounds
g=affinity.translate(g,12.78-q[2],.62-q[1]);q=g.bounds;free(s,g,WH,name='40도')
text(s,q[0]+.04,q[3]+.95,['넘으면 광합성이','뚝 떨어진다'],42,lead=1.34)
for t in (10,20,30,40):text(s,t*U,6.98,[f'{t}도'],24,al='c')
text(s,12.78,6.9,['높이는 모양만 나타낸 그림','사진 rambryum, iNaturalist, CC0. 이끼 잎의 세포'],11,'Regular','r',lead=1.6)

# ───── ③ 기포
def bubble(f,cx,cy,r,out):
    im=Image.open(f'img/{f}.jpg').convert('L').crop((cx-r,cy-r,cx+r,cy+r)).resize((220,220),Image.LANCZOS)
    v=np.asarray(im).astype(float);yy,xx=np.mgrid[0:220,0:220];d=np.hypot(xx-109.5,yy-109.5)/110
    base=np.percentile(v,8);al=np.clip((v-base)/(238-base),0,1)**.8
    rim=np.exp(-((d-.93)/.035)**2)*.0
    al=np.maximum(al,rim)*(1-step(d,.965,1.0))
    return al
BB=[bubble(*q) for q in BUB] if (BUB:=[('n28',1510,827,650,0),('n30',1656,981,835,0),('n27',1440,850,605,0)]) else 0
DIM=[1,.86,.72,.6]
for j,al in enumerate(BB):
    for i,k in enumerate(DIM):
        o=np.zeros((220,220,4),'uint8');o[...,:3]=(244,250,240);o[...,3]=(al*255*k).astype('uint8');Image.fromarray(o).save(f'img/b{j}{i}.png')
THREE='b'                                 # 'a' 첫 판(쌓은 기둥), 'b' 떠오르는 네 줄기
def three_a():
    s=slide();random.seed(7);LW=.55;SC=.287;N=0
    r_=s.shapes.add_shape(MSO_SHAPE.RECTANGLE,0,0,Emu(int(LW*E)),Emu(int(H*E)));r_.fill.solid();r_.fill.fore_color.rgb=rgb(WH);r_.line.fill.background();r_.name='전등'
    st=r_._element.find(qn('p:style'));r_._element.remove(st)
    text(s,LW/2,3.72,[('전',BG),('등',BG)],24,al='c',lead=1.2)
    P=.455;RH=.405;BY=6.12
    for i,(cm,n) in enumerate([(10,42),(20,27),(30,14),(40,8)]):
        x0=LW+SC*cm;left=n;row=0
        while left:
            kk=min(4,left);off=(.25 if row%2 else -.25)*P if kk==4 else 0
            for q in range(kk):
                d=P*random.uniform(.82,.98);x=x0+off+(q-(kk-1)/2)*P+random.uniform(-.014,.014);y=BY-row*RH+random.uniform(-.014,.014)
                pic(s,f'img/b{random.choice([0,0,1,1,2])}{i}.png',x-d/2,y-d/2,d,d,'기포');N+=1
            left-=kk;row+=1
        top=BY-(row-1)*RH-P/2
        text(s,x0,top-.27,[(str(n),LM)],88,'Black','c',lead=1.2)
        text(s,x0,6.86,[f'{cm}cm'],26,al='c')
    assert N==91,N
    text(s,12.78,1.12,['전등이 멀어질수록','기포가 줄었다'],40,al='r',lead=1.36)
    text(s,12.78,2.5,['검정말에서 1분 동안 나온 수'],20,al='r')
    text(s,12.78,7.26,['수업용 예시 값. 기포 사진 NASA, 우주정거장 실험(2002)'],11,'Regular','r')

def big(f,cx,cy,r,out,n=420):
    im=Image.open(f'img/{f}.jpg').convert('L').crop((cx-r,cy-r,cx+r,cy+r)).resize((n,n),Image.LANCZOS)
    v=np.asarray(im).astype(float);yy,xx=np.mgrid[0:n,0:n];d=np.hypot(xx-n/2+.5,yy-n/2+.5)/(n/2);base=np.percentile(v,6)
    return np.clip((v-base)/(240-base),0,1)**.72*(1-step(d,.975,1.0))
def three_b():
    s=slide();LW=.55;SC=.283;B=[big(*q) for q in BUB]
    # 빛: 전등에서 멀어질수록 어두워진다. 띠가 지지 않게 낟알을 섞는다
    rng=np.random.default_rng(3);xx=np.arange(1600)/1600*W;d=np.maximum(xx-LW,0)
    f=(1/(1+d/1.9)**2.6-1/(1+(W-LW)/1.9)**2.6)[None,:,None]*np.array([176,214,120.])
    g=np.repeat(f,900,0)+np.array([5,8,6.])+rng.normal(0,1.1,(900,1600,1))
    Image.fromarray(np.clip(g,0,255).astype('uint8')).save('img/light.jpg',quality=95);pic(s,'img/light.jpg',0,0,W,H,name='전등 빛')
    r_=s.shapes.add_shape(MSO_SHAPE.RECTANGLE,0,0,Emu(int(LW*E)),Emu(int(H*E)));r_.fill.solid();r_.fill.fore_color.rgb=rgb(WH);r_.line.fill.background();r_.name='전등'
    r_._element.remove(r_._element.find(qn('p:style')))
    text(s,LW/2,3.72,[('전',BG),('등',BG)],24,al='c',lead=1.2)
    # 크기 일곱 가지를 네 줄기에 똑같이 돌려 쓰고, 기포 하나마다 같은 높이(PER)를 준다
    SZS=[.61,.37,.48,.30,.54,.41,.33];PER=.1215;BY=5.42;HW=.99;N=0
    for i,(cm,n) in enumerate([(10,42),(20,27),(30,14),(40,8)]):
        x0=LW+SC*cm;R=random.Random(40+i);D=[SZS[k%7] for k in range(n)];hh=PER*n;P=[]
        X=np.array([R.uniform(-HW+d/2,HW-d/2) for d in D]);R.shuffle(D)
        Y=np.array([(k+.5)/n*hh for k in range(n)]);D=np.array(D);Y0=Y.copy()
        for it in range(1500):                 # 서로 밀어 겹침을 없앤다
            for a in range(n):
                dx=X[a]-X;dy=Y[a]-Y;q=np.hypot(dx,dy)+1e-6;ov=(D[a]+D)/2+.035-q;ov[a]=0;m=ov>0
                X[a]+=(dx/q*ov*.35)[m].sum();Y[a]+=(dy/q*ov*.35)[m].sum()+(Y0[a]-Y[a])*.01
                sw=.15*math.sin(Y[a]*2.3+i*1.7);X[a]=np.clip(X[a],sw-HW+D[a]/2,sw+HW-D[a]/2);Y[a]=np.clip(Y[a],D[a]/2,hh-D[a]/2)
        ov=max([(D[a]+D[b])/2-math.hypot(X[a]-X[b],Y[a]-Y[b]) for a in range(n) for b in range(a)])
        print(cm,n,'높이 %.2f'%(max(Y+D/2)-min(Y-D/2)),'겹침 %.3f'%ov)
        k=[1,.86,.7,.55][i]
        for j,al in enumerate(B):
            o=np.zeros(al.shape+(4,),'uint8');o[...,:3]=(246,251,240);o[...,3]=(np.clip(al*k*1.08,0,1)*255).astype('uint8');Image.fromarray(o).save(f'img/c{j}{i}.png')
        for a in range(n):
            pic(s,f'img/c{R.choice([0,1,1,2])}{i}.png',x0+X[a]-D[a]/2,BY-Y[a]-D[a]/2,D[a],D[a],name='기포');N+=1
        top=BY-max(Y+D/2);text(s,x0,6.47,[(str(n),LM)],72,'Black','c',lead=1.2);text(s,x0,6.98,[f'{cm}cm'],24,al='c')
    assert N==91,N
    text(s,12.78,1.12,['전등이 멀어질수록','기포가 줄었다'],40,al='r',lead=1.36)
    text(s,12.78,2.5,['검정말에서 1분 동안 나온 수'],20,al='r')
    text(s,12.78,7.33,['수업용 예시 값. 기포 사진 NASA, 우주정거장 실험(2002)'],11,'Regular','r')
three_a() if THREE=='a' else three_b()

# ───── ④ 빛
im=Image.open('img/s25.jpg').convert('RGB').rotate(-27,Image.BICUBIC,expand=True)
im.save('img/_rot.jpg')
g=glyphs('빛');b=g.bounds;k=6.5/(b[3]-b[1]);g=affinity.scale(g,k,k,origin=(0,0));b=g.bounds;g=affinity.translate(g,.55-b[0],.5-b[1]);b=g.bounds
ar=(b[2]-b[0])/(b[3]-b[1]);h=900;w=int(h*ar);cx,cy=im.width//2+CROP[0] if (CROP:=(-20,60)) else 0,im.height//2+CROP[1]
f=im.crop((cx-w//2,cy-h//2,cx+w-w//2,cy+h-h//2)).resize((int(1500*ar),1500),Image.LANCZOS)
a=np.asarray(f).astype(float);a=255*np.clip((a-30)/(215-30),0,1)**1.1;m=a.mean(2,keepdims=True);a=np.clip(m+(a-m)*1.02,0,255);a[...,2]=np.minimum(a[...,2],a[...,1]*.93)
Image.fromarray(a.astype('uint8')).filter(ImageFilter.UnsharpMask(5,45,2)).save('img/fill.jpg',quality=92)
s=slide();free(s,g,pic='img/fill.jpg',name='빛')
X=8.52
for i,(sg,t,c) in enumerate([('','이산화탄소',WH),('+','물',WH),('→','포도당',LM),('+','산소',LM)]):
    y=1.42+i*1.08
    text(s,X,y,[(t,c)],54)
    if sg:text(s,X-.2,y,[(sg,c)],54,al='r')
text(s,X,5.92,['빛이 있을 때만, 엽록체에서'],26)
text(s,X,6.46,['호흡은 빛이 없어도 늘 일어난다'],20)
text(s,X,7.0,['사진 someplant, iNaturalist, CC0. 해캄의 엽록체, 현미경'],11,'Regular')
prs.save('deck.pptx')
