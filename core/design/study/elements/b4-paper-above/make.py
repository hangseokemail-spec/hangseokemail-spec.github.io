from pptx import Presentation
from pptx.util import Pt
from pptx.dml.color import RGBColor as C
from pptx.enum.shapes import MSO_SHAPE as S, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN as A, MSO_ANCHOR
from pptx.oxml.ns import qn
from lxml import etree
import os, math, random
HERE=os.path.dirname(os.path.abspath(__file__))
SANS,SERIF='Pretendard','Noto Serif KR'
P=Presentation(); P.slide_width=Pt(960); P.slide_height=Pt(540)      # 모든 자리는 960×540pt 기준
def rgb(h): return C.from_string(h.strip('#').upper())
def slide(bg):
    s=P.slides.add_slide(P.slide_layouts[5]); s.background.fill.solid(); s.background.fill.fore_color.rgb=rgb(bg); return s
def text(s,name,x,y,w,h,lines,size,color,font=SANS,bold=False,italic=False,align='l',lh=1.15,anchor='t',title=False,track=0):
    """lines: 줄 목록. 한 줄은 글이거나 [(글,{색·굵기·크기·기울임})] 조각 목록"""
    b=s.shapes.title if title else s.shapes.add_textbox(0,0,1,1)
    if title: b._element.getparent().append(b._element)      # 제목을 맨 위 겹으로
    b.left,b.top,b.width,b.height=Pt(x),Pt(y),Pt(w),Pt(h); b.name=name
    t=b.text_frame; t.word_wrap=True; t.auto_size=None
    t.margin_left=t.margin_right=t.margin_top=t.margin_bottom=0
    t.vertical_anchor={'t':MSO_ANCHOR.TOP,'m':MSO_ANCHOR.MIDDLE,'b':MSO_ANCHOR.BOTTOM}[anchor]
    for i,l in enumerate(lines):
        p=t.paragraphs[0] if i==0 else t.add_paragraph()
        p.alignment={'l':A.LEFT,'c':A.CENTER,'r':A.RIGHT}[align]; p.line_spacing=lh
        for seg in ([(l,{})] if isinstance(l,str) else l):
            r=p.add_run(); r.text=seg[0]; o=seg[1]; f=r.font
            f.size=Pt(o.get('size',size)); f.bold=o.get('bold',bold); f.italic=o.get('italic',italic); f.color.rgb=rgb(o.get('color',color))
            fn=o.get('font',font); f.name=fn; pr=r._r.get_or_add_rPr(); pr.set('lang','ko-KR')
            if track: pr.set('spc',str(int(track*100)))
            for tag in('a:ea','a:cs'):
                e=etree.SubElement(pr,qn(tag)); e.set('typeface',fn)
    return b
def flat(sh):          # 테마 그림자를 끈다
    for e in sh._element.iter(qn('a:effectRef')): e.set('idx','0')
def paint(sh,name,fill=None,line=None,w=1,alpha=None):
    sh.name=name; flat(sh)
    if fill:
        sh.fill.solid(); sh.fill.fore_color.rgb=rgb(fill)
        if alpha is not None:
            e=etree.SubElement(sh.fill._xPr.find(qn('a:solidFill'))[0],qn('a:alpha')); e.set('val',str(int(alpha*100000)))
    else: sh.fill.background()
    if line: sh.line.color.rgb=rgb(line); sh.line.width=Pt(w)
    else: sh.line.fill.background()
    return sh
def box(s,name,x,y,w,h,fill=None,line=None,lw=1,alpha=None,kind=S.RECTANGLE): return paint(s.shapes.add_shape(kind,Pt(x),Pt(y),Pt(w),Pt(h)),name,fill,line,lw,alpha)
def poly(s,name,pts,fill=None,line=None,w=1,alpha=None,close=True):
    b=s.shapes.build_freeform(int(pts[0][0]*100),int(pts[0][1]*100),scale=127.0)
    b.add_line_segments([(int(x*100),int(y*100)) for x,y in pts[1:]],close=close); return paint(b.convert_to_shape(),name,fill,line,w,alpha)
def line(s,name,x1,y1,x2,y2,color,w=1,dash=None,arrow=False):
    l=s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,Pt(x1),Pt(y1),Pt(x2),Pt(y2)); l.name=name; flat(l); l.line.color.rgb=rgb(color); l.line.width=Pt(w)
    ln=l.line._get_or_add_ln()
    if dash: e=etree.SubElement(ln,qn('a:prstDash')); e.set('val',dash)
    if arrow: e=etree.SubElement(ln,qn('a:tailEnd')); e.set('type','triangle')
    return l
CUT=256.5                      # 위 종이 47.5% : 아래 검정 52.5%
def paper(s):
    box(s,'책상',0,0,960,CUT+2,'D6D6D6')
    def rot(sh,cx=440,cy=210,a=-5):    # 종이와 글을 한 축으로 같이 기울인다
        mx=(sh.left+sh.width/2)/12700-cx; my=(sh.top+sh.height/2)/12700-cy; r=math.radians(a)
        nx,ny=cx+mx*math.cos(r)-my*math.sin(r),cy+mx*math.sin(r)+my*math.cos(r)
        sh.left,sh.top=int(nx*12700-sh.width/2),int(ny*12700-sh.height/2); sh.rotation=a
    rot(box(s,'종이 그림자',166,45,560,400,'8C8C8C',alpha=.35)); rot(box(s,'종이',160,40,560,400,'FFFFFF'))
    rot(text(s,'논문 제목',236,92,460,34,["About Sleep's Role in Memory"],24,'111111',font=SERIF,bold=True))
    rot(text(s,'지은이',236,132,460,24,['Björn Rasch, Jan Born'],15,'222222',font=SERIF))
    rot(text(s,'실린 곳',236,156,460,24,['Physiological Reviews 93(2), 2013'],13,'555555',font=SERIF))
    for i in range(5): rot(box(s,'본문 줄',236,196+i*17,408-(i==4)*150,5,'C9C9C9'))
    box(s,'아래 검정',0,CUT,960,540-CUT,'000000')
def say(lines,where):
    s=slide('000000'); paper(s)
    text(s,'논문이 말한 것',156,290,680,100,lines,32,'FFFFFF',bold=True,lh=1.25,title=True)
    text(s,'밝힘',156,406,680,24,[where],16,'BDBDBD')
say(['깊은 잠을 자는 동안','해마에 둔 기억이 다시 재생된다'],'라슈와 본의 종설에서 뽑은 요지')
say(['그 재생을 거쳐 기억이','대뇌피질의 오래가는 저장으로 옮겨 간다'],'라슈와 본의 종설에서 뽑은 요지')
s=slide('000000')
text(s,'맺음',60,136,840,280,[[('자는 동안',{'bold':True,'size':64})],[('뇌는 오늘을',{'size':42,'font':SERIF})],[('다시 튼다',{'bold':True,'size':64})]],64,'FFFFFF',align='c',lh=1.25,title=True)
P.save(os.path.join(HERE,'demo.pptx'))
