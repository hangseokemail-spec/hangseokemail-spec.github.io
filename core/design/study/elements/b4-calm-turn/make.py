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
INK,RED,PALE='0B0B0B','F0260B','8F8F8F'
def say(lines,y=184,size=42,h=180):
    s=slide('FFFFFF'); text(s,'문장',90,y,780,h,lines,size,INK,align='c',lh=1.32,title=True); return s
R=lambda t:(t,{'color':RED,'bold':True})
say(['어느 도시나','버스를 늘리겠다고 말한다'])
say(['우리는','노선을 줄이자고 말한다'])
say([[('줄이는 것은 ',{}),('노선',{'italic':False})],[('늘리는 것은 ',{}),R('횟수')]])
s=say([[('정류장에서 해 보는 ',{}),R('시간표 시험')]],150,42,60)
text(s,'시험 문제',90,232,780,150,['시간표를 보지 않고 나갔을 때','10분 안에 버스가 온다고','믿을 수 있는가?'],28,'6F6F6F',align='c',lh=1.35)
text(s,'밝힘',90,496,780,16,['지어낸 도시의 제안'],11,'8A8A8A',align='c')
P.save(os.path.join(HERE,'demo.pptx'))
