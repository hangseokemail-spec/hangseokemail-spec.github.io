from figs import *
from pptx import Presentation
from pptx.util import Inches,Pt,Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN,MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
import io,math,sys
NS='xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
P=Presentation();P.slide_width=Emu(12192000);P.slide_height=Emu(6858000)
BIG='Black Han Sans';BODY='Do Hyeon'
class Sl:
    def __init__(s,bg=PINK):
        s.s=P.slides.add_slide(P.slide_layouts[6]);s.t=s.s.shapes
        s.put(box(-.05,-.05,13.383,7.55),bg,'진분홍 종이',raw=True)
        f=s.s.background.fill;f.solid();f.fore_color.rgb=RGBColor.from_string(bg[1:])
    def put(s,g,col,name,raw=False,edge=0,into=None,tol=.014,bow=.014,step=.8,jit=.006,amp=1):
        if edge:
            s.put(g.buffer(edge,join_style=2),'#FFFFFF' if col!=WHITE else '#FFD3E3',name+' 종이 속살',tol=tol,bow=bow*1.3,step=step*.8,jit=jit)
        if not raw:g=snip(g,tol,bow,step,jit)
        ps=polys(g)
        if not ps:return None
        a,b,c,d=g.bounds;E=914400;w,h=c-a,d-b
        sh=(into or s.t).add_shape(MSO_SHAPE.RECTANGLE,Emu(int(a*E)),Emu(int(b*E)),Emu(max(1,int(w*E))),Emu(max(1,int(h*E))));sh.name=name
        path=''
        for p in ps:
            for r in [p.exterior,*p.interiors]:
                q=[(int((x-a)*E),int((y-b)*E)) for x,y in list(r.coords)[:-1]]
                path+=f'<a:moveTo><a:pt x="{q[0][0]}" y="{q[0][1]}"/></a:moveTo>'+''.join(f'<a:lnTo><a:pt x="{x}" y="{y}"/></a:lnTo>' for x,y in q[1:])+'<a:close/>'
        sp=sh._element.spPr
        for t in list(sp)[1:]:sp.remove(t)
        sp.append(parse_xml(f'<a:custGeom {NS}><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="r" b="b"/><a:pathLst><a:path w="{int(w*E)}" h="{int(h*E)}">{path}</a:path></a:pathLst></a:custGeom>'))
        if w*h>.12:
            bio=io.BytesIO();tex(col,w,h,amp).save(bio,'JPEG',quality=88);bio.seek(0)
            _,rid=s.s.part.get_or_add_image_part(bio)
            sp.append(parse_xml(f'<a:blipFill {NS} rotWithShape="1"><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></a:blipFill>'))
        else: sp.append(parse_xml(f'<a:solidFill {NS}><a:srgbClr val="{col[1:]}"/></a:solidFill>'))
        sp.append(parse_xml(f'<a:ln {NS}><a:noFill/></a:ln>'))
        st=sh._element.find(qn('p:style'))
        if st is not None:sh._element.remove(st)
        return g
    def fig(s,f,x,y,k=1.0,flip=False,rot=0,name='오린 그림'):
        "k=키 100이 몇 인치인지. (x,y)는 발 자리"
        gr=s.t.add_group_shape();gr.name=name;q=k/100
        for c,g,n in f.p:
            g=A.scale(g,-q if flip else q,-q,origin=(0,0))
            if rot:g=A.rotate(g,rot,origin=(0,0))
            s.put(A.translate(g,x,y),c,n,into=gr.shapes,tol=.006+.003*k,bow=.008,step=.5,jit=.003+.002*k)
    def word(s,txt,x,y,h,col=WHITE,gap=.05,space=.28,edge=.008,tilt=1.4,font='BlackHanSans_400Regular',tol=None,drop=.02,nar=1):
        "글자를 낱낱이 오려 붙인다. h는 글자 키"
        gs=[glyph(c,font) if c!=' ' else None for c in txt]
        ref=max(g[0].bounds[3]-g[0].bounds[1] for g in gs if g);k=h/ref;cx=x
        top=min(g[0].bounds[1] for g in gs if g)
        for c,g in zip(txt,gs):
            if g is None: cx+=space*h;continue
            G=A.scale(g[0],k*nar,k,origin=(0,0));a,b,c2,d=G.bounds
            G=A.translate(G,cx-a,y-top*k+R.uniform(-drop,drop)*h)
            G=A.rotate(G,R.uniform(-tilt,tilt),origin='center')
            s.last=G;s.put(G,col,f'오린 글자 {c}',edge=edge,tol=tol or .012+.006*h,bow=.012,step=.7,jit=.008,amp=.8);cx+=c2-a+gap*h
        return cx-gap*h
    def text(s,x,y,w,h,lines,size,col=INK,font=BODY,al='l',sp=1.0,anchor='t',rot=0):
        tb=s.t.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h));tf=tb.text_frame;tf.word_wrap=True
        tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0;tb.rotation=rot
        tf.vertical_anchor={'t':MSO_ANCHOR.TOP,'m':MSO_ANCHOR.MIDDLE,'b':MSO_ANCHOR.BOTTOM}[anchor]
        for i,l in enumerate(lines if isinstance(lines,list) else [lines]):
            p=tf.paragraphs[0] if i==0 else tf.add_paragraph();p.alignment={'l':PP_ALIGN.LEFT,'r':PP_ALIGN.RIGHT,'c':PP_ALIGN.CENTER}[al];p.line_spacing=sp
            for r_ in (l if isinstance(l,list) else [l]):
                t,o=(r_ if isinstance(r_,tuple) else (r_,{}))
                r=p.add_run();r.text=t;r.font.size=Pt(o.get('size',size));r.font.color.rgb=RGBColor.from_string(o.get('col',col)[1:])
                rp=r._r.get_or_add_rPr();rp.set('lang','ko-KR')
                for tg in('a:latin','a:ea'):
                    e=rp.makeelement(qn(tg),{'typeface':o.get('font',font)});rp.append(e)
    def wave(s,x,y,L,col=WAVE,th=.075,amp=.07,rot=0,n=None):
        n=n or max(2,int(L/.55));up=[];dn=[]
        m=n*4
        for i in range(m+1):
            t=i/m;yy=amp*math.sin(t*n*math.pi+R.uniform(-.15,.15));e=th/2*min(1,3.2*min(t,1-t)+.04)*R.uniform(.8,1.2)
            up.append((x+t*L,y+yy-e));dn.append((x+t*L,y+yy+e))
        g=Polygon(up+dn[::-1]).buffer(0)
        if rot:g=A.rotate(g,rot,origin=(x,y))
        s.put(g,col,'물결',tol=.008,bow=.004,jit=.004)
