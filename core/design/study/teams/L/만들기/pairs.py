import copy,sys,re
from pptx import Presentation
from pptx.util import Pt,Emu
from pptx.dml.color import RGBColor as C
from pptx.enum.text import PP_ALIGN as AL, MSO_ANCHOR as AN
from lxml import etree
S=sys.argv[1]; A='{http://schemas.openxmlformats.org/drawingml/2006/main}'
def op(n): return Presentation(f'{S}/gen/{n}/deck.pptx')
def sv(P,keep,name):
    L=P.slides._sldIdLst; ids=list(L)
    for i,x in enumerate(ids):
        if i+1 not in keep: P.part.drop_rel(x.rId); L.remove(x)
    P.save(f'{S}/pair/{name}.pptx')
def box(s,x,y,w,h): s.left,s.top,s.width,s.height=(Pt(v) for v in(x,y,w,h))
def by(sl,i): return next(s for s in sl.shapes if s.shape_id==i)
def rm(s): s._element.getparent().remove(s._element)
def size(s,pt,col=None,font=None,bold=None):
    for p in s.text_frame.paragraphs:
        for r in p.runs:
            r.font.size=Pt(pt)
            if col: r.font.color.rgb=C.from_string(col)
            if bold is not None: r.font.bold=bold
            if font:
                rp=r._r.get_or_add_rPr()
                for t in('latin','ea'):
                    for e in rp.findall(A+t): rp.remove(e)
                    e=etree.SubElement(rp,A+t); e.set('typeface',font)
def settext(s,t):
    p=s.text_frame.paragraphs[0]
    for q in s.text_frame.paragraphs[1:]: q._p.getparent().remove(q._p)
    for r in p.runs[1:]: r._r.getparent().remove(r._r)
    p.runs[0].text=t
def tx(sl,x,y,w,h,t,pt,col='1B2440',b=False,al=AL.LEFT,an=AN.TOP):
    s=sl.shapes.add_textbox(*(Pt(v) for v in(x,y,w,h))); f=s.text_frame; f.word_wrap=True; f.vertical_anchor=an
    f.margin_left=f.margin_right=f.margin_top=f.margin_bottom=0
    for i,l in enumerate(t.split('\n')):
        p=f.paragraphs[0] if i==0 else f.add_paragraph(); p.alignment=al; r=p.add_run(); r.text=l; r.font.size=Pt(pt); r.font.bold=b; r.font.color.rgb=C.from_string(col); r.font.name='맑은 고딕'
        e=etree.SubElement(r._r.get_or_add_rPr(),A+'ea'); e.set('typeface','맑은 고딕')
    return s
def bg(sl,h): sl.background.fill.solid(); sl.background.fill.fore_color.rgb=C.from_string(h)
CO,BR,KE='c-회사소개-1','c-사업보고-1','c-신제품-1'
for n,src,k in(('cover-drawing',CO,[1]),('cover-color',BR,[1]),('head-repeat',BR,[3,4,6,7]),('title-claim',BR,[3,4,6,7]),('no-photo',BR,[1]),('no-bullets',CO,[8]),('font-one',KE,[3]),('bar-one',CO,[6]),('number-stack',BR,[3]),('green-base',CO,[1,3,4,7])): sv(op(src),k,n+'-a')
# 1 표지 그림만 뺀다
P=op(CO); s=P.slides[0]; rm(by(s,4)); box(by(s,2),52,120,856,200); size(by(s,2),150); box(by(s,3),60,330,700,50); size(by(s,3),26); sv(P,[1],'cover-drawing-b')
# 2 표지 색만
P=op(BR); s=P.slides[0]; bg(s,'FFFFFF'); [size(by(s,i),z,c) for i,z,c in((2,60,'1B2440'),(3,24,'1B2440'),(5,18,'5B6275'))]; sv(P,[1],'cover-color-b')
# 3 제목 자리와 크기만
P=op(BR); s=P.slides[2]; box(by(s,2),641,362,290,110); size(by(s,2),25); 
for i,y in((8,44),(10,140),(12,236)): box(by(s,i),641,y,265,97)
rm(by(s,9)); rm(by(s,11)); box(by(s,6),54,40,504,29); box(by(s,7),43,70,570,415)
s=P.slides[3]; t=by(s,2); box(t,54,392,852,90); size(t,40)
for q in list(s.shapes):
    if q.shape_id!=2 and not(q.is_placeholder): q.top=int(q.top-Pt(76)); 
