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
ORANGE,CYAN,BLANK,INK='E14B28','52CBDC','EAEAEA','1C1C1C'
def offtitle(s,t): text(s,'화면 밖 제목(읽어 주기용)',0,-40,300,20,[t],12,INK,title=True)
def sheet(s,left):
    x=0 if left else 468; w=492
    box(s,'종이',x,0,w,540,'FCFCFA')
    for i in range(1,18): line(s,'모눈 세로',x+i*28.4,0,x+i*28.4,540,'C9CCCE',.75)
    for i in range(1,19): line(s,'모눈 가로',x,i*28.4,x+w,i*28.4,'C9CCCE',.75)
    return x
# 1 종이 왼쪽: 한 문장
s=slide(BLANK); x=sheet(s,True)
text(s,'손글씨 문장',x+86,113.6,380,300,['버스는','손잡이로','기억된다'],48,INK,lh=1.18,title=True)
# 2 화면 가득 물건: 글 없음
s=slide(ORANGE); offtitle(s,'손잡이 넷')
def strap(cx,top,kind,col,strapcol):
    for dx,c,al in((13,'8E2508',.38),(0,None,None)):        # 먼저 그림자, 다음 물건
        dy=dx*.8
        box(s,'끈',cx-8+dx,-10,16,top+22+dy,c or strapcol,alpha=al)
        box(s,'고리 걸이',cx-14+dx,top+dy,28,24,c or '2A2A2A',alpha=al)
        if kind=='원': g=box(s,'손잡이 '+kind,cx-48+dx,top+20+dy,96,96,c or col,alpha=al,kind=S.DONUT); g.adjustments[0]=.15
        elif kind=='세모':
            o=[(cx+dx,top+20+dy),(cx+58+dx,top+122+dy),(cx-58+dx,top+122+dy)]; paint(poly(s,'손잡이 세모',o),'손잡이 세모',None,c or col,13)
            s.shapes[-1].line._get_or_add_ln().append(etree.fromstring('<a:round xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"/>'))
            if al: e=etree.SubElement(s.shapes[-1].line._get_or_add_ln().find(qn('a:solidFill'))[0],qn('a:alpha')); e.set('val','38000')
        elif kind=='네모': g=box(s,'손잡이 '+kind,cx-46+dx,top+20+dy,92,74,c or col,alpha=al,kind=S.FRAME); g.adjustments[0]=.17
        else: g=box(s,'손잡이 '+kind,cx-34+dx,top+20+dy,68,150,c or col,alpha=al,kind=S.DONUT); g.adjustments[0]=.2
for a in((186,196,'원','F4F1E8','3B3B3B'),(382,150,'세모','F3C21B','E9E4D6'),(578,226,'네모','F4F1E8','3B3B3B'),(774,166,'긴 원','1F2A2C','E9E4D6')): strap(*a)
# 3 종이 오른쪽: 고쳐 쓴 낱말
s=slide(BLANK); x=sheet(s,False)
text(s,'고친 낱말',x+142,198.8,200,60,['아는'],48,INK); text(s,'지운 낱말',x+142,256,330,60,['새로운 길'],48,INK,title=True)
line(s,'지운 줄',x+134,301,x+278,294,INK,4)
# 4 하늘색 가득: 선 그림
s=slide(CYAN); offtitle(s,'노선 열여섯 개')
for k in range(16):
    pts=[(480+330*math.sin(3*t/90*math.pi+k*.045),270+205*math.sin(2*t/90*math.pi-k*.055)) for t in range(0,181,2)]
    poly(s,'노선 %d'%(k+1),pts,None,'0E3A42',1,close=False)
P.save(os.path.join(HERE,'demo.pptx'))