def ip(x,X,Y): return float(np.interp(x,X,Y))
BL2='#2349E8'
def coat(i):
    return [dict(coat=INK,arm=ROSE,leg=WHITE),dict(coat=RED,arm='#D93308',leg=INK,hair=INK),dict(coat=WHITE,arm=BLUSH,leg=INK,b=(BLUE,WAVE)),dict(coat=BLUE,arm=DEEP,leg=WHITE),dict(coat=ROSE,arm='#8E0F45',leg=INK),dict(coat=BLUSH,arm=WHITE,leg=INK,skin=WHITE,hair=RED)][i%6]
C=lambda i,**k:{**coat(i),**k}
W_=lambda i,**k:{q:v for q,v in C(i,**k).items() if q!='b'}
import pickle;ST=pickle.load(open(H+'/state.pkl','rb'))   # 2장과 4장은 가위 자국까지 그대로 둔다
exec(open(H+'/s1.py').read());R.setstate(ST[2]);exec(open(H+'/s2.py').read());exec(open(H+'/s3.py').read());R.setstate(ST[4]);exec(open(H+'/s4.py').read())
for sl,t in zip(P.slides,['강변 책 축제','첫해의 네 배가 왔어요','금 14일, 토 15일, 일 16일','4월 19일']):
    sl.notes_slide.notes_text_frame.text='오려 붙인 큰 글자: '+t+'. 글자를 바꾸려면 Black Han Sans 글상자로 다시 쓴다.'
print('다리 길이(인치)',[round(m,3) for m in MEAS],'천 명당',[round(m/v,4) for m,v in zip(MEAS,V)])
P.save(H+'/deck.pptx')
