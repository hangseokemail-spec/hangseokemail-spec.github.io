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
from pptx.chart.data import XyChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_MARKER_STYLE, XL_LABEL_POSITION
BG,INK,DIM,GRAY,TEAL,GREEN,GOLD='050607','FFFFFF','8D9399','7B8187','0A8F6B','86C80E','CDBB85'
X0,Y0,W,H=74,86,600,330            # 그림 영역(축 안쪽). 모든 장에서 한 치도 움직이지 않는다
YM=14
NOW=[(6,3),(8,6),(10,4),(12,3.6),(14,4),(16,5.2),(18,6),(20,3),(22,2)]
STR=[(6,5),(8,9),(10,7),(12,6.5),(14,7),(16,8.2),(18,9),(20,5),(22,4)]
ALL=[(6,6),(8,12),(10,10),(14,10),(18,12),(20,9),(22,6)]
# 줄마다 점의 수를 9개로 맞춘다. 수가 다르면 LibreOffice가 짧은 줄을 그리지 않는다
NIGHT=[(24,3),(26,2)]
def chart(s,xmax,series):
    cd=XyChartData()
    for n,pts,*_ in series:
        q=cd.add_series(n)
        for x,y in pts: q.add_data_point(x,y)
    g=s.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER_SMOOTH_NO_MARKERS,0,0,P.slide_width,Pt(540),cd); g.name='차트: 시간당 버스 수'
    c=g.chart; c.has_legend=False; c.has_title=False; c.font.name=SANS
    pa=c._chartSpace.chart.plotArea; old=pa.find(qn('c:layout'))
    if old is not None: pa.remove(old)
    lay=etree.fromstring('<c:layout xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/><c:x val="%f"/><c:y val="%f"/><c:w val="%f"/><c:h val="%f"/></c:manualLayout></c:layout>'%(X0/960,Y0/540,W/960,H/540)); pa.insert(0,lay)
    for ax,lo,hi,step in((c.value_axis,0,YM,2),(c.category_axis,5,xmax,3 if xmax<25 else 4)):
        ax.minimum_scale,ax.maximum_scale,ax.major_unit=lo,hi,step; ax.has_major_gridlines=False
        ax.format.line.color.rgb=rgb('4A4F55'); ax.tick_labels.font.size=Pt(13); ax.tick_labels.font.color.rgb=rgb('C9CDD1')
    c.category_axis.tick_labels.number_format='0"시"'; c.category_axis.tick_labels.number_format_is_linked=False
    for e in c._chartSpace.iter(qn('c:smooth')): e.set('val','1')
    for q,(n,pts,col,w,mk) in zip(c.plots[0].series,series):
        if col is None: q.format.line.fill.background(); q.marker.style=XL_MARKER_STYLE.NONE; continue
        q.format.line.color.rgb=rgb(col); q.format.line.width=Pt(w); q.marker.style=XL_MARKER_STYLE.NONE
        for i in mk:
            m=q.points[i].marker; m.style=XL_MARKER_STYLE.CIRCLE; m.size=9; m.format.fill.solid(); m.format.fill.fore_color.rgb=rgb(col); m.format.line.fill.background()
def pos(x,y,xmax): return X0+(x-5)/(xmax-5)*W, Y0+H-y/YM*H
def gap(s,x,a,b,xmax,label,at):      # at: 배수를 앉힐 높이(다른 줄과 안 겹치는 자리)
    px,ya=pos(x,a,xmax); _,yb=pos(x,b,xmax); mid=pos(x,at,xmax)[1]
    line(s,'격차 아래 '+label,px,ya-3,px,mid+12,GOLD,1.5,'dash'); line(s,'격차 위 '+label,px,mid-12,px,yb+7,GOLD,1.5,'dash',True)
    text(s,'격차 '+label,px-40,mid-10,80,20,[label],16,GOLD,bold=True,align='c')
def tag(s,x,y,xmax,t,col,dy=-28):
    px,py=pos(x,y,xmax); text(s,'이름 '+t,px-60,py+dy,120,18,[t],14,col,bold=True,align='c')
def frame(head,xmax,series,sub=None):
    s=slide(BG); chart(s,xmax,series)
    text(s,'제목',712,86,226,150,head,27,INK,lh=1.18,title=True)
    if sub: text(s,'설명',712,212,220,120,sub,16,'B9BEC3',lh=1.4)
    text(s,'세로축 이름',X0-50,48,260,20,['한 정류장에 한 시간 동안 오는 버스 수'],13,'C9CDD1')
    ticks=[('출근',7,9),('한낮',11,16),('퇴근',17,19.5),('밤',20.5,23)]+([('심야',23.6,26)] if xmax>25 else [])
    for n,a,b in ticks:
        xa,_=pos(a,0,xmax); xb,_=pos(b,0,xmax); l=line(s,'구간 '+n,xa,456,xb,456,GOLD,1.2,'dash')
        text(s,'구간 이름 '+n,(xa+xb)/2-40,464,80,18,[n],14,'E6E8EA',align='c')
    text(s,'출처',712,494,220,16,['지어낸 도시와 숫자'],11,DIM)
    return s
H1=['정류장에','얼마나 자주','오는가']
frame(H1,23,[('축',[(6,0)],None,0,[])])
s=frame(H1,23,[('지금',NOW,GRAY,2.25,[1,4,8])]); tag(s,14,4,23,'지금',"A5ABB0")
s=frame(H1,23,[('지금',NOW,GRAY,2.25,[]),('노선만 곧게',STR,TEAL,2.75,[1,4,8])]); tag(s,14,4,23,'지금','A5ABB0',8); tag(s,12,7,23,'노선만 곧게','23B48C')
s=frame(['밤에도 10분에','한 대씩 온다'],27,[('지금',NOW,GRAY,2.25,[]),('노선만 곧게',STR,TEAL,2.25,[]),('곧게 펴고 환승까지',ALL+NIGHT,GREEN,3.5,[1,3,6,8])],['버스를 늘리지 않고','돌아가던 노선을 펴서','얻은 횟수다'])
tag(s,11.9,10,27,'곧게 펴고 환승까지',GREEN,-30); tag(s,11.6,4,27,'지금','A5ABB0',8); tag(s,11.4,6.3,27,'노선만 곧게','23B48C',8)
gap(s,14,4,10,27,'2.5배',5.5); gap(s,22,2,6,27,'3배',3); text(s,'새 구간',pos(26,2,27)[0]-24,pos(26,2,27)[1]-32,70,18,['없던 버스'],14,GOLD,bold=True,align='c')
P.save(os.path.join(HERE,'demo.pptx'))