s=P.slides[5]; t=by(s,2); box(t,54,108,230,330); size(t,32); t.text_frame.vertical_anchor=AN.TOP
for q in list(s.shapes):
    if q.is_placeholder: continue
    if q.left<Pt(500): q.left=Pt(300); q.width=int(min(q.width,Pt(262)))
s=P.slides[6]; size(by(s,2),18); box(by(s,2),54,28,852,34); T=next(q for q in s.shapes if q.has_table); T.top=Pt(84)
for r in T.table.rows: r.height=int(r.height*1.22)
sv(P,[3,4,6,7],'head-repeat-b')
# 4 제목 글만
P=op(BR)
for i,t in((3,'3분기 매출'),(4,'부산은 왜 비싼가'),(6,'적자와 원가율'),(7,'4분기에 할 일')): settext(by(P.slides[i-1],2),t)
sv(P,[3,4,6,7],'title-claim-b')
# 5 사진
P=op(BR); s=P.slides[0]; rm(by(s,4)); W,H=P.slide_width,P.slide_height
X=Pt(470); pic=s.shapes.add_picture(f'{S}/pair/bread.jpg',X,0,height=H); full=pic.width; w=W-X; pic.crop_left=(1-w/full)*.75; pic.crop_right=(1-w/full)*.25; pic.width=w; e=pic._element; tr=e.getparent(); tr.remove(e); tr.insert(2,e); sv(P,[1],'no-photo-b')
# 6 상자 대신 줄글
P=op(CO); s=P.slides[7]
for q in list(s.shapes):
    if 6<=q.shape_id<=18: rm(q)
b=tx(s,52,120,857,200,'상담\n견본 제작. 3일 걸린다\n시험 납품\n정기 납품',26,'222222')
for i,p in enumerate(b.text_frame.paragraphs):
    pp=p._p.get_or_add_pPr(); pp.set('marL','457200'); pp.set('indent','-457200'); e=etree.SubElement(pp,A+'buFont'); e.set('typeface','+mj-lt'); e=etree.SubElement(pp,A+'buAutoNum'); e.set('type','arabicPeriod'); p.space_after=Pt(12)
sv(P,[8],'no-bullets-b')
# 7 숫자와 제목만 다른 글꼴
P=op(KE); s=P.slides[2]; size(by(s,2),36,font='나눔명조')
for p in by(s,3).text_frame.paragraphs:
    for r in p.runs:
        rp=r._r.get_or_add_rPr()
        for t in('latin','ea'):
            for e in rp.findall(A+t): rp.remove(e)
            e=etree.SubElement(rp,A+t); e.set('typeface','나눔명조')
sv(P,[3],'font-one-b')
# 8 막대 색만
CH='{http://schemas.openxmlformats.org/drawingml/2006/chart}'
P=op(CO); g=next(q for q in P.slides[5].shapes if q.has_chart).chart; ser=g.plots[0].series[0]
for e in ser._element.findall(CH+'dPt'): ser._element.remove(e)
ser.format.fill.solid(); ser.format.fill.fore_color.rgb=C.from_string('14573F'); sv(P,[6],'bar-one-b')
# 9 숫자 쌓기를 풀어 차트 안으로
P=op(BR); s=P.slides[2]
for i in(8,9,10,11,12): rm(by(s,i))
box(by(s,7),43,140,874,345); tx(s,598,128,300,24,'목표까지 1억 8천만 원 부족',18,'1B2440',True,AL.RIGHT); sv(P,[3],'number-stack-b')
# 10 초록을 이 회사의 물건 색으로
P=op(CO); sv(P,[1,3,4,7],'green-base-b')
